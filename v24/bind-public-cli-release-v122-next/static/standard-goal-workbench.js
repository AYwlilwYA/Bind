"use strict";
let sg={generation:0,info:null,nav:null,keys:null,node:null,fields:[]};
function sgSame(p,g){return JSON.stringify(p)===JSON.stringify(ui.pin)&&g===sg.generation;}
function sgApi(action,body={}){return post('/api/standard-goal-workbench',{pin:ui.pin,action,...body});}
function sgStatus(s){text('sg-status',s);}
function sgOptions(id,rows){const e=$(id);e.replaceChildren();for(const [v,l] of rows){const o=element('option',l);o.value=v;e.append(o);}}
function sgCard(title,detail){const e=element('div','');e.className='panel';e.append(element('strong',title),element('pre',detail));return e;}
function sgClearResults(){for(const id of ['sg-matrix','sg-actual','sg-repair','sg-proposal'])$(id).replaceChildren();}
function sgReset(){sg.generation++;sg.info=null;sg.nav=null;sg.keys=null;sg.node=null;sg.fields=[];for(const id of ['sg-cases','sg-objectives','sg-field-choices','sg-keys'])$(id).replaceChildren();sgClearResults();}
async function standardGoalRefresh(session){
 sgReset();show('standard-goal-panel',!!session.standard_goal_ui);if(!session.standard_goal_ui)return;
 const p=ui.pin,g=sg.generation,x=await sgApi('info');if(!sgSame(p,g))return;sg.info=x;
 text('sg-root','实际入口 '+x.root+'；原独立批准目标及输入 SHA 已核对。只读目标工作流，不提交。');
 const cases=$('sg-cases');for(const [k,list]of [['覆盖输入',x.coverage_cases],['修复核验输入',x.repair_cases]]){cases.append(element('h4',k));for(const c of list){const box=sgCard(c.id+' · 已批准 rev '+c.approved_revision,c.input_text);box.dataset.sgVerified=c.hash_verified?'true':'false';box.append(element('small','输入 '+c.input_sha256.slice(0,16)+'… / 目标 '+c.approved_sha256.slice(0,16)+'…'));cases.append(box);}}
 for(const o of x.objectives){const l=element('label','');const ch=element('input','');ch.type='checkbox';ch.checked=true;ch.dataset.sgObjective=o.id;ch.addEventListener('change',()=>{sg.generation++;sgClearResults();});l.append(ch,element('span',o.id+'（'+o.steps+' 个固定探索步骤）'));const detail=element('details','');detail.append(element('summary','目标路径（选择的探索项，不是实际执行）'));const list=element('ol','');for(const v of o.sites)list.append(element('li',v.def_id+' · '+v.kind+' → '+String(v.value)));detail.append(list);l.append(detail);$('sg-objectives').append(l);}
 await sgNavigate(0);sgStatus('请选择原目标项，或选择真实字段节点，运行有限候选核验。');
}
async function sgNavigate(offset){const p=ui.pin,g=sg.generation,x=await sgApi('definitions',{offset});if(!sgSame(p,g))return;sg.nav=x;sgOptions('sg-definition',x.rows.map(z=>[z.id,z.id]));$('sg-prev').disabled=x.offset===0;$('sg-next').disabled=x.next_offset===null;text('sg-page',x.offset+'–'+(x.offset+x.rows.length)+' / '+x.total+' 个真实定义');}
async function sgKeys(){const p=ui.pin,g=++sg.generation,f=$('sg-definition').value;if(!f)return;const x=await sgApi('keys',{definition_id:f});if(!sgSame(p,g))return;sg.keys=x.keys;sg.node=null;sg.fields=[];$('sg-field-choices').replaceChildren();sgOptions('sg-keys',x.keys.map(v=>[v.node_id,v.node_id+' · '+v.current+' · '+v.path.join('/')]));if(x.keys.length){$('sg-keys').value=x.keys[0].node_id;sgOpenKey();}sgStatus('该定义的 '+x.keys.length+' 个实际字段 get 键。'+(x.omitted?'有 '+x.omitted+' 个未投影。':'')+(x.unscanned_nodes?'另有 '+x.unscanned_nodes+' 个节点尚未读取。':''));}
function sgOpenKey(){sg.generation++;const n=(sg.keys||[]).find(x=>x.node_id===$('sg-keys').value);sg.node=n||null;sg.fields=[];$('sg-field-choices').replaceChildren();if(!n)return;text('sg-selected','稳定节点 '+n.node_id+' · 当前字段 '+n.current);for(const c of n.candidates)sgAddChoice(c.value,c.sources.join('；'));}
function sgAddChoice(v,why){if(!v||sg.fields.includes(v))return;if(sg.fields.length>=12){sgStatus('候选展示限制12个；执行≤6个');return;}sg.generation++;sg.fields.push(v);const l=element('label',''),ch=element('input','');ch.type='checkbox';ch.checked=false;ch.dataset.sgField=v;ch.addEventListener('change',()=>{sg.generation++;sgClearResults();});l.append(ch,element('span',v+'（'+why+'）'));$('sg-field-choices').append(l);}
function sgChecked(box,key){const result=[];for(const l of $(box).children)for(const c of l.children)if(c.dataset?.[key]!==undefined&&c.checked)result.push(c.dataset[key]);return result;}
function sgTrace(){return Number($('sg-trace').value);}
function sgRelations(rows){const e=element('div','');for(const v of rows||[]){const n=element('p',(v.from||'')+' → '+(v.to||'')+' · '+v.kind+' · '+v.status);n.dataset.sgRelation=v.status;e.append(n);}return e;}
async function sgCoverage(){
 const ids=sgChecked('sg-objectives','sgObjective'),p=ui.pin,g=++sg.generation;if(!ids.length)throw Error('至少选择一个固定原目标项');
 sgClearResults();sgStatus('真实IR预测，然后实际源/独立IR核验。');
 const x=await sgApi('coverage',{objective_ids:ids,max_actual_inputs:Number($('sg-max-inputs').value),trace_limit:sgTrace()});if(!sgSame(p,g))return;
 for(const r of x.matrix){const e=sgCard(r.id,'预测覆盖：'+r.covers.join('、'));e.dataset.sgMatrix=r.id;$('sg-matrix').append(e);}
 $('sg-matrix').append(sgCard('有限目录选择','预测最小数 '+String(x.selection.minimum_cardinality_in_complete_catalog??'未知')+'；实际验证最小数 '+String(x.verified_min??'未知')+'。不是全输入最优或证明。'));
 for(const a of x.actuals){const e=sgCard(a.id+' · '+a.actual_status,'实际路径核证 '+a.path_verified+'；实际 '+String(a.actual_steps??'未知')+' 步');e.dataset.sgActual=a.actual_status;e.append(sgRelations(a.relations));if(a.flow){const list=element('ol','');e.append(element('p',a.flow.event_stream_complete?'实际分支/匹配顺序（完整事件流）':'仅实际保留前缀，未知后续'));for(const v of a.flow.ordered_actual_decisions){const q=element('li',v.definition_id+' · '+(v.node_id||'派生/未映射')+' → '+(v.kind==='branch'?(v.value?'是':'否'):String(v.value)));q.dataset.sgActualDecision=v.kind;list.append(q);}e.append(list);} $('sg-actual').append(e);}
 sgStatus(x.actual_status+'。仅原批准目录的实际证据，未提交。');
}
async function sgRepair(){
 if(!sg.node)throw Error('先选择实际稳定字段节点');const vs=sgChecked('sg-field-choices','sgField');if(!vs.length||vs.length>6)throw Error('明确选择1–6个候选，不能猜业务');
 const p=ui.pin,g=++sg.generation,n=sg.node;sgClearResults();sgStatus('实际旧字段冲突定位、候选真实Gate与原独立目标核验。');
 const x=await sgApi('repair',{node_id:n.node_id,old_node_sha:n.node_sha,allowed_fields:vs,trace_limit:sgTrace()});if(!sgSame(p,g))return;
 for(const a of x.baseline){const e=sgCard('原程序 '+a.goal_id+' · '+a.status,'实际 '+String(a.actual_steps??'未知')+' 步');e.dataset.sgBaseline=a.status;e.append(sgRelations(a.relations));$('sg-actual').append(e);}
 for(const a of x.anchors){const e=sgCard('真实冲突 '+a.node_id,'原目标字段 '+a.approved_field+' → 实际读取 '+JSON.stringify(a.actual_field)+'\n'+a.actual_get_path);e.dataset.sgAnchor=a.node_id;$('sg-repair').append(e);}
 for(const c of x.candidates){const e=sgCard(c.value+' · '+c.status,c.actuals.map(a=>a.goal_id+': '+a.status).join('\n')+(c.error_code?'\n'+c.error_code:''));e.dataset.sgCandidate=c.value;e.dataset.sgCandidateStatus=c.status;$('sg-repair').append(e);}
 if(x.proposal){const e=sgCard('有限唯一提案：'+x.proposal.value,x.proposal.message+'\n实际Gate '+x.proposal.gate_status+'\n候选源 '+x.proposal.candidate_source_sha256.slice(0,16)+'…');e.dataset.sgProposal=x.proposal.value;$('sg-proposal').append(e);}
 else $('sg-proposal').append(element('p','没有可确认的唯一提案；歧义或证据不足保留 UNKNOWN。'));
 sgStatus(x.actual_status+'。未提交，原独立目标未修改。');
}
async function sgAction(fn){try{await fn();}catch(e){sgStatus(e.message||String(e));}}
for(const [id,fn]of Object.entries({'sg-prev':()=>sgNavigate(Math.max(0,sg.nav.offset-48)),'sg-next':()=>sgNavigate(sg.nav.next_offset),'sg-load-keys':sgKeys,'sg-coverage-run':sgCoverage,'sg-repair-run':sgRepair,'sg-add-field':()=>{const v=$('sg-custom-field').value.trim();if(v)sgAddChoice(v,'用户明确输入，不推断批准');$('sg-custom-field').value='';}}))document.getElementById(id).addEventListener('click',()=>sgAction(fn));
document.getElementById('sg-keys').addEventListener('change',sgOpenKey);

for(const id of ['sg-trace','sg-max-inputs'])document.getElementById(id).addEventListener('input',()=>{sg.generation++;sgClearResults();});
document.getElementById('sg-definition').addEventListener('change',()=>{sg.generation++;sg.keys=null;sg.node=null;sg.fields=[];$('sg-keys').replaceChildren();$('sg-field-choices').replaceChildren();sgClearResults();});
