import asyncio
import array
import unittest
from fractions import Fraction
from unittest.mock import AsyncMock, Mock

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
    PiMicTrack,
    PiSpeakerSink,
    _microphone_frame,
)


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
