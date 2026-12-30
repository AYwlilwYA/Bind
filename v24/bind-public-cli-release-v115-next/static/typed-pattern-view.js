"use strict";
// Actual pinned structured typed workbench; no edit/approval/path grant.
let tpState=null,tpEpoch=0;
function tpEnabled(){return ui.session?.typed_pattern_enabled===true&&!ui.session?.historical;}
function tpSame(p){return JSON.stringify(p)===JSON.stringify(ui.pin);}
function tpCurrent(s){return s&&tpState===s&&tpSame(s.pin)&&tpEnabled();}
function resetTypedPattern(){if(typeof resetTypedControl==='function')resetTypedControl();if(typeof resetApprovedInput==='function')resetApprovedInput();tpState=null;tpEpoch++;show('tp-open',tpEnabled());show('tp-panel',false);for(const id of ['tp-map','tp-positions','tp-cases','tp-results','tp-goal-results'])$(id).replaceChildren();text('tp-status','');}
function tpInvalidate(){if(typeof invalidateTypedControl==='function')invalidateTypedControl();if(typeof invalidateApprovedInput==='function')invalidateApprovedInput();if(!tpState)return;tpEpoch++;$('tp-results').replaceChildren();$('tp-goal-results').replaceChildren();text('tp-status','输入或目标已变化，旧证据不再适用。');}
function tpInput(tag,kind='text',val=''){const e=element('input');e.type=kind;e.value=val;e.dataset.tpControl=tag;e.addEventListener('input',tpInvalidate);if(kind==='checkbox')e.addEventListener('change',tpInvalidate);return e;}
function tpArea(tag){const e=element('textarea');e.rows=2;e.dataset.tpControl=tag;e.addEventListener('input',tpInvalidate);return e;}
function tpLabel(s,x){const e=element('label',s);e.append(x);return e;}
function tpRemoveButton(fn){return button('移除',fn,'secondary');}
function tpMapRow(){
 const s=tpState;if(!tpCurrent(s))return;const id=s.counter++,d=element('div',null,'tp-domain-row');
 const k=tpInput('map-key-'+id),values=tpInput('map-values-'+id),base=tpInput('map-base-'+id),optional=tpInput('map-optional-'+id,'checkbox'),present=tpInput('map-present-'+id,'checkbox');present.checked=true;
 d.append(tpLabel('文本键',k),tpLabel('允许整数（逗号分隔）',values),tpLabel('起始整数',base),tpLabel('键可不存在',optional),tpLabel('起始时有此键',present));
 const row={id,d,k,values,base,optional,present};d.append(tpRemoveButton(()=>{s.maps=s.maps.filter(x=>x!==row);tpRenderRows();tpInvalidate();}));s.maps.push(row);tpRenderRows();tpInvalidate();
}
function tpPosRow(){
 const s=tpState;if(!tpCurrent(s))return;const id=s.counter++,d=element('div',null,'tp-domain-row');
 const txt=tpArea('pos-text-'+id),num=tpInput('pos-num-'+id),bt=tpInput('pos-base-text-'+id),bn=tpInput('pos-base-num-'+id);
 d.append(tpLabel(s.info.shape.text_field+' 可选（每行一项）',txt),tpLabel(s.info.shape.int_field+' 可选整数（逗号分隔）',num),tpLabel('起始 '+s.info.shape.text_field,bt),tpLabel('起始 '+s.info.shape.int_field,bn));
 const row={id,d,txt,num,bt,bn};d.append(tpRemoveButton(()=>{s.pos=s.pos.filter(x=>x!==row);tpRenderRows();$('tp-max-len').value=String(s.pos.length);$('tp-base-len').value=String(s.pos.length);tpInvalidate();}));s.pos.push(row);tpRenderRows();$('tp-max-len').value=String(s.pos.length);$('tp-base-len').value=String(s.pos.length);tpInvalidate();
}
function tpRenderRows(){if(!tpState)return;$('tp-map').replaceChildren(...tpState.maps.map(x=>x.d));$('tp-positions').replaceChildren(...tpState.pos.map(x=>x.d));}
function tpSite(){const s=tpState;const n=Number($('tp-site').value);if(!s||!Number.isInteger(n)||!s.info.sites[n])throw Error('请选择实际检查匹配位置。');return s.info.sites[n];}
function tpCaseRow(){
 const s=tpState;if(!tpCurrent(s))return;const d=element('div',null,'tp-case-choice'),sel=element('select');sel.dataset.tpCase=String(s.counter++);for(const c of tpSite().cases){const o=element('option',c);o.value=c;sel.append(o);}sel.value=tpSite().cases[0];sel.addEventListener('change',tpInvalidate);
 const row={d,sel};d.append(tpLabel('下一实际case',sel),tpRemoveButton(()=>{s.cases=s.cases.filter(x=>x!==row);$('tp-cases').replaceChildren(...s.cases.map(x=>x.d));tpInvalidate();}));s.cases.push(row);$('tp-cases').replaceChildren(...s.cases.map(x=>x.d));tpInvalidate();
}
async function openTypedPattern(){
 if(!tpEnabled())throw Error('此会话未授权当前typed程序的实际运行。');const pin=ui.pin,info=await post('/api/typed-pattern-info',{pin});if(!tpSame(pin)||!tpSame(info.program))throw Error('此程序版本已变。');
 if(typeof resetTypedControl==='function')resetTypedControl();if(typeof resetApprovedInput==='function')resetApprovedInput();tpState={pin,info,maps:[],pos:[],cases:[],counter:0};show('tp-panel',true);text('tp-root','实际入口 '+info.entry+' · Map '+info.shape.map_port+' / 列表 '+info.shape.list_port);
 const sel=$('tp-site');sel.replaceChildren();for(let i=0;i<info.sites.length;i++){const a=info.sites[i],o=element('option',a.definition_id+' PC '+a.pc+' · '+a.cases.join(' / '));o.value=String(i);sel.append(o);}sel.value='0';
 $('tp-min-len').value='1';$('tp-max-len').value='1';$('tp-base-len').value='1';$('tp-max-inputs').value='64';$('tp-budget').value='30000';$('tp-trace').value='2048';
 $('tp-use-goal').checked=false;$('tp-use-goal').disabled=!info.approved_goal_pin;text('tp-goal-info',info.approved_goal_pin?'已独立批准版本 '+info.approved_goal_pin.approved_revision+' · '+info.approved_goal_pin.approved_sha256.slice(0,16)+'…':'本机无可用typed目标；仅验证实际case序列。');
 tpMapRow();tpPosRow();tpCaseRow();text('tp-status','明确填写有限输入和目标case顺序，再实际核验。');
}
function tpInteger(raw){if(!/^-?(?:0|[1-9][0-9]*)$/.test(raw)||raw.length>20)throw Error('请填写精确 i64 整数。');const v=BigInt(raw);if(v<-(1n<<63n)||v>((1n<<63n)-1n))throw Error('i64 超出范围。');return raw;}
function tpNums(s){const a=s.split(/[\s,]+/).filter(Boolean).map(tpInteger);if(!a.length||new Set(a).size!==a.length)throw Error('允许的整数必须是非空且不重复的有限集合。');return a;}
function tpTexts(s){const a=s.split(/\r?\n/).filter(x=>x.length>0);if(!a.length||new Set(a).size!==a.length)throw Error('允许文本必须非空且不重复（一行一项）。');return a;}
function tpBound(id,lo,hi){const v=Number($(id).value);if(!Number.isInteger(v)||v<lo||v>hi)throw Error('输入形状或预算超出明确上限。');return v;}
function tpPacket(automaticApprovedInput=false){
 const s=tpState;if(!tpCurrent(s))throw Error('请重新打开当前版本。');const info=s.info,shape=info.shape,q=JSON.stringify;
 if(!s.maps.length||s.maps.length>8||!s.pos.length||s.pos.length>8||(!automaticApprovedInput&&!s.cases.length)||s.cases.length>16)throw Error('输入形状必须明确且在有限上限内。');
 const keys=new Set(),mapBase=[],mapEntries=[];
 for(const r of s.maps){const k=r.k.value.trim(),v=tpNums(r.values.value);if(!k||keys.has(k))throw Error('Map 文本键不能为空或重复。');keys.add(k);if(r.present.checked){const b=tpInteger(r.base.value);if(!v.includes(b))throw Error('Map 起始值必须在允许范围内。');mapBase.push(q(k)+':'+b);}else if(!r.optional.checked)throw Error('仅显式可不存在的键才能从起始Map省略。');mapEntries.push('{"key":'+q(k)+',"values":['+v.join(',')+'],"optional":'+(r.optional.checked?'true':'false')+'}');}
 const min=tpBound('tp-min-len',0,s.pos.length),max=tpBound('tp-max-len',min,s.pos.length),len=tpBound('tp-base-len',min,max);if(max!==s.pos.length)throw Error('最大列表长度必须等于所配置的位置数。');
 const posChoices=[],baseItems=[];
 for(let i=0;i<s.pos.length;i++){const r=s.pos[i],ts=tpTexts(r.txt.value),ns=tpNums(r.num.value);if(ts.length*ns.length>128)throw Error('单个位置的有限组合超出预算。');const choices=[];const rec=(t,n)=>'{'+q(shape.text_field)+':'+q(t)+','+q(shape.int_field)+':'+n+'}';for(const t of ts)for(const n of ns)choices.push(rec(t,n));posChoices.push('['+choices.join(',')+']');if(i<len){const t=r.bt.value,n=tpInteger(r.bn.value);if(!ts.includes(t)||!ns.includes(n))throw Error('起始记录必须属于此位置的明确有限值集合。');baseItems.push(rec(t,n));}}
 const site=tpSite(),cases=automaticApprovedInput?[]:s.cases.map(x=>x.sel.value);if(cases.some(v=>!site.cases.includes(v)))throw Error('请选择实际检查匹配分支。');
 const baseline='{'+q(shape.map_port)+':{'+mapBase.join(',')+'},'+q(shape.list_port)+':['+baseItems.join(',')+']}';
 const axes='[{"path":['+q(shape.map_port)+'],"map":{"fixed":{},"entries":['+mapEntries.join(',')+']}},{"path":['+q(shape.list_port)+'],"sequence":{"min_length":'+min+',"max_length":'+max+',"positions":['+posChoices.join(',')+']}}]';
 const target=JSON.stringify({def_id:site.definition_id,source_path:site.source_path,case_sequence:cases});
 return {pin:s.pin,request_json:'{"schema":"bind.typed-pattern-workbench-v1","baseline":'+baseline+',"axes":'+axes+',"target":'+target+',"goal":null}',approved_goal_pin:$('tp-use-goal').checked?info.approved_goal_pin:null,max_inputs:tpBound('tp-max-inputs',1,128),max_static_steps:tpBound('tp-budget',1,50000),trace_limit:tpBound('tp-trace',1,16384)};
}
function tpStatus(s){return ({observed_match:'匹配',conflict:'冲突',unknown:'未知',UNKNOWN:'未知',not_requested:'没有请求批准目标',VERIFIED_ORDERED_CASE_PATTERN:'已验证实际case顺序'})[s]||s;}
function tpShow(x){
 const p=x.workbench,box=$('tp-results'),goal=$('tp-goal-results');box.replaceChildren();goal.replaceChildren();
 const pstat=element('p','实际路径：'+tpStatus(p.pattern_status)+'；独立业务批准：'+tpStatus(p.approved_goal_status),p.pattern_status==='VERIFIED_ORDERED_CASE_PATTERN'?'tp-match':'tp-unknown');
 box.append(pstat,element('p','明确有限输入：'+(p.domain_count??'未知')+' · 静态候选：'+p.pattern_candidate_count+' · 实际观察尝试：'+p.actual_observation_pair_attempts+'（每次源/独立IR）'));
 if(p.reason)box.append(element('p',p.reason,'muted'));if(p.selected_input_json)box.append(element('h4','实际候选输入'),element('pre',p.selected_input_json));
 if(p.actual_value_json!==null&&p.actual_value_json!==undefined)box.append(element('h4','实际输出'),element('pre',p.actual_value_json));
 for(const m of p.actual_match_cards||[]){const row=element('div',null,'tp-observed-case');row.dataset.tpCaseObserved=m.case;row.append(element('strong',m.case+' · '+m.definition_id+' · step '+m.step+' / seq '+m.seq),element('p','真实载荷：'+m.payload_json),element('p','PC '+m.pc+' · '+m.path,'muted'));
  const b=button(m.case_node_id?'检查实际稳定分支 '+m.case_node_id:'打开实际共享函数',async()=>{await selectFunction(m.definition_id);if(m.case_node_id&&typeof inspectNode==='function')await inspectNode({node_id:m.case_node_id});},'secondary');b.dataset.tpAnchor=m.case_node_id||m.definition_id;row.append(b);box.append(row);
 }
 if(x.goal_cards){const g=x.goal_cards;goal.append(element('h4','独立批准目标 / 实际关系对照'));const grid=element('div',null,'tp-goal-grid');
  for(const c of g.cards){const row=element('div',null,'tp-goal-card tp-'+(c.status==='observed_match'?'match':c.status==='conflict'?'conflict':'unknown'));row.dataset.tpGoalValue=c.status;row.append(element('strong',c.title),element('p','目标：'+c.expected_json),element('p','实际：'+(c.actual_json??'未知')),element('p','值观察：'+tpStatus(c.status)));grid.append(row);}goal.append(grid);
  for(const r of g.relations){const row=element('div',null,'tp-relationship tp-'+(r.status==='observed_match'?'match':r.status==='conflict'?'conflict':'unknown'));row.dataset.tpGoalRelation=r.status;row.append(element('strong',r.from+' → '+r.to+' · '+tpStatus(r.status)),element('p',r.reason||r.kind));if(r.actual_field_path)row.append(element('p','实际字段 .'+r.actual_field_path.join('.')+'，目标 .'+(r.expected_field||[]).join('.')));goal.append(row);}
  for(const a of g.actual_extra_sources){const row=element('div',null,'tp-conflict');row.append(element('strong',a.title),element('p',a.label),element('p','实际载荷：'+a.payload_json));goal.append(row);}
  if(g.omitted)goal.append(element('p','有限显示省略 '+g.omitted+' 项；不补猜。'));
 }
}
async function tpSearch(){const s=tpState,epoch=++tpEpoch,p=tpPacket();text('tp-status','正在实际运行有界类型化工作台（不修改程序）…');const x=await post('/api/typed-pattern-run',p);if(!tpCurrent(s)||epoch!==tpEpoch||!tpSame(x.program))return;tpShow(x);text('tp-status','当前固定版本证据已核验。case匹配不代表批准目标匹配。');}
function tpEvent(id,fn){document.getElementById(id).addEventListener('click',async()=>{try{await fn();}catch(e){text('tp-status',e.message);feedback(e.message,false);}});}
tpEvent('tp-open',openTypedPattern);tpEvent('tp-add-map',tpMapRow);tpEvent('tp-add-position',tpPosRow);tpEvent('tp-add-case',tpCaseRow);tpEvent('tp-search',tpSearch);
document.getElementById('tp-site').addEventListener('change',()=>{if(!tpState)return;tpState.cases=[];$('tp-cases').replaceChildren();tpCaseRow();});
for(const id of ['tp-min-len','tp-max-len','tp-base-len','tp-max-inputs','tp-budget','tp-trace','tp-use-goal']){document.getElementById(id).addEventListener('input',tpInvalidate);document.getElementById(id).addEventListener('change',tpInvalidate);}
