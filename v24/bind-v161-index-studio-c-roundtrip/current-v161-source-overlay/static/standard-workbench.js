"use strict";
let st={nav:null,definition:null,node:null,nodePage:null,role:null,draft:null,roleDraft:null,preview:null,generation:0};
function stSame(pin,g){return JSON.stringify(pin)===JSON.stringify(ui.pin)&&g===st.generation;}
function stInvalidate(){stSigCandidateClear();lockedClipInvalidate();gcommitReset();st.generation++;st.preview=null;for(const id of ['st-node-commit','st-sig-commit','st-role-commit','st-port-rename-commit','st-callable-rename-commit'])show(id,false);}
function stResetDetail(){stSigClear();stRefClear();show('st-load-nodes',false);definitionMoveReset();cloneReset();lockedClipClearTarget();guidedReset();show('st-human-structure',false);$('st-human-structure-cards').replaceChildren();gmHide();slReset();gcLeaveBlock();stInvalidate();st.definition=null;st.node=null;st.nodePage=null;st.block=null;show('st-statement-panel',false);show('st-history-panel',false);$('st-history-cards').replaceChildren();st.draft=null;st.callable=null;show('st-callable-panel',false);show('st-lock-label',false);for(const id of ['st-ref-cards','st-port-cards','st-node-detail','st-binding-cards','st-node-select'])$(id).replaceChildren();text('st-signature','');text('st-node-text','');show('st-sig-preview',false);show('st-node-edit',false);show('st-graph-leaf',false);show('st-signature-edit',false);show('st-port-rename',false);}
function stStatus(t){text('st-status',t);}
function stCacheNote(x){const m=x?.cache_metrics;return m?' · 原认证局部 '+m.authenticated_records+' 条 / '+m.authenticated_payload_bytes+' 字节，源码读取 '+m.source_bytes_read+'，未重新扫全图；当次固定已验证Pin。':'';}
function stOptions(id,rows){const e=$(id);e.replaceChildren();for(const [v,l]of rows){const o=element('option',l);o.value=v;e.append(o);}}
function stEditable(){return !!ui.session?.standard_mode&&!ui.session.historical&&!ui.session.navigation_only&&!ui.session.locked_library_call_commit;}
function stDefEditable(){return stEditable()&&st.definition?.locked_dependency!==true;}
function stLocked(){return !!ui.session?.project?.library_lock_provenance;}
function stRequest(action,extra={}){return post('/api/standard-workbench',{pin:ui.pin,action,...extra});}
function stShowNav(x){st.nav=x;stOptions('st-def-select',x.rows.map(v=>[v.id,(v.display_name?v.display_name+' · ':'')+v.id+(v.role_scoped?' [角色]':'')+(v.locked_dependency?' [固定库只读]':'')]));$('st-prev').disabled=x.offset===0;$('st-next').disabled=x.next_offset===null;text('st-page',x.offset+'–'+(x.offset+x.rows.length)+' / '+x.total+' 个真实定义');dlNavigation(x);}
async function stNavigate(offset){const p=ui.pin,g=st.generation,x=await stRequest('navigation',{offset});if(stSame(p,g)){stShowNav(x);if(x.cache_metrics)stStatus('已读当前固定认证目录'+stCacheNote(x));}}
function stType(t){return t===null||t===undefined?'':typeof t==='string'?t:JSON.stringify(t);}
function stCard(title,subtitle,click){const c=element('div','','tn-card');c.append(element('strong',title),element('span',subtitle));if(click)c.append(button('展开同一定义',click));return c;}
async function stOpen(f,fromReference=false){stResetDetail();const p=ui.pin,g=st.generation;
 const d=await stRequest('definition',{definition_id:f});if(!stSame(p,g))return;st.definition=d;definitionMoveDefinition(d);cloneDefinition(d);dlDefinition(d);slDefinition(d);gmDefinition(d); text('st-function',(d.display_name?d.display_name+' · ':'')+f+(d.role_scoped?' · 名义角色区域':' · 普通函数'));
 text('st-signature',f+'('+d.ports.map(v=>v.name+': '+stType(v.type)).join(', ')+') → '+stType(d.returns??d.exits));
 show('st-lock-label',d.locked_dependency===true);text('st-lock-label','固定锁依赖只读，不能在应用工作区改写其内容、PortID 或显示名；升级需要明确事务。')
 for(const v of d.ports){const card=stCard(v.name+' · '+v.port_identity,stType(v.type)+(v.abi_name?' · ABI '+v.abi_name:''));if(v.type?.closure?.interface_id){card.append(button('查看已声明接口',()=>stCallable(v.port_identity)));}$('st-port-cards').append(card);}
 if(ui.session.standard.port_encoding==='direct-static-v1'){stOptions('st-port-rename-select',d.ports.map(v=>[v.port_identity,v.name+' · '+v.port_identity]));show('st-port-rename',stDefEditable()&&d.ports.length>0);}
 $('st-port-position').value=String(d.ports.length);show('st-signature-edit',stDefEditable()||!!ui.session.signature_lifecycle_preview);
 show('st-locked-reference-table',stRefEnabled());show('st-load-refs',!stRefEnabled());
 if(fromReference&&stRefEnabled()){$('st-node-next').disabled=true;$('st-node-open').disabled=true;show('st-load-nodes',true);}else await stNodes(0);
 if(!stSame(p,g))return;stStatus('已展开真实共享定义。显示名不用于猜目标身份。'+stCacheNote(d));}
async function stNodes(cursor){const p=ui.pin,g=st.generation,f=st.definition?.definition_id;if(!f)return;const x=await stRequest('nodes',{definition_id:f,cursor});if(!stSame(p,g))return;st.nodePage=x;const labels=new Map((x.human_structure||[]).map(n=>[n.node_id,n.label]));stOptions('st-node-select',x.nodes.map(n=>[n.node_id,(labels.get(n.node_id)||n.kind)+' · '+n.node_id+' · '+n.path.join('/') ]));stHumanStructure(x);$('st-node-next').disabled=x.next_cursor===null;if(stRefEnabled()){$('st-node-open').disabled=x.nodes.length===0;show('st-load-nodes',false);}if(x.cache_metrics)stStatus('已读稳定节点页'+stCacheNote(x));}
function stHumanStructure(x){if(!ui.session.graph_move_view&&!ui.session.locked_clipboard_view)return;show('st-human-structure',true);const e=$('st-human-structure-cards');e.replaceChildren();for(const r of x.human_structure||[]){if(!['stmt','block'].includes(r.kind)&&!(ui.session.locked_clipboard_view&&r.kind==='expr')&&!(ui.session.graph_variable_preview&&r.kind==='expr'&&(r.label.startsWith('字面值 ')||r.label.startsWith('读取 ')||r.label.startsWith('调用 '))))continue;const b=button(r.label+' · '+r.node_id,()=>stAction(async()=>{$('st-node-select').value=r.node_id;await stNode();}));b.className='human-source-card human-source-depth-'+Math.min(6,Math.floor((r.path.length-1)/2))+(r.kind==='block'?' human-source-block':'');e.append(b);}text('st-human-structure-note',x.human_structure_status==='bounded_source_projection'?'从原当前定义和实际节点读取的本页结构，点击查看原身份。'+(x.next_cursor!==null||x.human_structure_omitted?'更多局部节点请翻页。':''):'本定义/响应超出有界图形预算；下方原局部节点仍可分页查看。');}
async function stNode(){stSigClear();lockedClipClearTarget();guidedReset();stInvalidate();st.draft=null;show('st-sig-preview',false);$('st-binding-cards').replaceChildren();const p=ui.pin,g=st.generation,id=$('st-node-select').value;if(!id)return;const x=await stRequest('node',{node_id:id});if(!stSame(p,g))return;st.node=x.node;gcLeaveBlock();if(ui.session.clipboard_view&&x.node.kind==='expr')gcExpression(x.node);st.block=null;gmHideBlock();show('st-statement-panel',false);if(ui.session.statement_view&&x.node.kind==='block')await stBlock(x.node.node_id,p,g);if(!stSame(p,g))return;show('st-history-panel',!!ui.session.history_view?.enabled);$('st-history-cards').replaceChildren();const h=ui.session.history_view;if(h?.enabled)text('st-history-pins','已接受版本 '+h.base_program.revision+' → '+h.current_program.revision+'；只读原固定缓存，不复查最新版本，不证明行为一致。');
 if(x.node.value_omitted){text('st-node-text',x.node.node_id+' · '+x.node.kind+' · '+x.node.path.join('/')+' · 原值超过局部字节预算：'+x.node.value_omitted.bytes+'B，未读取伪值');$('st-node-detail').replaceChildren();show('st-node-edit',false);stStatus('有界原稳定节点元数据'+stCacheNote(x));return;}
 const v=x.node.value; text('st-node-text',x.node.node_id+' · '+x.node.kind+' · '+x.node.path.join('/')+'\n'+x.node.value_json);$('st-node-detail').replaceChildren();
 if(typeof v.target==='string'&&v.target.includes('::'))$('st-node-detail').append(stCard('实际调用目标',v.target,()=>stAction(()=>stOpen(v.target))));
 if(v.target&&typeof v.target==='object'&&v.target.package&&v.target.version&&v.target.def){const to=v.target.package+'@'+v.target.version+'::'+v.target.def;$('st-node-detail').append(stCard('实际调用目标',to,()=>stAction(()=>stOpen(to))));}
 const leaf=x.node.kind==='expr'&&(v.op==='const'||v.op==='ref');lockedClipSelected(x.node,st.definition,leaf);show('st-graph-leaf',false);if(ui.session.graph_variable_preview&&leaf){await stGraphLeafChoices(x.node,p,g);if(!stSame(p,g))return;}show('st-guided-call',!!(ui.session.graph_move_preview||ui.session.locked_library_call_view)&&leaf&&!st.definition?.locked_dependency);show('st-guided-library-search',!!ui.session.locked_library_call_view);show('st-node-edit',stDefEditable()&&leaf);$('st-node-value').value='';if(leaf&&v.op==='ref')$('st-node-value').value='$'+v.id;stStatus('稳定节点精确指纹 '+x.node.node_sha.slice(0,12)+'…'+stCacheNote(x));}
// Exact fixed-Pin ordinary locked reference table. Derived UI only.
let stRefState=null,stRefSerial=0,stRefStopped=false;
const ST_REF_LIMIT=6;
function stRefEnabled(){return ui.session?.locked_reference_navigation===true&&ui.session?.standard_mode===true&&ui.session?.navigation_only===true&&ui.session?.historical===false&&ui.session?.allow_commit===false&&ui.session?.allow_run===false;}
function stRefClear(){
 stRefSerial++;stRefState=null;show('st-locked-reference-table',false);show('st-load-refs',!stRefEnabled());
 $('st-lr-rows').replaceChildren();text('st-lr-page','');text('st-lr-status','');
 $('st-lr-prev').disabled=true;$('st-lr-next').disabled=true;$('st-lr-in').disabled=stRefStopped;$('st-lr-out').disabled=stRefStopped;
}
function stRefValid(p,g,f,serial){return stSame(p,g)&&stRefEnabled()&&st.definition?.definition_id===f&&stRefSerial===serial&&!stRefStopped;}
function stRefFail(e){
 stRefState=null;$('st-lr-rows').replaceChildren();text('st-lr-page','');$('st-lr-prev').disabled=true;$('st-lr-next').disabled=true;
 if(['E_STALE','E_PIN','E_ENGINE','E_POLICY'].includes(e.data?.code)){stRefStopped=true;$('st-lr-in').disabled=true;$('st-lr-out').disabled=true;text('st-lr-status','固定版本已失效。请明确重新打开真实 Pin；不会自动切换版本。');}
 else text('st-lr-status','没有可展示的已核验引用页：'+(e.message||String(e)));
}
function stRefPageExact(x,p,f,rel,offset,ctx){
 const q=x?.query,c=q?.coverage;
 if(x?.ok!==true||JSON.stringify(x.program)!==JSON.stringify(p)||q?.relation!==rel||q?.selection!==f||q?.offset!==offset||!Number.isSafeInteger(q.total)||q.total<offset||!Array.isArray(q.rows)||q.rows.length>ST_REF_LIMIT||offset+q.rows.length>q.total||q.next_offset!==(offset+q.rows.length<q.total?offset+q.rows.length:null)||(!q.rows.length&&offset<q.total)||typeof q.context_sha256!=='string'||!/^[0-9a-f]{64}$/.test(q.context_sha256)||(ctx!==null&&q.context_sha256!==ctx)||c?.status!=='complete_explicit_accepted_standard_direct_static_source_scan_only'||c.can_rule_out_indirect_callers!==false||!Number.isSafeInteger(c.unresolved_dynamic_invokes)||c.unresolved_dynamic_invokes<0)throw Error('原固定引用页、上下文或范围不同');
 return q;
}
function stRefOpenTarget(id,p,g,f,serial){
 if(!stRefValid(p,g,f,serial))return;
 return stAction(()=>stOpen(id,true));
}
function stRefRow(r,p,g,f,rel,serial,offset){
 const tr=element('tr');
 if(r.kind==='oversized_row_digest'){
  if(r.offset!==offset||typeof r.row_sha256!=='string'||!/^[0-9a-f]{64}$/.test(r.row_sha256)||!Number.isSafeInteger(r.row_bytes)||r.row_bytes<1)throw Error('原超预算引用行指纹不同');
  const td=element('td','原引用行超出展示预算：'+r.row_bytes+' 字节 · SHA '+r.row_sha256+'。未显示该行内容，不猜目标。');td.setAttribute('colspan','5');tr.append(td);return tr;
 }
 const x=r.reference,known=x?.target_status==='present_source',dyn=x?.target_status==='dynamic_unknown';
 if(r.kind!=='explicit_reference'||!x||typeof x.owner!=='string'||!x.owner||typeof x.reference_node_id!=='string'||!Array.isArray(x.locator)||!['call','closure','invoke'].includes(x.relation)||(!known&&!dyn)||(known&&(typeof x.target!=='string'||!x.target))||(dyn&&(x.relation!=='invoke'||x.target!==null))||(rel==='incoming'&&(!known||x.target!==f))||(rel==='outgoing'&&x.owner!==f))throw Error('原源引用行、方向或身份不同');
 const src=element('td');src.append(button(x.owner,()=>stRefOpenTarget(x.owner,p,g,f,serial)));
 if(x.owner_package_lock?.kind==='locked_dependency')src.append(element('small',' 固定库只读'));
 const dst=element('td');
 if(known){dst.append(button(x.target,()=>stRefOpenTarget(x.target,p,g,f,serial)));if(x.target_package_lock?.kind==='locked_dependency')dst.append(element('small',' 固定库只读'));}
 else dst.append(element('span','动态调用目标未知'));
 const label=x.relation==='call'?'直接源调用':x.relation==='closure'?'构造闭包（不是已运行调用）':'动态调用（不猜目标）';
 const edge=element('td');const ordered=x.stable_call?.evaluation_edges??x.stable_capture?.evaluation_edges;
 if(Array.isArray(ordered)){for(const [i,v]of ordered.entries()){if(v.evaluation_index!==i||typeof v.port_identity!=='string'||typeof v.argument_node_id!=='string')throw Error('原实际有序参数连接不同');edge.append(element('div',(i+1)+'. '+v.name+' ['+v.port_identity+'] ← '+v.argument_node_id));}if(!ordered.length)edge.append(element('span','无参数连接'));}
 else if(dyn){edge.append(element('span','已见原调用接口：'+(Array.isArray(x.port_order)?x.port_order.join(' → '):'未展示')+'；实际目标未知'));}
 else throw Error('原静态连接未展示，不能猜参数');
 const pos=element('td',x.reference_node_id+' · '+x.locator.join('/'));
 tr.append(element('td',label),src,dst,edge,pos);return tr;
}
async function stRefLoad(rel,offset=0,ctx=null,history=[]){
 if(!stRefEnabled()||stRefStopped||!st.definition||!['incoming','outgoing'].includes(rel))return;
 const p=ui.pin,g=st.generation,f=st.definition.definition_id,serial=++stRefSerial;
 stRefState=null;$('st-lr-rows').replaceChildren();$('st-lr-prev').disabled=true;$('st-lr-next').disabled=true;text('st-lr-page','');text('st-lr-status','正在读取原固定版本引用…');
 const req={relation:rel,select:f,offset,limit:ST_REF_LIMIT,max_bytes:65536,expected_source_sha256:p.source_sha256};if(ctx!==null)req.expected_context_sha256=ctx;
 try{
  const x=await stRequest('locked-reference-page',{request:req});if(!stRefValid(p,g,f,serial))return;
  const q=stRefPageExact(x,p,f,rel,offset,ctx),c=q.coverage,table=element('table','','migration-table'),head=element('tr');
  for(const title of ['源关系','调用者 / 引用者','被调用 / 被引用','原参数或捕获连接顺序','原稳定节点与位置'])head.append(element('th',title));
  table.append(head);q.rows.forEach((r,i)=>table.append(stRefRow(r,p,g,f,rel,serial,q.offset+i)));
  const root=$('st-lr-rows');root.replaceChildren(table);
  if(!q.rows.length)root.append(element('p','此页没有明确源引用；不能据此排除动态或间接调用者。','muted'));
  stRefState={q,history:[...history]};text('st-lr-status',(rel==='incoming'?'谁直接调用或引用 '+f:f+' 直接引用谁')+' · 全工程源扫描中的动态未知 '+c.unresolved_dynamic_invokes+' 处；不能排除间接调用者，不是实际运行轨迹。');
  text('st-lr-page',(q.total?q.offset+1:0)+'–'+(q.offset+q.rows.length)+' / '+q.total+' 条明确源记录');
  $('st-lr-prev').disabled=history.length===0;$('st-lr-next').disabled=q.next_offset===null;
 }catch(e){if(stRefValid(p,g,f,serial))stRefFail(e);}
}
function stRefNext(){const x=stRefState;if(x&&x.q.next_offset!==null)return stRefLoad(x.q.relation,x.q.next_offset,x.q.context_sha256,[...x.history,x.q.offset]);}
function stRefPrev(){const x=stRefState;if(x&&x.history.length)return stRefLoad(x.q.relation,x.history.at(-1),x.q.context_sha256,x.history.slice(0,-1));}
async function stRefs(){if(!st.definition)return;const p=ui.pin,g=st.generation,x=await stRequest('refs',{definition_id:st.definition.definition_id});if(!stSame(p,g))return;const e=$('st-ref-cards');e.replaceChildren();for(const c of x.calls)e.append(stCard(c.owner+' · '+c.call_node_id,c.evaluation_edges.map(v=>v.evaluation_index+':'+v.name+' ['+v.port_identity+']').join(' → '),()=>stAction(()=>stOpen(c.owner))));e.append(element('p','实际静态调用 '+x.calls.length+'；动态未确定 '+(x.dynamic_unresolved_count??x.dynamic.length)+'；不把未知猜成指定目标。'+stCacheNote(x)));}
async function stNodePreview(){if(!st.node)return;const req={node_id:st.node.node_id,old_node_sha:st.node.node_sha,value_text:$('st-node-value').value};await stPreview('node',req);}
// Direct stable-PortID authoring view only; all draft/preview/commit routes
// and original business approval remain unchanged.
let stSigBoard=null;
function stSigEnhanced(){return ui.session?.standard_mode===true&&ui.session?.standard?.port_encoding==='direct-static-v1'&&!!st.definition&&!st.definition.locked_dependency&&(stDefEditable()||ui.session.signature_lifecycle_preview===true);}
function stSigCandidateClear(){text('st-sig-checked','');}
function stSigClear(){if(stSigBoard)$('st-binding-cards').replaceChildren();stSigRecipeReset();stSigBoard=null;show('st-signature-alignment',false);for(const id of ['st-sig-display-before','st-sig-display-candidate','st-sig-dynamic','st-sig-progress','st-sig-checked'])text(id,'');$('st-sig-preview').disabled=false;}
function stSigDesign(){
 const d={definition_id:st.definition.definition_id,expected_definition_sha:st.definition.definition_sha256,new_port:$('st-new-port').value,type:$('st-new-type').value,display_index:Number($('st-port-position').value)};
 if($('st-use-node').checked){if(!st.node||st.node.definition_id!==d.definition_id)throw Error('先展开该定义的真实叶');d.body_leaf_id=st.node.node_id;d.old_body_leaf_sha=st.node.node_sha;}return d;
}
function stSigCanonical(v){if(Array.isArray(v))return v.map(stSigCanonical);if(v&&typeof v==='object')return Object.fromEntries(Object.keys(v).sort().map(k=>[k,stSigCanonical(v[k])]));return v;}
function stSigSame(a,b){return JSON.stringify(stSigCanonical(a))===JSON.stringify(stSigCanonical(b));}
function stSigBoardCurrent(b){return stSigBoard===b&&st.draft===b.draft&&st.definition?.definition_id===b.definition&&stSigSame(ui.pin,b.program)&&stSigEnhanced();}
function stSigProgress(){
 const b=stSigBoard;if(!b)return;const n=[...b.rows.values()].filter(r=>r.input.value.trim()!=='').length;
 text('st-sig-progress','已明确填写 '+n+' / '+b.rows.size+' 个真实调用的新缺槽。'+(n===b.rows.size?'原静态检查尚未运行。':'缺失 '+(b.rows.size-n)+' 个；不能预览，绝不猜值。'));$('st-sig-preview').disabled=n!==b.rows.size;
}
function stSigOldPorts(d){return d.ports.map(v=>v.name+': '+stType(v.type)+' ['+v.port_identity+']');}
function stSigBuild(x,design,p,f){
 if(x?.ok!==true||!stSigSame(x.program,p)||!stSigSame(x.draft?.program,p)||!stSigSame(x.draft?.design,design)||typeof x.draft_sha256!=='string'||!/^[0-9a-f]{64}$/.test(x.draft_sha256)||!Array.isArray(x.draft.sites)||!Array.isArray(x.draft.dynamic_exclusions)||x.draft.sites.length>256||!Number.isInteger(design.display_index)||design.display_index<0||design.display_index>f.ports.length)throw Error('原实际签名草案身份或范围不同');
 const old=new Map(f.ports.map(v=>[v.port_identity,v]));if(old.size!==f.ports.length||[...old.keys()].some(id=>!/^port:[1-9][0-9]*$/.test(id)))throw Error('原稳定输入端口不同');
 const b={draft:x,program:p,definition:f.definition_id,rows:new Map()};const current=stSigOldPorts(f),future=[...current];future.splice(design.display_index,0,design.new_port+': '+design.type+' [新端口，尚未分配身份]');
 const cards=$('st-binding-cards');cards.replaceChildren();
 for(const v of x.draft.sites){
  if(typeof v.owner!=='string'||typeof v.call_node_id!=='string'||b.rows.has(v.call_node_id)||typeof v.old_node_sha!=='string'||!/^[0-9a-f]{64}$/.test(v.old_node_sha)||!Array.isArray(v.evaluation_edges)||v.evaluation_edges.length!==old.size||new Set(v.evaluation_edges.map(e=>e.port_identity)).size!==old.size||!Array.isArray(v.path))throw Error('原实际调用缺槽身份不同');
  for(const [i,e]of v.evaluation_edges.entries())if(e.evaluation_index!==i||!old.has(e.port_identity)||typeof e.argument_node_id!=='string')throw Error('原实际调用稳定参数顺序不同');
  const c=stCard(v.owner+' · '+v.call_node_id,'原调用节点位置 '+v.path.join('/'));
  const order=element('ol');for(const e of v.evaluation_edges){const op=old.get(e.port_identity);order.append(element('li',op.name+' ['+e.port_identity+']'+(e.name!==op.name?' · 原调用标签 '+e.name:'')+' ← 原实参 '+e.argument_node_id));}order.append(element('li','新增 '+design.new_port+': '+design.type+' ← 待明确连接（不重排原求值）'));c.append(order);
  const recipeNote=element('p','');c.append(recipeNote);
  const input=element('input','');input.dataset.stBinding=v.call_node_id;input.placeholder='原显式字面量，例如 7 或 "文字"；也可选调用者原输入';input.addEventListener('input',()=>{stInvalidate();stSigProgress();});c.append(input);
  const info=element('p','尚未读取调用者原签名。');const sel=element('select');sel.disabled=true;const empty=element('option','明确选择同类型已有输入');empty.value='';sel.append(empty);
  const r={site:v,input,sel,info,recipeNote,choices:new Map(),loaded:false};b.rows.set(v.call_node_id,r);
  const apply=button('明确使用所选原输入',()=>stAction(()=>stSigApply(b,r)));apply.disabled=true;r.apply=apply;
  sel.addEventListener('change',()=>{stInvalidate();apply.disabled=!r.choices.has(sel.value);});
  c.append(button('查看调用者原输入（不离开此草案）',()=>stAction(()=>stSigCaller(b,r))),sel,apply,info);cards.append(c);
 }
 stSigBoard=b;show('st-signature-alignment',true);text('st-sig-display-before','原显示顺序：'+current.join(' → '));text('st-sig-display-candidate','拟显示顺序：'+future.join(' → '));text('st-sig-dynamic','原草案按旧/新签名范围明确排除的动态调用 '+x.draft.dynamic_exclusions.length+' 处；不从显示名猜运行目标。没有调用记录不代表可排除任意动态调用。');stSigProgress();stSigRecipeSetup(b,f,design);
}
function stSigRecipeReset(){
 show('st-sig-recipe',false);$('st-sig-recipe-kind').value='';
 $('st-sig-recipe-port').replaceChildren();$('st-sig-recipe-literal').value='';
 show('st-sig-recipe-port-label',false);show('st-sig-recipe-literal-label',false);
 text('st-sig-recipe-summary','');$('st-sig-recipe-preview').disabled=true;
}
function stSigRecipeSetup(b,f,design){
 stSigRecipeReset();
 if(!ui.session.graph_move_view||stLocked()||f.definition_id===ui.session.entry||!b.rows.size)return;
 stOptions('st-sig-recipe-port',[['','明确选择原参数'],...f.ports.filter(v=>v.type===design.type).map(v=>[v.port_identity,v.name+' ['+v.port_identity+']'])]);
 show('st-sig-recipe',true);stSigRecipeUpdate(false);
}
function stSigRecipeUpdate(invalidate=true){
 const b=stSigBoard;if(invalidate)stInvalidate();
 if(!b||!stSigBoardCurrent(b))return;
 const kind=$('st-sig-recipe-kind').value,port=$('st-sig-recipe-port').value,val=$('st-sig-recipe-literal').value;
 show('st-sig-recipe-port-label',kind==='copy_argument');show('st-sig-recipe-literal-label',kind==='literal');
 let ready=kind==='copy_argument'&&port!==''||kind==='literal'&&val.trim()!=='';
 for(const r of b.rows.values()){
   const edges=r.site.evaluation_edges.filter(e=>e.port_identity===port);
   if(kind==='copy_argument'&&port&&edges.length!==1)ready=false;
   r.recipeNote.textContent=kind==='copy_argument'&&port&&edges.length===1?'拟沿用原实参 '+edges[0].argument_node_id+'（'+port+'），新值追加在原求值之后；安全性待原检查。':kind==='literal'&&val.trim()?'拟追加同一个明确字面量：'+val:'';
 }
 $('st-sig-recipe-preview').disabled=!ready;
 text('st-sig-recipe-summary',ready?'将为 '+b.rows.size+' 个真实调用同步同一明确规则；下方逐个列出旧求值。原静态检查尚未运行。':'明确选择来源；不默认猜值。');
}
async function stSigRecipePreview(){
 const b=stSigBoard;if(!b||!stSigBoardCurrent(b)||!stSigSame(stSigDesign(),b.draft.draft.design))throw Error('输入设计已变，请重新读取草案');
 const kind=$('st-sig-recipe-kind').value,port=$('st-sig-recipe-port').value,val=$('st-sig-recipe-literal').value;
 if(!((kind==='copy_argument'&&port)||(kind==='literal'&&val.trim())))throw Error('明确选择统一的新输入来源');
 const recipe=kind==='copy_argument'?{kind,source_port_id:port}:{kind,value_text:val};
 stInvalidate();const p=ui.pin,g=st.generation;
 const x=await stRequest('signature-recipe-preview',{design:b.draft.draft.design,draft_sha256:b.draft.draft_sha256,recipe});
 if(!stSame(p,g)||!stSigBoardCurrent(b))return;
 if(x.recipe_static_call_count!==b.rows.size||x.runtime_cases!=='not_run_in_preview'||!/^[0-9a-f]{64}$/.test(x.expanded_request_sha256))throw Error('原同步范围或检查不同');
 stSigChecked(x);gcommitOffer(x);
 text('st-sig-recipe-summary','原编译器静态检查通过：'+b.rows.size+' 个调用同步，新端口 '+x.change.field_or_port_identity+'；原业务未执行，未提交。');
}
async function stSigCaller(b,r){
 if(!stSigBoardCurrent(b))return;
 const p=ui.pin,g=st.generation;r.info.textContent='正在读取原调用者签名…';r.loaded=false;r.choices=new Map();r.sel.disabled=true;r.apply.disabled=true;
 const d=await stRequest('definition',{definition_id:r.site.owner});if(!stSame(p,g)||!stSigBoardCurrent(b))return;
 if(d?.ok!==true||!stSigSame(d.program,p)||d.definition_id!==r.site.owner||!Array.isArray(d.ports)||new Set(d.ports.map(v=>v.port_identity)).size!==d.ports.length)throw Error('原调用者签名不同');
 const blank=element('option','明确选择同类型已有输入');blank.value='';r.sel.replaceChildren(blank);r.sel.value='';
 if(d.locked_dependency===true){r.info.textContent='调用者是固定库，只读；不能在此改写库，原独立检查仍然适用。';return;}
 for(const v of d.ports){if(v.type!==b.draft.draft.design.type)continue;if(typeof v.name!=='string'||typeof v.port_identity!=='string'||!/^port:[1-9][0-9]*$/.test(v.port_identity))throw Error('原调用者稳定输入不同');const o=element('option',v.name+' ['+v.port_identity+'] · '+stType(v.type));o.value=v.port_identity;r.choices.set(v.port_identity,v);r.sel.append(o);}
 r.loaded=true;r.sel.disabled=r.choices.size===0;r.info.textContent=r.choices.size?'原调用者同类型输入 '+r.choices.size+' 个；只是可选择项，可能被原静态检查拒绝。请选择并明确应用，不会自动填入。':'没有同类型的原输入；可明确填写原标量字面量，不能猜值。';
}
function stSigApply(b,r){if(!stSigBoardCurrent(b)||!r.loaded||!r.choices.has(r.sel.value))throw Error('先明确选择当前真实原输入');r.input.value='$'+r.sel.value;stInvalidate();stSigProgress();r.info.textContent='已明确选择 '+r.choices.get(r.sel.value).name+' ['+r.sel.value+']；待原静态检查。';}
async function stSigDraft(){if(!st.definition)return;const f=st.definition,enhanced=stSigEnhanced();if(enhanced){stSigClear();st.draft=null;show('st-sig-preview',false);$('st-binding-cards').replaceChildren();}stInvalidate();const p=ui.pin,g=st.generation,design=stSigDesign();
 const x=await stRequest('signature-draft',{design});if(!stSame(p,g)||st.definition!==f)return;st.draft=x;
 if(enhanced){try{stSigBuild(x,design,p,f);}catch(e){st.draft=null;stSigClear();$('st-binding-cards').replaceChildren();show('st-sig-preview',false);throw e;}}
 else{const e=$('st-binding-cards');e.replaceChildren();for(const v of x.draft.sites){const c=stCard(v.owner+' · '+v.call_node_id,ui.session.signature_lifecycle?'旧实际求值顺序 '+v.evaluation_edges.map(e=>e.name+' ['+e.port_identity+']').join(' → ')+'；新参数独立追加，展示位置不改变旧求值':'旧连接按实际顺序保持');const input=element('input','');input.dataset.stBinding=v.call_node_id;input.placeholder='明确新值；不默认猜测';c.append(button('展开调用所在函数',()=>stAction(()=>stOpen(v.owner))));input.addEventListener('input',stInvalidate);c.append(input);e.append(c);}}
 show('st-sig-preview',true);stStatus('真实 '+x.draft.sites.length+' 个调用，逐个填写新连接。');}
function stSigPacket(){if(!st.draft)throw Error('先读取真实缺槽');const b=stSigBoard;if(b){if(!stSigBoardCurrent(b)||!stSigSame(stSigDesign(),b.draft.draft.design))throw Error('原输入设计已变化，请重新读取草案');const d=b.draft.draft;const bindings=d.sites.map(v=>({call_node_id:v.call_node_id,old_node_sha:v.old_node_sha,value_text:b.rows.get(v.call_node_id).input.value}));if(bindings.some(v=>!v.value_text.trim()))throw Error('原新输入缺槽尚未全部明确填写');return {design:d.design,draft_sha256:b.draft.draft_sha256,bindings};}
 return {design:st.draft.draft.design,draft_sha256:st.draft.draft_sha256,bindings:st.draft.draft.sites.map(v=>({call_node_id:v.call_node_id,old_node_sha:v.old_node_sha,value_text:$('st-binding-cards').querySelector('[data-st-binding="'+v.call_node_id+'"]').value}))};}
function stSigChecked(x){
 const b=stSigBoard;if(!b)return;const c=x?.change,ids=b.draft.draft.sites.map(v=>v.call_node_id);
 if(!stSigBoardCurrent(b)||!stSigSame(x.program,b.program)||c?.operation!=='signature_add'||typeof c.field_or_port_identity!=='string'||!/^port:[1-9][0-9]*$/.test(c.field_or_port_identity)||!Array.isArray(c.affected_calls)||c.affected_calls.length!==ids.length||new Set(c.affected_calls).size!==ids.length||ids.some(id=>!c.affected_calls.includes(id))||c.inverse_source_exact!==true)throw Error('原签名候选的稳定新端口、影响调用或反向证明不同；不提供确认');
 text('st-sig-checked','原静态检查的新稳定端口 '+c.field_or_port_identity+'；原明确影响 '+ids.length+' 个调用：'+ids.join('、')+'。原反向源检查通过；业务门禁尚未运行，未接受。');
}
async function stRoleList(){const p=ui.pin,g=st.generation,x=await stRequest('roles');if(stSame(p,g))stOptions('st-role-select',x.roles.map(v=>[v.role_id,v.name+' · '+v.role_id]));}
async function stRoleOpen(){stInvalidate();st.roleDraft=null;show('st-role-preview',false);$('st-role-confirm').replaceChildren();const p=ui.pin,g=st.generation,id=$('st-role-select').value;if(!id)return;const x=await stRequest('role',{role_id:id});if(!stSame(p,g))return;st.role=x;const es=Object.entries(x.declaration.fields);$('st-role-cards').replaceChildren(...es.map(([k,v])=>stCard(v.name+' · '+k,stType(v.type))));stOptions('st-field-select',es.map(([k,v])=>[k,v.name+' · '+k]));const e=$('st-role-sites');e.replaceChildren();for(const v of [...x.constructor_sites,...x.field_access_sites])e.append(stCard(v.definition_id,v.path.join('/'),()=>stAction(()=>stOpen(v.definition_id))));show('st-role-edit',stEditable()&&!stLocked());}
async function stRoleDraft(){if(!st.role)return;stInvalidate();const p=ui.pin,g=st.generation,a=$('st-role-action').value,design={action:a,role_id:$('st-role-select').value,field_id:$('st-field-select').value,expected_role_sha:st.role.declaration_sha256};design[a==='wrap'?'member':'name']=$('st-role-name').value;const x=await stRequest('role-draft',{design});if(!stSame(p,g))return;st.roleDraft=x;const el=$('st-role-confirm');el.replaceChildren();for(const [k,rows,mode]of [['constructor',x.draft.constructors,'wrap_existing'],['access',x.draft.accesses,'project_member']])rows.forEach((v,i)=>{const c=stCard(v.definition_id,v.path.join('/'));const sel=element('select','');sel.dataset.stRole=k+i;for(const [val,label]of [['','明确选择'],[mode,mode==='wrap_existing'?'包裹原值':'读取指定成员']]){const o=element('option',label);o.value=val;sel.append(o);}sel.addEventListener('change',stInvalidate);c.append(sel);el.append(c);});show('st-role-preview',true);}
function stRolePacket(){if(!st.roleDraft)throw Error('先读取真实迁移点');const d=st.roleDraft.draft;const rows=(xs,k)=>xs.map((v,i)=>({definition_id:v.definition_id,path:v.path,old_node_sha:v.old_node_sha,handling:$('st-role-confirm').querySelector('[data-st-role="'+k+i+'"]').value}));return {design:d.design,draft_sha256:st.roleDraft.draft_sha256,constructors:rows(d.constructors,'constructor'),accesses:rows(d.accesses,'access')};}
async function stPreview(kind,req){stInvalidate();const p=ui.pin,g=st.generation,x=await stRequest(kind+'-preview',req);if(!stSame(p,g))return;if(kind==='signature')stSigChecked(x);if(ui.session.signature_lifecycle){gcommitOffer(x);stStatus('原编译器静态检查通过，新稳定端口 '+x.change.field_or_port_identity+'；'+x.change.affected_calls.length+' 个真实调用同步，旧业务尚未运行，未提交。候选版本 '+x.candidate_revision+'。');return;}st.preview={kind,req,token:x.preview_token};stStatus('实际静态检查通过；尚未重新执行旧业务。待确认小提交。');show('st-'+(kind==='signature'?'sig':kind)+'-commit',!!ui.session.allow_commit);}
async function stCommit(kind){const t=st.preview;if(!t||t.kind!==kind||!ui.session.allow_commit)return;const current=kind==='signature'?stSigPacket():kind==='role'?stRolePacket():kind==='port-rename'?stPortPacket():kind==='callable-rename'?stCallablePacket():{node_id:st.node.node_id,old_node_sha:st.node.node_sha,value_text:$('st-node-value').value};if(JSON.stringify(current)!==JSON.stringify(t.req)){stInvalidate();throw Error('输入已变，请重新预览');}const p=ui.pin,oldFn=st.definition?.definition_id,oldRole=$('st-role-select').value;stInvalidate();const x=await post('/api/standard-workbench',{pin:p,action:kind+'-commit',...t.req,preview_token:t.token});await refresh();if(oldFn)await stOpen(oldFn);if(oldRole){$('st-role-select').value=oldRole;await stRoleOpen();}stStatus('真实小提交 rev '+x.program.revision+'；旧独立业务 '+x.gate_case_count+' 项全部实际通过。');}
function stEvidence(s){const g=s.gate_evidence; text('st-evidence','实际 checked IR '+g.checked_ir_sha256+'\n原独立Gate '+g.cases.length+' 项有限案例（已记录，并非全输入证明）\n'+g.cases.map(v=>v.id+': '+v.steps+' 步 / '+(v.same_value?'匹配':'冲突')).join('\n'));const e=$('st-flow-cases');e.replaceChildren();if(g.virtual_cases){e.append(element('p','独立批准的实际虚拟案例；此页面不自动调度/发布状态。'));for(const c of g.virtual_cases)e.append(stCard(c.id+' · '+c.status,'实际源与IR一致='+c.source_ir_actual_agreement+'，事件 '+c.actual_trace_event_count+'，rev '+c.actual_revision));}const r=s.flow_report;e.append(element('p',r.message));for(const c of r.actual_cases||[])e.append(stCard(c.case_id+' · '+c.status,'实际 '+c.steps+' 步，'+c.observation_count+' 个观测，观察器IR '+c.checked_ir_sha256));}
async function standardRefresh(s){ofReset(s);stRefStopped=false;lockedClipReset(s);reproposalReset(s);affectedGoalReset(s);graphGoalReset(s);gcommitReset();show('st-beginner-help',!!s.graph_move_view);text('st-beginner-help',s.graph_commit_enabled?'本机已明确授权当前图工程小提交。先预览、复核确切候选，再确认原业务门禁；没有新增运行或批准权限。':'先打开函数，点下方语句块；页面仅预览，不替你执行或提交。');gmReset();cgReset(s);stResetDetail();dlReset(s);gcReset(s);st.role=null;st.roleDraft=null;show('st-role-edit',false);show('st-role-preview',false);$('st-role-cards').replaceChildren();$('st-role-sites').replaceChildren();text('st-meta','冻结标准 '+s.standard.id+' · 部分实现｜'+s.project.package_count+' 包 / '+s.project.definition_count+' 定义。'+s.project.call_binding_encoding+(s.project.invoke_encoding?' · '+s.project.invoke_encoding:'')+(stLocked()?' · 固定依赖 '+s.project.library_lock_provenance.locked_dependencies.length+' 包，只能显式编辑应用':'')+(s.project.callable_interface_count!==undefined?' · '+s.project.callable_interface_count+' 已声明接口；不证明任意动态调用可执行':''));stShowNav(s.standard_navigation);stEvidence(s);show('st-run',!!s.allow_run);await stRoleList();if(s.entry)await stOpen(s.entry);}
async function stRun(){const p=ui.pin,x=await post('/api/run',{pin:p,args_json:$('st-run-args').value,budget:null});if(JSON.stringify(p)===JSON.stringify(ui.pin))text('st-run-result',x.result_json);}
async function stCallable(owner){stInvalidate();const p=ui.pin,g=st.generation,x=await stRequest('callable-interface',{owner_port_id:owner});if(!stSame(p,g))return;st.callable=x;show('st-callable-panel',true);const el=$('st-callable-cards');el.replaceChildren();for(const i of x.interface.port_display_order){const v=x.interface.ports[i];el.append(stCard(v.name+' · '+i,stType(v.type)+' · ABI '+v.abi_name));}
 const e=$('st-invoke-cards');e.replaceChildren();for(const v of x.invocations)e.append(stCard(v.node_id+' · '+v.definition_id,'实际声明端口求值顺序 '+v.evaluation_edges.map(q=>q.evaluation_index+':'+q.port_identity+' ← '+q.argument_node_id).join(' → ')+'。具体运行目标未推断。'));stOptions('st-callable-port',x.interface.port_display_order.map(i=>[i,x.interface.ports[i].name+' · '+i]));show('st-callable-edit',stDefEditable()&&x.interface.port_display_order.length>0);}
function stCallablePacket(){if(!st.callable||!st.definition)throw Error('先展开真实声明接口');return {definition_id:st.definition.definition_id,expected_definition_sha:st.definition.definition_sha256,owner_port_id:st.callable.owner_port_id,port_id:$('st-callable-port').value,name:$('st-callable-name').value};}
function stPortPacket(){if(!st.definition)throw Error('先展开真实定义');return {definition_id:st.definition.definition_id,expected_definition_sha:st.definition.definition_sha256,port_id:$('st-port-rename-select').value,name:$('st-port-rename-name').value};}
async function stBlock(id,p,g){
 const x=await stRequest('statement-block',{block_id:id});if(!stSame(p,g))return;st.block=x;gmBlock(x);if(ui.session.clipboard_view)gcBlock(x);show('st-statement-panel',true);
 text('st-block-meta',x.block_id+' · '+x.definition_id+' · '+x.path.join('/')+'；原顺序真实稳定身份');
 const e=$('st-block-rows');e.replaceChildren();for(const r of x.statements)e.append(stCard((r.index+1)+' · '+r.op+' · '+r.statement_id,r.statement_sha256));
 const gaps=Array.from({length:x.statements.length+1},(_,i)=>[String(i),(x.statements[i-1]?.statement_id||'块开始')+' → '+(x.statements[i]?.statement_id||'块末尾')]);
 stOptions('st-block-gap',[['','明确选择空隙'],...gaps]);stOptions('st-block-delete',[['','明确选择现存语句'],...x.statements.map(r=>[r.statement_id,r.statement_id+' · '+r.op])]);$('st-block-gap').value='';$('st-block-delete').value='';$('st-block-target').value='';$('st-block-value').value='';text('st-block-result','');show('st-block-preview-controls',!!ui.session.statement_preview);show('st-block-kind-label',!!ui.session.graph_variable_preview);$('st-block-value-kind').value='i64';stOptions('st-block-port',st.definition.ports.map(v=>[v.port_identity,v.name+' · '+v.port_identity]));stGraphBlockKind();
}
async function stStatementPreview(insert){
 if(!st.block||!ui.session.statement_preview)return;
 const p=ui.pin,g=st.generation,x=st.block,base={block_id:x.block_id,old_block_sha:x.block_sha256};let req;
 if(insert){const gap=$('st-block-gap').value;if(gap==='')throw Error('明确选择一个真实空隙');const i=Number(gap);req={...base,previous_statement_id:x.statements[i-1]?.statement_id||null,next_statement_id:x.statements[i]?.statement_id||null,target:$('st-block-target').value};if(ui.session.graph_variable_preview){let k=$('st-block-value-kind').value;req.value=k==='port'?{kind:k,id:$('st-block-port').value}:{kind:k,text:$('st-block-value').value};}else req.value_text=$('st-block-value').value;}
 else{const r=x.statements.find(v=>v.statement_id===$('st-block-delete').value);if(!r)throw Error('明确选择一条现存语句');req={...base,statement_node_id:r.statement_id,old_statement_sha:r.statement_sha256};}
 const q=await stRequest(insert?'statement-insert-preview':'statement-delete-preview',req);if(!stSame(p,g)||st.block!==x)return;
 gcommitOffer(q);text('st-block-result','真实静态检查完成，原业务案例尚未执行，未提交。候选 rev '+q.candidate_revision+'；新增身份 '+q.change.allocated_node_ids_count+'；退役 '+q.change.retired_node_ids_count+'；移位且保留 '+q.change.shifted_node_ids_count+'。');
}
let graphLeafChoices=null;
function stGraphBlockKind(){let b=!!ui.session.graph_variable_preview&&$('st-block-value-kind').value==='port';show('st-block-port-label',b);$('st-block-value').disabled=b;}
function stGraphLeafKind(){const k=$('st-graph-leaf-kind').value,b=k==='port'||k==='local';show('st-graph-leaf-link-label',b);$('st-graph-leaf-text').disabled=b;stOptions('st-graph-leaf-link',(graphLeafChoices?.choices||[]).filter(z=>z.kind===k).map(z=>[z.id,z.label]));}
async function stGraphLeafChoices(n,p,g){graphLeafChoices=null;const x=await stRequest('graph-leaf-choices',{node_id:n.node_id});if(!stSame(p,g)||st.node!==n)return;if(x.node_id!==n.node_id||x.node_sha!==n.node_sha)throw Error('原叶身份变化');graphLeafChoices=x;$('st-graph-leaf-kind').value='i64';$('st-graph-leaf-text').value='';text('st-graph-leaf-meta',n.node_id+' · 只列精确可证明的正式端口与前置局部变量');text('st-graph-leaf-result','');stGraphLeafKind();show('st-graph-leaf',true);}
async function stGraphLeafPreview(){const x=graphLeafChoices,n=st.node,p=ui.pin,g=st.generation;if(!x||!n||x.node_id!==n.node_id)throw Error('先选择真实叶');const k=$('st-graph-leaf-kind').value,v=(k==='port'||k==='local')?{kind:k,id:$('st-graph-leaf-link').value}:{kind:k,text:$('st-graph-leaf-text').value};const z=await stRequest('graph-leaf-preview',{node_id:n.node_id,old_node_sha:n.node_sha,value:v});if(!stSame(p,g)||st.node!==n)return;gcommitOffer(z);text('st-graph-leaf-result','原静态检查完成，原节点身份保留，旧业务尚未运行。未提交。');}
document.getElementById('st-block-value-kind').addEventListener('change',stGraphBlockKind);
document.getElementById('st-graph-leaf-kind').addEventListener('change',stGraphLeafKind);

// Focused V110 guide: UI selections only; actual candidate and original Gate stay on the server.
let guidedState=null,guidedRows=[];
// Locked expression clipboard is a bounded original V115 view. Do not reuse
// ordinary statement/definition clipboard authority or send template/path data.
let lc={key:null,source:null,target:null,bindings:[],pending:null,serial:0};
function lockedClipInvalidate(){lc.serial++;lc.pending=null;show('st-lc-confirm',false);text('st-lc-preview-result','');$('st-lc-node-map').replaceChildren();}
function lockedClipClearTarget(){lockedClipInvalidate();lc.target=null;lc.bindings=[];$('st-lc-target-card').replaceChildren();$('st-lc-bindings').replaceChildren();$('st-lc-preview').disabled=true;$('st-lc-copy').disabled=true;$('st-lc-target').disabled=true;text('st-lc-selected','先选择原表达式。');}
function lockedClipReset(s){const k=JSON.stringify(s.program),on=!!s.locked_clipboard_view;
 if(lc.key!==k||!on){lc.source=null;lc.key=k;$('st-lc-source').replaceChildren();lockedClipClearTarget();text('st-lc-status','');}
 show('st-locked-clipboard',on);if(on)text('st-lc-status',s.locked_clipboard_commit?'本机显式允许原锁库应用小提交，先预览再确切确认。':'当前只预览，不授权提交。');
}
function lockedClipSelected(n,d,leaf){if(!ui.session.locked_clipboard_view)return;
 const app=d?.locked_dependency===false&&d?.role_scoped===false&&n.kind==='expr';
 $('st-lc-copy').disabled=!app;$('st-lc-target').disabled=!(app&&leaf&&lc.source);
 text('st-lc-selected',d?.locked_dependency?'固定库只读：'+n.node_id:app?n.definition_id+' · '+n.node_id+' · '+(leaf?'可作为目标叶':'可复制表达式，不能作为目标叶'):'请选择自有普通表达式。');
}
async function lockedClipCopy(){if(!st.node||$('st-lc-copy').disabled)return;const p=ui.pin,g=st.generation,n=st.node;lc.source=null;lockedClipClearTarget();$('st-lc-source').replaceChildren();
 const x=await stRequest('locked-clipboard-copy',{node_id:n.node_id});if(!stSame(p,g)||st.node!==n)return;lc.source=x;const e=$('st-lc-source');
 e.append(stCard('已复制 '+x.source_definition_id+' · '+x.source_node_id,'真实 '+x.node_count+' 个节点；模板 '+x.template_sha256));
 for(const v of x.external_values)e.append(stCard('待连接 '+v.name+' · '+v.source_port_id,stType(v.type)+' · 原 '+v.reference_node_ids.length+' 处引用'));
 for(const v of x.static_targets)e.append(stCard('保留原真实调用目标',v.definition_id));
 text('st-lc-status','已复制派生模板；打开自有应用中的另一个真实目标叶。固定库不改，未发布。');lockedClipSelected(n,st.definition,n.value?.op==='const'||n.value?.op==='ref');
}
function lcOption(select,value,label){const o=element('option',label);o.value=value;select.append(o);}
async function lockedClipTarget(){if(!lc.source||!st.node||$('st-lc-target').disabled)return;const copy=lc.source,p=ui.pin,g=st.generation,n=st.node;lockedClipInvalidate();
 const x=await stRequest('locked-clipboard-target',{clipboard_ticket:copy.clipboard_ticket,node_id:n.node_id});if(!stSame(p,g)||st.node!==n||lc.source!==copy)return;
 lc.target=x;lc.bindings=[];const e=$('st-lc-bindings');e.replaceChildren();$('st-lc-target-card').replaceChildren(stCard('确切目标 '+x.definition_id+' · '+x.node_id,x.old_value_json));
 for(const v of x.external_values){
  const box=stCard(v.name+' · '+v.source_port_id,stType(v.type)+'；原求值顺序不变，仅映射输入'),kind=element('select'),value=element('input'),port=element('select');
  lcOption(kind,'','明确连接');const choices=x.destination_ports.filter(z=>JSON.stringify(z.type)===JSON.stringify(v.type));
  if(choices.length)lcOption(kind,'port','连接目标函数同类型正式输入');
  if(['i64','bool','text'].includes(v.type))lcOption(kind,v.type,'明确'+stType(v.type)+'常量');
  lcOption(port,'','明确选择真实目标PortID');
  for(const z of choices)lcOption(port,z.port_id,z.name+' · '+z.port_id+' · '+stType(z.type));
  value.placeholder='明确填写，文字允许空值';value.disabled=true;port.disabled=true;
  kind.addEventListener('change',()=>{lockedClipInvalidate();value.disabled=!kind.value||kind.value==='port';port.disabled=kind.value!=='port';value.value='';port.value='';});
  value.addEventListener('input',lockedClipInvalidate);port.addEventListener('change',lockedClipInvalidate);
  box.append(kind,port,value);e.append(box);lc.bindings.push({id:v.source_port_id,kind,value,port});
 }
 $('st-lc-preview').disabled=false;text('st-lc-status','每个真实外部输入须明确选同型正式 PortID 或明确标量；不猜局部变量。');
}
async function lockedClipPreview(){const t=lc.target,copy=lc.source,p=ui.pin,g=st.generation;if(!t||!copy)return;lockedClipInvalidate();const serial=lc.serial;
 const bindings=lc.bindings.map(v=>({source_port_id:v.id,kind:v.kind.value,value:v.kind.value==='port'?v.port.value:v.value.value}));
 const x=await stRequest('locked-clipboard-preview',{clipboard_ticket:copy.clipboard_ticket,node_id:t.node_id,old_node_sha:t.node_sha,bindings});
 if(!stSame(p,g)||serial!==lc.serial||t!==lc.target||copy!==lc.source)return;
 lc.pending=x;const lines=['原V115静态检查与原完整预览一致；独立业务尚未运行、未提交。','候选源码 '+x.candidate_source_sha256,'目标原表达式：'+x.old_value_json,'候选表达式：'+x.new_value_json];
 for(const v of x.explicit_bindings)lines.push('明确 '+v.source_port_id+' → '+v.value_json);
 for(const v of x.static_targets)lines.push('原静态目标不变 '+v.definition_id);
 text('st-lc-preview-result',lines.join('\n'));$('st-lc-node-map').replaceChildren(...x.node_mapping.map(v=>stCard(v.source_node_id+' → '+v.target_node_id,v.retained_destination_root?'保留实际目标根身份':'实际新分配后代身份')));
 show('st-lc-confirm',!!x.commit_available);text('st-lc-status',x.commit_available?'复核这份确切候选后才确认原门禁。':'本机没有小提交权限，预览未发布。');
}
async function lockedClipConfirm(){const x=lc.pending,copy=lc.source;if(!x?.commit_available||!copy)return;
 lc.pending=null;show('st-lc-confirm',false);
 try{const out=await stRequest('locked-clipboard-commit',{clipboard_ticket:copy.clipboard_ticket,commit_ticket:x.commit_ticket,decision:'commit_exact_locked_paste'});const note='实际本机接受 rev '+out.program.revision+'；原独立 '+out.gate_case_count+' 样例全部通过，未改批准。';try{await refresh();}finally{text('st-lc-status',note);}}
 catch(e){text('st-lc-status','原门禁拒绝或未接受；查看原版本。'+String(e.message||e));throw e;}
}
function guidedReset(){guidedState=null;guidedRows=[];show('st-guided-call',false);$('st-guided-target').replaceChildren();$('st-guided-rows').replaceChildren();$('st-guided-preview').disabled=true;text('st-guided-meta','');text('st-guided-result','');}
function guidedDirty(){stInvalidate();text('st-guided-result','');}
function guidedSelect(rows){const e=element('select','');for(const [v,l]of rows){const z=element('option',l);z.value=v;e.append(z);}e.value='';return e;}
function guidedType(k){return {i64:'整数',bool:'布尔',text:'文字'}[k]||k;}
async function guidedLoad(){
 const n=st.node;if(!n)return;guidedDirty();const p=ui.pin,g=st.generation;guidedState=null;guidedRows=[];$('st-guided-rows').replaceChildren();$('st-guided-preview').disabled=true;
 const x=await stRequest('guided-call-targets',{node_id:n.node_id,...(ui.session.locked_library_call_view?{search:$('st-guided-library-query').value}: {})});if(!stSame(p,g)||st.node!==n)return;if(x.node_sha!==n.node_sha||x.node_id!==n.node_id)throw Error('原选中值已变化');
 guidedState={node:n,targets:x};stOptions('st-guided-target',[['','明确选择已有函数'],...x.targets.map(t=>[t.definition_id,t.display_name+' · '+(t.locked_export?'固定库导出 · '+guidedType(t.returns)+' · '+t.parameter_count+'参数 · ':'')+t.definition_id])]);$('st-guided-target').value='';text('st-guided-meta','选中 '+n.node_id+' · '+guidedType(x.old_type)+'；'+(x.locked_exports?'已锁定的导出标量函数':'当前同包可见已有函数')+x.targets.length+'个。'+(x.more_not_shown?'仅首个有界目录页，其余不猜测。':''));}
function guidedRowSources(row,x){
 guidedDirty();row.source.replaceChildren();const chosen=x.target_ports.find(z=>z.port_id===row.target.value);
 const opts=[['','明确选择来源']];if(chosen){if(chosen.type===x.old_type)opts.push(['old','保留选中原值']);for(const v of x.caller_ports.filter(v=>v.type===chosen.type))opts.push(['port:'+v.port_id,'当前输入 '+v.name+' · '+v.port_id+' · '+guidedType(v.type)]);opts.push(['literal','明确'+guidedType(chosen.type)+'常量']);}
 for(const [v,l]of opts){const q=element('option',l);q.value=v;row.source.append(q);}row.source.value='';row.value.value='';row.value.disabled=true;row.value.placeholder=chosen?guidedType(chosen.type)+'常量（另行明确选中）':'先选择目标参数';
}
async function guidedOpen(){
 const state=guidedState,n=st.node,target=$('st-guided-target').value;if(!state||state.node!==n||!target)throw Error('明确选择一个已有函数');
 guidedDirty();const p=ui.pin,g=st.generation;guidedRows=[];$('st-guided-rows').replaceChildren();$('st-guided-preview').disabled=true;
 const x=await stRequest('guided-call-bindings',{node_id:n.node_id,target_definition_id:target});if(!stSame(p,g)||st.node!==n||guidedState!==state)return;
 if(x.node_sha!==n.node_sha||x.target_definition_id!==target)throw Error('原目标或选中值已变化');state.binding=x;state.target=target;
 text('st-guided-meta',x.target_display_name+' · '+target+' → '+guidedType(x.target_returns)+'；定义显示顺序 '+x.target_ports.map(z=>z.name+' ['+z.port_id+'] '+guidedType(z.type)).join('，')+'。请按下列顺序明确逐项绑定。');
 for(let i=0;i<x.target_ports.length;i++){
  const card=element('div','','tn-card');card.append(element('strong','第 '+(i+1)+' 个实际求值'));
  const t=guidedSelect([['','选择目标参数'],...x.target_ports.map(z=>[z.port_id,z.name+' · '+z.port_id+' · '+guidedType(z.type)])]);t.dataset.guidedTarget=String(i);
  const src=guidedSelect([['','先选择目标参数']]);src.dataset.guidedSource=String(i);
  const val=element('input','');val.dataset.guidedValue=String(i);val.disabled=true;val.placeholder='明确常量';
  const row={target:t,source:src,value:val};guidedRows.push(row);t.addEventListener('change',()=>guidedRowSources(row,x));src.addEventListener('change',()=>{guidedDirty();val.disabled=src.value!=='literal';val.value='';});val.addEventListener('input',guidedDirty);val.addEventListener('change',guidedDirty);
  const targetLabel=element('label','目标参数');targetLabel.append(t);const sourceLabel=element('label','输入来源');sourceLabel.append(src);const literalLabel=element('label','常量值（可留空仅用于空文本）');literalLabel.append(val);card.append(targetLabel,sourceLabel,literalLabel);$('st-guided-rows').append(card);
 }
 $('st-guided-preview').disabled=false;
}
async function guidedPreview(){
 const state=guidedState,n=st.node,x=state?.binding;if(!state||state.node!==n||!x||$('st-guided-target').value!==state.target)throw Error('先明确选择共享函数并读取真实参数');
 const seen=new Set(),bs=[];for(const row of guidedRows){const target=x.target_ports.find(z=>z.port_id===row.target.value),s=row.source.value;if(!target||seen.has(target.port_id)||!s)throw Error('每个目标参数恰好连接一次，所有来源都需明确');seen.add(target.port_id);let kind,value;if(s==='old'){kind='old';value='-';}else if(s.startsWith('port:')){kind='port';value=s.slice(5);}else if(s==='literal'){kind=target.type;value=row.value.value;if(kind!=='text'&&value==='')throw Error('明确填写常量');}else throw Error('明确来源');bs.push({target_port:target.port_id,kind,value});}
 guidedDirty();const p=ui.pin,g=st.generation,z=await stRequest('guided-call-preview',{node_id:n.node_id,old_node_sha:n.node_sha,target_definition_id:state.target,bindings:bs});if(!stSame(p,g)||st.node!==n||guidedState!==state)return;
 gcommitOffer(z);text('st-guided-result','原 V110 实际静态检查通过。实际求值顺序 '+z.call_plan.evaluation_order.join(' → ')+'；原业务尚未运行，未提交。'+(z.commit_available?'可使用原复核及两次确认。':'本机未开放提交。'));
}
document.getElementById('st-guided-library-query').addEventListener('input',()=>{guidedDirty();guidedState=null;guidedRows=[];$('st-guided-target').replaceChildren();$('st-guided-rows').replaceChildren();$('st-guided-preview').disabled=true;});
document.getElementById('st-guided-target').addEventListener('change',()=>{guidedDirty();guidedRows=[];$('st-guided-rows').replaceChildren();$('st-guided-preview').disabled=true;if(guidedState){guidedState.binding=null;guidedState.target=null;}});

let stHistorySerial=0;
async function stHistoryCompare(id){
 const p=ui.pin,g=st.generation,anchor=st.node?.node_id,n=id||anchor,serial=++stHistorySerial;if(!n||!anchor)return;
 const x=await stRequest('history-compare',{node_id:n});if(!stSame(p,g)||st.node?.node_id!==anchor||serial!==stHistorySerial)return;
 const e=$('st-history-cards');e.replaceChildren();
 if(x.schema==='bind-authenticated-statement-history-v1'){stStatementHistoryCards(e,x,anchor);return;}
 const label=x.status==='observed_local_source_conflict'?'观察到局部源码冲突':x.status==='no_observed_local_source_conflict_in_exact_cached_history'?'明确历史中未观察到局部源码冲突':'超出有限字面量建议范围';
 e.append(stCard(label,'稳定节点 '+n+'；原函数 '+x.original_anchor.definition_id+'。运行行为未知，仍须真实原业务约束与提交门；没有修改或授权。'));
 for(const h of x.history_checks){
  const summary=['节点 '+(h.selected_anchor_unchanged?'未变':'改变/退役'),'函数 '+(h.whole_owner_unchanged?'未变':'改变'),'项目声明 '+(h.declared_envelope_unchanged?'未变':'改变'),'原业务规则 '+(h.original_policy_pin_unchanged?'未变':'改变'),'引擎 '+(h.original_engine_pins_unchanged?'未变':'改变')].join('；');
  const c=stCard('版本 '+h.program.revision+' · '+h.selected_node.status,summary+'；源码 '+h.program.source_sha256);
  for(const [name,v]of [['变更函数',h.changed_definitions],['变更的直接被调用函数',h.changed_direct_targets],['变更的直接调用方',h.changed_direct_callers]])c.append(element('p',name+' '+v.count+'：'+v.ids.join('、')+(v.omitted?'（另有 '+v.omitted+' 个未展示）':'')));
  if(h.selected_node.path)c.append(element('p','实际位置 '+h.selected_node.path.join('/')+' · '+h.selected_node.node_sha));
  e.append(c);
 }
 for(const c of x.conflicts)e.append(stCard('版本 '+c.program.revision+' 冲突证据',c.reasons.join('；')));
 e.append(element('p','只查看认证缓存记录，读取源码 '+x.metrics.source_bytes_read+' 字节；间接调用、运行状态与全局行为未证明。'));
}
function stStatementHistoryCards(e,x,anchor){
 const n=x.selected_node_id,labels={live:'此精确版本存在',retired:'已明确退役（不复用）',absent_from_exact_registry_not_retirement:'此版本登记表中不存在，不等于退役'};
 const changes={canonical_subtree_changed:'原子树内容改变',ordered_statements_changed:'语句顺序改变',stable_locator_changed:'稳定身份位置改变',immediate_statement_adjacency_changed:'直接相邻语句改变',became_live_in_exact_adjacent_registry:'此相邻版本新增/出现',explicitly_retired:'明确退役'};
 e.append(stCard('已接受语句身份历史 · '+n,'版本 '+x.base_program.revision+' → '+x.current_program.revision+'；运行行为未知，仅认证历史，未修改或批准。'));
 if(n!==anchor)e.append(button('返回所选原节点 '+anchor,()=>stAction(()=>stHistoryCompare(anchor))));
 for(const h of x.history_checks){
  const v=h.identity,c=stCard('版本 '+h.program.revision+' · '+(labels[v.status]||v.status),'源码 '+h.program.source_sha256+'；独立规则 '+(h.approved_spec_unchanged?'未变':'改变')+'；引擎 '+(h.original_engine_pins_unchanged?'未变':'改变'));
  if(v.path)c.append(element('p',v.definition_id+' · '+v.path.join('/')+' · '+v.node_sha));
  if(v.block){c.append(element('p','真实语句顺序 '+v.block.statement_count+' 条 · '+v.block.ordered_statement_ids_sha256+(v.block.omitted?'；另 '+v.block.omitted+' 条未展示':'')));
   for(const [i,z]of v.block.ordered_statement_ids.entries())c.append(button((i+1)+' · '+z+' 查看此语句历史',()=>stAction(()=>stHistoryCompare(z))));
  }
  if(v.block_id)c.append(button('所属语句块 '+v.block_id,()=>stAction(()=>stHistoryCompare(v.block_id))));
  if(v.previous_node_id)c.append(button('上一个 '+v.previous_node_id,()=>stAction(()=>stHistoryCompare(v.previous_node_id))));
  if(v.next_node_id)c.append(button('下一个 '+v.next_node_id,()=>stAction(()=>stHistoryCompare(v.next_node_id))));
  c.append(element('p',h.changes_from_previous.length?h.changes_from_previous.map(z=>changes[z]||z).join('；'):'在已展示比较维度未记录变化'));
  e.append(c);
 }
 e.append(element('p','只查看原认证缓存，源码读取 '+x.metrics.source_bytes_read+' 字节；不证明间接影响/执行行为，也不授予任何提交。'));
}
// Uses the existing standard workbench state and exact CLI query/preview only.
let dl={pinKey:null,add:null,delete:null,params:[],connections:[],values:{},rev:0,previewSerial:0};
function dlInvalidatePreview(){gcommitReset();dl.previewSerial++;text('st-dl-preview-result','输入已改变，请重新检查候选。');}
function dlValueUI(title,choices=[]){
 const e=element('div','','tn-card'),t=element('strong',title),kind=element('select'),v=element('input'),link=element('select');
 for(const [k,n]of [['','明确类型'],['i64','整数'],['bool','布尔 true/false'],['text','文本（可空）'],['unit','无值']]){const op=element('option',n);op.value=k;kind.append(op);}
 for(const [k,n]of [['port','函数输入'],['local','前置局部变量']])if(choices.some(z=>z.kind===k)){const op=element('option',n);op.value=k;kind.append(op);}
 function selectKind(){const k=kind.value,isRef=k==='port'||k==='local';v.disabled=isRef;link.replaceChildren(...choices.filter(z=>z.kind===k).map(z=>{const o=element('option',z.label+(z.type?' · '+stType(z.type):' · 类型由原编译器检查'));o.value=z.id;return o}));link.disabled=!isRef;dlInvalidatePreview();}
 v.placeholder='明确填写；不默认猜值';kind.addEventListener('change',selectKind);v.addEventListener('input',dlInvalidatePreview);link.addEventListener('change',dlInvalidatePreview);link.disabled=true;e.append(t,kind,v);if(choices.length)e.append(link);return {e,kind,v,link};
}
function dlValue(x){let k=x.kind.value;return k==='port'||k==='local'?{kind:k,id:x.link.value}:{kind:k,text:x.v.value};}
function dlAddInvalidate(){dlInvalidatePreview();dl.rev++;dl.add=null;dl.connections=[];dl.values={};show('st-dl-add-detail',false);$('st-dl-connections').replaceChildren();}
function dlParam(){
 if(dl.params.length>=16)throw Error('最多16个明确参数');const e=element('div','','tn-card'),name=element('input'),type=element('select'),remove=element('button','移除参数');
 name.placeholder='明确参数名';for(const k of ['','i64','bool','text','unit']){const op=element('option',k||'请选择类型');op.value=k;type.append(op);}
 const r={e,name,type};dl.params.push(r);e.append(name,type,remove);$('st-dl-parameters').append(e);
 for(const v of [name,type])v.addEventListener('change',dlAddInvalidate);
 remove.addEventListener('click',()=>{dl.params=dl.params.filter(a=>a!==r);$('st-dl-parameters').replaceChildren(...dl.params.map(a=>a.e));dlAddInvalidate();});
 dlAddInvalidate();return r;
}
function dlReset(s){
 const key=JSON.stringify(s.program);
 if(dl.pinKey!==key){dl={pinKey:key,add:null,delete:null,params:[],connections:[],values:{},rev:0,previewSerial:0};$('st-dl-parameters').replaceChildren();$('st-dl-delete-sites').replaceChildren();dlAddInvalidate();text('st-dl-preview-result','');}
 show('st-definition-lifecycle',!!s.definition_view);text('st-dl-scope-note',s.graph_commit_enabled?'先静态检查，再复核并明确确认原Gate小提交。所有新函数须连至少一个实际调用；未检查的独立定义不会被接受。':'静态候选未运行原业务，不自动提交。');show('st-dl-controls',!!s.definition_preview);dlHistoryReset(s);
}
function dlNavigation(nav){
 if(!ui.session.definition_view)return;
 const v=nav.retired_definitions;stOptions('st-dl-retired',[['','选择真实退休定义'],...(v?.ids||[]).map(id=>[id,id])]);$('st-dl-retired').value='';
 if(v?.omitted)text('st-dl-identity-result','退休定义共 '+v.count+'，未展示 '+v.omitted+'，精确目录SHA '+v.sha256);
}
function dlDefinition(d){
 if(!ui.session.definition_view)return;
 dlInvalidatePreview();dl.delete=null;$('st-dl-delete-sites').replaceChildren();
 text('st-dl-current',d.display_name+' · '+d.definition_id+' · 原创建版本 '+d.created_revision+'。DefID固定，显示名可单独变化。');
 text('st-dl-placement','新增位置：'+d.placement.package+'@'+d.placement.version+' / '+(d.placement.module||'包根'));
 $('st-dl-rename').value='';show('st-dl-delete-controls',!!ui.session.definition_preview&&d.created_revision>1);
}
async function dlIdentity(){
 const id=$('st-dl-retired').value||$('st-dl-lookup').value||st.definition?.definition_id;if(!id)throw Error('选择原稳定DefID');
 const p=ui.pin,x=await stRequest('definition-identity',{definition_id:id});if(JSON.stringify(ui.pin)!==JSON.stringify(p))return;
 text('st-dl-identity-result',x.definition_id+' · '+(x.status==='retired'?'明确退役 rev '+x.retired_revision+'，不得复用；最后显示名 '+x.last_display_name:'存在，创建 rev '+x.created_revision+' · '+x.display_name));
}
async function dlAddDraft(){
 if(!st.definition?.placement)throw Error('先选择实际包中函数');const d=st.definition.placement,p=ui.pin,serial=++dl.rev;
 const design={package:d.package,version:d.version,module:d.module,member_id:$('st-dl-member').value,display_name:$('st-dl-name').value,returns:$('st-dl-return').value,parameters:dl.params.map(r=>({name:r.name.value,type:r.type.value}))};
 const x=await stRequest('definition-add-draft',{design});if(JSON.stringify(ui.pin)!==JSON.stringify(p)||serial!==dl.rev)return;
 dl.add=x;dl.connections=[];dl.values={};
 text('st-dl-draft-id','候选稳定DefID '+x.draft.definition_id+'；尚未进入已接受程序。');
 const el=$('st-dl-ports');el.replaceChildren();for(const id of x.draft.port_display_order){const v=x.draft.ports[id];el.append(stCard(v.name+' · '+id,v.type));}
 stOptions('st-dl-body-port',[['','明确选择'],...x.draft.port_display_order.map(id=>[id,x.draft.ports[id].name+' · '+id])]);$('st-dl-body-port').value='';
 const i64=draftIntegerPorts(x.draft);
 const modes=[['','明确选择'],['literal','返回字面值'],['port','返回端口'],['select','按布尔端口选择两字面值']];
 if(ui.session.graph_move_view&&x.draft.design.returns==='i64'&&i64.length>=2)modes.push(['arithmetic','两个整数输入运算（加 / 减 / 乘）']);
 stOptions('st-dl-body-mode',modes);$('st-dl-body-mode').value='';
 for(const k of ['left','right']){stOptions('st-dl-arithmetic-'+k,[['','明确选择整数输入'],...i64]);$('st-dl-arithmetic-'+k).value='';}
 $('st-dl-arithmetic-op').value='';dlBodyMode();
 for(const [key,id,title]of [['body','st-dl-body-value','返回字面值'],['yes','st-dl-true-value','条件真时值'],['no','st-dl-false-value','条件假时值']]){const q=dlValueUI(title);dl.values[key]=q;$(id).replaceChildren(q.e);}
 $('st-dl-connections').replaceChildren();show('st-dl-add-detail',true);
}
function draftIntegerPorts(d){return d.port_display_order.filter(id=>d.ports[id].type==='i64').map(id=>[id,d.ports[id].name+' · '+id+' · 整数']);}
function dlBodyMode(){dlInvalidatePreview();const m=$('st-dl-body-mode').value;
 const visible=m==='arithmetic'&&!!ui.session.graph_move_view;show('st-dl-arithmetic',visible);for(const id of ['st-dl-existing-body-port','st-dl-body-value','st-dl-true-value','st-dl-false-value'])show(id,!visible);
 const d=dl.add?.draft,L=$('st-dl-arithmetic-left').value,R=$('st-dl-arithmetic-right').value,op=$('st-dl-arithmetic-op').value;
 const signs={add:'＋',sub:'−',mul:'×'};text('st-dl-arithmetic-summary',visible&&d?.ports[L]&&d?.ports[R]&&signs[op]?'返回 '+d.ports[L].name+' '+signs[op]+' '+d.ports[R].name+'（整数）':'请明确左右输入与运算，不自动补值。');
}
function dlConnect(){
 if(!dl.add||!st.node||st.node.kind!=='expr'||!['const','ref'].includes(st.node.value?.op))throw Error('先生成草案，然后选择真实旧标量叶');
 if(dl.connections.some(c=>c.node_id===st.node.node_id))throw Error('此稳定叶已连接');
 let choices=[];if(ui.session.graph_variable_preview){if(!graphLeafChoices||graphLeafChoices.node_id!==st.node.node_id)throw Error('先读取精确原叶的连接范围');choices=graphLeafChoices.choices;}
 const c={node_id:st.node.node_id,old_node_sha:st.node.node_sha,owner:st.node.definition_id,fields:[]};const d=dl.add.draft;dlInvalidatePreview();
 const e=stCard(c.owner+' · '+c.node_id,'原指纹 '+c.old_node_sha+'；每个新端口须明确给出值。求值次序为以下端口顺序。');
 for(const id of d.port_display_order){const q=dlValueUI(d.ports[id].name+' ['+id+'] · '+stType(d.ports[id].type),choices);c.fields.push({id,...q});e.append(q.e);}
 const remove=element('button','移除此连接');e.append(remove);c.e=e;dl.connections.push(c);$('st-dl-connections').append(e);
 remove.addEventListener('click',()=>{dlInvalidatePreview();dl.connections=dl.connections.filter(z=>z!==c);$('st-dl-connections').replaceChildren(...dl.connections.map(z=>z.e));});
}
function dlShowPreview(q){
 gcommitOffer(q);const c=q.change,labels={allocated_port_ids:'新增端口身份',retired_port_ids:'退役端口身份',allocated_node_ids:'新增节点身份',retired_node_ids:'退役节点身份',connected_calls:'同步连接调用',replaced_calls:'明确替换调用'};
 const lines=['真实静态检查完成；原业务案例尚未执行，未提交。','候选 rev '+q.candidate_revision+' · '+c.definition_id+' · '+c.operation,'候选源码 '+q.candidate_source_sha256];
 for(const k of Object.keys(labels))if(c[k+'_count']!==undefined){lines.push(labels[k]+' '+c[k+'_count']+(c[k+'_omitted']?'（未展示 '+c[k+'_omitted']+'，完整SHA '+c[k+'_sha256']+'）':''));if(k==='connected_calls'||k==='replaced_calls')for(const r of c[k])lines.push('  '+r.owner+' · '+r.node_id+' · 原调用新/旧边 '+(r.new_bindings||r.evaluation_edges||[]).map(v=>v.port_id).join(' → '));}
 if(c.stable_def_id_unchanged)lines.push('稳定DefID不变，显示名 '+c.old_display_name+' → '+c.new_display_name);
 text('st-dl-preview-result',lines.join('\n'));
}
async function dlAddPreview(){
 if(!dl.add)throw Error('先生成实际草案');const d=dl.add,x=dl.values,m=$('st-dl-body-mode').value,body_design=m==='literal'?{mode:m,value:dlValue(x.body)}:m==='port'?{mode:m,port_id:$('st-dl-body-port').value}:m==='arithmetic'?{mode:m,operator:$('st-dl-arithmetic-op').value,left_port_id:$('st-dl-arithmetic-left').value,right_port_id:$('st-dl-arithmetic-right').value}:{mode:m,port_id:$('st-dl-body-port').value,true_value:dlValue(x.yes),false_value:dlValue(x.no)};
 const connections=dl.connections.map(c=>({node_id:c.node_id,old_node_sha:c.old_node_sha,values:c.fields.map(v=>({port_id:v.id,...dlValue(v)}))}));
 const serial=++dl.previewSerial,q=await stRequest('definition-add-preview',{design:d.draft.design,draft_sha256:d.draft_sha256,body_design,connections});if(dl.add===d&&serial===dl.previewSerial)dlShowPreview(q);
}
async function dlDeleteDraft(){
 if(!st.definition)throw Error('选择原定义');const d=st.definition,x=await stRequest('definition-delete-draft',{design:{definition_id:d.definition_id,expected_definition_sha:d.definition_sha256}});if(st.definition!==d)return;
 dl.delete=x;dl.deleteFields=[];const e=$('st-dl-delete-sites');e.replaceChildren();
 for(const p of x.draft.sites){const c=stCard(p.owner+' · '+p.node_id,'原实际求值边 '+p.evaluation_edges.map(v=>v.port_id).join(' → ')+'；明确选择替换结果');const q=dlValueUI('替换字面值');c.append(q.e);e.append(c);dl.deleteFields.push({site:p,...q});}
 e.append(element('p','原真实调用 '+x.draft.sites.length+' 个；将退役端口 '+x.draft.retiring_port_ids.join('、')));
}
async function dlDeletePreview(){
 if(!dl.delete)throw Error('先查看实际引用');const d=dl.delete;const replacements=dl.deleteFields.map(v=>({node_id:v.site.node_id,old_node_sha:v.site.old_node_sha,value:dlValue(v)}));
 const serial=++dl.previewSerial,q=await stRequest('definition-delete-preview',{design:d.draft.design,draft_sha256:d.draft_sha256,replacements});if(dl.delete===d&&serial===dl.previewSerial)dlShowPreview(q);
}
async function dlRenamePreview(){
 if(!st.definition)throw Error('选择原定义');const d=st.definition,serial=++dl.previewSerial,q=await stRequest('definition-rename-preview',{definition_id:d.definition_id,expected_definition_sha:d.definition_sha256,old_display_name:d.display_name,new_display_name:$('st-dl-rename').value});if(st.definition===d&&serial===dl.previewSerial)dlShowPreview(q);
}

let dlHist={key:null,serial:0,page:null};
function dlHistoryReset(s){
 const key=JSON.stringify(s.program),h=s.history_view;
 if(dlHist.key!==key){dlHist={key,serial:dlHist.serial+1,page:null};$('st-dl-history-cards').replaceChildren();$('st-dl-history-page').replaceChildren();show('st-dl-history-next',false);}
 show('st-dl-history-panel',!!h?.enabled&&!!h?.definition_history);
 if(h?.enabled&&h?.definition_history)text('st-dl-history-pins','固定已接受版本 '+h.base_program.revision+' → '+h.current_program.revision+'；只读原认证历史，不复查最新版本或证明运行行为。');
}
async function dlHistoryCompare(){
 const id=$('st-dl-retired').value||$('st-dl-lookup').value||st.definition?.definition_id;
 if(!id)throw Error('选择真实定义或明确退休DefID');const p=ui.pin,serial=++dlHist.serial;
 const x=await stRequest('definition-history-compare',{definition_id:id});if(JSON.stringify(ui.pin)!==JSON.stringify(p)||serial!==dlHist.serial)return;
 const e=$('st-dl-history-cards');e.replaceChildren();$('st-dl-history-page').replaceChildren();dlHist.page=null;show('st-dl-history-next',false);
 const states={live:'存在',retired:'明确退役（不得复用）',absent_from_exact_registry_not_retirement:'登记表中不存在，不等于退休'},changes={became_live_in_exact_adjacent_registry:'此相邻版本新增/出现',original_display_name_changed:'仅记录显示名变化',explicitly_retired:'明确退役',explicit_incoming_reference_posting_changed:'明确入引用记录变化',explicit_outgoing_reference_posting_changed:'明确出引用记录变化',canonical_definition_changed:'原定义内容变化'};
 e.append(stCard('原稳定DefID '+id,'固定接受版本 '+x.base_program.revision+' → '+x.current_program.revision+'；运行行为未知，未修改、未批准。'));
 for(const r of x.history_checks){const v=r.identity,rev=r.program.revision,c=stCard('版本 '+rev+' · '+(states[v.status]||v.status)+' · '+(v.display_name||v.last_display_name||''),'源码 '+r.program.source_sha256+'；原业务 '+(r.original_policy_pin_unchanged?'未变':'改变')+'；引擎 '+(r.original_engine_pins_unchanged?'未变':'改变'));
  if(v.canonical_definition_sha256)c.append(element('p','原定义内容SHA '+v.canonical_definition_sha256));
  if(v.incoming_explicit)c.append(element('p','明确源入引用 '+v.incoming_explicit.count+' 条：'+v.incoming_explicit.reference_node_ids.join('、')+(v.incoming_explicit.omitted?'；未展示 '+v.incoming_explicit.omitted+' 条':'')+'；完整引用SHA '+v.incoming_explicit.exact_explicit_reference_rows_sha256));
  if(r.changes_from_previous.length)c.append(element('p',r.changes_from_previous.map(z=>changes[z]||z).join('；')));
  const hasPin=ui.session.history_view.explicit_revisions.includes(rev);
  if(hasPin&&v.status!=='absent_from_exact_registry_not_retirement'){
   c.append(button('查看版本 '+rev+' 原定义调用',()=>stAction(()=>dlHistoryPage(rev,'definition-history',id))));
   for(const port of v.live_port_ids||[])c.append(button('版本 '+rev+' 活端口 '+port,()=>stAction(()=>dlHistoryPage(rev,'port-history',port))));
   for(const port of v.retired_port_ids||[])c.append(button('版本 '+rev+' 退役端口 '+port,()=>stAction(()=>dlHistoryPage(rev,'port-history',port))));
  }else if(!hasPin)c.append(element('p','此版本未提供本机单独Pin，不能直接展开原记录。'));
  e.append(c);
 }
 e.append(element('p','认证历史读取源码 '+x.metrics.source_bytes_read+' 字节；动态、间接和运行影响未知。'));
}
async function dlHistoryPage(revision,relation,selection,offset=0,context=null){
 const p=ui.pin,serial=++dlHist.serial,x=await stRequest('definition-history-page',{revision,relation,selection,offset,context_sha256:context});if(JSON.stringify(ui.pin)!==JSON.stringify(p)||serial!==dlHist.serial)return;
 const q=x.query,c=q.card,e=$('st-dl-history-page');if(offset===0)e.replaceChildren();
 if(offset===0){e.append(stCard('版本 '+revision+' · '+selection+' · '+(c.status==='retired'?'明确退役':'存在'),'原精确Pin '+x.program.snapshot_sha256+'；原记录总量 '+q.total+'；只读静态确定引用，非运行轨迹。'));
  if(c.declaration_or_tombstone){const v=c.declaration_or_tombstone;e.append(element('p','端口 '+c.port_id+' · '+v.name+' · '+v.type+' · '+(c.status==='retired'?'退休版本 '+v.retired_revision:'原ABI '+v.abi_name)+' · 所属 '+c.definition_id));}
 }
 for(const r of q.rows){
  if(r.kind==='explicit_source_reference'){const edges=r.stable_call?.evaluation_edges||[];e.append(stCard(r.owner+' · '+r.reference_node_id+' → '+r.target,'原真实静态连接 '+edges.map(v=>v.evaluation_index+': '+v.port_identity+' ← '+v.argument_node_id).join(' → ')+'；源位置 '+r.locator.join('/')));}
  else if(r.kind==='static_call_argument')e.append(stCard(r.definition_id+' · '+r.consumer_node_id,'原端口 '+selection+' ← '+r.argument_node_id+'；真实求值序号 '+r.evaluation_index+'；原参数指纹 '+r.argument_node_sha256));
  else e.append(stCard(r.definition_id||r.owner||'明确源记录',r.kind+' · '+(r.consumer_node_id||r.reference_node_id||r.node_id||'')+' · '+(r.argument_node_id||'')));
 }
 e.append(element('p','本组 '+q.rows.length+'；下一偏移 '+(q.next_offset??'没有')+'；超限 '+q.oversized_rows+'；包装遗漏 '+q.wrapper_omitted_rows+'；固定上下文 '+q.index_context_sha256));
 dlHist.page=q.next_offset===null?null:{revision,relation,selection,offset:q.next_offset,context:q.index_context_sha256};
 show('st-dl-history-next',!!dlHist.page);
}
async function dlHistoryNext(){const z=dlHist.page;if(z)await dlHistoryPage(z.revision,z.relation,z.selection,z.offset,z.context);}
// UI selection shell only. Real semantic copy and paste handlers are provided
// by the exact accepted core adapter when available. Never recreate source.
let graphclip={pinKey:null,block:null,expression:null,first:null,last:null,packet:null,draft:null,generation:0};
function gcStatus(s){text('st-clipboard-status',s);}
function gcReset(s){
 const key=JSON.stringify(s.program);
 if(graphclip.pinKey!==key){graphclip={pinKey:key,block:null,expression:null,first:null,last:null,packet:null,draft:null,generation:graphclip.generation+1};show('st-clipboard-template',false);show('st-clipboard-paste-draft',false);gcStatus('');}
 show('st-clipboard-panel',!!s.clipboard_view);crossReset(s);
}
function gcLeaveBlock(){
 graphclip.block=null;graphclip.expression=null;graphclip.first=null;graphclip.last=null;graphclip.draft=null;graphclip.generation++;
 show('st-clipboard-source',false);show('st-clipboard-paste-draft',false);
 $('st-clipboard-copy').disabled=true;$('st-clipboard-paste').disabled=true;if(graphclip.packet)gcStatus('已复制原模板，请打开目标真实有序语句块。');
}
function gcChoose(i,extend){
 const rows=graphclip.block?.statements||[];
 if(i<0||i>=rows.length)return;
 if(extend&&graphclip.first!==null)graphclip.last=i;else graphclip.first=graphclip.last=i;
 $('st-clipboard-first').value=String(Math.min(graphclip.first,graphclip.last));$('st-clipboard-last').value=String(Math.max(graphclip.first,graphclip.last));
 gcDrawSelection();
}
function gcDrawSelection(){
 graphclip.generation++;
 const rows=graphclip.block?.statements||[],a=$('st-clipboard-first').value,b=$('st-clipboard-last').value;
 const list=$('st-clipboard-source-choices');list.replaceChildren();
 for(let i=0;i<rows.length;i++){
  const r=rows[i],e=element('button',(i+1)+' · '+r.op+' · '+r.statement_id,'tn-card');
  const checked=a!==''&&b!==''&&i>=Number(a)&&i<=Number(b);e.setAttribute('aria-pressed',String(checked));e.classList.toggle('selected',checked);
  e.addEventListener('click',ev=>{gcChoose(i,!!ev?.shiftKey);$('st-clipboard-panel').focus?.()});list.append(e);
 }
 $('st-clipboard-copy').disabled=!ui.session.clipboard_preview||a===''||b===''||Number(a)>Number(b);
}
function gcBlock(x){
 graphclip.block=x;graphclip.expression=null;graphclip.first=graphclip.last=null;graphclip.draft=null;graphclip.generation++;
 show('st-clipboard-panel',!!ui.session.clipboard_view);show('st-clipboard-source',true);show('st-clipboard-paste-draft',false);
 text('st-clipboard-block',x.definition_id+' · '+x.block_id+' · '+x.path.join('/')+'；真实有序语句。'+(ui.session.control_clipboard?'控制结构工具：请选择含初始化的完整循环/分支；逃逸break/continue由原核心拒绝。':''));
 const rows=x.statements.map((r,i)=>[String(i),(i+1)+' · '+r.op+' · '+r.statement_id]);
 stOptions('st-clipboard-first',[['','选择起点'],...rows]);stOptions('st-clipboard-last',[['','选择终点'],...rows]);$('st-clipboard-first').value='';$('st-clipboard-last').value='';
 const gaps=Array.from({length:x.statements.length+1},(_,i)=>[String(i),(x.statements[i-1]?.statement_id||'块开始')+' → '+(x.statements[i]?.statement_id||'块末尾')]);stOptions('st-clipboard-gap',[['','明确选择位置'],...gaps]);$('st-clipboard-gap').value='';
 $('st-clipboard-paste').disabled=true;gcDrawSelection();show('st-clipboard-template',!!graphclip.packet);
}
function gcSelection(){
 const x=graphclip.block,a=$('st-clipboard-first').value,b=$('st-clipboard-last').value;
 if(!x||a===''||b===''||Number(a)>Number(b))throw Error('明确选择连续语句起止');
 return {block:x,rows:x.statements.slice(Number(a),Number(b)+1)};
}
function gcGap(){
 const x=graphclip.block,v=$('st-clipboard-gap').value;
 if(!x||v==='')throw Error('选择目标真实相邻位置');
 const i=Number(v);return {block:x,previous:x.statements[i-1]?.statement_id||null,next:x.statements[i]?.statement_id||null};
}
function gcIsTextFocus(e){
 // Native text/selection editing remains native. Never prevent default for
 // text fields, dropdowns or contenteditable children.
 const t=e.target;
 return !!(t&&(t.isContentEditable||t.closest?.('input,textarea,select,[contenteditable="true"],[contenteditable="plaintext-only"]')||['INPUT','TEXTAREA','SELECT'].includes(String(t.tagName).toUpperCase())));
}
function gcKeys(e){
 if(e.defaultPrevented||!ui.session?.clipboard_view||!ui.session?.clipboard_preview||!(e.ctrlKey||e.metaKey)||e.altKey||e.shiftKey||e.repeat||gcIsTextFocus(e))return;
 const selection=document.getSelection?.();if(selection&&!selection.isCollapsed&&String(selection).length)return;
 const t=e.target,panel=$('st-clipboard-panel');
 if(t!==panel&&!panel.contains?.(t))return;
 const k=String(e.key).toLowerCase();
 if(k==='c'&&(graphclip.block||graphclip.expression)&&!$('st-clipboard-copy').disabled){e.preventDefault();stAction(gcCopy);}
 else if(k==='v'&&graphclip.packet&&graphclip.block&&!$('st-clipboard-paste').disabled){e.preventDefault();stAction(gcPaste);}
}
document.addEventListener?.('keydown',e=>{gcKeys(e);crossKeys(e);});
for(const id of ['st-clipboard-first','st-clipboard-last'])document.getElementById(id).addEventListener('change',gcDrawSelection);
document.getElementById('st-clipboard-gap').addEventListener('change',()=>{$('st-clipboard-paste').disabled=!ui.session.clipboard_preview||!graphclip.packet||$('st-clipboard-gap').value==='';graphclip.draft=null;show('st-clipboard-paste-draft',false)});

function gcExpression(node){
 graphclip.expression=node;show('st-clipboard-panel',!!ui.session.clipboard_view);show('st-clipboard-source',true);
 text('st-clipboard-block',node.definition_id+' · 表达式 '+node.node_id+' · '+node.path.join('/')+'；复制后粘贴为新局部绑定。');
 $('st-clipboard-source-choices').replaceChildren();$('st-clipboard-first').replaceChildren();$('st-clipboard-last').replaceChildren();$('st-clipboard-copy').disabled=!ui.session.clipboard_preview;
 show('st-clipboard-template',!!graphclip.packet);
}
async function gcCopy(){
 if(!ui.session.clipboard_preview)return;
 const p=ui.pin,g=++graphclip.generation;
 let sel;if(graphclip.expression)sel={kind:'expression',node_id:graphclip.expression.node_id};
 else{const x=gcSelection();sel={kind:'statements',block_id:x.block.block_id,first_statement_id:x.rows[0].statement_id,last_statement_id:x.rows.at(-1).statement_id};}
 const q=await stRequest('clipboard-copy',{selection:sel});if(JSON.stringify(ui.pin)!==JSON.stringify(p)||g!==graphclip.generation)return;
 gcRenderTemplate(q);
}
function gcRenderTemplate(q){
 graphclip.packet=q;graphclip.draft=null;show('st-clipboard-template',true);show('st-clipboard-paste-draft',false);const t=q.template,e=$('st-clipboard-template-cards');e.replaceChildren();
 text('st-clipboard-template-info',(q.cross?'已复制明确独立来源 ':'已复制 ')+t.source_definition_id+' · rev '+t.source_program.revision+'；原模板 '+q.template_sha256+'；真实源节点 '+t.nodes.length+'。目标新身份由原核心分配。');
 if(ui.session.control_clipboard)gcControlTree(e,t);
 for(const v of t.local_bindings)e.append(stCard((v.kind==='binder'?'分支payload绑定 ':'内部绑定 ')+v.source_binding_node_id+' · '+v.source_name,'粘贴时由核心生成新局部身份与内部连接。'));
 for(const v of t.static_targets)e.append(stCard('保持真实共享函数 '+v.definition_id,'原签名 '+v.signature_sha256+'；不克隆定义。'));
 for(const v of t.external_values)e.append(stCard('需补线 '+v.source_port_id+' · '+v.name,stType(v.type)));
 for(const v of t.unknown_external)e.append(stCard('外部类型/来源未确定','变量 '+v.source_name+'，原绑定 '+(v.source_binding_node_id||'未知')+'；原核心未能独立确定类型/作用域。请复制其定义语句或明确原输入端口，不会猜测。'));
 $('st-clipboard-paste').disabled=!graphclip.block||$('st-clipboard-gap').value==='';
 gcStatus('复制真实原模板，源图未改；请选择明确目标位置。');
}
function gcControlTree(e,t){
 // Render only the actual copied control tree and actual relative-path IDs.
 // No reconstructed control flow or newly guessed execution.
 if(t.kind!=='statements')return;
 const ids=new Map(t.nodes.map(v=>[JSON.stringify(v.relative_path),v.source_node_id]));
 const walk=(rows,p,depth)=>{for(const [i,x]of rows.entries()){
  const path=[...p,i],label=x.op==='activate'?'activate '+(x.mode||''):x.op==='match'?'match':x.op;
  e.append(stCard('　'.repeat(depth)+label+' · '+(ids.get(JSON.stringify(path))||'')+(x.target?' · '+x.target:''),'原选中作用域 '+path.join('/')));
  if(Array.isArray(x.body))walk(x.body,[...path,'body'],depth+1);
  if(Array.isArray(x.else)&&x.else.length){e.append(stCard('　'.repeat(depth+1)+'else','实际原分支'));walk(x.else,[...path,'else'],depth+2);}
  if(x.cases)for(const [k,c]of Object.entries(x.cases)){e.append(stCard('　'.repeat(depth+1)+'case '+k+(c.bind?' · '+c.bind:''),'原分支局部payload作用域 '+(ids.get(JSON.stringify([...path,'cases',k,'bind']))||'')));if(Array.isArray(c.body))walk(c.body,[...path,'cases',k,'body'],depth+2);}
 }};
 walk(t.graph,[],0);
}
async function gcPaste(){
 if(!ui.session.clipboard_preview||!graphclip.packet)return;
 const gap=gcGap(),t=graphclip.packet.template;
 graphclip.draft=null;graphclip.bindingFields=[];const e=$('st-clipboard-bindings');e.replaceChildren();
 text('st-clipboard-destination','目标 '+gap.block.definition_id+' · '+gap.block.block_id+'；'+(gap.previous||'块开始')+' → '+(gap.next||'块末尾')+'。内部绑定重新分配，已有函数仍共享DefID。');
 const cards=$('st-clipboard-draft-cards');cards.replaceChildren();
 for(const v of t.external_values){
  const box=stCard(v.source_port_id+' · '+v.name,stType(v.type)+'：请选择目标已有输入端口或明确字面值。');
  const mode=element('select');for(const [k,label]of [['','明确补线'],['port','目标现有输入端口'],['literal','明确标量字面值']]){const o=element('option',label);o.value=k;mode.append(o);}
  const port=element('select'),empty=element('option','明确选择真实目标PortID');empty.value='';port.append(empty);
  for(const z of st.definition?.ports||[]){const o=element('option',z.name+' · '+z.port_identity+' · '+stType(z.type));o.value=z.port_identity;port.append(o);}
  const value=dlValueUI('或明确类型和值');box.append(mode,port,value.e);e.append(box);
  const field={source_port_id:v.source_port_id,mode,port,value};graphclip.bindingFields.push(field);
  for(const q of [mode,port,value.kind,value.v])q.addEventListener('change',()=>{graphclip.draft=null;gcStatus('补线已变化，请重新检查。')});
  value.v.addEventListener('input',()=>{graphclip.draft=null;gcStatus('补线已变化，请重新检查。')});
 }
 if(graphclip.packet.cross)crossMapUI(t);else $('st-cross-static-mappings').replaceChildren();
 show('st-clipboard-paste-draft',true);gcStatus(t.external_values.length||t.unknown_external.length||graphclip.packet.cross&&t.static_targets.length?'请明确外部补线；缺值不能粘贴。':'已明确目的地，正在检查原候选。');
 if(!t.external_values.length&&!t.unknown_external.length&&(!graphclip.packet.cross||!t.static_targets.length))await gcPreview();
}
function gcPacket(){
 const x=gcGap(),q=graphclip.packet;if(!q)throw Error('先复制真实模板');
 const external_values=(graphclip.bindingFields||[]).map(v=>v.mode.value==='port'?{source_port_id:v.source_port_id,mode:'port',destination_port_id:v.port.value}:v.mode.value==='literal'?{source_port_id:v.source_port_id,mode:'literal',value:dlValue(v.value)}:{source_port_id:v.source_port_id,mode:''});
 const out={template:q.template,template_sha256:q.template_sha256,destination:{block_id:x.block.block_id,old_block_sha:x.block.block_sha256,previous_statement_id:x.previous,next_statement_id:x.next},external_values};
 return q.cross?{...out,origin_id:q.origin_id,static_target_bindings:crossMappingPacket()}:out;
}
async function gcPreview(){
 if(!ui.session.clipboard_preview)return;
 const p=ui.pin,g=graphclip.generation,packet=gcPacket(),before=JSON.stringify(packet);
 const cross=!!graphclip.packet.cross,d=await stRequest(cross?'cross-paste-draft':'clipboard-paste-draft',packet);if(JSON.stringify(ui.pin)!==JSON.stringify(p)||g!==graphclip.generation||before!==JSON.stringify(gcPacket()))return;graphclip.draft=d;
 const q=await stRequest(cross?'cross-paste-preview':'clipboard-paste-preview',{...packet,draft_sha256:d.draft_sha256});if(JSON.stringify(ui.pin)!==JSON.stringify(p)||g!==graphclip.generation||before!==JSON.stringify(gcPacket()))return;
 gcommitOffer(q);const a=q.audit,e=$('st-clipboard-draft-cards');e.replaceChildren();
 e.append(stCard('真实静态检查完成 · 尚未提交','候选 rev '+q.candidate_revision+'；源码 '+q.candidate_source_sha256+'；新节点 '+a.allocated_node_ids_count+'，原批准未复制，原业务案例未执行。'));
 for(const v of a.node_mapping)e.append(stCard('原 '+v.source_node_id+' → 新 '+v.new_node_id,'实际位置 '+v.source_path.join('/')+' → '+v.new_path.join('/')));
 for(const v of a.local_bindings)e.append(stCard('内部连接 '+v.source_binding_node_id+' → '+v.new_binding_node_id,'新局部名 '+v.new_name+'；引用 '+v.references.map(r=>r.source_node_id+' → '+r.new_node_id).join('、')+((v.assignments||[]).length?'；原有赋值次序映射 '+v.assignments.map(r=>r.source_node_id+' → '+r.new_node_id).join('、'):'')));
 for(const v of a.external_bindings)e.append(stCard('外部补线 '+v.source_port_id+' → '+(v.destination_value.op==='ref'?v.destination_value.id:JSON.stringify(v.destination_value.value)),'原类型 '+stType(v.source_type)+' / 目标类型 '+stType(v.destination_type)));
 for(const v of a.static_targets)e.append(cross?stCard('明确跨项目函数映射 '+v.source_definition_id+' → '+v.destination_definition_id,'真实调用 '+v.calls.map(r=>r.source_node_id+' → '+r.new_node_id+' ['+r.source_ordered_port_ids.join('、')+' → '+r.destination_ordered_port_ids.join('、')+']').join('；')):stCard('仍使用原共享函数 '+v.definition_id,'真实调用 '+v.calls.map(r=>r.source_node_id+' → '+r.new_node_id+' ['+r.ordered_port_ids.join('、')+']').join('；')));
 for(const k of ['node_mapping','allocated_node_ids','shifted_node_ids','external_bindings','local_bindings','static_targets'])if(a[k+'_omitted'])e.append(element('p',k+' 共 '+a[k+'_count']+'，未展示 '+a[k+'_omitted']+'，完整SHA '+a[k+'_sha256']));
 gcStatus('已实际通过静态检查；源图和原批准未被复制成新权限，原业务案例尚未执行，未提交。');
}

let crossState={key:null,origin:null,nav:null,definition:null,nodes:null,block:null,node:null,serial:0,staticFields:[]};
function crossReset(s){
 const key=JSON.stringify(s.program);if(crossState.key!==key){crossState={key,origin:null,nav:null,definition:null,nodes:null,block:null,node:null,serial:crossState.serial+1,staticFields:[]};$('st-cross-rows').replaceChildren();$('st-cross-static-mappings').replaceChildren();text('st-cross-status','');}
 show('st-cross-source-panel',!!s.project_clipboard_view&&!!s.clipboard_preview);
 if(s.project_clipboard_view){stOptions('st-cross-origin',[['','明确选择已连接来源'],...(s.project_clipboard_origins||[]).map(o=>[o.origin_id,o.label+' · rev '+o.program.revision])]);$('st-cross-origin').value='';}
}
async function crossNavigation(offset=0){
 const id=$('st-cross-origin').value,origin=ui.session.project_clipboard_origins.find(o=>o.origin_id===id);if(!origin)throw Error('选择已由本机明确提供的只读来源');
 const serial=++crossState.serial,x=await stRequest('cross-source-navigation',{origin_id:id,offset});if(serial!==crossState.serial)return;
 crossState.origin=origin;crossState.nav=x;crossState.definition=null;crossState.block=null;crossState.node=null;
 text('st-cross-origin-info',origin.label+' · Store '+origin.program.store_id+' · 历史 rev '+origin.program.revision+' · '+origin.program.snapshot_sha256);
 stOptions('st-cross-definition',x.rows.map(r=>[r.id,r.id]));$('st-cross-def-next').disabled=x.next_offset===null;
 $('st-cross-rows').replaceChildren();$('st-cross-copy').disabled=true;text('st-cross-status','选择实际来源定义。');
}
async function crossNodes(cursor){
 if(!crossState.origin)return;const f=cursor===0?$('st-cross-definition').value:crossState.definition,serial=++crossState.serial;
 const x=await stRequest('cross-source-nodes',{origin_id:crossState.origin.origin_id,definition_id:f,cursor});if(serial!==crossState.serial)return;
 crossState.definition=f;crossState.nodes=x;crossState.block=null;crossState.node=null;
 stOptions('st-cross-node',x.nodes.map(n=>[n.node_id,n.node_id+' · '+n.kind+' · '+n.path.join('/') ]));$('st-cross-node-next').disabled=x.next_cursor===null;$('st-cross-rows').replaceChildren();$('st-cross-copy').disabled=true;
}
async function crossNode(){
 if(!crossState.nodes)return;const n=crossState.nodes.nodes.find(v=>v.node_id===$('st-cross-node').value);if(!n)throw Error('选择真实来源节点');
 crossState.node=n;crossState.block=null;const e=$('st-cross-rows');e.replaceChildren();
 if(n.kind==='block'){
  const serial=++crossState.serial,b=await stRequest('cross-source-block',{origin_id:crossState.origin.origin_id,block_id:n.node_id});if(serial!==crossState.serial)return;
  crossState.block=b;for(const r of b.statements)e.append(stCard((r.index+1)+' · '+r.op+' · '+r.statement_id,r.statement_sha256));
  const opts=[['','明确选择'],...b.statements.map((r,i)=>[String(i),(i+1)+' · '+r.op+' · '+r.statement_id])];stOptions('st-cross-first',opts);stOptions('st-cross-last',opts);$('st-cross-first').value='';$('st-cross-last').value='';$('st-cross-copy').disabled=false;
 }else if(n.kind==='expr'){
  e.append(stCard('真实来源表达式 '+n.node_id,n.path.join('/')+'；复制为新局部绑定。'));$('st-cross-copy').disabled=false;
 }else{e.append(stCard('此界面选择有序块或表达式',n.node_id));$('st-cross-copy').disabled=true;}
}
async function gcCopyCross(){
 if(!ui.session.clipboard_preview||!crossState.origin||!crossState.node)return;
 const serial=++crossState.serial,p=ui.pin,n=crossState.node,b=crossState.block;let selection;
 if(n.kind==='expr')selection={kind:'expression',node_id:n.node_id};
 else{const f=$('st-cross-first').value,l=$('st-cross-last').value;if(!b||f===''||l===''||Number(f)>Number(l))throw Error('明确选取来源连续语句');selection={kind:'statements',block_id:b.block_id,first_statement_id:b.statements[Number(f)].statement_id,last_statement_id:b.statements[Number(l)].statement_id};}
 const q=await stRequest('cross-copy',{origin_id:crossState.origin.origin_id,selection});if(serial!==crossState.serial||JSON.stringify(ui.pin)!==JSON.stringify(p))return;
 gcRenderTemplate({...q,cross:true});text('st-cross-status','实际复制已接受历史来源，不修改来源；选择当前目标块并补线。');
}
function crossMapUI(t){
 const e=$('st-cross-static-mappings');e.replaceChildren();crossState.staticFields=[];
 for(const v of t.static_targets){
  const card=stCard('源共享函数 '+v.definition_id,'必须明确连接当前项目已有公开DefID和每个真实PortID；不按相同标签自动匹配。');
  const select=element('select'),empty=element('option','请选择目标原定义');empty.value='';select.append(empty);
  for(const r of ui.session.standard_navigation.rows){const o=element('option',r.id);o.value=r.id;select.append(o);}
  const exact=element('input');exact.placeholder='或准确目标DefID（非文件路径）';
  const load=element('button','读取实际目标端口'),ports=element('div');card.append(select,exact,load,ports);e.append(card);
  const f={source:v,select,exact,ports,loaded:null,fields:[],load};crossState.staticFields.push(f);
  for(const q of [select,exact])q.addEventListener('change',()=>{f.loaded=null;f.fields=[];ports.replaceChildren();graphclip.draft=null});
  load.addEventListener('click',()=>stAction(async()=>{
   const id=exact.value||select.value;if(!id)throw Error('明确目标实际DefID');const d=await stRequest('cross-target-definition',{definition_id:id});if((exact.value||select.value)!==id)return;
   f.loaded=d;f.fields=[];ports.replaceChildren();ports.append(stCard(d.definition_id,'真实目标输入端口；具体类型及导出由原核心校验。'));
   for(const [source,port]of Object.entries(v.ports)){
    const row=stCard(source+' · '+port.name,stType(port.type)),q=element('select'),o=element('option','明确映射目标PortID');o.value='';q.append(o);
    for(const p of d.ports){const op=element('option',p.port_identity+' · '+p.name+' · '+stType(p.type));op.value=p.port_identity;q.append(op);}
    row.append(q);ports.append(row);f.fields.push({source,q});
   }
  }));
 }
}
function crossMappingPacket(){return crossState.staticFields.map(f=>({source_definition_id:f.source.definition_id,destination_definition_id:f.loaded?.definition_id||'',ports:f.fields.map(z=>({source_port_id:z.source,destination_port_id:z.q.value}))}));}
function crossKeys(e){
 if(e.defaultPrevented||!ui.session?.project_clipboard_view||!ui.session?.clipboard_preview||!(e.ctrlKey||e.metaKey)||e.shiftKey||e.altKey||e.repeat||gcIsTextFocus(e))return;
 const selection=document.getSelection?.();if(selection&&!selection.isCollapsed&&String(selection).length)return;
 const panel=$('st-cross-source-panel');if(e.target!==panel&&!panel.contains?.(e.target))return;
 if(String(e.key).toLowerCase()==='c'&&crossState.node&&!$('st-cross-copy').disabled){e.preventDefault();stAction(gcCopyCross);}
}


let sl=null;
function slReset(){sl=null;show('st-signature-lifecycle',false);show('st-signature-delete-preview',false);$('st-signature-delete-cards').replaceChildren();$('st-signature-history-cards').replaceChildren();text('st-signature-delete-result','');}
function slDefinition(d){if(!ui.session.signature_lifecycle)return;show('st-signature-lifecycle',true);text('st-signature-scope-note','显示顺序不改变旧参数求值顺序。增加新参数可选择展示位置；'+(ui.session.graph_move_view?'现有参数可在上方显示排列编辑。':'已存在端口任意重排尚不支持。')+' 删除涉及计算或异常的参数会被拒绝。');show('st-signature-delete-controls',!!ui.session.signature_lifecycle_preview);stOptions('st-signature-delete-port',[['','明确选择参数'],...d.ports.map(v=>[v.port_identity,v.name+' · '+v.port_identity+' · '+stType(v.type)])]);}
async function slDraft(){const f=st.definition,p=ui.pin,g=st.generation,id=$('st-signature-delete-port').value;if(!f||!id)throw Error('先明确选择参数');sl=null;show('st-signature-delete-preview',false);$('st-signature-delete-cards').replaceChildren();const x=await stRequest('signature-delete-draft',{design:{definition_id:f.definition_id,expected_definition_sha:f.definition_sha256,port_id:id}});if(!stSame(p,g)||st.definition!==f)return;sl=x;const e=$('st-signature-delete-cards');for(const z of x.draft.sites){const c=stCard(z.owner+' · '+z.call_node_id,'原求值 '+z.old_ordered_port_ids.join(' → ')+'；删除 '+z.argument_node_id+'；保持 '+z.surviving_ordered_port_ids.join(' → '),()=>stAction(()=>stOpen(z.owner)));const k=element('input','');k.type='checkbox';k.dataset.slRemoval=z.call_node_id;c.append(k,element('span','明确同意移除此已证明安全的参数读取'));e.append(c);}for(const z of x.draft.body_references){const c=stCard('函数体原引用 '+z.node_id,z.path.join('/'));const i=element('input','');i.dataset.slReplacement=z.node_id;i.placeholder='明确标量或 $port:ID';c.append(i);e.append(c);}show('st-signature-delete-preview',true);text('st-signature-delete-result','真实 '+x.draft.sites.length+' 个调用；'+x.draft.body_references.length+' 个函数体引用；逐个确认或补值。');}
async function slPreview(){if(!sl)return;const x=sl,p=ui.pin,g=st.generation,e=$('st-signature-delete-cards');if($('st-signature-delete-port').value!==x.draft.design.port_id)throw Error('参数已变化，需重新读取草案');const removals=x.draft.sites.filter(z=>e.querySelector('[data-sl-removal="'+z.call_node_id+'"]').checked).map(z=>({call_node_id:z.call_node_id,old_node_sha:z.old_node_sha,argument_node_id:z.argument_node_id,old_argument_sha:z.old_argument_sha}));const body_replacements=x.draft.body_references.map(z=>({node_id:z.node_id,old_node_sha:z.old_node_sha,value_text:e.querySelector('[data-sl-replacement="'+z.node_id+'"]').value}));const v=await stRequest('signature-delete-preview',{design:x.draft.design,draft_sha256:x.draft_sha256,removals,body_replacements});if(stSame(p,g)&&sl===x){gcommitOffer(v);text('st-signature-delete-result','真实静态检查通过。未执行旧业务、未提交。候选 rev '+v.candidate_revision+'，旧保留参数求值顺序不变='+v.change.audit.surviving_eval_order_preserved);}}
async function slHistory(){const p=ui.pin,g=st.generation,x=await stRequest('signature-retirement-history');if(!stSame(p,g))return;$('st-signature-history-cards').replaceChildren(...Object.values(x.history.items).map(z=>stCard(z.definition_id+' · '+z.port_id+' · '+z.old_display_name,'原接受 rev '+z.retired_revision+'；原调用 '+z.sites.length+'；退役节点 '+z.retired_node_ids.length)));}
let cgSerial=0;
function cgReset(s){cgSerial++;show('connection-goal-panel',!!s.connection_goal_tasks?.length);stOptions('connection-goal-task',(s.connection_goal_tasks||[]).map(t=>[t.id,t.label+' · '+t.node_id]));$('connection-goal-cards').replaceChildren();$('connection-goal-diagrams').replaceChildren();text('connection-goal-status','');}
async function cgRun(evaluate){const p=ui.pin,id=$('connection-goal-task').value,serial=++cgSerial;if(!id&&id!=='0')return;const box=$('connection-goal-cards'),fig=$('connection-goal-diagrams');box.replaceChildren();fig.replaceChildren();text('connection-goal-status',evaluate?'正在实际验证批准的目标条件和所有明确候选…':'读取本机固定原依据…');const x=await stRequest(evaluate?'connection-goal-evaluate':'connection-goal-info',{task_id:id});if(serial!==cgSerial||JSON.stringify(p)!==JSON.stringify(ui.pin)||id!==$('connection-goal-task').value)return;
 if(!evaluate){box.append(stCard(x.label,'真实连接节点 '+x.node_id+'；许可候选 '+[...x.candidate_binding_ids,...x.candidate_port_ids].join(', ')));for(const c of x.cases)box.append(stCard(c.id,'独立批准 rev '+c.revision+' · '+c.approved_sha256));text('connection-goal-status',x.scope);return;}
 text('connection-goal-status',x.proposal?'有限候选唯一通过：'+x.proposal.choice.id+'，原业务 '+x.proposal.original_gate_cases+' 项真通过；尚未提交。':'UNKNOWN：没有足够证据选唯一目标连接，未提交。');box.append(stCard('实际冲突 '+x.baseline_conflicts,'原批准 '+x.approved_policy_sha256));for(const c of x.candidates)box.append(stCard(c.id+' · '+c.status,c.error_code||c.case_statuses.join(', ')));if(x.proposal)box.append(stCard('明确替换 '+x.proposal.edit.node_id+' → '+x.proposal.choice.value.id,'独立实际匹配 '+x.proposal.anchored_matches+' 条；候选SHA '+x.proposal.candidate_source_sha256));
 function image(title,r){if(!/^\/connection-goal-svg\/[a-f0-9]{48}$/.test(r.url))throw Error('实际图形地址无效');const z=element('figure','');const img=element('img','');img.setAttribute('src',r.url);img.setAttribute('alt',title+' SHA '+r.sha256);img.setAttribute('loading','lazy');z.append(element('figcaption',title+' · '+r.sha256.slice(0,16)),img);return z;}
 for(const g of x.goals){const r=element('section','');r.append(element('h4',g.goal_id+'：'+g.status+'，'+g.actual_steps+' 步'),image('独立批准目标（不是执行事实）',g.diagram.target),image('实际与目标对照',g.diagram.comparison));if(g.candidate)r.append(image('有限候选真实对照（未提交）',g.candidate.diagram.comparison));fig.append(r);}}
let gm={source:null,owner:null,block:null,order:[],draft:null};
function gmReset(){gm={source:null,owner:null,block:null,order:[],draft:null};gmHide();}
function gmHideBlock(){gm.block=null;gm.draft=null;show('gm-move',false);show('gm-preview',false);$('gm-move-cards').replaceChildren();text('gm-result','');}
function gmHide(){gmHideBlock();show('gm-display',false);$('gm-history-cards').replaceChildren();text('gm-order-result','');}
function gmDefinition(d){if(!ui.session.graph_move_view)return;if(gm.owner!==d.definition_id){gm.source=null;gm.owner=d.definition_id;}gm.order=d.ports.map(z=>z.port_identity);gmOrder();show('gm-display',true);show('gm-order-preview',!!ui.session.graph_move_preview);}
function gmOrder(){const e=$('gm-order-cards');e.replaceChildren();for(const [i,id]of gm.order.entries()){const v=st.definition.ports.find(z=>z.port_identity===id),c=stCard((i+1)+' · '+v.name+' · '+id,'真实身份不变 · '+stType(v.type));if(ui.session.graph_move_preview){if(i)c.append(button('向上',()=>gmSwap(i,i-1)));if(i<gm.order.length-1)c.append(button('向下',()=>gmSwap(i,i+1)));}e.append(c);}}
function gmSwap(i,j){gcommitReset();[gm.order[i],gm.order[j]]=[gm.order[j],gm.order[i]];gmOrder();text('gm-order-result','显示草案已变；实际ABI与调用求值顺序须保持，尚未检查。');}
async function gmOrderPreview(){const f=st.definition,p=ui.pin,g=st.generation,order=[...gm.order];if(!f||!ui.session.graph_move_preview)return;const x=await stRequest('display-order-preview',{definition_id:f.definition_id,expected_definition_sha:f.definition_sha256,port_display_order:order});if(stSame(p,g)&&JSON.stringify(order)===JSON.stringify(gm.order)){gcommitOffer(x);text('gm-order-result','原编译器证实机器wire及checked IR、所有稳定节点、原调用求值顺序不变。仅显示顺序 '+x.change.old_display_order.join(' → ')+' 改为 '+x.change.new_display_order.join(' → ')+'；旧业务尚未运行，未提交。');}}
function gmBlock(b){if(!ui.session.graph_move_preview)return;gm.block=b;gm.draft=null;show('gm-move',true);show('gm-preview',false);const opts=b.statements.map(z=>[z.statement_id,z.statement_id+' · '+z.op]);for(const id of ['gm-first','gm-last'])stOptions(id,[['','明确选择'],...opts]);stOptions('gm-gap',[['','明确选择'],...Array.from({length:b.statements.length+1},(_,i)=>[String(i),(b.statements[i-1]?.statement_id||'块开始')+' → '+(b.statements[i]?.statement_id||'块末尾')])]);gmSourceLabel();}
function gmSourceLabel(){text('gm-source',gm.source?'已标记同一函数原块 '+gm.source.source_block_id+'，'+gm.source.first_statement_id+' 至 '+gm.source.last_statement_id+'，尚未移动。':'未标记移动来源。');}
function gmMark(){const b=gm.block;if(!b)return;const a=$('gm-first').value,z=$('gm-last').value,ids=b.statements.map(v=>v.statement_id);if(!ids.includes(a)||!ids.includes(z)||ids.indexOf(a)>ids.indexOf(z))throw Error('明确完整连续语句范围');gm.source={source_block_id:b.block_id,source_block_sha:b.block_sha256,first_statement_id:a,last_statement_id:z};gm.draft=null;show('gm-preview',false);gmSourceLabel();}
function gmDesign(){const b=gm.block,s=gm.source,i=$('gm-gap').value;if(!b||!s||i==='')throw Error('先明确原语句和目标间隙');const j=Number(i);return {...s,destination_block_id:b.block_id,destination_block_sha:b.block_sha256,previous_statement_id:b.statements[j-1]?.statement_id||null,next_statement_id:b.statements[j]?.statement_id||null};}
async function gmDraft(){gm.draft=null;show('gm-preview',false);const design=gmDesign(),p=ui.pin,g=st.generation,x=await stRequest('graph-move-draft',{design});if(!stSame(p,g)||JSON.stringify(gmDesign())!==JSON.stringify(design))return;gm.draft={design,x};const a=x.draft,e=$('gm-move-cards');e.replaceChildren();e.append(stCard('实际将移动 '+a.moved_node_ids.length+' 个原身份','新增0、退休0；词法绑定和控制目标原样。 '+a.lexical_fact_count+' 项词法事实'));for(const z of a.changed_paths)e.append(stCard(z.node_id,z.old_path.join('/')+' → '+z.new_path.join('/')));text('gm-result','这是移动而非复制；真实业务行为仍待原门禁。');show('gm-preview',true);}
async function gmPreview(){if(!gm.draft)return;const x=gm.draft,design=gmDesign(),p=ui.pin,g=st.generation;if(JSON.stringify(design)!==JSON.stringify(x.design))throw Error('目标已变，重新读取移动计划');const v=await stRequest('graph-move-preview',{design,draft_sha256:x.x.draft_sha256});if(stSame(p,g)&&gm.draft===x){gcommitOffer(v);text('gm-result','原编译器静态检查通过，移动 '+v.change.moved_node_ids.length+' 个原身份，新增0/退休0；实际业务尚未运行，未提交。');}}
async function gmHistory(){const p=ui.pin,g=st.generation,x=await stRequest('graph-edit-history');if(!stSame(p,g))return;$('gm-history-cards').replaceChildren(...x.history.items.map(z=>stCard('原接受 rev '+z.revision+' · '+z.action.operation,z.action.operation==='move_statement_range'?'原身份 '+z.action.moved_node_ids.join(', ')+'；'+z.action.source_block_id+' → '+z.action.destination_block_id:z.action.old_display_order.join(' → ')+' / '+z.action.new_display_order.join(' → '))));}
let reproposalItems=[];
function reproposalReset(s){
 const m=s.graph_reproposal;reproposalItems=m?.enabled?m.items:[];
 show('graph-reproposal-panel',reproposalItems.length>0);text('graph-reproposal-details','');
 stOptions('graph-reproposal-select',[['','明确选择原请求'],...reproposalItems.map(x=>[x.id,(x.origin==='this_volatile_session'?'本会话上次检查 · ':'本机固定 · ')+'原 rev '+x.base_revision+' · '+(x.node_id||x.block_id)+' · '+x.operation+' · '+(x.mode==='exact_current'?'当前确切请求':x.mode==='adjacent_reproposal'?'需重新检查':'版本不支持')])]);
 $('graph-reproposal-preview').disabled=true;
 text('graph-reproposal-status','本机固定或本会话上一次明确检查的请求；当前版本改变后，须重新读取新Pin并明确选择。不会自动重绑、提交或改变批准。');
}
function reproposalSelect(){
 const q=reproposalItems.find(x=>x.id===$('graph-reproposal-select').value);
 $('graph-reproposal-preview').disabled=!q||q.mode==='unsupported';
 text('graph-reproposal-details',q?'原版本 '+q.base_revision+' · '+(q.node_id||q.block_id)+'\n'+(q.block_id?'原邻接 '+(q.previous_statement_id||'块开始')+' → '+(q.next_statement_id||'块末尾')+'\n':'')+'原精确请求 SHA '+q.request_sha256:'');
}
async function reproposalPreview(){
 const q=reproposalItems.find(x=>x.id===$('graph-reproposal-select').value),p=ui.pin;
 if(!q||q.mode==='unsupported')return;
 gcommitReset();
 text('graph-reproposal-status','正在实际检查原明确请求，尚未通过业务门禁。');
 let x;
 try{x=await stRequest('graph-reproposal-preview',{catalog_id:q.id});}
 catch(e){text('graph-reproposal-status','原请求不可直接重提案：'+String(e.message||e)+'；请重新检查原目标、节点、范围或当前索引。没有提交。');throw e;}
 if(JSON.stringify(p)!==JSON.stringify(ui.pin)||$('graph-reproposal-select').value!==q.id)return;
 text('graph-reproposal-status','原 rev '+x.base_revision+' → 当前 rev '+x.program.revision+'；所选稳定 owner '+x.owner+' 已重新检查。业务门禁尚未运行，请复核后再明确确认。');
 text('graph-reproposal-details','实际候选 SHA '+x.candidate_source_sha256+'\n原独立批准 '+x.approved_spec_sha256+'\n明确原请求（只读）:\n'+JSON.stringify(x.exact_request,null,2)+'\n其他变化定义：'+x.changed_definitions.join(', '));
 gcommitOffer(x);
}
document.getElementById('graph-reproposal-select').addEventListener('change',reproposalSelect);
let gcommit=null;
function gcommitReset(){gcommit=null;show('graph-commit-panel',false);show('graph-commit-confirm',false);text('graph-commit-review-text','');}
function gcommitOffer(x){if(!ui.session.graph_commit_enabled||!x.commit_available||!x.commit_ticket)return;gcommit={program:ui.pin,ticket:x.commit_ticket,request_sha256:x.commit_request_sha256,source_sha256:x.candidate_source_sha256,revision:x.candidate_revision,review:null};text('graph-commit-review-text','原静态候选 rev '+x.candidate_revision+'；SHA '+x.candidate_source_sha256+'。原业务尚未运行。先复核，再明确确认。');show('graph-commit-panel',true);show('graph-commit-review',true);show('graph-commit-confirm',false);$('graph-commit-panel').scrollIntoView?.({block:'nearest'});}
async function gcommitReview(){const x=gcommit;if(!x)return;const v=await stRequest('graph-review-commit',{commit_ticket:x.ticket});if(gcommit!==x||JSON.stringify(ui.pin)!==JSON.stringify(x.program))return;if(v.request_sha256!==x.request_sha256||v.candidate_source_sha256!==x.source_sha256)throw Error('真实复核候选变化');x.review=v.review_ticket;text('graph-commit-review-text','已复核同一原候选 '+v.operation+' · rev '+v.candidate_revision+' · SHA '+v.candidate_source_sha256+'。原独立批准 '+v.approved_spec_sha256+' 不变；确认后才运行原业务门禁，任何失败不更新。');show('graph-commit-review',false);show('graph-commit-confirm',true);}
async function gcommitConfirm(){const x=gcommit;if(!x||!x.review)return;const ticket=x.review;gcommitReset();let v;try{v=await stRequest('graph-confirm-commit',{review_ticket:ticket,decision:'commit_exact_preview'});}catch(e){stStatus('小提交被拒或未确认，请检查原接受版本：'+String(e.message||e));throw e;}const note='实际已接受本机 rev '+v.program.revision+'；原独立业务 '+v.gate_case_count+' 项全部实际通过，未改变批准。'+(v.welcome_exact_pin_saved===false?' 原已接受但首页精确版本尚未保存。请回首页接收原回执重试保存，不要重复提交。':v.welcome_exact_pin_saved===true?' 已另存首页精确版本，请回首页明确接收。':'');text('graph-commit-receipt',note);show('graph-commit-receipt',true);try{await refresh();}catch(e){stStatus(note+' 页面刷新失败，请重新打开。');}}
for(const e of ['change','input'])document.getElementById('standard-panel').addEventListener(e,()=>{if(gcommit)gcommitReset();});
// Affected roots use actual V97/V98 CLI, not an independent browser evaluator.
let affectedGoalMeta=null,affectedGoalSelects=[];
function affectedGoalReset(s){
 affectedGoalMeta=s.affected_goal_targets?.enabled?s.affected_goal_targets:null;affectedGoalSelects=[];
 show('affected-goal-panel',!!affectedGoalMeta);$('affected-goal-roots').replaceChildren();$('affected-goal-choices').replaceChildren();$('affected-goal-results').replaceChildren();$('affected-goal-review').disabled=true;$('affected-goal-repair').checked=false;show('affected-goal-repair-box',!!affectedGoalMeta?.repair_family);text('affected-goal-family',affectedGoalMeta?.repair_family?'明确原常量 '+affectedGoalMeta.repair_family.node_id+'；候选 '+affectedGoalMeta.repair_family.values.join(' / ')+'，不自动猜。':'');if(!affectedGoalMeta)return;
 text('affected-goal-status','已接受 rev '+affectedGoalMeta.base_revision+' → '+affectedGoalMeta.current_revision+'；先定位受影响入口，再选择各自独立目标。'+(s.cache_session?' 原权威首次核验 '+s.cache_session.original_authority_validation_ms+'ms；后续固定Pin局部认证读取，任何变化拒绝。':''));
}
function affectedGoalSame(p){return JSON.stringify(p)===JSON.stringify(ui.pin);}
async function affectedGoalJump(f,id){await stOpen(f);if(st.definition?.definition_id!==f)throw Error('共享定义已变化');const sel=$('st-node-select');const opt=element('option','准确 NodeID · '+id);opt.value=id;sel.append(opt);sel.value=id;await stNode();}
async function affectedGoalImpact(){if(!affectedGoalMeta)return;const p=ui.pin;$('affected-goal-impact').disabled=true;$('affected-goal-review').disabled=true;
 try{const x=await stRequest('affected-goal-impact');if(!affectedGoalSame(p))return;const cards=$('affected-goal-roots'),choices=$('affected-goal-choices');cards.replaceChildren();choices.replaceChildren();$('affected-goal-results').replaceChildren();affectedGoalSelects=[];
 for(const r of x.roots){const c=stCard(r.root_definition_id,r.risk,()=>stAction(()=>stOpen(r.root_definition_id)));for(const z of r.changed_definition_routes){const a=z.after,b=z.before;c.append(element('div','变化定义 '+z.changed_definition_id+' · '+b.status+' → '+a.status));for(const edge of a.path.length?a.path:b.path)c.append(button(edge.caller+' → '+edge.callee+' · '+edge.reference_node_id,()=>stAction(()=>affectedGoalJump(edge.caller,edge.reference_node_id))));}cards.append(c);
 const m=affectedGoalMeta.roots.find(v=>v.root===r.root_definition_id);if(!m)throw Error('入口已变化');const label=element('label',r.root_definition_id+' · 独立目标');const sel=element('select','');sel.dataset.affectedRoot=r.root_definition_id;for(const [v,n]of [['','不选择（受影响入口没有目标即 UNKNOWN）'],...m.targets.map(t=>[t.id,t.label+' · 已批准 rev '+t.approved_revision])]){const o=element('option',n);o.value=v;sel.append(o);}sel.value='';if(r.risk==='NO_EXPLICIT_STATIC_PATH_SAME_CHECKED_ROOT_IR'){sel.disabled=true;label.append(element('span','未重验，不等于目标通过。'));}else{affectedGoalSelects.push(sel);sel.addEventListener('change',()=>{$('affected-goal-review').disabled=!affectedGoalSelects.some(q=>q.value);});}label.append(sel);choices.append(label);}
 text('affected-goal-status','已定位 '+x.changed_definition_ids.length+' 个变化定义；原认证记录 '+x.metrics.authenticated_records+'，静态影响查询读取源码 '+x.metrics.source_bytes_read+' 字节。不是运行结果。');
 }finally{$('affected-goal-impact').disabled=false;}
}
async function affectedGoalReview(){if(!affectedGoalMeta)return;const p=ui.pin,ids=affectedGoalSelects.map(s=>s.value).filter(Boolean);if(!ids.length)throw Error('选择至少一个原独立批准目标');$('affected-goal-review').disabled=true;$('affected-goal-impact').disabled=true;text('affected-goal-status','正在复测被选入口的真实源/独立IR；候选只在隔离原Gate中验证。');
 try{const x=await stRequest('affected-goal-review',{selected_targets:ids,repair:$('affected-goal-repair').checked});if(!affectedGoalSame(p))return;const e=$('affected-goal-results');e.replaceChildren();
 for(const [f,r]of Object.entries(x.roots)){const c=stCard(f+' · '+r.status,r.reason||'独立目标 '+r.cases.length+' 个具体已批准输入',()=>stAction(()=>stOpen(f)));for(const v of r.cases){c.append(element('div',v.case+' · '+v.status+(v.reason?' · '+v.reason:'')));for(const o of v.observations||[])c.append(button(o.node_id+' · '+o.status+' · 期望 '+JSON.stringify(o.expected.map(z=>z.value))+' / 实际 '+JSON.stringify(o.actual.map(z=>z.condition)),()=>stAction(()=>affectedGoalJump(o.selector.def_id,o.node_id))));}e.append(c);}
 for(const c of x.candidates)e.append(stCard('明确候选 '+c.literal+' · '+c.status,'原Gate '+(c.all_original_gate_cases??'未知')+' 项 · '+Object.entries(c.goal_statuses).map(([f,v])=>f+' '+v).join(' / ')));
 e.append(element('p',x.repair_status==='UNIQUE_EXPLICIT_DRAFT'?'唯一明确修复草案：'+x.proposal_literal+'。未发布。':'未产生唯一明确草案；未知不表示通过。'));text('affected-goal-status','实际重新观察 '+x.actual_reobserved_roots.length+' 个入口；原已接受Gate '+x.original_gate_cases+' 项；原批准不变，不发布。');
 }finally{$('affected-goal-review').disabled=!affectedGoalSelects.some(q=>q.value);$('affected-goal-impact').disabled=false;}
}
document.getElementById('affected-goal-impact').addEventListener('click',()=>stAction(affectedGoalImpact));document.getElementById('affected-goal-review').addEventListener('click',()=>stAction(affectedGoalReview));
let graphGoalTasks=[];
function graphGoalReset(s){graphGoalTasks=s.graph_goal_targets||[];show('graph-goal-panel',graphGoalTasks.length>0);stOptions('graph-goal-target',graphGoalTasks.map(t=>[t.id,t.label+' · 已批准 '+t.approved_revision]));$('graph-goal-target').value=graphGoalTasks[0]?.id||'';graphGoalPick();}
function graphGoalPick(){const t=graphGoalTasks.find(x=>x.id===$('graph-goal-target').value);stOptions('graph-goal-input',(t?.cases||[]).map(x=>[x.id,x.label]));$('graph-goal-input').value=t?.cases[0]?.id||'';$('graph-goal-coverage').disabled=!t?.coverage;show('graph-goal-repair-box',!!t?.repair_preview);text('graph-goal-status',t?'原作者程序rev '+t.origin_revision+'；当前rev '+ui.pin.revision+'；独立批准不随程序更新。':'未启用独立目标');$('graph-goal-results').replaceChildren();}
async function graphGoalRun(mode){const t=graphGoalTasks.find(x=>x.id===$('graph-goal-target').value),p=ui.pin,f=st.definition?.definition_id;if(!t)throw Error('选择明确独立目标');let req={target_id:t.id};if(mode==='align'){if(!f)throw Error('先展开实际共享定义');req={...req,case_id:$('graph-goal-input').value,definition_id:f};}else if(mode==='repair-preview'){if(!st.node)throw Error('选择实际冲突条件内整数叶');const vals=$('graph-goal-values').value.split(',').map(x=>x.trim());if(!vals.every(x=>/^-?[0-9]+$/.test(x)))throw Error('输入明确整数');const values=vals.map(Number);if(!values.every(Number.isSafeInteger))throw Error('超出浏览器精确整数范围');req={...req,node_id:st.node.node_id,old_node_sha:st.node.node_sha,values};}
 text('graph-goal-status','正在真实核证，原批准不变…');const x=await stRequest('graph-goal-'+mode,req);if(JSON.stringify(ui.pin)!==JSON.stringify(p)||$('graph-goal-target').value!==t.id)return;const e=$('graph-goal-results');e.replaceChildren();text('graph-goal-status',x.status+' · 原批准保持不变');if(mode==='align'){const a=x.alignment;e.append(stCard('独立目标 '+x.status,a.reason||'实际返回 '+JSON.stringify(a.actual_value??a.alignment?.actual_value)));for(const q of (a.observations||a.alignment?.observations||[]).slice(0,32))e.append(stCard(q.channel+' · '+q.status,'期望 '+JSON.stringify(q.expected).slice(0,512)+' ／实际 '+JSON.stringify(q.actual).slice(0,512)));e.append(stCard(x.definition_id,x.flow.scope));if(x.flow.svg_data){const img=element('img','');img.setAttribute('src',x.flow.svg_data);img.setAttribute('alt','真实观察局部路径');e.append(img);}for(const q of x.flow.events)e.append(stCard(q.kind+' · PC '+q.pc,'实际序号 '+q.seq+' · '+q.path+' · '+q.value));}
 else if(mode==='coverage'){const c=x.coverage;e.append(stCard('原用例实际覆盖 '+c.catalog_covered+' · 新覆盖 '+c.newly_observed+' · UNKNOWN '+c.unknown,'已验证原用例 '+c.approved_actual_verified+'/'+c.approved_cases_count));for(const w of x.witnesses||[])e.append(stCard('新见证（未批准） '+w.actual_status,JSON.stringify(w.input)+'；观察不等于业务期望'));}
 else{e.append(stCard(x.proposal?'唯一有限修复草案 '+x.proposal.value:'UNKNOWN：不生成修复',x.scope||x.reason));for(const r of x.candidates||[])e.append(stCard(String(r.value)+' · '+r.status,(r.goal_statuses||[]).join(', ')+' · 原Gate '+(r.original_gate_cases??'未通过')));}
}
document.getElementById('graph-goal-target').addEventListener('change',graphGoalPick);

// Bounded V116 private function clone. No independent executable body or browser authority.
let cloneState=null,cloneChecks=[],cloneDraft=null,cloneSerial=0;
function cloneReset(){cloneSerial++;cloneState=null;cloneChecks=[];cloneDraft=null;show('st-clone-panel',false);show('st-clone-fields',false);for(const id of ['st-clone-source','st-clone-calls','st-clone-plan'])$(id).replaceChildren();$('st-clone-preview').disabled=true;text('st-clone-result','');}
function cloneDefinition(d){show('st-clone-panel',!!ui.session.clone_preview&&!d.role_scoped&&!d.locked_dependency&&d.definition_id!==ui.session.entry);}
function cloneInvalidate(){cloneSerial++;cloneDraft=null;$('st-clone-preview').disabled=true;$('st-clone-plan').replaceChildren();text('st-clone-result','');gcommitReset();}
async function cloneLoad(){cloneInvalidate();const p=ui.pin,g=st.generation,d=st.definition;if(!d||!ui.session.clone_preview)return;
 const x=await stRequest('clone-source',{definition_id:d.definition_id});if(!stSame(p,g)||st.definition!==d)return;cloneState=x;cloneChecks=[];const e=$('st-clone-calls');e.replaceChildren();$('st-clone-source').replaceChildren(stCard('原函数不修改',d.definition_id+' · '+d.definition_sha256));
 text('st-clone-place','目标包：'+x.definition.placement.package+'@'+x.definition.placement.version+'；明确选择原函数或实际自有调用者的模块。');stOptions('st-clone-module',x.target_modules.map((m,i)=>[String(i),m??'包级定义']));$('st-clone-module').value='0';$('st-clone-member').value='';$('st-clone-name').value='';
 for(const c of x.calls){const row=element('label',''),cb=element('input');cb.type='checkbox';cb.checked=false;cb.addEventListener('change',cloneInvalidate);row.append(cb,stCard(c.owner+' · '+c.call_node_id,'原求值顺序 '+c.evaluation_edges.map(v=>v.evaluation_index+': '+v.name+' ['+v.port_identity+'] ← '+v.argument_node_id).join(' → ')));e.append(row);cloneChecks.push([cb,c]);}
 show('st-clone-fields',true);text('st-clone-result','共有 '+x.calls.length+' 个已知直接调用。未勾选者保留原函数。'+(x.unknown_dynamic_or_closure?'动态/闭包引用不推断。':''));
}
document.getElementById('st-clone-module').addEventListener('change',cloneInvalidate);
for(const id of ['st-clone-member','st-clone-name'])document.getElementById(id).addEventListener('input',cloneInvalidate);
async function clonePlan(){cloneInvalidate();const x=cloneState,p=ui.pin,g=st.generation,serial=cloneSerial;if(!x)return;const d=x.definition,z=d.placement;
 const design={source_definition_id:d.definition_id,expected_source_definition_sha:d.definition_sha256,...z,module:x.target_modules[Number($('st-clone-module').value)],member_id:$('st-clone-member').value,display_name:$('st-clone-name').value,selected_calls:cloneChecks.filter(([cb])=>cb.checked).map(([,c])=>({node_id:c.call_node_id,old_node_sha:c.old_node_sha}))};
 const q=await stRequest('clone-draft',{design});if(!stSame(p,g)||serial!==cloneSerial||cloneState!==x)return;cloneDraft=q;const e=$('st-clone-plan');e.replaceChildren(stCard('将创建 '+q.draft.new_definition_id,'完整复制 '+q.draft.source_node_count+' 个节点；原函数和未选调用不变。'));
 for(const m of q.draft.port_mapping)e.append(stCard('新形参身份',m.source_port_id+' → '+m.new_port_id));
 for(const c of q.draft.retargeted_calls)e.append(stCard('仅改连 '+c.owner+' · '+c.node_id,c.ordered_edges.map(v=>v.old_port_id+' → '+v.new_port_id+'；实参 '+v.argument_node_id+' 原顺序 '+v.evaluation_index).join(' / ')));
 for(const c of q.draft.shared_static_calls)e.append(stCard('内部仍引用原共享函数',c.target_definition_id));
 $('st-clone-preview').disabled=false;text('st-clone-result','原复制草案 '+q.draft_sha256+'；未执行业务、未提交。');
}
async function clonePreview(){const q=cloneDraft,p=ui.pin,g=st.generation,serial=cloneSerial;if(!q)return;const x=await stRequest('clone-preview',{design:q.draft.design,draft_sha256:q.draft_sha256});if(!stSame(p,g)||serial!==cloneSerial||cloneDraft!==q)return;gcommitOffer(x);text('st-clone-result','原编译器静态通过，新增 '+x.change.allocated_node_ids.length+' 节点 / '+x.change.allocated_port_ids.length+' 端口；候选 '+x.candidate_source_sha256+'。原业务尚未运行，未提交。');}
// Move is distinct from clone; server's exact original module draft and Gate own authority.
let dmState=null,dmDraft=null,dmSerial=0;
function definitionMoveReset(){dmSerial++;dmState=null;dmDraft=null;show('st-definition-move-panel',false);show('st-definition-move-fields',false);$('st-definition-move-plan').replaceChildren();$('st-definition-move-preview').disabled=true;text('st-definition-move-result','');}
function definitionMoveDefinition(d){show('st-definition-move-panel',!!ui.session.definition_move_preview&&!!d.definition_move_source&&d.definition_move_source.targets.length>0);}
function definitionMoveInvalidate(){dmSerial++;dmDraft=null;$('st-definition-move-plan').replaceChildren();$('st-definition-move-preview').disabled=true;text('st-definition-move-result','');gcommitReset();}
document.getElementById('st-definition-move-target').addEventListener('change',definitionMoveInvalidate);
async function definitionMoveLoad(){definitionMoveInvalidate();const p=ui.pin,g=st.generation,d=st.definition;if(!d)return;
 const x=await stRequest('definition-move-source',{definition_id:d.definition_id});if(!stSame(p,g)||st.definition!==d)return;dmState=x;const m=x.definition.definition_move_source;
 text('st-definition-move-origin','当前原函数 '+d.definition_id+' · 模块 '+m.module+'；没有新增函数。');stOptions('st-definition-move-target',[['','请选择另一个现有模块'],...m.targets.map((t,i)=>[String(i),t.module])]);$('st-definition-move-target').value='';show('st-definition-move-fields',true);
}
async function definitionMovePlan(){definitionMoveInvalidate();const x=dmState,p=ui.pin,g=st.generation,serial=dmSerial;if(!x)return;const d=x.definition,m=d.definition_move_source,k=$('st-definition-move-target').value;if(k==='')throw Error('请明确选择目标模块');const t=m.targets[Number(k)];if(!t)throw Error('原目标不存在');
 const design={definition_id:d.definition_id,expected_definition_sha:d.definition_sha256,source_module:m.module,expected_source_module_sha:m.module_sha256,destination_module:t.module,expected_destination_module_sha:t.module_sha256};
 const q=await stRequest('definition-move-draft',{design});if(!stSame(p,g)||serial!==dmSerial||dmState!==x)return;dmDraft=q;const c=q.draft.change,e=$('st-definition-move-plan');e.replaceChildren(stCard('原函数 '+c.definition_id,c.source_module+' → '+c.destination_module+'；保留 '+c.original_node_ids.length+' 个原节点 / '+c.original_port_ids.length+' 个原端口。'));
 for(const z of c.static_dependencies)e.append(stCard(z.owner+' · '+z.call_node_id,'仍连 '+z.target+'；原求值顺序 '+z.ordered_port_ids.join(' → ')));
 text('st-definition-move-result','原独立 checked IR '+c.independent_checked_ir_sha256+'；未执行、未发布。');$('st-definition-move-preview').disabled=false;
}
async function definitionMovePreview(){const q=dmDraft,p=ui.pin,g=st.generation,serial=dmSerial;if(!q)return;const x=await stRequest('definition-move-preview',{design:q.draft.design,draft_sha256:q.draft_sha256});if(!stSame(p,g)||serial!==dmSerial||dmDraft!==q)return;gcommitOffer(x);text('st-definition-move-result','原静态检查通过：'+x.change.source_module+' → '+x.change.destination_module+'；身份与独立 IR 未变。原业务尚未运行，未提交。');}
const stButtons={'st-lr-in':()=>stRefLoad('incoming'),'st-lr-out':()=>stRefLoad('outgoing'),'st-lr-prev':stRefPrev,'st-lr-next':stRefNext,'st-load-nodes':()=>stNodes(0),'st-definition-move-load':definitionMoveLoad,'st-definition-move-draft':definitionMovePlan,'st-definition-move-preview':definitionMovePreview,'st-clone-load':cloneLoad,'st-clone-draft':clonePlan,'st-clone-preview':clonePreview,'st-lc-copy':lockedClipCopy,'st-lc-target':lockedClipTarget,'st-lc-preview':lockedClipPreview,'st-lc-confirm':lockedClipConfirm,'st-guided-load':guidedLoad,'st-guided-target-open':guidedOpen,'st-guided-preview':guidedPreview,'graph-reproposal-preview':reproposalPreview,'graph-reproposal-refresh':()=>refresh(),'graph-goal-align':()=>graphGoalRun('align'),'graph-goal-coverage':()=>graphGoalRun('coverage'),'graph-goal-repair-preview':()=>graphGoalRun('repair-preview'),'st-graph-leaf-preview':stGraphLeafPreview,'graph-commit-review':gcommitReview,'graph-commit-confirm':gcommitConfirm,'gm-order-preview':gmOrderPreview,'gm-mark':gmMark,'gm-draft':gmDraft,'gm-preview':gmPreview,'gm-history':gmHistory,'connection-goal-info':()=>cgRun(false),'connection-goal-evaluate':()=>cgRun(true),'st-signature-delete-draft':slDraft,'st-signature-delete-preview':slPreview,'st-signature-history':slHistory,'st-cross-open':()=>crossNavigation(0),'st-cross-def-open':()=>crossNodes(0),'st-cross-def-next':()=>crossNavigation(crossState.nav.next_offset),'st-cross-node-open':crossNode,'st-cross-node-next':()=>crossNodes(crossState.nodes.next_cursor),'st-cross-copy':gcCopyCross,'st-clipboard-copy':gcCopy,'st-clipboard-paste':gcPaste,'st-clipboard-preview':gcPreview,'st-dl-history-compare':dlHistoryCompare,'st-dl-history-next':dlHistoryNext,'st-dl-add-param':dlParam,'st-dl-add-draft':dlAddDraft,'st-dl-connect':dlConnect,'st-dl-add-preview':dlAddPreview,'st-dl-delete-draft':dlDeleteDraft,'st-dl-delete-preview':dlDeletePreview,'st-dl-rename-preview':dlRenamePreview,'st-dl-identity':dlIdentity,'st-block-insert-preview':()=>stStatementPreview(true),'st-block-delete-preview':()=>stStatementPreview(false),'st-history-compare':stHistoryCompare,'st-callable-rename-preview':()=>stPreview('callable-rename',stCallablePacket()),'st-callable-rename-commit':()=>stCommit('callable-rename'),'st-port-rename-preview':()=>stPreview('port-rename',stPortPacket()),'st-port-rename-commit':()=>stCommit('port-rename'),'st-prev':()=>stNavigate(Math.max(0,st.nav.offset-48)),'st-next':()=>stNavigate(st.nav.next_offset),'st-open':()=>stOpen($('st-def-select').value),'st-jump':()=>stOpen($('st-def-exact').value),'st-node-next':()=>stNodes(st.nodePage.next_cursor),'st-node-open':stNode,'st-load-refs':stRefs,'st-node-preview':stNodePreview,'st-node-commit':()=>stCommit('node'),'st-sig-recipe-preview':stSigRecipePreview,'st-sig-draft':stSigDraft,'st-sig-preview':()=>stPreview('signature',stSigPacket()),'st-sig-commit':()=>stCommit('signature'),'st-role-open':stRoleOpen,'st-role-draft':stRoleDraft,'st-role-preview':()=>stPreview('role',stRolePacket()),'st-role-commit':()=>stCommit('role'),'st-run-button':stRun};
async function stAction(fn){try{await fn()}catch(e){stStatus(e.message||String(e));}}
for(const [id,fn]of Object.entries(stButtons))document.getElementById(id).addEventListener('click',()=>stAction(fn));
for(const id of ['st-sig-recipe-kind','st-sig-recipe-port','st-sig-recipe-literal'])$(id).addEventListener(id==='st-sig-recipe-literal'?'input':'change',()=>stSigRecipeUpdate());
for(const id of ['st-node-value','st-new-port','st-new-type','st-port-position','st-use-node','st-field-select','st-role-action','st-role-name','st-role-select'])document.getElementById(id).addEventListener('change',()=>{stInvalidate();if(id.startsWith('st-role')||id==='st-field-select'){st.roleDraft=null;show('st-role-preview',false);}else if(id!=='st-node-value'){st.draft=null;stSigClear();show('st-sig-preview',false);}});

document.getElementById('st-node-value').addEventListener('input',stInvalidate);
document.getElementById('st-new-port').addEventListener('input',()=>{stInvalidate();st.draft=null;stSigClear();show('st-sig-preview',false)});
document.getElementById('st-role-name').addEventListener('input',()=>{stInvalidate();st.roleDraft=null;show('st-role-preview',false)});

document.getElementById('st-port-rename-select').addEventListener('change',stInvalidate);
document.getElementById('st-port-rename-name').addEventListener('input',stInvalidate);

document.getElementById('st-callable-port').addEventListener('change',stInvalidate);
document.getElementById('st-callable-name').addEventListener('input',stInvalidate);

for(const id of ['st-dl-member','st-dl-name','st-dl-return'])document.getElementById(id).addEventListener('change',dlAddInvalidate);

for(const id of ['st-dl-body-port','st-dl-rename'])document.getElementById(id).addEventListener('change',dlInvalidatePreview);
for(const id of ['st-dl-body-mode','st-dl-arithmetic-left','st-dl-arithmetic-op','st-dl-arithmetic-right'])document.getElementById(id).addEventListener('change',dlBodyMode);

// Exact structural graph and separately approved / observed layers.
let ofState={structureSerial:0,goalSerial:0,graph:null,offset:0,definition:null,cases:[]};
function ofCurrent(p,serial,layer){return JSON.stringify(p)===JSON.stringify(ui.pin)&&serial===ofState[layer];}
function ofReset(s){
 const structureSerial=ofState.structureSerial+1,goalSerial=ofState.goalSerial+1;ofState={structureSerial,goalSerial,graph:null,offset:0,definition:null,cases:[]};
 show('ordinary-flow-panel',!!s.ordinary_structure_view);
 $('of-edges').disabled=true;$('of-catalog').disabled=!s.ordinary_context_view;
 $('of-case').disabled=true;$('of-observe').disabled=true;stOptions('of-case',[]);
 $('of-rows').replaceChildren();text('of-structure-status','尚未读取结构。');
 text('of-target-status',s.ordinary_context_view?'本机已选择绑定；尚未读取原批准目标。':'未启用独立目标。');
 text('of-target','');text('of-actual-status','尚未运行。');text('of-actual','');
}
async function ofStructure(f,more=false){
 const p=ui.pin,serial=++ofState.structureSerial,old=ofState;
 if(more&&(!old.graph||old.offset===null))return;
 $('of-edges').disabled=true;
 if(!more){old.graph=null;old.offset=0;old.definition=f;$('of-rows').replaceChildren();}
 text('of-structure-status','正在读取原程序结构…');
 try{
 const r=await stRequest('ordinary-structure',{definition_id:old.definition,section:more?'edges':'summary',offset:more?old.offset:0,graph_sha256:more?old.graph:null});
 if(!ofCurrent(p,serial,'structureSerial')||old!==ofState)return;
 const x=r.structure;if(JSON.stringify(r.program)!==JSON.stringify(p)||x.scope.definition_id!==old.definition||(more&&x.graph_sha256!==old.graph))throw Error('原结构身份变化');
 if(!more){old.graph=x.graph_sha256;old.offset=0;}
 else old.offset=x.next_offset;
 const z=x.summary; text('of-structure-status',(old.definition||'全程序')+' · '+z.source_definitions+' 源定义／'+z.checked_definitions+' 已检查定义 · '+z.edges+' 结构连接 · '+old.graph.slice(0,12)+'… · 不代表实际运行');
 for(const row of (x.rows||[])){
   const a=row.stable_callsite,c=row.site;
   const exact=a?.status==='EXACT_STATIC_SOURCE_CALL_ORIGIN';
   $('of-rows').append(stCard(row.from+' → '+row.to,row.kind+' · '+(c?.def_id||'')+' PC '+(c?.pc??'未知')+' · '+(exact?a.node_id+' · '+(a.port_ids||[]).join(', '):'稳定身份未知/不适用')+(c?.path?' · '+c.path:''),exact&&c?.def_id?()=>stAction(()=>stOpen(c.def_id)):null));
 }
 $('of-edges').disabled=old.offset===null;
 }catch(e){if(ofCurrent(p,serial,'structureSerial')&&old===ofState){old.graph=null;old.offset=0;$('of-edges').disabled=true;$('of-rows').replaceChildren();text('of-structure-status','结构读取失败，未确证：'+(e.message||String(e)));}throw e;}
}
function ofPick(){
 const q=ofState.cases.find(x=>x.id===$('of-case').value);
 ++ofState.goalSerial;text('of-target',q?('独立目标案例 '+q.target_case_id+'\n'+JSON.stringify(q.relations,null,2)+'\n期望（精确JSON）:\n'+q.expected_json):'无唯一独立批准输入。');
 text('of-actual-status','尚未运行所选案例。');text('of-actual','');$('of-observe').disabled=!q;
}
async function ofCatalog(){
 const p=ui.pin,serial=++ofState.goalSerial;ofState.cases=[];
 $('of-case').disabled=true;$('of-observe').disabled=true;text('of-target','');text('of-actual','');text('of-actual-status','尚未运行。');
 text('of-target-status','正在核对原独立批准目标…');
 try{
 const x=await stRequest('ordinary-context-catalog');
 if(!ofCurrent(p,serial,'goalSerial'))return;
 if(JSON.stringify(x.program)!==JSON.stringify(p)||x.observed.status!=='NOT_EXECUTED')throw Error('独立目标身份不符');
 ofState.cases=x.target.cases;stOptions('of-case',ofState.cases.map(q=>[q.id,q.id]));$('of-case').disabled=!ofState.cases.length;
 text('of-target-status',x.target.label+' · 独立批准版本 '+x.target.approved_revision+' · 尚未实际观察');ofPick();
 }catch(e){if(ofCurrent(p,serial,'goalSerial')){ofState.cases=[];stOptions('of-case',[]);$('of-case').disabled=true;$('of-observe').disabled=true;text('of-target','');text('of-target-status','独立目标读取失败，未确证：'+(e.message||String(e)));text('of-actual','');text('of-actual-status','尚未运行。');}throw e;}
}
async function ofObserve(){
 const p=ui.pin,id=$('of-case').value,serial=++ofState.goalSerial;
 if(!ofState.cases.some(q=>q.id===id))throw Error('请先选择原独立批准案例');
 $('of-observe').disabled=true;text('of-actual','');text('of-actual-status','正在实际观察原选定案例…');
 try{
   const x=await stRequest('ordinary-context-analyze',{case_id:id});
   if(!ofCurrent(p,serial,'goalSerial')||id!==$('of-case').value)return;
   if(JSON.stringify(x.program)!==JSON.stringify(p)||x.observed.case_id!==id)throw Error('实际观察版本不符');
   const a=x.observed;text('of-actual-status',a.status+' · '+a.alignment_status+(a.complete===true?' · 完整已验证轨迹':' · 未确证完整轨迹')+(a.total!==undefined?' · 关系 '+a.resolved+'/'+a.total:''));
   text('of-actual',(a.relations?JSON.stringify(a.relations,null,2):'UNKNOWN')+(a.channels_json?'\n实际通道/父上下文（精确JSON）:\n'+a.channels_json:'')+(a.result_json?'\n实际返回:\n'+a.result_json:''));
 }catch(e){if(ofCurrent(p,serial,'goalSerial')&&id===$('of-case').value){text('of-actual','');text('of-actual-status','观察失败（UNKNOWN／原CLI拒绝），不证明MATCH：'+(e.message||String(e)));}throw e;}finally{if(ofCurrent(p,serial,'goalSerial')&&id===$('of-case').value)$('of-observe').disabled=false;}
}
for(const [id,f] of Object.entries({'of-overview':()=>ofStructure(null),'of-definition':()=>{if(!st.definition?.definition_id)throw Error('先展开函数');return ofStructure(st.definition.definition_id);},'of-edges':()=>ofStructure(ofState.definition,true),'of-catalog':ofCatalog,'of-observe':ofObserve}))document.getElementById(id).addEventListener('click',()=>stAction(f));
document.getElementById('of-case').addEventListener('change',ofPick);
