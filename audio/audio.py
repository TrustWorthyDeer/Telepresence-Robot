import asyncio
import array
import os
from collections import deque
from concurrent.futures import Executor
from fractions import Fraction
from typing import Any

import av
from av import AudioFrame
from av.audio.fifo import AudioFifo
from av.audio.resampler import AudioResampler
from av.filter import Graph
from aiortc import MediaStreamTrack
from aiortc.mediastreams import MediaStreamError

from config import (
    AUDIO_CARD_NAME_HINTS,
    AUDIO_CHANNELS,
    AUDIO_MIC_GAIN,
    AUDIO_NOISE_MIX,
    AUDIO_NOISE_MODEL_PATH,
    AUDIO_NOISE_SUPPRESSION_ENABLED,
    AUDIO_S32_MAX,
    AUDIO_S32_MIN,
    AUDIO_SAMPLE_RATE,
    AUDIO_SAMPLES_PER_FRAME,
)


def _microphone_frame(raw_data: bytes, pts: int) -> AudioFrame:
    samples = array.array("i")
    if samples.itemsize != 4:
        raise RuntimeError("I2S microphone capture requires 32-bit integers.")
    samples.frombytes(raw_data)
    if len(samples) != AUDIO_SAMPLES_PER_FRAME * AUDIO_CHANNELS:
        raise ValueError("I2S microphone returned an unexpected sample count.")

    mono_samples = array.array(
        "i",
        (
            max(
                AUDIO_S32_MIN,
                min(AUDIO_S32_MAX, samples[index] * AUDIO_MIC_GAIN),
            )
            for index in range(0, len(samples), AUDIO_CHANNELS)
        ),
    )
    frame = AudioFrame(
        format="s32",
        layout="mono",
        samples=AUDIO_SAMPLES_PER_FRAME,
    )
    frame.sample_rate = AUDIO_SAMPLE_RATE
    frame.pts = pts
    frame.time_base = Fraction(1, AUDIO_SAMPLE_RATE)
    frame.planes[0].update(mono_samples.tobytes())
    return frame


class _MicrophoneNoiseSuppressor:
    def __init__(self):
        graph = Graph()
        self.source = graph.add_abuffer(
            sample_rate=AUDIO_SAMPLE_RATE,
            format="s16",
            layout="mono",
        )
        denoiser = graph.add(
            "arnndn",
            f"m={AUDIO_NOISE_MODEL_PATH}:mix={AUDIO_NOISE_MIX}",
        )
        output_format = graph.add(
            "aformat",
            f"sample_fmts=s16:sample_rates={AUDIO_SAMPLE_RATE}:"
            "channel_layouts=mono",
        )
        self.sink = graph.add("abuffersink")
        self.source.link_to(denoiser)
        denoiser.link_to(output_format)
        output_format.link_to(self.sink)
        graph.configure()

        self.graph = graph
        self.frames = AudioFifo()

    def push(self, frame: AudioFrame) -> None:
        self.source.push(frame)
        while True:
            try:
                self.frames.write(self.sink.pull())
            except av.error.BlockingIOError:
                return


class PiMicTrack(MediaStreamTrack):
    kind = "audio"

    def __init__(
        self,
        stream: Any,
        executor: Executor | None = None,
        noise_suppression_enabled: bool = AUDIO_NOISE_SUPPRESSION_ENABLED,
    ):
        super().__init__()
        self.stream = stream
        self.executor = executor
        self.resampler = AudioResampler(
            format="s16",
            layout="mono",
            rate=AUDIO_SAMPLE_RATE,
        )
        # Keep the filter graph alive so bypass toggles don't reset its timestamps.
        self.noise_suppressor = _MicrophoneNoiseSuppressor()
        self._noise_suppression_enabled = noise_suppression_enabled
        self.frames: deque[AudioFrame] = deque()
        self.pts = 0

    @property
    def noise_suppression_enabled(self) -> bool:
        return self._noise_suppression_enabled

    def set_noise_suppression_enabled(self, enabled: bool) -> None:
        if not isinstance(enabled, bool):
            raise TypeError("Noise suppression setting must be a boolean.")
        if enabled == self.noise_suppression_enabled:
            return
        self._noise_suppression_enabled = enabled
        self.frames.clear()

    async def recv(self) -> AudioFrame:
        while not self.frames:
            loop = asyncio.get_running_loop()
            raw_data = await loop.run_in_executor(
                self.executor,
                self.stream.read,
                AUDIO_SAMPLES_PER_FRAME,
                False,
            )
            input_frame = _microphone_frame(raw_data, self.pts)
            self.pts += AUDIO_SAMPLES_PER_FRAME
            for frame in self.resampler.resample(input_frame):
                self.noise_suppressor.push(frame)
                while (
                    self.noise_suppressor.frames.samples
                    >= AUDIO_SAMPLES_PER_FRAME
                ):
                    filtered_frame = self.noise_suppressor.frames.read(
                        AUDIO_SAMPLES_PER_FRAME
                    )
                    if self.noise_suppression_enabled:
                        self.frames.append(filtered_frame)

                if self.noise_suppression_enabled:
                    continue
                while self.noise_suppressor.frames.samples:
                    self.noise_suppressor.frames.read(
                        self.noise_suppressor.frames.samples,
                        partial=True,
                    )
                self.frames.append(frame)

        return self.frames.popleft()

    def stop(self) -> None:
        if self.readyState == "ended":
            return
        self.stream.stop_stream()
        self.stream.close()
        super().stop()


class PiSpeakerSink:
    def __init__(self, stream: Any, executor: Executor | None = None):
        self.stream = stream
        self.executor = executor
        self.resampler = AudioResampler(
            format="s32",
            layout="stereo",
            rate=AUDIO_SAMPLE_RATE,
        )
        self.task: asyncio.Task[None] | None = None

    def start(self, track: MediaStreamTrack) -> None:
        if self.task is not None:
            raise RuntimeError("The speaker sink is already consuming a track.")
        self.task = asyncio.create_task(self._consume(track))

    async def _consume(self, track: MediaStreamTrack) -> None:
        loop = asyncio.get_running_loop()
        try:
            while True:
                frame = await track.recv()
                for output_frame in self.resampler.resample(frame):
                    await loop.run_in_executor(
                        self.executor,
                        self.stream.write,
                        output_frame.to_ndarray().tobytes(),
                    )
        except MediaStreamError:
            return

    async def stop(self) -> None:
        if self.task is not None:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
            self.task = None
        if self.stream.is_active():
            self.stream.stop_stream()
        self.stream.close()


class AudioBridge:
    def __init__(self):
        try:
            import pyaudio
        except ImportError as exc:
            raise RuntimeError(
                "PyAudio is required for I2S audio. Install requirements.txt."
            ) from exc

        self.pyaudio_module = pyaudio
        self.pa = pyaudio.PyAudio()
        self.executor = None

    def _device_index(self, direction: str) -> int:
        max_channels_key = (
            "maxInputChannels" if direction == "input" else "maxOutputChannels"
        )
        configured_index = os.getenv(f"I2S_{direction.upper()}_DEVICE_INDEX")
        devices = [
            self.pa.get_device_info_by_index(index)
            for index in range(self.pa.get_device_count())
        ]

        if configured_index is not None:
            try:
                index = int(configured_index)
                device = self.pa.get_device_info_by_index(index)
            except (ValueError, IOError) as exc:
                raise RuntimeError(
                    f"Invalid I2S {direction} device index: {configured_index}"
                ) from exc
            if device[max_channels_key] < AUDIO_CHANNELS:
                raise RuntimeError(
                    f"Audio device {index} does not support "
                    f"{AUDIO_CHANNELS}-channel {direction}."
                )
            return index

        compatible = [
            device
            for device in devices
            if device[max_channels_key] >= AUDIO_CHANNELS
            and any(
                hint in device["name"].lower() for hint in AUDIO_CARD_NAME_HINTS
            )
        ]
        if compatible:
            return int(compatible[0]["index"])

        names = ", ".join(
            f'{int(device["index"])}: {device["name"]}' for device in devices
        )
        raise RuntimeError(
            f"No compatible I2S {direction} device found. "
            "Check `aplay -l`/`arecord -l`, or set "
            f"I2S_{direction.upper()}_DEVICE_INDEX. "
            f"Detected PyAudio devices: {names or 'none'}."
        )

    def create_mic_track(self) -> PiMicTrack:
        stream = self.pa.open(
            format=self.pyaudio_module.paInt32,
            channels=AUDIO_CHANNELS,
            rate=AUDIO_SAMPLE_RATE,
            input=True,
            input_device_index=self._device_index("input"),
            frames_per_buffer=AUDIO_SAMPLES_PER_FRAME,
        )
        return PiMicTrack(stream, self.executor)

    def create_speaker_sink(self) -> PiSpeakerSink:
        stream = self.pa.open(
            format=self.pyaudio_module.paInt32,
            channels=AUDIO_CHANNELS,
            rate=AUDIO_SAMPLE_RATE,
            output=True,
            output_device_index=self._device_index("output"),
            frames_per_buffer=AUDIO_SAMPLES_PER_FRAME,
        )
        return PiSpeakerSink(stream, self.executor)

    def shutdown(self) -> None:
        self.pa.terminate()
