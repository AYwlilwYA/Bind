#!/usr/bin/env python3
"""Bind compile-target: verified ordinary checked source -> direct Node JS statements."""
import argparse,hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
CORE_SHA='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
RUNTIME_SHA=hashlib.sha256(Path(__file__).with_name('runtime.mjs').read_bytes()).hexdigest()
class Refusal(Exception):pass
def need(x,m):
 if not x:raise Refusal(m)
def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def sha_bytes(b):return hashlib.sha256(b).hexdigest()
def strict_pairs(xs):
 d={}
 for k,v in xs:
  if k in d:raise Refusal('duplicate JSON member: '+k)
  d[k]=v
 return d
def read_json(b):return json.loads(b,object_pairs_hook=strict_pairs,parse_constant=lambda x: (_ for _ in ()).throw(Refusal('nonfinite JSON')))
def j(v):return json.dumps(v,ensure_ascii=True,separators=(',',':'),sort_keys=True,allow_nan=False)
def literal(v):
 if v is None:return 'null'
 if isinstance(v,bool):return 'true' if v else 'false'
 if type(v)==int:
  need(-(1<<63)<=v<(1<<63),'integer literal out of signed i64 range');return str(v)+'n'
 if isinstance(v,str):return j(v)
 if isinstance(v,list):return '['+','.join(map(literal,v))+']'
 if isinstance(v,dict):return 'rec('+j(sorted(v))+',['+','.join(literal(v[k]) for k in sorted(v))+'])'
 raise Refusal('not a supported ordinary JSON-tree literal')
def type_ok(t):
 if isinstance(t,str):return t in {'any','i64','bool','text','unit'}
 if isinstance(t,dict) and set(t)=={'list'}:return type_ok(t['list'])
 if isinstance(t,dict) and set(t)=={'record'}:return isinstance(t['record'],dict) and all(type_ok(a) for a in t['record'].values())
 if isinstance(t,dict) and set(t)=={'sum'}:return isinstance(t['sum'],dict) and bool(t['sum']) and all(type_ok(a) for a in t['sum'].values())
 if isinstance(t,dict) and set(t)=={'map'}:return type_ok(t['map'])
 return False
# Direct templates, not generated generic opcode dispatch or interpreter.
PRIMS={
 'add':(2,'range(i64(a[0])+i64(a[1]))'),'sub':(2,'range(i64(a[0])-i64(a[1]))'),'mul':(2,'range(i64(a[0])*i64(a[1]))'),
 'div':(2,'div(a[0],a[1])'),'mod':(2,'mod(a[0],a[1])'),'eq':(2,'eq(a[0],a[1])'),'ne':(2,'!eq(a[0],a[1])'),
 'lt':(2,'i64(a[0])<i64(a[1])'),'le':(2,'i64(a[0])<=i64(a[1])'),'gt':(2,'i64(a[0])>i64(a[1])'),'ge':(2,'i64(a[0])>=i64(a[1])'),
 'and':(2,'bool(a[0])&&bool(a[1])'),'or':(2,'bool(a[0])||bool(a[1])'),'not':(1,'!bool(a[0])'),'select':(3,'bool(a[0])?a[1]:a[2]'),
 'len':(1,'len(a[0])'),'get':(2,'get(a[0],a[1])'),'append':(2,'append(a[0],a[1])'),'remove':(2,'remove(a[0],a[1])'),
 'concat':(2,'bounded(str(a[0])+str(a[1]))'),'keys':(1,'keys(a[0])'),'has':(2,'hasKey(a[0],a[1])'),'put':(3,'put(a[0],a[1],a[2])'),
 'drop_key':(2,'drop(a[0],a[1])'),'is_list':(1,'Array.isArray(a[0])'),'is_record':(1,'record(a[0])'),
 'is_i64':(1,'typeof a[0]==="bigint"'),'is_bool':(1,'typeof a[0]==="boolean"'),'is_text':(1,'typeof a[0]==="string"'),'is_unit':(1,'a[0]===null'),
 'slice':(3,'slice(a[0],a[1],a[2])'),'i64_text':(1,'i64(a[0]).toString()'),'text_bytes':(1,'textBytes(a[0])'),'bytes_text':(1,'bytesText(a[0])')}
def invoke(core,args):
 p=subprocess.run([str(core),*map(str,args)],capture_output=True,timeout=60)
 x=read_json(p.stdout)
 need(p.returncode==0 and x.get('ok'),f"independent checked core refusal {x.get('code')}: {x.get('message')}")
 return x
def generate(ir):
 need(ir['schema'] in (1,5),'checked IR schema unsupported');need(not ir['imports'],'external capability imports unsupported')
 need(not ir.get('atomic_regions',[]),'atomic state unsupported')
 fs=ir['functions'];byid={f['id']:f for f in fs}
 need(0<len(fs)<=256 and sum(len(f['code']) for f in fs)<=32768,'JS target instruction/function limit')
 for f in fs:
  need(not f['type_params'] and not f['effect_mask'] and not f['requires_atomic'] and not f['may_pause'] and f['exits']==['value'],'generic/effectful/multi-exit function unsupported: '+f['id'])
  need(all(type_ok(p['type']) for p in f['ports']) and type_ok(f['returns']),'type unsupported: '+f['id'])
 need(set(byid)=={f['id'] for f in fs} and [f['index'] for f in fs]==list(range(len(fs))),'unexpected independent checked function table')
 constraints=ir.get('constraints',[])
 # Only pure data snapshots and exact enter/return predicates; no event,
 # transaction, external, dynamic callback or policy approval semantics.
 constraints_by={}
 for g in constraints:
  need(g['boundary'] in ('enter','return'),'constraint boundary unsupported')
  target=byid[g['target']];pred=byid[g['predicate']]
  need(pred['returns']=='bool','predicate must return bool')
  need(not any(b.get('dynamic_type_check') for b in g['bindings']),'dynamic constraint observation unsupported')
  bs={b['port']:b['observe'] for b in g['bindings']}
  need(set(bs)=={p['id'] for p in pred['ports']},'predicate binding mismatch')
  args=[]
  for port in pred['ports']:
   o=bs[port['id']]
   if o['kind']=='input':
    match=[p['slot'] for p in target['ports'] if p['id']==o.get('port')];need(len(match)==1,'constraint input absent');args.append(f'original[{match[0]}]')
   elif o['kind']=='result' and o.get('exit')=='value' and g['boundary']=='return':args.append('result')
   else:raise Refusal('constraint observation unsupported')
  constraints_by.setdefault((g['target'],g['boundary']),[]).append(f'guard(f{pred["index"]}([{",".join(args)}]),{j(g["id"])},{g["revision"]});')
 lines=[];mapping=[]
 def line(s):lines.append(s)
 for f in fs:
  idx=f['index'];line(f'// Stable DefID: {j(f["id"])}')
  line(f'function f{idx}(args){{enter();try{{let l=Array({len(f["locals"])}).fill(UNBOUND),s=[],pc=0;')
  for k,p in enumerate(f['ports']):line(f'l[{p["slot"]}]=check(args[{k}],{j(p["type"])});')
  line('const original=l.slice();')
  for guard in constraints_by.get((f['id'],'enter'),[]):line(guard)
  line('for(;;){switch(pc){')
  for row in f['code']:
   op=row['op'];pc=row['pc'];a=row['a'];b=row['b'];path=row['path']
   base_fields={'op','a','b','pc','path'};extra={'const':{'literal'},'record':{'literal'}|({'type'} if 'type'in row else set()),'call':{'edges'},'prim':{'primitive'},'variant':{'type','case'},'match':{'type','arms'}}.get(op,set())
   need(set(row)==base_fields|extra,'unknown checked instruction metadata/unsupported witness: '+op)
   line(f'case {pc}:{{tick({j(path)});')
   mapping.append({'def_id':f['id'],'pc':pc,'path':path,'generated_body_line':len(lines)})
   nextpc=f'pc={pc+1};break;'
   if op=='load':stmt=f's.push(load(l,{a}));'
   elif op=='bind':stmt=f'l[{a}]=pop(s);'
   elif op=='unbind':stmt=f'l[{a}]=UNBOUND;'
   elif op=='const':stmt=f's.push({literal(row["literal"])});'
   elif op=='dup':stmt='s.push(s[s.length-1]);'
   elif op=='pop':stmt='pop(s);'
   elif op=='list':
    need(set(row)<= {'op','a','b','pc','path'},'typed list witness unsupported');stmt=f's.push(bounded(take(s,{a})));'
   elif op=='record':
    if 'type' in row:
     t=row['type'];need(type_ok(t) and isinstance(t,dict) and set(t)=={'map'},'unsupported typed record witness')
     stmt=f's.push(mapValue({j(t)},{j(row["literal"])},take(s,{a})));'
    else:stmt=f's.push(rec({j(row["literal"])},take(s,{a})));'
   elif op=='variant':
    t=row['type'];k=row['case'];need(type_ok(t) and isinstance(t,dict) and set(t)=={'sum'} and k in t['sum'],'not a closed sum witness')
    stmt=f's.push(variant({j(t)},{j(k)},pop(s)));'
   elif op=='match':
    t=row['type'];arms=row['arms']
    need(type_ok(t) and isinstance(t,dict) and set(t)=={'sum'} and {x['case'] for x in arms}==set(t['sum']) and len(arms)==len(t['sum']),'match is not a closed exhaustive sum')
    need(all(set(x)=={'bind_slot','case','target_pc'} and (x['bind_slot'] is None or (type(x['bind_slot']) is int and -1<=x['bind_slot']<len(f['locals']))) and pc<x['target_pc']<a<=len(f['code']) for x in arms),'invalid checked match metadata')
    stmt=f'const subject=check(pop(s),{j(t)});switch(subject.case){{'
    for arm in arms:
     stmt+=f'case {j(arm["case"])}:'
     if arm['bind_slot'] is not None and arm['bind_slot']>=0:stmt+=f'l[{arm["bind_slot"]}]=subject.value;'
     stmt+=f'pc={arm["target_pc"]};break;'
    stmt+='default:throw new BindError("E_MATCH","unrecognized stable case");}break;';nextpc=''
   elif op=='prim':
    name=row['primitive'];need('attempt' not in row and name in PRIMS and b==PRIMS[name][0],'primitive/Attempt unsupported: '+name)
    stmt=f'const a=take(s,{b});s.push({PRIMS[name][1]});'
   elif op=='jump':stmt=f'pc={a};break;';nextpc=''
   elif op=='jump_false':stmt=f'pc=bool(pop(s))?{pc+1}:{a};break;';nextpc=''
   elif op=='call':
    target=fs[a];edges=row.get('edges');need(isinstance(edges,list) and sorted(edges)==list(range(len(target['ports']))) and b==len(edges),'call port order unsupported')
    # Edge list maps each already evaluated stack value to target port slot.
    inverse=[edges.index(p['slot']) for p in target['ports']]
    stmt=f'const a=take(s,{b});s.push(f{a}([{",".join("a["+str(i)+"]" for i in inverse)}]));'
   elif op=='end':
    stmt=f'const result=check(pop(s),{j(f["returns"])});'+''.join(constraints_by.get((f['id'],'return'),[]))+'return result;';nextpc=''
   else:raise Refusal('opcode unsupported: '+op)
   line(stmt+nextpc+'}')
  line('default:throw new BindError("E_IR","unknown generated continuation");}}}finally{leave()}}')
 return '\n'.join(lines)+'\n',mapping
def compile(source,core,out,manifest):
 need(sha_bytes(core.read_bytes())==CORE_SHA,'exact stable core digest mismatch')
 raw=source.read_bytes();source_obj=read_json(raw);canonical_source=canonical(source_obj);source_digest=sha_bytes(canonical_source)
 with tempfile.TemporaryDirectory() as work:
  p=Path(work)/'source.json';p.write_bytes(canonical_source)
  tr=invoke(core,['translate',p,'--expect-source-sha',source_digest]);need(tr.get('checked_ir_serializable') and tr.get('independent_transport_verified'),'no independently serializable checked output')
  ir=tr['ir'];wire=canonical(ir);digest=sha_bytes(wire)
  need(digest==tr['checked_ir_sha256'],'IR identity mismatch')
  p=Path(work)/'checked-ir.json';p.write_bytes(wire)
  ck=invoke(core,['check-ir',p,'--expect-ir-sha',digest]);need(ck.get('independent_transport_verified') and ck.get('checked_ir_sha256')==digest and ck.get('checked_ir_raw_sha256')==sha_bytes(wire),'independent check identity mismatch')
 body,mapping=generate(ir);runtime=Path(__file__).with_name('runtime.mjs').read_text();prefix=runtime+'\n'
 for m in mapping:m['generated_line']=m.pop('generated_body_line')+prefix.count('\n')
 entry=ir['functions'][ir['entry']];names=[p['id'] for p in entry['ports']]
 wrapper=f'''
// Generated executable, never the authoritative Bind source.
const SOURCE_SHA={j(source_digest)},IR_SHA={j(digest)};
try{{
 const argv=process.argv.slice(2);let raw=null;
 while(argv.length){{const k=argv.shift(),v=argv.shift();need(v!==undefined,'E_INPUT','missing argument');
 if(k==='--args'){{need(raw===null,'E_INPUT','duplicate args');raw=v}}
 else if(k==='--args-file'){{need(raw===null,'E_INPUT','duplicate args');raw=fs.readFileSync(v,'utf8')}}
 else if(k==='--budget'){{need(/^\\d+$/.test(v),'E_INPUT','invalid budget');budget=BigInt(v);need(budget>0n&&budget<=10000000n,'E_TARGET_LIMIT','JS budget cap')}}
 else throw new BindError('E_INPUT','unknown option '+k)}}
 const args=parse(raw??'{{}}');const names={j(names)};need(record(args)&&Object.keys(args).length===names.length&&names.every(k=>has(args,k)),'E_TYPE','exact named argument set required');
 const types={j([p['type'] for p in entry['ports']])};
 const value=f{entry['index']}(names.map((k,i)=>input(args[k],types[i])));
 console.log(stringify({{ok:true,mode:'javascript_direct_generated',value,steps,source_sha256:SOURCE_SHA,checked_ir_sha256:IR_SHA}}))
}}catch(e){{if(!(e instanceof BindError))throw e;console.log(stringify({{ok:false,mode:'javascript_direct_generated',code:e.code,message:e.message,path:e.path,steps,source_sha256:SOURCE_SHA,checked_ir_sha256:IR_SHA}}));process.exitCode=1}}
'''
 js=(prefix+body+wrapper).encode()
 m={'schema':'bind-compile-target-js-v1','source_sha256':source_digest,'source_raw_sha256':sha_bytes(raw),'checked_ir_sha256':digest,'core_sha256':CORE_SHA,'artifact_sha256':sha_bytes(js),'runtime_sha256':RUNTIME_SHA,'entry_def_id':entry['id'],'definitions':[{'def_id':f['id'],'ports':[p['id'] for p in f['ports']]} for f in ir['functions']],'mapping':mapping,'execution':'direct generated Node JS, no uploaded source re-interpretation','limits':{'input_bytes':1048576,'value_bytes':1048576,'value_nodes':100000,'value_depth':64,'call_depth':512,'budget':10000000},'constraints':ir.get('constraints',[]),'authority':'derived artifact only; source unchanged; no approval/publish'}
 need(not out.exists() and not manifest.exists() and out!=manifest,'output exists or collision')
 # Syntax admission is real Node parser, then exclusive publication.
 with tempfile.TemporaryDirectory() as t:
  p=Path(t)/'check.mjs';p.write_bytes(js);subprocess.run(['node','--check',str(p)],check=True,capture_output=True,timeout=30)
 with out.open('xb') as f:f.write(js)
 with manifest.open('xb') as f:f.write(canonical(m)+b'\n')
 return m
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['compile-target']);p.add_argument('--target',choices=['js'],required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--core',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--manifest',type=Path)
 a=p.parse_args()
 try:
  m=compile(a.source,a.core,a.output,a.manifest or a.output.with_suffix('.manifest.json'));print(json.dumps({'ok':True,'artifact_sha256':m['artifact_sha256'],'checked_ir_sha256':m['checked_ir_sha256'],'source_sha256':m['source_sha256'],'entry':m['entry_def_id']}))
 except (Refusal,ValueError,subprocess.SubprocessError,OSError) as e:print(json.dumps({'ok':False,'code':'E_TARGET_UNSUPPORTED','error':str(e)}));sys.exit(1)
