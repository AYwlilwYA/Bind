"""Proposed derived C value code generation from exact admitted schema5 IR.

Pure typed direct C code per checked PC, no runtime opcode interpreter,
no C source input/body, no authority or original compiler change.
This is the bounded value-target research renderer; the separate public wrapper is an adaptation of the verified private experiment.
"""
import argparse,json,pathlib,hashlib,re,sys
import typed_cfg as Q
P=pathlib.Path
HEADER_SHA='2fa94fa78cbd341fdffeb09f49e61e7499808a05023dea3ae7386b74c23d35fc'
# Deliberate per-transport-type finite storage capacities, not Bind
# language limits. Other descriptors/lengths require explicit new proof.
U8=Q.U8;I64=Q.I64;BOOL=Q.BOOL;TEXT=Q.TEXT
PTR=('record',(('offset',I64),('region',I64)))
CELL=('record',(('bits',('int',64,False)),('bytes',PTR),('size',('int',64,False)),('tag',U8)))
ARG=('record',(('data',('list',U8)),('handle_present',BOOL),('kind',('int',32,False)),('present',BOOL),('size',('int',64,False))))
# New explicit research value target capacities; original V137 remains unchanged.
BASE_CAPS={('list',U8):4097,('list',CELL):33,('list',ARG):4}
CAPS=dict(BASE_CAPS)
def need(x,m):Q.need(x,m)
def typeid(t):return 'tv_'+Q.sha(Q.can(t))[:24]
def fieldid(k):
 need(re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',k) is not None and len(k)<=60,'exact reversible ASCII user field identifier only')
 return 'f_'+k
def intid(t):
 need(Q.isint(t),'exact scalar');return ('i'if t[2]else'u')+str(t[1])
def ctype(t):
 if Q.isint(t):return ('int'if t[2]else'uint')+str(t[1])+'_t'
 if t==BOOL:return 'bool'
 if t==TEXT:return 'const char *'
 need(t[0]in ('list','record'),'bounded C value type only')
 return typeid(t)
def stack(i,t):return 'v_'+str(i)+'_'+Q.sha(Q.can(t))[:24]
def slot(i):return 'l_'+str(i)
def quote(s):return json.dumps(s,ensure_ascii=True)
def literal(t,x):
 need(Q.isint(t),'integer literal')
 return 'bindw_'+intid(t)+'_const(UINT64_C(0x'+format(x%(1<<t[1]),'0'+str(t[1]//4)+'x')+'))'
def bits(t,h):return literal(t,int(h,16))
def fnname(f):return 'bind_value_'+Q.sha(f['id'].encode())[:24]
def io_name(t,r):return ('read_'if r else'write_')+typeid(t)
def types_used(sigs,pfs):
 out=set()
 def add(t):
  if t in out:return
  if t[0]=='list':
   need(t in CAPS,'unregistered bounded list representation');add(t[1])
  elif t[0]=='record':
   need(len(set(fieldid(k)for k,_ in t[1]))==len(t[1]),'record field C identity collision')
   for _,v in t[1]:add(v)
  out.add(t)
 for (p,r),pf in zip(sigs,pfs):
  for _,t in p:add(t)
  add(r)
  for t in pf['slottypes'].values():add(t)
  for before,after in zip(pf['states'].values(),pf['post'].values()):
   for a in (before,after):
    for f in a[0]:add(f[0])
 need(len(set(typeid(t)for t in out))==len(out),'type C identity collision')
 return out
def prepare_private_scalar_lists(ir,sigs,pfs):
 # Existing public target capacities stay exact. Every additional
 # private list capacity comes from complete typed reachable inventory.
 CAPS.clear();CAPS.update(BASE_CAPS)
 private=set()
 def visit(t,top,signature=False):
  if t[0]=='list':
   if t not in BASE_CAPS:
    need(top and not signature and (t[1]==BOOL or Q.isint(t[1])),'only unnested private fixed-scalar list type')
    private.add(t)
   visit(t[1],False,signature)
  elif t[0]=='record':
   for _,v in t[1]:visit(v,False,signature)
 for args,ret in sigs:
  visit(ret,True,True)
  for _,t in args:visit(t,True,True)
 for p in pfs:
  for t in p['slottypes'].values():visit(t,True)
  for pc,st in p['states'].items():
   for facts in (st[0],p['post'][pc][0]):
    for x in facts:visit(x[0],True)
 maxima={t:0 for t in private};sites={t:[]for t in private}
 for fi,(f,p) in enumerate(zip(ir['functions'],pfs,strict=True)):
  for pc,st in p['states'].items():
   after=p['post'][pc];z=f['code'][pc];op=z['op']
   if op in ('bind','jump','jump_false','end') or not after[0]:continue
   t=after[0][-1][0]
   if t not in private:continue
   if op=='list':
    need(type(z['a'])is int and 1<=z['a']<=64,'bounded private scalar list constructor')
    maxima[t]=max(maxima[t],z['a'])
   elif op=='load':
    need(st[1][z['a']] is not None and st[1][z['a']][0]==t,'definite same-type private list copy')
   elif op=='prim':
    need(z['primitive'] in ('put','slice') and z['b']==3 and st[0][-3][0]==t,'only nonexpanding private list transform')
   else:raise ValueError('unsupported private scalar list producer')
   sites[t].append([fi,pc,op,z.get('primitive'),z['a']])
 need(all(n>0 for n in maxima.values()),'every private scalar list needs an admitted constructor origin')
 CAPS.update(maxima)
 return [{'type':t,'capacity':maxima[t],'actual_typed_producers':sorted(sites[t])}for t in sorted(private,key=Q.can)]
def ordered_types(ts):
 result=[];done=set()
 def visit(t):
  if t in done:return
  if t[0]=='list':visit(t[1])
  if t[0]=='record':
   for _,v in t[1]:visit(v)
  done.add(t);result.append(t)
 for t in sorted(ts,key=Q.can):visit(t)
 return result
def model_bytes(t):
 if Q.isint(t):return 8
 if t==BOOL:return 8
 if t==TEXT:return 8
 if t[0]=='list':return 16+CAPS[t]*model_bytes(t[1])
 return 16+sum(model_bytes(v)+8 for _,v in t[1])
def render(ir):
 sigs,pfs,edges=Q.inspect_ir(ir);fs=ir['functions'];private_caps=prepare_private_scalar_lists(ir,sigs,pfs);ts=types_used(sigs,pfs)
 # Separate reviewed same-type storage proof from actual checked graph;
 # external allocation plans never authorize the rendering.
 proof_path=P(__file__).resolve().parent/'storage_proof.py'
 need(proof_path.is_file() and not proof_path.is_symlink() and hashlib.sha256(proof_path.read_bytes()).hexdigest()=='618d06f1187de684b9254f82e503cf2a8057b69d2a985b3df891f122e6f9c4c2','exact reviewed storage proof source')
 import storage_proof as SP
 need(P(SP.__file__).resolve()==proof_path,'exact loaded storage proof module')
 allocations=[SP.analyze(Q,sys.modules[__name__],f,p,s)for f,p,s in zip(fs,pfs,sigs,strict=True)]
 names=[fnname(f)for f in fs];need(len(set(names))==len(names),'DefID C collision')
 declaration=['#include "bind_checked_width.h"','#include <inttypes.h>','#include <string.h>','#include <errno.h>',
              '/* Generated from independently checked Bind IR. No opcode dispatch loop, no original C input. */']
 for t in ordered_types(ts):
  if t[0]=='list':declaration.append(f'typedef struct {{ size_t n; {ctype(t[1])} item[{CAPS[t]}]; }} {ctype(t)};')
  elif t[0]=='record':declaration.append('typedef struct { '+' '.join(ctype(v)+' '+fieldid(k)+';'for k,v in t[1])+' } '+ctype(t)+';')
 def proto(i):
  p,r=sigs[i]
  return f'static {ctype(r)} {names[i]}('+(', '.join(ctype(t)+' '+slot(k)for k,t in p)or'void')+')'
 code=declaration+[proto(i)+';'for i in range(len(fs))]
 mapping=[];frame_bounds=[]
 for fi,(f,pf)in enumerate(zip(fs,pfs)):
  params,r=sigs[fi];pids=dict(params);body=[proto(fi)+' {'];rows=f['code']
  pa=allocations[fi];groups=pa['typed_storage_groups'];assigned=pa['original_to_storage'];param_names=set(pa['param_symbols'])
  need(param_names=={slot(k)for k in pids}and not set(assigned)&param_names,'all original by-value parameter objects distinct')
  def name(n,t):
   if n in param_names:
    need(n in {slot(k)for k in pids if pids[k]==t},'exact original parameter type')
    return n
   need(n in assigned,'unallocated original typed name')
   g=assigned[n];need(type(g)is int and 0<=g<len(groups) and groups[g]['type']==t and n in groups[g]['members'],'exact proved same-type storage mapping')
   return 'storage_'+str(g)
  def cslot(k):return name(slot(k),pf['slottypes'][k])
  def cstack(i,t):return name(stack(i,t),t)
  for i,g in enumerate(groups):
   need(g['members'] and all(assigned[n]==i for n in g['members']),'complete reviewed typed local storage group')
   body.append('  '+ctype(g['type'])+' storage_'+str(i)+';')
  bound=sum(model_bytes(t)for t in pids.values())+sum(model_bytes(g['type'])for g in groups)
  need(bound==pa['new_model_frame_bytes'],'same original conservative type-size accounting')
  need(bound<=1024*1024,'bounded C local value storage estimate exceeded');frame_bounds.append(bound)
  body.append('  goto pc_0;')
  pm=[]
  for pc,st in sorted(pf['states'].items()):
   z=rows[pc];op=z['op'];a,b=z['a'],z['b'];before=st[0];after=pf['post'][pc][0]
   sn=lambda i:cstack(i,before[i][0]);dest=lambda:cstack(len(after)-1,after[-1][0])
   pop=lambda n:[sn(i)for i in range(len(before)-n,len(before))]
   typ=lambda i:before[i][0]
   emit=[]
   if op=='const':
    x=z['literal'];k=after[-1][0]
    v='true'if x is True else'false'if x is False else literal(k,x)if type(x)is int else quote(x)
    emit.append(dest()+' = '+v+';')
   elif op=='const_int':emit.append(dest()+' = '+bits(after[-1][0],z['literal']['bits_hex'])+';')
   elif op=='load':emit.append(dest()+' = '+cslot(a)+';')
   elif op=='bind':emit.append(cslot(a)+' = '+sn(len(before)-1)+';')
   elif op=='record':
    vs=pop(a);fields=z['literal'];emit.append(dest()+' = ('+ctype(after[-1][0])+'){'+', '.join('.'+fieldid(k)+' = '+v for k,v in zip(fields,vs))+'};')
   elif op=='list':
    t=after[-1][0];need(t in CAPS and 0<a<=CAPS[t],'typed list construction capacity')
    vs=pop(a);emit.append(dest()+' = ('+ctype(t)+'){.n = '+str(a)+', .item = {'+', '.join(vs)+'}};')
   elif op=='prim':
    vs=pop(b);n=z['primitive'];ts0=[x[0]for x in before[-b:]];d=dest()
    if n=='add':expr=f'bindw_i64_add_checked({vs[0]}, {vs[1]})'
    elif n in ('eq','ne','lt','gt','ge'):
     if ts0[0]==BOOL:expr=f'({vs[0]} {"=="if n=="eq"else"!="} {vs[1]})'
     else:expr=f'bindw_{intid(ts0[0])}_{n}({vs[0]}, {vs[1]})'
    elif n=='not':expr='!'+vs[0]
    elif n=='select':expr=f'({vs[0]} ? {vs[1]} : {vs[2]})'
    elif n=='len':expr=f'(int64_t){vs[0]}.n'
    elif n=='get':
     t=ts0[0]
     if t[0]=='record':
      k=before[-1][1];need(k in dict(t[1]),'exact proven field literal');expr=vs[0]+'.'+fieldid(k)
     else:
      emit.append(f'if ({vs[1]} < 0 || (uint64_t){vs[1]} >= {vs[0]}.n) bw_trap("E_BOUNDS");')
      expr=f'{vs[0]}.item[(size_t){vs[1]}]'
    elif n=='put':
     t=ts0[0]
     # Operand values already loaded by value. Only the result temporary may
     # reuse the popped collection identity; no program local is mutated.
     if t[0]=='list':
      need(t in CAPS,'bounded persistent list type')
      emit.append(f'if ({vs[1]} < 0 || (uint64_t){vs[1]} >= {vs[0]}.n) bw_trap("E_BOUNDS");')
      emit.append(f'{d} = {vs[0]};')
      emit.append(f'{d}.item[(size_t){vs[1]}] = {vs[2]};')
     elif t[0]=='record':
      fields=dict(t[1]);key=before[-2][1]
      need(ts0[1]==TEXT and key in fields and fields[key]==ts0[2],'exact proven existing record field replacement')
      emit.append(f'{d} = {vs[0]};')
      emit.append(f'{d}.{fieldid(key)} = {vs[2]};')
     else:raise ValueError('unsupported checked persistent replacement shape')
     expr=None
    elif n=='slice':
     emit.append(f'if ({vs[1]} < 0 || {vs[2]} < {vs[1]} || (uint64_t){vs[2]} > {vs[0]}.n) bw_trap("E_BOUNDS");')
     # memmove permits same typed popped-temp destination, both bounds
     # already checked. Logical length distinguishes unused storage.
     emit.append(f'{d} = {vs[0]};')
     emit.append(f'memmove({d}.item, {d}.item + (size_t){vs[1]}, (size_t)({vs[2]} - {vs[1]}) * sizeof({d}.item[0]));')
     emit.append(f'{d}.n = (size_t)({vs[2]} - {vs[1]});')
     expr=None
    else:raise ValueError('unsupported checked primitive')
    if expr is not None:emit.append(d+' = '+expr+';')
   elif op in ('int_binary','bit_binary','int_compare','shift'):
    vs=pop(2);k=intid(typ(len(before)-2));n=z['operator']
    if op=='int_binary':n+='_'+z['overflow']
    emit.append(dest()+' = bindw_'+k+'_'+n+'('+', '.join(vs)+');')
   elif op=='cast_int':
    i=len(before)-1;emit.append(dest()+' = bindw_'+intid(typ(i))+'_to_'+intid(after[-1][0])+'_'+z['mode']+'('+sn(i)+');')
   elif op=='call':
    vs=pop(b);by=dict(zip(z['edges'],vs));ordered=[by[i]for i in range(len(sigs[a][0]))]
    emit.append(dest()+' = '+names[a]+'('+', '.join(ordered)+');')
   elif op=='end':emit.append('return '+sn(len(before)-1)+';')
   elif op=='jump':emit.append(f'goto pc_{a};')
   elif op=='jump_false':emit.append(f'if (!{sn(len(before)-1)}) goto pc_{a}; else goto pc_{pc+1};')
   else:raise ValueError('unsupported checked instruction')
   if op not in ('jump','jump_false','end'):emit.append(f'goto pc_{pc+1};')
   body.append(f'pc_{pc}:');body.extend('  '+e for e in emit)
   pm.append({'pc':pc,'path':z['path'],'op':op,'stack_before':[x[0]for x in before],'stack_after':[x[0]for x in after],'c_label':f'pc_{pc}'})
  body.append('}');code+=body;mapping.append({'definition_id':f['id'],'c_symbol':names[fi],'ports':f['ports'],'instructions':pm,'unreachable_not_emitted':pf['unreachable']})
 # Finite acyclic value-frame estimates exclude compiler internal spills.
 # Runtime stack limit and time are C platform/resource conditions, not
 # original VM fuel equivalence.
 def depth(i):return frame_bounds[i]+max([depth(j)for j in edges[i]]or[0])
 need(max(map(depth,range(len(fs))))<=2*1024*1024,'bounded C value frame estimate')
 return '\n'.join(code)+'\n',dict(functions=mapping,conservative_local_value_bytes=frame_bounds,conservative_call_chain_value_bytes=max(map(depth,range(len(fs)))),capacity_by_type={typeid(t):n for t,n in CAPS.items()},private_scalar_list_capacity_proof=private_caps,c_protocol='not implemented in phase1',vm_fuel_equivalence=False)
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('--ir',type=P,required=True);a.add_argument('--expect-ir-sha256',required=True);a.add_argument('--header',type=P,required=True);a.add_argument('--output',type=P,required=True);x=a.parse_args()
 raw=x.ir.read_bytes();need(Q.sha(raw)==x.expect_ir_sha256,'exact checked IR pin required');ir=Q.strict(raw);need(Q.can(ir)==raw,'canonical checked IR bytes')
 need(Q.sha(x.header.read_bytes())==HEADER_SHA,'existing exact width helper required')
 c,m=render(ir);need(not x.output.exists(),'new output directory required');x.output.mkdir()
 (x.output/'program.c').open('xb').write(c.encode());(x.output/'map.json').open('xb').write(Q.can(m));(x.output/'bind_checked_width.h').open('xb').write(x.header.read_bytes())
 print(Q.can({'ok':True,'generated_only':True,'source_authority_verified_here':False,'native':False,'protocol_ready':False}).decode())
if __name__=='__main__':main()
