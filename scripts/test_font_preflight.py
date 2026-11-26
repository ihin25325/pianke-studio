"""Missing fonts must fail before tasks, model calls or media inspection."""
from pathlib import Path
import tempfile
import copy
import json
import unittest
from unittest.mock import patch
import product_render as renderer
import editor_server as app
from typography import DEFAULT_STYLE

class FontPreflightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder=app.ROOT/'work/font_preflight_tests';folder.mkdir(parents=True,exist_ok=True)
        cls.root=Path(tempfile.mkdtemp(prefix='run_',dir=folder))

    def test_missing_font_message_and_complete_font(self):
        file=self.root/'present.ttf';file.write_bytes(b'fixture')
        style={**DEFAULT_STYLE,'brand_font':'Bebas Neue','title_font':'Bebas Neue'}
        with patch.dict(renderer.PRIVATE_FONTS,{'bebas neue':(self.root/'missing.ttf',)*2}):
            with self.assertRaisesRegex(ValueError,'Bebas Neue'):renderer.validate_style_fonts(style)
        with patch.dict(renderer.PRIVATE_FONTS,{'bebas neue':(file,)*2}):renderer.validate_style_fonts(style)

    def test_queue_and_process_refuse_before_search_or_paid_work(self):
        e=app.Editor(self.root/'queue.json',start_worker=False)
        e.board.paste({'text':'AUDOTA AME-100 | 综合效果器 | https://www.youtube.com/watch?v=2A0MBnq5ey0'})
        product=e.state['products'][0];e.typography={**DEFAULT_STYLE,'title_font':'Bebas Neue'}
        count=len(e.state['tasks'])
        with patch.dict(renderer.PRIVATE_FONTS,{'bebas neue':(self.root/'absent.ttf',)*2}):
            with self.assertRaisesRegex(ValueError,'字体尚未安装'):e.board.new_task(product)
            self.assertEqual(len(e.state['tasks']),count)
            with patch.object(e,'search',side_effect=AssertionError('must not search')):
                with self.assertRaisesRegex(ValueError,'字体尚未安装'):
                    e.process({'id':'test','status':'queued','typography':e.typography})

    def test_missing_font_does_not_replace_style_or_enqueue_edited_copy(self):
        e=app.Editor(self.root/'style_queue.json',start_worker=False)
        style={**DEFAULT_STYLE,'title_font':'Bebas Neue'}
        before=copy.deepcopy(e.typography)
        with patch.dict(renderer.PRIVATE_FONTS,{'bebas neue':(self.root/'absent.ttf',)*2}):
            with patch.object(app,'STYLE_FILE',self.root/'must-not-write.json'):
                with self.assertRaisesRegex(ValueError,'Bebas Neue'):e.save_typography({'style':style})
                self.assertFalse(app.STYLE_FILE.exists())
            with self.assertRaisesRegex(ValueError,'Bebas Neue'):e.edited_copy('missing',{'style':style})
        self.assertEqual(e.typography,before)
        self.assertEqual(e.state['tasks'],[])

    def test_missing_snapshot_font_refuses_redo_and_generate_atomically(self):
        e=app.Editor(self.root/'redo_queue.json',start_worker=False)
        e.add({'text':'Neumann U87 Ai | 麦克风 | https://youtu.be/FlT0bAc9Xp4'})
        task=e.state['tasks'][0];task.update(status='failed',typography={**DEFAULT_STYLE,'title_font':'Bebas Neue'})
        product=e.board.product(task['board_product_id']);before=copy.deepcopy(e.state)
        clip={'source_url':task['selected_url'],'start':0,'end':20}
        with patch.dict(renderer.PRIVATE_FONTS,{'bebas neue':(self.root/'absent.ttf',)*2}):
            with self.assertRaisesRegex(ValueError,'Bebas Neue'):e.board.redo(product['id'],{})
            with patch.object(e.board,'validated_clip',return_value=clip):
                with self.assertRaisesRegex(ValueError,'Bebas Neue'):e.board.generate(product['id'],clip)
        self.assertEqual(e.state,before)

    def test_renderer_refuses_before_media_probe(self):
        config=self.root/'missing_font.json'
        config.write_text(json.dumps({'typography':{**DEFAULT_STYLE,'title_font':'Bebas Neue'}}),encoding='utf8')
        with patch.dict(renderer.PRIVATE_FONTS,{'bebas neue':(self.root/'absent.ttf',)*2}),patch.object(renderer,'probe',side_effect=AssertionError('must not probe')):
            with self.assertRaisesRegex(ValueError,'Bebas Neue'):renderer.render(config)

if __name__=='__main__':unittest.main()
