"""Workspace recommendations and keyboard/UI contracts without business data."""
import json
from pathlib import Path
import subprocess
import unittest
from html.parser import HTMLParser
from runtime_paths import node_executable

ROOT=Path(__file__).resolve().parents[1]

class Markup(HTMLParser):
    def __init__(self):
        super().__init__(); self.ids=[]; self.assets=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if 'id' in attrs:self.ids.append(attrs['id'])
        if tag in {'link','script'}:self.assets.append(attrs.get('href',attrs.get('src','')))

class WorkspaceTests(unittest.TestCase):
    def test_recommendations_prioritize_decisions_without_starting_jobs(self):
        node=node_executable()
        if not node:self.skipTest('Node unavailable')
        script='''const assert=require('node:assert/strict');
const {workspaceNextStep:next}=require(process.argv[1]);
assert.equal(next({counts:{}}).action,'import');
assert.equal(next({counts:{attention:2,review:4,todo:7}}).view,'attention');
assert.equal(next({counts:{review:4,working:1}}).view,'review');
assert.equal(next({counts:{working:1,todo:7}}).view,'working');
assert.equal(next({counts:{todo:7}}).view,'todo');
assert.equal(next({counts:{all:7,skipped:7}}).view,'done');
assert.equal(next({counts:{working:1,attention:2},paused:true}).view,'working');
const input={counts:{todo:3}};const before=JSON.stringify(input);next(input);assert.equal(JSON.stringify(input),before);
'''
        subprocess.run([node,'-e',script,str(ROOT/'web/workspace.js')],check=True,timeout=20)

    def test_markup_has_unique_ids_and_all_local_assets_exist(self):
        markup=Markup();markup.feed((ROOT/'web/board.html').read_text(encoding='utf-8'))
        self.assertEqual(len(markup.ids),len(set(markup.ids)))
        for asset in markup.assets:
            if asset.startswith('/web/'):self.assertTrue((ROOT/asset.lstrip('/')).is_file(),asset)
        self.assertTrue({'next-step-title','next-step-description','next-step-action','rows','bulk'}<=set(markup.ids))

    def test_javascript_syntax(self):
        node=node_executable()
        if not node:self.skipTest('Node unavailable')
        for name in ['board.js','workspace.js','studio.js']:
            subprocess.run([node,'--check',str(ROOT/'web'/name)],check=True,timeout=20)

    def test_smart_button_is_wired_for_bulk_and_single_item(self):
        html=(ROOT/'web/board.html').read_text(encoding='utf-8')
        board=(ROOT/'web/board.js').read_text(encoding='utf-8')
        studio=(ROOT/'web/studio.js').read_text(encoding='utf-8')
        self.assertIn('data-studio="bulk-smart"',html)
        self.assertIn('data-studio="render"',board)
        self.assertIn("name==='bulk-smart'",studio)
        self.assertIn("mode:'smart30',cover_enabled:false",studio)
        self.assertIn('consent_upload:true',studio)

if __name__=='__main__':unittest.main()
