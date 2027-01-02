'use strict';
const el=id=>document.getElementById(id), show=(id,x)=>{el(id).textContent=typeof x==='string'?x:JSON.stringify(x,null,2);};
let session=null,bundle=null,prefill=null,busy=false,halted=false,generation=0;
function same(a,b){return a&&b&&['store_id','revision','snapshot_sha256','source_sha256','source_schema'].every(k=>a[k]===b[k]);}
async function api(path,body){const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json','X-Editor-Token':session.token},body:JSON.stringify(body)});const x=await r.json();if(!x.ok){if(x.halted||x.do_not_retry)halted=true;throw Error(x.error||x.code||'拒绝');}return x;}
function reset(){generation++;bundle=prefill=null;el('confirm').checked=false;el('compare').disabled=true;el('open').disabled=true;el('role').replaceChildren();for(const k of ['mapping','static','intent','flow-result','node','node-title','goal-note','connections','related'])show(k,'');}
function ready(){el('compare').disabled=busy||halted||!prefill||!el('confirm').checked;el('open').disabled=busy||halted||!bundle||!el('role').value;el('load').disabled=busy||halted;}
async function execute(fn){if(busy||halted)return;busy=true;ready();try{await fn();}catch(e){show('status',e.message);}finally{busy=false;ready();}}
el('package').addEventListener('change',()=>{reset();show('status','目标已改变；请重新校验。');ready();});el('confirm').addEventListener('change',ready);el('role').addEventListener('change',ready);
el('load').addEventListener('click',()=>execute(async()=>{
 reset();const g=generation;const file=el('package').files[0];if(!file||file.size>65536)throw Error('请选择不超过64 KiB的目标文件');
 const x=JSON.parse(await file.text());if(g!==generation)return;
 if(!same(x.program,session.program))throw Error('目标不属于当前 Pin；重新观察');
 if(session.mode==='source-local-flow-observation'){
  const c=await api('/api/flow-catalog',{});if(g!==generation)return;
  const p=await api('/api/goal-prefill',{catalog_token:c.catalog_token,package:x});if(g!==generation)return;
  if(!same(p.program,session.program)||p.execution_performed!==false||p.readonly_compare_confirmed!==false)throw Error('预填响应身份不符');
  prefill=p;bundle=x;show('mapping',p.mapping);show('intent',p.cases);show('static',{status:p.static_status,checks:p.static_checks});show('status','当前稳定角色已校验并预填。尚未运行；请明确同意只读对照。');
 }else{if(!Array.isArray(x.graph_links)||!x.graph_links.length)throw Error('目标没有图定位');bundle=x;for(const z of x.graph_links){const o=document.createElement('option');o.value=z.role;o.textContent=z.role+' · '+z.node_id;el('role').appendChild(o);}show('status','已读取目标；打开角色时重新校验真实图。');}
}));
el('compare').addEventListener('click',()=>execute(async()=>{
 if(!prefill||!el('confirm').checked)throw Error('必须明确确认只读对照');
 const g=generation,p=prefill;el('confirm').checked=false;
 const x=await api('/api/flow-compare',{catalog_token:p.catalog_token||'' ,intent_token:p.intent_token,mapping:p.mapping,trace_limit:16384,confirm_readonly_compare:true});
 if(g!==generation)return;show('flow-result',x);show('status','综合 '+x.goal_status+' · 运行时 '+x.runtime_status+' · 独立静态 '+x.independent_static_status+' · 只读观察；未授权或提交。');
}));
async function openRole(role){
 const g=generation;const x=await api('/api/goal-open-node',{package:bundle,role});if(g!==generation)return;
 if(!same(x.program,session.program)||!x.readonly)throw Error('当前节点身份不符');
 el('role').value=role;show('node',x.node);show('node-title',role+' · '+x.node.node_id+' · '+x.node.definition_id);show('goal-note',x.goal_note);
 el('connections').replaceChildren();for(const e of x.verified_connections){const row=document.createElement('p');row.textContent=e.argument_node_id+' → '+e.port_name+' : '+e.port_type+' ('+e.port_id+')';el('connections').appendChild(row);}
 el('related').replaceChildren();for(const r of x.related_goal_nodes){const row=document.createElement('div');if(r.status==='VERIFIED_CURRENT_STATIC'){const button=document.createElement('button');button.textContent=r.role+' · '+r.node_id+' · '+r.relation;button.addEventListener('click',()=>execute(()=>openRole(r.role)));row.appendChild(button);}else row.textContent=r.role+' · UNKNOWN · '+(r.reason||'未确认');el('related').appendChild(row);}
 show('status','当前稳定节点、静态参数连线与独立目标旁注已读取。');
}
el('open').addEventListener('click',()=>execute(()=>openRole(el('role').value)));
(async()=>{try{const r=await fetch('/api/session'),s=await r.json();if(!s.ok||s.commit_available||!['source-local-flow-observation','source-local-graph'].includes(s.mode))throw Error('需要原只读会话');session=s;show('version','当前 Pin revision '+s.program.revision);el(s.mode==='source-local-flow-observation'?'flow':'graph').hidden=false;ready();}catch(e){halted=true;show('status',e.message);ready();}})();
