"use strict";
let tdView=null,tdDraft=null,tdPreview=null,tdGen=0;
function tdReset(){
 tdView=null;tdDraft=null;tdPreview=null;tdGen++;
 show('td-panel',ui.session?.typed_signature_enabled===true);show('td-form',false);show('td-preview',false);show('td-commit',false);
 $('td-port').replaceChildren();$('td-sites').replaceChildren();$('td-refs').replaceChildren();text('td-status','');
}
function tdDirty(full=false){tdGen++;tdPreview=null;show('td-commit',false);text('td-status','');if(full){tdDraft=null;show('td-preview',false);$('td-sites').replaceChildren();$('td-refs').replaceChildren();}}
async function tdOpen(){
 tdReset();const pin=ui.pin,fid=ui.fn,x=await post('/api/typed-signature-view',{pin,definition_id:fid});
 if(!tsSame(pin)||fid!==ui.fn)return;tdView=x;
 $('td-port').append(tsOpt('选择待删除端口',''));for(const [p,t]of Object.entries(x.ports))$('td-port').append(tsOpt(p+' · '+JSON.stringify(t),p));
 $('td-port').value='';show('td-form',true);
}
function tdDesign(){return {definition_id:tdView.definition_id,expected_definition_sha:tdView.definition_sha,port_id:$('td-port').value};}
async function tdMakeDraft(){
 tdDirty(true);const v=tdView,g=tdGen;if(!v||!tsSame(v.program))return;
 const design=tdDesign();if(!design.port_id)throw Error('请选择要删除的端口');
 const x=await post('/api/typed-signature-delete-draft',{pin:v.program,request_json:JSON.stringify(design)});
 if(v!==tdView||tdGen!==g||!tsSame(v.program))return;
 const sites=[],refs=[];tdDraft={design,hash:x.draft_sha256,pin:v.program,type:x.removed_type,sites,refs};
 for(const c of x.sites){
  const d=element('div','','tn-card');d.append(element('strong',c.owner+'：'+c.old_evaluation_order.join(' → ')+'，删除 '+design.port_id),element('p','将不再求值：'+c.removed_argument_label));
  const chk=element('input');chk.setAttribute('type','checkbox');chk.dataset.tdSite=c.call_node_id;chk.addEventListener('change',()=>tdDirty());const label=element('label','确认移除此调用实参');label.append(chk);d.append(label);$('td-sites').append(d);sites.push({c,chk});
 }
 for(const r of x.body_references){
  const d=element('div','','tn-card');d.append(element('strong','函数体仍读取 '+design.port_id+' · '+r.path.join('/')));
  const mode=element('select');mode.dataset.tdRef=r.node_id;mode.append(tsOpt('明确选择替代值',''),tsOpt('常量','const'),tsOpt('可见变量','ref'));mode.value='';
  const value=element('input');value.dataset.tdValue=r.node_id;value.placeholder='例如0或变量名';mode.addEventListener('change',()=>tdDirty());value.addEventListener('input',()=>tdDirty());d.append(mode,value);$('td-refs').append(d);refs.push({r,mode,value});
 }
 text('td-status',sites.length+' 个实际调用需确认；'+refs.length+' 个函数体引用需明确替代。');show('td-preview',true);
}
function tdPacket(){
 const d=tdDraft;if(!d||!tsSame(d.pin)||JSON.stringify(d.design)!==JSON.stringify(tdDesign()))throw Error('请重新读取删除草案');
 const confirmations=[],replacements=[];
 for(const {c,chk}of d.sites){if(!chk.checked)throw Error('请逐个确认将删除的调用实参');confirmations.push({call_node_id:c.call_node_id,old_node_sha:c.old_node_sha,removed_argument_node_id:c.removed_argument_node_id,removed_argument_sha:c.removed_argument_sha});}
 for(const {r,mode,value}of d.refs){
  const b={node_id:r.node_id,old_node_sha:r.old_node_sha};
  if(mode.value==='const')replacements.push(JSON.stringify(b).slice(0,-1)+',"value":{"op":"const","value":'+tsLiteral(d.type,value.value)+'}}');
  else if(mode.value==='ref'&&value.value)replacements.push(JSON.stringify({...b,value:{op:'ref',id:value.value}}));
  else throw Error('每个仍读取原端口的位置都要明确选择替代值');
 }
 return JSON.stringify({design:d.design,draft_sha256:d.hash,confirmations}).slice(0,-1)+',"replacements":['+replacements.join(',')+']}';
}
async function tdCheck(){
 tdDirty();const d=tdDraft,g=tdGen,raw=tdPacket();
 const x=await post('/api/typed-signature-delete-preview',{pin:d.pin,request_json:raw});
 if(d!==tdDraft||g!==tdGen||!tsSame(d.pin))return;const p=x.preview;
 tdPreview={d,raw,token:p.preview_token,sha:p.candidate_source_sha256};text('td-status','真实静态检查通过；保留 '+p.change.preserved_node_count+' 个节点，退役 '+p.change.retired_node_ids.length+' 个实参节点。原独立用例尚未执行。');show('td-commit',ui.session.allow_commit===true&&!!p.preview_token);
}
async function tdCommit(){
 const p=tdPreview;if(!p||!tsSame(p.d.pin)||p.raw!==tdPacket())return;tdDirty();
 const x=await post('/api/typed-signature-delete-commit',{pin:p.d.pin,request_json:p.raw,preview_token:p.token,candidate_sha256:p.sha});
 if(x.program.source_sha256!==p.sha||x.previous_program.store_id!==p.d.pin.store_id)throw Error('真实发布身份不符');
 await refresh();await selectFunction(p.d.design.definition_id);await tdOpen();
 text('td-status','真实小提交 rev '+x.program.revision+'；'+x.gate_case_count+' 个独立用例通过，'+x.change.direct_call_migrations.length+' 个调用同步删除。');
}
for(const [id,f]of [['td-open',tdOpen],['td-draft',tdMakeDraft],['td-preview',tdCheck],['td-commit',tdCommit]])document.getElementById(id).addEventListener('click',()=>action(f));
document.getElementById('td-port').addEventListener('change',()=>tdDirty(true));
