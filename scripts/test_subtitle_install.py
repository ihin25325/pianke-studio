import tempfile
from pathlib import Path
import unittest
import struct
import wave
import importlib.util
from import_subtitle_models import checked_copy, digest, import_models
from speech_subtitles import pcm_audio


class SubtitleInstallTests(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec('numpy'), 'optional speech numpy dependency is not installed')
    def test_pcm_decoder_and_format_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/'audio.wav'
            with wave.open(str(file),'wb') as audio:
                audio.setnchannels(1);audio.setsampwidth(2);audio.setframerate(16000)
                audio.writeframes(struct.pack('<hhh',-32768,0,16384))
            self.assertEqual(pcm_audio(file).tolist(),[-1.0,0.0,0.5])
            with wave.open(str(file),'wb') as audio:
                audio.setnchannels(2);audio.setsampwidth(2);audio.setframerate(16000)
                audio.writeframes(b'\0'*4)
            with self.assertRaises(ValueError):pcm_audio(file)

    def test_copy_is_verified_idempotent_and_preserves_existing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root/'source'; source.write_bytes(b'local model fixture')
            destination = root/'nested/copy'
            checked_copy(source, destination)
            self.assertEqual(digest(source), digest(destination))
            checked_copy(source, destination)
            destination.write_bytes(b'user data')
            with self.assertRaises(ValueError): checked_copy(source, destination)
            self.assertEqual(destination.read_bytes(), b'user data')

    def test_rejects_same_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError): import_models(tmp, tmp)

    def test_installer_uses_abi_compatible_av(self):
        script = (Path(__file__).parent/'setup_speech.ps1').read_text(encoding='utf8')
        self.assertIn('av==19.0.2', script)
        self.assertIn('--only-binary=:all:', script)


if __name__ == '__main__': unittest.main()
