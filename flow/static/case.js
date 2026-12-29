'use strict';
const modal=$('modal'),drawer=$('drawer');
const closeButton=op('close','×','close','aria-label="关闭"');
let current,trail,caseRequest=0;
function modalView(title,html){
 modal.innerHTML=`<div class="bar"><h2>${title}</h2>${closeButton}</div>${html}<div role="alert" class="error" id="modalError"></div>`;
 modal.showModal();
}
function guide(){
 modalView('使用指南与指标口径',`<h3>第一次使用</h3><p>内置数据是虚构创作工坊的视频任务。每条视频用编号和分镜文字模拟，无须上传实际视频。切换页面模拟不同岗位，所有操作只写入本机数据库。</p>
 ${d?.has_demo?`<div class="flex">${op('jump','DF-0001 · 处理错译','main','data-id="DF-0001"')}${op('jump','DF-0002 · 从采集开始','','data-id="DF-0002"')}</div>`:'<p>点击「导入任务」下载模板，创建首批任务。</p>'}
 <h3>从视频到对账</h3><p>采集 → 指令核对 → 中文步骤 → 英文翻译 → 逐行质检 → 交付 → 客户验收 → 对账。退回后可修改或申诉，仲裁支持也须复验。交付和对账均为本地模拟。</p>
 <h3>什么时候算完成？</h3><p>采集通过为指令确认后的视频。标注通过为当前通过行质检且未被退回的视频。验收量含已对账。行正确率只统计已有判定的步骤，不等于视频通过率。</p>
 <h3>进度如何推演？</h3><p>取过去七个完整自然日内各环节首次达成的视频数（重复交付只计首交）除以七。截止日前各批次共用产能。历史不足时空白日期按零计算。未考虑队列间等待与未来返工，缺口是风险提示。</p><h3>数据范围</h3><p>顶部筛选作用于看板、风险和导出。下方状态和搜索只影响明细与批量处理。单价是模拟的每条视频金额。自建空库及导入格式见 README。</p>`);
}
function openImport(){
 modalView('导入待采集任务',`<p>使用 UTF-8 CSV，每条视频一行。最多 500 条，编号必须唯一。发生冲突时整批回滚，原有任务不变。</p>
 ${download('template','下载模板')}<p class="dim">模板内含一个虚构任务。截止日格式为 YYYY-MM-DD，单价按元填写。请只导入可在本机处理的材料。</p>
 <label>选择 CSV 文件<input type="file" id="csvFile" accept=".csv,text/csv"></label>
 <label>或粘贴含表头的 CSV 内容<textarea rows="5" id="pasted" maxlength="500000"></textarea></label>
 <div class="footer">${op('close','取消','')}${op('doImport','确认导入','main')}</div>`);
 $('csvFile').onchange=async()=>{
  const file=$('csvFile').files[0];if(!file)return;
  $('pasted').value='';
  try{
   if(file.size>2000000)throw Error('文件过大。');
   const txt=new TextDecoder('utf-8',{fatal:true}).decode(await file.arrayBuffer());
   if($('pasted'))$('pasted').value=txt;
  }catch{$('modalError').textContent='请使用 2 MB 内的 UTF-8 CSV 文件。'}
 };
}
function bulkDialog(action){
 const selected=listItems();
 const vendors=[...new Set(selected.map(c=>c.vendor))];
 if(action==='settle'&&vendors.length!==1){say('请先在顶部筛选一家供应商。');return}
 if(!selected.length||selected.length>500){say('请缩小范围，每次可处理 1–500 条。');return}
 modalView('批量'+d.actions[action][1],`<p>即将处理当前明细中全部 <b>${selected.length} 条</b>视频，含其他分页。若有记录被改动，整批取消。</p>
 <div class="notice">${vendors.map(e).join('、')} · ${[...new Set(selected.map(c=>e(c.batch)))].join('、')}${action==='settle'?' · '+money(selected.reduce((n,c)=>n+c.cents,0)):''}</div>
 <details><summary>核对编号</summary><p class="tiny">${selected.map(c=>e(c.id)).join(' · ')}</p></details>
 <div class="footer">${op('close','取消','')}${op('confirmBulk','确认处理 '+selected.length+' 条','main')}</div>`);
 modal.querySelector('[data-op=confirmBulk]').onclick=async ev=>{
  await submitModal(ev.currentTarget,'transition',{action,items:selected.map(({id,rev})=>({id,rev}))});
 };
}
async function submitModal(button,route,data){
 button.disabled=true;
 try{
  const r=await api(route,data);
  modal.close();state.n=0;
  if(route==='import')Object.assign(state,{page:'capture',filters:{},stage:'plan',q:''});
  await refresh();
  say('已处理 '+r.count+' 条。'+(r.receipt?'对账单 '+r.receipt:''));
 }catch(err){
  if($('modalError'))$('modalError').textContent=err.message;
  button.disabled=false;
 }
}
function lineList(rows,summary=false){
 return rows.map((r,i)=>`<div class="line ${r.last===false?'failed':''}">
 <div class="bar"><strong>第 ${i+1} 行</strong>${r.last===true?badge('通过','good'):r.last===false?badge(r.issue||'退回','bad'):badge('未判定','plain')}</div>
 <p><span lang="zh-CN" translate="no">${e(r.zh)}</span></p><p>${r.en?`<span translate="no">${e(r.en)}</span>`:'待翻译'}</p>
 ${!summary&&r.en!==r.original?`<p class="dim">初译　<span translate="no">${e(r.original)}</span></p>`:''}
 ${!summary&&r.flags?.length?`<small class="orange">规则提示 · ${r.flags.map(e).join('、')}</small>`:''}</div>`).join('');
}
function historyHtml(){
 return `<section class="card"><h2>流转历史 · ${trail.length} 次</h2><div class="history">${trail.map(h=>`<article><div class="bar"><b>${h.action==='create'?'建立任务':d.actions[h.action][1]}</b>${statusTag(h.status)}</div>
 <small>V${h.rev} · ${e(h.at.replace('T',' '))}</small>${h.note?`<p>${e(h.note)}</p>`:''}
 <details><summary>查看此时快照</summary><p lang="zh-CN" translate="no">${e(h.instruction)}</p><small>${e(h.clip)} ${e(h.receipt)}</small>${lineList(h.lines,true)}</details></article>`).join('')}</div></section>`;
}
const textarea=(name,value)=>`<textarea name="${name}" rows="2" maxlength="500" required>${e(value)}</textarea>`;
const zhRow=text=>`<div class="flex"><label style="flex:1">动作步骤${textarea('zh',text)}</label>${op('minus','移除','link','type="button"')}</div>`;
function formFor(c){
 const status=c.status;
 let controls='';
 if(status==='plan'||status==='retake'){
  controls=`<label>视频标识<input id="clip" maxlength="100" placeholder="例如 TAKE-12" value="${e(c.example?'SIM-'+c.id+(status==='retake'?'-R'+c.rev:''):'')}"></label><p class="dim">记录采集文件的标识，不传输视频。重采时请填写新的标识。</p>`;
 }else if(status==='clip'){
  controls=`<label>核对并修订采集指令<textarea rows="3" maxlength="240" id="instruction">${e(c.instruction)}</textarea></label><p class="dim">确认动作和画面一致后交给标注。若需重采请写明原因。</p>`;
 }else if(status==='write'){
  controls=`<div id="zhLines">${(c.example?.steps||[['']]).map(r=>zhRow(r[0])).join('')}</div>${op('plus','＋ 再加一步')}`;
 }else if(status==='translate'||status==='fix'){
  controls=c.lines.map((r,i)=>`<div class="line ${r.last===false?'failed':''}"><label>${i+1}. <span lang="zh-CN" translate="no">${e(r.zh)}</span> ${r.last===false?badge('退回 · '+r.issue,'bad'):''}${textarea('en',r.en)}</label>${r.flags.map(t=>badge(t,'warn')).join(' ')}</div>`).join('');
  const same=c.example&&c.lines.length===c.example.steps.length&&c.lines.every((r,i)=>r.zh===c.example.steps[i][0]);
  if(same)controls+=`<div class="chips">${op('fill','填入示例修订稿','', 'data-copy="ok"')}${status==='translate'?op('fill','演示注入一处错译','','data-copy="bad"'):''}</div>`;
  controls+=`<p class="note">示例来自预置双语分镜，未调用翻译模型。${status==='fix'?'保留原译文时可附依据发起申诉。':''}</p>`;
 }else if(['review','retry','sent'].includes(status)){
  controls=`<p class="dim">请逐行核对。退回时勾选所有错误行，未勾选行将记为通过。全部通过时无需勾选。</p>`+
    c.lines.map((r,i)=>`<div class="line"><strong>${i+1}. <span lang="zh-CN" translate="no">${e(r.zh)}</span></strong><p translate="no">${e(r.en)}</p>${r.flags.map(t=>badge(t,'warn')).join(' ')}
     ${r.original!==r.en?`<p class="dim">初译　<span translate="no">${e(r.original)}</span></p>`:''}<label><input name="errorLine" type="checkbox" value="${i+1}"> 第 ${i+1} 行有误</label></div>`).join('')+
    `<label>退回原因（仅退回时生效）${select('退回原因',d.categories,c.lines.find(r=>r.issue)?.issue,false,'id="category"')}</label>`;
 }else{
  controls=lineList(c.lines);
  if(status==='appeal')controls+='<p class="note">支持申诉后仍要复验。驳回则退回标注方继续修订。</p>';
  if(status==='accepted')controls+=`<div class="notice">${e(c.vendor)} · 本条 ${money(c.cents)}。确认记账后不能重复对账，不涉及实际付款。</div>`;
  if(status==='paid')controls+=`<div class="notice">已对账 · ${e(c.receipt)} · ${money(c.cents)}</div>`;
 }
 const actions=d.allowed[c.status];
 return `<section class="card"><h2>${d.states[c.status]}${c.lines.length?' · '+c.lines.length+' 行':''}</h2>${controls}
 ${actions.length?`<label>备注或依据<textarea id="note" rows="2" maxlength="500" placeholder="退回、重采、申诉和仲裁时必填"></textarea></label>`:''}
 <div class="error" id="caseError" role="alert"></div><div class="footer">${actions.map((a,i)=>op('move',d.actions[a][1],i?'':'main',`data-action="${a}"`)).reverse().join('')}</div></section>`;
}
function drawCase(message=''){
 const c=current;
 const last=trail.find(h=>h.note&&h.action!=='create');
 drawer.innerHTML=`<div class="bar"><div class="flex"><h2>${e(c.id)}</h2>${statusTag(c.status)}<small>V${c.rev}</small></div>${closeButton}</div>
 <div class="content">${message?`<div role="status" class="notice green">${e(message)}</div>`:''}
 <section class="card"><div class="bar"><h2>${e(c.task)} · ${e(c.variant)}</h2><small>${e(c.batch)}　${e(c.vendor)}</small></div>
 <div class="sub">${e(c.scene)} / ${e(c.room)}　·　${e(c.clip||'还未采集')}　·　截止 ${e(c.due)}</div>
 <p lang="zh-CN" translate="no">${e(c.instruction)}</p>
 ${c.example?`<details><summary class="green">查看模拟视频分镜</summary>${c.example.steps.map((r,i)=>`<p>${i+1}　<span lang="zh-CN" translate="no">${e(r[0])}</span></p>`).join('')}</details>`:''}
 ${last?`<div class="notice ${['fail','return','reshoot','appeal','deny'].includes(last.action)?'orange':''}">最近备注 · ${e(last.note)}</div>`:''}</section>
 ${formFor(c)}${historyHtml()}</div>`;
 drawer.scrollTop=0;
 if($('demo-tour'))window.dispatchEvent(new CustomEvent('flow-clip',{detail:{id:c.id,status:c.status}}));
}
async function openCase(id,message=''){
 const seq=++caseRequest;
 try{
  const r=await api('case?id='+encodeURIComponent(id));
  if(seq!==caseRequest)return;
  current=r.case;trail=r.events;
  drawCase(message);if(!drawer.open)drawer.showModal();
 }catch(err){say(err.message)}
}
drawer.addEventListener('close',()=>{caseRequest++});
async function move(action){
 const c=current;
 const values=name=>[...drawer.querySelectorAll('textarea[name="'+name+'"]')].map(t=>t.value);
 const payload={action,items:[{id:c.id,rev:c.rev}],note:$('note')?.value,
   zh:values('zh'),en:values('en'),clip:$('clip')?.value,instruction:$('instruction')?.value,
   errors:[...drawer.querySelectorAll('input:checked')].map(t=>Number(t.value)),category:$('category')?.value};
 const buttons=drawer.querySelectorAll('[data-op="move"]');
 buttons.forEach(b=>b.disabled=true);
 try{
  await api('transition',payload);
  if(drawer.open&&current===c)await openCase(c.id,'已保存 · '+d.actions[action][1]+'。当前节点和历史已更新。');
  await refresh();
 }catch(error){
  if(drawer.open&&current===c){
   $('caseError').textContent=error.message;
   if(error.message.includes('数据已变更'))$('caseError').insertAdjacentHTML('beforeend',op('reloadCase','重新读取此条'));
   $('caseError').scrollIntoView({block:'nearest'});
  }else say(error.message);
 }finally{buttons.forEach(b=>b.disabled=false)}
}
document.addEventListener('click',event=>{
 const b=event.target.closest('[data-op]');if(!b)return;
 switch(b.dataset.op){
  case 'doImport':submitModal(b,'import',{csv:$('pasted').value});break;
  case 'jump':modal.close();openCase(b.dataset.id);break;
  case 'reloadCase':openCase(current.id);break;
  case 'plus':if($('zhLines').children.length<24)$('zhLines').insertAdjacentHTML('beforeend',zhRow(''));break;
  case 'minus':if($('zhLines').children.length>1)b.parentElement.remove();break;
  case 'fill':drawer.querySelectorAll('textarea[name=en]').forEach((t,i)=>t.value=i===1&&b.dataset.copy==='bad'?current.example.wrong:current.example.steps[i][1]);break;
  case 'move':move(b.dataset.action);break;
 }
});
