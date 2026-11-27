import json
import unittest
import tempfile
from pathlib import Path
from PIL import Image,ImageDraw
from unittest.mock import patch
from logo_image_search import image_urls,search,provider_download
from brand_logos import candidates


class ImageSearchTests(unittest.TestCase):
    def test_google_original_links_metadata_dedupe_no_thumbnails(self):
        text='<a href="/imgres?imgurl=https%3A%2F%2Fexample.com%2Flogo.png&amp;imgrefurl=x">logo</a>'
        text+='["https://example.com/logo.png",900,400] ["https://encrypted-tbn0.gstatic.com/a",300,80]'
        text+='["https://example.com/other.png?x=1\\u0026y=2",800,240]'
        self.assertEqual(image_urls(text,'google'),['https://example.com/logo.png','https://example.com/other.png?x=1&y=2'])

    def test_bing_metadata_and_bad_results(self):
        self.assertEqual(image_urls('<a m="{&quot;murl&quot;:&quot;https://example.com/logo.jpg&quot;}">','bing'),['https://example.com/logo.jpg'])
        self.assertEqual(image_urls('<html>captcha</html>','google'),[])
        self.assertEqual(image_urls('["http://127.0.0.1/logo.png",800,500]','google'),[])

    def test_google_first_and_explicit_provider_fallback(self):
        with patch('logo_image_search.provider_download',return_value=(b'[["https://example.com/logo.png",800,300]]','google','text/html')) as fetch:
            result=search('Synido');self.assertEqual(result['provider'],'google')
            self.assertIn('Synido%20logo',fetch.call_args[0][0]);self.assertEqual(fetch.call_count,1)
        with patch('logo_image_search.provider_download',side_effect=[(b'captcha','google','text/html'),(b'<a m="{&quot;murl&quot;:&quot;https://example.com/logo.png&quot;}">','bing','text/html')]):
            result=search('Synido');self.assertEqual(result['provider'],'bing');self.assertIn('google',result['errors'][0])

    def test_proxy_access_not_available_to_arbitrary_domains(self):
        for url in ['https://127.0.0.1/logo.png','https://untrusted.example/logo.png','https://www.google.com.evil.test/logo.png']:
            with self.assertRaises(ValueError):provider_download(url)

    def test_shopify_logo_itemprop_without_alt_is_found(self):
        result=candidates('<img itemprop="logo" alt="" src="//www.synido.com/cdn/shop/files/brand.png">','https://www.synido.com/')
        self.assertEqual(result,[{'url':'https://www.synido.com/cdn/shop/files/brand.png','official_logo':True}])

    def test_white_transparent_artwork_ocr_uses_contrast_preserves_original(self):
        from logo_extract import checked_asset
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/'white.png';image=Image.new('RGBA',(300,100))
            ImageDraw.Draw(image).rectangle((30,20,270,80),fill='white');image.save(file)
            def ocr(view):
                return [] if view.getpixel((0,0))==(255,255,255) else [[[[30,20],[270,20],[270,80],[30,80]],'Synido',.99]]
            with patch('logo_extract.ocr_engine',return_value=ocr):result=checked_asset(file,'Synido')
            import base64,io
            with Image.open(io.BytesIO(base64.b64decode(result['png']))) as cutout:
                self.assertEqual(cutout.getpixel((0,0)),(255,255,255,255))
            self.assertTrue(result['match_verified'])


if __name__=='__main__':unittest.main()
