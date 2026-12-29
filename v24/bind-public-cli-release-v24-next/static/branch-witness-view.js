"use strict";
// Current, exact pinned input-debug view; never edits a program or goal.
let bwState=null,bwLastRun=null,bwEpoch=0;
function bwEnabled(){return ui.session?.branch_witness_enabled===true&&!ui.session?.historical;}
function bwSame(pin){return JSON.stringify(pin)===JSON.stringify(ui.pin);}
function bwCurrent(s){return s&&bwState===s&&bwEnabled()&&bwSame(s.pin);}
function resetBranchWitness(){
 if(bwLastRun&&!bwSame(bwLastRun.pin))bwLastRun=null;
 bwState=null;bwEpoch++;clearWitnessMarks();show('bw-panel',false);show('bw-open',bwEnabled());
 $('bw-results').replaceChildren();$('bw-path').replaceChildren();text('bw-active','');
}
function rememberBranchRun(x){
 if(x.ok&&bwSame(x.program)&&x.args_values&&Object.values(x.args_values).every(t=>typeof t==='string')){
  bwLastRun={pin:x.program,values:x.args_values,value_json:x.value_json};
  if(bwCurrent(bwState)){$('bw-use-last').disabled=false;text('bw-last','上次同版本实际成功返回：'+x.value_json);}
 }
}
function bwInput(tag,kind='text'){
 const e=element('input');e.type=kind;e.dataset.bwControl=tag;e.addEventListener('input',bwFormChange);return e;
}
function bwSelect(tag,opts){
 const e=element('select');e.dataset.bwControl=tag;for(const o of opts){const n=element('option',o.label);n.value=o.value;e.append(n);}e.value=opts[0].value;e.addEventListener('change',bwFormChange);return e;
}
function bwLabel(t,c){const e=element('label',t);e.append(c);return e;}
function bwFormChange(){
 if(!bwCurrent(bwState))return;bwEpoch++;bwState.result=null;bwState.selected=null;
 $('bw-results').replaceChildren();$('bw-path').replaceChildren();text('bw-active','');text('bw-status','输入域或预算已经改变，请重新验证。');
 // Do not retain obsolete visual markers when editing the input domain.
 clearWitnessMarks();
}
function bwCards(n){const out=[];if(n?.dataset?.path)out.push(n);for(const c of Array.from(n?.children||[]))out.push(...bwCards(c));return out;}
function clearWitnessMarks(){for(const card of bwCards($('flow-nodes'))){card.classList.toggle('bw-visited',false);delete card.dataset.bwVisits;for(const c of Array.from(card.children||[]))if(c.dataset?.bwCondition)c.classList.toggle('bw-taken',false);if(card._bwLabel){card._bwLabel.textContent='';card._bwLabel.classList.toggle('hidden',true);}}}
function paintWitnessCurrent(){clearWitnessMarks();for(const card of bwCards($('flow-nodes'))){try{markWitnessBlock({path:JSON.parse(card.dataset.path)},card);}catch{ /* exact path not available; no inferred highlight */ }}}

async function openBranchWitness(){
 clearWitnessMarks();
 if(!bwEnabled()||!ui.session.entry)throw Error('当前程序不支持已授权普通根入口见证。');
 const pin=ui.pin,id=ui.session.entry;const d=await post('/api/definition',{pin,select:id});
 if(!bwSame(pin)||JSON.stringify(d.program)!==JSON.stringify(pin)||d.definition.id!==id)throw Error('入口身份已变化。');
 const ports=d.definition.ports||[];if(ports.length>16||ports.some(p=>!['i64','bool'].includes(p.type)))throw Error('此见证视图只支持明确 i64 / Bool 标量根端口，复杂输入不猜。');
 const s={pin,root:id,ports,fields:[],result:null,selected:null};bwState=s;bwEpoch++;
 show('bw-panel',true);text('bw-root','实际根入口 '+id+' · 程序版本 '+pin.revision);
 const box=$('bw-fields');box.replaceChildren();for(const p of ports){
  const row=element('div','','bw-field');row.append(element('strong',p.id+' : '+p.type));
  if(p.type==='i64'){
   const min=bwInput(p.id+'-min'),max=bwInput(p.id+'-max'),base=bwInput(p.id+'-base');row.append(bwLabel('最小值（含）',min),bwLabel('最大值（含）',max),bwLabel('实际起始输入',base));s.fields.push({p,min,max,base});
  }else{
   const dom=bwSelect(p.id+'-domain',[{value:'',label:'明确范围'},{value:'both',label:'真与假'},{value:'true',label:'仅真'},{value:'false',label:'仅假'}]);
   const base=bwSelect(p.id+'-base',[{value:'',label:'明确起始值'},{value:'true',label:'真'},{value:'false',label:'假'}]);row.append(bwLabel('允许输入',dom),bwLabel('实际起始值',base));s.fields.push({p,dom,base});
  }
  box.append(row);
 }
 $('bw-max-states').value='4000';$('bw-solver-ms').value='500';$('bw-trace-limit').value='2048';$('bw-loops').value='0';
 $('bw-results').replaceChildren();$('bw-path').replaceChildren();text('bw-active','');text('bw-status','明确输入域与起始输入后才能求解。');
 $('bw-use-last').disabled=!(bwLastRun&&bwSame(bwLastRun.pin));text('bw-last',bwLastRun&&bwSame(bwLastRun.pin)?'上次同版本实际成功返回：'+bwLastRun.value_json:'本页暂无同版本成功运行。');
}
function bwInteger(raw){
 if(!/^-?(?:0|[1-9][0-9]*)$/.test(raw)||raw.length>20)throw Error('请给每个 i64 明确整数（无小数、指数或空值）。');
 const n=BigInt(raw);if(n<-(1n<<63n)||n>((1n<<63n)-1n))throw Error('i64 输入超出允许范围。');return raw;
}
function bwBaseline(){
 const s=bwState;if(!bwCurrent(s))throw Error('重新打开当前版本调试。');const args=[];
 for(const f of s.fields){const x=f.p.type==='i64'?bwInteger(f.base.value):f.base.value;if(f.p.type==='bool'&&!['true','false'].includes(x))throw Error('请选择明确 Bool 起始输入。');args.push(JSON.stringify(f.p.id)+':'+x);}
 return '{'+args.join(',')+'}';
}
function bwRequest(){
 const s=bwState;if(!bwCurrent(s))throw Error('重新打开当前版本调试。');const dom=[];
 for(const f of s.fields){
  if(f.p.type==='i64'){
   const lo=bwInteger(f.min.value),hi=bwInteger(f.max.value),b=bwInteger(f.base.value);if(BigInt(lo)>BigInt(b)||BigInt(b)>BigInt(hi))throw Error('起始输入必须位于明确的含边界范围内。');
   dom.push(JSON.stringify(f.p.id)+':{"min":'+lo+',"max":'+hi+'}');
  }else{
   const p=f.dom.value,b=f.base.value;if(!['both','true','false'].includes(p)||!['true','false'].includes(b)||(p!=='both'&&p!==b))throw Error('请选择允许起始值的明确 Bool 范围。');
   dom.push(JSON.stringify(f.p.id)+':{"values":['+(p==='both'?'true,false':p)+']}');
  }
 }
 const bounded=(id,lo,hi)=>{const v=Number($(id).value);if(!Number.isInteger(v)||v<lo||v>hi)throw Error('资源预算超出明确界限。');return v;};
 return {pin:s.pin,request_json:'{"domain":{'+dom.join(',')+'},"baseline":'+bwBaseline()+'}',max_states:bounded('bw-max-states',1,4000),solver_ms:bounded('bw-solver-ms',1,1000),trace_limit:bounded('bw-trace-limit',1,8192),loop_backedges:bounded('bw-loops',0,8)};
}
function bwUseLast(){
 if(!bwCurrent(bwState)||!bwLastRun||!bwSame(bwLastRun.pin))throw Error('暂无同版本成功运行输入。');
 for(const f of bwState.fields){const v=bwLastRun.values[f.p.id];if(typeof v!=='string')throw Error('上次运行端口不匹配。');f.base.value=v;}
 bwFormChange();text('bw-last','已使用同版本真实成功运行的原输入；范围仍需明确。');
}
async function bwRun(args,what,expected=null){
 const s=bwState;if(!bwCurrent(s))throw Error('当前程序版本已变。');
 const budget=ui.session.run_fixed_budget?null:Number($('run-budget').value);
 if(budget!==null&&(!Number.isInteger(budget)||budget<1||budget>200000))throw Error('原运行预算须为1至200000。');
 const x=await post('/api/run',{pin:s.pin,args_json:args,budget});
 if(!bwCurrent(s)||!bwSame(x.program))throw Error('实际运行版本变化。');
 rememberBranchRun(x);$('run-args').value=args;text('run-value',x.value_json??'（无成功返回）');text('run-result',x.result_json);text('run-status',x.ok?'实际运行返回（非业务批准）':'实际运行未成功');
 const differs=x.ok&&expected!==null&&x.value_json!==expected;
 text('bw-last',what+'：'+(x.ok?'真实返回 '+x.value_json+'（非业务批准）':'真实执行失败')+(differs?'；与先前见证返回 '+expected+' 不同':'')+'。见证路径仍来自先前独立核验，不冒称此次运行的新轨迹。');
 if(!x.ok||differs)feedback(differs?'实际重运行与原见证返回值不同，不能视为一致。':'实际重运行失败：查看原CLI结果。',false,x.result_json);else feedback('原入口已实际重运行；程序与目标未修改。',true);
}
function describeEdge(e){return e.definition_id+' · PC '+e.pc+' · '+(e.condition?'真':'假')+(e.anchor?' · '+e.anchor.relative_path.join('/'):' · 源定位未知');}
function renderWitnessPath(run){
 const box=$('bw-path');box.replaceChildren();
 if(!run||run.status!=='verified_actual'){text('bw-active','没有可高亮的实际核验轨迹。');return;}
 text('bw-active','实际已核验返回 '+run.value_json+' · '+run.steps+' 步 · '+run.branch_count+' 条条件决定'+(run.branches_omitted?'，界面省略 '+run.branches_omitted+' 条':'')+'。同源不同执行条件，不是业务证明。');
 for(const e of run.branches){
  const row=element('div','','bw-path-row');row.dataset.bwPathDef=e.definition_id;row.dataset.bwPath=JSON.stringify(e.anchor?.relative_path??null);
  row.append(element('strong',describeEdge(e)),element('small',' · step '+e.step));
  if(e.activation_inputs)row.append(element('p','该激活实际输入 '+Object.entries(e.activation_inputs).map(([k,v])=>k+'='+v).join(' · '),'muted'));
  if(e.anchor)row.append(button('定位真实条件',()=>bwOpenEdge(e,run),'secondary'));box.append(row);
 }
}
async function bwOpenEdge(edge,run){
 const s=bwState;if(!bwCurrent(s))return;
 s.selected=run?.status==='verified_actual'?run:null;renderWitnessPath(s.selected);
 if(!edge.anchor){text('bw-status','真实IR路径没有可核验源锚；不猜测图位置。');return;}
 if(ui.fn!==edge.definition_id){ui.callBack.push({id:ui.fn});await selectFunction(edge.definition_id);}else paintWitnessCurrent();
 if(!bwCurrent(s))return;
 text('bw-status',s.selected?'已定位该实际版本的核验见证路径。':'只打开源条件位置；此分支未实际观察到。');
}
function markWitnessBlock(item,card){
 const s=bwState,run=s?.selected;if(!bwCurrent(s)||!run||run.status!=='verified_actual')return;
 const matched=run.branches.filter(e=>e.definition_id===ui.fn&&e.anchor&&JSON.stringify(e.anchor.relative_path)===JSON.stringify(item.path));
 if(!matched.length)return;
 const truth=matched.filter(e=>e.condition===true).length,other=matched.length-truth;
 card.classList.toggle('bw-visited',true);card.dataset.bwVisits=String(matched.length);
 const label=card._bwLabel||element('small','','bw-visit-label');if(!card._bwLabel){card.append(label);card._bwLabel=label;}label.textContent='实际条件决定：真 '+truth+' 次，假 '+other+' 次';label.classList.toggle('hidden',false);
 for(const c of Array.from(card.children||[])){if(c.dataset?.bwCondition==='true')c.classList.toggle('bw-taken',truth>0);else if(c.dataset?.bwCondition==='false')c.classList.toggle('bw-taken',other>0);}
}
async function bwSearch(){
 const s=bwState;if(!bwCurrent(s))return;const packet=bwRequest(),gen=++bwEpoch;
 s.result=null;s.selected=null;clearWitnessMarks();$('bw-results').replaceChildren();$('bw-path').replaceChildren();text('bw-status','真实有界求解及源/IR独立轨迹验证中…');
 let x;try{x=await post('/api/branch-witness-view',packet);}catch(e){text('bw-status','见证拒绝：'+e.message+'。不能把未知当不可达。');throw e;}
 if(!bwCurrent(s)||gen!==bwEpoch||JSON.stringify(packet)!==JSON.stringify(bwRequest()))throw Error('运行期间输入域或版本改变，丢弃旧结果。');
 if(!bwSame(x.program)||x.root_definition_id!==s.root)throw Error('见证回执不对应当前入口。');
 s.result=x;s.selected=x.baseline.status==='verified_actual'?x.baseline:null;
 const box=$('bw-results');
 const baseline=element('div','','bw-result');baseline.append(element('strong','起始输入 · '+(s.selected?'实际已核验':'未核验 UNKNOWN')),element('p',s.selected?'实际返回 '+s.selected.value_json:x.baseline.reason||'未知'));
 if(s.selected)baseline.append(button('查看起始真实路径',async()=>{s.selected=x.baseline;renderWitnessPath(s.selected);paintWitnessCurrent();},'secondary'));
 box.append(baseline);
 for(const [i,r]of x.rows.entries()){
  const status=r.status==='VERIFIED_WITNESS'?'VERIFIED · 实际已验证':r.status==='PROVEN_UNREACHABLE_UNDER_DOMAIN'?'UNSAT · 仅给定域内不可达':'UNKNOWN · 未证明';
  const card=element('div','','bw-result '+(r.status==='VERIFIED_WITNESS'?'bw-verified':r.status==='PROVEN_UNREACHABLE_UNDER_DOMAIN'?'bw-unsat':'bw-unknown'));
  card.dataset.bwStatus=r.status;card.dataset.bwRow=String(i);card.append(element('strong',status),element('p',describeEdge(r.edge)));
  if(r.actual?.status==='verified_actual'){
   card.append(element('p','真实候选输入 '+Object.entries(r.actual.args_values).map(([k,v])=>k+'='+v).join(' · ')),element('p','实际返回 '+r.actual.value_json+' · '+r.actual.steps+' 步'));
   const showpath=button('打开实际路径',()=>bwOpenEdge(r.edge,r.actual),'secondary');showpath.dataset.bwActualPath=String(i);
   const rerun=button('用此候选实际重运行',async()=>{if(!bwCurrent(s))return;s.selected=r.actual;renderWitnessPath(s.selected);paintWitnessCurrent();await bwRun(r.actual.args_json,'候选输入重运行',r.actual.value_json);},'secondary');rerun.dataset.bwRerun=String(i);card.append(showpath,rerun);
  }else{
   card.append(element('p',r.scope||r.reason||'未验证，不猜测可达性。','muted'));
   if(r.edge.anchor)card.append(button('打开源条件（非实际运行）',()=>bwOpenEdge(r.edge,null),'secondary'));
  }
  box.append(card);
 }
 const c=x.status_counts;text('bw-status','已核验 '+(c.VERIFIED_WITNESS||0)+' · 范围内UNSAT '+(c.PROVEN_UNREACHABLE_UNDER_DOMAIN||0)+' · UNKNOWN '+(c.UNKNOWN||0)+(x.rows_omitted?' · 界面省略 '+x.rows_omitted+' 行':'')+(x.unknown_reasons.length?' · 未知原因：'+x.unknown_reasons.join('；'):'')+'。不改源码/目标。');
 renderWitnessPath(s.selected);
 // Repaint the current actual source graph with the selected baseline path.
 paintWitnessCurrent();
}
for(const [id,fn]of [['bw-open',openBranchWitness],['bw-use-last',bwUseLast],['bw-run-baseline',()=>bwRun(bwBaseline(),'起始输入实际运行')],['bw-search',bwSearch]])document.getElementById(id).addEventListener('click',()=>action(fn));
for(const id of ['bw-max-states','bw-solver-ms','bw-trace-limit','bw-loops'])document.getElementById(id).addEventListener('input',bwFormChange);
