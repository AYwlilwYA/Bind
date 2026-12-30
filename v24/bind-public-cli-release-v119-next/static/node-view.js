"use strict";
// Keep the current authority identity and raw numeric lexemes. Paths are
// only for locating a card against this current ProgramPin.
let nvState=null,nvCursor=0,nvScope=null;
function resetNodeView(){
 nvState=null;nvCursor=0;nvScope=null;
 show('node-view-panel',ui.session?.node_view_enabled===true);
 show('node-view-more',false);show('node-view-edit',false);show('node-view-commit',false);
 $('node-view-list-result').replaceChildren();$('node-view-neighbors').replaceChildren();
 for(const id of ['node-view-info','node-view-value','node-view-receipt'])text(id,'');
 $('node-view-id').value='';$('node-view-json').value='';
}
function attachNodeInspect(card,item){
 if(!ui.session?.node_view_enabled||item.kind==='unknown')return;
 const b=button('检查稳定节点',()=>inspectNode({definition_id:ui.fn,path:item.path},'find'),'secondary');
 b.dataset.inspectNodePath=JSON.stringify(item.path);card.append(b);
}
function nvPin(pin){return JSON.stringify(pin)===JSON.stringify(ui.pin);}
function nodeDirty(){
 if(nvState)nvState.preview=null;
 show('node-view-commit',false);text('node-view-receipt','');
}
function nodeOperation(){
 nodeDirty();
 let op=$('node-view-op').value;
 if(nvState?.node.kind!=='stmt'&&op!=='replace_node'){$('node-view-op').value='replace_node';op='replace_node';}
 show('node-view-json-label',op!=='delete_node');
}
async function inspectNode(request,actionName='inspect'){
 const pin=ui.pin;
 nvState=null;show('node-view-edit',false);show('node-view-commit',false);
 text('node-view-receipt','');text('node-view-value','');$('node-view-neighbors').replaceChildren();
 const x=await post('/api/node-'+actionName,{pin,...request});
 if(!nvPin(pin)||!nvPin(x.program))return;
 const n=x.node;nvState={pin,node:n,preview:null};
 $('node-view-id').value=n.node_id;
 text('node-view-info',n.node_id+' · '+n.definition_id+' · '+n.kind+' · 当前位置 '+n.path.join('/')+' · rev '+pin.revision+' · SHA '+n.node_sha);
 text('node-view-value',x.value_json??'子树超出界限；请选择较小节点。');
 $('node-view-json').value=x.value_json??'';$('node-view-op').value='replace_node';
 const neighbors=$('node-view-neighbors');
 for(const [label,id] of [['前驱',n.previous_node_id],['后继',n.next_node_id]]){
   if(id)neighbors.append(button(label+' '+id,()=>inspectNode({node_id:id}),'secondary'));
 }
 if(n.block_id)neighbors.append(element('span','所属块 '+n.block_id));
 show('node-view-edit',ui.session.node_edit_enabled===true&&x.value_json!==null&&['stmt','expr'].includes(n.kind));
 nodeOperation();
}
async function listNodes(next=false){
 const pin=ui.pin,fid=ui.fn;
 if(!next){nvCursor=0;nvScope=fid;$('node-view-list-result').replaceChildren();}
 if(nvCursor===null||fid!==nvScope)return;
 const x=await post('/api/node-list',{pin,definition_id:fid,cursor:nvCursor});
 if(!nvPin(pin)||ui.fn!==fid)return;
 const out=$('node-view-list-result');
 for(const r of x.nodes)out.append(button(r.node_id+' · '+r.kind+' · '+r.path.join('/'),()=>inspectNode({node_id:r.node_id}),'secondary'));
 nvCursor=x.next_cursor;show('node-view-more',nvCursor!==null);
}
function nodeRequest(){
 const n=nvState?.node,op=$('node-view-op').value;
 if(!n||!nvPin(nvState.pin))throw Error('请重新读取节点');
 if(n.kind!=='stmt'&&op!=='replace_node')throw Error('仅语句支持前后插入或删除');
 const base={op,node_id:n.node_id,old_node_sha:n.node_sha};
 if(op!=='replace_node')base.block_id=n.block_id;
 // Do not parse selected value into JS Number: keep exact raw JSON lexemes.
 const head=JSON.stringify(base);
 return op==='delete_node'?head:head.slice(0,-1)+',"value":'+$('node-view-json').value+'}';
}
async function previewNode(){
 const s=nvState;if(!s)return;
 nodeDirty();const raw=nodeRequest();
 const x=await post('/api/node-preview',{pin:s.pin,request_json:raw});
 if(nvState!==s||!nvPin(s.pin)||raw!==nodeRequest())return;
 const p=x.preview;s.preview={raw,token:p.preview_token,sha:p.candidate_source_sha256};
 text('node-view-receipt',JSON.stringify(p,null,2));
 show('node-view-commit',ui.session.allow_commit===true&&Boolean(p.preview_token));
}
async function commitNode(){
 const s=nvState,p=s?.preview;if(!p||!nvPin(s.pin)||p.raw!==nodeRequest()||!ui.session.allow_commit)return;
 s.preview=null;show('node-view-commit',false);
 const x=await post('/api/node-commit',{pin:s.pin,request_json:p.raw,preview_token:p.token,candidate_sha256:p.sha});
 if(x.previous_program.store_id!==s.pin.store_id||x.program.source_sha256!==p.sha||x.gate_status!=='tested')throw Error('发布身份不符，请重新读取权威');
 const deleted=$('node-view-op').value==='delete_node';
 await refresh();await selectFunction(s.node.definition_id);
 if(!deleted)await inspectNode({node_id:s.node.node_id});
 feedback('实际独立验收 '+x.gate_case_count+' 例，小提交已发布。',true);
}
for(const [id,fn] of [['node-view-inspect',()=>inspectNode({node_id:$('node-view-id').value})],['node-view-list',()=>listNodes()],['node-view-more',()=>listNodes(true)],['node-view-preview',previewNode],['node-view-commit',commitNode]])document.getElementById(id).addEventListener('click',()=>action(fn));
document.getElementById('node-view-op').addEventListener('change',nodeOperation);
document.getElementById('node-view-json').addEventListener('input',nodeDirty);
