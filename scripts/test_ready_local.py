"""Ready preview packaging must verify dependencies and reject injected paths."""
import base64
import csv
import hashlib
import io
from pathlib import Path
import tempfile
import unittest
import build_ready_local as ready


class ReadyLocalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder=ready.build.ROOT/'work/ready_local_tests';folder.mkdir(parents=True,exist_ok=True)
        cls.root=Path(tempfile.mkdtemp(prefix='run_',dir=folder))

    def fixture(self,name):
        root=self.root/name;record=root/'demo-1.dist-info/RECORD';record.parent.mkdir(parents=True)
        file=root/'demo.py';file.write_bytes(b'fixture')
        sha=base64.urlsafe_b64encode(hashlib.sha256(file.read_bytes()).digest()).decode().rstrip('=')
        out=io.StringIO();csv.writer(out).writerows([['demo.py','sha256='+sha,'7'],['demo-1.dist-info/RECORD','','']])
        record.write_text(out.getvalue(),encoding='utf8');return root,file,record

    def test_record_hashes_and_reject_tamper(self):
        root,file,record=self.fixture('valid')
        self.assertEqual(set(ready.vision_files(root)),{file,record})
        file.write_bytes(b'tampered')
        with self.assertRaises(ValueError):ready.vision_files(root)

    def test_injected_drive_paths_and_missing_record(self):
        for i,name in enumerate(['Z:/private','..\\private']):
            root,file,record=self.fixture('unsafe'+str(i));record.write_text(name+',,\n',encoding='utf8')
            with self.assertRaises(ValueError):ready.vision_files(root)
        with self.assertRaises(ValueError):ready.vision_files(self.root/'absent')

if __name__=='__main__':unittest.main()
