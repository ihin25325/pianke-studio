"""Opt-in real Synido original artwork acquisition/cutout/render using target runtime."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


@unittest.skipUnless(os.environ.get('PIANKE_REAL_WEB_LOGO_ROOT'), 'opt-in real web logo search and target OCR')
class RealWebLogoTests(unittest.TestCase):
    def test_synido_original_web_artwork_not_generated(self):
        root=Path(os.environ['PIANKE_REAL_WEB_LOGO_ROOT']).resolve()
        sys.path.insert(0,str(root/'scripts'))
        import editor_server as app
        import product_render as renderer
        from PIL import Image
        base=root/'work/web_logo_tests';base.mkdir(parents=True,exist_ok=True)
        folder=Path(tempfile.mkdtemp(prefix='run_',dir=base))
        e=app.Editor(folder/'queue.json',start_worker=False)
        e.add({'text':'Synido SW100 | 吉他无线收发器 | https://youtu.be/QNSU3tzeKr4'})
        task=e.state['tasks'][0];task['director_options']={'mode':'smart30'}
        source=root/'sources/yt_QNSU3tzeKr4/source.mp4'
        config={'source':str(source),'brand_title':'Synido','product_title':'SW100',
                'description_lines':['吉他无线收发器'],'segments':[{'start':4.5,'end':7.5}],
                'output_dir':str(folder/'outputs'),'output_prefix':'synido_original_logo'}
        with patch.object(e.logos,'auto_video',side_effect=AssertionError('This test requires WEB original artwork')):
            e.logos.prepare(config,task,source)
        self.assertIn(config['logo_resolution']['stage'],['web','image_search'])
        self.assertEqual(config['brand_logo']['kind'],'crop')
        with Image.open(config['brand_logo']['file']) as image:
            self.assertGreater(image.width,100);self.assertEqual(image.getchannel('A').getextrema()[0],0)
        file=folder/'config.json';file.write_text(json.dumps(config,ensure_ascii=False,indent=2),encoding='utf8')
        self.assertEqual(renderer.render(file),0)
        video,=(folder/'outputs').glob('*.mp4')
        subprocess.run([str(renderer.FFMPEG),'-v','error','-i',str(video),'-f','null','-'],check=True,timeout=60)
        subprocess.run([str(renderer.FFMPEG),'-v','error','-ss','1','-i',str(video),'-frames:v','1',str(folder/'proof.jpg')],check=True,timeout=30)
        print('WEB_LOGO_PROOF',folder,'SOURCE',config['brand_logo']['source'],flush=True)


if __name__=='__main__':unittest.main()
