import asyncio
import array
import unittest
from fractions import Fraction
from unittest.mock import AsyncMock, Mock

from av import AudioFrame
from aiortc.mediastreams import MediaStreamError

from robot.audio import (
    MIC_GAIN,
    PiMicTrack,
    PiSpeakerSink,
    SAMPLE_RATE,
    S32_MAX,
    S32_MIN,
    SAMPLES_PER_FRAME,
    _microphone_frame,
)


class AudioBridgeTests(unittest.IsolatedAsyncioTestCase):
    def test_microphone_uses_left_channel_and_applies_clipped_gain(self):
        samples = array.array("i")
        for _ in range(SAMPLES_PER_FRAME // 4):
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
        self.assertEqual(converted[0], 100_000_000 * MIC_GAIN)
        self.assertEqual(converted[1], S32_MAX)
        self.assertEqual(converted[2], S32_MIN)
        self.assertEqual(converted[3], 100_000_000 * MIC_GAIN)

    async def test_microphone_frames_are_converted_to_mono_opus_input(self):
        stream = Mock()
        stream.read.return_value = bytes(SAMPLES_PER_FRAME * 2 * 4)
        track = PiMicTrack(stream)
        self.addCleanup(track.stop)

        frame = await track.recv()

        self.assertEqual(frame.format.name, "s16")
        self.assertEqual(frame.layout.name, "mono")
        self.assertEqual(frame.sample_rate, SAMPLE_RATE)
        self.assertEqual(frame.samples, SAMPLES_PER_FRAME)
        stream.read.assert_called_once_with(SAMPLES_PER_FRAME, False)

    async def test_browser_audio_is_written_as_stereo_32_bit_i2s(self):
        stream = Mock()
        sink = PiSpeakerSink(stream)
        input_frame = AudioFrame(
            format="s16",
            layout="mono",
            samples=SAMPLES_PER_FRAME,
        )
        input_frame.sample_rate = SAMPLE_RATE
        input_frame.pts = 0
        input_frame.time_base = Fraction(1, SAMPLE_RATE)
        input_frame.planes[0].update(bytes(SAMPLES_PER_FRAME * 2))
        track = Mock()
        track.recv = AsyncMock(side_effect=[input_frame, MediaStreamError])
        sink.start(track)

        await sink.task
        await sink.stop()

        stream.write.assert_called_once_with(bytes(SAMPLES_PER_FRAME * 2 * 4))


if __name__ == "__main__":
    unittest.main()
