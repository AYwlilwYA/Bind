// Shared checked-value helpers. No source / IR loader / opcode interpreter.
import fs from 'node:fs';
const MIN=-(1n<<63n),MAX=(1n<<63n)-1n,UNBOUND=Symbol('unbound');
let steps=0n,budget=1000000n,depth=0,maxDepth=512,where=null;
const listWitness=new WeakMap();
function listCopy(a,items){const t=listWitness.get(a);if(t)listWitness.set(items,t);return bounded(items)}
class BindError extends Error{constructor(code,msg,path=where){super(msg);this.code=code;this.path=path}}
function need(ok,code,msg){if(!ok)throw new BindError(code,msg)}
function i64(x){need(typeof x==='bigint','E_TYPE','expected i64');return x}
function range(n){need(n>=MIN&&n<=MAX,'E_OVERFLOW','i64 overflow');return n}
function bool(x){need(typeof x==='boolean','E_TYPE','expected bool');return x}
function str(x){need(typeof x==='string','E_TYPE','expected text');return x}
function validText(s){need(!/[\uD800-\uDFFF]/u.test(s),'E_TYPE','invalid Unicode scalar text');return s}
function record(x){return x!==null&&typeof x==='object'&&!Array.isArray(x)}
function has(x,k){return Object.hasOwn(x,k)}
function rec(keys,vals){const x=Object.create(null);keys.forEach((k,i)=>x[k]=vals[i]);return bounded(x)}
function bounded(x){
 // A conservative JS-specific supported domain. Reject clearly rather than
 // approximate native heap resource limits or hide target-dependent behavior.
 let nodes=0,bytes=0;function visit(v,d){need(++nodes<=100000&&d<=64,'E_TARGET_LIMIT','JS logical value bound');
 bytes+=8;if(typeof v==='string'){validText(v);bytes+=Buffer.byteLength(v)}
 else if(Array.isArray(v)){for(const t of v)visit(t,d+1)}
 else if(record(v)){for(const k of Object.keys(v)){validText(k);bytes+=8+Buffer.byteLength(k);visit(v[k],d+1)}}
 need(bytes<=1024*1024,'E_TARGET_LIMIT','JS logical value bytes bound')}
 visit(x,0);return x
}
function eq(a,b){
 if(typeof a!==typeof b)return false;if(a===b)return true;
 if(Array.isArray(a))return Array.isArray(b)&&a.length===b.length&&a.every((x,i)=>eq(x,b[i]));
 if(record(a)&&record(b)){const ak=Object.keys(a),bk=Object.keys(b);return ak.length===bk.length&&ak.every(k=>has(b,k)&&eq(a[k],b[k]))}
 return false
}
function div(a,b){a=i64(a);b=i64(b);need(b!==0n,'E_DIV_ZERO','division by zero');return range(a/b)}
function mod(a,b){a=i64(a);b=i64(b);need(b!==0n,'E_DIV_ZERO','division by zero');return range(a%b)}
function get(a,k){
 if(record(a)){need(typeof k==='string'&&has(a,k),'E_BOUNDS','missing record field');return a[k]}
 need(Array.isArray(a)&&typeof k==='bigint'&&k>=0n&&k<BigInt(a.length),'E_BOUNDS','invalid collection index');return a[Number(k)]
}
function len(a){if(Array.isArray(a))return BigInt(a.length);if(record(a))return BigInt(Object.keys(a).length);
 if(typeof a==='string')return BigInt([...a].length);throw new BindError('E_TYPE','len expects collection/text')}
function append(a,b){need(Array.isArray(a),'E_TYPE','append expects list');const t=listWitness.get(a);return listCopy(a,[...a,t?check(b,t.list):b])}
function put(a,k,b){
 if(record(a)){str(k);return rec([...Object.keys(a).filter(x=>x!==k),k],[...Object.keys(a).filter(x=>x!==k).map(x=>a[x]),b])}
 need(Array.isArray(a)&&typeof k==='bigint','E_TYPE','put expects record text or list/i64');get(a,k);let copy=a.slice();const t=listWitness.get(a);copy[Number(k)]=t?check(b,t.list):b;return listCopy(a,copy)
}
function remove(a,k){need(Array.isArray(a)&&typeof k==='bigint','E_BOUNDS','invalid remove index');get(a,k);return listCopy(a,a.filter((_,i)=>BigInt(i)!==k))}
function keys(a){need(record(a),'E_TYPE','keys expects record');return Object.keys(a).sort((x,y)=>Buffer.compare(Buffer.from(x),Buffer.from(y)))}
function hasKey(a,k){need(record(a)&&typeof k==='string','E_TYPE','has expects record and text key');return has(a,k)}
function drop(a,k){need(record(a),'E_TYPE','drop_key expects record');str(k);const ks=Object.keys(a).filter(x=>x!==k);return rec(ks,ks.map(x=>a[x]))}
function slice(a,l,h){l=i64(l);h=i64(h);const s=Array.isArray(a)?a:[...str(a)];need(l>=0n&&h>=l&&h<=BigInt(s.length),'E_BOUNDS','invalid half-open slice');const out=s.slice(Number(l),Number(h));return typeof a==='string'?out.join(''):listCopy(a,out)}
function tick(path){where=path;if(steps>=budget)throw new BindError('E_BUDGET','instruction budget exhausted');steps++}
function positive(t){if(typeof t==='string')return t!=='any';if(t.list!==undefined)return positive(t.list);return Object.values(t.record).every(positive)}
function shape(actual,formal){if(formal==='any')return true;if(typeof actual==='string'||typeof formal==='string')return actual===formal;if(actual.list!==undefined&&formal.list!==undefined)return shape(actual.list,formal.list);if(actual.record!==undefined&&formal.record!==undefined){let a=Object.keys(actual.record),b=Object.keys(formal.record);return a.length===b.length&&a.every(k=>has(formal.record,k)&&shape(actual.record[k],formal.record[k]))}return false}
function check(v,t){
 if(t==='any'){need(v!==UNBOUND,'E_REF','unbound');return v}
 if(t==='i64')return i64(v);if(t==='bool')return bool(v);if(t==='text')return str(v);
 if(t==='unit'){need(v===null,'E_TYPE','expected unit');return v}
 if(t.list!==undefined){need(Array.isArray(v),'E_TYPE','expected list');const old=listWitness.get(v);need(!old||shape(old,t),'E_TYPE','typed list witness mismatch');const witness=old||(positive(t)?t:null);const values=v.map(x=>check(x,(witness||t).list));if((old||!witness)&&values.every((x,i)=>x===v[i]))return v;if(witness)listWitness.set(values,witness);return bounded(values)}
 if(t.record!==undefined){need(record(v)&&Object.keys(v).length===Object.keys(t.record).length,'E_TYPE','expected exact record');const ks=Object.keys(t.record);const vs=ks.map(k=>{need(has(v,k),'E_TYPE','missing record field');return check(v[k],t.record[k])});return vs.every((x,i)=>x===v[ks[i]])?v:rec(ks,vs)}
 throw new BindError('E_TARGET_UNSUPPORTED','unsupported target type')
}
function pop(s){need(s.length,'E_IR','target stack underflow');return s.pop()}
function take(s,n){need(s.length>=n,'E_IR','target stack underflow');return s.splice(s.length-n,n)}
function load(l,k){need(l[k]!==UNBOUND,'E_REF','unbound local');return l[k]}
function guard(ok,id,revision){where='$/constraints/'+id;need(bool(ok),'E_CONSTRAINT','constraint '+id+'@'+revision+': predicate returned false')}
function enter(){need(++depth<=maxDepth,'E_TARGET_LIMIT','JS call depth cap')}
function leave(){depth--}
// Exact JSON integer tokens, duplicate member rejection, no float or implicit coercion.
function parse(raw){
 need(Buffer.byteLength(raw)<=1024*1024,'E_TARGET_LIMIT','JS input byte cap');let i=0;
 function ws(){while(i<raw.length&&/[ \t\r\n]/.test(raw[i]))i++}
 function expect(ch){ws();need(raw[i++]===ch,'E_JSON','expected '+ch)}
 function text(){ws();need(raw[i]==='"','E_JSON','expected text');let a=i++;while(i<raw.length){let ch=raw[i++];if(ch==='\\'){i++;continue}if(ch==='"'){try{return validText(JSON.parse(raw.slice(a,i)))}catch(e){if(e instanceof BindError)throw e;throw new BindError('E_JSON','invalid string')}}}throw new BindError('E_JSON','unterminated text')}
 function val(d){need(d<=64,'E_TARGET_LIMIT','JS JSON nesting cap');ws();let ch=raw[i];if(ch==='"')return text();
 if(ch==='['){i++;let out=[];ws();if(raw[i]===']'){i++;return out}while(true){out.push(val(d+1));ws();if(raw[i]===']'){i++;return out}expect(',')}}
 if(ch==='{'){i++;let out=Object.create(null);ws();if(raw[i]==='}'){i++;return out}while(true){let k=text();need(!has(out,k),'E_JSON','duplicate member');expect(':');out[k]=val(d+1);ws();if(raw[i]==='}'){i++;return out}expect(',')}}
 for(const [k,v] of [['true',true],['false',false],['null',null]])if(raw.startsWith(k,i)){i+=k.length;return v}
 const m=/^-?(?:0|[1-9]\d*)/.exec(raw.slice(i));need(m,'E_JSON','invalid JSON token');i+=m[0].length;
 need(!/[.eE]/.test(raw[i]??''),'E_TARGET_UNSUPPORTED','non-i64 JSON number');return range(BigInt(m[0]))
 }let v=val(0);ws();need(i===raw.length,'E_JSON','trailing input');return bounded(v)
}
const stringify=x=>JSON.stringify(x,(k,v)=>typeof v==='bigint'?JSON.rawJSON(v.toString()):v);
