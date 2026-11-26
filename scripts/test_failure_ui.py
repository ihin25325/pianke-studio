"""Optional real-browser check; isolated board and simulated failure event only."""
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
import editor_server as app


class FailureBrowserTests(unittest.TestCase):
    def test_failure_stays_on_page_and_is_dismissible(self):
        node=os.environ.get('PIANKE_TEST_NODE')
        edge=Path(os.environ.get('ProgramFiles(x86)',''))/'Microsoft/Edge/Application/msedge.exe'
        if not node or not edge.is_file():self.skipTest('Set PIANKE_TEST_NODE and NODE_PATH for optional Playwright check')
        base=app.ROOT/'work/failure_ui_tests';base.mkdir(parents=True,exist_ok=True)
        e=app.Editor(Path(tempfile.mkdtemp(prefix='run_',dir=base))/'queue.json',start_worker=False)
        e.add({'text':'Neumann U87 Ai'});t=e.state['tasks'][0];e.update(t,status='failed',message='missing font.ttf')
        e.add({'text':'Shure SM58'})
        video=e.state['tasks'][-1];file=e.state_file.parent/'fixture.mp4';file.write_bytes(b'mp4 download fixture'*200)
        e.update(video,status='completed',output_file=str(file),output_url='/media/task/'+video['id']+'/fixture.mp4')
        server=ThreadingHTTPServer(('127.0.0.1',0),app.Handler);port=server.server_address[1]
        code=r'''
const {chromium}=require('playwright');
(async()=>{const browser=await chromium.launch({executablePath:process.argv[2],headless:true});
try{const page=await browser.newPage();let inject=false;
await page.route('**/api/products/*/image-fetch',route=>route.fulfill({json:{ok:true}}));
await page.route('**/api/board?*',async route=>{const response=await route.fetch();const data=await response.json();
data.failure_events=inject?[{task_id:'new-failure',product_id:data.task_map[Object.keys(data.task_map)[0]],title:'测试商品',diagnosis:{cause:'所选字体不完整',action:'请切换字体后重做',technical:'safe error',source:'local'}}]:[];
await route.fulfill({response,json:data});});
await page.goto(process.argv[1]);await page.waitForFunction(()=>state.data!==null);
const before=page.url();inject=true;await page.evaluate(()=>refresh());
await page.locator('#failure-notice').waitFor({state:'visible'});
if(!(await page.locator('#failure-notice').innerText()).includes('切换字体'))throw Error('Missing actionable error');
if(page.url()!==before)throw Error('Unexpected navigation');
await page.locator('#dismiss-failure').click();await page.evaluate(()=>refresh());
if(await page.locator('#failure-notice').isVisible())throw Error('Duplicate alert');
await page.evaluate(()=>openDetail(Object.values(state.data.task_map)[0]));
await page.locator('#detail-body .failure-notice').waitFor({state:'visible'});
console.log('PASS: failure notice, no redirect, deduplication, persistent detail');
await page.evaluate(()=>document.getElementById('detail-dialog').close());
const pending=page.waitForEvent('download');
await page.evaluate(()=>Downloads.prepare([Object.values(state.data.task_map)[1]]));
const download=await pending;
if(!download.suggestedFilename().endsWith('.mp4'))throw Error('Not an MP4 attachment');
if(await download.failure())throw Error('Browser download failed');
if((await page.locator('#export-jobs').innerText()).includes('ZIP'))throw Error('ZIP action still shown');
await page.evaluate(()=>Downloads.refresh());
if(!(await page.locator('#export-records').innerText()).includes('Shure'))throw Error('Receipt missing');
console.log('PASS: real browser direct MP4 batch attachment and receipt');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1;});
'''
        with patch.object(app,'EDITOR',e),patch.object(app,'PORT',port):
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:subprocess.run([node,'-e',code,f'http://127.0.0.1:{port}/',str(edge)],check=True,timeout=60)
            finally:server.shutdown();server.server_close();thread.join(3)

if __name__=='__main__':unittest.main()
