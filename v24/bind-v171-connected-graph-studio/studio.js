'use strict';
const el=id=>document.getElementById(id);
const state={token:null,program:null,currentPinFilename:null,canCommit:false,halted:false,definition:null,node:null,preview:null,ticket:null,defsCursor:0,nodesCursor:0,graphRows:[],graphTotal:0,graphDetail:true,graphButtons:new Map(),highlightPort:null,graphWindowStart:0};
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
async function execute(fn){if(busy||state.halted)return;busy=true;try{await fn();}catch(e){status(e.message);}finally{busy=false;}}
async function invalidate(){reset();await api('/api/invalidate',{});}
async function definitions(clear=false){if(clear){el('definitions').replaceChildren();state.defsCursor=0;}if(state.defsCursor===null)return;const x=await query('definitions',{cursor:state.defsCursor});for(const d of x.definitions)item(el('definitions'),(d.app_owned?'':'锁定库 · ')+d.definition_id,()=>openDefinition(d.definition_id),d.app_owned?'':'locked');state.defsCursor=x.next_cursor;el('more').disabled=x.next_cursor===null;}
async function openDefinition(f){await invalidate();state.definition=f;state.node=null;state.nodesCursor=0;state.graphRows=[];state.graphWindowStart=0;state.graphButtons=new Map();state.highlightPort=null;el('graph-search').value='';el('nodes').replaceChildren();el('connected-graph').replaceChildren();out('graph-count','正在读取当前定义图');out('node-detail','请选择表达式');el('expression-graph').replaceChildren();el('child-index').replaceChildren();out('definition-title',f);
 const p=await query('ports',{definition_id:f});
 el('ports').replaceChildren();el('copy-port').replaceChildren();
 for(const z of p.ports){const s=document.createElement('button');s.className='port';s.textContent=z.abi_name+' : '+z.type+' · '+z.port_identity;s.addEventListener('click',()=>{state.highlightPort=state.highlightPort===z.port_identity?null:z.port_identity;markGraph();});el('ports').appendChild(s);if(z.type==='i64')option(el('copy-port'),z.port_identity,z.abi_name+' · '+z.port_identity);}
 el('calls').replaceChildren();
 try{
  const r=await query('refs',{definition_id:f});
  for(const c of r.calls){
   const card=document.createElement('div');card.className='call-card';
   const label=document.createElement('div');label.textContent=c.module+' · '+c.owner;card.appendChild(label);
   item(card,'调用节点 '+c.call_node_id,async()=>{await openDefinition(c.owner);await openNode(c.call_node_id);},'graph-target');
   for(const e of c.evaluation_edges){const row=document.createElement('div');row.className='call-edge';row.textContent=(e.evaluation_index+1)+'. '+e.argument_node_id+' → '+e.name+' ('+e.port_identity+')';card.appendChild(row);}
   el('calls').appendChild(card);
  }
  if(r.closures.length||r.dynamic.length||r.type_refs.length){const p=document.createElement('p');p.className='graph-note';p.textContent='另有闭包/动态/类型引用；以上只显示真实静态调用。';el('calls').appendChild(p);}
 }catch(e){if(!e.message.startsWith('E_BUDGET:'))throw e;out('calls','调用表超出原有有界查询，未完整显示；不能从不完整列表批准签名。');}
 await nodes();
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
  if(n.call_target)item(card,'跳到 '+n.call_target,()=>openDefinition(n.call_target),'graph-target');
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
async function openNode(n){await invalidate();const q=await query('node',{node_id:n});state.node=q.node;markGraph();out('node-detail',q.exact_node_text||state.node);el('expression-graph').replaceChildren(expressionTree(state.node.value));el('child-index').replaceChildren();for(const [i,v] of ((state.node.value&&state.node.value.args)||[]).entries())option(el('child-index'),i,pretty(v));}
async function showPreview(path,b){reset();const g=generation;const p=await api(path,b);if(g!==generation){await api('/api/invalidate',{});return;}state.preview=p.preview_id;out('proposal',p);el('review').disabled=!p.commit_available;status('静态候选已检查；独立运行规则尚未执行。');}
async function expression(kind){if(!state.node)throw Error('先选图节点');const b={node_id:state.node.node_id,kind,child_index:Number(el('child-index').value)};if(kind==='binary_child')b.operator=el('operator').value;await showPreview('/api/expression-preview',b);}
async function signature(){if(!state.definition)throw Error('先选函数');const b={definition_id:state.definition,new_port:el('port-name').value,display_index:Number(el('display-index').value),kind:el('recipe-kind').value};if(b.kind==='literal')b.literal=el('literal').value;else b.source_port_id=el('copy-port').value;if(el('use-leaf').checked){if(!state.node)throw Error('请选择真实叶节点');b.body_leaf_id=state.node.node_id;}await showPreview('/api/signature-preview',b);}
async function review(){if(!state.preview)return;const g=generation;const x=await api('/api/review',{preview_id:state.preview});if(g!==generation){await api('/api/invalidate',{});return;}state.ticket=x.ticket;el('confirm').disabled=false;status('已审核精确提案；尚未提交。');}
async function confirm(){if(!state.ticket)return;const t=state.ticket;reset();const x=await api('/api/confirm',{ticket:t});state.program=x.program;state.currentPinFilename=x.next_pin_filename||null;version();displayPin();const f=state.definition;if(f)await openDefinition(f);status('原独立规则通过 '+x.gate_cases+' 项；当前新版本 '+x.program.revision);}
async function start(){const x=await (await fetch('/api/session')).json();state.token=x.token;state.program=x.program;state.currentPinFilename=x.current_pin_filename||null;state.canCommit=x.commit_available;state.halted=x.halted;version();displayPin();await definitions(true);}
for(const [id,fn] of Object.entries({'more':()=>definitions(),'more-nodes':nodes,'signature-preview':signature,'use-child':()=>expression('use_child'),'binary-child':()=>expression('binary_child'),'review':review,'confirm':confirm,'check':async()=>{await api('/api/check',{});status('当前图检查通过');}}))el(id).addEventListener('click',()=>execute(fn));
for(const id of ['port-name','display-index','recipe-kind','copy-port','literal','use-leaf','child-index','operator'])el(id).addEventListener('input',()=>{generation++;reset();execute(()=>api('/api/invalidate',{}));});
el('graph-search').addEventListener('input',markGraph);
execute(start);