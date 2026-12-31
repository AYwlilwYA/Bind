"""Pure fixed-width linear verifier. Separate from bool/i64/phi contract."""
import hashlib,json,re
SCHEMA='bind-fixed-width-linear-ssa-v1'
MAX_RAW=256*1024;MAX_BLOCKS=24;MAX_OPS=1024;MAX_VALUES=256;MAX_OUTPUT=128*1024
TYPES={'u8':(8,False),'i32':(32,True),'u32':(32,False)}
C_ID=re.compile(r'[A-Za-z_][A-Za-z0-9_]{0,63}\Z')
SSA=re.compile(r'(?:_[0-9]+|[A-Za-z_][A-Za-z0-9_]*_[0-9]+)\Z')
HEX=re.compile(r'[0-9a-f]{64}\Z')
class Refusal(ValueError):
 def __init__(self,code,msg):super().__init__(msg);self.code=code
def need(x,code,msg):
 if not x:raise Refusal(code,msg)
def exact(x,keys):need(type(x)is dict and set(x)==set(keys),'E_INPUT','exact normalized fields')
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def digest(x):return hashlib.sha256(x).hexdigest()
def decode(raw,sha,limit=MAX_RAW,allow_lf=False):
 need(type(raw)is bytes and 0<len(raw)<=limit,'E_RESOURCE','bounded selected raw JSON')
 need(type(sha)is str and HEX.fullmatch(sha)and digest(raw)==sha,'E_STALE','selected raw digest mismatch')
 def pairs(seq):
  out={}
  for k,v in seq:need(k not in out,'E_INPUT','duplicate key');out[k]=v
  return out
 def reject(x):raise Refusal('E_TYPE','noninteger JSON scalar')
 try:
  x=json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_float=reject,parse_constant=reject)
  b=canon(x);need(raw==b or allow_lf and raw==b+b'\n','E_INPUT','exact canonical JSON required')
  return x
 except Refusal:raise
 except (ValueError,UnicodeError,RecursionError,TypeError)as e:raise Refusal('E_INPUT','bad bounded JSON')from e
def typ(t):need(type(t)is str and t in TYPES,'E_TYPE','fixed u8/i32/u32 only');return t
def bounds(t):
 w,s=TYPES[typ(t)];return (-(1<<(w-1)),(1<<(w-1))-1)if s else(0,(1<<w)-1)
def fits(iv,t):lo,hi=bounds(t);return lo<=iv[0]<=iv[1]<=hi
def scalar(x,t):need(type(x)is int and fits((x,x),t),'E_TYPE','integer literal outside exactly typed domain');return x
def ssa(x):need(type(x)is str and len(x)<=64 and SSA.fullmatch(x),'E_REF','invalid exact SSA identity');return x
def bid(x):need(type(x)is int and 0<=x<2**31,'E_REF','invalid bounded block id');return x
def wrap_range(iv,t):return iv if fits(iv,t)else bounds(t)
def verify(raw,*,expected_raw_sha256,expected_origin):
 x=decode(raw,expected_raw_sha256);exact(x,('schema','origin','symbol','params','returns','entry','declarations','blocks'))
 need(x['schema']==SCHEMA,'E_INPUT','fixed-width schema mismatch')
 need(type(x['origin'])is dict and canon(x['origin'])==canon(expected_origin),'E_STALE','exact caller-selected origin differs')
 need(x['origin'].get('kind')in ('compiler_capture','synthetic'),'E_SCOPE','unknown explicit origin class')
 need(type(x['symbol'])is str and C_ID.fullmatch(x['symbol']),'E_INPUT','bounded exact C symbol')
 ret=typ(x['returns']);entry=bid(x['entry']);vals={};decl={};proof=[];port_names=set()
 def define(n,t,iv):
  ssa(n);typ(t);need(n not in vals and len(vals)<MAX_VALUES,'E_REF','duplicate or excessive SSA definition')
  need(fits(iv,t),'E_TYPE','invalid inferred interval');vals[n]=(t,iv)
 def operand(v,t):
  need(type(v)is dict,'E_INPUT','typed operand object')
  if set(v)=={'ssa'}:
   n=ssa(v['ssa']);need(n in vals,'E_REF','SSA use before definition');a,iv=vals[n];need(a==t,'E_TYPE','operand width/sign mismatch');return iv
  if set(v)=={'literal','lexeme','type'}:
   need(v['type']==t and type(v['lexeme'])is str and re.fullmatch(r'-?(?:0|[1-9][0-9]*)',v['lexeme']) and len(v['lexeme'])<=12,'E_TYPE','exact observed decimal lexeme and type')
   n=scalar(v['literal'],t);need(str(n)==v['lexeme'],'E_TYPE','literal lexeme/value mismatch');return(n,n)
  raise Refusal('E_SCOPE','unsupported operand')
 params=x['params'];need(type(params)is list and 0<len(params)<=16,'E_RESOURCE','bounded explicit parameters')
 for p in params:
  exact(p,('source_name','ssa','type'));n=p['source_name'];need(type(n)is str and C_ID.fullmatch(n)and n not in port_names,'E_REF','unique source parameter')
  port_names.add(n);define(p['ssa'],p['type'],bounds(p['type']))
 declarations=x['declarations'];need(type(declarations)is list and len(declarations)<=MAX_VALUES,'E_RESOURCE','bounded actual declarations')
 decl_ids=set();expected_defs={}
 for z in declarations:
  exact(z,('id','type','kind','const','ssa'));n=z['id'];t=typ(z['type']);kind=z['kind']
  need(type(n)is str and n not in decl_ids and type(z['const'])is bool,'E_REF','unique actual declaration')
  decl_ids.add(n)
  if kind=='artificial':
   need(re.fullmatch(r'D\.[0-9]+',n)and z['const']is False and z['ssa']is None,'E_REF','actual nonexecuted artificial declaration');continue
  k=ssa(z['ssa']);need(k not in expected_defs and k not in vals,'E_REF','duplicate or formal-overlapping actual SSA declaration')
  if kind=='ssa':need(k==n and z['const']is False,'E_REF','actual typed temp identity')
  elif kind=='base':need(C_ID.fullmatch(n)and z['const']is True and re.fullmatch(re.escape(n)+r'_[0-9]+',k),'E_REF','actual initialized const base identity')
  else:raise Refusal('E_SCOPE','unknown declaration kind')
  expected_defs[k]=t
 blocks=x['blocks'];need(type(blocks)is list and 0<len(blocks)<=MAX_BLOCKS,'E_RESOURCE','bounded linear CFG')
 seen=set();nops=0
 for i,b in enumerate(blocks):
  exact(b,('id','predecessors','successors','ops','terminator'));k=bid(b['id']);need(k not in seen,'E_REF','duplicate block');seen.add(k)
  prev=[]if i==0 else[blocks[i-1]['id']];succ=[]if i==len(blocks)-1 else[blocks[i+1]['id']]
  need(b['predecessors']==prev and b['successors']==succ and (i!=0 or k==entry),'E_REF','complete linear CFG reciprocal order')
  ops=b['ops'];need(type(ops)is list,'E_INPUT','explicit operation sequence')
  for o in ops:
   nops+=1;need(nops<=MAX_OPS,'E_RESOURCE','operation limit')
   need(type(o)is dict,'E_INPUT','exact operation object');op=o.get('op');t=typ(o.get('type'));dst=ssa(o.get('dst'))
   mode=None
   if op=='copy':
    exact(o,('op','dst','type','src','raw'));iv=operand(o['src'],t)
   elif op=='cast':
    exact(o,('op','dst','type','src','from','raw'));f=typ(o['from']);a=operand(o['src'],f)
    if fits(a,t):mode='checked';iv=a
    else:
     need(not TYPES[t][1],'E_SCOPE','signed conversion not proved representable')
     mode='wrap';iv=bounds(t)
   elif op=='binary':
    exact(o,('op','dst','type','operator','lhs','rhs','raw'));op2=o['operator'];a=operand(o['lhs'],t);biv=operand(o['rhs'],t)
    if op2=='add':v=(a[0]+biv[0],a[1]+biv[1])
    elif op2=='sub':v=(a[0]-biv[1],a[1]-biv[0])
    elif op2=='mul':
     z=[j*k for j in a for k in biv];v=(min(z),max(z))
    elif op2 in ('and','or'):
     need(not TYPES[t][1] or min(a[0],biv[0])>=0,'E_SCOPE','signed bitwise operands not proved nonnegative')
     if op2=='and':
      v=(0,min(a[1],biv[1]))
     else:v=(0,bounds(t)[1])
    else:raise Refusal('E_SCOPE','unknown integer/bit operator')
    if op2 in ('add','sub','mul'):
     mode='checked'if TYPES[t][1]else'wrap'
     if mode=='checked':need(fits(v,t),'E_SCOPE','signed arithmetic not proved in range');iv=v
     else:iv=wrap_range(v,t)
    else:iv=v
   elif op=='shift':
    exact(o,('op','dst','type','operator','src','count','raw'));a=operand(o['src'],t)
    need(not TYPES[t][1] and o['operator']in('shl','lshr'),'E_SCOPE','only unsigned checked-count shifts')
    c=o['count'];exact(c,('literal','lexeme','type'))
    count=operand(c,'u32')[0];need(0<=count<TYPES[t][0],'E_SCOPE','shift count outside width')
    mode='checked_count';iv=(a[0]>>count,a[1]>>count)if o['operator']=='lshr'else wrap_range((a[0]<<count,a[1]<<count),t)
   else:raise Refusal('E_SCOPE','unadmitted normalized op')
   need(type(o['raw'])is str and 0<len(o['raw'])<=256,'E_INPUT','bounded actual SSA lexeme')
   need(expected_defs.get(dst)==t,'E_REF','SSA assignment lacks exact typed declaration');define(dst,t,iv);proof.append({'block':k,'dst':dst,'type':t,'interval':list(iv),'derived_mode':mode,'raw':o['raw']})
  term=b['terminator'];need(type(term)is dict,'E_INPUT','exact terminal')
  if succ:
   exact(term,('op','target'));need(term=={'op':'goto','target':succ[0]},'E_REF','linear successor mismatch')
  else:
   exact(term,('op','value','raw'));need(term['op']=='return' and type(term['raw'])is str and len(term['raw'])<=256,'E_REF','single real terminal return');operand(term['value'],ret)
 need(set(expected_defs)=={p['dst']for p in proof},'E_REF','actual declaration/definition coverage differs')
 return {'cfg':x,'input_sha256':expected_raw_sha256,'interval_proof':proof,'types':{k:v[0]for k,v in vals.items()},'origin_authentication':'not_performed_here','original_check_performed':False,'execution_performed':False}
