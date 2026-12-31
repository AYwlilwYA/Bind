"""Bounded sound structural bitvector normalization; no SMT or finite oracle.
Both independently parsed AST and SSA expression DAGs must yield same term.
"""
import re
import fixed_width_cfg_contract as V
MAX_REWRITES=1024;MAX_NODES=1024;MAX_DEPTH=24
class E:
 def __init__(self,t,iv,bits):
  self.t=t;self.iv=iv;self.bits=bits
  V.need(V.fits(iv,t),'E_TYPE','inferred interval outside actual scalar type')
def width(t):return V.TYPES[t][0]
def parameter(t,index):return E(t,V.bounds(t),('param',width(t),index))
def literal(t,n):return E(t,(V.scalar(n,t),n),('const',width(t),n%(1<<width(t))))
def cast(a,t):
 if a.t==t:return a
 fits=V.fits(a.iv,t)
 V.need(fits or not V.TYPES[t][1],'E_SCOPE','unproved signed conversion')
 # Widen only proven nonnegative source: no erased sign extension.
 V.need(width(t)<=width(a.t)or a.iv[0]>=0,'E_SCOPE','negative sign extension not covered')
 return E(t,a.iv if fits else V.bounds(t),('cast',width(t),a.bits))
def binary(a,b,t,op):
 V.need(a.t==b.t==t,'E_TYPE','actual promoted operands differ')
 x,y=a.iv,b.iv
 if op=='add':z=(x[0]+y[0],x[1]+y[1])
 elif op=='sub':z=(x[0]-y[1],x[1]-y[0])
 elif op=='mul':
  q=[i*j for i in x for j in y];z=(min(q),max(q))
 elif op in ('and','or'):
  V.need(not V.TYPES[t][1]or min(x[0],y[0])>=0,'E_SCOPE','signed bitwise unknown negative')
  z=(0,min(x[1],y[1]))if op=='and'else(0,V.bounds(t)[1])
 else:raise V.Refusal('E_SCOPE','unknown scalar operation')
 if V.TYPES[t][1]:V.need(V.fits(z,t),'E_SCOPE','signed source/SSA arithmetic range not proved')
 else:z=V.wrap_range(z,t)
 return E(t,z,(op,width(t),a.bits,b.bits))
def shift(a,t,op,c):
 V.need(a.t==t and type(c)is int and 0<=c<width(t),'E_SCOPE','invalid actual shift width/count')
 if op=='lshr':
  V.need(a.iv[0]>=0,'E_SCOPE','signed right shift not proven nonnegative')
  iv=(a.iv[0]>>c,a.iv[1]>>c)
 elif op=='shl':
  iv=(a.iv[0]<<c,a.iv[1]<<c)
  if V.TYPES[t][1]:V.need(a.iv[0]>=0 and V.fits(iv,t),'E_SCOPE','signed left shift not proven defined')
  else:iv=V.wrap_range(iv,t)
 else:raise V.Refusal('E_SCOPE','unknown shift')
 return E(t,iv,(op,width(t),a.bits,c))
class Normalizer:
 def __init__(self):self.memo={};self.proof=[];self.nodes=0
 def record(self,rule,k,before,after):
  V.need(len(self.proof)<MAX_REWRITES,'E_RESOURCE','bounded sound rewrite budget')
  self.proof.append({'rule':rule,'width':k,'before_sha256':V.digest(V.canon(before)),'after_sha256':V.digest(V.canon(after))})
  return after
 def zero(self,k):return('const',k,0)
 def zext(self,k,a):
  if k==a[1]:return a
  V.need(k>a[1],'E_REF','invalid zero extension')
  if a[0]=='const':return('const',k,a[2])
  if a[0]=='zext':return self.zext(k,a[2])
  return('zext',k,a)
 def cut(self,a,s,k):
  V.need(0<=s<a[1] and 0<k<=a[1]-s,'E_REF','slice outside actual width')
  if s==0 and k==a[1]:return a
  if a[0]=='const':return('const',k,(a[2]>>s)&((1<<k)-1))
  if a[0]=='slice':return self.cut(a[2],a[3]+s,k)
  return('slice',k,a,s)
 def low(self,k,x,depth=0):
  V.need(depth<=MAX_DEPTH and 0<k<=x[1] and x[1]in(8,32),'E_RESOURCE','bounded declared source width/depth')
  key=(k,x)
  if key in self.memo:return self.memo[key]
  self.nodes+=1;V.need(self.nodes<=MAX_NODES,'E_RESOURCE','bounded symbolic node normalization')
  op,w=x[:2]
  if op=='const':y=('const',k,x[2]&((1<<k)-1));rule='constant_low_bits'
  elif op=='param':y=self.cut(x,0,k);rule='parameter_exact_low_slice'
  elif op=='cast':
   a=x[2]
   # Cast constructors prove representability or unsigned modular conversion
   # and zero extension when widening. Only those admitted terms reach here.
   m=min(k,a[1]);z=self.low(m,a,depth+1);y=self.zext(k,z)if k>m else z;rule='cast_low_or_proven_zero_ext'
  elif op in ('add','sub','mul','and','or'):
   y=(op,k,self.low(k,x[2],depth+1),self.low(k,x[3],depth+1));rule='low_bits_ring_or_bitwise'
  elif op=='shl':
   c=x[3];y=self.zero(k)if c>=k else('shl',k,self.low(k,x[2],depth+1),c);rule='low_bits_left_shift'
  elif op=='lshr':
   c=x[3];a=self.low(w,x[2],depth+1)
   # Never truncate input before extracting right-shifted bits. If a is a
   # proven zero extension, remove only the high zero bits, then slice.
   if a[0]=='zext':a=a[2]
   if c>=a[1]:y=self.zero(k)
   else:
    m=min(k,a[1]-c);z=self.cut(a,c,m);y=self.zext(k,z)if k>m else z
   rule='right_shift_exact_slice_of_full_operand'
  else:raise V.Refusal('E_SCOPE','unknown symbolic operator')
  self.memo[key]=self.record(rule,k,x,y);return y
def ssa_expr(cfg,verified_intervals):
 env={p['ssa']:parameter(p['type'],i)for i,p in enumerate(cfg['params'])}
 def op(v,t):return env[v['ssa']]if 'ssa'in v else literal(t,v['literal'])
 ret=None
 for b in cfg['blocks']:
  for row in b['ops']:
   t=row['type'];k=row['op']
   if k=='copy':z=op(row['src'],t)
   elif k=='cast':z=cast(op(row['src'],row['from']),t)
   elif k=='binary':z=binary(op(row['lhs'],t),op(row['rhs'],t),t,row['operator'])
   else:
    V.need(k=='shift','E_SCOPE','unsupported SSA symbolic op');z=shift(op(row['src'],t),t,row['operator'],row['count']['literal'])
   V.need(list(z.iv)==verified_intervals[row['dst']],'E_TYPE','independent SSA interval derivation differs');env[row['dst']]=z
  if b['terminator']['op']=='return':ret=op(b['terminator']['value'],cfg['returns'])
 V.need(ret is not None and ret.t==cfg['returns'],'E_TYPE','missing actual SSA return')
 return ret
def ast_expr(function,source,params,ret):
 # Independently derive actual source expression DAG; source bytes only for real
 # literal extent, not handwritten C algorithm or expected output.
 CT={'unsigned char':'u8','int':'i32','unsigned int':'u32'}
 def t(n):
  s=n['type']['spelling'];s=s[6:]if s.startswith('const ')else s
  V.need(s in CT and n['type']['bytes']==width(CT[s])//8,'E_TYPE','actual AST scalar width');return CT[s]
 def span(n):
  q=n['source_positions'];return(q['extent_start']['expansion']['offset'],q['extent_end']['expansion']['offset'])
 env={n:parameter(ty,i)for i,(n,ty)in enumerate(params)};maxnodes=0;trace=[]
 def expression(n,depth=0):
  a=inner(n,depth);trace.append({'kind':n['kind'],'operator':n.get('operator'),'source_span':list(span(n)),'type':a.t,'interval':list(a.iv),'term_sha256':V.digest(V.canon(a.bits))});return a
 def inner(n,depth=0):
  nonlocal maxnodes
  maxnodes+=1;V.need(maxnodes<=MAX_NODES and depth<=MAX_DEPTH,'E_RESOURCE','bounded AST expression proof')
  k=n['kind'];ch=n['children'];ty=t(n)
  if k=='DeclRefExpr':
   V.need(not ch and n['spelling']in env and env[n['spelling']].t==ty,'E_REF','actual source scalar reference');return env[n['spelling']]
  if k=='IntegerLiteral':
   lo,hi=span(n);raw=source[lo:hi]
   V.need(n['kind_number']==106 and not ch and ty=='i32'and 0<=lo<hi<=len(source) and re.fullmatch(rb'(?:0|[1-9][0-9]*|0[xX][0-9a-fA-F]+)',raw) is not None and len(raw)<=12,'E_SCOPE','actual source integer literal token')
   return literal(ty,int(raw,16 if raw.lower().startswith(b'0x')else 10))
  if k=='ParenExpr':
   V.need(len(ch)==1,'E_SCOPE','actual parenthesis arity');a=expression(ch[0],depth+1);V.need(a.t==ty,'E_TYPE','actual parenthesis type');return a
  if k=='UnexposedExpr':
   V.need(len(ch)==1 and span(n)==span(ch[0]),'E_SCOPE','only exact same source range implicit conversion')
   a=expression(ch[0],depth+1)
   V.need(a.t==ty or (a.t,ty)in {('u8','i32'),('i32','u32'),('u32','u8')},'E_SCOPE','unknown actual implicit source conversion')
   if a.t=='i32'and ty=='u32':V.need(a.iv[0]>=0,'E_SCOPE','negative implicit i32→u32 not in admitted source subset')
   return cast(a,ty)
  if k=='BinaryOperator':
   V.need(len(ch)==2,'E_SCOPE','actual binary arity');a=expression(ch[0],depth+1);b=expression(ch[1],depth+1);op=n['operator']
   if op in ('<<','>>'):
    V.need(a.t==ty and ty in ('i32','u32') and b.t in ('i32','u32') and b.iv[0]==b.iv[1],'E_SCOPE','actual promoted static shift')
    return shift(a,ty,'shl'if op=='<<'else'lshr',b.iv[0])
   V.need(ty in ('i32','u32')and a.t==b.t==ty and op in ('+','-','*','&','|'),'E_SCOPE','actual usual integer conversions not established')
   return binary(a,b,ty,{'+':'add','-':'sub','*':'mul','&':'and','|':'or'}[op])
  raise V.Refusal('E_SCOPE','unsupported actual source expression')
 body=[x for x in function['children']if x['kind']=='CompoundStmt'];V.need(len(body)==1,'E_SCOPE','exact source compound')
 children=body[0]['children'];V.need(children and children[-1]['kind']=='ReturnStmt','E_SCOPE','terminal actual source return')
 for st in children[:-1]:
  V.need(st['kind']=='DeclStmt'and len(st['children'])==1,'E_SCOPE','actual single declaration')
  z=st['children'][0];n=z['spelling'];V.need(z['kind']=='VarDecl'and z['type']['spelling'].startswith('const ')and len(z['children'])==1 and n not in env,'E_SCOPE','actual fresh const local')
  a=expression(z['children'][0]);V.need(a.t==t(z),'E_TYPE','actual const initializer width');env[n]=a
 z=children[-1];V.need(len(z['children'])==1,'E_SCOPE','actual return expression');a=expression(z['children'][0]);V.need(a.t==ret,'E_TYPE','actual source return width')
 return a,trace
def compare(function,source,verified_cfg):
 cfg=verified_cfg['cfg'];a,trace=ast_expr(function,source,[(p['source_name'],p['type'])for p in cfg['params']],cfg['returns']);b=ssa_expr(cfg,{p['dst']:p['interval']for p in verified_cfg['interval_proof']})
 w=width(cfg['returns']);n=Normalizer();x=n.low(w,a.bits);y=n.low(w,b.bits)
 V.need(x==y,'E_SCOPE','bounded structural AST/SSA bitvector equivalence UNKNOWN')
 return {'schema':'bind-closed-width-equivalence-proof-v1','method':'bounded_sound_structural_bitvector_rewrite_no_smt','source_interval':list(a.iv),'source_interval_obligations':trace,'ssa_interval':list(b.iv),'return_width':w,'canonical_term':x,'canonical_term_sha256':V.digest(V.canon(x)),'rewrite_count':len(n.proof),'node_count':n.nodes,'rewrites':n.proof,'universal_for_admitted_full_typed_parameter_domains':True,'expected_values_read':False}
