"use strict";
// Reuse existing editor UI request/button/feedback helpers; new adapter
// reads common Bind CLI ProgramPin rather than the old V0 database schema.
const $ = id => document.getElementById(id);
const ui = {token:null, pin:null, module:null, fn:null, busy:false, callBack:[], session:null, current:null, preview:null, defs:[], next:null, goalDraft:null, expressionRows:[], semanticRows:[], semanticNext:null, semanticSelected:null,wire:null,wireButtons:[],modulePage:0,functionPage:0,filter:""};
function text(id, value) { $(id).textContent = String(value ?? ""); }
function show(id, value) { $(id).classList.toggle("hidden", !value); }
function button(label, handler, className = "") {
  const b = document.createElement("button");
  b.textContent = label;
  b.className = className;
  b.addEventListener("click", () => action(handler));
  return b;
}
function feedback(message, good = false, detail = null) {
  text("feedback", message); $("feedback").className = good ? "good" : "bad";
  show("counterexample", detail !== null);
  text("counterexample", detail === null ? "" : (typeof detail === "string" ? detail : JSON.stringify(detail, null, 2)));
}
async function api(path, options = {}) {
  const response = await fetch(path, {cache: "no-store", ...options});
  const data = await response.json();
  if (!response.ok) {
    const err = new Error(data.message || String(response.status));
    err.data = data;
    throw err;
  }
  return data;
}
async function action(fn) {
  if (ui.busy) return;
  ui.busy = true;
  try { await fn(); }
  catch (err) { feedback(err.message, false, err.data ?? null); }
  finally { ui.busy = false; }
}
function element(tag,value='',cls='') {const x=document.createElement(tag); x.textContent=String(value);x.className=cls;return x;}
async function post(path,body){return api(path,{method:'POST',headers:{'Content-Type':'application/json','X-Editor-Token':ui.token},body:JSON.stringify(body)});}
function shortId(x){return String(x??'').split('::').pop();}
// Exactly the package/version/module identities returned by the source
// origin query, not qualified-name guessing or a manually maintained map.
const NAV_PAGE=20,MOD_PAGE=12,NAV_CAP=4096;
function moduleId(r){return JSON.stringify([r.origin?.package??null,r.origin?.version??null,r.origin?.module??null]);}
function moduleLabel(k){const [p,v,m]=JSON.parse(k);return p==null?'普通程序':p+'@'+v+(m==null?' / 包根':' / '+m);}
function modules(){const by=new Map();for(const r of ui.defs){const k=moduleId(r);by.set(k,(by.get(k)||0)+1);}return [...by].map(([key,count])=>({key,count}));}
function pageBounds(index,step,count){return Math.max(0,Math.min(index,Math.max(0,Math.ceil(count/step)-1)));}
function renderNavigation(){
 const mods=modules();ui.modulePage=pageBounds(ui.modulePage,MOD_PAGE,mods.length);const target=$('modules');target.replaceChildren();
 for(const row of mods.slice(ui.modulePage*MOD_PAGE,(ui.modulePage+1)*MOD_PAGE)){
  const m=row.key,b=button(moduleLabel(m)+' · '+row.count,()=>selectModule(m));b.dataset.module=m;b.classList.toggle('active',ui.module===m);target.append(b);
 }
 $('module-prev').disabled=ui.modulePage===0;$('module-page-next').disabled=(ui.modulePage+1)*MOD_PAGE>=mods.length;
 text('module-page-label',mods.length?('已读目录 '+(ui.modulePage*MOD_PAGE+1)+'–'+Math.min((ui.modulePage+1)*MOD_PAGE,mods.length)+' / '+mods.length+' 组'):'无模块');
 show('modules-next',ui.next!==null&&ui.defs.length<NAV_CAP);
 text('project-summary',`已读取 ${ui.defs.length} / ${ui.session.navigation.total} 个源对象；${ui.next===null?'完整显式目录':ui.defs.length>=NAV_CAP?'分页读取达页面上限，可精确跳转其余DefID':'只统计已读目录，尚有未显示对象'}。`);
 renderFunctions();
}
function functionRows(){return ui.filter?ui.defs.filter(x=>x.id.includes(ui.filter)):ui.defs.filter(x=>moduleId(x)===ui.module);}
function renderFunctions(){const list=$('functions');list.replaceChildren();const rows=functionRows();ui.functionPage=pageBounds(ui.functionPage,NAV_PAGE,rows.length);
 for(const r of rows.slice(ui.functionPage*NAV_PAGE,(ui.functionPage+1)*NAV_PAGE)){
  const b=button(`${shortId(r.id)}${r.kind==='import'?' · 外部能力':''}${ui.filter?' · '+moduleLabel(moduleId(r)):''}`,()=>selectFunction(r.id));b.title=r.id;b.classList.toggle('active',ui.fn===r.id);b.dataset.definition=r.id;list.append(b);
 }
 $('function-prev').disabled=ui.functionPage===0;$('function-next').disabled=(ui.functionPage+1)*NAV_PAGE>=rows.length;
 text('function-page-label',rows.length?(`${ui.functionPage*NAV_PAGE+1}–${Math.min((ui.functionPage+1)*NAV_PAGE,rows.length)} / ${rows.length} ${ui.filter?'已读目录匹配':'此已读模块'}`):'当前已读目录无匹配；可精确跳转。');
}
async function selectModule(m){ui.module=m;ui.filter='';$('definition-filter').value='';ui.functionPage=0;renderNavigation();}
function focusDefinition(d){const key=moduleId(d);ui.module=key;ui.filter='';$('definition-filter').value='';
 const m=modules().findIndex(x=>x.key===key);if(m>=0)ui.modulePage=Math.floor(m/MOD_PAGE);
 const i=functionRows().findIndex(x=>x.id===d.id);ui.functionPage=i<0?0:Math.floor(i/NAV_PAGE);
}
async function readNextPage(){
 if(ui.next===null||ui.defs.length>=NAV_CAP)return;
 const offset=ui.next,x=await post('/api/navigation',{pin:ui.pin,offset});
 if(x.total!==ui.session.navigation.total||x.next_offset!==null&&x.next_offset<=offset||x.rows.some(r=>ui.defs.some(a=>a.id===r.id)))throw Error('目录分页与已读版本不符，请重新读取。');
 ui.defs.push(...x.rows);ui.next=x.next_offset;
}
async function more(){await readNextPage();renderNavigation();}
async function jumpExact(){const id=$('definition-exact').value;if(!id||id.length>512)throw Error('需要完整稳定 DefID。');if(ui.fn&&ui.fn!==id)ui.callBack.push({id:ui.fn});await selectFunction(id);}
const OBS={observed:'实际观察到',unobserved_in_this_run:'本次未观察',unknown_in_partial_trace:'部分轨迹未知'};
const PRED={proven:'在此范围已推导为必走',impossible:'在此范围不可走',possible:'静态可能',unknown:'静态未知'};
function branchText(item){
 if(!item)return '静态未推导；实际未记录';
 const s=item.static;const t=item.trace;let st=s?(s.abstract_reachable===false?'在此抽象范围未抵达':PRED[s.analysis_status]||s.analysis_status):'结构上可能（未推导）';
 return `${st}；${t?`${OBS[t.actual_status]||t.actual_status} ${t.count} 次`:'实际未记录'}`;
}
// Visual wiring is an ephemeral interaction state, never program storage.
// Every socket is re-read by ProgramPin + DefID + exact locator/node hash.
function readOnlyNav(){return !!ui.session?.navigation_only||!!ui.session?.historical;}
function wireEditable(){return !readOnlyNav()&&genericProfile()&&!!ui.current?.display;}
function resetWire(){
 ui.wire=null;text('wire-status',wireEditable()?'选择一个参数或局部读取，再点目的端口。当前连接保持不变。':'当前源只读或未启用通用连接事务；可沿连接展开定义。');
 $('wire-cancel').disabled=true;
 for(const b of ui.wireButtons||[])b.setAttribute('aria-pressed','false');
}
function armWire(kind,id,anchor=null,control=null){
 if(!wireEditable())return;
 clearPreview();resetWire();
 ui.wire={kind,id,anchor,definition:ui.fn,pin:JSON.stringify(ui.pin)};
 if(control)control.setAttribute('aria-pressed','true');
 $('wire-cancel').disabled=false;
 text('wire-status','已选 '+(kind==='parameter'?'参数 ':'局部读取 ')+id+'。点击目标插口以实际检查；未修改程序。');
 feedback('等待选择连接目的端。',true);
}
async function inspectAnchor(a){
 clearPreview();
 if(!a)throw Error('此位置没有保真的语义定位。');
 const x=await post('/api/position',{pin:ui.pin,definition_id:ui.fn,locator:a.locator,node_sha:a.node_sha});
 const r=x.position;
 if(r.node_sha!==a.node_sha||JSON.stringify(r.relative_path)!==JSON.stringify(a.relative_path)||r.kind!==a.kind)throw Error('语义位置回执不符，重新读取。');
 ui.semanticSelected=r;
 const key=JSON.stringify(r.relative_path);$('semantic-choice').value=key;
 text('semantic-detail',semanticLabel(r)+'\nSHA '+r.node_sha+'\n'+(r.node_json??'完整节点已省略；不得由卡片重建。'));
 renderSelectedSemantic();return r;
}
function sourceSocket(label,kind,id,anchor=null){
 const b=button(label,async()=>{
  if(kind==='local'){
   const p=await inspectAnchor(anchor);
   if(p.local_reference!==id)throw Error('局部绑定对象不符。');
  }
  armWire(kind,id,anchor,b);
 },'port-chip wire-output');
 b.dataset.wireSource=kind;b.dataset.reference=id;
 if(anchor)b.dataset.wirePath=JSON.stringify(anchor.relative_path);
 b.setAttribute('aria-pressed','false');(ui.wireButtons||=[]).push(b);
 return b;
}
function signatureLabel(id,port){
 const fn=ui.defs.find(v=>v.id===id),t=fn?.ports?.find(p=>p.id===port)?.type;
 return t===undefined?'声明类型待展开':JSON.stringify(t);
}
async function wireTo(anchor,port=null){
 const source=ui.wire;
 if(!source){await inspectAnchor(anchor);feedback('已检查此插口；选择一个参数或局部读取即可提出新连接。',true);return;}
 clearPreview();resetWire();
 if(!wireEditable()||source.definition!==ui.fn||source.pin!==JSON.stringify(ui.pin))throw Error('连接选择属于其他定义或修订，请重选。');
 const r=await inspectAnchor(anchor);
 if(r.node_json_omitted)throw Error('完整节点超出读取限制，不能作连接编辑。');
 let req;
 if(port!==null){
  if(r.kind!=='expr'||r.op!=='call'||!r.call_ports?.some(p=>p.id===port))throw Error('不是实际已解析静态调用端口。');
  req={...selectedFields('bind_call_port'),port,value:{op:'ref',id:source.id}};
 }else{
  if(r.kind!=='expr')throw Error('此插口不是实际表达式位置。');
  req={...selectedFields('replace_expr'),value:{op:'ref',id:source.id}};
 }
 await generalPreview(JSON.stringify(req));
 text('wire-status',`候选连接：${source.id} → ${port??'表达式'}。见实际预览、独立规则和类型/作用域诊断。当前图仍是已发布源。`);
}
function renderCallWire(ref,box){
 const canEdit=wireEditable()&&ref.source_op==='call'&&!!ref.target&&!!ref.anchor;
 box.dataset.callPath=JSON.stringify(ref.path);box.dataset.callTarget=ref.target??'unknown';
 const title=element('div','','call-wire-title');title.append(element('strong',ref.label));
 if(ref.target){const go=button('展开共享定义 '+shortId(ref.target),async()=>{const from=ui.fn;ui.callBack.push({id:from,path:ref.path,anchor:ref.anchor});await selectFunction(ref.target);});go.dataset.openDefinition=ref.target;title.append(go);if(typeof attachNodeSignatureCall==='function')attachNodeSignatureCall(ref,title);}
 else title.append(element('small','未知或动态目标；无静态连接证明，不能猜测执行体。','muted'));
 box.append(title);
 for(const slot of ref.slots||[]){
  const line=element('div','','wire-line');line.dataset.wireOrder=String(slot.order);
  const p=slot.producer;const label=(p?.kind==='call_result'?'调用结果：':p?.kind==='reference'?'读取：':'表达式：')+slot.value;
  let source=p?.anchor?button(label,()=>inspectAnchor(p.anchor),'wire-current'):element('span',label,'wire-current');
  source.dataset.wireProducer=JSON.stringify(p?.anchor?.relative_path??[]);source.title='已发布连接的产生值位置；检查它不会复制或执行它。';
  const target=ref.anchor?button('○ '+slot.port,()=>canEdit?wireTo(ref.anchor,slot.port):inspectAnchor(ref.anchor),'wire-input'):element('span','○ '+slot.port,'wire-input');
  target.dataset.wireDestination=slot.port;target.dataset.wireCallPath=JSON.stringify(ref.path);
  const end=element('div','','wire-destination');end.append(target,element('small',signatureLabel(ref.target,slot.port),'wire-type'));
  line.append(source,element('span','● ━━▶','wire-connector'),end);box.append(line);
 }
 if(canEdit){
  const change=element('div','','wire-target-change');const choices=element('select');choices.setAttribute('aria-label','选择新的共享函数定义');choices.dataset.wireTargetPicker=JSON.stringify(ref.path);
  setOptions(choices,ui.defs.filter(x=>x.kind==='definition').map(x=>({id:x.id,label:x.id})));choices.value=ref.target;
  change.append(choices);
  const swap=button('预览换接函数',async()=>{
   clearPreview();resetWire();
   const r=await inspectAnchor(ref.anchor);
   if(r.kind!=='expr'||r.op!=='call'||typeof r.target!=='string')throw Error('没有已支持的静态调用连接。');
   await generalPreview(JSON.stringify({...selectedFields('redirect_call'),target:choices.value}));
  },'secondary');swap.dataset.wireRedirect=JSON.stringify(ref.path);change.append(swap);box.append(change);
 }
 box.append(element('small',canEdit?'已有有序端口连接。新连线将替换该实参表达式（不搬移或重排其他表达式）；显示类型不是唯一证明，由实际检查器与独立验收决定。':'仅显示源连接；动态、外部或当前权威未支持的连线编辑保持未知。','wire-note'));
}
function renderBlockSockets(item,card){
 if(item.anchor){const b=button('检查此操作',()=>inspectAnchor(item.anchor),'node-inspect');b.dataset.nodeAnchor=JSON.stringify(item.anchor.relative_path);card.append(b);}
 if(item.local_reference&&wireEditable()&&item.anchor){
  const p=sourceSocket('● 读取局部 '+item.local_reference,'local',item.local_reference,item.anchor);
  p.title='读取连接目的处的当前局部绑定，不复制此位置历史计算或假定分支可见性。';card.append(p);
 }
 for(const s of item.sockets||[]){
  const b=button('○ '+s.label,()=>wireEditable()?wireTo(s.anchor):inspectAnchor(s.anchor),'wire-input');
  b.dataset.wireExpression=JSON.stringify(s.anchor.relative_path);
  b.title='选择现有值引用替换这个确切表达式（实际编译、独立发布门禁）；未选值时仅检查。';card.append(b);
 }
}

function renderBlocks(data,container){
 for(const item of data){const card=element('article','','program-block '+item.kind);card.dataset.path=JSON.stringify(item.path);const hd=element('div','','block-head');hd.append(element('span',item.title));hd.append(element('small',item.path?.join(' / ')||''));card.append(hd);
 if(typeof attachNodeInspect==='function')attachNodeInspect(card,item);
 if(item.description)card.append(element('div',item.description,'block-desc'));
 if(item.kind==='return')card.append(element('small','返回终止当前路径；颜色表示返回操作，不表示业务成功。','block-notes')); 
 renderBlockSockets(item,card);
 for(const e of ui.expressionRows.filter(x=>item.path.every((k,i)=>x.relative_path[i]===k)&&['value','cond','timeout'].includes(x.relative_path[item.path.length]))){const b=button('编辑运算 · '+(PRIMITIVE_DISPLAY[e.primitive]||e.primitive)+' · '+e.relative_path.slice(item.path.length).join('/'),()=>chooseExpression(JSON.stringify(e.relative_path)));b.dataset.editExpr=JSON.stringify(e.relative_path);card.append(b);}
 for(const ref of item.calls||[]){const box=element('div','','call-card wire-card');renderCallWire(ref,box);card.append(box);}
 for(const group of item.groups||[]){const branch=element('div','','branch-group '+group.condition);branch.append(element('div',group.label,'branch-title'));if(group.condition==='true'||group.condition==='false')branch.append(element('div',branchText(item.checked_branch?.[group.condition]),'branch-evidence'));
  if(group.blocks.length)renderBlocks(group.blocks,branch);else branch.append(element('div','无内部操作，继续后续路径。','muted'));branch.dataset.bwCondition=group.condition;card.append(branch);
 }
 if(typeof markWitnessBlock==='function')markWitnessBlock(item,card);
 container.append(card);
 }
}
function renderTarget(report){const box=$('target-summary'),detail=$('target-detail');box.replaceChildren();detail.replaceChildren();if(report.status!=='pinned_external_target_report_not_rerun'){box.append(element('p',report.message||'无同版本独立目标','muted'));return;}
 const t=report.target;box.append(element('strong',`${t.id} · 目标修订 ${t.revision}`));box.append(element('p','独立目标与实现不同。现成报告，未重新验收。'));
 const c=report.observation_counts||{};if(Object.keys(c).length)box.append(element('p',`有限观察：匹配 ${c.observed_match??'未知'}，冲突 ${c.conflict??'未知'}，缺失 ${c.missing??'未知'}，多余 ${c.extra??'未知'}，未知 ${c.unknown??'未知'}`,'outcome'));else box.append(element('p','没有已批准且选定的具体目标用例；目标与实际行为是否一致未知。','muted'));if(t.authority?.actor==='synthetic-host-demo')box.append(element('p','这是合成本机审批示例，不是真实用户业务批准。','danger'));
 box.append(element('p',`整体对齐：${report.overall_alignment_status==='partial'?'部分对应，未证明全部关系':report.overall_alignment_status==='unknown'?'未知，未裁决':report.overall_alignment_status}；结构：${report.structure_status}。`,'muted'));
 box.append(element('p','目标固定 SHA '+t.sha256?.slice(0,12)+'… · '+(report.scope||''),'muted'));
 for(const r of report.roles||[]){detail.append(element('div',`${r.role} · ${r.endpoint?.def_id||'待锚定'} · ${r.actual_endpoint?.status==='bound_endpoint'?'实际端口已锚定':'实际对应未知'}`,'role-line'));}
 detail.append(element('p',`${report.edges?.length||0} 条独立目标关系；省略 ${report.edges_omitted||0}。不冒充实际控制边。`,'muted'));
 for(const r of report.edges||[])detail.append(element('small',`${r.from} → ${r.to} · ${r.kind}`,'role-line'));
}
function renderFlow(flow){const s=$('checked-summary');s.replaceChildren();const t=$('trace-summary');t.replaceChildren();
 if(flow.flow_status==='source_navigation_only'){s.append(element('p','仅源导航：未请求生成检查流，原源查询校验照常，不推测运行路径。','muted'));text('checked-detail',flow.message);t.append(element('p','此只读导航没有运行轨迹。','muted'));return;}
 if(!flow.ok){s.append(element('p',`实际检查流不可用：${flow.code||'未知'}。不省略规则来造图。`,'danger'));text('checked-detail',JSON.stringify(flow,null,2));t.append(element('p','当前没有可关联的已检查轨迹。','muted'));return;}
 const q=flow.query;const c=q.summary;s.append(element('p',`实际 checked IR：${c.expanded_definitions} 个展开定义；${q.outline?.total_blocks||0} 个基本块，${c.branch_edges||0} 条结构分支关系，未知动态目标 ${c.unknown_dynamic_targets||0}。`));
 s.append(element('p','这是检查器派生的可能路径/值依赖，非完整运行轨迹或业务证明。','muted'));text('checked-detail',JSON.stringify({program:flow.program,checked:q.checked,coverage:q.coverage,summary:q.summary,outline:q.outline},null,2));
 if(q.branch_analysis)s.append(element('p',`静态推导范围：${q.branch_analysis.scope==='explicit_input_assumptions'?'明确输入假设':'声明类型域'}。未观察不等于不可达。`,'muted'));
 if(flow.overlay_warning)t.append(element('p','外部记录与当前版本/范围不符，未附在此图。','danger'));
 const a=q.actual_trace;if(a){t.append(element('strong',`真实记录：${shortId(a.run_entry)} · 修订 ${a.runtime_revision}`));t.append(element('p',`此展开范围实际观察 ${a.observed_edges} 条分支边，未观察 ${a.unobserved_edges} 条。`));t.append(element('p',`保存事件 ${a.stored_events}，省略 ${a.omitted_events}；${a.coverage_complete?'本次分支计数完整':'分支计数不完整'}。`,'muted'));if(a.scope_matching_branch_analysis)t.append(element('p','静态输入假设与该实际运行参数哈希一致。','good'));}
 else t.append(element('p','未附当前 ProgramPin 的实际轨迹。','muted'));
}
function renderConstraints(d){let x=$('constraint-summary');x.replaceChildren();const cr=d.constraints;if(cr?.rows?.length){for(const r of cr.rows)x.append(element('p',`${r.id}：${r.boundary==='enter'?'进入条件':'返回条件'}，谓词 ${r.predicate}。${r.approved_spec==='host_independent_rule_pin_matches'?'独立批准规则指纹匹配；':r.approved_spec==='local_unapproved_rule'?'仅本地规则，未经独立批准；':''}已检查连接，不代表所有输入通过。`));if(cr.omitted)x.append(element('p',`还有 ${cr.omitted} 条关系未显示。`));}
 else x.append(element('p',d.constraint_grade==='workspace_policy_separate'?'该工作区独立批准规则与源约束分离；见独立目标证据。':'无已附的源约束关系，或此源码形态尚不支持。','muted'));}
// Lazy upstream/downstream tree derived from exact public incoming/outgoing
// pages. Source references are possible edit impact, not a complete
// reachability proof; cycles stop on current explicit ancestry.
function resetReferences(){const root=$('references-root');root.replaceChildren();text('reference-scope','尚未读取当前定义的源引用；按需展开。');}
function anchorForReference(row,definition){
 const prefix=definition.origin.path,l=row.locator;
 if(row.owner!==definition.id||JSON.stringify(l.slice(0,prefix.length))!==JSON.stringify(prefix))throw Error('源引用不属于该定义。');
 return {locator:l,relative_path:l.slice(prefix.length),node_sha:row.node_fingerprint,kind:row.relation==='spawn'?'stmt':row.relation==='closure_type'?'closure_type':'expr'};
}
async function openReference(row){
 if(ui.fn!==row.owner){if(ui.fn)ui.callBack.push({id:ui.fn});await selectFunction(row.owner);}
 const a=anchorForReference(row,ui.current.definition);await inspectAnchor(a);feedback('已准确定位原源引用；未重写程序。',true);
}
async function renderReferencePage(container,fid,relation,trail,offset=0,previous=[]){
 const x=await post('/api/references',{pin:ui.pin,select:fid,relation,offset}),q=x.references;
 container.replaceChildren();const caption=element('div',`${shortId(fid)} · ${relation==='incoming'?'上游直接引用':'本定义的出向引用'} · ${q.rows.length?q.offset+1:0}–${q.offset+q.rows.length}/${q.total} 处`,'ref-title');container.append(caption);
 caption.dataset.refPage=String(q.offset);caption.dataset.refTotal=String(q.total);caption.dataset.refDefinition=fid;
 const c=q.coverage;container.append(element('small',`源显式引用，非执行/完整影响证明。未知动态调用 ${c.unresolved_dynamic_invokes??'未知'}，未解析静态目标 ${c.unresolved_static_targets??'未知'}。间接调用无法排除。`,'muted'));
 for(const row of q.rows){
  const r=element('article','','ref-row');r.dataset.refLocator=JSON.stringify(row.locator);r.dataset.refOwner=row.owner;r.dataset.refTarget=row.target||'unknown';
  r.append(element('div',row.owner+' → '+(row.target??'动态未知'),'ref-edge-label'),element('small',`${row.relation} · 有序端口：${row.port_order.join(' → ')}`,'muted'));
  const locate=button('定位原引用',()=>openReference(row),'secondary');locate.dataset.refLocate=JSON.stringify(row.locator);r.append(locate);
  if(row.target&&row.target_status==='present_source'){
   const id=relation==='incoming'?row.owner:row.target;
   const go=button('展开共享定义 '+shortId(id),async()=>{if(ui.fn!==id){ui.callBack.push({id:ui.fn});await selectFunction(id);}});go.dataset.refOpen=id;r.append(go);
  }
  if(relation==='incoming'){
   if(trail.includes(row.owner))r.append(element('small','已在当前路径出现：递归/循环引用停止展开。','muted'));
   else if(trail.length>=12)r.append(element('small','达到路径展示上限；可直接打开这个定义继续。','muted'));
   else {
    const child=element('div','','ref-children hidden');const expand=button('展开该调用者的上游',async()=>{await renderReferencePage(child,row.owner,'incoming',[...trail,row.owner]);child.classList.toggle('hidden',false);expand.disabled=true;});expand.dataset.refExpand=row.owner;r.append(expand,child);
   }
  }
  container.append(r);
 }
 const ctl=element('div','','actions');if(previous.length){const prev=button('上一页',()=>renderReferencePage(container,fid,relation,trail,previous.at(-1),previous.slice(0,-1)));prev.dataset.refPrev=String(offset);ctl.append(prev);}
 if(q.next_offset!==null){const next=button('下一页',()=>renderReferencePage(container,fid,relation,trail,q.next_offset,[...previous,offset]));next.dataset.refNext=String(q.next_offset);ctl.append(next);}container.append(ctl);
}
async function openReferences(relation){
 if(!ui.fn)return;await renderReferencePage($('references-root'),ui.fn,relation,[ui.fn]);text('reference-scope','按需继续展开上游，展示静态源引用可能影响。未展开的节点不等于没有影响。');
}
// This panel shows read-only historical facts alongside the same current
// source. It never promotes a past gate or old guard to a new approval.
const CHANGE_SECTIONS={definitions:'定义与端口',migrations:'已记录调用传播',references:'源引用变化',impact:'可能传递影响',conditions:'历史独立条件',conflicts:'历史冲突解释'};
const CONFLICT={known_source_guard_matches_not_commit_permission:'已知源前置条件匹配（非提交许可）',would_block_touched_definition_changed:'原提案若在此修订重用，将因触及定义变化被阻断',would_block_known_call_route_changed:'原提案若在此修订重用，将因显式调用位置变化被阻断',unknown_unresolved_reference_guard:'存在未知引用，不能确认前置条件'};
function currentDefinitionButton(parent,id){
 if(!id)return;
 const b=button('打开当前共享定义 '+shortId(id),async()=>{if(ui.fn!==id){if(ui.fn)ui.callBack.push({id:ui.fn});await selectFunction(id);}},'secondary');b.dataset.changeOpen=id;parent.append(b);
}
function renderChangeRow(row,q){
 const el=element('article','','change-row');el.dataset.changeSection=q.section;
 const section=q.section;
 if(section==='definitions'){
  el.dataset.changeDefinition=row.definition_id;el.append(element('strong',row.definition_id));
  el.append(element('p',row.kind==='added'?'新增定义':row.kind==='removed'?'删除定义':row.signature_changed?'签名变化':row.body_changed?'函数本体变化':'源位置或其他声明变化','change-label'));
  for(const p of row.port_changes)el.append(element('p',`${p.kind==='added'?'新增':p.kind==='removed'?'删除':'类型改动'}端口 ${p.port_id}：${JSON.stringify(p.before)} → ${JSON.stringify(p.after)}`,'port-chip'));
  el.append(element('small',`旧定义 SHA ${row.before?.fingerprint?.slice(0,16)??'无'}… → 新 ${row.after?.fingerprint?.slice(0,16)??'无'}…`,'muted'));
  if(row.after)currentDefinitionButton(el,row.definition_id);
 }else if(section==='migrations'){
  el.dataset.changeMigration=row.owner;el.append(element('strong',`修订 ${row.from_revision} → ${row.to_revision} · ${row.owner} → ${row.target}`));
  el.append(element('p',row.before.port_order.join(' → ')+'  ⟶  '+row.after.port_order.join(' → ')));
  el.append(element('small','存档真实直接调用传播已逐条核对源；本次未重跑。','muted'));
  currentDefinitionButton(el,row.owner);
  if(row.to_revision===ui.pin.revision){const b=button('定位当前已记录调用',()=>openReference({...row.after,owner:row.owner,target:row.target,relation:'call'}));b.dataset.changeLocate=JSON.stringify(row.after.locator);el.append(b);}
 }else if(section==='references'){
  el.append(element('strong',row.owner+' · '+row.kind));
  el.append(element('p',`历史相对位置对应（不冒称永久OpID）：${row.before?.target??'无/未知'} ⟶ ${row.after?.target??'无/未知'}`));
  if(row.after){const b=button('定位当前源引用',()=>openReference(row.after));b.dataset.changeLocate=JSON.stringify(row.after.locator);el.append(b);}
 }else if(section==='impact'){
  el.dataset.changeImpact=row.definition_id;el.append(element('strong',row.definition_id));
  for(const [label,r]of [['旧',row.before],['新',row.after]]){
   if(!r){el.append(element('p',label+'：未找到显式路径，不等于不可达。','muted'));continue;}
   const endpoints=[row.definition_id,...r.edges.map(x=>x.target)];
   el.append(element('p',label+'：'+(r.distance===0?'本身已变更':endpoints.join(' → '))+(r.omitted_edges?'（其余见精确查询，已省略）':''),'change-path'));
  }
  if(row.after){currentDefinitionButton(el,row.definition_id);if(row.after.edges.length){const e=row.after.edges[0];el.append(button('定位当前路径第一处引用',()=>openReference(e)));}}
 }else if(section==='conditions'){
  el.dataset.changeCondition=row.case_id??row.constraint_id;el.append(element('strong',row.case_id??row.constraint_id));
  el.append(element('p',row.kind==='approved_case'?'独立配置的已观察用例 · '+row.root:'独立规则批准身份；非实际运行证明'));
  if(row.expected_preview){const p=row.expected_preview;el.append(element('pre','已固定输入：'+JSON.stringify(row.args_preview?.scope==='exact_bounded_value'?row.args_preview.value:(row.args_preview?.fields??row.args_preview),null,2)+'\n已固定预期：'+JSON.stringify(p.scope==='exact_bounded_value'?p.value:(p.fields??p),null,2)));if(p.scope!=='exact_bounded_value')el.append(element('small','大字段使用SHA和字节数代替，显示不完整。','muted'));}
  for(const r of row.results)el.append(element('p',`修订 ${r.program_revision}：${r.status==='stored_case_matched_expected_not_rerun'?'历史存档输出匹配，不重跑':r.status}`,'change-label'));
  el.append(element('small','有限独立测试/规则身份；不代表所有输入、未授权当前候选。','muted'));
 }else if(section==='conflicts'){
  el.dataset.changeConflict=row.target;const g=row.guard_check;
  el.append(element('strong',`原提案 ${row.target} · 原基线 ${row.original_base_revision} · 对照 ${row.against_revision}`));
  el.append(element('p',CONFLICT[g.status]||g.status,g.status.startsWith('would_block')?'danger':'muted'));
  if(row.recorded_rebased_disjoint)el.append(element('p',`存档：从修订 ${row.original_base_revision} 重新基于 ${row.applied_revision}，当时实际发布 ${row.published_revision}。`,'change-label'));
  for(const c of g.changed_touched_definitions)el.append(element('p',c.definition_id+' · 原 '+c.expected_before_sha256.slice(0,10)+'… → '+(c.actual_sha256?.slice(0,10)??'不存在')+'…','danger'));
  el.append(element('small','原直接调用位置 '+g.expected_direct_site_count+'，对照 '+(g.actual_direct_site_count??'未知')+'；旧提案前置条件只读解释，原存档成功不变，没有新提交尝试。','muted'));
 }
 const detail=element('details');detail.append(element('summary','精确查询回执'),element('pre',JSON.stringify(row,null,2)));el.append(detail);return el;
}
async function showChanges(section,offset=0,previous=[]){
 if(!ui.session?.compare_pins?.length)return;
 const select=$('changes-select-current').checked?ui.fn:null;const body=$('changes-body');body.replaceChildren();text('changes-page-label','等待实际比较查询…');
 const x=await post('/api/changes',{pin:ui.pin,section,offset,select});const q=x.query,c=q.summary;
 body.replaceChildren();
 text('changes-summary',`修订 ${q.base.revision}${q.via.map(p=>' → '+p.revision).join('')} → ${q.target.revision}；净变更 ${c.changed_definitions} 定义 / ${c.signature_changes} 签名 / 存档 ${c.recorded_direct_migrations} 处直接传播；${c.same_independent_policy_identity?'独立政策身份一致':'独立政策身份有变化或未知'}。`);
 text('changes-coverage',`仅真实源比较/历史凭证，不是当前gate。动态未知：${q.coverage.map(r=>r.revision+':'+(r.unresolved_dynamic_invokes??'未知')).join('，')}。${c.adjacent_chain_complete?'完整比较链':'非连续比较，传播证据可能省略'}。`);
 if(offset===0){for(const t of c.transitions){const p=element('p','修订 '+t.from_revision+' → '+t.to_revision+'：源变更 '+t.source_difference_definitions+' 定义；'+(t.direct_sites===undefined?'未找到对应存档直接传播':t.direct_sites+' 处实际存档直接传播'),'change-label');body.append(p);if(t.compact_rebase){const rb=t.compact_rebase;body.append(element('p','存档且已核对：其他 '+rb.preserved_latest_definition_count+' 定义指纹保持；此前变更 '+(rb.earlier_preserved_count??'未知')+' / '+(rb.earlier_changed_count??'未知')+' 保留。','good'));}}}
 for(const row of q.rows)body.append(renderChangeRow(row,q));if(!q.rows.length)body.append(element('p',q.conflict_scope==='no_compact_guard_in_this_authority_profile'?'该权威没有此紧凑guard记录；不推断没有其他冲突。':'没有返回该范围的证据；不推断不存在影响。','muted'));
 const pager=element('div','','actions');text('changes-page-label',`${CHANGE_SECTIONS[section]}${q.select?' · '+q.select:''} · ${q.rows.length?q.offset+1:0}–${q.offset+q.rows.length} / ${q.total}`);
 if(previous.length){const b=button('上一页',()=>showChanges(section,previous.at(-1),previous.slice(0,-1)));b.dataset.changePrev=String(q.offset);pager.append(b);}
 if(q.next_offset!==null){const b=button('下一页',()=>showChanges(section,q.next_offset,[...previous,offset]));b.dataset.changeNext=String(q.next_offset);pager.append(b);}
 body.append(pager);ui.changeSection=section;feedback('已读取真实历史与源差异；没有运行或提交程序。',true);
}
function initChanges(s){show('changes-panel',!!s.compare_pins?.length);$('changes-body').replaceChildren();text('changes-summary',s.compare_pins?.length?'已固定比较范围；请选择证据分栏。':'未提供历史比较范围。');text('changes-page-label','');text('changes-coverage','');$('changes-select-current').checked=false;ui.changeSection='definitions';}

// Display only: rules from the actual approved goal, observations from the
// real frame-check receipt. Never derive allowed writes or validate values
// in the browser. Historical matches don't authorize the current candidate.
function framePath(parts){
 if(!Array.isArray(parts))return '路径未知';
 if(!parts.length)return '（整个值）';
 return parts.map(p=>typeof p==='string'?p:typeof p==='number'?'['+p+']':p?.each==='list'?'[*]':JSON.stringify(p)).join(' / ');
}
function sameFramePin(a,b){return a&&b&&a.store_id===b.store_id&&a.revision===b.revision&&a.snapshot_sha256===b.snapshot_sha256&&a.source_sha256===b.source_sha256&&a.source_schema===b.source_schema;}
function renderFrameRules(box,rules,root){
 for(const rule of rules||[]){
  const d=rule.definition;const card=element('article','','frame-rule');card.dataset.frameCondition=rule.id;
  card.append(element('strong','独立条件 '+rule.id));if(rule.role)card.append(element('small',rule.role,'muted'));
  const boundary=element('div','','frame-boundary');
  boundary.append(element('div','进入 '+d.before?.port_id+' / '+framePath(d.before?.path),'frame-endpoint'),element('span','→','frame-arrow'),element('div',root||'目标定义','frame-node'),element('span','→','frame-arrow'),element('div','正常返回 '+d.after?.exit+' / '+framePath(d.after?.path),'frame-endpoint'));
  card.append(boundary,element('p','允许改变以下明确子树，其余必须保持：','frame-title'));
  for(const path of d.allow||[]){const b=element('div',framePath(path),'frame-allow');b.dataset.frameAllow=JSON.stringify(path);card.append(b);}
  card.append(element('p','这个条件比较进入与正常返回的边界状态；不证明中间每一步或其他输入。','muted'));box.append(card);
 }
}
function renderFrame(view){
 const panel=$('frame-panel'),rules=$('frame-rules'),observations=$('frame-observations');rules.replaceChildren();observations.replaceChildren();text('frame-approval','');show('frame-panel',!!view);if(!view)return;
 if(view.schema!=='bind.studio-frame-observation-view-v1'){text('frame-summary',view.message||'独立帧条件未知。');return;}
 const gp=view.goal_pin;text('frame-summary',`独立目标 ${gp.target_id} · 已批准修订 ${gp.approved_revision} · ${gp.approved_sha256.slice(0,12)}…`);
 text('frame-approval',`目标库审批者：${view.authority?.actor??'未知'} · 范围 ${view.authority?.scope??'未知'}。合成测试owner批准不是用户批准；独立目标也不等于当前程序验收。`);
 renderFrameRules(rules,view.rules,view.root_def_id);
 if(!view.observations.length){observations.append(element('p','未附真实固定观测；当前状况未知。','muted'));return;}
 let currentSeen=false;
 for(const o of view.observations){
  const card=element('article','','frame-observation');const r=o.receipt;
  if(!r){card.append(element('p','未知，无法核验存档：'+(o.code||'')+' '+(o.message||''),'muted'));observations.append(card);continue;}
  const same=o.program_scope==='current_exact_pin'&&sameFramePin(r.program,ui.pin);currentSeen=currentSeen||same;card.dataset.frameStatus=r.status;card.dataset.frameRevision=String(r.program.revision);card.dataset.frameCurrent=String(!!same);
  // Old observed conflicts/matches remain old observations. In particular
  // a green finite observation is not transferred to a different pin.
  card.append(element('strong',`修订 ${r.program.revision} · ${same?'当前精确ProgramPin':'其他固定修订/权威（非当前）'}`));
  const label=r.status==='conflict'?'实际观测冲突':r.status==='observed_match'?'该次边界观测匹配':'真实证据未知';
  card.append(element('p',label,r.status==='conflict'?'danger':same&&r.status==='observed_match'?'good':'muted'));
  card.append(element('small',`源 ${r.program.source_sha256.slice(0,14)}… · 输入 ${r.args_sha256?.slice(0,12)??'未知'}… · 结果 ${r.result_sha256?.slice(0,12)??'未知'}…`,'muted'));
  for(const c of r.conditions||[]){
   card.append(element('p',c.id+' · '+(c.status==='conflict'?'冲突':c.status==='observed_match'?'本次匹配':'未知')+'；比较节点 '+(c.compared_nodes??'未知'),'frame-title'));
   if(c.reason)card.append(element('small',String(c.reason),'muted'));
   for(const v of c.violations||[]){
    const row=element('div','','frame-violation');row.dataset.frameViolation=JSON.stringify(v.path);row.append(element('strong',framePath(v.path)+' · '+v.kind));
    const before=v.before_present===false?'不存在':('before'in v?JSON.stringify(v.before):'未展开');
    const after=v.after_present===false?'不存在':('after'in v?JSON.stringify(v.after):'未展开');
    row.append(element('div','实际旧值：'+before),element('div','实际新值：'+after));card.append(row);
   }
   if(c.omitted_violations)card.append(element('small','其余冲突省略 '+c.omitted_violations,'danger'));
  }
  observations.append(card);
 }
 if(!currentSeen)observations.append(element('p','当前ProgramPin没有对应的可核验观测；未知，不能沿用历史匹配。','muted'));
}
function renderFramePreview(v){
 const box=$('frame-preview');box.replaceChildren();show('frame-preview',!!v);if(!v)return;
 box.append(element('strong','独立帧条件 · 候选影响（未执行）'));
 if(v.schema!=='bind.studio-frame-preview-v1'){box.append(element('p',v.message||'未知，需重新核验。','muted'));return;}
 box.append(element('p',v.impact_status==='root_in_actual_reported_explicit_impact'?'实际预览的显式影响包括目标根 '+v.root_def_id:'无法从此影响回执排除帧条件风险。','notice'));
 for(const r of v.rules||[]){box.append(element('div',r.id+'：仅允许 '+(r.definition.allow||[]).map(framePath).join('；')+'；其余必须保持。','frame-title'));}
 for(const o of v.source_matched_recorded_observations||[]){
  box.append(element('p',`候选源SHA与过去固定修订 ${o.recorded_program.revision} 的实际观测内容相同：${o.recorded_status==='conflict'?'曾观测冲突':o.recorded_status==='observed_match'?'曾本次匹配':'未知'}。 ProgramPin/运行不同，未验证这个候选。`,o.recorded_status==='conflict'?'danger':'muted'));
  for(const w of o.prior_observed_violations||[])box.append(element('div','过去实际冲突位置：'+framePath(w.path)+' · '+w.kind,'frame-violation'));
 }
 box.append(element('small','新增独立目标证据不自动写入原Project批准门禁。候选尚未执行帧验收；没有据此授权、证明或新拒绝。','muted'));
}

function clearPreview(){renderFramePreview(null);$('call-migration-view').replaceChildren();show('call-migration-view',false);ui.preview=null;text('preview-summary','');text('preview-detail','');show('preview-detail',false);show('commit-delta',false);}
let annotationView=null,annotationAll=false;
const NOTE_STATUS={attached_exact:'精确当前版本',same_id_unchanged:'同稳定对象，原指纹未变',same_id_changed_review:'同稳定ID，但原内容已变：待确认',same_id_continuity_unverified:'同ID，身份连续性未证：待确认',node_needs_reconnect:'旧版本节点：需明确重连',missing_definition:'原定义已不存在（便签保留）',missing_port:'原端口已不存在（便签保留）',not_yet_anchored:'在此旧程序版本尚未贴上',deleted:'删除存档（历史保留）'};
function noteAnchor(){const kind=$('notes-kind').value,a={kind,definition_id:ui.fn};if(!ui.fn)throw Error('先选择实际共享定义。');
 if(kind==='port'){const id=$('notes-port').value;if(!id)throw Error('选择实际稳定PortID。');a.port_id=id;}
 if(kind==='node'){const n=ui.semanticSelected;if(!n||!['stmt','expr','edge'].includes(n.kind))throw Error('在上方语义检查器选择明确操作、表达式或连接。');a.relative_path=n.relative_path;a.node_kind=n.kind;a.node_sha256=n.node_sha;}
 return a;
}
function renderAnnotationNotes(v,definition=null){
 show('notes-panel',!!ui.session?.notes_enabled);if(!ui.session?.notes_enabled)return;
 if(definition){annotationAll=false;const p=$('notes-port');p.replaceChildren();for(const x of definition.ports||[]){const o=element('option',x.id);o.value=x.id;p.append(o);} $('notes-kind').value='definition';$('notes-text').value='';}
 annotationView=v;
 const box=$('notes-list');box.replaceChildren();$('notes-history').replaceChildren();
 show('notes-edit-controls',!!ui.session.allow_note_edit&&!ui.session.historical);
 if(!v){text('notes-scope','尚无可读便签回执。');show('notes-more',false);return;}
 text('notes-scope',(annotationAll?'所有便签（含删除存档）':'当前共享定义')+' · 便签独立修订 '+v.notes_pin.revision+' · 已读 '+v.rows.length+'/'+v.total);
 if(!v.rows.length)box.append(element('p','此范围没有便签。','muted'));
 for(const row of v.rows){const n=row.note,a=n.anchor,st=row.attachment;const card=element('article','','note-card');card.dataset.noteId=n.note_id;
  card.append(element('strong',a.definition_id+(a.port_id?' / '+a.port_id:a.kind==='node'?' / '+a.relative_path.join('/'):'')+' · '+(NOTE_STATUS[st.status]||st.status)),
   element('small','原程序修订 '+a.program.revision+' · 原指纹 '+(a.node_sha256||a.port_sha256||a.definition_sha256).slice(0,16)+'… · 便签版本 '+n.version),element('pre',n.text));
  if(st.current_definition_sha256&&st.current_definition_sha256!==a.definition_sha256)card.append(element('small','当前定义指纹 '+st.current_definition_sha256.slice(0,16)+'…（没有自动迁移）'));
  const history=button('查看原文字 / 锚点历史',()=>annotationHistory(n.note_id),'secondary');history.dataset.noteAction='history';card.append(history);
  if(ui.session.allow_note_edit&&!n.deleted){
   const edit=document.createElement('textarea');edit.value=n.text;edit.rows=2;edit.maxLength=4096;edit.dataset.noteEdit=n.note_id;card.append(edit);
   const save=button('保存便签文字',()=>annotationMutate({op:'edit',note_id:n.note_id,expected_note_version:n.version,text:edit.value}),'secondary');save.dataset.noteAction='edit';card.append(save);
   const re=button('明确重连至当前所选锚点',()=>annotationMutate({op:'reanchor',note_id:n.note_id,expected_note_version:n.version,anchor:noteAnchor()}),'secondary');re.dataset.noteAction='reanchor';card.append(re);
   const del=button('删除便签（保留历史）',()=>annotationMutate({op:'delete',note_id:n.note_id,expected_note_version:n.version}),'secondary');del.dataset.noteAction='delete';card.append(del);
  }
  box.append(card);
 }
 show('notes-more',v.next_offset!==null);
}
async function reloadAnnotations(more=false){
 const old=annotationView,req={pin:ui.pin,definition:annotationAll?null:ui.fn,offset:more?old.next_offset:0,notes_pin:more?old.notes_pin:null,include_deleted:annotationAll};
 const v=await post('/api/notes-list',req);
 if(more){if(JSON.stringify(v.notes_pin)!==JSON.stringify(old.notes_pin)||v.total!==old.total||v.rows.some(n=>old.rows.some(o=>o.note.note_id===n.note.note_id)))throw Error('便签分页身份不符，重新读取。');v.rows=[...old.rows,...v.rows];}
 renderAnnotationNotes(v);
}
async function annotationMutate(request){
 if(!ui.session.allow_note_edit||!annotationView)throw Error('此会话无便签编辑权限。');
 const v=await post('/api/notes-mutate',{pin:ui.pin,notes_pin:annotationView.notes_pin,request});
 if(JSON.stringify(v.program)!==JSON.stringify(ui.pin)||v.not_business_approval!==true)throw Error('便签回执程序身份不符。');
 if(request.op==='create')$('notes-text').value='';
 try{await reloadAnnotations();feedback('便签已保存；程序和批准规则未修改。',true);}
 catch(err){feedback('便签已保存；重新读取便签失败：'+err.message,false,v);}
}
async function annotationHistory(id){
 const v=await post('/api/notes-history',{pin:ui.pin,note_id:id,notes_pin:annotationView.notes_pin,offset:0});
 const box=$('notes-history');box.replaceChildren();box.append(element('h4','独立便签历史（旧文字和锚点）'));
 for(const e of v.rows){const n=e.note,a=n.anchor,card=element('div','','note-history-card');card.append(element('strong',e.op+' · 便签版本 '+n.version+' · 原程序修订 '+a.program.revision),element('small',a.definition_id+' · '+(a.node_sha256||a.port_sha256||a.definition_sha256)),element('pre',n.text));box.append(card);}
 if(v.next_offset!==null)box.append(element('small','还有后续历史，可通过公开 notes history 命令精确分页。','muted'));
}
$('notes-selected').addEventListener('click',()=>action(async()=>{annotationAll=false;await reloadAnnotations();}));
$('notes-all').addEventListener('click',()=>action(async()=>{annotationAll=true;await reloadAnnotations();}));
$('notes-refresh').addEventListener('click',()=>action(()=>reloadAnnotations()));
$('notes-more').addEventListener('click',()=>action(()=>reloadAnnotations(true)));
$('notes-create').addEventListener('click',()=>action(()=>annotationMutate({op:'create',anchor:noteAnchor(),text:$('notes-text').value})));

// V29 draft adapter: exact opaque draft JSON, raw user-entered expressions;
// no executable candidate before real CLI completeness check.
let sigDraft=null,sigInputs=[],sigPreview=null,sigGeneration=0;
function signatureAvailable(){return ui.session?.signature_draft_enabled===true&&!!ui.current?.display;}
function signatureInvalidate(){sigPreview=null;$('signature-captures').replaceChildren();show('signature-commit',false);$('signature-commit').disabled=true;text('signature-receipt','');}
function signatureReset(){sigGeneration++;sigDraft=null;sigInputs=[];signatureInvalidate();$('signature-sites').replaceChildren();show('signature-controls',false);text('signature-orders','');text('signature-status','尚无未连接草案。');}
function renderSignatureForm(d){
 signatureReset();show('signature-panel',signatureAvailable());if(!signatureAvailable())return;
 $('signature-port').value='';$('signature-type').value='';$('signature-body-enable').checked=false;$('signature-body').value='';
 const ports=(d.definition.ports||[]).map(x=>x.id),sel=$('signature-insert');sel.replaceChildren();
 $('signature-derived').checked=false;$('signature-derived-op').value='ref';
 for(const id of ['signature-derived-left','signature-derived-right']){const x=$(id);x.replaceChildren();for(const p of ports){const o=element('option',p);o.value=p;x.append(o);}x.value=ports[id.endsWith('right')&&ports.length>1?1:0]||'';}
 $('signature-derived').disabled=!ports.length;updateDerivationForm();
 for(let i=0;i<=ports.length;i++){const o=element('option',i===ports.length?'末尾':'在 '+ports[i]+' 前');o.value=String(i);sel.append(o);}
 sel.value=String(ports.length);
}
for(const k of ['signature-port','signature-type','signature-insert','signature-body-enable','signature-body']){
 $(k).addEventListener('input',signatureReset);$(k).addEventListener('change',signatureReset);
}
const DERIVE_OP_LABEL={ref:'读取',add:'+',sub:'-',mul:'×',div:'÷',mod:'余数',eq:'=',ne:'≠',lt:'<',le:'≤',gt:'>',ge:'≥'};
function deriveExpression(){
 const ports=(ui.current?.definition.ports||[]).map(p=>p.id),a=$('signature-derived-left').value,b=$('signature-derived-right').value,op=$('signature-derived-op').value;
 if(!ports.includes(a)||!Object.hasOwn(DERIVE_OP_LABEL,op)||(op!=='ref'&&!ports.includes(b)))throw Error('请选择实际存在的旧端口及运算。');
 const left={op:'ref',id:a};return op==='ref'?left:{op:'prim',name:op,args:[left,{op:'ref',id:b}]};
}
function updateDerivationForm(){
 const active=$('signature-derived').checked;show('signature-derived-form',active);show('signature-derived-right-label',$('signature-derived-op').value!=='ref');
 if(!active){text('signature-derived-expression','');return;}
 try{const x=deriveExpression(),port=$('signature-port').value||'新端口';text('signature-derived-expression',port+' ← '+(x.op==='ref'?x.id:x.args[0].id+' '+DERIVE_OP_LABEL[x.name]+' '+x.args[1].id));}
 catch(e){text('signature-derived-expression',e.message);}
}
for(const id of ['signature-derived','signature-derived-left','signature-derived-op','signature-derived-right','signature-port']){
 $(id).addEventListener('input',()=>{signatureReset();updateDerivationForm();});$(id).addEventListener('change',()=>{signatureReset();updateDerivationForm();});
}
$('signature-type-use-left').addEventListener('click',()=>action(async()=>{
 const p=(ui.current?.definition.ports||[]).find(x=>x.id===$('signature-derived-left').value);
 if(!p)throw Error('请选择存在的旧端口。');$('signature-type').value=JSON.stringify(p.type);signatureReset();
}));
$('signature-body-use-port').addEventListener('click',()=>action(async()=>{
 const p=$('signature-port').value,r=ui.semanticSelected;if(!p||!r||r.kind!=='expr')throw Error('请输入新端口并在语义位置检查器中选中本体表达式。');
 $('signature-body-enable').checked=true;$('signature-body').value=JSON.stringify({op:'ref',id:p});signatureReset();
}));
async function createSignatureDraft(){
 if(!signatureAvailable())throw Error('当前源未启用签名草案。');
 signatureReset();
 const port=$('signature-port').value,typed=$('signature-type').value,order=(ui.current.definition.ports||[]).map(p=>p.id),at=Number($('signature-insert').value);
 if(!port||!typed.trim()||!Number.isInteger(at)||at<0||at>order.length)throw Error('请明确新端口、类型和插入位置。');
 order.splice(at,0,port);let body_edit=null;
 if($('signature-body-enable').checked){
  const r=ui.semanticSelected;if(!r||r.kind!=='expr'||!$('signature-body').value.trim())throw Error('请选择需要实际替换的精确本体表达式，并填写新值。');
  body_edit={relative_path:r.relative_path,old_node_sha:r.node_sha,value_json:$('signature-body').value};
 }
 const form={pin:ui.pin,request:{definition_id:ui.fn,expected_definition_sha:ui.current.definition.fingerprint,port_id:port,type_json:typed,display_order:order,body_edit}};
 if($('signature-derived').checked)form.request.derivation_json=JSON.stringify(deriveExpression());
 const generation=sigGeneration;const x=await post('/api/signature-draft',form);if(generation!==sigGeneration)throw Error('建立草案期间表单变化，已丢弃旧草案回执；请重新建立。');sigDraft=x;sigInputs=[];
 text('signature-orders','显示顺序：'+x.draft.new_display_order.join(' → ')+'；独立于下列真实求值边。');
 const box=$('signature-sites'),derived=Object.hasOwn(x.draft.request,'derivation');
 for(const p of x.draft.sites){
  const card=element('div','','role-line');card.dataset.signatureSite=p.site_id;card.dataset.signatureOwner=p.owner;card.dataset.signaturePath=JSON.stringify(p.relative_path);
  const order=p.old_evaluation_order.join(' → ');
  card.append(element('strong',p.owner+' · '+JSON.stringify(p.relative_path)),element('p','原求值：'+order+'；新求值：'+order+' → '+p.new_slot.port_id),element('pre',x.site_edge_json[p.site_id]),element('small','旧调用 SHA '+p.old_node_sha,'muted'));
  const state=element('strong',(derived?'统一派生，等待实际检查：':'未连接：')+p.new_slot.port_id+' · '+JSON.stringify(p.new_slot.declared_type));state.dataset.signatureState=p.site_id;
  if(derived){card.append(state);box.append(card);continue;}
  const input=element('textarea');input.dataset.signatureValue=p.site_id;input.setAttribute('aria-label','新端口明确表达式 JSON');input.rows=3;
  const touch=()=>{state.textContent=input.value.trim()?'已填表达式，尚未检查':'未连接：'+p.new_slot.port_id+' · '+JSON.stringify(p.new_slot.declared_type);signatureInvalidate();text('signature-status','补线有修改；需再次实际检查。');};
  input.addEventListener('input',touch);input.addEventListener('change',touch);
  card.append(state,input);
  // Offer only actual direct old-edge refs as an explicit fresh read.
  const refs=[...new Set(p.old_edges.filter(e=>e.value?.op==='ref'&&typeof e.value.id==='string').map(e=>e.value.id))];
  for(const id of refs){const b=button('明确读取 '+id,async()=>{input.value=JSON.stringify({op:'ref',id});touch();});b.dataset.signatureRef=id;card.append(b);}
  sigInputs.push({site:p,input});box.append(card);
 }
 for(const b of x.draft.blockers)box.append(element('pre','待迁移未知引用（禁止提交）：'+JSON.stringify(b)));
 show('signature-controls',true);text('signature-status',x.draft.sites.length+' 个实际调用，'+(derived?'采用一个明确派生规则，待检查':x.draft.sites.length+' 个未连接')+'；'+x.draft.blockers.length+' 个待决引用。');
 feedback('已建立未提交的精确签名草案。',true);
}
function signatureBindings(){return sigInputs.filter(x=>x.input.value.trim()).map(({site:s,input})=>({site_id:s.site_id,owner:s.owner,relative_path:s.relative_path,old_node_sha:s.old_node_sha,value_json:input.value}));}
function signaturePacket(){return {pin:sigDraft.program,draft_json:sigDraft.draft_json,draft_sha256:sigDraft.draft_sha256,bindings:signatureBindings()};}
async function checkSignature(){
 if(!sigDraft)throw Error('先建立精确草案。');
 signatureInvalidate();const packet=signaturePacket(),d=sigDraft;const x=await post('/api/signature-preview',packet);
 if(sigDraft!==d||JSON.stringify(signaturePacket())!==JSON.stringify(packet))throw Error('检查期间补线发生变化；请重新检查。');
 if(!x.preview){text('signature-status',x.binding_state.status+'：'+x.binding_state.unbound_site_ids.length+' 个未连接；无候选、无令牌、未提交。');feedback('保留草案，尚不能小提交。',true);return;}
 text('signature-receipt',x.preview_json);text('signature-status','真实检查：'+x.preview.status+'；独立业务验收尚未运行。');
 if(Object.hasOwn(d.draft.request,'derivation')){
  const migrations=x.preview.change?.direct_call_migrations||[],box=$('signature-captures');box.replaceChildren();
  for(const m of migrations){
   const c=element('div','','role-line');c.dataset.signatureCapture=m.site_id;
   c.append(element('strong',m.from+' · '+JSON.stringify(m.path)),element('p','实际捕获顺序：'+m.before.join(' → ')+'；新调用：'+m.after.join(' → ')),
    element('p','端口捕获：'+m.before.map(p=>p+' → '+m.captured_ports[p]).join('；')),element('small','新位置 '+JSON.stringify(m.new_path)+'；新 SHA '+m.new_node_sha,'muted'));
   box.append(c);
  }
 }
 if(x.preview.preview_token&&x.candidate_source_sha256){sigPreview={packet,token:x.preview.preview_token,candidate:x.candidate_source_sha256};}
 const can=!!sigPreview&&ui.session.allow_commit===true;show('signature-commit',can);$('signature-commit').disabled=!can;
 feedback('真实候选检查完成，尚未提交或批准。',true);
}
async function publishSignature(){
 if(!sigPreview||!ui.session.allow_commit)throw Error('未获得完整候选或本地小提交权限。');
 const p=sigPreview,target=ui.fn;if(JSON.stringify(signaturePacket())!==JSON.stringify(p.packet))throw Error('补线已改变，请重新预览。');
 signatureInvalidate();let x;
 try{x=await post('/api/signature-commit',{...p.packet,preview_token:p.token,candidate_sha256:p.candidate});}
 catch(e){text('signature-status','实际小提交未取得成功回执；请检查诊断或重新读取当前版本。');throw e;}
 await refresh();if(ui.defs.some(r=>r.id===target))await selectFunction(target);
 text('signature-status','实际独立验收通过，已小提交版本 '+x.program.revision+'；'+x.signature_change.direct_call_migrations.length+' 个精确调用补线。');
 text('signature-receipt',x.publication_json);feedback('已通过原独立规则和实际CAS小提交。',true);
}
$('signature-draft').addEventListener('click',()=>action(createSignatureDraft));
$('signature-preview').addEventListener('click',()=>action(checkSignature));
$('signature-commit').addEventListener('click',()=>action(publishSignature));

async function selectFunction(id){if(typeof resetRepairWorkbench==='function')resetRepairWorkbench();if(typeof resetNodeBuilder==='function')resetNodeBuilder();if(typeof resetNodeSignature==='function')resetNodeSignature();if(typeof resetNodeView==='function')resetNodeView();if(typeof tnReset==='function')tnReset();if(typeof tsReset==='function')tsReset();if(typeof tdReset==='function')tdReset();if(typeof poReset==='function')poReset();if(typeof srReset==='function')srReset();if(typeof rfReset==='function')rfReset();if(typeof resetTextView==='function')resetTextView();resetWire();const d=await post('/api/definition',{pin:ui.pin,select:id});ui.fn=id;ui.current=d;ui.expressionRows=d.display?.editable_expressions?.rows||[];ui.semanticRows=d.display?.semantic_positions?.rows||[];ui.semanticNext=d.display?.semantic_positions?.next_offset??null;ui.semanticSelected=null;ui.wireButtons=[];focusDefinition(d.definition);renderNavigation();clearPreview();resetReferences();if(ui.session.compare_pins?.length&&$('changes-select-current').checked){$('changes-body').replaceChildren();text('changes-page-label','已切换定义；选择分栏读取新范围。');}show('back-call',ui.callBack.length>0);text('function-title',shortId(id)+' · '+id);text('function-summary','共享定义对象 · '+d.definition.fingerprint?.slice(0,12)+'…');const ps=$('definition-params');ps.replaceChildren();const flow=$('flow-nodes');flow.replaceChildren();const selector=$('type-from');selector.replaceChildren();
 if(d.display){for(const p of d.display.ports){ps.append(wireEditable()?sourceSocket(`● ${p.display} : ${p.type}`,'parameter',p.id):element('span',`● ${p.display} : ${p.type}`,'port-chip'));const o=element('option',`${p.id} · ${p.type}`);o.value=p.id;selector.append(o);}ps.append(element('span','返回 '+d.display.returns,'port-chip'));renderBlocks(d.display.blocks,flow);text('flow-coverage',`展示：${d.display.coverage.display_omitted?'部分（有省略）':'当前源定义范围'}；未知/未本地化操作 ${d.display.coverage.unknown_display_operations}，精确源码可展开。${d.flow.ok?'可能发生运行时错误/取消（静态边，不代表本次发生）。':'未获得保真的检查流，不推测异常路径。'}`);text('source-object',d.display.source_json);}
 else{flow.append(element('p',d.message||'没有展开源码','muted'));text('source-object','');text('flow-coverage','');}
 resetWire();renderFlow(d.flow);renderConstraints(d);renderExpressionForm();await renderSemanticInspector(d);renderAnnotationNotes(d.notes,d.definition);renderGenericForm(d);renderSignatureForm(d);if(typeof renderNodeSignatureOpen==='function')renderNodeSignatureOpen(d);if(typeof renderNodeBuilderOpen==='function')renderNodeBuilderOpen(d);$('preview-delta').disabled=readOnlyNav()||!ui.session.workspace||!d.display||!d.display.ports.length;
 text('edit-notice',readOnlyNav()?'仅源导航或历史：此会话没有发布权限。':ui.session.workspace_kind==='flat'?'普通源权威：精确表达式编辑，独立批准规则保持不变；候选静态检查后还需运行验收。':ui.session.workspace?(ui.session.allow_commit?'已由本机配置授权此工作区提交；仅明确确认后实际重新验收。':'只读工作区：真实预览，不允许提交。'):'普通源文件只读；工作区批准事务才能提交。');feedback('已展开同一真实共享定义，未修改程序。',true);
}
async function refresh(){const s=await api('/api/session');ui.session=s;ui.token=s.token;ui.pin=s.program;show('scope-panel',s.scope_mode===true);if(s.scope_mode===true){show('standard-panel',false);show('legacy-main',false);text('revision',String(s.program.revision));text('verification','固定标准只读');text('verifier-version',s.program.source_sha256.slice(0,16)+'…');await standardScopeRefresh(s);return;}show('standard-panel',s.standard_mode===true);show('legacy-main',s.standard_mode!==true);if(s.standard_mode){text('revision',String(s.program.revision));text('verification','固定标准工作区');text('verifier-version',s.program.source_sha256.slice(0,16)+'…');await standardRefresh(s);if(typeof standardGoalRefresh==='function')await standardGoalRefresh(s);return;}if(typeof resetRepairWorkbench==='function')resetRepairWorkbench();if(typeof resetBranchWitness==='function')resetBranchWitness();if(typeof resetTypedPattern==='function')resetTypedPattern();if(typeof resetTypedSymbolic==='function')resetTypedSymbolic();if(typeof resetNodeBuilder==='function')resetNodeBuilder();if(typeof resetNodeSignature==='function')resetNodeSignature();if(typeof resetNodeView==='function')resetNodeView();if(typeof tnReset==='function')tnReset();if(typeof tsReset==='function')tsReset();if(typeof tdReset==='function')tdReset();if(typeof poReset==='function')poReset();if(typeof srReset==='function')srReset();if(typeof rfReset==='function')rfReset();if(typeof resetTextView==='function')resetTextView();ui.defs=s.navigation.rows;ui.next=s.navigation.next_offset;ui.callBack=[];ui.modulePage=0;ui.functionPage=0;ui.filter='';$('definition-filter').value='';clearPreview();text('revision',String(s.program.revision));show('run-panel',s.allow_run===true);show('run-budget-label',!s.run_fixed_budget);text('run-entry',(s.entry?'入口：'+s.entry:'入口由权威程序决定')+(s.run_fixed_budget?'；使用此工作区已支持的固定运行配置。':''));text('run-status','尚未运行此版本');text('run-result','');text('run-value','');text('verification',s.historical?'固定历史修订（只读）':s.navigation_only?'源关系导航（未生成检查流）':s.workspace?'固定权威工作区':'固定源内容');text('verifier-version',s.program.source_sha256.slice(0,16)+'…');renderTarget(s.target);renderGoal(s.goal);renderFrame(s.frame_condition_view);renderWorkbench(s.evidence_workbench);initChanges(s);if(s.navigation.total<=200&&ui.next!==null)await readNextPage();ui.module=moduleId(ui.defs.find(r=>r.id===s.entry)||ui.defs[0]||{});renderNavigation();$('entry-open').disabled=!s.entry;show('back-call',false);
 const first=s.entry||ui.defs.find(x=>x.kind==='definition')?.id;if(first)await selectFunction(first);else {text('function-title','没有可展开源定义');feedback('源没有可读定义。');}}
async function previewDelta(){renderFramePreview(null);const d=ui.current;if(!d?.display)return;const form={pin:ui.pin,definition_id:ui.fn,fingerprint:d.definition.fingerprint,port_id:$('new-port').value,type_from:$('type-from').value,default_json:$('default-literal').value};const x=await post('/api/preview',form);renderFramePreview(x.frame_preview);ui.preview={form,token:x.preview.preview_token};const p=x.preview;let i=p.impact||p;
 text('preview-summary',`真实预览，尚未验收：${i.changed_definitions?.length??'？'} 个变更定义；${i.direct_call_migrations?.length??'？'} 个调用迁移；${i.reverse_dependency_closure?.length??'？'} 个影响定义。独立约束需要重新验证。`);text('preview-detail',x.preview_json||JSON.stringify(p,null,2));show('preview-detail',true);show('commit-delta',ui.session.allow_commit===true);feedback('已生成未提交的真实影响计划。',true);}
const PRIMITIVE_DISPLAY={add:'加法',sub:'减法',mul:'乘法',div:'除法',mod:'取余',eq:'等于',ne:'不等于',lt:'小于',le:'小于等于',gt:'大于',ge:'大于等于',and:'且',or:'或'};
function renderExpressionForm(){const flat=ui.session.workspace_kind==='flat';show('delta-form',!readOnlyNav()&&!flat);show('expr-form',!readOnlyNav()&&flat&&ui.expressionRows.length>0);const choice=$('expr-choice'),prim=$('expr-primitive');choice.replaceChildren();prim.replaceChildren();for(const [k,v] of Object.entries(PRIMITIVE_DISPLAY)){const o=element('option',v+' ('+k+')');o.value=k;prim.append(o);}
 for(const e of ui.expressionRows){const o=element('option',(PRIMITIVE_DISPLAY[e.primitive]||e.primitive)+' · '+e.relative_path.join('/'));o.value=JSON.stringify(e.relative_path);choice.append(o);}if(ui.expressionRows.length)chooseExpression(JSON.stringify(ui.expressionRows[0].relative_path));}
function chooseExpression(key){clearPreview();$('expr-choice').value=key;const e=ui.expressionRows.find(x=>JSON.stringify(x.relative_path)===key);if(!e)return;$('expr-primitive').value=e.primitive;text('expr-operands','左操作数精确源：\n'+e.operand_json[0]+'\n右操作数精确源：\n'+e.operand_json[1]);}
async function previewExpression(actionName){renderFramePreview(null);const e=ui.expressionRows.find(x=>JSON.stringify(x.relative_path)===$('expr-choice').value);if(!e)return;const edit=actionName==='swap_operands'?{action:actionName}:{action:'set_primitive',name:$('expr-primitive').value};const form={pin:ui.pin,definition_id:ui.fn,relative_path:e.relative_path,old_node_sha:e.old_node_sha,edit};const x=await post('/api/preview',form),p=x.preview;renderFramePreview(x.frame_preview);ui.preview={form,token:p.preview_token};text('preview-summary',p.status==='needs_reapproval'?'独立批准规则或其依赖已改变；不能自行批准，禁止提交。':`实际静态检查通过；${p.affected_constraints.length} 条约束受影响；批准的实际运行用例尚未执行。`);text('preview-detail',x.preview_json||JSON.stringify(p,null,2));show('preview-detail',true);show('commit-delta',ui.session.allow_commit===true&&!!p.preview_token);feedback('已实际预览候选；未提交，旧业务规则仍在。',true);}
function renderGoal(g){show('goal-author-panel',!!g);ui.goalDraft=null;show('goal-draft-panel',false);if(!g)return;text('goal-history-summary',g.head.approved_revision?'当前独立批准修订 '+g.head.approved_revision+'；这不等于实现通过。':'尚无批准目标，需在可信终端先建立独立草案。');$('goal-history-revision').value=String(g.head.approved_revision||1);show('goal-create-draft',ui.session.allow_goal_edit===true&&g.head.approved_revision>0);renderApprovedGoal(g.approved);}
function renderApprovedGoal(g){const box=$('goal-approved-roles');box.replaceChildren();if(!g){box.append(element('p','无已批准历史','muted'));return;}box.append(element('p',`阅读目标历史修订 ${g.pin.approved_revision} · 审批者 ${g.object.authority.actor} · 范围 ${g.object.authority.scope}`,'muted'));for(const n of g.payload.nodes){box.append(element('div',n.role+' · '+n.id+(n.obligation?' · '+n.obligation.constraint_id+'@'+n.obligation.revision:''),'role-line'));}box.append(element('p','独立目标是否与当前实现对齐，需实际同Pin证据，不能从审批推出。','notice'));renderGoalGraph(g.payload,box,false);}
function renderGoalDraft(d){ui.goalDraft=d;show('goal-draft-panel',true);const sel=$('goal-role-select');sel.replaceChildren();for(const n of d.payload.nodes){const o=element('option',n.role+' · '+n.id);o.value=n.id;sel.append(o);}if(d.payload.nodes.length){sel.value=d.payload.nodes[0].id;selectGoalRole();}text('goal-draft-pin',JSON.stringify(d.pin,null,2));renderDraftVisual(d);}
function selectGoalRole(){const n=ui.goalDraft?.payload.nodes.find(n=>n.id===$('goal-role-select').value);if(!n)return;$('goal-role-label').value=n.role;show('goal-obligation',n.kind==='obligation');if(n.obligation){$('goal-obligation-id').value=n.obligation.constraint_id;$('goal-obligation-revision').value=String(n.obligation.revision);$('goal-obligation-predicate').value=n.obligation.predicate_def_id;}}

const goalEdgeLabels={then:'期望随后（结构）',requires:'要求义务',on_true:'条件真',on_false:'条件假',observes:'观测',state_after:'期望后状态',indexed_correspondence:'索引对应',same_completion:'同一完成',observed_order:'期望记录顺序',causal_before:'严格期望因果先后'};
let pendingGoalPaths={leaf:[],before:[],after:[],allow:[]};
function goalProfile(){return ui.goalDraft?.comparison?.profile??'unknown';}
function goalPathLabel(path){return path.length?path.map(x=>typeof x==='object'?'[*]':typeof x==='number'?'['+x+']':x).join(' / '):'整个所选值';}
function canGoalDraft(){return ui.session.allow_goal_edit===true&&ui.goalDraft?.status==='draft';}
async function applyGoalIntent(edit){if(!canGoalDraft())throw Error('本机会话未授权此草案编辑');const x=await post('/api/goal-edit',{draft_pin:ui.goalDraft.pin,edit});renderGoalDraft(x.value);feedback('已真实保存独立未批准草案；程序和原批准目标不变。',true);}
function nodeCaption(n){return n.role+' · '+n.id;}
function renderGoalGraph(doc,container,editable){
 const graph=element('div','','goal-graph');graph.append(element('h4',editable?'草案角色节点':'已批准角色和关系（只读）'));
 for(const n of doc.nodes){const card=element('div','','role-line');card.dataset.goalNode=n.id;card.append(element('strong',nodeCaption(n)),element('small',n.kind+(n.channel?' · 通道 '+n.channel:''),'muted'));
 if(editable&&goalProfile()!=='frame'&&canGoalDraft()){
  const a=button('○ 关系起点',async()=>{$('goal-edge-from').value=n.id;text('goal-visual-profile','未批准草案：已选择起点 '+n.id+'，请选择终点及关系类别。');});a.dataset.goalFrom=n.id;
  const b=button('○ 关系终点',async()=>{$('goal-edge-to').value=n.id;text('goal-visual-profile','未批准草案：'+$('goal-edge-from').value+' → '+n.id+'，尚未保存。');});b.dataset.goalTo=n.id;
  const del=button('移除这个角色',()=>applyGoalIntent({op:'remove_node',id:n.id}),'secondary');del.dataset.goalRemoveNode=n.id;card.append(a,b,del);}
 graph.append(card);}
 for(const e of doc.edges){const row=element('div','','role-line');row.dataset.goalEdge=e.id;row.append(element('strong',doc.nodes.find(n=>n.id===e.from)?.role??e.from),element('span',' ━━ '+(goalEdgeLabels[e.kind]??e.kind)+' ━━▶ '),element('strong',doc.nodes.find(n=>n.id===e.to)?.role??e.to),element('small',e.id,'muted'));
 if(editable&&canGoalDraft()){const del=button('移除此期望关系',()=>applyGoalIntent({op:'remove_edge',id:e.id}),'secondary');del.dataset.goalRemoveEdge=e.id;row.append(del);}graph.append(row);}
 for(const c of doc.channels){const r=element('div','','notice');r.dataset.goalChannel=c.id;r.append(element('strong',c.role+' · '+c.id));
 if(c.runtime_leaf){const z=c.runtime_leaf;r.append(element('small',z.def_id+' · '+z.kind+' · '+(z.port_id||z.exit||z.source_path)+' · '+goalPathLabel(z.value_path),'muted'));}
 if(c.frame_condition){const z=c.frame_condition;r.append(element('p','进入 '+z.before.port_id+' / '+goalPathLabel(z.before.path)+' → 返回 '+goalPathLabel(z.after.path)+'；允许变化：'+(z.allow.map(goalPathLabel).join('；')||'无')+'；其余保持。'));}
 else if(editable&&canGoalDraft()){const del=button('移除通道（引用需先明确处理）',()=>applyGoalIntent({op:'remove_channel',id:c.id}),'secondary');del.dataset.goalRemoveChannel=c.id;r.append(del);}graph.append(r);}
 container.append(graph);
}
function renderDraftVisual(d){const p=d.comparison?.profile??'unknown';text('goal-visual-profile','独立草案：'+p+'；实现与该新目标是否匹配未知。');const graph=$('goal-draft-graph');graph.replaceChildren();renderGoalGraph(d.payload,graph,true);
 const diff=$('goal-draft-diff');diff.replaceChildren();const cmp=d.comparison;
 if(cmp){diff.append(element('p','基线独立批准修订 '+(cmp.base_approved_pin?.approved_revision??'无')+'；当前批准修订 '+cmp.current_approved_pin.approved_revision+(cmp.base_is_current_approval?'':'；基线已非批准头，请审查。'),'notice'));
 for(const [s,c]of Object.entries(cmp.counts))diff.append(element('p',s+'：新增 '+c.added+'、删除 '+c.removed+'、改变 '+c.changed));
 for(const r of cmp.changes){const row=element('details');row.dataset.goalDiff=r.section+':'+r.id;row.append(element('summary',r.status+' · '+r.section+' / '+r.id),element('pre','原批准对象：\n'+(r.before_json??(r.before_omitted?'已省略 · '+r.before_sha256:'无'))+'\n未批准草案：\n'+(r.after_json??(r.after_omitted?'已省略 · '+r.after_sha256:'无'))));diff.append(row);}if(cmp.omitted)diff.append(element('p','另有 '+cmp.omitted+' 项明确省略。','muted'));}
 const yes=canGoalDraft()&&p!=='unknown';show('goal-visual-controls',yes);if(!yes)return;show('goal-normal-controls',p!=='frame');show('goal-frame-controls',p==='frame');show('goal-leaf-panel',p==='runtime-leaf');show('goal-path-builder',p==='frame'||p==='runtime-leaf');
 const nodes=d.payload.nodes.map(n=>({id:n.id,label:nodeCaption(n)}));setOptions($('goal-edge-from'),nodes);setOptions($('goal-edge-to'),nodes);
 setOptions($('goal-edge-kind'),Object.entries(goalEdgeLabels).filter(([k])=>k!=='causal_before'||p==='runtime-leaf').map(([id,label])=>({id,label})));
 setOptions($('goal-new-node-channel'),d.payload.channels.map(c=>({id:c.id,label:c.role+' · '+c.id})));
 setOptions($('goal-case-select'),d.payload.cases.map(c=>({id:c.id})));show('goal-case-panel',!!d.payload.cases.length&&p!=='frame');renderCaseEditor();
 setOptions($('goal-frame-select'),d.payload.channels.filter(c=>c.frame_condition).map(c=>({id:c.id,label:c.role+' · '+c.id})));renderFrameEditor();
 pendingGoalPaths={leaf:[],before:[],after:[],allow:[]};
 setOptions($('goal-path-which'),p==='frame'?[{id:'allow',label:'所选frame允许变化域'},{id:'before',label:'新规则进入值路径'},{id:'after',label:'新规则返回值路径'}]:[{id:'leaf',label:'新观测叶值路径'}]);renderPathBuilder();
}
function renderCaseEditor(){const row=ui.goalDraft?.payload.cases.find(c=>c.id===$('goal-case-select').value),box=$('goal-case-edges');box.replaceChildren();
 if(!row)return;const exact=new Map((ui.goalDraft.visual_expected_cases?.[row.id]||[]).map(o=>[o.id,o.value_json]));const occ=Object.values(row.observations).flat().map(o=>({id:o.id,label:o.id+' · '+o.role_id+' · 期望 '+(exact.get(o.id)??'值省略，见精确草案')}));setOptions($('goal-case-from'),occ);setOptions($('goal-case-to'),occ);
 setOptions($('goal-case-kind'),['indexed_correspondence','same_completion','observed_order',...(goalProfile()==='runtime-leaf'?['causal_before']:[])].map(id=>({id,label:goalEdgeLabels[id]})));
 for(const e of row.edges){const n=element('div','','role-line');n.append(element('span',e.from+' ━ '+goalEdgeLabels[e.kind]+' ━▶ '+e.to));const b=button('移除本案例关系',()=>applyGoalIntent({op:'remove_case_edge',case_id:row.id,from:e.from,to:e.to,kind:e.kind}),'secondary');b.dataset.goalRemoveCaseEdge=e.from+'→'+e.to;n.append(b);box.append(n);}
}
function renderFrameEditor(){const ch=ui.goalDraft?.payload.channels.find(c=>c.id===$('goal-frame-select').value),box=$('goal-frame-allow');box.replaceChildren();if(!ch?.frame_condition)return;const c=ch.frame_condition;
 box.append(element('p','进入 '+c.before.port_id+' / '+goalPathLabel(c.before.path)+'，返回 '+goalPathLabel(c.after.path)+'。'));
 for(const path of c.allow){const r=element('div','','role-line');r.append(element('span',goalPathLabel(path)));const b=button('移除此允许域',()=>applyGoalIntent({op:'frame_remove_allow',channel_id:ch.id,path}),'secondary');b.dataset.goalRemoveAllow=JSON.stringify(path);r.append(b);box.append(r);}
 const del=button('移除整条保持条件及唯一状态角色',()=>applyGoalIntent({op:'frame_remove',channel_id:ch.id}),'secondary');del.dataset.goalFrameRemove=ch.id;box.append(del);
}
function renderPathBuilder(){const k=$('goal-path-which').value;text('goal-path-preview',goalPathLabel(pendingGoalPaths[k]||[]));}
$('goal-open-draft').addEventListener('click',()=>action(async()=>{const x=await post('/api/goal-view',{draft_id:$('goal-open-draft-id').value});renderGoalDraft(x.value);feedback('已读取独立草案和原批准基线，未修改。',true);}));
$('goal-new-node-kind').addEventListener('change',()=>show('goal-new-obligation',$('goal-new-node-kind').value==='obligation'));
$('goal-add-node').addEventListener('click',()=>action(()=>{const k=$('goal-new-node-kind').value;return applyGoalIntent({op:'add_node',id:$('goal-new-node-id').value,role:$('goal-new-node-role').value,kind:k,channel:['input','output','state','event'].includes(k)?$('goal-new-node-channel').value:null,obligation:k==='obligation'?{constraint_id:$('goal-new-constraint').value,revision:Number($('goal-new-constraint-rev').value),predicate_def_id:$('goal-new-predicate').value}:null});}));
$('goal-add-edge').addEventListener('click',()=>action(()=>applyGoalIntent({op:'add_edge',id:$('goal-edge-id').value,from:$('goal-edge-from').value,to:$('goal-edge-to').value,kind:$('goal-edge-kind').value})));
$('goal-case-select').addEventListener('change',renderCaseEditor);$('goal-case-add').addEventListener('click',()=>action(()=>applyGoalIntent({op:'add_case_edge',case_id:$('goal-case-select').value,from:$('goal-case-from').value,to:$('goal-case-to').value,kind:$('goal-case-kind').value})));
$('goal-frame-select').addEventListener('change',renderFrameEditor);
$('goal-path-which').addEventListener('change',renderPathBuilder);
$('goal-path-append').addEventListener('click',()=>action(async()=>{const w=$('goal-path-which').value,k=$('goal-path-kind').value,v=$('goal-path-value').value,p=pendingGoalPaths[w];if(!p||p.length>=16)throw Error('路径长度超出约束');if(k==='field'){if(!v)throw Error('字段名不能为空');p.push(v);}else if(k==='index'){if(!/^(0|[1-9][0-9]*)$/.test(v)||Number(v)>=2147483648)throw Error('请输入明确非负32位数组索引');p.push(Number(v));}else{if(w!=='allow')throw Error('通配段仅允许域使用');p.push({each:'list'});}renderPathBuilder();}));
$('goal-path-pop').addEventListener('click',()=>action(async()=>{pendingGoalPaths[$('goal-path-which').value]?.pop();renderPathBuilder();}));
$('goal-leaf-add').addEventListener('click',()=>action(()=>applyGoalIntent({op:'add_leaf',channel_id:$('goal-leaf-channel-id').value,node_id:$('goal-leaf-node-id').value,role:$('goal-leaf-role').value,node_kind:$('goal-leaf-node-kind').value,def_id:$('goal-leaf-def').value,selector_kind:$('goal-leaf-kind').value,selector_value:$('goal-leaf-selector').value,value_path:pendingGoalPaths.leaf,cardinality:$('goal-leaf-cardinality').value})));
$('goal-frame-add-allow').addEventListener('click',()=>action(()=>applyGoalIntent({op:'frame_add_allow',channel_id:$('goal-frame-select').value,path:pendingGoalPaths.allow})));
$('goal-frame-add').addEventListener('click',()=>action(()=>applyGoalIntent({op:'frame_add',channel_id:$('goal-frame-new-id').value,node_id:$('goal-frame-node-id').value,role:$('goal-frame-role').value,before_port:$('goal-frame-port').value,before_path:pendingGoalPaths.before,after_path:pendingGoalPaths.after})));
function semanticLabel(r){return (r.kind==='stmt'?'操作':r.kind==='expr'?'表达式':'端口连接')+' · '+(r.op||'未知')+' · '+r.relative_path.join('/');}
function genericProfile(){return ['semantic-edit-v1','composed-semantic-edit-v1','bundle-semantic-v1'].includes(ui.session?.workspace_edit_profile);}
function bundleExprEditable(){return !readOnlyNav()&&ui.session?.workspace_kind==='relationship'&&ui.session?.workspace_edit_profile==='bundle-expr-v1';}
function semanticEditable(){return !readOnlyNav()&&(genericProfile()||ui.session?.workspace_kind==='relationship');}
async function renderSemanticInspector(d,preferred=null){const select=$('semantic-choice');select.replaceChildren();for(const r of ui.semanticRows){const o=element('option',semanticLabel(r));o.value=JSON.stringify(r.relative_path);select.append(o);}const p=d.display?.semantic_positions;text('semantic-coverage',`已读取 ${ui.semanticRows.length}/${p?.total??'未知'} 个实际语义位置；${p?.reason||'精确修订范围'}`);show('semantic-more',ui.semanticNext!==null);if(ui.semanticRows.length)await chooseSemantic(preferred||JSON.stringify(ui.semanticRows[0].relative_path));else{text('semantic-detail','此定义没有可读的已支持语义位置。');ui.semanticSelected=null;}}
async function moreSemantic(){const d=await post('/api/positions',{pin:ui.pin,definition_id:ui.fn,offset:ui.semanticNext});ui.semanticRows.push(...d.positions.rows);ui.semanticNext=d.positions.next_offset;const selected=ui.semanticSelected?.relative_path;await renderSemanticInspector({...ui.current,display:{...ui.current.display,semantic_positions:d.positions}},selected?JSON.stringify(selected):null);}
async function chooseSemantic(key){clearPreview();const compact=ui.semanticRows.find(x=>JSON.stringify(x.relative_path)===key);if(!compact)return;$('semantic-choice').value=key;const x=await post('/api/position',{pin:ui.pin,definition_id:ui.fn,locator:compact.locator,node_sha:compact.node_sha});const r={...compact,...x.position};ui.semanticSelected=r;text('semantic-detail',semanticLabel(r)+'\nSHA '+r.node_sha+'\n'+(r.node_json??'完整节点超出显示界限；选择更小子位置，不从卡片重建。'));renderSelectedSemantic();}
function setOptions(el,rows){el.replaceChildren();for(const r of rows){const o=element('option',r.label??r.id);o.value=r.id;el.append(o);}if(rows.length)el.value=rows[0].id;}
function renderSelectedSemantic(){const r=ui.semanticSelected;const enabled=(wireEditable()||bundleExprEditable())&&!!r&&!r.node_json_omitted;show('generic-expr-panel',enabled&&r.kind==='expr');if(enabled&&r.kind==='expr')$('generic-expr-json').value=r.node_json;show('generic-call-panel',wireEditable()&&enabled&&r.kind==='expr'&&r.op==='call'&&Array.isArray(r.call_ports));if(wireEditable()&&enabled&&r.op==='call'&&Array.isArray(r.call_ports)){setOptions($('generic-call-target'),ui.defs.filter(x=>x.kind==='definition').map(x=>({id:x.id})));$('generic-call-target').value=r.target;setOptions($('generic-call-port'),r.call_ports);setOptions($('generic-source-port'),ui.current.display?.ports||[]);readCallPort();}}
function readCallPort(){const r=ui.semanticSelected,p=r?.call_ports?.find(v=>v.id===$('generic-call-port').value);$('generic-call-value').value=p?.value_json??'';}
function renderGenericForm(d){const active=semanticEditable()&&!!d.display;show('generic-edit-panel',active);if(!active)return;show('generic-function-add',genericProfile());show('generic-batch',genericProfile());if(ui.session.workspace_edit_profile==='bundle-semantic-v1'){$('generic-new-def').placeholder='完整 package@version::DefID（当前定义所属模块）';}if(genericProfile()){show('expr-form',false);show('delta-form',false);}setOptions($('generic-existing-port'),d.display.ports||[]);$('generic-copy-port-type').disabled=!d.display.ports.length;$('generic-type-preset').value='';text('generic-type-status','先选择精确类型，现有调用的默认值需要明确填写。');$('generic-remove-port').disabled=!d.display.ports.length;$('generic-retype-port').disabled=!d.display.ports.length;renderSelectedSemantic();}
// Keep user-entered numerical lexemes intact: splice explicitly requested
// JSON fields as text, then the trusted server's duplicate-key and exact
// parser validates. Never parse i64 through browser Number.
function withRawFields(fields,extras){let s=JSON.stringify(fields);for(const [k,v]of Object.entries(extras)){s=s.slice(0,-1)+','+JSON.stringify(k)+':'+String(v)+'}';}return s;}
// The type picker fills the exact JSON sent to the existing trusted planner.
const PORT_PRESETS={'i64':'i64','u64':{kind:'int',bits:64,signed:false},'u8':{kind:'int',bits:8,signed:false},'bool':'bool','text':'text','list-i64':{list:'i64'},'list-text':{list:'text'},'map-i64':{map:'i64'},'map-text':{map:'text'}};
function showExactType(type,source){$('generic-port-type').value=JSON.stringify(type);text('generic-type-status',source+'；只设置类型，默认值或实际数据不变。');}
$('generic-type-preset').addEventListener('change',()=>action(()=>{const key=$('generic-type-preset').value;if(!key)return;if(!Object.prototype.hasOwnProperty.call(PORT_PRESETS,key))throw Error('未知的常用类型');showExactType(PORT_PRESETS[key],'常用类型：'+key);}));
$('generic-copy-port-type').addEventListener('click',()=>action(()=>{const key=$('generic-existing-port').value;const port=ui.current?.definition?.ports?.find(x=>x.id===key);if(!port||!Object.prototype.hasOwnProperty.call(port,'type'))throw Error('当前真实参数缺少精确类型，请重新读取。');$('generic-type-preset').value='';showExactType(port.type,'来自当前稳定参数 '+key);}));
function renderCallMigrations(preview){
 const root=$('call-migration-view');root.replaceChildren();const rows=preview.impact?.direct_call_migrations??preview.change?.direct_call_migrations??preview.direct_call_migrations;
 if(!Array.isArray(rows)){show('call-migration-view',false);return;}
 show('call-migration-view',true);root.append(element('h4','实际调用迁移 · '+rows.length+' 处'));
 if(!rows.length){root.append(element('p','此次实际回执没有直接调用迁移；不代表不存在其他依赖影响。','muted'));return;}
 const table=element('table','','migration-table'),head=element('tr');for(const title of ['调用处 / 目标','修改前端口','候选端口','处理方式'])head.append(element('th',title));table.append(head);
 for(const row of rows.slice(0,100)){
  const tr=element('tr');tr.dataset.migrationFrom=row.from??'';tr.dataset.migrationTo=row.to??'';const owner=element('td',String(row.from??'未知')+' → '+String(row.to??'未知'));owner.append(element('small',Array.isArray(row.path)?row.path.join(' / '):'位置未知','muted'));
  const chips=(ports)=>{const td=element('td');if(!Array.isArray(ports)){td.append(element('span','未知','muted'));return td;}for(const name of ports)td.append(element('span',name,'port-chip'));if(!ports.length)td.append(element('span','无端口','muted'));return td;};
  const mode={'append_explicit_literal':'新增明确默认值','remove_unused_literal':'移除未使用的字面值','recheck_type_no_guessed_conversion':'重新检查类型，不猜转换','bind_call_port':'重新绑定端口','redirect_call':'重新连接定义'}[row.action]??String(row.action??'未知');
  tr.append(owner,chips(row.before),chips(row.after),element('td',mode));table.append(tr);
 }
 root.append(table);if(rows.length>100)root.append(element('small','这里只显示前100处，其余 '+(rows.length-100)+' 处在原始回执中；不是全部显示。','muted'));
 root.append(element('p','以上是服务器实际候选回执，现有程序未修改；独立规则与执行门禁仍适用。','notice'));
}
function fingerprintFields(op){return {op,definition_id:ui.fn,...(genericProfile()?{expected_definition_sha:ui.current.definition.fingerprint}:{})};}
async function generalPreview(raw){clearPreview();const form={pin:ui.pin,semantic_delta_json:raw};const x=await post('/api/preview',form),p=x.preview;renderFramePreview(x.frame_preview);ui.preview={form,token:p.preview_token};const i=p.impact||p.change||p;const blocked=p.status==='needs_reapproval'||!!i.pending_approval?.length||!!i.unresolved?.length;const m=i.direct_call_migrations?.length??p.change?.direct_call_migrations?.length??0;const changed=i.changed_definitions?.length??p.change?.changed_definitions?.length??0;text('preview-summary',blocked?'明确冲突/需独立重新批准，不能提交。':`${p.status==='checked_candidate_execution_pending'?'实际静态检查通过；运行用例尚未验收':'真实未验收提案'}：${changed} 个变更定义，${m} 个调用连接迁移。`);renderCallMigrations(p);text('preview-detail',x.preview_json||JSON.stringify(p,null,2));show('preview-detail',true);show('commit-delta',ui.session.allow_commit===true&&!!p.preview_token&&!blocked);feedback('已生成真实候选预览，未提交。',true);}
$('semantic-choice').addEventListener('change',()=>action(()=>chooseSemantic($('semantic-choice').value)));$('semantic-more').addEventListener('click',()=>action(moreSemantic));
$('generic-batch-preview').addEventListener('click',()=>action(()=>generalPreview($('generic-batch-json').value)));
$('generic-add-def').addEventListener('click',()=>action(()=>{const def='{"params":'+$('generic-def-params').value+',"returns":'+$('generic-def-returns').value+',"body":'+$('generic-def-body').value+'}';const req={op:'add_definition',definition_id:$('generic-new-def').value};if(ui.session.workspace_edit_profile==='bundle-semantic-v1'){const o=ui.current.definition.origin;req.placement={package:o.package,version:o.version,module:o.module??null};}return generalPreview(withRawFields(req,{definition:def}));}));$('generic-remove-def').addEventListener('click',()=>action(()=>generalPreview(JSON.stringify(fingerprintFields('remove_definition')))));
$('generic-add-port').addEventListener('click',()=>action(()=>generalPreview(withRawFields({...fingerprintFields('add_port'),port:$('generic-new-port').value},{type:$('generic-port-type').value,default_literal:$('generic-port-default').value}))));$('generic-remove-port').addEventListener('click',()=>action(()=>generalPreview(JSON.stringify({...fingerprintFields('remove_port'),port:$('generic-existing-port').value}))));$('generic-retype-port').addEventListener('click',()=>action(()=>generalPreview(withRawFields({...fingerprintFields('retype_port'),port:$('generic-existing-port').value},{type:$('generic-port-type').value}))));
function selectedFields(op){const r=ui.semanticSelected;return {op,definition_id:ui.fn,relative_path:r.relative_path,old_node_sha:r.node_sha};}
$('generic-replace-expr').addEventListener('click',()=>action(()=>generalPreview(withRawFields(selectedFields('replace_expr'),{value:$('generic-expr-json').value}))));$('generic-call-port').addEventListener('change',readCallPort);$('generic-reference-port').addEventListener('click',()=>action(async()=>{$('generic-call-value').value=JSON.stringify({op:'ref',id:$('generic-source-port').value});}));$('generic-bind-port').addEventListener('click',()=>action(()=>generalPreview(withRawFields({...selectedFields('bind_call_port'),port:$('generic-call-port').value},{value:$('generic-call-value').value}))));$('generic-redirect-call').addEventListener('click',()=>action(()=>generalPreview(JSON.stringify({...selectedFields('redirect_call'),target:$('generic-call-target').value}))));
$('expr-choice').addEventListener('change',()=>chooseExpression($('expr-choice').value));$('expr-primitive').addEventListener('change',clearPreview);$('expr-form').addEventListener('submit',e=>{e.preventDefault();action(()=>previewExpression('set_primitive'));});$('expr-swap').addEventListener('click',()=>action(()=>previewExpression('swap_operands')));
$('goal-history-open').addEventListener('click',()=>action(async()=>{const x=await post('/api/goal-view',{revision:Number($('goal-history-revision').value)});renderApprovedGoal(x.value);feedback('已读取独立目标历史，未修改程序或批准目标。',true);}));$('goal-create-draft').addEventListener('click',()=>action(async()=>{const x=await post('/api/goal-draft',{});renderGoalDraft(x.value);feedback('已建立独立未批准草案。',true);}));$('goal-role-select').addEventListener('change',selectGoalRole);$('goal-role-save').addEventListener('click',()=>action(async()=>{if(!ui.goalDraft)return;const n=ui.goalDraft.payload.nodes.find(n=>n.id===$('goal-role-select').value);if(!n)return;const obligation=n.kind==='obligation'?{constraint_id:$('goal-obligation-id').value,revision:Number($('goal-obligation-revision').value),predicate_def_id:$('goal-obligation-predicate').value}:null;const x=await post('/api/goal-role',{draft_pin:ui.goalDraft.pin,node_id:n.id,role:$('goal-role-label').value,obligation});renderGoalDraft(x.value);feedback('独立目标草案已保存；没有批准，旧批准历史仍在。',true);}));

let evidenceViews=[], evidenceContext=null;
const STATUS_LABEL={returned:'正常返回',observed_error_or_terminal_outcome:'实际终态/错误',incomplete_resource_or_wait:'资源或等待未完整',host_pinned_recorded_not_rerun:'已核验历史记录（未重跑）',actual_cli_execution_this_request:'本次真实执行（临时集合，界面留摘要）',host_pinned_existing_repair_not_rerun:'原实际建议（未重跑）',actual_cli_diagnosis_from_recorded_single_run_no_program_replay:'本次读取真实存档诊断（未重跑业务）',observed:'已实际观察',observed_new_branch:'实际走到新分支',observed_count_or_outcome_change:'实际次数或结果改变',no_observed_change:'本次未观察改变',not_executed:'未执行，仅推导候选',unknown:'未知',proven:'条件下已推导',possible:'静态可能',impossible:'仅在假设范围内排除',not_requested:'未请求独立目标',conflict:'实际独立目标冲突',observed_match:'本次观察匹配',unknown_not_observed_in_bounded_guided_search:'在有限探索中未观察，仍未知',unknown_unexecuted_or_incomplete_cases:'未执行或不完整，未知',partial:'部分证据',observed_bounded_guided_search:'实际有界探索完成，全局仍未知',unique_structural_suggestion_not_tested:'唯一结构建议，尚未验证候选'};
function statusWord(s){return STATUS_LABEL[s]??s??'未知';}
function locLabel(v){return v.definition+' · PC '+v.pc+' · '+v.path+' · '+(v.condition==='true'?'条件真':'条件假');}
async function evidenceLocate(body){const r=await post('/api/evidence-locate',{pin:ui.pin,...body});if(JSON.stringify(r.program)!==JSON.stringify(ui.pin))throw Error('证据版本已变');const fid=r.anchor?.definition_id??r.definition_id;if(!fid)throw Error('无唯一位置');if(ui.fn!==fid){if(ui.fn)ui.callBack.push({id:ui.fn});await selectFunction(fid);}if(r.anchor){await inspectAnchor(r.anchor);feedback('已按实际源锚定位同一共享定义；未修改程序。',true);}else feedback('仅定位共享定义；检查流位置没有唯一源锚：'+(r.message||'未知'),false);}
function renderWorkbench(w){evidenceContext=w;evidenceViews=w?.records?.slice()||[];show('guided-workbench',!!w);if(!w)return;
 const l=$('guided-leaves');l.replaceChildren();const g=w.guided;show('guided-run',g?.status==='ready'&&g.remaining_runs>0);
 if(g?.status==='ready'){const pair=(g.minimum_selection??1)===2;text('guided-status','入口 '+g.entry+'；最多 '+g.max_executions+' 次执行 / '+g.max_total_budget+' 总预算；尚可请求 '+g.remaining_runs+' 次。'+(pair?' 组合探索：仅选择本机明确授权的至少两个维度；每组实际 seed / 单改 A / 单改 B / 双改。':'')+(g.use_approved_goal?' 使用同一独立批准目标。':' 未请求目标比较。'));
  $('guided-run').textContent=pair?'运行选定维度的四控制组合探索（不修改程序）':'运行选定输入的有界探索（不修改程序）';
  $('guided-run').disabled=pair;
  for(const row of g.leaves){const label=element('label',''),box=element('input');box.type='checkbox';box.checked=false;box.dataset.guidedLeaf=String(row.id);const range=row.allowed_i64_range?' · 授权范围 '+row.allowed_i64_range[0]+'…'+row.allowed_i64_range[1]:'';label.append(box,element('span',row.path.join(' / ')+' = '+row.seed_json+range));l.append(label);
    if(pair)box.addEventListener('change',()=>{$('guided-run').disabled=Array.from(l.children).filter(z=>z.children[0].checked).length<2;});}}
 else text('guided-status',g?.message??'本机会话仅查看已存证据，没有授权新输入探索。');
 const sel=$('guided-record');setOptions(sel,evidenceViews.map((v,i)=>({id:String(i),label:(v.entry||'证据')+' · '+statusWord(v.status)})));renderGuided(evidenceViews[0]??null);
 setOptions($('repair-input'),(w.repair_inputs||[]).map(v=>({id:String(v.id),label:'实际单次反例 · '+v.journal_sha256.slice(0,12)+'…'})));
 show('repair-diagnose',!!w.repair_inputs?.length);renderRepair(w.repair);
}
const INTERACTION_ROLES={seed:'原始输入',a_only:'仅改变 A',b_only:'仅改变 B',combined:'同时改变 A+B'};
const CAUSAL_LABEL={message_origin:'消息来源',cancel_origin:'取消来源',wait_timeout_origin:'等待超时来源',event_handler_disposition:'事件处理结果',event_resume:'事件唤醒',cancel_terminal:'取消导致终态',response_disposition:'响应与处理结果',pause_response:'暂停与响应',synchronous_call:'同步调用',synchronous_return:'同步返回',transaction_read_from:'事务读版本来源',transaction_retry:'事务冲突重试'};
function occurrenceLabel(x){return '#'+x.seq+' '+x.kind+(x.definition?' '+x.definition:'')+(x.context!==undefined?' ctx '+x.context:x.task_context!==undefined?' task '+x.task_context:'');}
function renderInteraction(v){
 const root=$('guided-result'),cb=$('guided-candidates'),bb=$('guided-branches'),tb=$('guided-target-issues');
 if(JSON.stringify(v.program)!==JSON.stringify(ui.pin)){root.append(element('p','不同精确版本，组合证据未知。','notice'));return;}
 root.append(element('p','组合探索 · 实际执行 '+v.executed_cases+'/'+v.configured_cases+'，完整 '+v.definite_complete_cases+'，未知/未完整 '+v.unknown_or_unexecuted_cases+'；组合独有实际观察 '+v.combination_specific_groups+' 组；同一批准目标组合独有冲突 '+v.combination_only_target_conflict_groups+' 组。','notice'));
 root.append(element('small',statusWord(v.source_grade)+' · checked IR '+v.checked_ir_sha256.slice(0,12)+'… · 全局覆盖未知','muted'));
 if(v.approved_goal_pin)root.append(element('p','独立目标 '+v.approved_goal_pin.target_id+' · 已批准修订 '+v.approved_goal_pin.approved_revision+' · '+v.approved_goal_pin.approved_sha256.slice(0,12)+'…；不是新批准。','muted'));
 if(!v.groups.length)cb.append(element('p','无可在授权预算内完成的双维控制；组合效果未知。','notice'));
 for(const g of v.groups){
  const group=element('div','','evidence interaction-group');
  const changes=g.changes.map((x,i)=>(i?'B: ':'A: ')+x.path.join(' / ')+' '+JSON.stringify(x.before)+' → '+JSON.stringify(x.after));
  group.append(element('strong',changes.join('；')),element('p',g.status==='observed_combination_specific'?'四控制中观察到组合独有差异':g.status==='unknown'?'控制不完整，未知':'这四次未观察组合独有差异；不代表不存在',
   g.combination_only_independent_target_conflict?'bad':'notice'));
  if(g.combination_only_independent_target_conflict)group.append(element('p','实际独立目标冲突仅出现在双改组合，三个控制均观察匹配；不自动修改规则或程序。','bad'));
  const table=element('table','','interaction-controls'),header=element('tr');
  for(const label of ['控制','实际终态','独立目标','步数'])header.append(element('th',label));table.append(header);
  for(const c of g.roles){const row=element('tr');row.dataset.interactionRole=c.role;row.append(element('td',INTERACTION_ROLES[c.role]+' · '+c.case),element('td',statusWord(c.outcome)+(c.code?' / '+c.code:'')+(c.coverage_complete?'':'（不完整）')),element('td',statusWord(c.target?.status),c.target?.status==='conflict'?'bad':'muted'),element('td',c.steps??'未知'));table.append(row);}
  group.append(table);
  for(const c of g.roles){
   const details=element('details','','interaction-causal');
   details.append(element('summary',INTERACTION_ROLES[c.role]+' · 实际 journal '+(c.journal_sha256?.slice(0,12)??'未保留')+'… · 同次因果证据'));
   const causal=c.causal??{};details.append(element('p','只显示本次观察到的因果边；没有边仍未知，绝不按时间戳推断。','muted'));
   if(causal.causal_report_sha256)details.append(element('small','因果证据 '+causal.causal_report_sha256.slice(0,12)+'…；未证实链接 '+causal.unknown_links+'，省略边 '+causal.omitted_edges+'。','muted'));
   for(const edge of causal.edges??[]){const x=element('div',occurrenceLabel(edge.from)+' → '+occurrenceLabel(edge.to)+' · '+(CAUSAL_LABEL[edge.kind]??edge.kind),'evidence causal-edge');x.dataset.causalKind=edge.kind;details.append(x,element('small',JSON.stringify(edge.evidence),'muted'));}
   for(const x of c.virtual_dispositions?.actual_dispositions??[])details.append(element('div','#'+x.seq+' · 虚拟时刻 '+x.virtual_time+' · ctx '+x.target_context+' · '+(x.event||'取消')+' → '+x.status,'evidence'));
   if(!causal.edges?.length)details.append(element('p','无实际支持的链接或未保留证据，未知。','notice'));group.append(details);
  }
  for(const edge of g.actual_edges){const e=element('div',locLabel(edge),'evidence');e.dataset.interactionBranch=JSON.stringify(edge);
   if(v.branches.some(z=>JSON.stringify(z.locator)===JSON.stringify(edge)))e.append(button('定位实际分支',()=>evidenceLocate({kind:'branch',manifest_sha256:v.manifest_sha256,locator:edge}),'secondary'));group.append(e);}
  if(g.actual_edges_omitted)group.append(element('small','另有 '+g.actual_edges_omitted+' 条组合实际边未显示。','muted'));cb.append(group);
 }
 for(const b of v.branches){const item=element('div',locLabel(b.locator),'evidence');item.append(element('p','静态 '+statusWord(b.static?.analysis_status)+' · 实际 '+statusWord(b.finite_status)+' · 次数 '+b.actual_count+' · 未知案例 '+b.unknown_cases,'muted'),button('定位同源实际节点',()=>evidenceLocate({kind:'branch',manifest_sha256:v.manifest_sha256,locator:b.locator}),'secondary'));bb.append(item);}
 if(v.branches_omitted)bb.append(element('small','另有 '+v.branches_omitted+' 条未显示；不推断不可达。','muted'));
 tb.append(element('p',v.target_status==='exact_matching_case_evidence'?'同一独立批准目标的实际案例证据':'独立目标未请求、不同或未知；不推断通过。','notice'));
 for(const r of v.independent_target_counterexamples)tb.append(element('div',r.case+'：'+(r.first_issue_json??'实际证据未提供完整值'),'bad'));
 for(const r of v.faults)tb.append(element('p','实际终态/错误（未必违反目标）：'+r.case+' · '+r.code,'muted'));
}
function renderGuided(v){for(const id of ['guided-result','guided-candidates','guided-branches','guided-target-issues'])$(id).replaceChildren();if(!v)return;
 if(v.schema==='bind.studio-interaction-view-v1'){renderInteraction(v);return;}
 const root=$('guided-result');if(v.schema!=='bind.studio-guided-view-v1'){root.append(element('p','未知 / '+(v.message||v.code||'缺精确证据'),'notice'));return;}
 if(JSON.stringify(v.program)!==JSON.stringify(ui.pin)){root.append(element('p','不同精确版本，不能使用此证据。','notice'));return;}
 root.append(element('p',statusWord(v.status)+'；实际执行 '+v.executed_cases+'/'+v.configured_cases+'，完整观察 '+v.definite_complete_cases+'，未知/未完整 '+v.unknown_or_unexecuted_cases+'；实际新分支候选 '+v.actual_new_branch_cases+'.','notice'));
 root.append(element('small',statusWord(v.source_grade)+' · checked IR '+v.checked_ir_sha256.slice(0,12)+'… · 全局覆盖未知','muted'));
 for(const c of v.cases)root.append(element('div',c.case+' · '+statusWord(c.outcome)+' · '+c.steps+' steps · '+(c.coverage_complete?'本次分支计数完整':'本次分支计数不完整')+' · 独立目标 '+statusWord(c.target?.status),c.target?.status==='conflict'?'bad':'muted'));
 const cb=$('guided-candidates');for(const c of v.candidates){const item=element('div','','evidence');item.append(element('strong',(c.id||'未选执行')+' · '+c.path.join(' / ')),element('p',c.before_json+' → '+c.after_json),element('p','静态推导候选新边 '+c.abstract_new_edges.length+(c.abstract_omitted?'（有省略）':'')+'；'+statusWord(c.actual_status)+'；实际新边 '+c.actual_new_edges.length+(c.actual_omitted?'（有省略）':''),c.actual_status==='observed_new_branch'?'good':'muted'));cb.append(item);}
 if(v.candidates_omitted)cb.append(element('small','省略 '+v.candidates_omitted+' 个候选；完整记录请用CLI或已存证据。','muted'));
 const bb=$('guided-branches');for(const b of v.branches){const item=element('div','','evidence');item.append(element('strong',locLabel(b.locator)),element('p','静态：'+statusWord(b.static?.analysis_status)+'（'+(b.static?.scope||'假设未知')+'）；实际：'+statusWord(b.finite_status)+' · 次数 '+b.actual_count+' · 未知案例 '+b.unknown_cases,b.actual_count?'good':'muted'));const go=button('定位实际定义 / 同源节点',()=>evidenceLocate({kind:'branch',manifest_sha256:v.manifest_sha256,locator:b.locator}),'secondary');go.dataset.guidedBranch=JSON.stringify(b.locator);item.append(go);bb.append(item);}
 if(v.branches_omitted)bb.append(element('small','另有 '+v.branches_omitted+' 条检查边未显示；不能推断不可达。','muted'));
 const tb=$('guided-target-issues');tb.append(element('p',v.target_status==='exact_matching_case_evidence'?'同一独立批准目标的实际案例证据':'独立目标未匹配或观测未知；不推断通过。','notice'));
 for(const r of v.independent_target_counterexamples)tb.append(element('div',r.case+'：'+(r.first_issue_json??'完整值未提供，见实际证据'),'bad'));
 for(const r of v.faults)tb.append(element('p','实际错误（非目标必然失败）：'+r.case+' · '+r.code+' · '+(r.path||''),'bad'));
}
function renderRepair(r){const p=$('repair-items'),q=$('repair-preview-evidence');p.replaceChildren();q.replaceChildren();text('repair-workbench-status',r?statusWord(r.status)+(r.reason?' · '+r.reason:''):'无同版本修复建议；不能从分支或未知自动猜业务意图。');
 if(!r||r.status==='unknown'){if(r?.message)p.append(element('p',r.message,'notice'));return;}
 if(!r.suggestion)return;const s=r.suggestion,a=s.anchor;
 p.append(element('p','真实反例 journal '+r.journal_sha256.slice(0,12)+'…；'+a.definition_id+' · 源 '+a.relative_path.join('/')+'；checked PC '+s.checked_anchor.record_pc,'bad'));
 p.append(button('在图上定位修复建议',()=>evidenceLocate({kind:'repair'}),'secondary'));
 p.append(element('p','候选仅供审阅；不改独立目标，不生成提交token。','notice'));
 const details=element('details');details.append(element('summary','具体源 delta 和真实候选影响'),element('pre',r.delta_json??'完整 delta 未显示'),element('pre',r.actual_preview_json??'完整预览未显示'));q.append(details);
}
$('guided-run').addEventListener('click',()=>action(async()=>{const ids=Array.from($('guided-leaves').children).map(l=>l.children[0]).filter(x=>x.checked).map(x=>Number(x.dataset.guidedLeaf));if(ids.length<(evidenceContext?.guided?.minimum_selection??1))throw Error('选择不足：仅能使用本机明确授权的维度。');const x=await post('/api/explore-guided',{pin:ui.pin,leaf_ids:ids});if(JSON.stringify(x.program)!==JSON.stringify(ui.pin))throw Error('执行属于不同程序');evidenceViews.push(x.view);setOptions($('guided-record'),evidenceViews.map((v,i)=>({id:String(i),label:(v.entry||'证据')+' · '+statusWord(v.status)})));$('guided-record').value=String(evidenceViews.length-1);renderGuided(x.view);show('guided-run',x.remaining_runs>0);feedback('真实有界候选运行已返回；未修改程序与批准目标。',true);}));
$('guided-record').addEventListener('change',()=>renderGuided(evidenceViews[Number($('guided-record').value)]));
$('repair-diagnose').addEventListener('click',()=>action(async()=>{const x=await post('/api/repair-diagnose',{pin:ui.pin,evidence_id:Number($('repair-input').value)});if(JSON.stringify(x.program)!==JSON.stringify(ui.pin))throw Error('修复建议属于不同版本');renderRepair(x.repair);feedback('已使用真实单次反例生成建议；未执行程序或发布。',true);}));
$('refresh').addEventListener('click',()=>action(refresh));$('modules-next').addEventListener('click',()=>action(more));$('entry-open').addEventListener('click',()=>action(async()=>{ui.callBack=[];await selectFunction(ui.session.entry);}));$('back-call').addEventListener('click',()=>action(async()=>{const prev=ui.callBack.pop();if(prev){await selectFunction(prev.id);if(prev.anchor)await inspectAnchor(prev.anchor);else{const ref=ui.semanticRows.find(x=>JSON.stringify(x.relative_path)===JSON.stringify(prev.path));if(ref)await chooseSemantic(JSON.stringify(prev.path));}}}));
$('delta-form').addEventListener('submit',e=>{e.preventDefault();action(previewDelta);});for(const id of ['new-port','type-from','default-literal'])$(id).addEventListener('input',clearPreview);
$('commit-delta').addEventListener('click',()=>action(async()=>{if(!ui.preview||!ui.session.allow_commit)return;const target=ui.fn;let x;try{x=await post('/api/commit',{...ui.preview.form,preview_token:ui.preview.token});}catch(err){ui.preview=null;show('commit-delta',false);text('preview-summary','实际提交门禁拒绝；当前图和版本未由此请求改变。详见诊断。');throw err;}await refresh();if(ui.defs.some(r=>r.id===target))await selectFunction(target);feedback('已通过真实独立验收并提交新版本 '+x.program.revision,true);}));
for(const k of Object.keys(CHANGE_SECTIONS))$('changes-'+k).addEventListener('click',()=>action(()=>showChanges(k)));
$('changes-select-current').addEventListener('change',()=>action(()=>showChanges(ui.changeSection||'definitions')));
$('module-prev').addEventListener('click',()=>action(async()=>{ui.modulePage--;renderNavigation();}));
$('module-page-next').addEventListener('click',()=>action(async()=>{ui.modulePage++;renderNavigation();}));
$('function-prev').addEventListener('click',()=>action(async()=>{ui.functionPage--;renderFunctions();}));
$('function-next').addEventListener('click',()=>action(async()=>{ui.functionPage++;renderFunctions();}));
$('definition-filter').addEventListener('input',()=>action(async()=>{ui.filter=$('definition-filter').value;ui.functionPage=0;renderFunctions();}));
$('definition-jump').addEventListener('click',()=>action(jumpExact));
$('references-in').addEventListener('click',()=>action(()=>openReferences('incoming')));
$('references-out').addEventListener('click',()=>action(()=>openReferences('outgoing')));
$('wire-cancel').addEventListener('click',()=>action(async()=>{clearPreview();resetWire();feedback('连接选择已取消；源没有变化。',true);}));
async function executeCurrent(){
 if(!ui.session?.allow_run)return;
 const budget=ui.session.run_fixed_budget?null:Number($('run-budget').value);
 if(budget!==null&&(!Number.isInteger(budget)||budget<1||budget>200000))throw Error('运行预算须为1至200000。');
 text('run-status','正在实际运行固定版本 '+ui.pin.revision+'…');text('run-result','');text('run-value','');
 try {
   const x=await post('/api/run',{pin:ui.pin,args_json:$('run-args').value,budget});
   if(JSON.stringify(x.program)!==JSON.stringify(ui.pin))throw Error('执行版本与当前页面不一致。');
   text('run-status',x.ok?'运行命令成功'+(x.steps==null?'':' · '+x.steps+' 步')+'。业务目标尚须独立检查。':'运行未成功：详见真实 CLI 错误。');
   text('run-value',x.value_json??'（无成功返回值）');text('run-result',x.result_json);if(typeof rememberBranchRun==='function')rememberBranchRun(x); // raw exact server JSON, never parse into Number
 } catch(e){text('run-status','运行请求被拒绝：'+e.message);throw e;}
}
$('run-current').addEventListener('click',()=>action(executeCurrent));
action(refresh);
