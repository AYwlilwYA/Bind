const vm=require('node:vm'),assert=require('node:assert/strict');const [origin,idsJson,mode]=process.argv.slice(2);
class Element{
 constructor(tag){this.tagName=tag;this.children=[];this.dataset={};this.className='';this.textContent='';this.value='';this.handlers={};this.attributes={};this.disabled=false;this.checked=false;this.classList={toggle:(n,f)=>{const s=new Set(this.className.split(/\s+/).filter(Boolean));if(f===undefined?!s.has(n):f)s.add(n);else s.delete(n);this.className=[...s].join(' ')}};}
 setAttribute(k,v){this.attributes[k]=String(v)}getAttribute(k){return this.attributes[k]}addEventListener(k,v){this.handlers[k]=v}
 async click(){assert(!this.disabled,'disabled '+this.textContent);assert(this.handlers.click,'no click '+this.textContent);await this.handlers.click()}
 append(...n){this.children.push(...n)}replaceChildren(...n){this.children=[...n]}
}
const el=Object.fromEntries(Object.entries(JSON.parse(idsJson)).map(([id,tag])=>[id,new Element(tag)]));const document={getElementById(id){assert(el[id],'missing '+id);return el[id]},createElement(tag){return new Element(tag)}};
const requests=[];let token=null,lastCommit=null;
async function http(path,opts={}){const h={...opts.headers};if(opts.method==='POST')h.Origin=origin;const res=await fetch(origin+path,{...opts,headers:h});
 if(path.startsWith('/api/')){const x=await res.clone().json();requests.push({path,code:x.code,status:res.status,body:opts.body?JSON.parse(opts.body):null,result:x});if(path==='/api/session')token=x.token;if(path==='/api/signature-commit')lastCommit=JSON.parse(opts.body); }
 return res;
}
function flatten(n){return [n,...(n.children||[]).flatMap(flatten)]}
function find(root,p){const r=flatten(root).find(p);assert(r,'element absent');return r}
async function waitFor(p){for(let i=0;i<400;i++){if(p())return;await new Promise(r=>setTimeout(r,30))}assert(false,'wait timeout '+el.feedback.textContent)}
const hidden=id=>el[id].className.split(/\s+/).includes('hidden');
const rev=()=>requests.filter(r=>r.path==='/api/session'&&r.result.ok).at(-1)?.result.program.revision;
async function set(id,v,event='change'){el[id].value=v;assert(el[id].handlers[event],id+' event');await el[id].handlers[event]();}
async function click(id){await el[id].click()}
async function select(name){el['definition-exact'].value=name;await click('definition-jump');assert(el['function-title'].textContent.includes(name));}
(async()=>{
 const ctx=vm.createContext({document,fetch:http,URLSearchParams,console,setTimeout,clearTimeout});
 for(const path of ['/text-view.js','/node-view.js','/node-signature-view.js','/app.js']){
  const res=await http(path);assert.equal(res.status,200);vm.runInContext(await res.text(),ctx,{filename:path});
 }
 await waitFor(()=>el.feedback.textContent.includes('已展开同一真实共享定义'));
 assert.equal(rev(),1);await select('main');
 const button=find(el['flow-nodes'],e=>e.dataset.nsCallTarget==='add');await button.click();
 assert(el['function-title'].textContent.includes('add')&&!hidden('ns-panel'));assert(flatten(el['ns-overview']).some(e=>e.dataset.nsCaller==='main'));
 assert(flatten(el['ns-overview']).some(e=>e.textContent==='a → a'));assert(flatten(el['ns-overview']).some(e=>e.textContent==='b → b'));
 await set('ns-port','a1','input');await set('ns-type','"i64"');await set('ns-insert','1');
 assert(el['ns-new-signature'].textContent.includes('a, a1: "i64", b'));
 // Capture body only for derived behavior case. No user enters NodeID or SHA.
 if(mode==='derived'){
  await click('node-view-list');const n=find(el['node-view-list-result'],e=>e.textContent.endsWith('expr · body/0/value'));await n.click();
  await click('ns-capture-body');assert(el['ns-body-status'].textContent.includes('新端口'));
 }
 await click('ns-draft');assert(flatten(el['ns-sites']).filter(e=>e.dataset.nsSite).length===1);
 await click('ns-preview');assert(hidden('ns-commit'));assert(el['ns-status'].textContent.includes('未连接'));
 const unbound=requests.filter(r=>r.path==='/api/signature-preview').at(-1).result;assert(!unbound.preview&&unbound.binding_state.unbound_site_ids.length===1);
 if(mode==='derived'){
  await set('ns-mode','derived');await set('ns-left','a');await set('ns-right','b');await set('ns-op','sub');
  await click('ns-draft');await click('ns-preview');assert(!hidden('ns-commit'),el.feedback.textContent);
  await click('ns-commit');assert.equal(el.feedback.className,'bad');assert.equal(JSON.parse(el.counterexample.textContent).code,'E_VALIDATOR');assert.equal(rev(),1);assert(hidden('ns-commit'));
  await set('ns-op','add');await click('ns-draft');await click('ns-preview');
  assert(!hidden('ns-commit'),el.feedback.textContent);assert(flatten(el['ns-migrations']).some(e=>e.textContent.includes('a → b ⇒ a → b → a1')));
 }else{
  const sites=flatten(el['ns-sites']).filter(e=>e.dataset.nsSite);assert.equal(sites.length,1);
  for(let i=0;i<sites.length;i++){
   const s=sites[i],sel=find(s,e=>e.dataset.nsBinding),input=find(s,e=>e.dataset.nsConstant);
   const ref=sel.children.find(e=>e.value.startsWith('ref:'));
   sel.value=i===0&&ref?ref.value:'const';sel.handlers.change();if(sel.value==='const'){input.value='0';input.handlers.input();}
  }
  await click('ns-preview');assert(!hidden('ns-commit'),el.feedback.textContent);
 }
 await click('ns-commit');assert.equal(rev(),2,el.feedback.textContent);assert(el['ns-publication'].textContent.includes('版本 2'),el.feedback.textContent);
 const receipt=requests.filter(r=>r.path==='/api/signature-commit'&&r.result.ok).at(-1).result;assert.equal(receipt.gate.status,'tested');assert.equal(receipt.signature_change.direct_call_migrations.length,1);
 const final=receipt.signature_change.direct_call_migrations;
 assert(final.every(m=>m.after.slice(0,-1).join(',')===m.before.join(',')&&m.after.at(-1)==='a1'&&m.call_node_id));
 console.log(JSON.stringify({ok:true,mode,revision:rev(),request_count:requests.length,gate_cases:receipt.gate.cases.length,migrated_calls:final.length,unbound_no_candidate:!unbound.preview,wrong_business_refused:!!requests.find(r=>r.result.code==='E_VALIDATOR'),scope:'real served JS/HTTP minimal DOM, no browser painting'}));
})().catch(e=>{console.error(e);process.exitCode=1});
