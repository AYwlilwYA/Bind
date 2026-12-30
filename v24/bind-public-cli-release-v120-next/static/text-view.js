"use strict";
// Local human projection. The server routes all mutations through the original Project Gate.
let tvState=null;
function resetTextView(){
  tvState=null;
  show('text-view-panel',ui.session?.text_view_enabled===true);
  for(const id of ['text-view-editor','text-view-preview','text-view-commit','text-view-receipt'])show(id,false);
  $('text-view-editor').value='';$('text-view-editor').readOnly=true;
  text('text-view-info','点击读取所选函数。');text('text-view-receipt','');
}
function tvSame(state){return state===tvState&&ui.fn===state.definition_id&&JSON.stringify(ui.pin)===JSON.stringify(state.pin);}
function tvDirty(){
  if(!tvState)return;
  tvState.preview=null;show('text-view-commit',false);show('text-view-receipt',false);
  text('text-view-info','文本已编辑；尚未发布。');
}
async function loadTextView(){
  if(!ui.session.text_view_enabled||!ui.fn)return;
  resetTextView();
  const s={pin:ui.pin,definition_id:ui.fn,preview:null};tvState=s;
  const x=await post('/api/text-view',{pin:s.pin,definition_id:s.definition_id});
  if(!tvSame(s))return;
  if(JSON.stringify(x.program)!==JSON.stringify(s.pin)||x.definition_id!==s.definition_id)throw Error('文本身份不符');
  $('text-view-editor').value=x.text;$('text-view-editor').readOnly=!ui.session.text_edit_enabled;
  show('text-view-editor',true);show('text-view-preview',ui.session.text_edit_enabled===true);
  text('text-view-info',s.definition_id+' · rev '+s.pin.revision+' · '+s.pin.source_sha256.slice(0,12)+'…'+(ui.session.text_edit_enabled?' · 修改现有表达式':' · 只读'));
}
async function previewTextView(){
  const s=tvState;if(!s||!tvSame(s))return;
  tvDirty();const raw=$('text-view-editor').value;
  const x=await post('/api/text-preview',{pin:s.pin,definition_id:s.definition_id,text:raw});
  if(!tvSame(s)||$('text-view-editor').value!==raw)return;
  if(x.publication!=='not_published'||JSON.stringify(x.program)!==JSON.stringify(s.pin))throw Error('预览身份不符');
  s.preview={raw,token:x.preview?.preview_token,sha:x.candidate_source_sha256};
  show('text-view-receipt',true);text('text-view-receipt',JSON.stringify({candidate_source_sha256:s.preview.sha,request:x.request,preview_status:x.preview?.status},null,2));
  text('text-view-info','实际预览已返回，独立业务验收尚未通过；未发布。');
  show('text-view-commit',ui.session.allow_commit===true&&Boolean(s.preview.token));
}
async function commitTextView(){
  const s=tvState,p=s?.preview;if(!s||!p||!tvSame(s)||p.raw!==$('text-view-editor').value||!ui.session.allow_commit)return;
  s.preview=null;show('text-view-commit',false);
  const x=await post('/api/text-commit',{pin:s.pin,definition_id:s.definition_id,text:p.raw,preview_token:p.token});
  if(x.publication!=='published_by_original_Project_Gate_CAS'||x.new_program?.source_sha256!==p.sha)throw Error('发布身份不符，请重新读取权威');
  await refresh();await selectFunction(s.definition_id);await loadTextView();
  feedback('文本修改已通过真实独立验收并小提交。',true);
}
document.getElementById('text-view-load').addEventListener('click',()=>action(loadTextView));
document.getElementById('text-view-editor').addEventListener('input',tvDirty);
document.getElementById('text-view-preview').addEventListener('click',()=>action(previewTextView));
document.getElementById('text-view-commit').addEventListener('click',()=>action(commitTextView));
