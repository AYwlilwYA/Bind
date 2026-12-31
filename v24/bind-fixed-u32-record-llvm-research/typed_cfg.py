"""Additional exact typed stack/CFG proof for a bounded pure C value target.
Not a replacement for original Bind source/independent IR admission.
No execution, C generation or source reconstruction in this module.
"""
import argparse,collections,hashlib,json,pathlib,re
I64=('int',64,True);U8=('int',8,False);U32=('int',32,False);BOOL=('bool',);TEXT=('text',)
PRIM={0:'add',5:'eq',6:'ne',7:'lt',9:'gt',10:'ge',13:'not',14:'select',15:'len',16:'get',34:'put',41:'slice'}
OPS={'const','const_int','load','bind','prim','jump','jump_false','int_binary','cast_int','int_compare','bit_binary','bit_unary','shift','record','list','call','end'}
def need(x,m):
 if not x:raise ValueError(m)
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def strict(raw):
 def pairs(p):
  d={}
  for k,v in p:need(k not in d,'duplicate JSON field');d[k]=v
  return d
 return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x:need(False,'nonfinite JSON'))
def typ(t,depth=0):
 need(depth<=8,'bounded nested type')
 if t=='i64':return I64
 if t=='bool' or t=={'kind':'bool'}:return BOOL
 if t=='text':return TEXT
 need(type(t)is dict,'exact concrete descriptor only')
 if set(t)=={'kind','bits','signed'}:
  need(t['kind']=='int'and type(t['bits'])is int and t['bits']in (8,16,32,64)and type(t['signed'])is bool,'exact concrete fixed integer')
  return ('int',t['bits'],t['signed'])
 if set(t)=={'list'}:return ('list',typ(t['list'],depth+1))
 if set(t)=={'record'}:
  f=t['record'];need(type(f)is dict and 0<len(f)<=32 and all(type(k)is str and 0<len(k.encode())<=64 for k in f),'bounded exact record fields')
  return ('record',tuple((k,typ(v,depth+1))for k,v in sorted(f.items())))
 raise ValueError('unsupported type descriptor '+str(t))
def isint(t):return t[0]=='int'
# A fact carries exact descriptor and optional literal field key. No
# inferred scalar constants or values, so joins cannot guess semantics.
def fact(t,key=None):return (t,key)
def same(a,b):
 need(a[0]==b[0],'incompatible exact stack/local join types')
 return (a[0],a[1]if a[1]==b[1]else None)
def sig(f):
 need(type(f)is dict and set(f)=={'id','index','code','effect_mask','exits','locals','may_pause','ports','requires_atomic','returns','type_params'},'exact checked function shape')
 need(type(f['index'])is int and type(f['id'])is str and f['exits']==['value']and f['type_params']==[] and type(f['effect_mask'])is int and f['effect_mask']==0 and f['may_pause']is False and f['requires_atomic']is False,'closed pure monomorphic value function')
 n=f['locals'];p=f['ports'];need(type(n)is list and len(n)<=256 and len(n)==len(set(n)) and all(type(x)is str for x in n),'exact bounded unique locals')
 need(type(p)is list and len(p)<=32,'bounded exact ports');slots=set();ids=set();params=[]
 for x in p:
  need(type(x)is dict and set(x)=={'id','slot','type'}and type(x['slot'])is int and 0<=x['slot']<len(n)and x['slot']not in slots and x['id']not in ids and n[x['slot']]==x['id'],'exact checked slot/port identity')
  slots.add(x['slot']);ids.add(x['id']);params.append((x['slot'],typ(x['type'])))
 return params,typ(f['returns'])
def inspect_ir(ir):
 need(type(ir)is dict and set(ir)=={'schema','source_schema','entry','functions','imports','constraints','atomic_regions'} and type(ir['schema'])is int and ir['schema']==5 and type(ir['source_schema'])is int and ir['source_schema']==1 and ir['imports']==ir['constraints']==ir['atomic_regions']==[],'exact pure checked schema5 closure')
 fs=ir['functions'];need(type(fs)is list and 0<len(fs)<=64 and type(ir['entry'])is int and 0<=ir['entry']<len(fs),'bounded root and functions')
 need([f['index']for f in fs]==list(range(len(fs)))and len({f['id']for f in fs})==len(fs),'exact closed function identities')
 signatures=[sig(f) for f in fs];edges=[set()for f in fs];proofs=[]
 for fi,f in enumerate(fs):
  rows=f['code'];need(type(rows)is list and 0<len(rows)<=8192,'bounded checked instruction sequence')
  for pc,z in enumerate(rows):
   need(type(z)is dict and z.get('op')in OPS and type(z.get('pc'))is int and z['pc']==pc and type(z.get('a'))is int and type(z.get('b'))is int and type(z.get('path'))is str,'exact admitted instruction at '+str(pc))
   op=z['op'];req={'op','pc','a','b','path'}
   extra={'const':{'literal'},'const_int':{'literal'},'prim':{'primitive'},'int_binary':{'operator','overflow'},'int_compare':{'operator'},'bit_binary':{'operator'},'bit_unary':{'operator'},'shift':{'operator','count_policy'},'cast_int':{'to','mode'},'record':{'literal'},'call':{'edges'}}.get(op,set())
   need(set(z)==req|extra,'unsupported instruction metadata '+str(pc))
   if op in ('jump','jump_false'):need(0<=z['a']<len(rows) and z['b']==0,'exact bounded branch destination')
   if op in ('load','bind'):need(0<=z['a']<len(f['locals']) and z['b']==0,'exact bounded local slot')
   if op=='prim':need(PRIM.get(z['a'])==z['primitive'],'exact checked primitive identity')
   if op=='call':
    need(0<=z['a']<len(fs)and type(z['edges'])is list and all(type(e)is int for e in z['edges']) and z['b']==len(z['edges']) and sorted(z['edges'])==list(range(len(signatures[z['a']][0]))),'complete static ordered port edges')
    edges[fi].add(z['a'])
   if op=='end':need(z['a']==z['b']==0,'single value exit only')
  initial=tuple(fact(dict(signatures[fi][0])[i])if i in dict(signatures[fi][0])else None for i in range(len(f['locals'])))
  states={0:((),initial)};todo=collections.deque([0]);slottypes=dict(signatures[fi][0]);post={};maxstack=0
  def step(pc,st):
   stk,loc=st;stk=list(stk);loc=list(loc);z=rows[pc];op=z['op'];a,b=z['a'],z['b']
   def take(n):
    need(type(n)is int and 0<=n<=len(stk),'checked stack underflow')
    q=stk[-n:]if n else [];del stk[len(stk)-n:];return q
   def push(t,k=None):stk.append(fact(t,k))
   def scalars(n,expect=None):
    xs=take(n);ts=[x[0]for x in xs];need(len(ts)>0 and isint(ts[0]) and all(t==ts[0]for t in ts),'exact like integer operands')
    if expect is not None:need(ts[0]==expect,'exact scalar operand type')
    return ts[0]
   nxt=[pc+1]
   if op=='const':
    x=z['literal'];need(a==b==0,'exact literal metadata')
    if type(x)is bool:push(BOOL)
    elif type(x)is int:need(-(1<<63)<=x<(1<<63),'legacy i64 literal');push(I64)
    else:need(type(x)is str and len(x.encode())<=64 and x and '\x00'not in x,'only bounded field label text');push(TEXT,x)
   elif op=='const_int':
    x=z['literal'];need(a==b==0 and type(x)is dict and set(x)=={'type','bits_hex'},'typed bits constant')
    t=typ(x['type']);need(isint(t)and re.fullmatch('[0-9a-f]{'+str(t[1]//4)+'}',x['bits_hex']),'exact typed bit literal');push(t)
   elif op=='load':
    need(loc[a]is not None,'load of possibly uninitialized local '+str(a));stk.append(loc[a])
   elif op=='bind':
    q=take(1)[0];need(slottypes.get(a,q[0])==q[0],'local slot changes exact type');slottypes[a]=q[0];loc[a]=q
   elif op=='prim':
    n=z['primitive'];q=take(b);ts=[x[0]for x in q]
    if n=='add':need(ts==[I64,I64],'checked legacy i64 add');push(I64)
    elif n in ('eq','ne','lt','gt','ge'):
     need(len(ts)==2 and ts[0]==ts[1]and (ts[0]==I64 or ((ts[0]==BOOL or isint(ts[0]))and n in ('eq','ne'))),'admitted exact scalar compare');push(BOOL)
    elif n=='not':need(ts==[BOOL],'bool not');push(BOOL)
    elif n=='select':need(len(ts)==3 and ts[0]==BOOL and ts[1]==ts[2]and ts[1][0]in ('int','bool'),'eager exact scalar select');push(ts[1])
    elif n=='len':need(len(ts)==1 and ts[0][0]=='list','exact list length');push(I64)
    elif n=='get':
     need(len(ts)==2,'exact get arity');t=ts[0]
     if t[0]=='list':need(ts[1]==I64,'list index type');push(t[1])
     elif t[0]=='record':
      need(ts[1]==TEXT and q[1][1]in dict(t[1]),'exact known record-field literal');push(dict(t[1])[q[1][1]])
     else:raise ValueError('unsupported get shape')
    elif n=='put':
     need(len(ts)==3,'exact persistent replacement arity');t=ts[0]
     if t[0]=='list':need(ts[1]==I64 and t[1]==ts[2],'exact persistent list replacement')
     elif t[0]=='record':
      fields=dict(t[1]);key=q[1][1]
      need(ts[1]==TEXT and key in fields and fields[key]==ts[2],'exact existing literal record field replacement')
     else:raise ValueError('unsupported persistent replacement shape')
     push(t)
    elif n=='slice':
     need(len(ts)==3 and ts[0][0]=='list' and ts[1:]==[I64,I64],'exact half-open list slice');push(ts[0])
    else:raise ValueError('unsupported actual primitive')
   elif op=='list':
    need(b==0 and 0<a<=64,'bounded nonempty typed list construction')
    q=take(a);t=q[0][0]
    need(t!=TEXT and all(x[0]==t for x in q),'exact homogeneous typed list elements')
    push(('list',t))
   elif op=='record':
    names=z['literal'];need(b==0 and type(names)is list and a==len(names) and len(set(names))==a and 0<a<=32 and all(type(n)is str and n for n in names),'exact unique record fields')
    q=take(a);push(('record',tuple(sorted((k,v[0])for k,v in zip(names,q)))))
   elif op in ('int_binary','int_compare','bit_binary'):
    need(a==b==0,'exact integer metadata');t=scalars(2)
    if op=='int_binary':need(z['operator']in ('add','sub','mul','div','mod')and z['overflow']in ('checked','wrap'),'exact integer arithmetic');push(t)
    elif op=='int_compare':need(z['operator']in ('eq','ne','lt','le','gt','ge'),'exact integer compare');push(BOOL)
    else:need(z['operator']in ('and','or','xor'),'exact integer bit op');push(t)
   elif op=='bit_unary':
    t=take(1)[0][0];need(a==b==0 and isint(t)and t[2] is False and t[1] in (8,16,32,64)and z['operator']=='not','exact fixed unsigned unary not');push(t)
   elif op=='shift':
    q=take(2);t=q[0][0];need(a==b==0 and isint(t)and q[1][0]==U32 and z['count_policy']=='checked'and z['operator']in ('shl','lshr','ashr')and(z['operator']!='ashr'or t[2]),'checked typed shift');push(t)
   elif op=='cast_int':
    q=take(1)[0];t=typ(z['to']);need(a==b==0 and isint(q[0])and isint(t)and z['mode']in ('checked','wrap'),'exact typed cast');push(t)
   elif op=='call':
    q=take(b);ps,t=signatures[a];need([x[0]for x in q]==[ps[e][1]for e in z['edges']],'actual ordered closed argument descriptors');push(t)
   elif op=='jump':nxt=[a]
   elif op=='jump_false':need(take(1)[0][0]==BOOL,'actual bool branch');nxt=[pc+1,a]
   elif op=='end':
    need(take(1)[0][0]==signatures[fi][1]and not stk,'exact return descriptor, no pending stack');nxt=[]
   need(all(0<=i<len(rows)for i in nxt),'fallthrough past checked code')
   need(len(stk)<=64,'bounded typed operand depth')
   return (tuple(stk),tuple(loc)),nxt
  def join(old,new):
   a,b=old;c,d=new;need(len(a)==len(c),'checked stack join depth differs')
   return tuple(same(x,y)for x,y in zip(a,c)),tuple(same(x,y)if x is not None and y is not None else None for x,y in zip(b,d))
  while todo:
   pc=todo.popleft();st=states[pc];n,nxt=step(pc,st);post[pc]=n;maxstack=max(maxstack,len(st[0]),len(n[0]))
   for k in nxt:
    merged=join(states[k],n)if k in states else n
    if k not in states or states[k]!=merged:states[k]=merged;todo.append(k)
  # Recheck each final fixed-point input; no stale earlier proof retained.
  for pc,st in states.items():
   n,nxt=step(pc,st);need(n==post[pc],'unstable typed fixed point')
   for k in nxt:need(join(states[k],n)==states[k],'nonmonotonic final typed join')
  unreachable=sorted(set(range(len(rows)))-set(states));need(any(rows[pc]['op']=='end'for pc in states),'reachable value exit required')
  proofs.append({'states':states,'post':post,'slottypes':slottypes,'max_stack':maxstack,'unreachable':unreachable,'reachable':len(states)})
 # Reject recursive call cycles even if statically unreachable; no hidden
 # dynamic stack/lifetime behavior.
 visiting=set();done=set()
 def walk(k):
  need(k not in visiting,'recursive typed call outside target'); 
  if k in done:return
  visiting.add(k)
  for x in edges[k]:walk(x)
  visiting.remove(k);done.add(k)
 for k in range(len(fs)):walk(k)
 return signatures,proofs,edges
def main():
 p=argparse.ArgumentParser();p.add_argument('--ir',type=pathlib.Path,required=True);p.add_argument('--expect-ir-sha256',required=True);p.add_argument('--output',type=pathlib.Path,required=True);a=p.parse_args()
 raw=a.ir.read_bytes();need(sha(raw)==a.expect_ir_sha256,'exact independent checked IR pin differs');ir=strict(raw);need(can(ir)==raw,'canonical IR bytes required')
 sigs,pf,edges=inspect_ir(ir)
 r={'schema':'bind-c-value-static-typed-cfg-proof-v1','checked_ir_sha256':a.expect_ir_sha256,'source_authority_admitted_here':False,'c_generated':False,'functions':[{'id':f['id'],'signature':s,'reachable_instructions':p['reachable'],'unreachable_pcs':p['unreachable'],'max_stack':p['max_stack'],'typed_locals':{str(k):v for k,v in p['slottypes'].items()},'states':{str(k):v for k,v in p['states'].items()},'post':{str(k):v for k,v in p['post'].items()},'calls':sorted(e)}for f,s,p,e in zip(ir['functions'],sigs,pf,edges)]}
 with a.output.open('xb')as o:o.write(can(r))
 print(can({'ok':True,'functions':[{k:s[k]for k in ('id','reachable_instructions','unreachable_pcs','max_stack','calls')}for s in r['functions']]}).decode())
if __name__=='__main__':main()
