"""Real Faster Whisper audio decoding without model weights or recordings."""

from array import array
from pathlib import Path
from sys import byteorder
from tempfile import TemporaryDirectory
from unittest import TestCase
from wave import open as open_wave


class VisitorAudioDecodingTests(TestCase):
    def test_faster_whisper_decodes_and_resamples_synthetic_wav(self):
        from faster_whisper.audio import decode_audio

        sample_rate = 8_000
        # Nonzero little-endian PCM, generated locally without a microphone.
        pcm = array("h", [8_000, 0, -8_000, 0]) * (sample_rate // 4)
        if byteorder == "big":
            pcm.byteswap()
        with TemporaryDirectory() as folder:
            path = Path(folder) / "synthetic visitor audio.wav"
            with open_wave(str(path), "wb") as recording:
                recording.setparams((1, 2, sample_rate, 0, "NONE", "not compressed"))
                recording.writeframes(pcm.tobytes())

            samples = decode_audio(str(path), sampling_rate=16_000)

        self.assertEqual(samples.shape, (16_000,))
        self.assertEqual(samples.dtype.name, "float32")
        self.assertGreater(float(samples.max()), 0.1)
        self.assertLess(float(samples.min()), -0.1)
