'use strict';
const $=id=>document.getElementById(id);
const e=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const nav={
 overview:['交付总览','M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z','查看视频任务从入库到验收的进度'],
 capture:['采集看板','M3 5h12v14H3zM15 10l6-4v12l-6-4','核对视频标识和采集指令，跟进重采与下游放行'],
 annotation:['标注看板','M4 17L16 5l4 4L8 21H4zM14 7l4 4M3 4h7M3 9h4','中文动作标注、英文翻译和逐行质检'],
 qa:['质量与返工','M12 2l8 3v6c0 5-4 9-8 11-4-2-8-6-8-11V5zM8 11l3 3 5-6','追踪错译、复验与申诉，比较首次和当前行判定'],
 ledger:['交付与对账','M5 3h14v18l-3-2-4 2-4-2-3 2zM9 8h6M9 12h6','按批次提交交付，客户验收后按视频对账'],
 records:['全部明细','M3 4h18v16H3zM3 9h18M3 14h18M9 9v11','检索任意任务，查看全程快照与处理记录']};
const groups={batch:'批次',vendor:'供应商',scene:'场景',room:'房间',task:'任务',variant:'变体'};
const queues={capture:['plan','clip','retake'],annotation:['write','translate','review','fix','retry','appeal'],qa:['review','fix','retry','appeal'],ledger:['ready','sent','accepted','paid']};
const palette={check:'var(--capture)',pass:'var(--label)',deliver:'var(--submitted)',accept:'var(--accepted)'};
const labels={check:'采集通过',pass:'标注通过',deliver:'提交交付',accept:'客户验收'};
const state={page:'overview',stage:'',filters:{},offset:0,due:'',milestone:'',group:'scene',q:'',n:0};
// A clip occupies exactly one queue. Rework and appeals stay under annotation.
const lanes=[
 {key:'capture',title:'采集环节',page:'capture',states:queues.capture,icon:nav.capture[1]},
 {key:'annotation',title:'标注环节',page:'annotation',states:queues.annotation,icon:nav.annotation[1]},
 {key:'ready',title:'待交付',page:'ledger',states:['ready'],icon:'M3 9l9-5 9 5v10l-9 3-9-3z M3 9l9 4 9-4M12 13v9M7 6.8l9 4.2'},
 {key:'sent',title:'客户验收中',page:'ledger',states:['sent'],icon:nav.qa[1]},
 {key:'accepted',title:'可对账',page:'ledger',states:['accepted'],icon:nav.ledger[1]},
 {key:'paid',title:'已对账',page:'ledger',states:['paid'],icon:'M21 12a9 9 0 1 1-9-9 9 9 0 0 1 9 9M8 12l3 3 5-6'}
];
const focusQueue={lane:'',status:'',clip:''};
const glyph=path=>`<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="${path}"/></svg>`;
let d,serial=0,timer;
const unit=n=>Number(n).toFixed(1);
const percent=(a,b)=>b?unit(100*a/b)+'%':'—';
const money=cents=>'¥'+(cents/100).toLocaleString('zh-CN',{minimumFractionDigits:2,maximumFractionDigits:2});
const sum=keys=>keys.reduce((s,k)=>s+(d.counts[k]||0),0);
const badge=(t,cls='')=>`<span class="badge ${cls}">${e(t)}</span>`;
const statusTag=k=>badge(d.states[k],({fix:'bad',retake:'bad',retry:'warn',appeal:'warn',accepted:'good',paid:'plain',ready:'good'})[k]);
const rail=(a,b,color='#3558c8')=>`<span class="rail"><i style="width:${b?Math.min(a*100/b,100):0}%;background:${color}"></i></span>`;
const query=()=>new URLSearchParams({...state.filters,offset:state.offset,focus:state.focus||state.filters.batch||''});
const download=(kind,label)=>`<a class="button" href="/api/export?kind=${kind}&amp;${e(query())}" download>↓　${label}</a>`;
const op=(action,label,cls='link',extra='')=>`<button class="${cls}" data-op="${action}" ${extra}>${label}</button>`;
function say(message){
 $('toast').textContent=message;$('toast').hidden=false;
 clearTimeout(timer);timer=setTimeout(()=>$('toast').hidden=true,4200);
}
async function api(path,data){
 let res;
 try{res=await fetch('/api/'+path,data?{method:'POST',headers:{'Content-Type':'application/json','X-Flow':'1'},body:JSON.stringify(data)}:{})}
 catch{throw Error('本机服务连接失败。请确认 run.py 仍在运行。')}
 const result=await res.json();
 if(!res.ok)throw Error(result.error||'请求未完成。');
 return result;
}
function go(page,stage=''){
 Object.assign(state,{page,stage,q:'',n:0});
 render();window.scrollTo(0,0);
}
async function refresh(){
 const key=++serial;
 try{
  const result=await api('view?'+query());
  if(key!==serial)return;
  d=result;render();
 }catch(err){if(!d)$('body').textContent=err.message;else say(err.message)}
}
function select(name,values,sel,first,attr){
 return `<select aria-label="${e(name)}" ${attr}>${first?`<option value="">全部${e(name)}</option>`:''}${values.map(x=>`<option value="${e(x)}" ${x===sel?'selected':''}>${e(x)}</option>`).join('')}</select>`;
}
function stat(title,n,desc,link='',tag='',unit=''){
 const value=`<span class="bar">${title}${tag}</span><div class="metric">${n}${unit?' <em>'+unit+'</em>':''}</div><small>${desc}</small>`;
 return link?op('go',value,'stat',`data-page="${link}"`):`<div class="stat">${value}</div>`;
}
function overviewStats(){
 return stat('计划视频',d.total,'已验收 '+d.accept+' 条 · '+percent(d.accept,d.total),'records',badge('视频','plain'),'条')+
 stat('采集通过',d.check,'当前待处理 '+sum(queues.capture)+' 条','capture',badge(percent(d.check,d.total),'good'),'条')+
 stat('标注通过',d.pass,'标注环节积压 '+sum(queues.annotation)+' 条','annotation',badge(percent(d.pass,d.total)),'条')+
 stat('待对账金额',money(d.payable),'已验收未对账 '+sum(['accepted'])+' 条','ledger',badge('模拟','plain'));
}
function qualityStats(){
 const q=d.quality;
 return stat('首次行正确率',percent(q.first,q.first_n),q.first+' / '+q.first_n+' 行首次判对')+
 stat('当前行正确率',percent(q.last,q.last_n),q.last+' / '+q.last_n+' 行有当前判定')+
 stat('初错后通过',q.resolved,'首次正确后判错 '+q.new_errors+' 行','','','行')+
 stat('返工与争议',sum(['fix','retry','appeal']),'已修订未判定 '+q.pending+' 行','qa',badge('视频','warn'),'条');
}
function viewStats(){
 const p=state.page;
 if(p==='qa')return qualityStats();
 if(p==='ledger')return stat('待交付',sum(['ready']),'七日首交均速 '+unit(d.pace.deliver)+' 条 / 天')+stat('待客户验收',sum(['sent']),'七日验收均速 '+unit(d.pace.accept)+' 条 / 天')+stat('可对账',money(d.payable),sum(['accepted'])+' 条已验收视频')+stat('已对账',money(d.settled),sum(['paid'])+' 条已登记视频');
 if(p==='capture'||p==='annotation'){
  const cap=p==='capture',k=cap?'check':'pass',base=cap?d.total:d.check;
  return stat(cap?'采集计划':'已转入标注',base,'当前筛选范围内的视频数')+
   stat(labels[k],d[k],'占转入量 '+percent(d[k],base),'',badge('完成','good'))+
   stat('节点积压',sum(queues[p]),cap?'其中 '+sum(['retake'])+' 条待重采':'其中 '+sum(['fix'])+' 条待返工','',badge('待办','warn'))+
   stat('近七日平均速率',unit(d.pace[k]),'按首次通过去重','','','条 / 天');
 }
 return overviewStats();
}
function chart(keys){
 const w=540,h=199,x=i=>38+i*79;
 const max=Math.max(4,Math.ceil(Math.max(...d.series.flatMap(r=>keys.map(k=>r[k])))/4)*4);
 const y=v=>156-137*v/max;
 const grid=Array.from({length:5},(_,i)=>`<path d="M34 ${y(i*max/4)}H527" stroke="#e1e5ed" stroke-dasharray="3 4"/><text x="24" y="${y(i*max/4)+4}" text-anchor="end">${i*max/4}</text>`).join('');
 const lines=keys.map(k=>`<polyline fill="none" stroke="${palette[k]}" stroke-width="2.8" stroke-linejoin="round" points="${d.series.map((r,i)=>x(i)+','+y(r[k])).join(' ')}"/>${d.series.map((r,i)=>`<circle cx="${x(i)}" cy="${y(r[k])}" r="4" fill="white" stroke="${palette[k]}" stroke-width="2.4"><title>${r.day} · ${labels[k]} ${r[k]} 条</title></circle>`).join('')}`).join('');
 return `<section class="card"><div class="bar"><h2>每日流转量</h2><small>前 7 个完整自然日 · 条</small></div>
 <div class="legend">${keys.map(k=>`<span><i style="background:${palette[k]}"></i>${labels[k]}　${unit(d.pace[k])} / 天</span>`).join('')}</div>
 <svg class="chart" role="img" aria-label="各环节每日首次达成量" viewBox="0 0 ${w} ${h}">${grid}${lines}${d.series.map((r,i)=>`<text x="${x(i)}" y="187" text-anchor="middle">${r.day.slice(5).replace('-','/')}</text>`).join('')}</svg>
 <details class="tiny"><summary class="dim">查看每日数值</summary>${table(['日期',...keys.map(k=>labels[k])],d.series.map(r=>[r.day,...keys.map(k=>r[k])]))}</details></section>`;
}
function queuesCard(){
 const p=state.page;
 const defs=queues[p].map(k=>[d.states[k],p,[k]]);
 return `<section class="card"><div class="bar"><h2>节点待办</h2><small>点击查看明细</small></div><div class="stages">${defs.map(([name,page,keys])=>op('go',`<span>${name}</span>${rail(sum(keys),Math.max(1,...defs.map(g=>sum(g[2]))),'#819bd5')}<b>${sum(keys)}</b>`,'station',`data-page="${page}" data-stage="${keys.length===1?keys[0]:''}"`)).join('')}</div></section>`;
}
function table(head,rows){
 return `<div class="wrap"><table><thead><tr>${head.map(h=>`<th>${h}</th>`).join('')}</tr></thead><tbody>${rows.map(cols=>`<tr>${cols.map(x=>`<td>${x}</td>`).join('')}</tr>`).join('')}</tbody></table>${rows.length?'':'<div class="empty">当前范围内没有记录。</div>'}</div>`;
}
// Compare like-for-like demand. The global counterfactual gives this scope
// every available slot. It does not change the live deadline or the ledger.
function calendarComparison(k){
 const {base,one,all,target,batches}=d.schedules;
 if(!target)return '';
 const select=`<select class="compact" id="focus-batch" aria-label="选择单独顺延的批次">${batches.map(b=>`<option value="${e(b)}" ${target===b?'selected':''}>${e(b)}</option>`).join('')}</select>`;
 const column=rows=>{
   const first=rows.find(r=>r[k].gap);
   const peak=Math.max(0,...rows.map(r=>r[k].gap));
   return first?`${e(first.due)} · ${e(first.batches.join(' / '))}<small><span>最大累计缺口</span> ${peak}</small>`:badge('可覆盖','good');
 };
 if(!d.offset)return `<div class="bar"><h3>只延一批会影响谁？</h3><div class="flex">${select}${op('delay','试算两天','link','data-offset="2"')}</div></div>`;
 const shifted=(r,days)=>{
   const date=new Date(r.due+'T00:00:00Z');date.setUTCDate(date.getUTCDate()+days);
   return date.toISOString().slice(0,10);
 };
 const cell=m=>`${m.due}<small>${m[k].todo} / ${m[k].capacity} · ${m[k].gap?badge('缺 '+m[k].gap+' 条','warn'):badge('可覆盖','good')} · <span>每天额外完成</span> ${m[k].extra??'—'}</small>`;
 const checkpoints=base.flatMap(r=>r.batches.map(b=>{
   const at=(rows,days)=>rows.find(row=>row.due===shifted(r,days)&&row.batches.includes(b));
   return [e(b),cell(r),cell(at(one,b===target?d.offset:0)),cell(at(all,d.offset))];
 }));
 return `<div class="bar"><h3>只延一批会影响谁？</h3><div class="flex">${select} +${d.offset} <span>天</span></div></div>
 <p class="capacity-help"><span>全队所有批次，沿用同一份产能。</span> ${labels[k]} · <span>累计待办 / 容量</span></p>
 ${table(['批次','按原计划','只延本批'+' · '+e(target),'全部顺延'],[...checkpoints,['最早缺口',...([base,one,all].map(column))]])}`;
}

function capacityComparison(node){
 if(!d.deadlines.length)return '';
 const firstRisk=d.deadlines.find(r=>node.some(k=>r[k].gap));
 const selected=d.deadlines.find(r=>r.due===state.due)||firstRisk||d.deadlines[0];
 const k=node.includes(state.milestone)?state.milestone:
   node.find(key=>selected[key].gap)||node.at(-1);
 const plan=d.plans[d.deadlines.indexOf(selected)][k];
 const due=`<select aria-label="选择累计截止日" id="plan-due" class="compact">${d.deadlines.map(r=>
   `<option value="${r.due}" ${r===selected?'selected':''}>${r.due} · ${r.batches.map(e).join(' / ')}</option>`).join('')}</select>`;
 const stage=`<select aria-label="选择产能环节" id="plan-stage" class="compact">${node.map(key=>
   `<option value="${key}" ${key===k?'selected':''}>${labels[key]}</option>`).join('')}</select>`;
 const amount=(title,value)=>`<div><dt>${title}</dt><dd>${value}</dd></div>`;
 const scenario=(name,stats)=>{
  const shift=stats.extension;
  const delta=stats.extra===null?'—':stats.extra;
  const suggestion=shift===null?'暂无历史速率':shift===0?'可覆盖':
    `${shift} 天`;
  const apply=shift>0 && shift+d.offset<=30 ?
    op('delay','试算所需顺延 →','link',`data-offset="${shift+d.offset}"`):'';
  return `<article class="capacity-scenario"><div class="bar"><h3>${name}</h3>${stats.gap ? badge('缺 '+stats.gap+' 条','warn') : badge('可覆盖','good')}</div>
   <dl>${amount('日均速率',unit(stats.weekly/7))}${amount('预计容量',stats.capacity)}
   ${amount('每天额外完成',delta)}${amount('还需顺延',suggestion)}</dl>${apply}</article>`;
 };
 const filtered=Object.values(state.filters).some(Boolean);
 return `<div class="capacity-head bar">
   <div class="flex">${due}${stage}</div>
   <div class="capacity-goal"><span>累计待办</span> <b>${selected[k].todo}</b> · <span>每天至少完成</span> <b>${plan.scope.target??'—'}</b></div>
  </div>
  <div class="capacity-pair">${scenario('当前范围速率',plan.scope)}${scenario('全局优先保障',plan.shared)}</div>
  <p class="capacity-help">${filtered?'全局优先保障假设全部产能调给当前范围，可能挤占其他批次。':'当前显示全部视频。筛选一个批次后比较两种速率。'}
    <span>按前七天日均速率估算。额外日量向上取整。单环节顺延仅供参考，仍需检查上下游。</span>
    ${selected.days?'':'<span>可用天数为零，需重新约定交期。</span>'}
    ${!filtered&&selected.batches.length===1?op('planBatch','只看该批次 →','link',`data-batch="${e(selected.batches[0])}"`):''}</p>${calendarComparison(k)}`;
}
function risk(k){
 const node=state.page==='overview'?['check','pass','deliver','accept']:[k];
 const rows=d.deadlines.map(r=>[r.due+'<small>'+r.batches.map(e).join(' · ')+'</small>',r.days+' 天',...node.map(key=>{
  const m=r[key];return `${m.todo} / ${m.capacity}　${m.gap?badge('缺 '+m.gap+' 条','warn'):badge('可覆盖','good')}`;
 })]);
 const controls=`<label class="dim">模拟顺延 <select id="offset" aria-label="模拟顺延天数" class="compact">${Array.from({length:31},(_,i)=>i).map(n=>`<option value="${n}" ${n===state.offset?'selected':''}>${n?'＋'+n+' 天':'按原计划'}</option>`).join('')}</select></label>`;
 return `<section class="card" id="projection" tabindex="-1"><div class="bar"><h2>截止风险推演</h2>${controls}</div><div id="plan-switch">${capacityComparison(node)}</div>${d.offset?'<h3>当前筛选 · 全部顺延</h3>':''}${table(['原截止日 / 批次','可用时间',...node.map(x=>labels[x]+' · 待办 / 容量')],rows)}
 <p class="note">按截止日累计尚未完成该环节的视频，包含上游未流入量。容量按近七日速率 × 剩余自然日向下取整，含今天。顺延只影响推演。各行缺口不可累加。</p></section>`;
}
function grouped(){
 const field=state.group;
 const tabs=Object.entries(groups).map(([k,v])=>op('group',v,field===k?'active':'',`data-key="${k}"`)).join('');
 let cols=['计划视频','采集通过','标注通过','验收进度','当前行正确率'];
 const rows=d.groups[field].map(g=>{
  const name=op('drill',e(g.name),'link',`data-value="${e(g.name)}"`);
  if(state.page==='qa'){
   const q=g.quality;
   cols=['计划视频','首次行正确率','当前行正确率','待复验行','初错后通过'];
   const rate=(n,m)=>percent(n,m)+'<small>'+n+' / '+m+' 行</small>';
   return [name,g.total,rate(q.first,q.first_n),rate(q.last,q.last_n),q.pending,q.resolved];
  }
  if(state.page==='ledger'){
   cols=['待交付','客户待验','首交 / 天','验收 / 天','待对账','待对账金额','已对账金额'];
   return [name,g.counts.ready||0,g.counts.sent||0,unit(g.speed.deliver),unit(g.speed.accept),g.counts.accepted||0,money(g.payable),money(g.settled)];
  }
  if(['capture','annotation'].includes(state.page)){
   const k=state.page==='capture'?'check':'pass',base=k==='check'?g.total:g.check;
   cols=['已转入','已通过','节点积压','近七日均速','通过进度'];
   return [name,base,g[k],base-g[k],unit(g.speed[k])+' 条/天',percent(g[k],base)+rail(g[k],base)];
  }
  return [name,g.total,g.check,g.pass,g.accept+' / '+g.total+' · '+percent(g.accept,g.total)+rail(g.accept,g.total),percent(g.quality.last,g.quality.last_n)];
 });
 return `<section class="card"><div class="bar"><h2>分组进度</h2><div class="tabs">${tabs}</div></div>${table([groups[field]+' ↘',...cols],rows)}<p class="note">点击组名缩小范围。${download('progress','导出当前范围的场景表')}</p></section>`;
}
function issueCard(){
 const q=d.quality;return `<div class="two"><section class="card"><div class="bar"><h2>问题行分布</h2><small>每行最近一次退回原因，含已修复</small></div>${Object.entries(q.issues).map(([k,n])=>`<div class="railbox"><div class="between">${e(k)}<b>${n} 行</b></div>${rail(n,Math.max(...Object.values(q.issues)),'#b5706e')}</div>`).join('')||'<div class="empty">还没有退回记录</div>'}</section>
 <section class="card"><h2>质检口径</h2><p class="note">每次核验都要逐行确认。返工修改的译文在复验前从当前分母中移出，历史首判保留。客户退回会更新当前判定。</p><div class="notice">两次正确率的分母可能不同。这里包含人工修订，不能当作模型升级的增益。</div><p class="note">方向、数量和长度提示只辅助定位，放行由操作人决定。</p></section></div>`;
}
const recordKeys=()=>state.page==='records'?Object.keys(d.states):queues[state.page];
function listItems(){
 const term=state.q.trim().toLowerCase();
 return d.records.filter(c=>(state.stage==='history'?c.issues.length:state.stage?c.status===state.stage:recordKeys().includes(c.status))&&
  (!term||[c.id,c.clip,c.instruction,c.vendor,c.batch,c.task,c.room,c.scene,c.variant,c.receipt,...c.issues].some(x=>x && (String(x).toLowerCase().includes(term) || Lang.english(String(x)).toLowerCase().includes(term)))));
}
function recordsBox(){
 const keys=recordKeys();
 const chips=[['','全部 '+sum(keys)],...keys.map(k=>[k,d.states[k]+' '+(d.counts[k]||0)])];
 if(state.page==='qa')chips.push(['history','含历史问题']);
 return `<section class="card" id="records"><div class="bar"><h2>${state.page==='ledger'?'交付清单':'任务明细'}</h2><input type="search" class="compact" id="search" value="${e(state.q)}" aria-label="检索明细" placeholder="编号、任务、视频或对账单"></div><div class="chips">${chips.map(([k,t])=>op('stage',t,state.stage===k?'on':'',`data-key="${k}"`)).join('')}</div><div id="rows"></div></section>`;
}
function rows(){
 const items=listItems(),size=10;
 const last=Math.max(0,Math.ceil(items.length/size)-1);state.n=Math.max(0,Math.min(state.n,last));
 const bulk=state.page==='ledger'&&({ready:'deliver',sent:'accept',accepted:'settle'})[state.stage];
 const lines=items.slice(size*state.n,size*(state.n+1)).map(c=>[
  op('case',e(c.id),'link',`data-id="${e(c.id)}"`)+'<small>'+e(c.batch)+'</small>',
  e(c.task)+'<small>'+e(c.scene)+' / '+e(c.room)+' · '+e(c.variant)+'</small>',e(c.vendor),
  statusTag(c.status),state.page==='ledger'?money(c.cents)+'<small>'+e(c.receipt)+'</small>':
  (c.rows?c.rows+' 行':'—')+(c.issues.length?'<small>'+c.issues.map(e).join(' · ')+'</small>':''),
  e(c.due),op('case',c.status==='paid'?'查看 →':'处理 →','link',`data-id="${e(c.id)}"`)]);
 $('rows').innerHTML=`${bulk&&items.length?`<div class="notice between">本次范围共 ${items.length} 条，含其他分页${op('bulk','批量'+d.actions[bulk][1],'main',`data-key="${bulk}"`)}</div>`:''}
 ${table(['视频编号','任务 / 房间 / 变体','供应商','当前节点',state.page==='ledger'?'单价 / 对账单':'步骤 / 问题','截止日期','操作'],lines)}
 <div class="pager"><span class="dim">共 ${items.length} 条</span><div class="flex">${op('prev','上一页','compact',state.n?'':'disabled')}${state.n+1} / ${last+1}${op('next','下一页','compact',state.n===last?'disabled':'')}</div></div>`;
}

function chooseLane(key=''){
 Object.assign(focusQueue,{lane:key,status:'',clip:''});
}
function forecastLink(){
 for(const r of d.deadlines){
  const step=Object.keys(labels).find(k=>r[k].gap);
  if(step) return op('forecast',
   `<span>最早交期风险</span><b>${e(r.due)}${state.offset?` (+${state.offset} 天)`:''}</b><span>${labels[step]}</span><strong>缺 ${r[step].gap} 条</strong> ↓`,
   'projection-link flagged');
 }
 return op('forecast','查看交期 ↓','projection-link');
}
function pipeline(){
 const sizes=lanes.map(lane=>sum(lane.states));
 const maxOpen=Math.max(...sizes.slice(0,-1));
 const autoIndex=maxOpen?sizes.indexOf(maxOpen):sizes.at(-1)?lanes.length-1:0;
 // When a review advances the selected clip, show its new queue on return.
 const tracked=d.records.find(c=>c.id===focusQueue.clip);
 const selected=lanes.find(lane=>lane.states.includes(tracked?.status))||
  lanes.find(lane=>lane.key===focusQueue.lane)||lanes[autoIndex];
 if(tracked&&focusQueue.status!==tracked.status)focusQueue.status='';
 const steps=lanes.map((lane,i)=>{
  const isLargest=maxOpen>0&&sizes[i]===maxOpen&&lane.key!=='paid';
  const text=`<span class="junction">${glyph(lane.icon)}</span>
    <span class="lane-name">${lane.title}</span><b>${sizes[i]}</b>
    ${isLargest?'<small>最大待办队列</small>':''}`;
  return op('lane',text,'lane',`data-key="${lane.key}" aria-pressed="${selected===lane}" aria-controls="queue-view"`);
 }).join('');
 return `<section class="lineboard" aria-label="视频当前环节">
  <div class="lanes" role="group" aria-label="流水线环节">${steps}</div>
  <div class="totals">
   <span>验收进度总计</span>
   <b>${d.accept} / ${d.total} · ${percent(d.accept,d.total)}</b>
   ${rail(d.accept,d.total)}
   <span>待对账金额</span><b>${money(d.payable)}</b>
   ${d.total?forecastLink():''}
  </div>
 </section><div id="queue-view">${queuePanel(selected)}</div>`;
}
function queuePanel(lane){
 const keys=lane.states;
 const clips=d.records.filter(c=>keys.includes(c.status)&&(!focusQueue.status||focusQueue.status===c.status))
  .sort((a,b)=>a.due.localeCompare(b.due)||a.id.localeCompare(b.id));
 const currentClip=clips.find(c=>c.id===focusQueue.clip)||clips[0];
 focusQueue.clip=currentClip?.id||'';
 const stateSelect=keys.length>1?`<select id="queue-status" aria-label="筛选队列状态">
   <option value="">全部状态 · ${sum(keys)}</option>
   ${keys.map(k=>`<option value="${k}" ${focusQueue.status===k?'selected':''}>${d.states[k]} · ${sum([k])}</option>`).join('')}
  </select>`:'';
 const items=clips.map(c=>op('preview',
    `<span class="clip-id">${e(c.id)}</span>
     <span class="clip-task">${e(c.task)} <small>${e(c.variant)}</small></span>
     ${statusTag(c.status)}<time datetime="${e(c.due)}">${e(c.due)}</time>`,
    'queue-item',`data-id="${e(c.id)}" aria-pressed="${currentClip===c}" aria-controls="clip-panel"`)).join('');
 const detail=op('fullQueue','查看完整队列 ↗','link',`data-page="${lane.page}" data-stage="${keys.length===1?keys[0]:focusQueue.status}"`);
 return `<section class="lane-queue">
  <div class="queue-top"><h2>${lane.title} · ${clips.length} 条</h2>${stateSelect}</div>
  <div class="queue-caption"><span>视频编号</span><span>任务</span><span>当前节点</span><span>截止日期 ↑</span></div>
  <div class="clip-list">${items||'<div class="empty">该环节当前没有视频。</div>'}</div>
  <div class="queue-bottom"><small>按截止日排列</small>${detail}</div>
 </section>
 <section id="clip-panel" aria-label="追踪记录" aria-live="polite">
  ${currentClip?'正在加载视频任务…':'<div class="empty">请选择其他环节或清空筛选。</div>'}
 </section>`;
}
// Only this built-in storyboard has drawings. Other scripts keep their original steps.
function starFrames(left){
 const star='<path d="M0-15 4-5 15-4 7 3 9 14 0 8-9 14-7 3-15-4-4-5Z" fill="#ff9c37" stroke="#9e4404" stroke-width="1.4"/><path d="M0-15V0L15-4M0 0 9 14M0 0-9 14M0 0-15-4" fill="none" stroke="#b95507" stroke-width=".8"/>';
 const tray='<path d="M15 34 76 13 126 31 65 54Z" fill="#f9fbfc"/><path d="M15 34v11l50 21 61-23V31L65 54Z" fill="#d2dfe5"/><path d="M65 54V66M26 34 76 18 114 31 65 48Z"/>';
 const box='<path d="M14 35 78 12 126 30 63 54Z" fill="#d7e4e8"/><path d="M14 35v16l49 20 63-25V30L63 54Z" fill="#f5f8fa"/><path d="M63 54v17l63-25V30Z" fill="#b1c3cf"/><path d="M46 24 95 42"/>';
 return [
  [tray+`<g transform="translate(63 25) scale(.85)">${star}</g><path d="M63 10V1m-4 4 4-4 4 4" stroke="#ba490c"/>`,'抓取纸星'],
  [box+`<g transform="translate(${left?'54 36':'86 24'}) scale(.76 .56)">${star}</g>`,left?'放到左格':'放到右格'],
  [box+'<path d="M12 30 78 6 128 25V34L63 59 12 38Z" fill="#e3ebf0"/><path d="M12 30 63 50 128 25M63 50V59"/><path d="M38 21 102 45" stroke="#e56513" stroke-width="5"/>','盖上盒盖']
 ].map(([paths,caption],i)=>`<div class="frame-step"><svg viewBox="0 0 140 78" stroke="#385162" stroke-width="1.65" stroke-linejoin="round" fill="none" aria-hidden="true">${paths}</svg><span>0${i+1}　${caption}</span></div>`).join('');
}
function storyboard(c){
 const sample=c.example;
 if(!sample)return `<p class="instruction" translate="no">${e(c.instruction)}</p>`;
 const star=sample.task==='收纳纸星';
 const steps=star?starFrames(sample.variant==='放入左格'):sample.steps.map(([text],i)=>
  `<div class="frame-step"><b>0${i+1}</b><span>${e(text)}</span></div>`).join('');
 return `<div class="filmstrip ${star?'drawn':''}" aria-label="模拟分镜">${steps}</div>`;
}
function clipPanel(c){
 const flagged=c.lines.find(r=>r.last===false)||c.lines.find(r=>r.last===null&&r.issue)||c.lines.find(r=>r.flags?.length);
 const row=flagged||c.lines.find(r=>r.issue)||c.lines[0];
 const inspect=row?`<div class="caption-line">
  <div class="flex"><strong>第 ${c.lines.indexOf(row)+1} 行</strong>
   ${row.last===false?badge(row.issue||'退回','bad'):row.last===true?badge('通过','good'):badge('未判定','plain')}
   ${(row.flags||[]).map(t=>badge(t,'warn')).join(' ')}
  </div>
  <p lang="zh-CN" translate="no">${e(row.zh)}</p>
  ${row.en?`<p lang="en" translate="no">${e(row.en)}</p>`:'<p>待翻译</p>'}
 </div>`:c.example?`<div class="caption-line"><strong>原始指令</strong><p translate="no">${e(c.instruction)}</p></div>`:'';
 return `<div class="queue-top">
  <h2>${e(c.id)}　${statusTag(c.status)}</h2>
  ${op('case',c.status==='paid'?'查看任务 →':'打开任务 →','main',`data-id="${e(c.id)}"`)}
 </div><div class="preview-content">
  <div class="clip-info"><span>${e(c.vendor)} · ${e(c.batch)}</span><span>${c.example?'模拟分镜':'原始指令'}</span></div>
  ${storyboard(c)}${inspect}
 </div>`;
}
async function inspectClip(){
 const panel=$('clip-panel'),id=focusQueue.clip;
 if(!id||!panel)return;
 // A slower request must never overwrite a subsequent selection or refresh.
 const output=document.createElement('div');
 output.textContent='正在加载视频任务…';
 panel.replaceChildren(output);
 try {
  const response=await api('case?id='+encodeURIComponent(id));
  if(panel.firstChild===output&&panel.isConnected)panel.innerHTML=clipPanel(response.case);
 }catch(error){
  if(panel.firstChild===output&&panel.isConnected)output.textContent=error.message;
 }
}
function showQueue(key){
 chooseLane(key);
 $('line-container').innerHTML=pipeline();
 inspectClip();
 document.querySelector('.lane[aria-pressed=true]').focus({preventScroll:true});
}

function render(){
 const p=state.page;
 $('heading').textContent=p==='overview'?'视频交付流水线':nav[p][0];
 $('sub').textContent=(p==='overview'?'':nav[p][2]+'　·　')+d.today;
 $('project').textContent=p==='overview'?(d.has_demo?'创作工坊 · 模拟项目':'本地任务工作区')+'　/　':'';
 $('nav').innerHTML=Object.entries(nav).map(([key,[title]])=>
  op('go',title,'',`data-page="${key}" aria-current="${key===p}"`)).join('');
 $('filters').innerHTML=Object.entries(groups).filter(([k])=>['scene','vendor','batch'].includes(k)||state.filters[k]||p==='records').map(([k,v])=>select(v,d.options[k],state.filters[k],true,`data-filter="${k}"`)).join('')+
 op('reset','清空筛选')+`<small class="push">范围内 ${d.total} 条视频</small>`;
 let body='';
 if(p==='overview'){
  body=`<div id="line-container">${pipeline()}</div>`+
   `<div class="trend-pair">${chart(Object.keys(labels))}${grouped()}</div>`+risk();
 }else{
  body=`<div class="kpis">${viewStats()}</div>`;
  if(p==='capture'||p==='annotation'){
   const key=p==='capture'?'check':'pass';
   body+=`<div class="two">${chart([key])}${queuesCard()}</div>`+recordsBox()+risk(key)+grouped();
  }else if(p==='ledger'){
  body+=`<div class="notice between"><div>客户验收后按视频计价，选择单个状态可批量处理。导出按顶部范围，包含所有分页。</div><div class="tools">${download('delivery','已提交双语表')}${download('ledger','验收对账表')}</div></div>`+recordsBox()+grouped();
 }else if(p==='qa')body+=issueCard()+`<div class="notice between">按顶部范围导出有过退回记录的步骤，包含初译、退回版本和当前判定。${download('issues','问题行对照表')}</div>`+grouped()+recordsBox();
  else body+=recordsBox();
 }
 $('body').innerHTML=body;
 if(p==='overview'){
  const chosen=document.querySelector('.queue-item[aria-pressed=true]');
  if(chosen&&chosen.offsetTop+chosen.offsetHeight>chosen.parentElement.clientHeight){
   chosen.parentElement.scrollTop=chosen.offsetTop;
  }
  inspectClip();
 }
 if($('rows'))rows();
}
function replan(offset, batch){
 state.due=$('plan-due').value;
 state.milestone=$('plan-stage').value;
 state.offset=offset;
 if(batch){
  chooseLane();
  state.filters.batch=batch;state.focus=batch;
  state.n=0;state.q='';
 }
 refresh().then(()=>{
  $('projection')?.scrollIntoView({block:'start'});
  $('projection')?.focus({preventScroll:true});
 });
}
function setFilter(key,value){
 chooseLane();
 state.filters[key]=value;if(key==='batch')state.focus=value;
 if(key==='scene')for(const k of ['room','task','variant'])delete state.filters[k];
 if(key==='task')delete state.filters.variant;
 state.n=0;state.q='';refresh();
}
document.addEventListener('change',event=>{
 const t=event.target;
 if(t.id==='queue-status'){
  focusQueue.status=t.value;focusQueue.clip='';
  const lane=lanes.find(l=>l.key===document.querySelector('.lane[aria-pressed=true]').dataset.key);
  focusQueue.lane=lane.key;
  $('queue-view').innerHTML=queuePanel(lane);inspectClip();
  $('queue-status').focus({preventScroll:true});
 }
 if(t.dataset.filter)setFilter(t.dataset.filter,t.value);
 if(t.id==='focus-batch'){state.focus=t.value;replan(state.offset);return}
 if(t.id==='offset'){
  if($('plan-due'))replan(Number(t.value));
  else {state.offset=Number(t.value);refresh()}
 }
 if(t.id==='plan-due'||t.id==='plan-stage'){
  state.due=$('plan-due').value;
  state.milestone=$('plan-stage').value;
  const node=state.page==='overview'?Object.keys(labels):[state.page==='capture'?'check':'pass'];
  $('plan-switch').innerHTML=capacityComparison(node);
  $(t.id).focus({preventScroll:true});
 }
});
document.addEventListener('input',event=>{
 if(event.target.id==='search'){state.q=event.target.value;state.n=0;rows()}
});
document.addEventListener('click',event=>{
 const b=event.target.closest('[data-op]');
 if(!b)return;
 const a=b.dataset;
 switch(a.op){
  case 'refresh':refresh();break;
  case 'lane':showQueue(a.key);break;
  case 'preview':
   focusQueue.clip=a.id;
   for(const row of document.querySelectorAll('.queue-item'))row.setAttribute('aria-pressed',String(row===b));
   inspectClip();
   if(matchMedia('(max-width: 850px)').matches)$('clip-panel').scrollIntoView({block:'nearest'});
   break;
  case 'fullQueue':
   go(a.page,a.stage);
   $('records').scrollIntoView({block:'start'});
   $('search').focus({preventScroll:true});
   break;
  case 'delay':replan(Number(a.offset));break;
  case 'planBatch':replan(state.offset,a.batch);break;
  case 'forecast':
   state.due='';state.milestone='';
   $('plan-switch').innerHTML=capacityComparison(Object.keys(labels));
   $('projection').focus({preventScroll:true});$('projection').scrollIntoView({block:'start'});break;
  case 'reset':chooseLane();Object.assign(state,{filters:{},focus:'',n:0,q:'',stage:'',offset:0,due:'',milestone:''});refresh();break;
  case 'go':go(a.page,a.stage);if(a.stage)$('records')?.scrollIntoView();break;
  case 'stage':state.stage=a.key;state.n=0;render();break;
  case 'group':state.group=a.key;render();break;
  case 'drill':setFilter(state.group,a.value);window.scrollTo(0,0);break;
  case 'prev':state.n--;rows();break;
  case 'next':state.n++;rows();break;
  case 'case':openCase(a.id);break;
  case 'bulk':bulkDialog(a.key);break;
  case 'guide':guide();break;
  case 'import':openImport();break;
  case 'close':b.closest('dialog').close();break;
 }
});
refresh();
