'use strict';
(()=>{
  const el=id=>document.getElementById(id),escape=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  let state=null,selected=null,image=null,drag=null,rect=[0,0,1,1];const canvas=el('crop-canvas'),ctx=canvas.getContext('2d');
  const name=()=>el('brand-name').value.trim(),key=s=>String(s).toLowerCase().replace(/[^a-z0-9\u3400-\u9fff]/g,'');
  const entry=()=>state?.brands.find(b=>[b.name,...b.aliases].some(v=>key(v)===key(name())));
  function message(text,error=false){el('status').textContent=text;el('status').classList.toggle('error',error);}
  async function api(path,value,extra){const r=await fetch(path,extra||(value===undefined?{cache:'no-store'}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(value)}));const v=await r.json();if(!r.ok||v.error)throw Error(v.error||'操作失败');return v;}
  async function run(button,fn){if(button.disabled)return;button.disabled=true;try{await fn();}catch(e){message(e.message,true);}finally{button.disabled=false;}}
  function draw(){ctx.clearRect(0,0,canvas.width,canvas.height);if(!image)return;ctx.drawImage(image,0,0);const [x,y,w,h]=rect;ctx.strokeStyle='#ee6259';ctx.lineWidth=Math.max(2,canvas.width/400);ctx.strokeRect(x*canvas.width,y*canvas.height,w*canvas.width,h*canvas.height);}
  function fillRect(){['x','y','w','h'].forEach((k,i)=>el('crop-'+k).value=Math.round(rect[i]*10000)/100);draw();}
  async function choose(asset){selected=asset;rect=[0,0,1,1];el('confirmed').checked=false;el('selected-info').textContent=asset?`${asset.kind==='generated'?'非官方文字字标':asset.approved?'已确认素材':'候选待确认'} · ${asset.width}×${asset.height} · 来源：${asset.source}`:'请选择素材。';document.querySelectorAll('[data-asset]').forEach(b=>b.classList.toggle('active',b.dataset.asset===asset?.id));if(!asset){image=null;draw();return;}const next=new Image();next.onload=()=>{if(selected?.id!==asset.id)return;image=next;canvas.width=next.naturalWidth;canvas.height=next.naturalHeight;fillRect();};next.src=asset.url;}
  function paint(){const b=entry();el('assets-heading').textContent=(b?.name||name()||'品牌')+' 的素材';el('aliases').value=b?.aliases.join(', ')||'';el('assets').innerHTML=(b?.assets||[]).slice().reverse().map(a=>`<button class="asset-card" data-asset="${a.id}"><span class="checker"><img src="${a.url}" alt="${escape(b.name)} Logo 候选"></span><strong>${a.id===b.selected?'✓ 当前采用 · ':''}${a.kind==='generated'?'自动生成文字字标（非官方）':a.kind==='video_frame'?'原片截图，待框选':a.kind==='crop'?'裁剪候选':a.kind==='web'?'网页原版候选':'上传图片'}</strong><small>${a.width} × ${a.height} · ${a.approved?'已确认 / 本地生成':'待核对品牌与使用权限'}</small><small>${escape(a.source)}</small></button>`).join('')||'<p class="hint">还没有素材。可以自动找图、上传、视频截帧，或本地生成字标。</p>';document.querySelectorAll('[data-asset]').forEach(button=>button.addEventListener('click',()=>choose(b.assets.find(a=>a.id===button.dataset.asset))));const current=b?.assets.find(a=>a.id===selected?.id)||b?.assets.find(a=>a.id===b.selected)||b?.assets.at(-1);choose(current||null);}
  async function load(){state=await api('/api/brand-logos');el('logos-enabled').checked=state.enabled;el('fallback-enabled').checked=state.fallback;el('auto-find').checked=state.auto_find;el('brand-list').innerHTML=state.brands.map(b=>`<option value="${escape(b.name)}"></option>`).join('');const urls=new Set();el('source-task').innerHTML=state.sources.filter(s=>{if(urls.has(s.url))return false;urls.add(s.url);return true;}).map(s=>`<option value="${s.task_id}">${escape(s.label)} · ${escape(s.url)}</option>`).join('');paint();}
  el('open-brand').addEventListener('click',()=>{selected=null;paint();});
  el('auto-find').addEventListener('change',()=>message('自动找官网候选开关尚未保存，请点击“保存开关”。'));
  el('save-global').addEventListener('click',e=>run(e.currentTarget,async()=>{const r=await api('/api/brand-logos/settings',{enabled:el('logos-enabled').checked,fallback:el('fallback-enabled').checked,auto_find:el('auto-find').checked});message(r.message);await load();}));
  el('find').addEventListener('click',e=>run(e.currentTarget,async()=>{message('正在搜索“'+name()+' logo”原图并校验抠图；Google 不可用时尝试备用搜索与官网，请稍候…');const r=await api('/api/brand-logos/find',{brand:name(),url:el('source-url').value.trim(),image_search:true});selected=null;await load();message(r.message);}));
  el('generate').addEventListener('click',e=>run(e.currentTarget,async()=>{const r=await api('/api/brand-logos/generate',{brand:name()});await load();await choose(r.asset);message(r.message);}));
  el('upload-button').addEventListener('click',()=>el('upload').click());
  el('upload').addEventListener('change',e=>run(el('upload-button'),async()=>{const file=e.target.files[0];if(!file)return;if(file.size>8*1024*1024)throw Error('图片超过 8 MB。');const r=await api('/api/brand-logos/upload',undefined,{method:'POST',headers:{'Content-Type':'application/octet-stream','X-Brand-Name':encodeURIComponent(name())},body:file});await load();await choose(r.asset);el('upload').value='';message('图片已保存为候选。可以框选与去边缘背景，再核对采用。');}));
  el('get-frame').addEventListener('click',e=>run(e.currentTarget,async()=>{message('正在从已下载原片截帧，不下载新视频、不调用模型…');const r=await api('/api/brand-logos/frame',{brand:name(),task_id:el('source-task').value,time:el('frame-time').value});await load();await choose(r.asset);message(r.message);}));
  const videoLogo=document.createElement('button');videoLogo.id='auto-video-logo';videoLogo.textContent='自动扫描原片并抠 Logo';videoLogo.type='button';el('get-frame').after(videoLogo);
  videoLogo.addEventListener('click',()=>run(videoLogo,async()=>{message('正在本地扫描原片、匹配品牌并去底，可能需要 1–3 分钟…');const result=await api('/api/brand-logos/auto-video',{brand:name(),task_id:el('source-task').value});await load();await choose(result.asset);message(result.message);}));
  el('crop').addEventListener('click',e=>run(e.currentTarget,async()=>{if(!selected)throw Error('先选择一张候选图。');const r=await api('/api/brand-logos/crop',{brand:name(),asset_id:selected.id,rect,background:el('background').value});await load();await choose(r.asset);message(r.message);}));
  for(const [id,label,manual] of [['auto-cutout','自动定位品牌并抠透明 Logo',false],['rect-cutout','抠出框选区域（透明底）',true]]){
    const button=document.createElement('button');button.id=id;button.textContent=label;button.type='button';
    el('crop').before(button);
    button.addEventListener('click',()=>run(button,async()=>{
      if(!selected)throw Error('请先上传截图或截取原片画面，并选择素材。');
      message(manual?'正在提取框选区域…':'正在本地识别品牌并定位 Logo，可能需要约一分钟…');
      const result=await api('/api/brand-logos/auto-crop',{brand:name(),asset_id:selected.id,...(manual?{rect}: {})});
      await load();await choose(result.asset);message(result.message);
    }));
  }
  el('save-aliases').addEventListener('click',e=>run(e.currentTarget,async()=>{const r=await api('/api/brand-logos/settings',{brand:name(),aliases:el('aliases').value.split(/[,，\n]/).map(s=>s.trim()).filter(Boolean)});await load();message(r.message);}));
  el('adopt').addEventListener('click',e=>run(e.currentTarget,async()=>{if(!selected)throw Error('请先选择一个素材。');if(selected.kind!=='generated'&&!el('confirmed').checked)throw Error('请先核对品牌与使用权限，并勾选确认。');const r=await api('/api/brand-logos/settings',{brand:name(),selected:selected.id,confirmed:el('confirmed').checked});await load();message(r.message+' 可到文字编辑页调整品牌大小和位置。');}));
  el('text-only').addEventListener('click',e=>run(e.currentTarget,async()=>{const r=await api('/api/brand-logos/settings',{brand:name(),selected:''});await load();message(r.message+' 注意：全局自动字标回退开启时，下次仍会生成字标；要恢复纯文字请关闭全局 Logo。');}));
  for(const id of ['x','y','w','h'])el('crop-'+id).addEventListener('input',()=>{rect=['x','y','w','h'].map(k=>Number(el('crop-'+k).value)/100);draw();});
  const point=e=>{const b=canvas.getBoundingClientRect();return [Math.min(1,Math.max(0,(e.clientX-b.left)/b.width)),Math.min(1,Math.max(0,(e.clientY-b.top)/b.height))];};
  canvas.addEventListener('pointerdown',e=>{if(!image)return;drag=point(e);canvas.setPointerCapture(e.pointerId);});
  canvas.addEventListener('pointermove',e=>{if(!drag)return;const p=point(e);rect=[Math.min(drag[0],p[0]),Math.min(drag[1],p[1]),Math.max(.001,Math.abs(drag[0]-p[0])),Math.max(.001,Math.abs(drag[1]-p[1]))];fillRect();});
  canvas.addEventListener('pointerup',()=>{drag=null;});
  el('auto-find').closest('p').insertAdjacentHTML('afterend','<p class="hint"><label class="toggle"><input type="checkbox" id="auto-adopt"> 智能剪辑自动校验、抠图并采用匹配 Logo</label> 开关即保存。会查官网／公开搜索并扫描原片；仅名称匹配通过才采用，不代表版权授权。找不到时保留有标记的非官方文字字标。</p>');
  el('auto-adopt').addEventListener('change',async()=>{const input=el('auto-adopt'),value=input.checked;input.disabled=true;try{await api('/api/brand-logos/settings',{auto_adopt:value});message(value?'已开启：智能剪辑自动找图、校验品牌并贴入。':'已关闭自动采用；仍可手动确认候选。');}catch(e){input.checked=!value;message(e.message,true);}finally{input.disabled=false;}});
  load().then(()=>{el('auto-adopt').checked=state.auto_adopt;message('素材库已就绪。智能剪辑可自动查找并校验 Logo；不匹配时明确回退，原片与原图不变。');}).catch(e=>message(e.message,true));
})();
