"use strict";
// Stable node editor is an explicit current-pin UI over the original signature
// CLI. All hashes/identities originate from real receipts, never typed by user.
let nsState=null,nsEpoch=0;
function nsEnabled(){return ui.session?.node_signature_draft_enabled===true&&!ui.session?.historical;}
function nsPin(s){return s&&ui.fn===s.id&&JSON.stringify(ui.pin)===JSON.stringify(s.pin)&&nsEnabled();}
function nsSet(id,opts){const sel=$(id);sel.replaceChildren();for(const o of opts){const e=element('option',o.label);e.value=o.value;sel.append(e);}if(opts.length)sel.value=opts[0].value;}
function resetNodeSignature(){nsState=null;nsEpoch++;show('ns-panel',false);show('ns-open',false);show('ns-actions',false);show('ns-commit',false);$('ns-commit').disabled=true;}
function renderNodeSignatureOpen(d){show('ns-open',nsEnabled()&&d.definition?.kind==='definition');}
function attachNodeSignatureCall(ref,box){
 if(!nsEnabled()||ref.source_op!=='call'||!ref.target||!ref.anchor)return;
 const b=button('编辑共享签名',async()=>{const from=ui.fn;ui.callBack.push({id:from,path:ref.path,anchor:ref.anchor});await selectFunction(ref.target);await openNodeSignature();},'secondary');
 b.dataset.nsCallTarget=ref.target;box.append(b);
}
function nsInvalidate(dropDraft=true){
 nsEpoch++;const s=nsState;if(s){s.preview=null;if(dropDraft){s.draft=null;s.inputs=[];$('ns-sites').replaceChildren();show('ns-actions',false);}}
 show('ns-commit',false);$('ns-commit').disabled=true;$('ns-migrations').replaceChildren();text('ns-publication','');
}
function nsPortIds(){return nsState?.ports.map(p=>p.id)||[];}
function nsOrder(){const old=nsPortIds(),p=$('ns-port').value.trim(),i=Number($('ns-insert').value);if(!Number.isInteger(i)||i<0||i>old.length)throw Error('明确选择显示位置。');return [...old.slice(0,i),p,...old.slice(i)];}
function nsSignaturePreview(){
 if(!nsState)return;
 const p=$('ns-port').value.trim(),type=$('ns-type').value;
 try{text('ns-new-signature',nsState.id+'('+nsOrder().map(v=>v===p?(p||'新端口')+': '+(type||'?'):v).join(', ')+')；显示顺序与真实求值顺序独立。');}catch{ text('ns-new-signature','请选择端口显示位置');}
 show('ns-derive',$('ns-mode').value==='derived');show('ns-right-label',$('ns-op').value!=='ref');
}
function nsFormChanged(){if(!nsState)return;nsInvalidate(true);text('ns-status','表单已修改；请重新建立草案。');nsSignaturePreview();}
async function nsOverview(next=false){
 const s=nsState;if(!nsPin(s))return;if(!next){s.next=0;$('ns-overview').replaceChildren();}
 if(s.next===null)return;
 const x=await post('/api/node-signature-view',{pin:s.pin,definition_id:s.id,offset:s.next});if(!nsPin(s)||nsState!==s)return;
 if(JSON.stringify(x.program)!==JSON.stringify(s.pin)||x.definition_id!==s.id)throw Error('调用者回执身份不符。');
 for(const v of x.rows){
  const card=element('div','','ns-site');card.dataset.nsCaller=v.owner;card.append(element('strong',v.owner+' · '+v.relation));
  const wires=element('div','','ns-wire');
  if(v.arguments)for(const a of v.arguments)wires.append(element('span',a.label+' → '+a.port_id,'ns-chip'));
  else wires.append(element('span','实参未展开或此引用不是已解析直接调用。','muted'));
  card.append(wires);$('ns-overview').append(card);
 }
 s.next=x.next_offset;show('ns-more',s.next!==null);
 text('ns-overview-status',x.total+' 条显式引用；当前已读 '+(x.offset+x.rows.length)+' 条。未知/非直接引用不会猜测。');
}
async function openNodeSignature(){
 if(!nsEnabled()||ui.current?.definition.kind!=='definition')throw Error('当前不是可编辑稳定节点工作区。');
 const d=ui.current.definition;nsState={pin:ui.pin,id:ui.fn,fp:d.fingerprint,ports:d.ports||[],body:null,draft:null,preview:null,inputs:[],next:0};nsEpoch++;
 show('ns-panel',true);show('ns-actions',false);show('ns-commit',false);$('ns-commit').disabled=true;
 text('ns-definition',d.id+' · 当前版本 '+ui.pin.revision+' · 同一个共享定义');
 const box=$('ns-current-ports');box.replaceChildren();for(const p of nsState.ports)box.append(element('span',p.id+' : '+JSON.stringify(p.type),'ns-chip'));
 box.append(element('span','返回 '+JSON.stringify(d.returns),'ns-chip'));
 $('ns-port').value='';$('ns-mode').value='explicit';$('ns-op').value='ref';
 const types=['i64','bool','text','unit'].map(t=>({value:JSON.stringify(t),label:t}));for(const p of nsState.ports)types.push({value:JSON.stringify(p.type),label:'沿用 '+p.id+' 类型 '+JSON.stringify(p.type)});
 nsSet('ns-type',types);nsSet('ns-insert',Array.from({length:nsState.ports.length+1},(_,i)=>({value:String(i),label:i===nsState.ports.length?'放在最后':'在 '+nsState.ports[i].id+' 前'})));$('ns-insert').value=String(nsState.ports.length);
 const ports=nsState.ports.map(p=>({value:p.id,label:p.id+' : '+JSON.stringify(p.type)}));nsSet('ns-left',ports);nsSet('ns-right',ports);if(ports.length>1)$('ns-right').value=ports[1].value;
 text('ns-body-status','原函数本体不改变。');text('ns-status','选择端口类型与明确新值连接。');text('ns-publication','');$('ns-sites').replaceChildren();$('ns-migrations').replaceChildren();nsSignaturePreview();
 await nsOverview();
}
function nsCaptureBody(){
 const s=nsState,n=nvState?.node;if(!nsPin(s)||!nvState||JSON.stringify(nvState.pin)!==JSON.stringify(s.pin)||n?.definition_id!==s.id||n.kind!=='expr')throw Error('先在当前定义的稳定节点列表点击一个表达式，不能猜测本体位置。');
 s.body={node_id:n.node_id,old_node_sha:n.node_sha};nsInvalidate(true);text('ns-body-status','将所选表达式（'+n.node_id+'）替换成新端口读取；仅草案。');
}
function nsClearBody(){if(!nsPin(nsState))return;nsState.body=null;nsInvalidate(true);text('ns-body-status','原函数本体不改变。');}
function nsDerivation(){
 const p=nsPortIds(),a=$('ns-left').value,b=$('ns-right').value,op=$('ns-op').value;
 if(!p.includes(a)||!['ref','add','sub','mul','div','mod','eq','ne','lt','le','gt','ge'].includes(op)||(op!=='ref'&&!p.includes(b)))throw Error('请选择实际旧端口及明确运算，不推测业务意图。');
 const left={op:'ref',id:a};return op==='ref'?left:{op:'prim',name:op,args:[left,{op:'ref',id:b}]};
}
async function nsDraft(){
 const s=nsState;if(!nsPin(s))throw Error('重新读取当前共享定义。');
 nsInvalidate(true);const gen=nsEpoch,p=$('ns-port').value.trim();if(!p||nsPortIds().includes(p))throw Error('请选择非空且未使用的新端口名称。');
 const req={definition_id:s.id,expected_definition_sha:s.fp,port_id:p,type_json:$('ns-type').value,display_order:nsOrder(),body_edit:s.body?{...s.body,value_json:JSON.stringify({op:'ref',id:p})}:null};
 if($('ns-mode').value==='derived')req.derivation_json=JSON.stringify(nsDerivation());
 const x=await post('/api/signature-draft',{pin:s.pin,request:req});
 if(!nsPin(s)||nsState!==s||gen!==nsEpoch)throw Error('草案期间输入变化；请重新建立。');
 if(JSON.stringify(x.program)!==JSON.stringify(s.pin)||x.draft?.request?.definition_id!==s.id)throw Error('签名草案身份不符。');
 s.draft=x;s.inputs=[];const d=x.draft.planner_draft,derived=Object.hasOwn(x.draft.request,'derivation');
 const box=$('ns-sites');box.replaceChildren();
 for(const p of x.site_cards){
  const card=element('div','','ns-site');card.dataset.nsSite=p.site_id;card.dataset.nsOwner=p.owner;card.dataset.nsCallNode=p.call_node_id;
  card.append(element('strong',p.owner+' · 调用 '+p.call_node_id));const wires=element('div','','ns-wire');
  for(const a of p.arguments)wires.append(element('span',a.label+' → '+a.port_id,'ns-chip'));
  wires.append(element('span','○ '+p.new_slot.port_id+' : '+JSON.stringify(p.new_slot.declared_type),'ns-new'));card.append(wires);
  card.append(element('p','原求值 '+p.old_evaluation_order.join(' → ')+'；新值在旧边之后明确计算。','muted'));
  if(derived){card.append(element('span','明确派生规则，等待真实检查。','ns-pending'));box.append(card);continue;}
  const row=element('div','','ns-row'),select=element('select');select.setAttribute('aria-label','新实参选择 '+p.owner);
  select.dataset.nsBinding=p.site_id;
  const opts=[{label:'尚未连接',value:''},...Array.from(new Set(p.arguments.filter(a=>a.ref_id!==null).map(a=>a.ref_id))).map(id=>({label:'读取现有变量 '+id,value:'ref:'+id}))];
  if(['"i64"','"bool"','"text"','"unit"'].includes(req.type_json))opts.push({label:'明确常量',value:'const'});
  for(const o of opts){const el=element('option',o.label);el.value=o.value;select.append(el);}select.value='';
  const input=element('input');input.type='text';input.placeholder=req.type_json==='"i64"'?'整数原值':req.type_json==='"bool"'?'true / false':req.type_json==='"unit"'?'null':'文本内容';input.dataset.nsConstant=p.site_id;input.className='hidden';
  const status=element('span','尚未连接','ns-pending');const touch=()=>{nsInvalidate(false);input.classList.toggle('hidden',select.value!=='const');status.textContent=select.value?'有明确输入，待检查':'尚未连接';status.className=select.value?'ns-bound':'ns-pending';};
  select.addEventListener('change',touch);input.addEventListener('input',touch);
  row.append(select,input,status);card.append(row);box.append(card);s.inputs.push({p,select,input,type:req.type_json});
 }
 for(const b of d.blockers)box.append(element('p','存在未知/待决引用，禁止发布。'+String(b.owner??b.kind??''),'ns-pending'));
 show('ns-actions',true);text('ns-status',x.site_cards.length+' 个真实调用；'+(derived?'明确派生，等待检查。':'每处新端口须明确连接。')+' '+d.blockers.length+' 个待决引用。');feedback('已建立原CLI稳定节点签名草案；未修改程序。',true);
}
function nsConstant(txt,type){
 if(type==='"i64"'){if(!/^-?(?:0|[1-9][0-9]*)$/.test(txt)||txt.length>20)throw Error('请输入明确整数，不接受小数、指数或空值。');return '{"op":"const","value":'+txt+'}';}
 if(type==='"bool"'){if(txt!=='true'&&txt!=='false')throw Error('布尔常量只能是 true 或 false。');return '{"op":"const","value":'+txt+'}';}
 if(type==='"unit"'){if(txt!=='null')throw Error('unit 常量为 null。');return '{"op":"const","value":null}';}
 if(type==='"text"')return JSON.stringify({op:'const',value:txt});
 throw Error('当前类型未提供简单常量编辑，选择明确变量或派生规则。');
}
function nsPacket(){
 const s=nsState;if(!nsPin(s)||!s.draft)throw Error('先建立当前精确签名草案。');
 const bindings=[];
 for(const x of s.inputs){
  const v=x.select.value;if(!v)continue;let raw;
  if(v==='const')raw=nsConstant(x.input.value,x.type);
  else if(v.startsWith('ref:')&&x.p.arguments.some(a=>a.ref_id===v.slice(4)))raw=JSON.stringify({op:'ref',id:v.slice(4)});
  else throw Error('请选择真实旧实参变量。');
  bindings.push({site_id:x.p.site_id,call_node_id:x.p.call_node_id,old_node_sha:x.p.old_node_sha,value_json:raw});
 }
 return {pin:s.pin,draft_json:s.draft.draft_json,draft_sha256:s.draft.draft_sha256,bindings};
}
async function nsPreview(){
 const s=nsState;if(!nsPin(s)||!s.draft)throw Error('先建立当前草案。');nsInvalidate(false);
 const packet=nsPacket(),gen=nsEpoch,x=await post('/api/signature-preview',packet);
 if(!nsPin(s)||nsState!==s||gen!==nsEpoch||JSON.stringify(packet)!==JSON.stringify(nsPacket()))throw Error('检查期间补线变化，请重新检查。');
 if(!x.preview){text('ns-status',x.binding_state.unbound_site_ids.length+' 个未连接或待决；无候选、无提交令牌。');feedback('尚不能小提交：未获得完整实际候选。',true);return;}
 const p=x.preview;for(const m of p.change?.direct_call_migrations||[]){
  const row=element('div','','ns-site');row.dataset.nsMigration=m.call_node_id;row.append(element('strong',m.from+' · 同一调用 '+m.call_node_id),element('p','真实求值：'+m.before.join(' → ')+' ⇒ '+m.after.join(' → ')),element('p','原参数节点保留 '+Object.keys(m.preserved_argument_nodes||{}).join('、')));$('ns-migrations').append(row);
 }
 text('ns-status','实际候选检查：'+p.status+'；独立业务验收尚未执行。');
 if(p.preview_token&&x.candidate_source_sha256&&p.status==='checked_candidate_execution_pending'){s.preview={packet,token:p.preview_token,candidate:x.candidate_source_sha256};show('ns-commit',ui.session.allow_commit===true);$('ns-commit').disabled=ui.session.allow_commit!==true;}
 feedback('实际静态检查已返回，尚未修改程序。',true);
}
async function nsCommit(){
 const s=nsState,p=s?.preview;if(!nsPin(s)||!p||ui.session.allow_commit!==true||JSON.stringify(p.packet)!==JSON.stringify(nsPacket()))throw Error('没有完整实际候选，须重新检查。');
 nsInvalidate(false);
 let x;try{x=await post('/api/signature-commit',{...p.packet,preview_token:p.token,candidate_sha256:p.candidate});}
 catch(e){text('ns-status','未取得发布成功回执；独立业务约束或版本拒绝后不更新。');throw e;}
 const target=s.id;
 if(x.previous_program.store_id!==s.pin.store_id||x.program.source_sha256!==p.candidate||x.gate.status!=='tested')throw Error('发布身份不符；重新读取权威。');
 await refresh();await selectFunction(target);await openNodeSignature();
 text('ns-publication','真实独立验收通过，版本 '+x.program.revision+'；迁移 '+x.signature_change.direct_call_migrations.length+' 个稳定调用。');
 feedback('原 Gate/CAS 已接受小提交；旧端口连接保留。',true);
}
for(const [id,fn]of [['ns-open',openNodeSignature],['ns-more',()=>nsOverview(true)],['ns-capture-body',nsCaptureBody],['ns-clear-body',nsClearBody],['ns-draft',nsDraft],['ns-preview',nsPreview],['ns-commit',nsCommit]])document.getElementById(id).addEventListener('click',()=>action(fn));
for(const id of ['ns-port','ns-type','ns-insert','ns-mode','ns-left','ns-op','ns-right'])document.getElementById(id).addEventListener(id==='ns-port'?'input':'change',nsFormChanged);
