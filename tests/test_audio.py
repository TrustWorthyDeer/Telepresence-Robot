import asyncio
import array
import json
import unittest
from fractions import Fraction
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import numpy as np
from aiohttp import web
from av import AudioFrame
from aiortc.mediastreams import MediaStreamError

from config import (
    AUDIO_MIC_GAIN,
    AUDIO_SAMPLE_RATE,
    AUDIO_S32_MAX,
    AUDIO_S32_MIN,
    AUDIO_SAMPLES_PER_FRAME,
)
from audio.audio import (
    _MicrophoneNoiseSuppressor,
    PiMicTrack,
    PiSpeakerSink,
    _microphone_frame,
)
from web.webrtc import websocket_handler


class AudioBridgeTests(unittest.IsolatedAsyncioTestCase):
    def test_microphone_uses_left_channel_and_applies_clipped_gain(self):
        samples = array.array("i")
        for _ in range(AUDIO_SAMPLES_PER_FRAME // 4):
            samples.extend(
                (
                    100_000_000,
                    900_000_000,
                    1_500_000_000,
                    700_000_000,
                    -1_500_000_000,
                    800_000_000,
                    100_000_000,
                    500_000_000,
                )
            )

        frame = _microphone_frame(samples.tobytes(), 0)
        converted = frame.to_ndarray()[0]

        self.assertEqual(frame.layout.name, "mono")
        self.assertEqual(converted[0], 100_000_000 * AUDIO_MIC_GAIN)
        self.assertEqual(converted[1], AUDIO_S32_MAX)
        self.assertEqual(converted[2], AUDIO_S32_MIN)
        self.assertEqual(converted[3], 100_000_000 * AUDIO_MIC_GAIN)

    async def test_microphone_frames_are_converted_to_mono_opus_input(self):
        stream = Mock()
        stream.read.return_value = bytes(AUDIO_SAMPLES_PER_FRAME * 2 * 4)
        track = PiMicTrack(stream)
        self.addCleanup(track.stop)

        frame = await track.recv()

        self.assertEqual(frame.format.name, "s16")
        self.assertEqual(frame.layout.name, "mono")
        self.assertEqual(frame.sample_rate, AUDIO_SAMPLE_RATE)
        self.assertEqual(frame.samples, AUDIO_SAMPLES_PER_FRAME)
        stream.read.assert_called_once_with(AUDIO_SAMPLES_PER_FRAME, False)

    async def test_microphone_noise_suppression_can_be_toggled(self):
        stream = Mock()
        stream.read.return_value = bytes(AUDIO_SAMPLES_PER_FRAME * 2 * 4)
        with patch("audio.audio._MicrophoneNoiseSuppressor") as suppressor_factory:
            track = PiMicTrack(stream)
            self.addCleanup(track.stop)
            self.assertFalse(track.noise_suppression_enabled)
            suppressor = suppressor_factory.return_value
            suppressor.frames.samples = 0

            track.set_noise_suppression_enabled(True)
            self.assertTrue(track.noise_suppression_enabled)
            track.set_noise_suppression_enabled(False)
            self.assertFalse(track.noise_suppression_enabled)
            frame = await track.recv()
            self.assertEqual(frame.samples, AUDIO_SAMPLES_PER_FRAME)
            suppressor.push.assert_called_once()

            track.set_noise_suppression_enabled(False)
            self.assertFalse(track.noise_suppression_enabled)
            self.assertEqual(suppressor_factory.call_count, 1)

    async def test_microphone_noise_suppression_can_be_reenabled_midstream(self):
        class ToneStream:
            def __init__(self):
                self.sample_index = 0

            def read(self, frame_count, exception_on_overflow):
                sample_indices = (
                    np.arange(frame_count) + self.sample_index
                )
                self.sample_index += frame_count
                tone = (
                    500_000_000
                    * np.sin(
                        2 * np.pi * 440 * sample_indices / AUDIO_SAMPLE_RATE
                    )
                ).astype(np.int32)
                samples = np.zeros((frame_count, 2), dtype=np.int32)
                samples[:, 0] = tone
                return samples.tobytes()

            def stop_stream(self):
                pass

            def close(self):
                pass

        track = PiMicTrack(ToneStream())
        self.addCleanup(track.stop)

        for enabled in (True, False, True, False, True):
            track.set_noise_suppression_enabled(enabled)
            frames = [await track.recv() for _ in range(10)]
            self.assertTrue(
                all(frame.samples == AUDIO_SAMPLES_PER_FRAME for frame in frames)
            )
            if not enabled:
                self.assertGreater(
                    max(
                        np.max(np.abs(frame.to_ndarray()[0]))
                        for frame in frames
                    ),
                    0,
                )

    async def test_audio_websocket_updates_live_noise_suppression(self):
        class FakeWebSocket:
            def __init__(self):
                self.responses = []

            async def prepare(self, request):
                pass

            def __aiter__(self):
                async def messages():
                    for payload in (
                        {"type": "offer", "sdp": "offer"},
                        {
                            "type": "audio_settings",
                            "noise_suppression_enabled": False,
                        },
                    ):
                        yield SimpleNamespace(
                            type=web.WSMsgType.TEXT,
                            data=json.dumps(payload),
                        )

                return messages()

            async def send_json(self, payload):
                self.responses.append(payload)

        websocket = FakeWebSocket()
        mic_track = Mock(noise_suppression_enabled=True)

        def set_noise_suppression(enabled):
            mic_track.noise_suppression_enabled = enabled

        mic_track.set_noise_suppression_enabled.side_effect = set_noise_suppression
        speaker_sink = Mock()
        speaker_sink.stop = AsyncMock()
        peer = Mock()
        peer.on.side_effect = lambda event: lambda handler: handler
        peer.createAnswer = AsyncMock(return_value=SimpleNamespace(sdp="answer"))
        peer.setRemoteDescription = AsyncMock()
        peer.setLocalDescription = AsyncMock()
        peer.localDescription = SimpleNamespace(sdp="answer")
        peer.close = AsyncMock()
        audio_bridge = Mock()
        audio_bridge.create_mic_track.return_value = mic_track
        audio_bridge.create_speaker_sink.return_value = speaker_sink
        app = {"audio_websockets": set(), "audio_bridge": audio_bridge}

        with (
            patch("web.webrtc.web.WebSocketResponse", return_value=websocket),
            patch("web.webrtc.RTCPeerConnection", return_value=peer),
            patch(
                "web.webrtc.RTCSessionDescription",
                return_value=SimpleNamespace(),
            ),
        ):
            await websocket_handler(SimpleNamespace(app=app))

        mic_track.set_noise_suppression_enabled.assert_called_once_with(False)
        self.assertEqual(websocket.responses[0]["noise_suppression_enabled"], True)
        self.assertEqual(
            websocket.responses[1],
            {
                "type": "audio_settings",
                "noise_suppression_enabled": False,
            },
        )
        self.assertNotIn(websocket, app["audio_websockets"])
        speaker_sink.stop.assert_awaited_once()
        peer.close.assert_awaited_once()

    def test_microphone_noise_suppressor_reduces_steady_tone(self):
        suppressor = _MicrophoneNoiseSuppressor()
        output_samples = []
        input_rms = 5000 / np.sqrt(2)

        for frame_index in range(60):
            sample_indices = (
                np.arange(AUDIO_SAMPLES_PER_FRAME)
                + frame_index * AUDIO_SAMPLES_PER_FRAME
            )
            samples = (
                5000
                * np.sin(
                    2 * np.pi * 700 * sample_indices / AUDIO_SAMPLE_RATE
                )
            ).astype(np.int16)
            frame = AudioFrame.from_ndarray(
                samples.reshape(1, -1),
                format="s16",
                layout="mono",
            )
            frame.sample_rate = AUDIO_SAMPLE_RATE
            frame.pts = frame_index * AUDIO_SAMPLES_PER_FRAME
            frame.time_base = Fraction(1, AUDIO_SAMPLE_RATE)
            suppressor.push(frame)

            while suppressor.frames.samples >= AUDIO_SAMPLES_PER_FRAME:
                output_samples.extend(
                    suppressor.frames.read(AUDIO_SAMPLES_PER_FRAME)
                    .to_ndarray()[0]
                    .tolist()
                )

        measured = np.asarray(output_samples[-AUDIO_SAMPLE_RATE:], dtype=np.float64)
        output_rms = np.sqrt(np.mean(measured**2))
        self.assertLess(output_rms, input_rms * 0.25)

    async def test_browser_audio_is_written_as_stereo_32_bit_i2s(self):
        stream = Mock()
        sink = PiSpeakerSink(stream)
        input_frame = AudioFrame(
            format="s16",
            layout="mono",
            samples=AUDIO_SAMPLES_PER_FRAME,
        )
        input_frame.sample_rate = AUDIO_SAMPLE_RATE
        input_frame.pts = 0
        input_frame.time_base = Fraction(1, AUDIO_SAMPLE_RATE)
        input_frame.planes[0].update(bytes(AUDIO_SAMPLES_PER_FRAME * 2))
        track = Mock()
        track.recv = AsyncMock(side_effect=[input_frame, MediaStreamError])
        sink.start(track)

        await sink.task
        await sink.stop()

        stream.write.assert_called_once_with(bytes(AUDIO_SAMPLES_PER_FRAME * 2 * 4))


if __name__ == "__main__":
    unittest.main()
