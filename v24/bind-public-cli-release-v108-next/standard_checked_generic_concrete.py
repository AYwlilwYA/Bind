"""Analysis-only bounded concrete model, based on typed_case_witness.predict.
Existing value/primitive semantics reused; no executable IR rewriting.
Generic types only from actual pinned independent checker proof provider.
"""
import json,subprocess
from pathlib import Path
from experiments.object_view import sha,canon,Error,need
import typed_case_witness as model
import typed_match_evidence as ev
MODEL='56add74964003554977a33a7961b039a8aa8366c7ba2aa25656f25fcf0ae4d88'
HELPER='10eabe44eec76908d948a17afed74b6e0a337294a3ee0b22db3475bc3d1c10db'
require=model.require;value=model.typed_value
def raw(p):return model.raw(p)
def resolve(t,env,depth=0):
 require(depth<=6,'bounded type substitution')
 if isinstance(t,str):
  if t in env:return env[t] # Caller frame already verified closed, never recursively substitute callee name.
  require(ev.type_ok(t),'unresolved lexical type witness');return t
 require(type(t)is dict and len(t)==1,'unsupported type term')
 k,v=next(iter(t.items()))
 if k in ('list','map'):return {k:resolve(v,env,depth+1)}
 require(k in ('record','sum')and type(v)is dict and len(v)<=16,'unsupported type term')
 return {k:{n:resolve(x,env,depth+1)for n,x in v.items()}}
def checked_proof(helper,ir_path,ir,expected):
 # No externally supplied proof document is accepted by this adapter.
 need(raw(model.__file__)==MODEL and raw(helper)==HELPER,'E_ENGINE','exact old model and original verifier projection')
 need(raw(ir_path)==sha(ir)==expected,'E_PIN','exact original checked IR')
 r=subprocess.run([str(helper),str(ir_path),expected],capture_output=True,timeout=30)
 need(r.returncode==0 and len(r.stdout)<=1024*1024,'E_EVIDENCE','independent generic proof unavailable')
 q=json.loads(r.stdout);need(q['schema']=='bind.checked-generic-call-proof-v1'and q['source_of_proof']=='independent_schema5_final_program'and q['checked_ir_sha256']==q['checked_ir_raw_sha256']==expected and not q['activation_types_observed']and not q['approval_granted'],'E_PIN','exact checker proof identity')
 fs={f['index']:f for f in ir['functions']};rr={}
 for row in q['proof_rows']:
  f=fs[row['caller_index']];pc=row['pc'];i=f['code'][pc];g=fs[row['target_index']]
  need(f['id']==row['caller_definition_id']and g['id']==row['target_definition_id']and i['op']=='call'and i['pc']==pc and i['a']==g['index']and i['path']==row['source_path']and row['caller_type_params']==f['type_params']and set(row['checker_positive_lexical_seeds'])==set(g['type_params'])and bool(g['type_params']),'E_EVIDENCE','exact checked generic call identity')
  need(row['ordered_ports']==[{'dense_index':e,'port_id':g['ports'][e]['id']}for e in i['edges']]and len(row['ordered_ports'])==i['b']==len(g['ports'])and (f['index'],pc)not in rr,'E_EVIDENCE','exact unique ordered proof edges')
  rr[f['index'],pc]=row
 need(len(rr)==q['complete_positive_sites']and len(rr)+q['unknown_sites']==q['generic_call_sites'],'E_EVIDENCE','proof site counts')
 return q,rr
def concrete_slice(x):
 # Existing Value semantics: strict checked half-open List bounds; never Python clamping/negative indexes.
 require(len(x)==3 and type(x[0])is list,'only concrete List slice in new model')
 a,lo,hi=x;model.integer(lo);model.integer(hi);require(0<=lo<=hi<=len(a)<=256,'strict checked List slice bounds')
 return a[lo:hi]
def predict(ir,args,proof,max_steps=12000):
 fn={f['index']:f for f in ir['functions']};entry=fn[ir['entry']]
 require(1<=max_steps<=20000 and ir['schema']==5 and not ir['imports']and not ir['constraints']and not ir['atomic_regions'],'bounded pure checked scope')
 require(not entry['type_params']and set(args)=={p['id']for p in entry['ports']},'exact closed root args')
 require(all(not f['effect_mask']and not f['may_pause']and not f['requires_atomic']and (ev.typed(f)or f['exits']==['value'])for f in fn.values()),'unsupported activation')
 def frame(f,ports,env,external=False):
  require(set(env)==set(f['type_params'])and all(ev.type_ok(t)for t in env.values())and set(ports)=={p['id']for p in f['ports']},'complete known lexical frame types/ports')
  rt=resolve(f['returns'],env);require(ev.type_ok(rt),'unsupported resolved return type')
  pt={p['id']:resolve(p['type'],env)for p in f['ports']};require(all(ev.type_ok(t)for t in pt.values()),'unsupported resolved port type')
  return {'fn':f,'pc':0,'stack':[],'locals':{p['slot']:value(ports[p['id']],pt[p['id']],external)for p in f['ports']},'env':env,'return':rt}
 frames=[frame(entry,args,{},True)];events=[];dispatch=[];branches=[];matches=[];types=[];slices=[];steps=0
 events.append({'kind':'activation','definition':entry['id']})
 def pop(f,n):
  require(type(n)is int and 0<=n<=len(f['stack']),'checked abstract stack underflow')
  if not n:return []
  a=f['stack'][-n:];del f['stack'][-n:];return a
 while frames:
  require(steps<max_steps,'static dispatch budget exhausted');steps+=1
  f=frames[-1];d=f['fn'];pc=f['pc'];require(0<=pc<len(d['code']),'checked dispatch PC differs');i=d['code'][pc];op=i['op'];require(i['pc']==pc,'checked opcode index differs')
  dispatch.append([d['id'],pc,i['path'],len(f['stack'])]);f['pc']=pc+1;st=f['stack'];loc=f['locals'];env=f['env']
  if op=='const':
   v=i['literal'];require(type(v)in (int,bool,str,type(None)) or v==[],'unsupported const; only scalar or checked empty list')
   if type(v)is int:model.integer(v)
   st.append(v)
  elif op=='load':require(i['a']in loc,'unbound checked slot');st.append(loc[i['a']])
  elif op=='bind':loc[i['a']]=pop(f,1)[0]
  elif op=='unbind':loc.pop(i['a'],None)
  elif op=='list':require(i['a']<=256,'bounded list');st.append(pop(f,i['a']))
  elif op=='record':
   keys=i['literal'];require(type(keys)is list and len(keys)==i['a']and len(set(keys))==len(keys),'unsupported explicit map constructor/checked record table')
   st.append(dict(zip(keys,pop(f,i['a']))))
  elif op=='dup':require(st,'empty duplicate');st.append(st[-1])
  elif op=='pop':pop(f,1)
  elif op=='prim':
   require('literal'not in i,'attempt primitive outside static model');x=pop(f,i['b']);n=i['primitive']
   if n=='slice':
    v=concrete_slice(x);slices.append({'definition':d['id'],'pc':pc,'lo':x[1],'hi':x[2],'input_length':len(x[0]),'result_length':len(v)});st.append(v)
   else:st.append(model.primitive(n,x))
  elif op=='jump':f['pc']=i['a']
  elif op=='jump_false':
   cond=model.boolean(pop(f,1)[0]);f['pc']=pc+1 if cond else i['a'];branches.append([d['id'],pc,i['path'],cond,f['pc']]);events.append({'kind':'branch','definition':d['id'],'pc':pc,'actual':cond,'successor_pc':f['pc']})
  elif op=='call':
   g=fn[i['a']];edges=i['edges'];require(len(frames)<64 and g['index']not in [q['fn']['index']for q in frames]and len(edges)==i['b']==len(g['ports'])and sorted(edges)==list(range(len(edges))),'unsupported recursive/dynamic call')
   new_env={}
   if g['type_params']:
    q=proof.get((d['index'],pc));require(q is not None,'missing complete positive generic site proof')
    new_env={n:resolve(t,env)for n,t in q['checker_positive_lexical_seeds'].items()};require(set(new_env)==set(g['type_params'])and all(ev.type_ok(t)for t in new_env.values()),'unresolved lexical witness')
    types.append({'caller':d['id'],'pc':pc,'target':g['id'],'closed_type_environment':new_env,'scope':'predicted static frame, not observed runtime types'})
   vals=pop(f,i['b']);frames.append(frame(g,{g['ports'][z]['id']:v for z,v in zip(edges,vals)},new_env))
   events.append({'kind':'activation','definition':g['id'],'caller':d['id'],'checked_call_pc':pc})
  elif op=='variant':
   t=resolve(i['type'],env);c=i['case'];require(ev.type_ok(t)and type(t)is dict and set(t)=={'sum'}and c in t['sum'],'checked variant witness differs')
   st.append(model.SumValue(t,c,value(pop(f,1)[0],t['sum'][c])))
  elif op=='match':
   v=pop(f,1)[0];t=resolve(i['type'],env);require(isinstance(v,model.SumValue)and v.type==t,'checked match witness differs')
   arms={r['case']:r for r in i['arms']};require(set(arms)==set(v.type['sum'])and v.case in arms,'checked exhaustive arm table differs');arm=arms[v.case]
   if arm['bind_slot']>=0:loc[arm['bind_slot']]=v.payload
   f['pc']=arm['target_pc'];matches.append({'definition':d['id'],'pc':pc,'path':i['path'],'case':v.case,'payload':model.inspect(v.payload),'bind_slot':arm['bind_slot'],'successor_pc':f['pc']});events.append({'kind':'match','definition':d['id'],'pc':pc,'actual':v.case,'successor_pc':f['pc']})
  elif op=='end':
   v=pop(f,1)[0];require(not st and 0<=i['a']<len(d['exits']),'checked End differs');c=d['exits'][i['a']];rt=f['return']
   if ev.typed(d):v=model.SumValue(rt,c,value(v,rt['sum'][c]))
   else:v=value(v,rt)
   events.append({'kind':'return','definition':d['id'],'pc':pc,'exit':c});frames.pop()
   if not frames:return {'status':'predicted_normal','value':model.inspect(v),'steps':steps,'dispatch_path':dispatch,'branches':branches,'matches':matches,'events':events,'predicted_generic_frame_types':types,'predicted_slice_calls':slices}
   frames[-1]['stack'].append(v)
  else:raise model.Unknown('unsupported checked opcode '+op)
 raise model.Unknown('no normal return')
