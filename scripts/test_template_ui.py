"""Optional real browser template save/reload and responsive preview test."""
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
import editor_server as app


class TemplateBrowserTests(unittest.TestCase):
    def test_template_preview_ratio_save_and_mobile(self):
        node=os.environ.get('PIANKE_TEST_NODE');edge=Path(os.environ.get('ProgramFiles(x86)',''))/'Microsoft/Edge/Application/msedge.exe'
        if not node or not edge.is_file():self.skipTest('Optional Playwright: set PIANKE_TEST_NODE/NODE_PATH')
        folder=app.ROOT/'work/template_ui_tests';folder.mkdir(parents=True,exist_ok=True)
        root=Path(tempfile.mkdtemp(prefix='run_',dir=folder));e=app.Editor(root/'queue.json',start_worker=False)
        e.sample=dict(e.sample,source='work/nonexistent-template-demo.mp4')
        server=ThreadingHTTPServer(('127.0.0.1',0),app.Handler);port=server.server_address[1]
        code=r'''
const {chromium}=require('playwright');
(async()=>{const browser=await chromium.launch({executablePath:process.argv[2],headless:true});try{
const page=await browser.newPage({viewport:{width:1440,height:1000}});await page.goto(process.argv[1]+'/typography');
await page.waitForFunction(()=>{const i=document.getElementById('preview-image');return i.complete&&i.naturalWidth>0&&!i.hidden;},{},{timeout:45000});
if(!(await page.locator('#preview-help').innerText()).includes('示意画面'))throw Error('Missing honest placeholder notice');
await page.locator('#output-ratio').selectOption('1:1');await page.locator('#video-fit').selectOption('cover');
await page.waitForFunction(()=>{const i=document.getElementById('preview-image');return i.naturalWidth===1080&&i.naturalHeight===1080;},{},{timeout:45000});
await page.locator('#save-default').click();await page.waitForFunction(()=>document.getElementById('save-state').textContent.includes('已保存为默认'));
await page.reload();await page.waitForFunction(()=>document.getElementById('output-ratio').value==='1:1');
if(await page.locator('#video-fit').inputValue()!=='cover')throw Error('Fit not persisted');
await page.waitForFunction(()=>{const i=document.getElementById('preview-image');return i.naturalWidth===1080&&i.naturalHeight===1080&&!i.hidden;});
await page.evaluate(()=>scrollTo(0,0));
await page.screenshot({path:process.argv[3]+'/desktop.png',fullPage:true});
await page.setViewportSize({width:390,height:844});await page.screenshot({path:process.argv[3]+'/mobile.png',fullPage:true});
if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw Error('Mobile horizontal overflow');
if(await page.locator('#subtitle-target').inputValue()!=='zh')throw Error('Chinese must be the default target');
if(!(await page.locator('#subtitle-target option[value="zh"]').textContent()).includes('仅中文'))throw Error('Chinese-only label missing');
await page.goto(process.argv[1]+'/brand-assets');await page.locator('#auto-adopt').waitFor();
await page.waitForFunction(()=>document.getElementById('auto-adopt').checked===true);
await page.locator('#auto-adopt').uncheck();await page.waitForFunction(()=>!document.getElementById('auto-adopt').disabled);
await page.reload();await page.waitForFunction(()=>document.getElementById('status').textContent.includes('素材库已就绪'));
if(await page.locator('#auto-adopt').isChecked())throw Error('Automatic-logo opt-out not persisted');
console.log('PASS: preview fallback, ratio/fit save-reload, shared navigation, responsive layout');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1;});
'''
        with patch.object(app,'EDITOR',e),patch.object(app,'PORT',port),patch.object(app,'STYLE_FILE',root/'style.json'):
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:subprocess.run([node,'-e',code,f'http://127.0.0.1:{port}',str(edge),str(root)],check=True,timeout=100)
            finally:server.shutdown();server.server_close();thread.join(3)
        print('TEMPLATE_UI_PROOF',root)

if __name__=='__main__':unittest.main()
