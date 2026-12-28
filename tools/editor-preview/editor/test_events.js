"use strict";
/* Execute the actual served editor script against a tiny DOM/event adapter
   and actual loopback HTTP backend. This is not Chromium, layout, CSS or
   pointer-device rendering evidence. Event handlers are the production JS,
   server/source/CAS/checkers are real; the DOM adapter only delivers events. */
const fs=require("fs"),path=require("path"),vm=require("vm"),cp=require("child_process"),net=require("net");
const ROOT=path.resolve(__dirname,"..");
const delay=n=>new Promise(r=>setTimeout(r,n));
class Element{
 constructor(tag,id=""){this.tagName=tag.toUpperCase();this.id=id;this.children=[];this.parentElement=null;this.dataset={};this.handlers={};this.attributes={};this.className="";this._text="";this._value=undefined;this.checked=false;this.disabled=false;this.type="";this.open=false
 this.classList={add:(x)=>{if(!this.className.split(/\s+/).includes(x))this.className+=(this.className?" ":"")+x},remove:x=>this.className=this.className.split(/\s+/).filter(y=>y!==x).join(" "),toggle:(x,f)=>{const yes=f===undefined?!this.className.split(/\s+/).includes(x):f;yes?this.classList.add(x):this.classList.remove(x);return yes}}}
 get childElementCount(){return this.children.length}
 set textContent(x){this._text=String(x);this.children=[]}get textContent(){return this._text+this.children.map(x=>x.textContent).join("")}
 set value(x){this._value=String(x)}get value(){if(this._value!==undefined)return this._value;if(this.tagName==="SELECT")return this.children.find(c=>c.tagName==="OPTION")?.value||"";return ""}
 append(...xs){for(const x of xs){x.parentElement=this;this.children.push(x)}}
 prepend(x){x.parentElement=this;this.children.unshift(x)}
 replaceChildren(...xs){for(const c of this.children)c.parentElement=null;this.children=[];this._text="";this.append(...xs)}
 remove(){if(this.parentElement)this.parentElement.children=this.parentElement.children.filter(x=>x!==this)}
 addEventListener(k,f){(this.handlers[k]??=[]).push(f)}
 setAttribute(k,v){this.attributes[k]=String(v)}
 getAttribute(k){return this.attributes[k]}
 showModal(){this.open=true}close(){this.open=false}
 emit(k,extra={}){const e={target:this,currentTarget:this,stopPropagation(){},preventDefault(){},...extra};for(const f of this.handlers[k]||[])f(e);if(typeof this["on"+k]==="function")this["on"+k](e)}
 click(){if(!this.disabled)this.emit("click")}
 querySelectorAll(sel){const names=sel.split(",").map(x=>x.trim());const matches=n=>names.some(x=>x[0]==="."?n.className.split(/\s+/).includes(x.slice(1)):x[0]==="#"?n.id===x.slice(1):n.tagName===x.toUpperCase());const out=[];function walk(n){for(const c of n.children){if(matches(c))out.push(c);walk(c)}}walk(this);return out}
}
class Doc{
 constructor(html,token){this.root=new Element("body");this.ids=new Map();this.token=token;
 for(const m of html.matchAll(/<([a-zA-Z][a-zA-Z0-9]*)\b[^>]*\bid="([^"]+)"[^>]*>/g)){const n=new Element(m[1],m[2]);if(!this.ids.has(n.id)){this.ids.set(n.id,n);this.root.append(n)}}}
 createElement(tag){return new Element(tag)}
 getElementById(id){return this.ids.get(id)||null}
 querySelector(sel){if(sel==='meta[name="bind-session"]')return{content:this.token};return this.root.querySelectorAll(sel)[0]}
 querySelectorAll(sel){return this.root.querySelectorAll(sel)}
}
function check(ok,msg){if(!ok)throw Error(msg)}
async function wait(f,msg,ms=12000){const end=Date.now()+ms;while(Date.now()<end){try{if(f())return}catch{}await delay(25)}throw Error("timeout "+msg)}
function freePort(){return new Promise((resolve,reject)=>{let s=net.createServer();s.listen(0,"127.0.0.1",()=>{const p=s.address().port;s.close(()=>resolve(p))});s.on("error",reject)})}
const temp=fs.mkdtempSync(path.join(ROOT,"events-ui-"));let server;const rows=[];
function passed(caseName,detail={}){rows.push({case:caseName,...detail});console.log("PASS",caseName)}
(async()=>{
 try{
  const db=path.join(temp,"demo.sqlite"),master=path.join(temp,"master.sqlite");
  cp.execFileSync("python3",["-c","import sqlite3,sys; a=sqlite3.connect(sys.argv[1]);b=sqlite3.connect(sys.argv[2]);a.backup(b);a.close();b.close()",path.join(ROOT,"editor-demo.sqlite"),db]);
  cp.execFileSync("python3",["-c","import sqlite3,sys; a=sqlite3.connect(sys.argv[1]);b=sqlite3.connect(sys.argv[2]);a.backup(b);a.close();b.close()",path.join(ROOT,"editor-master.sqlite"),master]);
  const port=await freePort(),origin="http://127.0.0.1:"+port;
  server=cp.spawn("python3",[path.join(ROOT,"editor/backend.py"),"--port",String(port),"--demo",db,"--master",master],{cwd:ROOT,stdio:["ignore","pipe","pipe"]});
  await new Promise((resolve,reject)=>{server.stdout.once("data",resolve);server.once("error",reject);server.once("exit",()=>reject(Error("server exited")))});
  const html=await (await fetch(origin)).text(),token=html.match(/name="bind-session" content="([^"]+)"/)[1];
  const doc=new Doc(html,token);const $=id=>doc.getElementById(id);
  const errors=[];const onUnhandled=e=>errors.push(String(e));process.on("unhandledRejection",onUnhandled);
  const context=vm.createContext({document:doc,console,setTimeout,clearTimeout,fetch:async(url,options={})=>fetch(new URL(url,origin),{...options,headers:{...options.headers,...(options.method==="POST"?{Origin:origin}:{})}}),encodeURIComponent,JSON,Math,Error});
  vm.runInContext(html.split("<script>")[1].split("</script>")[0],context,{filename:"actual-served-editor.js"});
  const state=()=>vm.runInContext("S",context);
  await wait(()=>state().view?.id==="main","initial source tree and flow");
  check($("flow").textContent.includes("调用定义")&&$("ports").textContent.includes("source"),"production frontend render projection missing");
  $("run-btn").click();await wait(()=>$("run-result").textContent.includes('"value": 15'),"actual run output");
  passed("production page initialization and run button uses actual backend",{value:15});
  const byText=(parent,text)=>parent.querySelectorAll("button").find(x=>x.textContent===text);
  byText($("flow"),"展开 sum_to ↗").click();await wait(()=>state().view.id==="sum_to","actual call expand");
  const block=path=>doc.querySelectorAll(".block").find(x=>x.dataset.path===JSON.stringify(path));
  let a=block(["body",0]),b=block(["body",1]),aid=a.dataset.anchor,bid=b.dataset.anchor,h=state().head;
  const dt={setData(){},effectAllowed:""};a.emit("dragstart",{dataTransfer:dt});b.emit("drop",{dataTransfer:dt});
  await wait(()=>state().head===h+1&&block(["body",1])?.dataset.anchor===aid,"drag event CAS");
  check(block(["body",0]).dataset.anchor===bid,"second object identity didn't follow");
  passed("production drag/drop handlers update actual source and stable IDs",{head:state().head});
  block(["body",1]).click();await wait(()=>state().selected?.id===aid,"operation click");
  $("note-text").value="事件驱动便签";h=state().head;$("add-note").click();await wait(()=>state().head===h+1&&$("notes").textContent.includes("事件驱动便签"),"note add button");
  const note=$("notes").querySelectorAll(".note").find(x=>x.textContent.includes("事件驱动便签"));byText(note,"修改").click();
  note.querySelectorAll("textarea")[0].value="事件驱动修改";h=state().head;byText(note,"保存").click();await wait(()=>state().head===h+1&&$("notes").textContent.includes("事件驱动修改"),"note edit button");
  const edited=$("notes").querySelectorAll(".note").find(x=>x.textContent.includes("事件驱动修改"));h=state().head;byText(edited,"删除").click();await wait(()=>state().head===h+1&&!$("notes").textContent.includes("事件驱动修改"),"note delete");
  passed("production note add/edit/delete event handlers");
  const tree=()=> $("tree").querySelectorAll("button");
  tree().find(x=>x.textContent.startsWith("ƒ main")).click();await wait(()=>state().view.id==="main","main navigation");
  byText($("flow"),"调用 add").click();await wait(()=> $("object-properties").querySelectorAll(".connector").length===2,"call typed ports");
  let right=$("object-properties").querySelectorAll(".connector").find(x=>x.textContent.startsWith("right"));
  right.querySelectorAll("input")[0].value="1";h=state().head;byText(right,"连接 / 替换").click();await wait(()=>$("status").textContent.includes("E_BUSINESS"),"business gate");
  check(state().head===h&&$("impact").textContent.includes("实际 16"),"business error state incorrect");
  passed("production connect handler refuses well typed business error",{head:h});
  byText(right,"断开").click();await wait(()=>$("status").textContent.includes("E_SOURCE"),"port disconnect");
  check(state().head===h&&$("impact").textContent.includes("未对齐端口"),"missing port display");
  passed("production disconnect handler reports actual unaligned port");
  tree().find(x=>x.textContent.startsWith("ƒ probe")).click();await wait(()=>state().view.id==="probe","probe navigation");
  byText($("flow"),"常量 2").click();await wait(()=>$("object-properties").querySelectorAll("textarea").length===1,"constant properties");
  $("object-properties").querySelectorAll("textarea")[0].value="3";h=state().head;byText($("object-properties"),"提交常量修改").click();
  await wait(()=>state().head===h+1&&state().view?.definition?.body[0].value.value===3,"constant semantic commit");
  $("run-btn").click();await wait(()=>$("run-result").textContent.includes('"value": 3'),"new actual output");
  passed("production constant edit handler commits and real output3");
  $("project").value="master";$("project").emit("change");await wait(()=>state().view?.id==="compile"&&!state().editable,"master navigation");
  byText($("flow"),"展开 check ↗").click();await wait(()=>state().view?.id==="check","same compiler DefID navigation",20000);
  await wait(()=>$("notes").textContent.includes("入口静态检查"),"actual master note query");
  check($("insert-btn").disabled,"master semantic controls should be disabled");
  passed("production project tree switches to real master and opens same checker definition");
  check(!errors.length,"page script errors "+errors.join("\n"));
  process.removeListener("unhandledRejection",onUnhandled);
  fs.writeFileSync(path.join(ROOT,"evidence/editor-event-results.json"),JSON.stringify({scope:"production JS with minimal DOM adapter, real loopback HTTP/server/native checks; NOT browser rendering",rows},null,2)+"\n");
  console.log("Passed",rows.length,"production JS event groups, real backend");
 }finally{
  if(server){server.kill("SIGTERM");await new Promise(r=>server.once("exit",r))}
  fs.rmSync(temp,{recursive:true,force:true});
 }
})().catch(e=>{console.error(e);process.exitCode=1});
