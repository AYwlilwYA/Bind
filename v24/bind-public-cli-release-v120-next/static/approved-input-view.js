"use strict";
// Read-only approved input identity, independent prediction and goal status.
let aiState=null,aiEpoch=0;
function aiCurrent(s){return s&&s===aiState&&tpCurrent(s.parent)&&tpSame(s.pin);}
function aiClear(){aiEpoch++;for(const id of ['ai-input','ai-prediction','ai-actual','ai-goal-results'])$(id).replaceChildren();}
function resetApprovedInput(){aiState=null;aiClear();show('ai-panel',false);text('ai-status','');}
function invalidateApprovedInput(){if(!aiState)return;aiClear();text('ai-status','输入、案例或预算已变化；旧证据不再适用。');}
async function aiOpen(){
 if(!tpCurrent(tpState))throw Error('先打开实际类型化工作台。');const parent=tpState,pin=ui.pin;resetApprovedInput();
 const info=await post('/api/approved-input-info',{pin});if(!tpCurrent(parent)||!tpSame(info.program))return;
 aiState={parent,pin,info};show('ai-panel',true);text('ai-goal','独立批准目标 rev '+info.approved_goal_pin.approved_revision+' · '+info.approved_goal_pin.approved_sha256.slice(0,16)+'…；跨case顺序：未批准/未知。');
 const sel=$('ai-case');sel.replaceChildren();let o=element('option','自动（仅唯一批准输入）');o.value='';sel.append(o);
 for(const c of info.approved_cases){o=element('option',c.id+' · 输入 '+c.input_sha256.slice(0,12)+'…');o.value=c.id;sel.append(o);}
 sel.value='';text('ai-status','填写上方有限输入域后运行。无需选任何有序目标case。');
}
function aiRender(x){
 const w=x.witness,p=$('ai-prediction'),actual=$('ai-actual'),goal=$('ai-goal-results'),input=$('ai-input');
 aiClear();input.append(element('h4','独立批准输入身份'),element('p','有限域：'+(w.domain_count??'未知')+'；候选批准案例：'+w.eligible_approved_cases.map(c=>c.case_id+' ('+c.domain_match_count+')').join(' / ')));
 if(w.approved_case_id)input.append(element('p','唯一批准案例 '+w.approved_case_id+' · '+w.approved_input_sha256));if(w.selected_input_json)input.append(element('pre',w.selected_input_json));if(w.reason)input.append(element('p',w.reason,'tp-unknown'));
 p.append(element('h4','真实 checked IR 的运行前预测（不是批准顺序）'),element('p','独立批准跨case顺序：未知'),element('p',(w.predicted_case_sequence||[]).join(' → ')||'没有已冻结预测'));
 for(const m of w.predicted_match_cards){const row=element('div',null,'tp-observed-case');row.dataset.aiPredicted=m.case;row.append(element('strong',m.case+' · '+m.definition_id+' PC '+m.pc),element('p','预测载荷：'+m.payload_json));p.append(row);}
 if(w.predicted_match_omitted)p.append(element('p','省略 '+w.predicted_match_omitted+' 个预测事件'));
 actual.append(element('h4','真实源程序 + 独立 IR 轨迹'),element('p',w.status==='VERIFIED_PREDICTED_ACTUAL_PATH'?'实际路径与冻结预测吻合':'实际路径未知',w.status==='VERIFIED_PREDICTED_ACTUAL_PATH'?'tp-match':'tp-unknown'),element('p',(w.actual_case_sequence||[]).join(' → ')||'没有完整实际证据'));
 for(const m of w.actual_match_cards){const row=element('div',null,'tp-observed-case');row.dataset.aiActual=m.case;row.append(element('strong',m.case+' · '+m.definition_id+' PC '+m.pc),element('p','实际载荷：'+m.payload_json));const b=button(m.case_node_id?'检查实际稳定分支 '+m.case_node_id:'打开实际共享函数',async()=>{await selectFunction(m.definition_id);if(m.case_node_id)await inspectNode({node_id:m.case_node_id});},'secondary');b.dataset.aiAnchor=m.case_node_id||m.definition_id;row.append(b);actual.append(row);}
 if(w.actual_value_json)actual.append(element('h4','实际输出'),element('pre',w.actual_value_json));if(w.actual_match_omitted)actual.append(element('p','省略 '+w.actual_match_omitted+' 个实际事件'));
 const status=element('p','独立业务目标：'+tpStatus(w.approved_goal_status),w.approved_goal_status==='observed_match'?'tp-match':w.approved_goal_status==='conflict'?'tp-conflict':'tp-unknown');status.dataset.aiGoalStatus=w.approved_goal_status;goal.append(element('h4','独立批准目标与实际关系'),status);
 if(w.goal_cards){for(const c of w.goal_cards.observations){const row=element('div',null,'tp-goal-card tp-'+(c.status==='observed_match'?'match':c.status==='conflict'?'conflict':'unknown'));row.dataset.aiGoalValue=c.status;row.append(element('strong',c.channel+' · '+tpStatus(c.status)),element('p','目标：'+c.expected_json),element('p','实际：'+(c.actual_json??'未知')));goal.append(row);}
 for(const r of w.goal_cards.relations){const row=element('div',null,'tp-relationship tp-'+(r.status==='observed_match'?'match':r.status==='conflict'?'conflict':'unknown'));row.dataset.aiGoalRelation=r.status;row.append(element('strong',r.from+' → '+r.to+' · '+tpStatus(r.status)),element('p',r.reason||r.kind));goal.append(row);}if(w.goal_cards.omitted)goal.append(element('p','有限展示省略 '+w.goal_cards.omitted+' 项。'));}
 text('ai-status','预测与实际路径独立于业务目标状态；此操作未改变程序或批准目标。');
}
async function aiRun(){const s=aiState;if(!aiCurrent(s))throw Error('重新读取本机批准案例。');const epoch=++aiEpoch,p=tpPacket(true);p.approved_goal_pin=s.info.approved_goal_pin;p.approved_case_id=$('ai-case').value||null;
 text('ai-status','正在依据独立批准输入哈希查找，并在运行前冻结预测…');const x=await post('/api/approved-input-run',p);if(!aiCurrent(s)||epoch!==aiEpoch||!tpSame(x.program))return;aiRender(x);
}
function aiEvent(id,fn){document.getElementById(id).addEventListener('click',async()=>{try{await fn();}catch(e){aiClear();text('ai-status',e.message);feedback(e.message,false);}});}
aiEvent('ai-open',aiOpen);aiEvent('ai-run',aiRun);document.getElementById('ai-case').addEventListener('change',invalidateApprovedInput);
