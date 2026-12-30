"use strict";
let tnState=null,tnPreview=null,tnGeneration=0;
function tnReset(){
 tnState=null;tnPreview=null;tnGeneration++;
 show('typed-node-panel',ui.session?.typed_node_enabled===true);
 for(const id of ['tn-matches','tn-cases','tn-exits','tn-fields','tn-impact'])$(id).replaceChildren();
 text('tn-status','');text('tn-receipt','');show('tn-commit',false);
}
function tnInvalidate(){tnPreview=null;tnGeneration++;show('tn-commit',false);text('tn-receipt','');}
function tnType(t){
 if(t===null||t===undefined)return '类型未知（没有精确直接来源）';
 if(typeof t==='string')return ({i64:'整数',text:'文本',bool:'真假',unit:'空值'})[t]||t;
 if(t.record)return '记录 {'+Object.entries(t.record).map(([k,v])=>k+': '+tnType(v)).join('，')+'}';
 return JSON.stringify(t);
}
function tnBtn(label,fn){return button(label,fn,'secondary')}
function tnEdit(base,op,value){return {...{op,node_id:base.node_id,old_node_sha:base.node_sha},...(value===undefined?{}:{value})}}
async function tnLoad(){
 const pin=ui.pin,fid=ui.fn;tnReset();if(!ui.session.typed_node_enabled||!fid)return;
 const x=await post('/api/typed-node-cards',{pin,definition_id:fid});
 if(!nvPin(pin)||fid!==ui.fn)return;tnState={pin,fid,x};const edit=ui.session.node_edit_enabled===true;
 const matches=$('tn-matches'),cases=$('tn-cases'),exits=$('tn-exits'),fields=$('tn-fields'),impact=$('tn-impact');
 for(const m of x.matches){
  const d=element('div',null,'tn-card');d.append(element('strong','匹配 '+(m.target||'其他值')+' · '+m.handled_cases.join(' / ')));
  if(m.target)d.append(tnBtn('打开被调用定义',()=>selectFunction(m.target)));
  if(edit){const input=element('input');input.placeholder='新增分支名';input.addEventListener('input',tnInvalidate);d.append(input,tnBtn('检查新增空分支',()=>tnPlan({...tnEdit(m,'add_case'),case_id:input.value,value:{body:[]}})));}
  matches.append(d);
 }
 for(const c of x.cases){
  const d=element('div',null,'tn-card');d.append(element('strong','分支 '+c.tag),element('p','载荷 '+(c.binder||'未绑定')+' : '+tnType(c.payload_type)));
  if(c.binder_id)d.append(tnBtn('查看载荷绑定',()=>inspectNode({node_id:c.binder_id})));
  if(edit)d.append(tnBtn('检查移除此分支',()=>tnPlan(tnEdit(c,'remove_case'))));
  cases.append(d);
 }
 for(const field of x.fields){
  const d=element('div',null,'tn-card');d.append(element('strong',field.case+'：读取 '+field.binder+'.'+field.field),element('p','字段类型 '+tnType(field.field_type)));
  if(edit){const select=element('select');select.dataset.tnField=field.node_id;
   for(const c of field.choices){const o=element('option',c.name+' · '+tnType(c.type));o.value=c.name;select.append(o);}
   select.value=field.field;select.addEventListener('change',tnInvalidate);
   const b=tnBtn('预览改接字段',()=>tnPlan(tnEdit(field,'replace_node',{op:'prim',name:'get',args:[{op:'ref',id:field.binder},{op:'const',value:select.value}]})));b.dataset.tnEdit=field.node_id;d.append(select,b);
  }
  fields.append(d);
 }
 for(const e of x.exits){
  const d=element('div',null,'tn-card');d.append(element('strong','出口 '+e.tag),element('p',tnType(e.payload_type)));
  for(const prod of x.producers.filter(p=>p.tag===e.tag))d.append(tnBtn('查看产生此出口的语句',()=>inspectNode({node_id:prod.node_id})));
  if(edit)d.append(tnBtn('检查移除此出口',()=>tnPlan(tnEdit(e,'remove_exit'))));exits.append(d);
 }
 if(x.exits.length&&edit){
  const d=element('div',null,'tn-card'),name=element('input'),typ=element('select');name.placeholder='新增出口名';name.addEventListener('input',tnInvalidate);
  for(const t of ['i64','text','bool','unit']){const o=element('option',tnType(t));o.value=t;typ.append(o);}typ.value='i64';typ.addEventListener('change',tnInvalidate);
  d.append(element('strong','新增类型化出口'),name,typ,tnBtn('检查新增出口',()=>tnPlan({op:'add_exit',definition_id:fid,expected_definition_sha:x.definition_sha,exit_id:name.value,payload_type:typ.value})));exits.append(d);
 }
 for(const r of x.direct_consumers){
  const d=element('div',null,'tn-card');d.append(element('span',r.definition_id+' → '+(r.match?'直接匹配：'+r.match.cases.join(' / '):'非直接匹配，其他影响未知')),tnBtn('打开调用者',()=>selectFunction(r.definition_id)));impact.append(d);
 }
 text('tn-status','版本 '+pin.revision+' · '+x.note+' 覆盖：'+x.coverage);
}
async function tnPlan(req){
 if(!tnState||!nvPin(tnState.pin)||!ui.session.node_edit_enabled)return;
 tnInvalidate();const s=tnState,raw=JSON.stringify(req),generation=tnGeneration;
 text('tn-status','原编译器实际检查候选；尚未更新。');
 try{
  const r=await post('/api/node-preview',{pin:s.pin,request_json:raw});if(s!==tnState||!nvPin(s.pin)||generation!==tnGeneration)return;
  const p=r.preview;tnPreview={raw,token:p.preview_token,sha:p.candidate_source_sha256,state:s};
  text('tn-receipt','预览通过；原节点保留 '+p.change.preserved_node_count+'，新节点 '+p.change.allocated_node_ids.length+'，退役 '+p.change.retired_node_ids.length+'。旧业务用例尚未执行。');
  show('tn-commit',ui.session.allow_commit===true&&!!p.preview_token);
 }catch(e){text('tn-receipt','拒绝候选（原版本未变）：'+e.message);throw e;}
}
async function tnCommit(){
 const p=tnPreview;if(!p||p.state!==tnState||!nvPin(p.state.pin)||!ui.session.allow_commit)return;
 tnInvalidate();
 const r=await post('/api/node-commit',{pin:p.state.pin,request_json:p.raw,candidate_sha256:p.sha,preview_token:p.token});
 if(r.previous_program.store_id!==p.state.pin.store_id||r.program.source_sha256!==p.sha||r.gate_status!=='tested')throw Error('实际发布身份不符');
 await refresh();await selectFunction(p.state.fid);await tnLoad();
 text('tn-receipt','实际独立验收 '+r.gate_case_count+' 例通过，小提交版本 '+r.program.revision+'。');
}
document.getElementById('tn-load').addEventListener('click',()=>action(tnLoad));
document.getElementById('tn-commit').addEventListener('click',()=>action(tnCommit));
