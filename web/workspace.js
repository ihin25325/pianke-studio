'use strict';
// Pure decision function is also exercised with Node in the regression suite.
function workspaceNextStep(data){
  const counts=data.counts||{};
  if(data.paused&&(counts.working||0)>0)return {title:'队列已暂停',description:'继续队列后，等待中的商品会按顺序处理。',label:'查看处理中 →',view:'working'};
  if((counts.attention||0)>0)return {title:`${counts.attention} 个商品需要你处理`,description:'核对素材型号，或查看失败原因后重做。',label:'去处理 →',view:'attention'};
  if((counts.review||0)>0)return {title:`${counts.review} 个成片等待验收`,description:'检查画面、标题和字幕，确认后再批量下载。',label:'验收成片 →',view:'review'};
  if((counts.working||0)>0)return {title:'视频正在制作中',description:'可以继续整理下一批商品，进度会自动更新。',label:'查看进度 →',view:'working'};
  if((counts.todo||0)>0)return {title:'下一批商品已就绪',description:'勾选商品批量制作；也可以先抓取素材链接，逐条核对。',label:'查看待制作 →',view:'todo'};
  if((counts.all||0)>0)return {title:'本批商品已归档',description:'归档包括成片和免制作商品，可查看记录或导入下一批。',label:'查看归档 →',view:'done'};
  return {title:'导入你的第一批商品',description:'支持 Excel 表格，也可以直接粘贴商品名称。',label:'导入商品 →',action:'import'};
}
if(typeof module!=='undefined')module.exports={workspaceNextStep};
if(typeof document!=='undefined'){
  document.querySelector('.studio-hero h1').textContent='今天，从一批好视频开始。';
  document.querySelector('.studio-hero > p').textContent='导入商品，核对素材，批量制作。每一步都在这里。';
  document.addEventListener('workspace:updated',event=>{
    const next=workspaceNextStep(event.detail);
    document.getElementById('next-step-title').textContent=next.title;
    document.getElementById('next-step-description').textContent=next.description;
    const button=document.getElementById('next-step-action');button.textContent=next.label;
    delete button.dataset.view;delete button.dataset.action;
    if(next.view)button.dataset.view=next.view;else button.dataset.action=next.action;
  });
  document.addEventListener('keydown',event=>{
    if(event.key!=='/'||event.ctrlKey||event.metaKey||event.altKey||event.isComposing||document.querySelector('dialog[open]'))return;
    if(event.target.closest('input,textarea,select,[contenteditable]'))return;
    event.preventDefault();document.getElementById('search').focus();
  });
  document.getElementById('search').placeholder='搜索商品名称 / ID（按 /）';
  document.getElementById('studio-quick-text').addEventListener('keydown',event=>{
    if(event.key==='Enter'&&!event.isComposing){event.preventDefault();document.querySelector('[data-studio="quick-add"]').click();}
  });
}
