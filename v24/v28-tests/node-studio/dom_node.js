const vm=require('node:vm'),assert=require('node:assert/strict');const [origin,idsJson]=process.argv.slice(2);
class Element{
 constructor(tag){this.tagName=tag;this.children=[];this.dataset={};this.className='';this.textContent='';this.value='';this.handlers={};this.attributes={};this.disabled=false;this.classList={toggle:(n,f)=>{const s=new Set(this.className.split(/\s+/).filter(Boolean));if(f===undefined?!s.has(n):f)s.add(n);else s.delete(n);this.className=[...s].join(' ')}};}
 setAttribute(k,v){this.attributes[k]=String(v)}getAttribute(k){return this.attributes[k]}addEventListener(k,v){this.handlers[k]=v}
 async click(){assert(!this.disabled);assert(this.handlers.click);await this.handlers.click()}
 append(...n){this.children.push(...n)}replaceChildren(...n){this.children=[...n]}
}
const el=Object.fromEntries(Object.entries(JSON.parse(idsJson)).map(([id,tag])=>[id,new Element(tag)]));
const document={getElementById(id){assert(el[id],id);return el[id]},createElement(t){return new Element(t)}};
let history=[],last=null,requests=0;
const http=async(r,o={})=>{requests++;const h={...o.headers};if(o.method==='POST')h.Origin=origin;let resp=await fetch(new URL(r,origin),{...o,headers:h});if(r.startsWith('/api/node-')||r==='/api/run'){last={route:r,status:resp.status,data:await resp.clone().json(),packet:JSON.parse(o.body)};history.push(last)}return resp;};
function hidden(id){return el[id].className.includes('hidden')}
async function waitFor(f){for(let i=0;i<1500;i++){if(f())return;await new Promise(r=>setTimeout(r,10))}throw Error('timeout '+el.feedback.textContent+' '+el.counterexample.textContent)}

(async()=>{
 const c=vm.createContext({document,fetch:http,URLSearchParams,console});
 for(const src of ['/text-view.js','/node-view.js','/app.js']){const r=await http(src);assert.equal(r.status,200);vm.runInContext(await r.text(),c);}
 await waitFor(()=>el.feedback.textContent.includes('已展开同一真实共享定义'));
 assert.equal(+el.revision.textContent,1);
 const walk=n=>[n,...(n.children||[]).flatMap(walk)];
 async function graph(path){const b=walk(el['flow-nodes']).find(n=>n.dataset.inspectNodePath===JSON.stringify(path));assert(b,JSON.stringify(path));await b.click();assert.equal(last.status,200,JSON.stringify(last));return last.data.node;}
 async function inspect(id){el['node-view-id'].value=id;await el['node-view-inspect'].click();return last}
 async function edit(op,data){el['node-view-op'].value=op;el['node-view-op'].handlers.change();if(data!==undefined){el['node-view-json'].value=JSON.stringify(data);el['node-view-json'].handlers.input();}await el['node-view-preview'].click();assert.equal(last.status,200,JSON.stringify(last));return last;}
 const old=await graph(['body',13]);assert.equal(old.node_id,'N65');assert.equal(old.previous_node_id,'N63');
 const oldPin=last.data.program;
 const insert={op:'bind',target:'audit',value:{op:'const',value:42}};
 const p=await edit('insert_before',insert);assert(!hidden('node-view-commit'));
 const inserted=p.data.preview.change.allocated_node_ids.find(id=>id.startsWith('N')&&id!=='N148');
 // Changing raw field invalidates displayed token.
 el['node-view-json'].value='{}';el['node-view-json'].handlers.input();assert(hidden('node-view-commit'));
 await edit('insert_before',insert);await el['node-view-commit'].click();
 assert.equal(+el.revision.textContent,2);assert.equal(last.data.node.node_id,old.node_id);
 assert.deepEqual(last.data.node.path,['body',14]);assert.equal(last.data.node.node_sha,old.node_sha);
 const newId=last.data.node.previous_node_id;assert.notEqual(newId,old.previous_node_id);
 let same=await graph(['body',14]);assert.equal(same.node_id,'N65');
 const end=await graph(['body',18]);assert.equal(end.kind,'stmt');
 await edit('replace_node',{op:'end',value:{op:'const',value:999}});await el['node-view-commit'].click();
 assert.notEqual(last.status,200);assert.equal(last.data.code,'E_VALIDATOR');assert.equal(+el.revision.textContent,2);assert(hidden('node-view-commit'));
 let ins=await inspect(newId);assert.equal(ins.status,200);assert.equal(ins.data.node.node_id,newId);
 await edit('delete_node');await el['node-view-commit'].click();
 assert.equal(+el.revision.textContent,3);const retired=await inspect(newId);assert.equal(retired.status,422);assert.equal(retired.data.code,'E_ID_RETIRED');
 same=await graph(['body',13]);assert.equal(same.node_id,'N65');assert.equal(same.node_sha,old.node_sha);
 await edit('replace_node',{op:'bind',target:'scratch',value:{op:'const',value:7}});await el['node-view-commit'].click();
 assert.equal(+el.revision.textContent,4);assert.equal(last.data.node.node_id,'N65');assert(el['node-view-value'].textContent.includes('7'));
 const child=await inspect('N64');assert.equal(child.data.code,'E_ID_RETIRED');
 const other=await inspect('N63');assert.equal(other.status,200);assert.equal(JSON.parse(other.data.value_json).value.value,0);
 same=await graph(['body',13]);assert.equal(same.node_id,'N65');
 await edit('insert_after',{op:'bind',target:'audit2',value:{op:'const',value:43}});await el['node-view-commit'].click();
 assert.equal(+el.revision.textContent,5);assert.equal(last.data.node.node_id,'N65');
 assert.notEqual(last.data.node.next_node_id,newId);const afterId=last.data.node.next_node_id;
 const next=await graph(['body',14]);assert.equal(next.node_id,afterId);assert.equal(JSON.parse(last.data.value_json).target,'audit2');
 same=await graph(['body',13]);assert.equal(same.node_id,'N65');
 const token=vm.runInContext("ui.token",c);const stale=await http('/api/node-inspect',{method:'POST',headers:{'Content-Type':'application/json','X-Editor-Token':token},body:JSON.stringify({pin:oldPin,node_id:old.node_id})});assert.notEqual(stale.status,200);assert.equal(last.data.code,'E_STALE');
 el['node-view-list'].handlers.click && await el['node-view-list'].click();assert(last.data.nodes.length>0);assert(!hidden('node-view-more'));
 await el['node-view-more'].click();assert.equal(last.status,200);
 const commits=history.filter(x=>x.route==='/api/node-commit'&&x.status===200);
 assert.equal(commits.length,4);assert(commits.every(x=>x.data.gate_case_count===3));
 console.log(JSON.stringify({ok:true,requests,revision:+el.revision.textContent,old_id:old.node_id,inserted_retired_id:newId,old_position_restored:same.path,gate_cases:commits.map(x=>x.data.gate_case_count),history:history.map(x=>({route:x.route,status:x.status,code:x.data.code??null,packet:x.packet,receipt:x.data})),scope:'real Studio JS and actual loopback HTTP, minimal DOM not browser painting'}));
})().catch(e=>{console.error(e);process.exitCode=1});
