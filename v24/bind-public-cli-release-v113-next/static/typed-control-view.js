"use strict";
// Explicit exact projection: selected sites include every visited occurrence.
let mcState=null,mcEpoch=0;
function mcCurrent(s){return s&&mcState===s&&tpCurrent(s.parent)&&tpSame(s.pin);}
function mcClear(){mcEpoch++;for(const id of ['mc-input','mc-prediction','mc-actual','mc-goal-results'])$(id).replaceChildren();}
function resetTypedControl(){mcState=null;mcClear();show('mc-panel',false);$('mc-visits').replaceChildren();text('mc-status','');}
function invalidateTypedControl(){if(!mcState)return;mcClear();text('mc-status','输入或访问顺序已改变，旧证据不再适用。');}
function mcRows(){if(mcState)$('mc-visits').replaceChildren(...mcState.rows.map(x=>x.row));}
function mcValueOptions(r){const s=mcState.info.control_sites[Number(r.sel.value)];r.val.replaceChildren();for(let i=0;i<s.values.length;i++){let o=element('option',s.kind==='branch'?(s.values[i]?'条件成立 true':'条件不成立 false'):s.values[i]);o.value=String(i);r.val.append(o);}r.val.value='0';}
function mcAdd(){const s=mcState;if(!mcCurrent(s))return;if(s.rows.length>=64)throw Error('最多明确64次控制访问。');
 const row=element('div',null,'tp-domain-row'),sel=element('select'),val=element('select');sel.dataset.mcSite=String(s.counter++);val.dataset.mcValue=sel.dataset.mcSite;
 for(let i=0;i<s.info.control_sites.length;i++){const c=s.info.control_sites[i],o=element('option',c.def_id+' · PC '+c.pc+' · '+(c.kind==='branch'?'条件':'match')+' · '+c.source_path);o.value=String(i);sel.append(o);}
 sel.value='0';const r={row,sel,val};mcValueOptions(r);sel.addEventListener('change',()=>{mcValueOptions(r);invalidateTypedControl();});val.addEventListener('change',invalidateTypedControl);
 const move=delta=>{const i=s.rows.indexOf(r),j=i+delta;if(i<0||j<0||j>=s.rows.length)return;[s.rows[i],s.rows[j]]=[s.rows[j],s.rows[i]];mcRows();invalidateTypedControl();};
 row.append(tpLabel('受选检查位置',sel),tpLabel('期望访问结果',val),button('上移',()=>move(-1),'secondary'),button('下移',()=>move(1),'secondary'),tpRemoveButton(()=>{s.rows=s.rows.filter(x=>x!==r);mcRows();invalidateTypedControl();}));s.rows.push(r);mcRows();invalidateTypedControl();
}
async function mcOpen(){if(!tpCurrent(tpState))throw Error('先打开当前类型化工作台。');const parent=tpState,pin=ui.pin;resetTypedControl();
 const info=await post('/api/typed-control-info',{pin});if(!tpCurrent(parent)||!tpSame(info.program))return;
 mcState={parent,pin,info,rows:[],counter:0};show('mc-panel',true);
 $('mc-goal').checked=false;$('mc-goal').disabled=!info.approved_goal_pin;$('mc-prove').checked=false;
 const sel=$('mc-case');sel.replaceChildren();let o=element('option','自动唯一独立批准输入');o.value='';sel.append(o);
 for(const c of info.approved_cases){o=element('option',c.id+' · '+c.input_sha256.slice(0,12)+'…');o.value=c.id;sel.append(o);}sel.value='';sel.disabled=!info.approved_goal_pin;
 text('mc-goal-info',info.approved_goal_pin?'已有独立批准 rev '+info.approved_goal_pin.approved_revision+' · '+info.approved_goal_pin.approved_sha256.slice(0,16)+'…；未勾选时不检查。':'没有本机可用独立批准目标；只核验路径。');
 mcAdd();text('mc-status','每次选中位置的实际访问均需列出，包含循环末尾 false。');
}
function mcPacket(){const s=mcState;if(!mcCurrent(s)||!s.rows.length)throw Error('先选择真实控制位置并明确访问。');
 const p=tpPacket(true);p.visits=s.rows.map(r=>{const c=s.info.control_sites[Number(r.sel.value)],n=Number(r.val.value);if(!c||!Number.isInteger(n)||n<0||n>=c.values.length)throw Error('期望控制访问不正确。');return {def_id:c.def_id,pc:c.pc,source_path:c.source_path,kind:c.kind,value:c.values[n]};});
 p.approved_goal_pin=$('mc-goal').checked?s.info.approved_goal_pin:null;p.goal_case_id=$('mc-goal').checked?$('mc-case').value||null:null;p.verify_all_for_unreachable=$('mc-prove').checked;return p;
}
function mcCard(m,actual){const row=element('div',null,'tp-observed-case');row.dataset[actual?'mcActual':'mcPredicted']=m.kind==='branch'?String(m.value):m.value;row.dataset.mcDef=m.def_id;row.dataset.mcPc=String(m.pc);
 row.append(element('strong',m.def_id+' · PC '+m.pc+' · '+(m.kind==='branch'?'条件 '+String(m.value):'case '+m.value)),element('p','完整dispatch序号 '+m.dispatch_index+' → PC '+m.successor_pc),element('p',m.source_path,'muted'));
 if(m.payload_json!==null)row.append(element('p',(actual?'实际':'预测')+'载荷：'+m.payload_json));
 if(actual){const b=button(m.node_id?'检查稳定真实节点 '+m.node_id:'打开实际共享定义',async()=>{await selectFunction(m.def_id);if(m.node_id)await inspectNode({node_id:m.node_id});},'secondary');b.dataset.mcAnchor=m.node_id||m.def_id;row.append(b);}return row;}
function mcShow(x){const w=x.witness,p=$('mc-prediction'),a=$('mc-actual'),g=$('mc-goal-results'),i=$('mc-input');mcClear();
 i.append(element('h4','输入与选择的投影视角'),element('p','明确有限域 '+(w.domain_count??'未知')+' · 路径候选 '+w.path_candidates+' · 独立批准候选 '+w.approved_path_candidates),element('p','规则：每个被选位置访问全部保留，未选位置省略，不是完整程序轨迹。'));
 if(w.selected_input_json)i.append(element('pre',w.selected_input_json));if(w.reason)i.append(element('p',w.reason,'muted'));
 p.append(element('h4','冻结的真实 checked IR 预测投影'),element('p','完整控制事件数 '+(w.predicted_full_control_count??'未知')+' · 展示 '+w.predicted_projection_cards.length+' 次受选访问'));
 for(const m of w.predicted_projection_cards)p.append(mcCard(m,false));
 const proof=w.status==='PROVEN_UNREACHABLE_UNDER_EXPLICIT_FINITE_DOMAIN',yes=w.status==='VERIFIED_PROJECTED_CONTROL_PATH';
 let stat=element('p',yes?'真实源与独立IR路径均和冻结预测吻合':proof?'完整有限输入域内实际证明不可达':'未知：无完整真实证明',yes||proof?'tp-match':'tp-unknown');stat.dataset.mcStatus=w.status;
 a.append(element('h4','真实 source + 独立 IR 投影'),stat,element('p','实际观察对次数 '+w.actual_observation_pair_attempts+' · fixed core 验证 '+w.fixed_source_ir_compatible_runs.length));
 for(const m of w.actual_projection_cards)a.append(mcCard(m,true));if(w.actual_value_json)a.append(element('h4','实际输出'),element('pre',w.actual_value_json));
 const st=element('p','独立业务目标：'+tpStatus(w.approved_goal_status),w.approved_goal_status==='observed_match'?'tp-match':w.approved_goal_status==='conflict'?'tp-conflict':'tp-unknown');st.dataset.mcGoalStatus=w.approved_goal_status;g.append(element('h4','独立批准目标（路径不等于批准）'),st);
 if(w.goal_cards){for(const c of w.goal_cards.observations){const row=element('div',null,'tp-goal-card tp-'+(c.status==='observed_match'?'match':c.status==='conflict'?'conflict':'unknown'));row.dataset.mcGoalValue=c.status;row.append(element('strong',c.channel+' · '+tpStatus(c.status)),element('p','目标：'+c.expected_json),element('p','实际：'+(c.actual_json??'未知')));g.append(row);}
 for(const r of w.goal_cards.relations){const row=element('div',null,'tp-relationship tp-'+(r.status==='observed_match'?'match':r.status==='conflict'?'conflict':'unknown'));row.dataset.mcGoalRelation=r.status;row.append(element('strong',r.from+' → '+r.to+' · '+tpStatus(r.status)),element('p',r.reason||r.kind));g.append(row);}if(w.goal_cards.omitted)g.append(element('p','有限展示省略 '+w.goal_cards.omitted+' 项。'));}
 text('mc-status','此操作未修改程序或批准目标。');
}
async function mcRun(){const s=mcState,epoch=++mcEpoch,p=mcPacket();text('mc-status','运行前固定混合预测，再完成真实双路径核验…');const x=await post('/api/typed-control-run',p);if(!mcCurrent(s)||epoch!==mcEpoch||!tpSame(x.program))return;mcShow(x);}
function mcEvent(id,fn){document.getElementById(id).addEventListener('click',async()=>{try{await fn();}catch(e){mcClear();text('mc-status',e.message);feedback(e.message,false);}});}
mcEvent('mc-open',mcOpen);mcEvent('mc-add',mcAdd);mcEvent('mc-run',mcRun);
for(const id of ['mc-goal','mc-case','mc-prove']){document.getElementById(id).addEventListener('input',invalidateTypedControl);document.getElementById(id).addEventListener('change',invalidateTypedControl);}
