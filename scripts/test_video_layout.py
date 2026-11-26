"""Shared ratio settings and real local preview/export; no API or original media."""
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
import editor_server as app
import product_render as renderer
import brand_logos
from typography import DEFAULT_STYLE,normalize_style
from video_layout import SIZES,geometry


class VideoLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base=app.ROOT/'work/video_layout_tests';base.mkdir(parents=True,exist_ok=True)
        cls.root=Path(tempfile.mkdtemp(prefix='run_',dir=base))

    def test_defaults_validation_and_graph(self):
        self.assertEqual(geometry()['ratio'],'3:4')
        for ratio,size in SIZES.items():
            style=normalize_style({'output_ratio':ratio,'video_fit':'cover'})
            g=geometry(style);self.assertEqual((g['width'],g['height']),size)
            graph=renderer.make_graph([(0,1)],None,layout=style)
            self.assertIn('crop=1080:',graph);self.assertIn('[vout]',graph)
            overlay=renderer.make_overlay({'typography':style,'brand_title':'DEMO','product_title':'AX100'},1)
            self.assertIn('PlayResY: '+str(g['logical_height']),overlay)
        for bad in [{'output_ratio':'2:3'},{'video_fit':'stretch'},{'output_ratio':[]}]:
            with self.assertRaises(ValueError):normalize_style(bad)

    def test_snapshot_and_persistence(self):
        e=app.Editor(self.root/'queue.json',start_worker=False)
        with patch.object(app,'STYLE_FILE',self.root/'style.json'):
            e.save_typography({'style':{**DEFAULT_STYLE,'output_ratio':'9:16','video_fit':'cover'}})
            self.assertEqual(json.loads(app.STYLE_FILE.read_text())['output_ratio'],'9:16')
        e.board.paste({'text':'Shure SM58'});task=e.board.new_task(e.state['products'][0])
        self.assertEqual(task['typography']['output_ratio'],'9:16')
        e.typography['output_ratio']='1:1';self.assertEqual(task['typography']['output_ratio'],'9:16')

    def test_logo_canvas_preserves_shape(self):
        e=app.Editor(self.root/'logos/queue.json',start_worker=False);e.logos.generate('DEMO')
        config=e.logos.apply({'brand_title':'DEMO','typography':{**DEFAULT_STYLE,'output_ratio':'9:16'}})
        logo=brand_logos.overlay(config,self.root/'logo.png')
        with Image.open(logo) as image:self.assertEqual(image.size,(1080,1920))

    @unittest.skipUnless(os.environ.get('PIANKE_REAL_LAYOUT_TEST')=='1','opt-in real 8-ratio/fit exports and missing-demo preview')
    def test_real_ratios_and_fits(self):
        e=app.Editor(self.root/'real/queue.json',start_worker=False)
        e.sample=copy.deepcopy(e.sample);e.sample['source']='work/does-not-exist-layout-test.mp4'
        with patch.object(app,'ROOT',self.root):source=e.template_sample_source()
        self.assertTrue(source.is_file())
        audio=self.root/'tone.m4a'
        subprocess.run([str(renderer.FFMPEG),'-v','error','-nostdin','-n','-f','lavfi','-i','sine=frequency=440:duration=2','-c:a','aac',str(audio)],check=True,timeout=30)
        cover=self.root/'cover.jpg';Image.new('RGB',(1080,1440),'#31476b').save(cover)
        e.logos.generate('DEMO')
        proof=[]
        for ratio,size in SIZES.items():
            for fit in ('contain','cover'):
                style={**DEFAULT_STYLE,'output_ratio':ratio,'video_fit':fit}
                config={'source':str(source),'source_audio':str(audio),'cover_file':str(cover),'cover_hold':.1,
                    'brand_title':'DEMO','product_title':'AX100','description_lines':['商品展示'],
                    'typography':style,'text_scale':1.1,'allow_silent_output':True,'segments':[{'start':0,'end':.6}],
                    'output_dir':str(self.root/'outputs'),'output_prefix':ratio.replace(':','_')+'_'+fit,
                    'subtitles_enabled':True,'subtitle_srt':'1\n00:00:00,000 --> 00:00:00,600\n字幕位置测试\n'}
                e.logos.apply(config)
                file=self.root/(config['output_prefix']+'.json');file.write_text(json.dumps(config,ensure_ascii=False),encoding='utf8')
                self.assertEqual(renderer.render(file),0)
                meta=next((self.root/'outputs').glob(config['output_prefix']+'*.json'))
                data=json.loads(meta.read_text(encoding='utf8'));self.assertEqual(data['status'],'success')
                self.assertEqual((data['validation']['width'],data['validation']['height']),size)
                subprocess.run([str(renderer.FFMPEG),'-v','error','-i',str(meta.with_suffix('.mp4')),'-f','null','-'],check=True,timeout=30)
                # The editor must preview the same dimensions without demo media.
                with patch.object(e,'template_sample_source',return_value=source):preview=e.preview_typography({'style':style,'text':{'brand_title':'DEMO','product_title':'AX100','description':'商品展示'}})
                image=app.ROOT/'work/style_previews'/preview['url'].split('/')[-1].removesuffix('.png')/'preview.png'
                with Image.open(image) as im:self.assertEqual(im.size,size)
                proof.append({'ratio':ratio,'fit':fit,'size':size,'full_decode':True,'preview_matches':True})
        (self.root/'proof.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf8')
        print('LAYOUT_PROOF',self.root/'proof.json')

if __name__=='__main__':unittest.main()
