"""One exact GCC14 typed CFG/SSA root -> ordinary Bind value spans.
Run ONLY using the separate fresh compiler entry, never arbitrary caller dumps.
Original C bytes remain a foreign input, not an alternate authority.
"""
import re
import memory_ssa as M
from memory_ssa import need,can,sha,ref,v,bind,end,prim,cast,iff,loop,CMP,AR,BIT,SH
U8T=(8,False);U32T=(32,False);U64T=(64,False)
U32=M.U32;U64=M.U64;SPAN={'list':M.U8};RO=M.RO

def lower_type(t):
 # GCC byte loads represented by exact zero-extended unsigned value.
 # No stored narrow operations or implicit scalar signed promotions.
 need(t in (RO,U8T,U32T,U64T),'unsupported actual scalar/readonly byte pointer type')
 return 'i64' if t==RO else U64 if t==U64T else U32

def integer(x):return bool(re.fullmatch(r'-?[0-9]+',x))

def root_contract(f,c):
 need(type(c)is dict and set(c)=={'table','data','length','seed','table_extent','max_data_length'} and type(c['table_extent'])is int and c['table_extent']==256 and type(c['max_data_length'])is int and c['max_data_length']==4096,'explicit table/data extent and caller readonly contract')
 names=[c[k]for k in ('table','data','length','seed')]
 need(all(type(x)is str for x in names)and len(set(names))==4 and f.params==list(zip(names,(RO,RO,U64T,U32T))) and f.returns==U32T and f.link=='extern','actual declared C LP64 signature/order differs')
 need(not f.arrays and all(t in (RO,U8T,U32T,U64T)for t in f.declared.values()),'no stack arrays, writable pointers, signed promotions, or unsupported typed locals')
 need(set(f.access)<={names[0]} and (not f.access or f.access[names[0]]==256),'compiler access extent differs from explicit contract')
 return names

def origin_proof(f,a,spans):
 # Finite monotone origin sets across actual definitions including cyclic
 # same-origin phi. Mixed or unresolved base is never guessed.
 ptrs={n for n in a['defs']if f.typeof(n)==RO};dep={}
 def src(n):
  need(not integer(n)and not n.startswith(('*','&'))and f.typeof(n)==RO,'actual readonly pointer operand required')
  if n.endswith('(D)'):
   q=f.paramof(n);need(q in spans,'pointer parameter has no explicit readonly extent')
   return q
  need(n in ptrs,'unbound readonly pointer origin');return n
 for n in ptrs:
  x=a['orig'][n]
  if x[0]=='phi': ds=[src(z)for _,z in x[2]]
  else:
   need(x[0]=='assign'and x[1] in ('pointer_plus_expr','ssa_name','parm_decl','var_decl','nop_expr'),'unsupported pointer SSA conversion or escape')
   op,_,s,t=x[1:]
   need((op=='pointer_plus_expr')==(t!='NULL'),'exact pointer copy or forward byte offset arity')
   if t!='NULL':need(integer(t)and 0<=int(t)<=4096 or not integer(t)and f.typeof(t)==U64T,'only actual nonnegative bounded forward byte delta or unsigned LP64 scalar')
   ds=[src(s)]
  dep[n]=ds
 need(not set(spans)&ptrs,'compiler pointer identity collision');origins={n:{n}for n in spans};origins.update({n:set()for n in ptrs})
 for _ in range(len(ptrs)+1):
  change=False
  for n,ds in dep.items():
   z=set().union(*(origins[x]for x in ds))
   if z!=origins[n]:origins[n]=z;change=True
  if not change:break
 need(all(len(origins[n])==1 for n in ptrs),'unresolved or mixed-origin pointer phi')
 # Each incoming edge separately same proven base, not just chosen value.
 need(all(all(origins[d]==origins[n]for d in ds)for n,ds in dep.items()),'mixed pointer assignment base')
 return {n:next(iter(origins[n]))for n in ptrs}

def lower(f,contract):
 table,data,length,seed=root_contract(f,contract);spans=(table,data);a=M.analyze(f);B=f.blocks
 need(len(a['defs'])<=48 and len(B)<=32 and all(x[0]not in ('store','call','clobber')for rr in B.values()for x in rr),'bounded single activation readonly no stores/calls/lifetime ends')
 origins=origin_proof(f,a,spans)
 def port(n):return f.port(n)
 def slot(n):return f.slot(n)
 need(len({slot(n)for n in a['defs']})==len(a['defs']) and len({port(n)for n,t in f.params})==4,'stable identity collision')
 def lens(n):return prim('len',ref(port(n)))
 def base(n):
  need(f.typeof(n)==RO,'actual readonly pointer required')
  return f.paramof(n) if n.endswith('(D)') else origins[n]
 def offset(n):
  name=base(n);need(name in spans,'explicit origin')
  return v(0) if n.endswith('(D)') else ref(slot(n))
 def scalar(n,t):
  need(t in (U8T,U32T,U64T),'unsupported actual scalar')
  if integer(n):
   need(t!=U8T,'narrow value literal not admitted')
   return M.lit(t,int(n))
  need(f.typeof(n)==t,'actual compiler scalar type mismatch')
  if n.endswith('(D)'):
   p=f.paramof(n)
   if p==length:return cast(lens(data),U64,'checked')
   need(p==seed and t==U32T,'unsupported scalar default')
   return ref(port(p))
  return ref(slot(n))
 def val(n,t):
  return offset(n) if t==RO else scalar(n,t)
 def bad(span):return bind('bounds_reject',cast(prim('get',ref(port(span)),lens(span)),U32,'checked'))
 # This known-invalid checked get traps via original core. One stable
 # local is initialized once; no hidden host action or arbitrary pointers.
 body=[bind('state_pc',v(2)),bind('state_predecessor',v(0)),bind('state_selection',v(0)),bind('bounds_reject',M.lit(U32T,0))]
 body.extend([iff(prim('ne',lens(table),v(256)),[bad(table)]),iff(prim('gt',lens(data),v(4096)),[bad(data)])])
 for n in sorted(a['defs']):
  t=f.typeof(n);init=v(0) if t==RO else M.lit(U64T if t==U64T else U32T,0)
  body.append(bind(slot(n),init))
  if a['orig'][n][0]=='phi':body.append(bind('phi_'+slot(n),init))
 loads=[];ptradds=[];copies=[]
 def assignment(op,d,x,y):
  t=f.typeof(d)
  if t==RO:
   b=origins[d];need(base(x)==b,'actual stable pointer origin changed')
   value=offset(x)
   if op=='pointer_plus_expr':
    # Existing span length bound<=4096, offset is proven nonnegative and
    # fits the same origin. Checked cast prevents unsigned truncation;
    # checked i64 add then explicit one-past bound before future load.
    delta=scalar(y,U64T)
    value=prim('add',value,cast(delta,{'kind':'int','bits':64,'signed':True},'checked'))
    ptradds.append({'ssa':d,'base':b,'source':x,'delta':y})
    return [bind(slot(d),value),iff(prim('gt',ref(slot(d)),lens(b)),[bad(b)])]
   need(op in ('ssa_name','parm_decl','var_decl','nop_expr')and y=='NULL','readonly pointer copy only')
   copies.append({'ssa':d,'base':b,'source':x})
   return [bind(slot(d),value)]
  if op=='mem_ref':
   need(t==U8T and y=='NULL' and re.fullmatch(r'\*'+M.NAME+r'(?:\(D\))?',x),'exact compiler unsigned-byte load through proved readonly pointer')
   p=x[1:];b=base(p);loads.append({'ssa':d,'base':b,'pointer_ssa':p})
   return [bind(slot(d),cast(prim('get',ref(port(b)),offset(p)),U32,'checked'))]
  # Raw u8 only originates in memory load; may only explicitly widen.
  need(t in (U32T,U64T),'unsupported narrow or signed arithmetic')
  if op=='nop_expr':
   need(y=='NULL'and not integer(x),'exact compiler typed integer conversion')
   xt=f.typeof(x);need(xt in (U8T,U32T,U64T),'no pointer/integer or unsupported cast')
   z=scalar(x,xt);expr=z if xt==U8T and t==U32T else cast(z,lower_type(t),'wrap')
  elif op in ('ssa_name','integer_cst','var_decl','parm_decl'):
   need(y=='NULL','exact scalar copy arity');expr=scalar(x,t)
  elif op in AR|BIT:
   need(y!='NULL','exact scalar binary arity');args=[scalar(x,t),scalar(y,t)]
   expr={'op':'int_binary','operator':AR[op],'overflow':'wrap','args':args} if op in AR else {'op':'bit_binary','operator':BIT[op],'args':args}
  elif op in SH:
   yt=U32T if integer(y) else f.typeof(y)
   need(yt in (U32T,U64T),'unsigned count only');cnt=scalar(y,yt)
   if yt==U64T:cnt=cast(cnt,U32,'checked')
   expr={'op':'shift','operator':SH[op],'count_policy':'checked','args':[scalar(x,t),cnt]}
  elif op=='bit_not_expr':
   need(y=='NULL','unary arity');expr={'op':'bit_unary','operator':'not','args':[scalar(x,t)]}
  else:raise M.Refuse('unsupported exact actual readonly scalar assignment '+op)
  return [bind(slot(d),expr)]
 def condition(op,x,y):
  t=f.scalar_type(x) or f.scalar_type(y)
  need(t in (U32T,U64T),'no raw-pointer comparison or narrow/signed condition')
  return M.S.cmp(CMP[op],scalar(x,t),scalar(y,t))
 def transfer(bb,n):return [bind('state_predecessor',v(bb)),bind('state_pc',v(n))]
 blocks=[]
 for bb,rows in B.items():
  b=[];ps=[x for x in rows if x[0]=='phi']
  for x in ps:need(f.typeof(x[1]) in (RO,U32T,U64T),'raw loaded byte phi outside explicit widen scope')
  if ps:
   for prior in sorted(a['pred'][bb]):
    b.append(iff(prim('eq',ref('state_predecessor'),v(prior)),[bind('phi_'+slot(x[1]),val(dict(x[2])[prior],f.typeof(x[1])))for x in ps]))
   b.extend(bind(slot(x[1]),ref('phi_'+slot(x[1])))for x in ps)
  for x in rows:
   op=x[0]
   if op=='phi':continue
   if op=='assign':b.extend(assignment(*x[1:]))
   elif op=='branch':b.append(iff(condition(*x[1:4]),transfer(bb,x[4]),transfer(bb,x[5])))
   elif op=='goto':b.extend(transfer(bb,x[1]))
   elif op=='return':b.append(end(scalar(x[1],U32T)))
   else:raise M.Refuse('unadmitted readonly SSA effect/control')
  blocks.append(iff(prim('eq',ref('state_selection'),v(bb)),b))
 need(set(z['base']for z in loads)==set(spans),'both explicit readonly spans must actually be used')
 body.append(loop([bind('state_selection',ref('state_pc'))]+blocks))
 # Original immutable loop executes validated closed CFG; no fallthrough.
 body.append(end(M.lit(U32T,0)))
 ps={port(table):SPAN,port(data):SPAN,port(seed):U32}
 fn={'params':ps,'returns':U32,'body':body}
 proof={'def_id':f.pkg+'@1::'+f.defid,'source_symbol':f.name,'original_parameter_order':[k for k,t in f.params],'port_names':{n:port(n) for n in (table,data,seed)},'derived_length_from':port(data),'readonly_contract':contract,'actual_raw_type_proof':f.raw_proof,'actual_compiler_access_extents':f.access,'cfg_blocks':len(B),'cfg_edges':sum(map(len,a['succ'].values())),'all_uses_dominated':True,'compiler_pointer_origins':origins,'pointer_additions':ptradds,'pointer_copies':copies,'byte_loads':loads,'parallel_phi':True,'raw_address_exposed':False,'explicit_lifetime_precondition':'both spans valid, initialized and unchanged for entire caller activation; may alias','no_stores_calls_global_volatile_or_escape':True,'scope':'two immutable readonly spans + unsigned u32 seed, unsigned u32 result; actual SSA C typed operations; no arbitrary pointer ABI'}
 return fn,proof

def build(project,unitdata,entry,contract):
 need(len(unitdata)==1,'one enumerated source translation unit only')
 unit,raw,ssa=unitdata[0]
 fs=M.parse_ssa(project,unit,ssa,M.parse_linkage(raw),M.official_type_proofs(raw))
 need(len(fs)==1 and fs[0].name==entry,'exact one external readonly root, not arbitrary functions')
 f=fs[0];fn,proof=lower(f,contract)
 g={'schema':'bind-bundle-v1','entry':{'package':f.pkg,'version':'1','def':f.defid},'packages':[{'id':f.pkg,'version':'1','exports':[f.defid],'defs':{f.defid:fn}}]}
 return g,proof
