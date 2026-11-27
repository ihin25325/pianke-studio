"""Opt-in actual offline ASR -> Chinese translation -> MP4 burn-in test.

Run using the target portable Python; PIANKE_SUBTITLE_ROOT selects that project.
PIANKE_SUBTITLE_VIDEO must point to an existing spoken English sample.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


@unittest.skipUnless(os.environ.get('PIANKE_SUBTITLE_VIDEO'), 'opt-in real local models and spoken media')
class RealSubtitleTests(unittest.TestCase):
    def test_recognize_translate_and_burn(self):
        root = Path(os.environ.get('PIANKE_SUBTITLE_ROOT', Path(__file__).resolve().parents[1])).resolve()
        source = Path(os.environ['PIANKE_SUBTITLE_VIDEO']).resolve()
        def digest():
            with source.open('rb') as handle: return hashlib.file_digest(handle, 'sha256').hexdigest()
        before = digest()
        base = root/'work/local_subtitle_tests'; base.mkdir(parents=True, exist_ok=True)
        folder = Path(tempfile.mkdtemp(prefix='run_', dir=base))
        config = {'source': str(source), 'brand_title': 'Synido', 'product_title': 'SW100',
                  'description_lines': ['吉他无线收发器'], 'segments': [{'start': 4.5, 'end': 13.5}],
                  'output_dir': str(folder/'outputs'), 'output_prefix': 'local_chinese_test',
                  'subtitles_enabled': True, 'subtitle_target': 'zh',
                  'typography': {'output_ratio': '3:4', 'video_fit': 'contain'}, 'text_scale': 1.1}
        config_file = folder/'config.json'
        config_file.write_text(json.dumps(config, ensure_ascii=False), encoding='utf8')
        transcript = folder/'transcript.json'
        # No HTTP service can be reached via the usual proxy variables; models are local-only.
        env = {**os.environ, 'HF_HUB_OFFLINE': '1', 'HF_HUB_DISABLE_TELEMETRY': '1',
               'HTTP_PROXY': 'http://127.0.0.1:9', 'HTTPS_PROXY': 'http://127.0.0.1:9',
               'ALL_PROXY': 'http://127.0.0.1:9', 'PYTHONDONTWRITEBYTECODE': '1'}
        subprocess.run([sys.executable, '-X', 'utf8', '-B', str(root/'scripts/speech_subtitles.py'),
                        '--config', str(config_file), '--output', str(transcript), '--language', 'en', '--target', 'zh'],
                       check=True, timeout=900, env=env)
        result = json.loads(transcript.read_text(encoding='utf8'))
        self.assertEqual(result['api_calls'], 0)
        self.assertEqual(result['subtitle_target'], 'zh')
        self.assertTrue(result['segments'])
        self.assertRegex(result['srt'], r'[\u4e00-\u9fff]')
        for cue in result['segments']: self.assertRegex(cue['text'], r'[\u4e00-\u9fff]')
        config['subtitle_srt'] = result['srt']
        config_file.write_text(json.dumps(config, ensure_ascii=False), encoding='utf8')
        subprocess.run([sys.executable, '-X', 'utf8', '-B', str(root/'scripts/product_render.py'),
                        '--config', str(config_file)], check=True, timeout=180, env=env)
        video, = (folder/'outputs').glob('*.mp4')
        metadata = json.loads(video.with_suffix('.json').read_text(encoding='utf8'))
        self.assertEqual(metadata['status'], 'success')
        self.assertEqual((metadata['validation']['width'], metadata['validation']['height']), (1080, 1440))
        ffmpeg = root/'tools/ffmpeg/bin/ffmpeg.exe'
        subprocess.run([str(ffmpeg), '-v', 'error', '-i', str(video), '-f', 'null', '-'], check=True, timeout=60)
        subprocess.run([str(ffmpeg), '-v', 'error', '-ss', '2', '-i', str(video), '-frames:v', '1',
                        str(folder/'proof.jpg')], check=True, timeout=30)
        self.assertEqual(before, digest())
        (folder/'proof.json').write_text(json.dumps({'video': str(video), 'api_calls': 0,
            'source_unchanged': True, 'full_decode': True, 'srt': result['srt'],
            'translation': result.get('translation'), 'asr_seconds': result.get('elapsed_seconds')}, ensure_ascii=False, indent=2), encoding='utf8')
        print('LOCAL_SUBTITLE_PROOF', folder, flush=True)


if __name__ == '__main__': unittest.main()
