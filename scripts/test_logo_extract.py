"""Logo cutout preserves originals and refuses uncertain backgrounds/brands."""
import unittest
from PIL import Image,ImageDraw
from logo_extract import locate,matte,crop_wordmark

class LogoExtractionTests(unittest.TestCase):
    def test_brand_match_and_adjacent_chinese_wordmark(self):
        im=Image.new('RGB',(600,400),'white')
        rows=[([[20,20],[180,20],[180,80],[20,80]],'Synido',.98),
              ([[200,20],[360,20],[360,80],[200,80]],'森林岛',.95),
              ([[20,300],[500,300],[500,340],[20,340]],'Subscribe channel',.99)]
        rect=locate(im,'Synido',rows)
        self.assertLess(rect[0],20);self.assertGreater(rect[2],360);self.assertLess(rect[3],110)
        with self.assertRaises(ValueError):locate(im,'Neumann',rows)
        with self.assertRaises(ValueError):locate(im,'AB',rows)
        bilingual=[([[20,20],[400,20],[400,100],[20,100]],'Synido森林岛',.99),
                   ([[50,250],[400,250],[400,300],[50,300]],'Synido森林岛SW100',.99)]
        self.assertLess(locate(im,'Synido',bilingual)[3],150)

    def test_flat_background_soft_edges_color_and_transparency(self):
        im=Image.new('RGBA',(100,60),'white');draw=ImageDraw.Draw(im)
        draw.rectangle((20,15,80,45),fill=(220,30,30,255))
        original=im.tobytes();out=matte(im)
        self.assertEqual(im.tobytes(),original)
        self.assertEqual(out.size,(61,31));self.assertGreater(out.getpixel((20,10))[0],200)
        grey=Image.new('RGB',(60,60),'white');d=ImageDraw.Draw(grey);d.rectangle((10,10,50,50),fill=(120,120,120))
        d.rectangle((15,15,45,45),fill='black')
        result=matte(grey)
        self.assertTrue(0<result.getpixel((0,0))[3]<255)

    def test_reject_blank_and_complex_background(self):
        with self.assertRaises(ValueError):matte(Image.new('RGB',(100,50),'white'))
        with self.assertRaises(ValueError):matte(Image.new('RGB',(100,50),(90,120,70)))

    def test_standalone_logo_keeps_graphic_and_tagline_outside_ocr(self):
        image=Image.new('RGB',(600,240),'black');draw=ImageDraw.Draw(image)
        draw.ellipse((10,20,180,220),outline='red',width=5);draw.rectangle((200,60,580,150),fill='white')
        draw.rectangle((200,175,580,190),fill='red')
        rows=[([[200,60],[580,60],[580,150],[200,150]],'Radial',.99)]
        result=crop_wordmark(image,'Radial',rows,whole_asset=True)
        self.assertGreater(result.width,550);self.assertGreater(result.height,190)

if __name__=='__main__':unittest.main()
