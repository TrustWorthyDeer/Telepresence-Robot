import asyncio
import array
import os
from collections import deque
from concurrent.futures import Executor
from fractions import Fraction
from typing import Any

from av import AudioFrame
from av.audio.resampler import AudioResampler
from aiortc import MediaStreamTrack
from aiortc.mediastreams import MediaStreamError


SAMPLE_RATE = 48000
CHANNELS = 2
SAMPLES_PER_FRAME = 960
CARD_NAME_HINTS = ("voicehat", "i2s")
MIC_GAIN = 2
S32_MIN = -(1 << 31)
S32_MAX = (1 << 31) - 1


def _microphone_frame(raw_data: bytes, pts: int) -> AudioFrame:
    samples = array.array("i")
    if samples.itemsize != 4:
        raise RuntimeError("I2S microphone capture requires 32-bit integers.")
    samples.frombytes(raw_data)
    if len(samples) != SAMPLES_PER_FRAME * CHANNELS:
        raise ValueError("I2S microphone returned an unexpected sample count.")

    mono_samples = array.array(
        "i",
        (
            max(S32_MIN, min(S32_MAX, samples[index] * MIC_GAIN))
            for index in range(0, len(samples), CHANNELS)
        ),
    )
    frame = AudioFrame(
        format="s32",
        layout="mono",
        samples=SAMPLES_PER_FRAME,
    )
    frame.sample_rate = SAMPLE_RATE
    frame.pts = pts
    frame.time_base = Fraction(1, SAMPLE_RATE)
    frame.planes[0].update(mono_samples.tobytes())
    return frame


class PiMicTrack(MediaStreamTrack):
    kind = "audio"

    def __init__(self, stream: Any, executor: Executor | None = None):
        super().__init__()
        self.stream = stream
        self.executor = executor
        self.resampler = AudioResampler(format="s16", layout="mono", rate=SAMPLE_RATE)
        self.frames: deque[AudioFrame] = deque()
        self.pts = 0

    async def recv(self) -> AudioFrame:
        while not self.frames:
            loop = asyncio.get_running_loop()
            raw_data = await loop.run_in_executor(
                self.executor,
                self.stream.read,
                SAMPLES_PER_FRAME,
                False,
            )
            frame = _microphone_frame(raw_data, self.pts)
            self.pts += SAMPLES_PER_FRAME
            self.frames.extend(self.resampler.resample(frame))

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
        self.resampler = AudioResampler(format="s32", layout="stereo", rate=SAMPLE_RATE)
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
            if device[max_channels_key] < CHANNELS:
                raise RuntimeError(
                    f"Audio device {index} does not support {CHANNELS}-channel {direction}."
                )
            return index

        compatible = [
            device
            for device in devices
            if device[max_channels_key] >= CHANNELS
            and any(hint in device["name"].lower() for hint in CARD_NAME_HINTS)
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
            channels=CHANNELS,
            rate=SAMPLE_RATE,
            input=True,
            input_device_index=self._device_index("input"),
            frames_per_buffer=SAMPLES_PER_FRAME,
        )
        return PiMicTrack(stream, self.executor)

    def create_speaker_sink(self) -> PiSpeakerSink:
        stream = self.pa.open(
            format=self.pyaudio_module.paInt32,
            channels=CHANNELS,
            rate=SAMPLE_RATE,
            output=True,
            output_device_index=self._device_index("output"),
            frames_per_buffer=SAMPLES_PER_FRAME,
        )
        return PiSpeakerSink(stream, self.executor)

    def shutdown(self) -> None:
        self.pa.terminate()
