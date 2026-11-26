"""No live API calls; failures must remain actionable even offline."""
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
import editor_server as app
import api_connections as api
from failure_diagnosis import explain,redact


class DiagnosisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base=app.ROOT/'work/failure_tests';base.mkdir(parents=True,exist_ok=True)
        cls.root=Path(tempfile.mkdtemp(prefix='run_',dir=base))

    def editor(self):return app.Editor(self.root/self._testMethodName/'queue.json',start_worker=False)

    def test_known_causes_and_redaction(self):
        for message,code in [('missing font.ttf','font'),('起止时间超出原片','range'),('no space left','space'),('Permission denied','permission'),('DeepSeek 401','api'),('疑似水印','quality'),('下载失败 403','source'),('ffmpeg invalid data','media'),('unexpected widget','unknown')]:
            with self.subTest(code=code):self.assertEqual(explain(message)['code'],code)
        raw=redact('Bearer secret-value sk-local-test-not-valid-network https://example.test/?token=private user@example.test "Z:\\private\\file.mp4"')
        for secret in ('secret-value','sk-local','example.test','private','Z:'):self.assertNotIn(secret,raw)

    def test_events_and_detail_survive_refresh(self):
        e=self.editor();e.add({'text':'Neumann U87 Ai'});task=e.state['tasks'][0]
        e.update(task,status='failed',message='missing font.ttf')
        self.assertEqual(e.board.detail(task['board_product_id'])['product']['diagnosis']['code'],'font')
        events=e.board.snapshot({})['failure_events'];self.assertEqual(events[-1]['task_id'],task['id'])
        e=app.Editor(e.state_file,start_worker=False)
        self.assertEqual(e.state['tasks'][0]['diagnosis']['code'],'font')

    def connected(self,e):
        e.connections.save({'api_key':'sk-local-test-not-valid-network'})
        with patch.object(api,'request_json',return_value={'data':[{'id':api.MODEL,'input_modalities':['text','image']}]}):e.connections.check()
        e.connections.save({'enabled':True,'consent_upload':True})

    def test_cloud_text_only_limit_ledger_and_offline(self):
        e=self.editor();d=explain('unexpected widget')
        with patch.object(api,'request_json') as request:
            self.assertEqual(e.connections.explain_failure(d),d);request.assert_not_called()
        self.connected(e)
        response={'choices':[{'message':{'content':json.dumps({'cause':'可能是编码参数不兼容','action':'换素材后重试'})}}], 'usage':{'total_tokens':55}}
        with patch.object(api,'request_json',return_value=response) as request:
            result=e.connections.explain_failure(d)
            self.assertEqual(result['source'],'deepseek');self.assertEqual(request.call_count,1)
            body=request.call_args.args[2];self.assertEqual(body['max_tokens'],450)
            self.assertNotIn('image_url',json.dumps(body));self.assertNotIn('product',json.dumps(body))
        self.assertEqual(e.connections.ledger()[-1]['job'],'failure-diagnosis')
        self.assertEqual(e.connections.ledger()[-1]['usage']['total_tokens'],55)
        with patch.object(api,'request_json',side_effect=ValueError('offline')) as request:
            with self.assertRaises(ValueError):e.connections.explain_failure(d)
            self.assertEqual(request.call_count,1)
        self.assertEqual(e.connections.ledger()[-1]['status'],'failed')

    def test_worker_explains_unknown_but_known_error_never_spends(self):
        for message,expected in [('unexpected widget',True),('missing font.ttf',False)]:
            e=self.editor();e.state['tasks']=[];e.add({'text':'Neumann U87 Ai'})
            def fail(task):e.stopping=True;raise RuntimeError(message)
            with patch.object(e,'process',side_effect=fail),patch.object(e.connections,'policy',return_value={'enabled':True}),patch.object(e.connections,'explain_failure',side_effect=ValueError('offline')) as cloud:
                thread=threading.Thread(target=e.worker);thread.start();thread.join(5)
                self.assertFalse(thread.is_alive());self.assertEqual(cloud.called,expected)
            task=e.state['tasks'][0];self.assertEqual(task['status'],'failed');self.assertTrue(task['diagnosis']['cause'])

if __name__=='__main__':unittest.main()
