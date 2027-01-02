'use strict';
const el=id=>document.getElementById(id);
const state={token:null,program:null,currentPinFilename:null,canCommit:false,halted:false,definition:null,node:null,preview:null,ticket:null,defsCursor:0,nodesCursor:0,graphRows:[],graphTotal:0,graphDetail:true,graphButtons:new Map(),highlightPort:null,graphWindowStart:0,notesEnabled:false,noteEditable:false,notePin:null,noteOffset:0,noteSelected:null,clipboard:null,pasteTarget:null,pasteInputs:[],comparator:null,callTrail:[],siteDraft:null,siteRows:[],branchContext:null,branchCatalog:null,branchDomain:[],branchGeneration:0,branchResultGeneration:null,flowContext:null,flowCatalog:null,flowIntent:null,flowRows:[],flowGeneration:0,flowResult:null,flowResultGeneration:null};
const pretty=x=>JSON.stringify(x,null,2);
function out(id,x){el(id).textContent=typeof x==='string'?x:pretty(x);}
function status(x){out('status',x);}
function item(parent,label,fn,cls=''){const b=document.createElement('button');b.textContent=label;b.className=cls;b.addEventListener('click',()=>execute(fn));parent.appendChild(b);return b;}
function option(parent,value,label){const x=document.createElement('option');x.value=String(value);x.textContent=label;parent.appendChild(x);}
function version(){out('version','本机构建 · revision '+state.program.revision+' · '+state.program.store_id+(state.canCommit?' · 可以审核提交':' · 仅预览'));}
function displayPin(){out('pin-filename',state.currentPinFilename||'');out('pin-hint',state.currentPinFilename?'真实后继 Pin 文件（位于本次启动的会话目录，可选择复制）：':'已选择原 Pin；新提交后此处显示实际后继文件名。');}
function reset(){state.preview=null;state.ticket=null;el('review').disabled=true;el('confirm').disabled=true;out('proposal','未审核新提案');}
async function api(path,body){const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json','X-Editor-Token':state.token},body:JSON.stringify(body)});const x=await r.json();if(!x.ok){if(x.halted){state.halted=true;reset();}throw Error((x.code||'E_UI')+': '+(x.error||'拒绝')+(x.do_not_retry?'。会话已停止；不要重试。':''));}return x;}
const query=(action,args={})=>api('/api/query',{action,...args});
let busy=false,generation=0;
async function execute(fn){if(busy||state.halted)return;busy=true;try{await fn();}catch(e){if(state.branchContext){out('branch-status',e.message);branchReady();}else if(state.flowContext){out('flow-status',e.message);flowReady();}else status(e.message);}finally{busy=false;}}
async function invalidate(){reset();await api('/api/invalidate',{});}
async function definitions(clear=false){if(clear){el('definitions').replaceChildren();state.defsCursor=0;}if(state.defsCursor===null)return;const x=await query('definitions',{cursor:state.defsCursor});for(const d of x.definitions)item(el('definitions'),(d.app_owned?'':'锁定库 · ')+d.definition_id,()=>browseDefinition(d.definition_id),d.app_owned?'':'locked');state.defsCursor=x.next_cursor;el('more').disabled=x.next_cursor===null;}
async function openDefinition(f){await invalidate();state.definition=f;state.node=null;clearPaste();clearComparator();clearSiteDraft();state.nodesCursor=0;state.graphRows=[];state.graphWindowStart=0;state.graphButtons=new Map();state.highlightPort=null;el('graph-search').value='';el('nodes').replaceChildren();el('connected-graph').replaceChildren();out('graph-count','正在读取当前定义图');out('node-detail','请选择表达式');el('expression-graph').replaceChildren();el('child-index').replaceChildren();out('definition-title',f);
 const p=await query('ports',{definition_id:f});
 el('ports').replaceChildren();el('copy-port').replaceChildren();el('note-port').replaceChildren();
 for(const z of p.ports){const s=document.createElement('button');s.className='port';s.textContent=z.abi_name+' : '+z.type+' · '+z.port_identity;s.addEventListener('click',()=>{state.highlightPort=state.highlightPort===z.port_identity?null:z.port_identity;markGraph();});el('ports').appendChild(s);if(z.type==='i64')option(el('copy-port'),z.port_identity,z.abi_name+' · '+z.port_identity);option(el('note-port'),z.port_identity,z.abi_name+' · '+z.port_identity);}
 el('calls').replaceChildren();out('call-count','正在读取当前定义的静态调用表');
 try{
  const r=await query('refs',{definition_id:f});
  out('call-count',r.calls.length+' 处静态调用；闭包 '+r.closures.length+'，动态 '+r.dynamic.length+'，类型引用 '+r.type_refs.length+(r.next_cursor!=null?'；未完整显示':'')+'。不是实际执行次数。');
  for(const c of r.calls){
   const card=document.createElement('div');card.className='call-card';
   const label=document.createElement('div');label.textContent=c.module+' · '+c.owner;card.appendChild(label);
   item(card,'调用节点 '+c.call_node_id,()=>followCall(c.call_node_id,c.owner,f,c.old_node_sha,'reverse'),'graph-target');
   for(const e of c.evaluation_edges){const row=document.createElement('div');row.className='call-edge';row.textContent=(e.evaluation_index+1)+'. '+e.argument_node_id+' → '+e.name+' ('+e.port_identity+')';card.appendChild(row);}
   el('calls').appendChild(card);
  }
  if(r.closures.length||r.dynamic.length||r.type_refs.length){const p=document.createElement('p');p.className='graph-note';p.textContent='另有闭包/动态/类型引用；以上只显示真实静态调用。';el('calls').appendChild(p);}
 }catch(e){if(!e.message.startsWith('E_BUDGET:'))throw e;out('calls','调用表超出原有有界查询，未完整显示；不能从不完整列表批准签名。');out('call-count','原查询超出预算；未知完整调用数量。');}
 await nodes();await notesRefresh(true);
}
function sameProgram(a,b){return a&&b&&a.store_id===b.store_id&&a.revision===b.revision&&a.snapshot_sha256===b.snapshot_sha256&&a.source_sha256===b.source_sha256&&a.source_schema===b.source_schema;}
function renderTrail(){
 el('call-back').disabled=!state.callTrail.length||state.halted;
 el('call-navigation').replaceChildren();
 if(!state.callTrail.length){out('call-navigation','尚未沿调用跳转。');return;}
 // Each row is an independently verified static edge, not a runtime trace.
 for(const p of state.callTrail){
  const l=document.createElement('span');l.className='call-step';l.textContent=p.link.owner+' · '+p.link.node_id+' → '+p.link.target+(p.direction==='reverse'?'（从调用表反查）':'');el('call-navigation').appendChild(l);
 }
}
function clearTrail(){state.callTrail=[];renderTrail();}
async function browseDefinition(f){clearTrail();await openDefinition(f);}
async function followCall(n,owner,target,hash,direction){
 if(state.callTrail.length>=16)throw Error('调用定位最多保留 16 级；可返回或从定义树重新开始');
 if(direction==='forward'&&state.definition!==owner||direction==='reverse'&&state.definition!==target)throw Error('当前定义已变；重新读取调用');
 await invalidate();
 const x=await query('call-link',{node_id:n,expected_owner:owner,expected_target:target,expected_node_sha:hash});
 if(!sameProgram(x.program,state.program)||x.link.node_id!==n||x.link.owner!==owner||x.link.target!==target||x.link.node_sha!==hash)throw Error('原调用身份未确认');
 const prev={definition:state.definition,node_id:direction==='forward'?n:state.node?.node_id||null,program:state.program,link:x.link,direction};
 state.callTrail.push(prev);renderTrail();
 if(direction==='forward'){await openDefinition(target);status('已到被调用定义；可返回原调用节点。');}
 else{await openDefinition(owner);await openNode(n);status('已到真实调用节点；可返回原调用表。');}
}
async function returnCall(){
 const p=state.callTrail.at(-1);if(!p)return;
 if(!sameProgram(p.program,state.program)){clearTrail();throw Error('程序版本已更新，旧调用定位不可复用');}
 await invalidate();
 // Reconfirm the actual link with the original current-Pin queries before returning.
 const x=await query('call-link',{node_id:p.link.node_id,expected_owner:p.link.owner,expected_target:p.link.target,expected_node_sha:p.link.node_sha});
 if(!sameProgram(x.program,state.program))throw Error('原版本不一致');
 await openDefinition(p.definition);
 if(p.node_id){await openNode(p.node_id);if(state.node.definition_id!==p.definition)throw Error('原定位所属定义不一致');}
 state.callTrail.pop();renderTrail();status('已返回原定位；程序未修改。');
}
function markGraph(){
 const term=el('graph-search').value.toLowerCase().trim();
 for(const row of state.graphRows){const node=state.graphButtons.get(row.node_id);if(!node)continue;const selected=state.node&&state.node.node_id===row.node_id;const hit=(term&&([row.node_id,row.label,row.call_target,row.input_port_id].filter(Boolean).join(' ').toLowerCase().includes(term)))||(state.highlightPort&&row.input_port_id===state.highlightPort);node.className='graph-pick'+(selected?' selected':'')+(hit?' highlight':'');}
}
function renderConnected(){
 el('connected-graph').replaceChildren();state.graphButtons=new Map();
 const paths=new Map(state.graphRows.map(n=>[JSON.stringify(n.path),n]));const descendants=new Map();const roots=[];
 for(const n of state.graphRows){let parent=null;for(let i=n.path.length-1;i>=0;i--){const p=paths.get(JSON.stringify(n.path.slice(0,i)));if(p){parent=p;break;}}if(parent){if(!descendants.has(parent.node_id))descendants.set(parent.node_id,[]);descendants.get(parent.node_id).push(n);}else roots.push(n);}
 function render(n){
  const li=document.createElement('li');li.className='connected-node';
  const card=document.createElement('div');card.className='node-card';
  const btn=item(card,(n.label||n.kind)+' · '+n.node_id,()=>openNode(n.node_id),'graph-pick');state.graphButtons.set(n.node_id,btn);
  if(n.input_port_id){const link=document.createElement('span');link.className='graph-link';link.textContent='输入 '+n.input_port_id+' → 引用';card.appendChild(link);}
  if(n.argument_port_id){const link=document.createElement('span');link.className='graph-link';link.textContent='实参 → '+n.argument_port_id;card.appendChild(link);}
  if(n.call_target)item(card,'跳到 '+n.call_target,()=>followCall(n.node_id,state.definition,n.call_target,n.node_sha,'forward'),'graph-target');
  li.appendChild(card);
  const kids=descendants.get(n.node_id)||[];if(kids.length){const ul=document.createElement('ul');ul.className='connected-children';for(const k of kids)ul.appendChild(render(k));li.appendChild(ul);}
  return li;
 }
 const graph=document.createElement('ul');graph.className='connected-root';for(const r of roots)graph.appendChild(render(r));el('connected-graph').appendChild(graph);markGraph();
 out('graph-count','本窗口 '+state.graphRows.length+' 个真实节点；定义总计 '+state.graphTotal+'；'+(state.nodesCursor===null?'已到末页':'还有后续节点')+(state.graphWindowStart?'（前页已收起）':'')+(state.graphDetail?'':'；定义过大，仅显示稳定节点类型与路径'));
}
async function nodes(){
 if(state.nodesCursor===null)return;
 if(state.graphRows.length>=240){state.graphRows=[];state.graphWindowStart=state.nodesCursor;el('nodes').replaceChildren();}
 const x=await query('graph-page',{definition_id:state.definition,cursor:state.nodesCursor});state.graphDetail=x.semantic_labels_available;state.graphTotal=x.total;
 for(const n of x.node_rows){state.graphRows.push(n);item(el('nodes'),n.node_id+' · '+(n.label||n.kind)+' · '+pretty(n.path),()=>openNode(n.node_id));}
 state.nodesCursor=x.next_cursor;el('more-nodes').disabled=x.next_cursor===null;el('more-nodes').textContent=state.graphRows.length>=240?'打开下一窗口':'更多节点';renderConnected();
}
function expressionTree(value){const tree=document.createElement('div');tree.className='graph-node';const label=document.createElement('span');label.className='graph-label';label.textContent=value&&typeof value==='object'?(value.name||value.op||'图')+(value.id?' · '+value.id:'')+(value.op==='const'?' · 常量':''):String(value);tree.appendChild(label);if(value&&Array.isArray(value.args)){const branch=document.createElement('div');branch.className='graph-children';for(const child of value.args)branch.appendChild(expressionTree(child));tree.appendChild(branch);}return tree;}
async function openNode(n){await invalidate();const q=await query('node',{node_id:n});state.node=q.node;clearPaste();clearComparator();clearSiteDraft();clipboardButtons();markGraph();out('node-detail',q.exact_node_text||state.node);el('expression-graph').replaceChildren(expressionTree(state.node.value));el('child-index').replaceChildren();for(const [i,v] of ((state.node.value&&state.node.value.args)||[]).entries())option(el('child-index'),i,pretty(v));}
async function showPreview(path,b){reset();const g=generation;const p=await api(path,b);if(g!==generation){await api('/api/invalidate',{});return;}state.preview=p.preview_id;out('proposal',p);el('review').disabled=!p.commit_available;status('静态候选已检查；独立运行规则尚未执行。');}
async function expression(kind){if(!state.node)throw Error('先选图节点');const b={node_id:state.node.node_id,kind,child_index:Number(el('child-index').value)};if(kind==='binary_child')b.operator=el('operator').value;await showPreview('/api/expression-preview',b);}
async function signature(){if(!state.definition)throw Error('先选函数');const b={definition_id:state.definition,new_port:el('port-name').value,display_index:Number(el('display-index').value),kind:el('recipe-kind').value};if(b.kind==='literal')b.literal=el('literal').value;else b.source_port_id=el('copy-port').value;if(el('use-leaf').checked){if(!state.node)throw Error('请选择真实叶节点');b.body_leaf_id=state.node.node_id;}await showPreview('/api/signature-preview',b);}
async function review(){if(!state.preview)return;const g=generation;const x=await api('/api/review',{preview_id:state.preview});if(g!==generation){await api('/api/invalidate',{});return;}state.ticket=x.ticket;el('confirm').disabled=false;status('已审核精确提案；尚未提交。');}
async function confirm(){if(!state.ticket)return;const t=state.ticket;reset();const x=await api('/api/confirm',{ticket:t});state.program=x.program;state.currentPinFilename=x.next_pin_filename||null;clearTrail();state.clipboard=null;clearPaste();out('clipboard-status','程序版本已更新；如需粘贴，请重新复制。');clipboardButtons();version();displayPin();const f=state.definition;if(f)await openDefinition(f);status('原独立规则通过 '+x.gate_cases+' 项；当前新版本 '+x.program.revision);}
async function start(){const x=await (await fetch('/api/session')).json();state.token=x.token;state.program=x.program;state.currentPinFilename=x.current_pin_filename||null;state.canCommit=x.commit_available;state.halted=x.halted;state.notesEnabled=x.notes_enabled;state.noteEditable=x.note_edit_available;version();displayPin();if(x.mode==='source-local-flow-observation'){state.flowContext=x.flow_context;el('regular-studio').hidden=true;el('flow-panel').hidden=false;flowSetup();return;}if(x.mode==='source-local-branch-observation'){state.branchContext=x.branch_context;el('regular-studio').hidden=true;el('branch-panel').hidden=false;branchSetup();return;}noteButtons();clipboardButtons();comparatorButtons();siteButtons();renderTrail();await definitions(true);}
const comparatorNames={eq:'等于 (=)',ne:'不等于 (≠)',lt:'小于 (<)',le:'小于等于 (≤)',gt:'大于 (>)',ge:'大于等于 (≥)'};
const modelLabels={ORIGINAL_APPROVED_CASE_OBSERVED:'原已接受规则真实观察',PREDICTED_REACHABLE_NOT_EXECUTED:'模型预测可达，尚未执行',MODEL_UNSAT_ENUMERATED_NORMAL_RETURN_FORMULAS:'已枚举正常返回公式 UNSAT（仅此范围）',UNKNOWN:'预算或证据不足，未知'};
function brText(parent,text,cls=''){const e=document.createElement('div');e.textContent=String(text);e.className=cls;parent.appendChild(e);return e;}
function brValues(v){return Object.entries(v||{}).map(([k,x])=>k+'='+String(x)).join('，');}
function brPath(parent,rows){
 for(const e of rows||[]){const a=e.anchor;brText(parent,'#'+e.seq+' · '+a.definition_id+' · '+a.node_id+' · '+(e.condition?'真':'假')+' · 上下文 '+e.context,'branch-step');}
}
function branchReady(){
 const valid=state.branchCatalog&&state.branchDomain.every(z=>z.type==='i64'?z.min.value!==''&&z.max.value!=='':z.falseBox.checked||z.trueBox.checked);
 el('branch-observe').disabled=!valid||state.halted;el('branch-search').disabled=!valid||state.halted||!el('branch-confirm').checked;
}
function branchSetup(){
 out('branch-root','当前原检查入口：'+state.branchContext.entry+'；只读模式');
 el('branch-domain').replaceChildren();state.branchDomain=[];
 for(const p of state.branchContext.ports){
  const row=document.createElement('div');row.className='branch-row';brText(row,p.id+' · '+p.type);
  const z={id:p.id,type:p.type};
  if(p.type==='i64'){
   for(const key of ['min','max']){const label=document.createElement('label');label.textContent=key==='min'?'最小值':'最大值';const i=document.createElement('input');i.type='text';i.value='';label.appendChild(i);row.appendChild(label);z[key]=i;i.addEventListener('input',branchDomainChanged);}
  }else{
   for(const [key,txt]of [['falseBox','假 false'],['trueBox','真 true']]){const label=document.createElement('label');label.textContent=txt;const i=document.createElement('input');i.type='checkbox';i.checked=false;label.appendChild(i);row.appendChild(label);z[key]=i;i.addEventListener('change',branchDomainChanged);}
  }
  el('branch-domain').appendChild(row);state.branchDomain.push(z);
 }
 el('branch-confirm').addEventListener('change',branchReady);
 el('branch-trace-limit').addEventListener('input',branchDomainChanged);branchReady();
}
function branchDomainChanged(){state.branchGeneration++;el('branch-confirm').checked=false;out('branch-status','输入范围已改变；须明确再次观察。下方如有结果，是此前范围的报告。');if(state.branchResultGeneration!==null)out('branch-result-freshness','旧范围结果：当前输入已更改；下方不代表现在选择的范围。');branchReady();}
async function branchCatalog(){
 if(!state.branchContext)throw Error('请使用只读分支观察会话');
 el('branch-confirm').checked=false;state.branchCatalog=null;state.branchGeneration++;branchReady();
 const x=await api('/api/branch-catalog',{});if(!sameProgram(x.program,state.program)||x.execution_performed!==false)throw Error('原静态目录身份未确认');
 state.branchCatalog=x;el('branch-catalog-list').replaceChildren();
 for(const a of x.catalog.branches)brText(el('branch-catalog-list'),a.definition_id+' · '+a.node_id+' · checked PC '+a.checked_pc,'branch-step');
 for(const id of ['branch-actual','branch-model','branch-model-list','branch-witness'])el(id).replaceChildren();state.branchResultGeneration=null;out('branch-result-freshness','当前没有实际观察报告。');
 out('branch-status','静态目录 '+x.catalog.branches.length+' 处；未执行程序、未搜索。');out('branch-evidence','原报告目录（本会话内）：'+x.evidence_directory);branchReady();
}
async function branchObserve(search){
 if(!state.branchCatalog||!state.branchContext)throw Error('先读取静态目录');
 if(search&&!el('branch-confirm').checked)throw Error('必须明确同意这一次新见证实际运行');
 const domain={};
 for(const z of state.branchDomain)domain[z.id]=z.type==='i64'?{min:z.min.value,max:z.max.value}:{values:[...(z.falseBox.checked?[false]:[]),...(z.trueBox.checked?[true]:[])]};
 const b={catalog_token:state.branchCatalog.catalog_token,domain,trace_limit:Number(el('branch-trace-limit').value)};
 if(search)b.confirm_one_witness=true;el('branch-confirm').checked=false;branchReady();
 out('branch-status',search?'原工具搜索一次中，可能运行一个新输入；不会提交。':'原独立规则观察中；不会搜索新输入。');
 const g=state.branchGeneration;let x;
 try{x=await api(search?'/api/branch-search':'/api/branch-observe',b);}
 catch(e){if(!state.halted&&g!==state.branchGeneration){out('branch-status','此前范围的请求未完成：'+e.message+'；当前输入已更改，须明确再次观察。');branchReady();return;}throw e;}
 if(!sameProgram(x.program,state.program)||x.database_write!==false||x.approval_granted!==false)throw Error('原只读观察未确认');
 const stale=g!==state.branchGeneration;state.branchResultGeneration=g;branchRender(x,domain,stale);branchReady();
}
function branchRender(x,domain,stale=false){
 for(const id of ['branch-actual','branch-model','branch-model-list','branch-witness'])el(id).replaceChildren();
 const actual=el('branch-actual');out('branch-result-freshness',stale?'旧范围结果：当前输入已更改；下方是此前已送交的原范围，不代表现在选择的范围。':'当前范围结果：本次明确输入及轨迹上限。');brText(actual,(stale?'本报告旧范围：':'本报告输入范围：')+pretty(domain)+' · 轨迹上限 '+x.trace_limit);brText(actual,'原规则实际观察 '+x.actual_cases.length+' 个；独立分支参考本面板未提供。');
 for(const c of x.actual_cases){
  const row=document.createElement('div');row.className='branch-case';brText(row,c.case_id+' · '+c.status);
  if(c.status==='VERIFIED_COMPLETE'){brText(row,brValues(c.args)+' → '+String(c.actual_value)+' · 原规则结果核对 '+(c.original_gate_case_result_verified?'通过':'未确认')+' · '+c.actual_steps+' 步');brPath(row,c.branches);}
  else brText(row,'实际证据不完整：'+(c.reason||'未知'));
  brText(row,'独立分支参考：'+c.independent_reference.status);actual.appendChild(row);
 }
 const m=el('branch-model');brText(m,'预测状态：'+x.prediction.status+'；'+(x.prediction.reason||''));brText(m,'模型不是实际覆盖，未证明全部输入。');
 for(const [k,v]of Object.entries(x.model_class_counts))brText(m,(modelLabels[k]||k)+'：'+v);
 const cov=x.branch_sequence_coverage;if(cov)brText(m,'原完整序列 '+cov.original_complete_sequences+'；新未批准完整序列 '+cov.new_unapproved_complete_sequences+'；其余仍未知。');
 for(const [i,c]of x.model_classes.entries())brText(el('branch-model-list'),'模型 '+(i+1)+' · '+(modelLabels[c.status]||c.status)+' · '+c.branch_sequence.map(z=>z[0]+' PC'+z[1]+':'+(z[3]?'真':'假')).join(' → '));
 const w=x.new_witness,d=el('branch-witness');
 if(!w)brText(d,'没有新实际见证。');
 else if(w.status==='VERIFIED_COMPLETE'){
  brText(d,brValues(w.args)+' → '+String(w.actual_value)+' · '+w.actual_steps+' 步');brText(d,'新见证未批准；独立参考 '+w.independent_reference.status+'。原图与独立 IR '+(w.actual_source_ir_agreement?'一致':'未确认')+'。');brPath(d,w.branches);
 }else brText(d,'新见证证据未知：'+(w.reason||w.status)+'；未批准。');
 out('branch-status',x.status+(stale?' · 旧范围结果；当前输入已更改，须明确再次观察。程序没有修改。':' · 观察完成；程序没有修改。'));out('branch-evidence','原完整报告目录（本会话内）：'+x.evidence_directory);
}
function flowText(parent,v,cls=''){const e=document.createElement('div');e.textContent=String(v);e.className=cls;parent.appendChild(e);return e;}
function flowReady(){
 const can=!!(state.flowCatalog&&!state.halted);el('flow-load').disabled=!(can&&el('flow-file').files?.length===1);
 const mapped=state.flowIntent&&state.flowRows.length===state.flowIntent.roles.length&&state.flowRows.every(z=>z.control.value)&&new Set(state.flowRows.map(z=>z.control.value)).size===state.flowRows.length;
 el('flow-compare').disabled=!(can&&mapped&&el('flow-confirm').checked);el('flow-case').disabled=!(state.flowResult&&state.flowResult.actual_cases.length);
}
function flowChanged(){state.flowGeneration++;el('flow-confirm').checked=false;out('flow-status','独立目标连接或观察范围已改变；须明确再次对照。');if(state.flowResultGeneration!==null)out('flow-freshness','旧目标结果：当前输入已更改，下方仍是此前明确的目标及范围。');flowReady();}
function flowClearIntent(){state.flowIntent=null;state.flowRows=[];el('flow-mapping').replaceChildren();el('flow-intent-view').replaceChildren();out('flow-intent-digest','尚未提供独立 intent。');flowChanged();}
function flowSetup(){
 out('flow-root','当前原检查入口：'+state.flowContext.entry+'；严格只读流程模式');
 el('flow-file').addEventListener('change',flowClearIntent);el('flow-trace-limit').addEventListener('input',flowChanged);el('flow-confirm').addEventListener('change',flowReady);
 el('flow-case').addEventListener('change',flowRenderCase);flowReady();
}
function flowAnchorLabel(a){return a.caller_module+' · '+a.caller+' → '+a.callee+' · '+a.node_id+' · '+a.boundary;}
function flowStatic(conflicts=new Set(),mapping={}){
 const parent=el('flow-static');parent.replaceChildren();
 if(!state.flowCatalog)return;
 const roles=Object.fromEntries(Object.entries(mapping).map(([k,a])=>[a.node_id,k]));
 for(const a of state.flowCatalog.catalog.anchors){const role=roles[a.node_id];flowText(parent,(role?role+' · ':'')+flowAnchorLabel(a),conflicts.has(a.node_id)?'flow-site flow-conflict':'flow-site');}
}
async function flowCatalog(){
 state.flowCatalog=null;flowClearIntent();state.flowResult=null;state.flowResultGeneration=null;el('flow-case').replaceChildren();el('flow-reference-view').replaceChildren();el('flow-hierarchy').replaceChildren();out('flow-result-summary','尚未实际比较。');out('flow-freshness','当前没有实际对照结果。');
 const x=await api('/api/flow-catalog',{});if(!sameProgram(x.program,state.program)||x.execution_performed!==false)throw Error('原静态调用目录未确认');
 state.flowCatalog=x;flowStatic();out('flow-status','实际静态调用点 '+x.catalog.anchors.length+'；未执行程序。');out('flow-evidence','原完整报告目录（本会话内）：'+x.evidence_directory);flowReady();
}
async function flowLoad(){
 if(!state.flowCatalog||el('flow-file').files?.length!==1)throw Error('先读静态目录，再选择独立目标文件');
 const file=el('flow-file').files[0];if(file.size>65536)throw Error('独立目标文件最多 64 KiB');
 flowClearIntent();const g=state.flowGeneration;
 const text=await file.text();if(g!==state.flowGeneration)return;
 const x=await api('/api/flow-intent',{catalog_token:state.flowCatalog.catalog_token,intent_text:text});
 if(g!==state.flowGeneration)return;
 if(!sameProgram(x.program,state.program))throw Error('原当前版本不一致');
 state.flowIntent=x;out('flow-intent-digest','你提供的独立目标文本 SHA-256：'+x.intent_text_sha256);
 for(const [cid,c]of Object.entries(x.cases)){const row=document.createElement('div');row.className='flow-target';flowText(row,cid);flowText(row,'明确要求次数：'+Object.entries(c.counts).map(([r,v])=>r+'='+v).join('，'));for(const [a,b]of c.relations)flowText(row,a+' 返回 → '+b+' 启动（独立期望）');el('flow-intent-view').appendChild(row);}
 for(const role of x.roles){
  const row=document.createElement('label');row.className='flow-role';row.textContent=role+' → 当前真实调用点';const control=document.createElement('select');option(control,'','明确选择，不猜');
  for(const a of state.flowCatalog.catalog.anchors)option(control,a.node_id,flowAnchorLabel(a));
  control.value='';control.addEventListener('change',flowChanged);row.appendChild(control);el('flow-mapping').appendChild(row);state.flowRows.push({role,control});
 }
 out('flow-status','独立目标已取得；'+x.roles.length+' 个角色均须明确选择实际调用点。没有执行。');flowReady();
}
async function flowCompare(){
 if(el('flow-compare').disabled||!state.flowIntent||!el('flow-confirm').checked)throw Error('每个角色需明确连到当前调用点，并确认只读对照');
 const g=state.flowGeneration;const map=state.flowRows.map(z=>{const a=state.flowCatalog.catalog.anchors.find(a=>a.node_id===z.control.value);return {role:z.role,node_id:a.node_id,node_sha256:a.node_sha256};});
 const b={catalog_token:state.flowCatalog.catalog_token,intent_token:state.flowIntent.intent_token,mapping:map,trace_limit:Number(el('flow-trace-limit').value),confirm_readonly_compare:true};
 el('flow-confirm').checked=false;flowReady();out('flow-status','原独立流程对照中；不批准目标，不修改程序。');
 let x;try{x=await api('/api/flow-compare',b);}catch(e){if(!state.halted&&g!==state.flowGeneration){out('flow-status','此前目标请求未完成：'+e.message+'；当前输入已更改。');flowReady();return;}throw e;}
 if(!sameProgram(x.program,state.program)||x.database_write!==false||x.approval_granted!==false)throw Error('原只读流程身份未确认');
 const stale=g!==state.flowGeneration;state.flowResult=x;state.flowResultGeneration=g;out('flow-freshness',stale?'旧目标结果：当前输入已更改；下方不是现在选择的目标。':'当前明确目标的实际对照结果。');
 out('flow-result-summary',x.status+' · '+x.actual_cases.length+' 个原规则案例 · 未批准目标/未修改程序 · 轨迹上限 '+x.trace_limit+' · 独立目标 SHA '+x.intent_text_sha256+' · 原参考请求 SHA '+x.request_sha256);
 el('flow-case').replaceChildren();for(const c of x.actual_cases)option(el('flow-case'),c.case_id,c.case_id+' · '+c.status);
 if(x.actual_cases.length)el('flow-case').value=x.actual_cases[0].case_id;flowRenderCase();out('flow-status',x.status+(stale?' · 旧目标结果；当前输入已更改，须再次明确对照。':' · 原实际对照完成；程序没有修改。'));out('flow-evidence','原完整报告目录（本会话内）：'+x.evidence_directory);flowReady();
}
function flowRenderCase(){
 const r=state.flowResult;if(!r)return;const cid=el('flow-case').value,c=r.actual_cases.find(v=>v.case_id===cid);if(!c)return;
 const intent=r.expected_cases[cid],map=r.mapping,roles=Object.fromEntries(Object.entries(map).map(([k,a])=>[a.node_id,k]));const conflicts=new Set();
 const view=el('flow-reference-view');view.replaceChildren();flowText(view,cid+' · '+c.status);
 flowText(view,'原数值规则结果核对：'+(c.original_gate_case_result_verified?'通过':'未确认')+'；源与独立 IR：'+(c.actual_source_ir_agreement?'一致':'未确认')+'；实际事件 '+c.retained_events+'/'+c.total_events);
 for(const [role,count]of Object.entries(intent.counts)){
  const a=map[role],q=(c.occurrence_reference||[]).find(q=>q.node_id===a.node_id);if(q?.status==='CONFLICT')conflicts.add(a.node_id);
  flowText(view,role+' · '+a.node_id+' · 期望出现 '+count+' 次；实际 '+(q?q.actual:'未知')+' · '+(q?q.status:'UNKNOWN'),q?.status==='CONFLICT'?'flow-conflict':'flow-target');
 }
 for(const [a,b]of intent.relations){
  const left=map[a].node_id,right=map[b].node_id,q=(c.relation_reference||[]).find(v=>v.from===left&&v.to===right);
  if(q?.status==='CONFLICT'){conflicts.add(left);conflicts.add(right);}
  flowText(view,a+' '+left+' 返回 → '+b+' '+right+' 启动；实际 '+(q?'返回#'+(q.left_return_seq??'未知')+' → 启动#'+(q.right_activation_seq??'未知'):'未知')+' · '+(q?q.status:'UNKNOWN'),q?.status==='CONFLICT'?'flow-conflict':'flow-target');
 }
 flowStatic(conflicts,map);
 const h=el('flow-hierarchy');h.replaceChildren();
 if(!c.complete_validated_lifecycle){flowText(h,'实际生命周期不完整：'+(c.reason||'未知')+'；不生成虚构调用树。');return;}
 if(!c.hierarchy_complete_in_view)flowText(h,'界面显示前 '+c.hierarchy.length+' 个真实上下文，完整原报告含 '+c.hierarchy_total+' 个。');
 const parents=new Map(c.hierarchy.map(v=>[v.context,v.parent_context]));
 for(const v of c.hierarchy){let depth=0,p=v.parent_context;while(p!=null&&parents.has(p)&&depth<8){depth++;p=parents.get(p);}
  const a=v.site,id=a?.node_id,label=a?(roles[id]?roles[id]+' · ':'')+a.callee+' · '+id+' · '+a.boundary:v.definition;
  const row=flowText(h,label+' · context '+v.context+' · 启动#'+v.activation_seq+' → 返回#'+v.return_seq,'flow-site flow-depth-'+depth+(conflicts.has(id)?' flow-conflict':''));
 }
}
function siteButtons(){
 el('site-draft').disabled=!(state.definition&&!state.halted);
 el('site-preview').disabled=!(state.siteDraft&&!state.halted&&state.siteRows.length===state.siteDraft.static_call_count&&state.siteRows.every(z=>z.control.value&&(z.control.value!=='literal'||z.checked.checked)));
}
function clearSiteDraft(){
 state.siteDraft=null;state.siteRows=[];el('site-bindings').replaceChildren();out('site-status','每处必须明确选择，不自动填值。');siteButtons();
}
function siteChanged(){generation++;reset();siteButtons();execute(()=>api('/api/invalidate',{}));}
async function siteDraft(){
 if(!state.definition)throw Error('先选函数');
 clearSiteDraft();await invalidate();
 const b={definition_id:state.definition,new_port:el('port-name').value,display_index:Number(el('display-index').value),type:el('site-type').value};
 if(el('use-leaf').checked){if(!state.node)throw Error('请选择真实同型叶节点');b.body_leaf_id=state.node.node_id;}
 const g=generation;const x=await api('/api/signature-sites',b);
 if(g!==generation)return;
 if(!sameProgram(x.program,state.program)||x.design.definition_id!==state.definition||x.static_call_count!==x.binding_choices.length)throw Error('原完整调用草案不一致');
 state.siteDraft=x;
 for(const z of x.binding_choices){
  const row=document.createElement('div');row.className='site-card';const title=document.createElement('div');title.textContent=z.module+' · '+z.owner+' · '+z.call_node_id;row.appendChild(title);
  const site=x.sites.find(s=>s.call_node_id===z.call_node_id);if(!site)throw Error('原调用点缺失');
  const desc=document.createElement('small');desc.textContent='原实参 '+site.evaluation_edges.map(e=>e.argument_node_id+'→'+e.port_identity).join('，')+'（顺序保留）';row.appendChild(desc);
  const sel=document.createElement('select');option(sel,'','明确选择本处来源');option(sel,'literal','明确字面量');
  for(const p of z.matching_caller_formals)option(sel,'formal:'+p.port_id,p.abi_name+' · '+p.port_id+' · '+p.type);sel.value='';row.appendChild(sel);
  const ll=document.createElement('label');ll.textContent='字面量（'+z.literal_type+'）';const inp=document.createElement('input');inp.type='text';inp.value='';inp.disabled=true;inp.placeholder=z.literal_type==='i64'?'十进制整数':z.literal_type==='bool'?'true 或 false':z.literal_type==='unit'?'unit':'输入明确文字';ll.appendChild(inp);row.appendChild(ll);
  const checkLabel=document.createElement('label');checkLabel.textContent='确认这个字面量（文字也可以明确为空）';const ck=document.createElement('input');ck.type='checkbox';ck.checked=false;ck.disabled=true;checkLabel.appendChild(ck);row.appendChild(checkLabel);
  sel.addEventListener('change',()=>{inp.disabled=ck.disabled=sel.value!=='literal';ck.checked=false;siteChanged();});
  inp.addEventListener('input',()=>{ck.checked=false;siteChanged();});ck.addEventListener('change',siteChanged);
  el('site-bindings').appendChild(row);state.siteRows.push({id:z.call_node_id,control:sel,literal:inp,checked:ck});
 }
 out('site-status','原完整草案：'+x.static_call_count+' 处实际调用，必须分别明确来源；还没有预览或提交。');siteButtons();
}
async function sitePreview(){
 if(!state.siteDraft||el('site-preview').disabled)throw Error('每处实际调用都需明确来源');
 const d=state.siteDraft;const rows=state.siteRows.map(z=>z.control.value==='literal'?{call_node_id:z.id,kind:'literal',literal:z.literal.value,literal_confirmed:z.checked.checked}:{call_node_id:z.id,kind:'formal',port_id:z.control.value.slice(7)});
 await showPreview('/api/signature-sites-preview',{draft_id:d.draft_id,bindings:rows});
 out('site-status','原工具确认所有来源明确，既有调用和实参顺序保留；仍须审核和独立规则。');
}
function comparatorButtons(){el('comparator-options').disabled=!(state.node&&!state.halted);el('comparator-select').disabled=!(state.comparator&&!state.halted);el('comparator-preview').disabled=!(state.comparator&&!state.halted&&state.comparator.allowed_operators.includes(el('comparator-select').value));}
function clearComparator(){state.comparator=null;el('comparator-select').replaceChildren();out('comparator-status','请选择已有比较节点。');comparatorButtons();}
async function comparatorOptions(){
 if(!state.node)throw Error('请选择真实比较节点');
 await invalidate();clearComparator();
 const x=await query('comparator-options',{node_id:state.node.node_id});
 if(x.node_id!==state.node.node_id||x.node_sha!==state.node.node_sha)throw Error('当前节点不一致；重新选择');
 if(!x.operator_edit_supported){out('comparator-status','原工具未允许直接修改：'+x.reason);return;}
 if(!x.allowed_operators.every(op=>Object.hasOwn(comparatorNames,op)))throw Error('原工具返回未知比较运算');
 state.comparator=x;option(el('comparator-select'),'','请选择新运算');el('comparator-select').value='';
 for(const op of x.allowed_operators)option(el('comparator-select'),op,comparatorNames[op]+' · '+op);
 out('comparator-status',x.node_id+' 当前 '+comparatorNames[x.current_operator]+'；两边原节点不动。');comparatorButtons();
}
async function comparatorPreview(){
 const x=state.comparator,op=el('comparator-select').value;
 if(!x||!state.node||state.node.node_id!==x.node_id||!x.allowed_operators.includes(op))throw Error('先明确选择原工具允许的比较运算');
 await showPreview('/api/comparator-preview',{node_id:x.node_id,expected_node_sha:x.node_sha,new_operator:op});
 out('comparator-status','原工具确认节点身份与操作数保持；尚未提交，必须审核与独立规则通过。');
}
function clipboardButtons(){el('graph-copy').disabled=!(state.node&&!state.halted);el('graph-paste-options').disabled=!(state.node&&state.clipboard&&!state.halted);el('graph-paste-preview').disabled=!(state.pasteTarget&&!state.halted);}
function clearPaste(){state.pasteTarget=null;state.pasteInputs=[];el('clipboard-bindings').replaceChildren();clipboardButtons();}
async function graphCopy(){if(!state.node)throw Error('请选择真实表达式节点');state.clipboard=null;clearPaste();reset();
 try{const x=await api('/api/graph-copy',{node_id:state.node.node_id});state.clipboard=x;out('clipboard-status','已复制 '+x.source_definition_id+' · '+x.source_node_id+' · '+x.result_type+' · '+x.expression_nodes+' 个表达式节点；请选择目标，不会立即提交。');clipboardButtons();}
 catch(e){out('clipboard-status',e.message);}
}
async function graphPasteOptions(){if(!state.node||!state.clipboard)throw Error('先复制表达式并选择目标');clearPaste();reset();await api('/api/invalidate',{});
 try{const x=await api('/api/graph-paste-options',{clipboard_id:state.clipboard.clipboard_id,node_id:state.node.node_id});state.pasteTarget=x;
  for(const r of x.bindings){const l=document.createElement('label');l.textContent='原输入 '+r.source_port.abi_name+' ('+r.source_port.port_identity+'，'+r.source_port.type+') → 目标端口';const sel=document.createElement('select');option(sel,'','请选择明确目标');for(const p of r.destination_choices)option(sel,p.port_identity,p.abi_name+' · '+p.port_identity+' · '+p.type);sel.addEventListener('change',()=>{generation++;reset();execute(()=>api('/api/invalidate',{}));});l.appendChild(sel);el('clipboard-bindings').appendChild(l);state.pasteInputs.push({source_port_id:r.source_port.port_identity,control:sel});}
  out('clipboard-status','粘贴目标 '+x.destination_definition_id+' · '+x.destination_node_id+'；必须逐个确认输入绑定。便签和节点原身份不会复制。');clipboardButtons();}
 catch(e){out('clipboard-status',e.message);}
}
async function graphPastePreview(){if(!state.pasteTarget)throw Error('先准备目标绑定');const x=state.pasteTarget;const bindings=state.pasteInputs.map(p=>({source_port_id:p.source_port_id,destination_port_id:p.control.value}));if(bindings.some(p=>!p.destination_port_id))throw Error('每个原输入都需要明确的目标端口');
 try{await showPreview('/api/graph-paste-preview',{clipboard_id:x.clipboard_id,node_id:x.destination_node_id,destination_node_sha:x.destination_node_sha,bindings});out('clipboard-status','已送交原表达式替换检查；审核和提交仍需独立操作。');}
 catch(e){out('clipboard-status',e.message);}
}
function shortcut(e){
 const t=e.target;const tag=(t&&t.tagName||'').toUpperCase();
 if(['INPUT','TEXTAREA','SELECT'].includes(tag)||(t&&t.isContentEditable)||(document.getSelection&&document.getSelection()&&!document.getSelection().isCollapsed))return;
 if(!(e.ctrlKey||e.metaKey)||e.altKey||e.shiftKey||!state.node)return;
 const key=e.key.toLowerCase();
 if(key==='c'){e.preventDefault();execute(graphCopy);}
 if(key==='v'&&state.clipboard){e.preventDefault();execute(graphPasteOptions);}
}
document.addEventListener('keydown',shortcut);
function noteButtons(){
 const can=!!(state.notesEnabled&&state.noteEditable&&state.definition&&!state.halted);
 el('note-create').disabled=!can;el('note-edit').disabled=!(can&&state.noteSelected);el('note-reanchor').disabled=!(can&&state.noteSelected);el('note-delete').disabled=!(can&&state.noteSelected);el('note-history').disabled=!(state.notesEnabled&&state.noteSelected);
}
function noteAnchor(){
 if(!state.definition)throw Error('先选真实定义');const k=el('note-anchor').value;
 const a={kind:k,definition_id:state.definition};
 if(k==='port'){if(!el('note-port').value)throw Error('先选真实端口');a.port_identity=el('note-port').value;}
 if(k==='node'){if(!state.node)throw Error('先选真实图节点');a.node_id=state.node.node_id;}
 return a;
}
const attachmentNames={attached_exact:'当前版本',attached_unchanged:'稳定身份与内容仍相同',same_identity_changed_needs_review:'对象已变更，旧备注待审核',retired:'真实节点已退休，仅保留历史',missing_or_unknown_current_target:'当前目标不存在或未确认',owner_changed_needs_review:'所属定义改变，待审核',current_target_not_verified_budget:'当前查询预算不足',deleted:'已移除'};
function chooseNote(n,card){state.noteSelected=n;el('note-text').value=n.text;for(const x of el('note-list').children)x.className=x.className.replace(' selected','');card.className+=' selected';noteButtons();}
async function notesRefresh(clear=false){
 if(clear){state.noteSelected=null;state.noteOffset=0;el('note-list').replaceChildren();el('note-history-view').textContent='';el('note-text').value='';}
 noteButtons();
 if(!state.notesEnabled){out('notes-status','没有启用便签目录。');return;}
 if(state.noteOffset===null)return;
 try{
  const x=await api('/api/notes-list',{definition_id:state.definition,offset:state.noteOffset});
  state.notePin=x.notes_pin;state.noteOffset=x.next_offset;
  for(const row of x.rows){const n=row.note;const card=document.createElement('div');card.className='sticky-card'+(row.attachment.attached?'':' sticky-detached');
   const title=document.createElement('div');title.className='sticky-status';title.textContent=n.anchor.kind+' · '+(n.anchor.node_id||n.anchor.port_identity||n.anchor.definition_id)+' · 写于 r'+n.anchor.program.revision+' · '+(attachmentNames[row.attachment.status]||row.attachment.status);card.appendChild(title);
   const text=document.createElement('p');text.textContent=n.text;card.appendChild(text);
   item(card,'选中便签',()=>chooseNote(n,card));el('note-list').appendChild(card);}
  el('notes-more').disabled=x.next_offset===null;out('notes-status','独立便签版本 '+x.notes_pin.revision+' · '+x.total+' 张 · '+(state.noteEditable?'可编辑':'仅查看'));
 }catch(e){out('notes-status',e.message);noteButtons();}
}
async function noteMutate(op){
 if(!state.noteEditable||!state.notePin)throw Error('未启用便签写入');const req={op};
 if(op==='create'){req.anchor=noteAnchor();req.text=el('note-text').value;}
 else{if(!state.noteSelected)throw Error('先选便签');req.note_id=state.noteSelected.note_id;req.expected_note_version=state.noteSelected.version;if(op==='edit')req.text=el('note-text').value;if(op==='reanchor')req.anchor=noteAnchor();}
 try{const x=await api('/api/notes-mutate',{expected_notes_pin:state.notePin,request:req});state.notePin=x.notes_pin;
  if(!x.current_program_still_verified){state.halted=true;noteButtons();out('notes-status','便签已写到先前确认版本；程序当前状态待恢复，不要重试。');return;}
  await notesRefresh(true);out('notes-status','便签已单独保存；程序与独立规则未改变。');
 }catch(e){out('notes-status',e.message);if(e.message.startsWith('E_NOTE_UNCONFIRMED:')){state.noteEditable=false;noteButtons();}}
}
async function noteHistory(){if(!state.noteSelected)return;const x=await api('/api/notes-history',{note_id:state.noteSelected.note_id,offset:0});out('note-history-view',x.rows.map(e=>({version:e.note.version,operation:e.op,program_revision:e.program.revision,text:e.note.text})));if(x.next_offset!==null)out('notes-status','历史超过本次16条展示，请使用原本地历史接口分页。');}
for(const [id,fn] of Object.entries({'more':()=>definitions(),'more-nodes':nodes,'signature-preview':signature,'use-child':()=>expression('use_child'),'binary-child':()=>expression('binary_child'),'review':review,'confirm':confirm,'check':async()=>{await api('/api/check',{});status('当前图检查通过');},'notes-more':()=>notesRefresh(),'note-create':()=>noteMutate('create'),'note-edit':()=>noteMutate('edit'),'note-reanchor':()=>noteMutate('reanchor'),'note-delete':()=>noteMutate('delete'),'note-history':noteHistory,'flow-catalog':flowCatalog,'flow-load':flowLoad,'flow-compare':flowCompare,'branch-catalog':branchCatalog,'branch-observe':()=>branchObserve(false),'branch-search':()=>branchObserve(true),'site-draft':siteDraft,'site-preview':sitePreview,'call-back':returnCall,'comparator-options':comparatorOptions,'comparator-preview':comparatorPreview,'graph-copy':graphCopy,'graph-paste-options':graphPasteOptions,'graph-paste-preview':graphPastePreview}))el(id).addEventListener('click',()=>execute(fn));
for(const id of ['port-name','display-index','recipe-kind','copy-port','literal','use-leaf','child-index','operator','site-type'])el(id).addEventListener('input',()=>{generation++;reset();if(['port-name','display-index','use-leaf','site-type'].includes(id))clearSiteDraft();execute(()=>api('/api/invalidate',{}));});
el('site-type').addEventListener('change',()=>{generation++;reset();clearSiteDraft();execute(()=>api('/api/invalidate',{}));});
el('comparator-select').addEventListener('change',()=>{generation++;reset();comparatorButtons();execute(()=>api('/api/invalidate',{}));});
el('graph-search').addEventListener('input',markGraph);
execute(start);