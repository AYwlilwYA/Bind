const vm=require('node:vm'),assert=require('node:assert/strict');const [origin,idsJson]=process.argv.slice(2);
class Element{
 constructor(tag){this.tagName=tag;this.children=[];this.dataset={};this.className='';this.textContent='';this.value='';this.handlers={};this.attributes={};this.disabled=false;this.classList={toggle:(n,f)=>{const s=new Set(this.className.split(/\s+/).filter(Boolean));if(f===undefined?!s.has(n):f)s.add(n);else s.delete(n);this.className=[...s].join(' ')}};}
 setAttribute(k,v){this.attributes[k]=String(v)}getAttribute(k){return this.attributes[k]}addEventListener(k,v){this.handlers[k]=v}
 async click(){assert(!this.disabled);assert(this.handlers.click);await this.handlers.click()}
 append(...n){this.children.push(...n)}replaceChildren(...n){this.children=[...n]}
}
const el=Object.fromEntries(Object.entries(JSON.parse(idsJson)).map(([id,tag])=>[id,new Element(tag)]));
const document={getElementById(id){assert(el[id],id);return el[id]},createElement(t){return new Element(t)}};
let requests=0;const http=async(r,o={})=>{requests++;const h={...o.headers};if(o.method==='POST')h.Origin=origin;return fetch(new URL(r,origin),{...o,headers:h})};
function walk(n){return [n,...(n.children||[]).flatMap(walk)]}
function allText(n){return walk(n).map(x=>x.textContent).join('\n')}

function rev(){return Number(el.revision.textContent)}
function hidden(id){return el[id].className.includes('hidden')}
async function waitFor(f){for(let i=0;i<1500;i++){if(f())return;await new Promise(r=>setTimeout(r,10))}throw Error('timeout '+el.feedback.textContent+' '+el.counterexample.textContent)}
async function open(id){const b=walk(el['flow-nodes']).find(x=>x.dataset.openDefinition===id);assert(b,id);await b.click();assert(el['function-title'].textContent.includes(id))}
let last={},history=[];
const observed=async(r,o={})=>{const resp=await http(r,o);if(r.startsWith('/api/signature-')||r==='/api/run'||r==='/api/notes-mutate'){last={route:r,status:resp.status,data:await resp.clone().json(),packet:JSON.parse(o.body)};history.push(last);}return resp};
async function form(op){
 el['signature-port'].value='a1';el['signature-port'].handlers.input();
 el['signature-insert'].value='1';el['signature-insert'].handlers.change();
 el['signature-derived'].checked=true;el['signature-derived'].handlers.change();
 el['signature-derived-left'].value='a';el['signature-derived-left'].handlers.change();
 el['signature-derived-right'].value='b';el['signature-derived-right'].handlers.change();
 el['signature-derived-op'].value=op;el['signature-derived-op'].handlers.change();
 await el['signature-type-use-left'].click();assert.equal(el['signature-type'].value,'"i64"');
 await el['signature-body-use-port'].click();assert.equal(el['signature-body'].value,'{"op":"ref","id":"a1"}');
 await el['signature-draft'].click();
 assert.equal(last.status,200,JSON.stringify(last));
 assert.equal(last.data.draft.sites.length,5);assert.equal(last.data.draft.status,'derived_ready_unchecked');
 assert(last.packet.request.derivation_json.includes(op));
 assert(!walk(el['signature-sites']).some(x=>x.dataset.signatureValue));
 assert(el['signature-orders'].textContent.includes('a → a1 → b'));
 assert(allText(el['signature-sites']).includes('原求值：b → a；新求值：b → a → a1'));
}
(async()=>{
 const r=await http('/app.js');const c=vm.createContext({document,fetch:observed,URLSearchParams,console});vm.runInContext(await r.text(),c);
 await waitFor(()=>el.feedback.textContent.includes('已展开同一真实共享定义'));
 assert.equal(rev(),1);assert(el['function-title'].textContent.includes('report'));
 el['run-args'].value='{"x":4,"y":5,"z":6}';await el['run-current'].click();assert.equal(el['run-value'].textContent,'33');
 await open('left');await open('add');
 el['notes-kind'].value='definition';el['notes-text'].value='派生参数业务说明';await el['notes-create'].click();
 assert(el.feedback.textContent.includes('便签已保存'));assert.equal(rev(),1);assert(allText(el['notes-list']).includes('派生参数业务说明'));
 const key='["body",0,"value"]';assert(el['semantic-choice'].children.some(n=>n.value===key));el['semantic-choice'].value=key;await el['semantic-choice'].handlers.change();
 await form('sub');assert(el['signature-derived-expression'].textContent.includes('a - b'));
 await el['signature-preview'].click();assert.equal(last.status,200);assert(last.data.preview.preview_token);assert.equal(last.packet.bindings.length,0);
 const captures=el['signature-captures'];assert.equal(captures.children.length,5);assert(allText(captures).includes('实际捕获顺序：b → a'));
 await el['signature-commit'].click();assert.notEqual(last.status,200);assert.equal(last.data.code,'E_CONSTRAINT');assert.equal(rev(),1);assert(hidden('signature-commit'));
 await form('add');assert(el['signature-derived-expression'].textContent.includes('a + b'));
 await el['signature-preview'].click();assert.equal(last.status,200);assert(!hidden('signature-commit'));assert.equal(captures.children.length,5);
 let preview=last;
 // Changing rule invalidates checked candidate and rendered captures.
 el['signature-derived-op'].value='mul';el['signature-derived-op'].handlers.change();assert(hidden('signature-commit'));assert.equal(captures.children.length,0);
 await form('add');await el['signature-preview'].click();preview=last;assert(!hidden('signature-commit'));
 await el['signature-commit'].click();const committed=last;assert.equal(committed.status,200,JSON.stringify(committed));assert.equal(committed.data.gate.status,'tested');assert.equal(committed.data.gate.cases.length,5);assert.equal(rev(),2);
 assert(el['function-title'].textContent.includes('add'));assert(allText(el['definition-params']).includes('a1'));assert(allText(el['notes-list']).includes('派生参数业务说明'));
 el['run-args'].value='{"x":4,"y":5,"z":6}';await el['run-current'].click();assert.equal(el['run-value'].textContent,'33');
 console.log(JSON.stringify({ok:true,requests,revision:rev(),preview:preview.data,commit:committed.data,commit_packet:committed.packet,signature_operations:history.filter(x=>x.route.startsWith('/api/signature-')).map(x=>({route:x.route,status:x.status,code:x.data.code??null})),note_preserved:true,old_new_value:'33',scope:'actual HTTP, real CLI, minimal DOM not browser painting'}));
})().catch(e=>{console.error(e);process.exitCode=1});
