"use strict";
// Local verified exact input catalog. Selection is by real case ID, never
// guessed hashes. Domain condition form is shared with V52 but executions
// only use the host-selected independently approved concrete inputs.
let acState=null,acEpoch=0;
function acEnabled(){return ui.session?.approved_catalog_mode===true&&ui.session?.approved_catalog_enabled===true&&!ui.session?.historical;}
function acCurrent(s){return s&&s===acState&&syCurrent(s.parent)&&acEnabled();}
function acClear(){acEpoch++;for(const id of ['ac-matrix','ac-selection','ac-actual'])$(id).replaceChildren();}
function resetApprovedCatalog(){acState=null;acClear();show('ac-panel',false);$('ac-catalog').replaceChildren();$('ac-objectives').replaceChildren();text('ac-status','');}
function invalidateApprovedCatalog(){if(!acState)return;acClear();text('ac-status','目录选择、输入域或目标已变化；旧证据不再适用。');}
function acSelected(){const s=acState;if(!acCurrent(s))throw Error('先打开当前独立批准目录。');const ids=s.rows.filter(r=>r.checked.checked).map(r=>r.entry.case_id);if(!ids.length)throw Error('请选择真实已核验的目录案例。');return ids;}
function acSeedNode(n,vals,intLeaves){
 const t=n.type,v=vals[0];if(typeof t==='string'){
  if(t==='i64'){const nums=vals.map(x=>BigInt(syInteger(x)));let lo=nums[0],hi=lo;for(const x of nums){if(x<lo)lo=x;if(x>hi)hi=x;}n.base.value=v;n.min.value=String(lo);n.max.value=String(hi);n.range.checked=lo!==hi;n.min.disabled=n.max.disabled=!n.range.checked;intLeaves.push(n);return;}
  if(!vals.every(x=>x===v))throw Error('所选目录固定文本、真假或空值不同；请选择相同固定形状/固定值目录。');
  if(t==='text')n.base.value=v;else if(t==='bool')n.base.value=String(v);return;
 }
 if(t.record){for(const {k,child}of n.children)acSeedNode(child,vals.map(x=>x[k]),intLeaves);return;}
 if(n.kind==='list'){
  if(!vals.every(x=>x.length===v.length))throw Error('所选目录列表长度不同，不能当同一固定域。');
  for(let i=0;i<v.length;i++){n.addItem();acSeedNode(n.items[i].child,vals.map(x=>x[i]),intLeaves);}return;
 }
 const keys=Object.keys(v).sort();if(!vals.every(x=>JSON.stringify(Object.keys(x).sort())===JSON.stringify(keys)))throw Error('所选目录Map固定键不同；请选择兼容目录。');
 for(let i=0;i<keys.length;i++){const k=keys[i];n.addItem();n.items[i].key.value=k;acSeedNode(n.items[i].child,vals.map(x=>x[k]),intLeaves);}
}
function acSeed(){const s=acState,ids=acSelected(),entries=s.rows.filter(r=>ids.includes(r.entry.case_id)).map(r=>r.entry),old=syState.ports,oldNodes=syState.nodes,newPorts=[],ints=[];syState.nodes=0;
 try{
  for(const p of s.info.ports){const node=syNode(p.type,p.id);node.row.dataset.syPort=p.id;acSeedNode(node,entries.map(e=>e.form_value[p.id]),ints);newPorts.push({id:p.id,node});}
  if(!ints.length)throw Error('当前目录没有支持的整数叶。');if(!ints.some(n=>n.range.checked)){const n=ints[0];n.range.checked=true;n.min.disabled=n.max.disabled=false;}
  if(ints.filter(n=>n.range.checked).length>16)throw Error('目录差异超过16个整数范围；请选择较小兼容目录。');
  syState.ports=newPorts;$('sy-input-tree').replaceChildren(...newPorts.map(p=>p.node.row));invalidateApprovedCatalog();text('ac-status','固定形状和整数范围来自所选已核验具体输入的边界；可显式扩大范围，但不会扩大批准目录。');
 }catch(e){syState.ports=old;syState.nodes=oldNodes;throw e;}
}
function acInit(info){
 acState={parent:syState,info,rows:[],objectives:[],counter:0};show('ac-panel',true);text('ac-goal-pin','当前独立批准目标 rev '+info.approved_goal_pin.approved_revision+' · '+info.approved_goal_pin.approved_sha256+'；本机匹配目录 '+info.catalog_entries.length+' / 批准案例 '+info.approved_goal_case_count);
 $('sy-max-states').value='30000';$('sy-max-queries').value='16';$('ac-max-actual').value='8';$('ac-name').value='';
 for(const e of info.catalog_entries){const row=element('div',null,'tp-goal-card tp-match'),checked=element('input');checked.type='checkbox';checked.checked=true;checked.dataset.acCase=e.case_id;checked.addEventListener('change',invalidateApprovedCatalog);
 row.dataset.acVerified=String(e.hash_verified);row.append(syLabel('选择已核验案例 '+e.case_id,checked),element('p','精确批准输入 SHA256 '+e.input_sha256),element('pre',e.args_json));acState.rows.push({entry:e,row,checked});$('ac-catalog').append(row);}
 try{acSeed();}catch(e){text('ac-status',e.message);}
}
function acRenderObjectives(){if(!acState)return;$('ac-objectives').replaceChildren(...acState.objectives.map(o=>{
 const row=element('div',null,'tp-domain-row');row.dataset.acObjective=o.id;row.append(element('strong',o.id+' · '+o.visits.length+' 次访问 · '+o.constraints.length+' 条结果条件'),element('p',o.visits.map(x=>x.def_id+' PC'+x.pc+':'+String(x.value)).join(' → ')),element('p',o.constraints.length?'结果搜索条件数 '+o.constraints.length:'未加结果条件'),button('移除目标',()=>{acState.objectives=acState.objectives.filter(x=>x!==o);acRenderObjectives();invalidateApprovedCatalog();},'secondary'));return row;
}));}
function acAddObjective(){const s=acState;if(!acCurrent(s)||s.objectives.length>=16)throw Error('最多16个明确搜索目标。');const p=syPacket(true);if(!p.visits.length)throw Error('目标必须有明确访问投影。');const id=$('ac-name').value.trim()||'objective-'+(++s.counter);if(s.objectives.some(o=>o.id===id))throw Error('目标名称不得重复。');s.objectives.push({id,visits:p.visits,constraints:p.constraints});$('ac-name').value='';acRenderObjectives();invalidateApprovedCatalog();}
function acBound(id,lo,hi){const s=$(id).value,n=Number(s);if(!/^[0-9]+$/.test(s)||!Number.isInteger(n)||n<lo||n>hi)throw Error('明确有界目录执行/求解预算。');return n;}
function acPacket(){const s=acState,ids=acSelected();if(!s.objectives.length)throw Error('至少保存一个明确搜索目标。');const p=syPacket(true);
 const objectives=s.objectives.map(o=>'{"id":'+JSON.stringify(o.id)+',"target":'+JSON.stringify(o.visits)+',"result_constraints":['+o.constraints.join(',')+']}');
 return {pin:s.parent.pin,catalog_sha256:s.info.catalog_sha256,approved_goal_pin:s.info.approved_goal_pin,request_json:'{"schema":"bind.approved-catalog-view-v1","baseline":'+p.baseline+',"axes":['+p.axes.join(',')+'],"objectives":['+objectives.join(',')+'],"selected_case_ids":'+JSON.stringify(ids)+'}',max_static_states:acBound('sy-max-states',1,50000),max_solver_queries:acBound('sy-max-queries',1,32),solver_ms:acBound('sy-solver-ms',1,1000),max_actual_inputs:acBound('ac-max-actual',1,8),loop_backedges:acBound('sy-loops',0,16),trace_limit:acBound('sy-trace',1,16384)};
}
function acShow(x){const w=x.coverage,m=$('ac-matrix'),s=$('ac-selection'),a=$('ac-actual');acClear();
 m.append(element('h4','冻结的真实 checked 预测覆盖矩阵'),element('p','范围组合数 '+w.symbolic_domain_cardinality_decimal+'（不是穷举）；明确目录 '+w.known_approved_catalog_count+' / 独立批准案例 '+w.approved_goal_case_count+'；静态dispatch '+w.static_dispatch_states+'，SMT查询 '+w.solver_query_count));
 for(const r of w.coverage_matrix){const row=element('div',null,'tp-goal-card');row.dataset.acMatrix=r.case_id;row.append(element('strong',r.case_id),element('p','预测覆盖：'+(r.predicted_covers.join(' / ')||'没有已证预测覆盖')),element('p','已核验输入 '+r.input_sha256));for(const why of r.unknown_reasons)row.append(element('p',why,'tp-unknown'));m.append(row);}
 s.append(element('h4','求解器预测选择（仅现有已知目录）'),element('p','所选：'+(w.selection.selected_case_ids.join(' / ')||'未知')),element('p','预测最小目录候选数：'+(w.selection.minimum_cardinality_in_complete_catalog??'未知')),element('p','同成本预测替代：'+(w.selection.alternative_predicted_case_ids?.join(' / ')||w.selection.optimal_set_multiplicity)),element('p','替代预测不代表本次实际通过；不是全域最优。'));
 if(w.selection.reason)s.append(element('p',w.selection.reason,'muted'));if(w.selection.uncovered_objectives.length)s.append(element('p','缺少预测覆盖：'+w.selection.uncovered_objectives.join(' / ')));
 const yes=w.status==='VERIFIED_APPROVED_CATALOG_COVERAGE',stat=element('p',yes?'真实独立批准目录覆盖通过':'未知或实际独立目标冲突：不能称覆盖通过',yes?'tp-match':'tp-unknown');stat.dataset.acStatus=w.status;a.append(element('h4','实际 source + 独立 IR + 独立批准结果'),stat,element('p','实际观察对数：'+w.actual_observation_pair_attempts+'；实际覆盖目标：'+w.verified_covered_objectives.join(' / ')));
 const actualMin=element('p',w.verified_selected_cover_size_at_predicted_minimum===null?'没有已核验的预测最小覆盖':'实际通过的预测最小目录覆盖数：'+w.verified_selected_cover_size_at_predicted_minimum);actualMin.dataset.acVerifiedMin=w.verified_selected_cover_size_at_predicted_minimum===null?'unknown':String(w.verified_selected_cover_size_at_predicted_minimum);a.append(actualMin);
 for(const r of w.actual_cases){const row=element('div',null,'tp-goal-card tp-'+(r.approved_goal_status==='observed_match'?'match':r.approved_goal_status==='conflict'?'conflict':'unknown'));row.dataset.acActual=r.case_id;row.dataset.acGoalStatus=r.approved_goal_status;row.append(element('strong',r.case_id+' · 路径 '+r.actual_path_status+' · 批准目标 '+tpStatus(r.approved_goal_status)),element('p','实际轨迹覆盖：'+r.actual_covers.join(' / ')),element('p','实际观察 '+(r.actual_observation_count??'未知')+' · 因果关系 '+(r.actual_relation_count??'未知')+' · 实际访问定义 '+(r.actual_visited_definitions??'未知')));a.append(row);}
 text('ac-status','未改变源码或独立批准；覆盖仅限明确已核验目录。');
}
async function acRun(){const s=acState,epoch=++acEpoch,p=acPacket();text('ac-status','冻结预测矩阵并求解目录集合，再真实核验独立业务批准…');const x=await post('/api/approved-catalog-run',p);if(!acCurrent(s)||epoch!==acEpoch||!sySame(x.program))return;acShow(x);}
function acEvent(id,fn){document.getElementById(id).addEventListener('click',async()=>{try{await fn();}catch(e){acClear();text('ac-status',e.message);feedback(e.message,false);}});}
acEvent('ac-seed',acSeed);acEvent('ac-add-objective',acAddObjective);acEvent('ac-run',acRun);document.getElementById('ac-max-actual').addEventListener('input',invalidateApprovedCatalog);
