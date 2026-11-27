from pathlib import Path
import tempfile
import unittest
import record_workbench_demo as recording
import release_check as release


class DemoRecordingTests(unittest.TestCase):
    def test_public_media_and_readme_are_explicit_and_small(self):
        names={p.relative_to(release.ROOT).as_posix() for p in release.release_files()}
        for name in release.DEMO_MEDIA:
            self.assertIn(name,names)
            file=release.ROOT/name
            self.assertLess(file.stat().st_size,5*1024*1024)
        with (release.ROOT/'docs/workbench-demo.gif').open('rb') as handle:self.assertIn(handle.read(6),[b'GIF89a',b'GIF87a'])
        with (release.ROOT/'docs/workbench-demo.mp4').open('rb') as handle:self.assertEqual(handle.read(12)[4:8],b'ftyp')
        readme=(release.ROOT/'README.md').read_text(encoding='utf8')
        self.assertIn('docs/workbench-demo.mp4',readme)
        self.assertIn('演示未调用联网找片',readme)

    def test_explicit_public_recordings_not_copied_into_runtime(self):
        files=[release.ROOT/name for name in ['README.md','docs/workbench-demo.mp4','docs/workbench-demo.gif','scripts/editor_server.py']]
        self.assertEqual([f.relative_to(release.ROOT).as_posix() for f in release.runtime_files(files)],['README.md','scripts/editor_server.py'])
        for name in release.DEMO_MEDIA:self.assertIn(name,release.PATTERNS)

    def test_recorder_is_isolated_real_ui_not_fake_api_fulfilment(self):
        self.assertIn('app.EDITOR=app.Editor()',recording.SERVER)
        self.assertIn('PIANKE_LAUNCHER_ID',Path(recording.__file__).read_text(encoding='utf8'))
        self.assertIn('context.route',recording.BROWSER)
        self.assertIn('r.abort()',recording.BROWSER)
        self.assertNotIn('route.fulfill',recording.BROWSER)
        self.assertIn("page.waitForEvent('download')",recording.BROWSER)
        self.assertIn("t.status==='completed'",recording.BROWSER)

    def test_fictional_artwork_can_be_reproduced(self):
        from PIL import Image
        font=recording.ROOT/'assets/fonts/Oswald/Oswald-SemiBold.ttf'
        if not font.is_file():self.skipTest('Optional installed demo font')
        with tempfile.TemporaryDirectory() as temp:
            recording.artwork(Path(temp))
            with Image.open(Path(temp)/'product.png') as image:self.assertEqual(image.size,(1280,720))
            with Image.open(Path(temp)/'demo-logo.png') as image:self.assertEqual(image.mode,'RGBA')


if __name__=='__main__':unittest.main()
