"""Record the actual workbench in an isolated public-data-only project.

Requires Playwright in NODE_PATH, an installed Edge and local fonts/FFmpeg.
No real queue, credentials, source footage, cloud models or internet searches.
"""
import argparse
import csv
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import uuid
from PIL import Image,ImageDraw,ImageFont
import release_check
from runtime_paths import node_executable

ROOT=Path(__file__).resolve().parents[1]

SERVER=r"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'scripts'))
import editor_server as app
from http.server import ThreadingHTTPServer
app.PORT=int(sys.argv[1]);app.EDITOR=app.Editor()
server=ThreadingHTTPServer(('127.0.0.1',app.PORT),app.Handler)
try:server.serve_forever()
finally:app.EDITOR.stopping=True;app.EDITOR.wake.set();server.server_close()
"""

BROWSER=r'''
const {chromium}=require('playwright'),fs=require('fs'),path=require('path');
(async()=>{
 const [base,edge,folder]=process.argv.slice(1);const browser=await chromium.launch({executablePath:edge,headless:true});
 const context=await browser.newContext({viewport:{width:1600,height:1000},locale:'zh-CN',acceptDownloads:true});
 await context.route('**/*',r=>new URL(r.request().url()).origin===base?r.continue():r.abort());
 const page=await context.newPage();let active=false,tape;const events=[];let count=0;
 await page.addInitScript(()=>document.addEventListener('DOMContentLoaded',()=>{
  const style=document.createElement('style');style.textContent='html{padding-top:76px}aside.sidebar{top:76px;height:calc(100vh - 76px)}#demo-banner{position:fixed;top:0;left:0;right:0;height:76px;z-index:2147483647;box-sizing:border-box;padding:13px 28px;background:#121d3c;color:white;display:flex;align-items:center;justify-content:space-between;font-family:Microsoft YaHei,sans-serif}#demo-banner b{font-size:22px}#demo-banner small{display:block;font-size:12px;color:#c5d3ff;margin-top:5px}#label{font-size:16px;color:#e1e8ff}';document.head.append(style);
  const banner=document.createElement('div');banner.id='demo-banner';banner.innerHTML='<div><b>片刻 Studio · 新版工作台演示</b><small>虚构商品 · 真实界面与 FFmpeg 导出 · 本地手动流程，无付费 API</small></div><span id="label"></span>';document.body.append(banner);document.getElementById('label').textContent=sessionStorage.demoLabel||'01 / 导入商品';
 }));
 const hold=ms=>page.waitForTimeout(ms),label=async text=>{events.push({frame:count,label:text});await page.locator('#label').evaluate((e,t)=>{e.textContent=t;sessionStorage.demoLabel=t},text);console.log(text)};
 try{
  await page.goto(base+'/');const frame=page;await frame.locator('#rows').waitFor();
  active=true;tape=(async()=>{while(active){let start=Date.now();await page.screenshot({path:path.join(folder,'frames','frame_'+String(count++).padStart(6,'0')+'.jpg'),type:'jpeg',quality:82});await hold(Math.max(1,200-(Date.now()-start)))}})();
  await label('01 / 导入表格，先核对再建立待办');await hold(1800);
  await frame.locator('.workspace-topline [data-action="import"]').click();await hold(700);
  await frame.locator('#excel-file').setInputFiles(path.join(folder,'demo-products.csv'));
  await frame.locator('#commit-import').waitFor({state:'visible'});await frame.waitForFunction(()=>!document.getElementById('commit-import').disabled);
  await hold(1800);await frame.locator('#commit-import').click();await hold(1800);
  await page.screenshot({path:path.join(folder,'overview.png')});
  await label('02 / 画面比例、字体与字幕位置可调整');await frame.goto(base+'/typography');
  await frame.waitForFunction(()=>{const i=document.getElementById('preview-image');return !i.hidden&&i.naturalWidth>0},{},{timeout:60000});
  await frame.locator('#title-text').fill('AX100');await frame.locator('#description-text').fill('音频接口 · 虚构演示商品');
  await frame.locator('#output-ratio').selectOption('9:16');await hold(1800);
  await frame.locator('#output-ratio').selectOption('3:4');await frame.locator('#subtitle-preset').selectOption('780');await hold(1200);
  await frame.locator('#save-default').click();await frame.waitForFunction(()=>document.getElementById('save-state').textContent.includes('已保存'));
  await label('03 / 采用自制演示品牌标识，不冒充官方 Logo');await frame.goto(base+'/brand-assets');
  await frame.locator('#brand-name').fill('Demo');await frame.locator('#open-brand').click();await hold(700);
  await frame.locator('#upload').setInputFiles(path.join(folder,'demo-logo.png'));
  await frame.waitForFunction(()=>document.querySelectorAll('.asset-card').length>0);
  await frame.locator('.asset-card').first().click();await frame.locator('#confirmed').check();await frame.locator('#adopt').click();await hold(2000);
  await label('04 / 手动设置起止时间，真实生成新版本');await frame.goto(base+'/');
  await frame.locator('#rows tr').filter({hasText:'Demo AX100'}).locator('[data-action="detail"]').first().click();await frame.locator('#clip-start').waitFor();
  await frame.locator('#product-photo-upload').setInputFiles(path.join(folder,'product.png'));await hold(800);
  await frame.locator('#clip-start').fill('00:00');await frame.locator('#clip-end').fill('00:06');
  await frame.locator('#clip-start-slider').scrollIntoViewIfNeeded();await hold(1500);
  await frame.locator('#review-generate').click();await hold(1800);
  const started=Date.now();let completed;
  while(Date.now()-started<120000){const s=await (await context.request.get(base+'/api/state')).json();completed=s.tasks.find(t=>t.status==='completed');if(completed)break;const bad=s.tasks.find(t=>t.status==='failed'||t.status==='needs_review');if(bad)throw Error(bad.message);await hold(700)}
  if(!completed)throw Error('Actual render timed out');
  await frame.locator('#detail-dialog [data-close]').first().click();await frame.locator('#navigation [data-view="review"]').click();
  await frame.locator('#rows [data-action="detail"]').first().click();
  await label('05 / 核对成片；原片与旧版本不覆盖');
  const video=frame.locator('.video-panel video');await video.scrollIntoViewIfNeeded();await video.evaluate(v=>{v.muted=true;return v.play()});await hold(3500);
  await page.screenshot({path:path.join(folder,'result.png')});
  await label('06 / 直接下载 MP4，并保留下载记录');
  const promise=page.waitForEvent('download');await frame.locator('#detail-body [data-action="download-video"]').first().click();
  const download=await promise;await download.saveAs(path.join(folder,'downloaded.mp4'));
  await frame.locator('#detail-dialog [data-close]').first().click();await frame.locator('.sidebar .tool-nav[data-action="downloads"]').click();
  await frame.waitForFunction(()=>document.getElementById('export-records').textContent.includes('.mp4'));await hold(2600);
  await label('完成 / 独立示例数据 · 不调用云端 · 不上传真实素材');await hold(1800);
  fs.writeFileSync(path.join(folder,'recording.json'),JSON.stringify({frames:count,fps:5,events,actualRenderTask:completed.id,download:download.suggestedFilename(),externalRequestsBlocked:true},null,2));
 }finally{active=false;if(tape)await tape;await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
'''


def artwork(folder):
    """Original geometric illustration of a fictional audio interface, not a photo."""
    font_file=ROOT/'assets/fonts/Manrope/Manrope-Bold.ttf'
    if not font_file.is_file():font_file=ROOT/'assets/fonts/Oswald/Oswald-SemiBold.ttf'
    font=lambda size:ImageFont.truetype(str(font_file),size)
    im=Image.new('RGB',(1280,720),'#e9efff');d=ImageDraw.Draw(im)
    d.ellipse((760,-160,1440,520),fill='#dce5ff');d.ellipse((-160,400,400,960),fill='#d7e2ff')
    d.text((80,64),'PIANKE / PRODUCT DEMO',font=font(24),fill='#536da9')
    d.rounded_rectangle((172,268,1114,576),radius=42,fill='#b7c5e0')
    d.rounded_rectangle((150,238,1110,550),radius=42,fill='#192949',outline='#48628c',width=4)
    d.text((198,266),'DEMO   AX100',font=font(36),fill='white')
    for x in (248,430,612):
        d.ellipse((x-42,358,x+42,442),fill='#0e1730',outline='#617797',width=4)
        d.ellipse((x-25,375,x+25,425),fill='#263b60');d.line((x,380,x,392),fill='#a9bdf1',width=4)
    d.rounded_rectangle((766,346,1018,430),radius=12,fill='#0d1932')
    for i in range(12):d.rectangle((782+i*18,407-i%5*9,791+i*18,416),fill='#5cdbb9' if i<9 else '#eec15a')
    d.text((200,480),'USB AUDIO INTERFACE  /  FICTIONAL SAMPLE',font=font(21),fill='#b7caff')
    d.text((80,632),'Original illustration. No real brand or customer data.',font=font(21),fill='#536da9')
    im.save(folder/'product.png')
    logo=Image.new('RGBA',(720,180));ld=ImageDraw.Draw(logo)
    for i,h in enumerate((65,115,90)):ld.rounded_rectangle((20+i*32,90-h//2,40+i*32,90+h//2),radius=7,fill='#4165f5')
    ld.text((150,17),'DEMO',font=font(110),fill='white');logo.save(folder/'demo-logo.png')


def run():
    node=node_executable();edge=Path(os.environ.get('ProgramFiles(x86)',''))/'Microsoft/Edge/Application/msedge.exe'
    if not node or not edge.is_file():raise ValueError('Local Node, Playwright and Edge are required.')
    base=ROOT/'work/workbench_demo';base.mkdir(parents=True,exist_ok=True)
    folder=Path(tempfile.mkdtemp(prefix='run_',dir=base));clean=folder/'clean';clean.mkdir();(folder/'frames').mkdir()
    files,issues=release_check.audit()
    if issues:raise ValueError(str(issues))
    for source in files:
        target=clean/source.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    import product_render as renderer
    for source in {p for pair in renderer.PRIVATE_FONTS.values() for p in pair}:
        if source.is_file():
            target=clean/source.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    for name in ('ffmpeg.exe','ffprobe.exe'):
        target=clean/'tools/ffmpeg/bin'/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/'tools/ffmpeg/bin'/name,target)
    artwork(folder);source=clean/'sources/demo/source.mp4';source.parent.mkdir(parents=True)
    subprocess.run([str(renderer.FFMPEG),'-v','error','-nostdin','-n','-loop','1','-i',str(folder/'product.png'),'-f','lavfi','-i','sine=frequency=220:duration=6',
        '-t','6','-vf','zoompan=z=1.025:x=iw/2-iw/zoom/2:y=ih/2-ih/zoom/2:d=1:s=1280x720:fps=30','-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-af','volume=0.03',str(source)],check=True,timeout=60)
    import video_sources
    url='https://example.com/pianke-demo.mp4'
    source.with_name('source.info.json').write_text(json.dumps({'id':video_sources.source_key(url),'_workbench_source_id':video_sources.source_key(url),'_workbench_source_url':url,'title':'Fictional demo illustration','duration':6,'extractor':'local-synthetic'}),encoding='utf8')
    with (folder/'demo-products.csv').open('w',encoding='utf-8-sig',newline='') as handle:
        out=csv.writer(handle);out.writerow(['商品ID','商品名称','素材链接','需要制作'])
        for i,title in enumerate(['Demo AX100 音频接口','Demo MX200 动圈麦克风','Demo HP300 监听耳机']):out.writerow([100001+i,title,url,'是'])
    instance=uuid.uuid4().hex
    with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    base_url=f'http://127.0.0.1:{port}';opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with (folder/'server.log').open('w',encoding='utf8') as log:
        server=subprocess.Popen([sys.executable,'-X','utf8','-B','-c',SERVER,str(port)],cwd=clean,env={**os.environ,'PIANKE_LAUNCHER_ID':instance},stdout=log,stderr=log)
        try:
            for _ in range(100):
                try:
                    with opener.open(base_url+'/api/health',timeout=1) as response:
                        if json.load(response)['ok']:break
                except OSError:time.sleep(.2)
            else:raise ValueError('Isolated demo server failed to start.')
            subprocess.run([node,'-e',BROWSER,base_url,str(edge),str(folder)],check=True,timeout=300)
        finally:
            request=urllib.request.Request(base_url+'/api/launcher/stop',data=json.dumps({'instance':instance}).encode(),headers={'Origin':base_url,'Content-Type':'application/json'})
            try:
                with opener.open(request,timeout=5) as response:json.load(response)
                server.wait(timeout=15)
            except Exception:print('Demo server could not stop safely; isolated PID:',server.pid,flush=True)
    return encode(folder)


def encode(folder):
    import product_render as renderer
    folder=Path(folder).resolve();data=json.loads((folder/'recording.json').read_text(encoding='utf8'))
    font=ROOT/'assets/fonts/SourceHanSans/SourceHanSansCN-Regular.otf'
    filters=[];inputs=[]
    for i,event in enumerate(data['events']):
        start=event['frame']/data['fps'] if i else 0;end=(data['events'][i+1]['frame'] if i+1<len(data['events']) else data['frames'])/data['fps']
        banner=Image.new('RGB',(1600,76),'#121d3c');draw=ImageDraw.Draw(banner)
        draw.text((28,8),'片刻 Studio · 新版工作台演示',font=ImageFont.truetype(str(font),24),fill='white')
        draw.text((28,46),'虚构商品 · 真实界面与 FFmpeg 导出 · 本地手动流程，无付费 API',font=ImageFont.truetype(str(font),12),fill='#c5d3ff')
        face=ImageFont.truetype(str(font),16);width=draw.textlength(event['label'],font=face)
        draw.text((1572-width,23),event['label'],font=face,fill='#e1e8ff')
        file=folder/f'caption_{i}.png';banner.save(file);inputs.extend(['-i',str(file)])
        before='[0:v]' if i==0 else f'[s{i-1}]'
        filters.append(f"{before}[{i+1}:v]overlay=0:0:enable='gte(t,{start})*lt(t,{end})'[s{i}]")
    mp4=folder/'pianke-studio-demo-final.mp4'
    subprocess.run([str(renderer.FFMPEG),'-v','error','-nostdin','-n','-framerate','5','-i',str(folder/'frames/frame_%06d.jpg'),*inputs,'-filter_complex',';'.join(filters),'-map',f'[s{len(data["events"])-1}]','-c:v','libx264','-preset','slow','-crf','28','-r','30','-pix_fmt','yuv420p','-movflags','+faststart',str(mp4)],check=True,timeout=240)
    subprocess.run([str(renderer.FFMPEG),'-v','error','-i',str(mp4),'-f','null','-'],check=True,timeout=60)
    gif=folder/'pianke-studio-demo-final.gif'
    subprocess.run([str(renderer.FFMPEG),'-v','error','-nostdin','-n','-i',str(mp4),'-filter_complex','fps=4,scale=880:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle','-loop','0',str(gif)],check=True,timeout=120)
    data.update(mp4=str(mp4),gif=str(gif),full_decode=True,api_calls=0,private_data_used=False)
    (folder/'final_proof.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8');print('WORKBENCH_DEMO',folder,flush=True)
    return folder


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--encode',type=Path,help='Encode previously captured demo frames without recording again.')
    args=parser.parse_args()
    encode(args.encode) if args.encode else run()
