"""Automatic matching is explicit, cached and never treats generated type as original."""
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile
from PIL import Image
import editor_server as app
import brand_logos as logos
import product_render as renderer
from speech_subtitles import chinese_only_srt,parse_srt


class AutoBrandTests(unittest.TestCase):
    def setUp(self):
        search=patch.object(logos.BrandLogos,'image_search',return_value={'asset':None,'provider':'','errors':[]})
        search.start();self.addCleanup(search.stop)
    @classmethod
    def setUpClass(cls):
        base=app.ROOT/'work/auto_brand_tests';base.mkdir(parents=True,exist_ok=True)
        cls.root=Path(tempfile.mkdtemp(prefix='run_',dir=base))

    def fixture(self):
        folder=self.root/self._testMethodName;e=app.Editor(folder/'queue.json',start_worker=False)
        e.add({'text':'Radial PRO AV2 | DI盒 | https://youtu.be/FlT0bAc9Xp4'})
        t=e.state['tasks'][0];t['director_options']={'mode':'smart30'}
        source=folder/'source.mp4';source.write_bytes(b'fixture source')
        return e,t,source

    def test_web_adoption_replaces_generated_and_reuses_verified(self):
        e,t,source=self.fixture();e.logos.generate('Radial')
        asset=e.logos.add('Radial',Image.new('RGBA',(300,120),'white'),'web','https://www.radialeng.com/logo.png')
        crop=e.logos.add('Radial',Image.new('RGBA',(300,120),'red'),'crop',asset['source'])
        config={'brand_title':'Radial'}
        with patch.object(e.logos,'discover',return_value={'assets':[asset]}),patch.object(e.logos,'checked_candidate',return_value=crop),patch.object(e.logos,'auto_video',side_effect=AssertionError('web succeeded')):
            e.logos.prepare(config,t,source)
        self.assertEqual(config['brand_logo']['id'],crop['id']);self.assertTrue(config['brand_logo']['auto_adopted'])
        self.assertEqual(config['logo_resolution']['stage'],'web')
        with patch.object(e.logos,'discover',side_effect=AssertionError('cached')):e.logos.prepare(config,t,source)
        self.assertEqual(config['logo_resolution']['stage'],'library')

    def test_image_search_original_wins_before_homepage(self):
        e,t,source=self.fixture();config={'brand_title':'Radial'}
        asset=e.logos.add('Radial',Image.new('RGBA',(300,120),'red'),'crop','https://www.radialeng.com/logo.png')
        with patch.object(e.logos,'image_search',return_value={'asset':asset,'provider':'google','query':'Radial logo'}),patch.object(e.logos,'discover',side_effect=AssertionError('search already succeeded')):
            e.logos.prepare(config,t,source)
        self.assertEqual(config['logo_resolution']['stage'],'image_search')
        self.assertEqual(config['logo_resolution']['search_provider'],'google')
        self.assertEqual(config['brand_logo']['kind'],'crop')

    def test_official_schema_logo_does_not_require_guessing_stylized_ocr(self):
        e,_,_=self.fixture()
        image=Image.new('RGBA',(300,100))
        from PIL import ImageDraw
        ImageDraw.Draw(image).rectangle((20,20,280,80),fill='white')
        asset=e.logos.add('Synido',image,'web','https://www.synido.com/original.png')
        state=e.logos.load();entry=e.logos.entry(state,'Synido')
        entry['assets'][0]['official_logo_page']='https://www.synido.com/'
        logos.atomic(e.logos.file,state)
        with patch.object(logos.subprocess,'run',side_effect=AssertionError('Official schema original must not be guessed by OCR')):
            result=e.logos.checked_candidate('Synido',asset)
        self.assertEqual(result['kind'],'crop')
        with Image.open(e.logos.resolve(result['url'])) as cutout:self.assertEqual(cutout.size,(261,61))

    def test_video_fallback_and_failure_cache(self):
        e,t,source=self.fixture();config={'brand_title':'Radial'}
        with patch.object(e.logos,'discover',return_value={'assets':[]}),patch.object(e.logos,'auto_video',side_effect=ValueError('no logo')) as video:
            with self.assertRaisesRegex(ValueError,'停止制作'):e.logos.prepare(config,t,source)
            with self.assertRaisesRegex(ValueError,'不能用生成文字替代'):e.logos.prepare(config,t,source)
            self.assertEqual(video.call_count,1)
        self.assertEqual(config['logo_resolution']['status'],'missing');self.assertNotIn('brand_logo',config)
        source.write_bytes(b'new file');os.utime(source,ns=(source.stat().st_atime_ns,source.stat().st_mtime_ns+1000000000))
        crop=e.logos.add('Radial',Image.new('RGBA',(200,70),'red'),'crop','test video frame')
        with patch.object(e.logos,'discover',return_value={'assets':[]}),patch.object(e.logos,'auto_video',return_value={'asset':crop}):e.logos.prepare(config,t,source)
        self.assertEqual(config['logo_resolution']['stage'],'video')

    def test_manual_selection_and_auto_off_are_respected(self):
        e,t,source=self.fixture()
        asset=e.logos.add('Radial',Image.new('RGBA',(300,120),'red'),'uploaded','manual fixture')
        e.logos.save({'brand':'Radial','selected':asset['id'],'confirmed':True})
        config={'brand_title':'Radial'}
        with patch.object(e.logos,'discover',side_effect=AssertionError('manual selection must win')):e.logos.prepare(config,t,source)
        self.assertEqual(config['brand_logo']['id'],asset['id'])
        e.logos.save({'auto_adopt':False})
        with patch.object(e.logos,'_legacy_prepare',return_value=config) as legacy:e.logos.prepare(config,t,source)
        legacy.assert_called_once()

    def test_media_kit_images_only_white_first_and_unsafe_rejected(self):
        def package(names):
            data=io.BytesIO()
            with zipfile.ZipFile(data,'w') as z:
                for name in names:
                    info=zipfile.ZipInfo();info.filename=name;info.orig_filename=name;z.writestr(info,b'image fixture')
            return data.getvalue()
        images=logos.media_images(package(['logo.eps','Logo-black.jpg','Logo-White.jpg']),'https://example.test/logo.zip')
        self.assertEqual(len(images),2);self.assertIn('White.jpg',images[0][1])
        for name in ['../escape.png','Z:/escape.png','folder\\escape.png']:
            with self.assertRaises(ValueError):logos.media_images(package([name]),'https://example.test/logo.zip')
        with self.assertRaises(ValueError):logos.media_images(b'PK\x03\x04broken','https://example.test/logo.zip')

    def test_chinese_only_drops_extra_original_keeps_product_names(self):
        srt='1\n00:00:00,000 --> 00:00:01,000\nWelcome to Radial\n欢迎了解 Radial PRO AV2\n'
        clean=chinese_only_srt(srt,['Radial'])
        self.assertNotIn('Welcome',clean);self.assertIn('Radial PRO AV2',clean)
        config={'brand_title':'Radial','product_title':'PRO AV2','subtitles_enabled':True,'subtitle_target':'zh','subtitle_srt':srt}
        ass=renderer.make_overlay(config,1);self.assertNotIn('Welcome',ass);self.assertIn('欢迎了解',ass)
        self.assertEqual(parse_srt(chinese_only_srt('1\n00:00:00,000 --> 00:00:01,000\nPRO AV2\n'))[0]['text'],'PRO AV2')
        with self.assertRaises(ValueError):chinese_only_srt('1\n00:00:00,000 --> 00:00:01,000\nWelcome to this video\n')

    @unittest.skipUnless(os.environ.get('PIANKE_REAL_AUTO_LOGO')=='1','opt-in public Radial kit + actual OCR/cutout/render')
    def test_real_radial_download_match_crop_and_render(self):
        e,t,source=self.fixture()
        subprocess.run([str(renderer.FFMPEG),'-v','error','-nostdin','-y','-f','lavfi','-i','color=c=0x203040:s=1280x720:r=30:d=2','-c:v','libx264','-pix_fmt','yuv420p',str(source)],check=True,timeout=30)
        config={'source':str(source),'brand_title':'Radial','product_title':'PRO AV2','description_lines':['无源立体声 DI 盒'],
                'allow_silent_output':True,'segments':[{'start':0,'end':2}],'output_dir':str(source.parent/'outputs'),
                'output_prefix':'auto_radial','subtitles_enabled':True,'subtitle_target':'zh',
                'subtitle_srt':'1\n00:00:00,000 --> 00:00:01,000\nThis is a product demo\n这是一段商品展示\n'}
        e.logos.prepare(config,t,source)
        self.assertEqual(config['logo_resolution']['status'],'matched',config['logo_resolution'])
        self.assertEqual(config['brand_logo']['kind'],'crop')
        with Image.open(config['brand_logo']['file']) as im:self.assertEqual(im.mode,'RGBA');self.assertEqual(im.getchannel('A').getextrema()[0],0)
        cfg=source.parent/'config.json';cfg.write_text(json.dumps(config,ensure_ascii=False,indent=2),encoding='utf8')
        self.assertEqual(renderer.render(cfg),0)
        output=next((source.parent/'outputs').glob('*.mp4'))
        subprocess.run([str(renderer.FFMPEG),'-v','error','-i',str(output),'-f','null','-'],check=True,timeout=30)
        subprocess.run([str(renderer.FFMPEG),'-v','error','-nostdin','-n','-ss','0.3','-i',str(output),'-frames:v','1',str(source.parent/'proof.jpg')],check=True,timeout=30)
        print('AUTO_LOGO_PROOF',source.parent,'LOGO',config['brand_logo']['file'])

    @unittest.skipUnless(os.environ.get('PIANKE_AUTO_LOGO_VIDEO'),'opt-in actual local-video fallback OCR')
    def test_real_source_video_fallback_without_web(self):
        import hashlib
        e,t,_=self.fixture();source=Path(os.environ['PIANKE_AUTO_LOGO_VIDEO'])
        before=hashlib.sha256(source.read_bytes()).hexdigest();t['brand']='Synido'
        config={'brand_title':'Synido'}
        with patch.object(e.logos,'discover',return_value={'assets':[]}),patch.object(e,'existing_source',return_value=source):e.logos.prepare(config,t,source)
        self.assertEqual(config['logo_resolution']['stage'],'video',config['logo_resolution'])
        self.assertEqual(config['brand_logo']['kind'],'crop')
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),before)
        print('VIDEO_LOGO_PROOF',config['brand_logo']['file'])

if __name__=='__main__':unittest.main()
