"""Strict finite byte-list output ABI admission for ordinary standard Bind.
No native generation or source rewrite. A descriptor represents a borrowed
immutable list<u8> only; raw pointer values are not Bind values.
"""
from collections import deque
from pathlib import Path
import hashlib,json,re,sys,subprocess,tempfile
CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
PINS={'bind-v93-freestanding-width-object/freestanding_admission.py':'286d5dc1a060a715063eed297c270114f581f0801db396882333ff59aa99ca80','bind-native-scalar-next/src/abi64.py':'fffb9c49c142ecba5aa7650dc68ea01f7fd50b3931f66d9385673527aa3a9d3a'}
MAX_LENGTH=1024
MAX_OUTPUT=1024
class Refuse(ValueError):pass
def need(c,m):
 if not c:raise Refuse(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
U8={'kind':'int','bits':8,'signed':False}
SPAN={'list':U8}
def exact_scalar(root):
 for name,h in PINS.items():need(sha((root/name).read_bytes())==h,'E_ENGINE exact prior scalar admission dependency differs')
 sys.path.insert(0,str(root/'bind-native-scalar-next/src'));sys.path.insert(0,str(root/'bind-v93-freestanding-width-object'))
 import freestanding_admission as old
 need(Path(old.__file__).resolve()==(root/'bind-v93-freestanding-width-object/freestanding_admission.py').resolve(),'E_ENGINE exact old dependency path')
 return old
def admit(root,raw):
 old=exact_scalar(root)
 def signature(t):return 'span8' if t==SPAN else old.signature_type(t)
 def unique(rows):
  d={}
  for k,v in rows:need(k not in d,'duplicate checked field');d[k]=v
  return d
 p=json.loads(raw,object_pairs_hook=unique);need(canon(p)==raw,'exact original canonical checked IR required')
 need(set(p)=={'schema','source_schema','entry','functions','imports','constraints','atomic_regions'} and type(p['schema'])is int and p['schema']==5 and type(p['source_schema'])is int and p['source_schema']==1 and p['imports']==p['constraints']==p['atomic_regions']==[],'closed schema5 without effects/constraints only')
 fs=p['functions'];need(type(fs)is list and len(fs)==1 and type(p['entry'])is int and p['entry']==0,'exact one exported root, no calls')
 f=fs[0];need(set(f)==old.FIELDS and type(f['index'])is int and f['index']==0 and old.valid_id(f['id']),'exact function identity')
 need(f['type_params']==[] and f['exits']==['value']and type(f['effect_mask'])is int and f['effect_mask']==0 and f['may_pause'] is False and f['requires_atomic'] is False,'pure single-value root')
 need(f['returns']==SPAN,'exact ordinary list<unsigned8> return');ret='builder-ref';ls,ps,code=f['locals'],f['ports'],f['code'];need(type(ls)is list and type(ps)is list and 1<=len(ps)<=len(ls)<=64 and len(set(ls))==len(ls)and all(old.valid_id(x)for x in ls),'exact local/parameter IDs')
 pts=[];names=[]
 for i,z in enumerate(ps):
  need(set(z)=={'id','slot','type'}and type(z['slot'])is int and z['slot']==i and old.valid_id(z['id'])and z['id']==ls[i],'exact checked parameter slots');pts.append(signature(z['type']));names.append(z['id'])
 nspan=pts.count('span8');carriers=len(pts)+nspan
 need(names==sorted(set(names)) and nspan==1 and len(pts)==1,'exactly one borrowed input and no scalar companion')
 need(type(code)is list and 1<=len(code)<=8192,'bounded code')
 initial=[i for i,r in enumerate(code)if r.get('op')=='list'];need(len(initial)==1,'single dominating empty builder initialization');init_pc=initial[0]
 need(init_pc+1<len(code) and code[init_pc+1].get('op')=='bind','builder initialization must immediately bind');builder=code[init_pc+1].get('a');need(type(builder)is int and len(ps)<=builder<len(ls),'private builder local only')
 for pc,r in enumerate(code):
  need(isinstance(r,dict)and r.get('op')!='call','no direct or dynamic calls in this ABI')
  if r.get('op')=='list':
   need(set(r)==old.COMMON and type(r['pc'])is int and r['pc']==pc and old.valid_id(r['path']) and type(r['a'])is int and r['a']==0 and type(r['b'])is int and r['b']==0,'exact single empty list constructor')
  elif r.get('op')=='const_int' and isinstance(r.get('literal'),dict) and r['literal'].get('type')==U8:
   need(set(r)==old.COMMON|{'literal'} and type(r['pc'])is int and r['pc']==pc and old.valid_id(r['path']) and type(r['a'])is int and r['a']==0 and type(r['b'])is int and r['b']==0 and set(r['literal'])=={'type','bits_hex'} and type(r['literal']['bits_hex'])is str and re.fullmatch('[0-9a-f]{2}',r['literal']['bits_hex'])is not None,'exact byte literal')
  elif r.get('op')=='cast_int' and r.get('to')==U8:
   need(set(r)==old.COMMON|{'to','mode'} and type(r['pc'])is int and r['pc']==pc and old.valid_id(r['path']) and type(r['a'])is int and r['a']==0 and type(r['b'])is int and r['b']==0 and r['mode']in ('checked','wrap'),'exact byte narrowing')
  elif r.get('op')=='prim'and r.get('primitive')in ('len','get','append'):
   need(set(r)==old.COMMON|{'primitive'} and type(r['pc'])is int and r['pc']==pc and old.valid_id(r['path']) and type(r['a'])is int and type(r['b'])is int and (r['a'],r['b'])=={'len':(15,1),'get':(16,2),'append':(17,2)}[r['primitive']],'exact original collection primitive ordinal')
  else:old.shape(r,pc,len(ls),fs)
  if r['op']=='prim' and r.get('primitive')=='append':need(pc+1<len(code)and code[pc+1].get('op')=='bind'and code[pc+1].get('a')==builder,'append result must immediately replace same unique builder')
  if r['op']in ('jump','jump_false'):need(0<=r['a']<len(code) or r['op']=='jump'and r['a']==len(code),'jump outside code')
 states={};q=deque([(0,(),tuple(pts+[None]*(len(ls)-len(pts))),False)]);peak=0
 while q:
  pc,stack,loc,initialized=q.popleft();need(0<=pc<len(code),'reachable fallthrough')
  if pc in states:
   prev,last,phase=states[pc];need(prev==stack and phase==initialized,'operand/unique builder init conflict at join');merged=[]
   for x,y in zip(last,loc):
    need(x is None or y is None or x==y,'local type conflict at join');merged.append(x if x==y else None)
   loc=tuple(merged)
   if loc==last:continue
  states[pc]=(stack,loc,initialized);st=list(stack);local=list(loc);r=code[pc];op=r['op'];a=r['a'];succ=[pc+1]
  def pop():
   need(st,'operand stack underflow');return st.pop()
  # A builder is a linear private representation of an immutable list
  # value. New/replacement tokens may only bind the designated local.
  # No branch can carry a transient reference; no second builder load.
  need('byte8' not in st or (op=='cast_int' or op=='prim'and r['primitive']=='append')and st[-1]=='byte8','byte must immediately widen or append')
  need(not any(t in ('builder-new','builder-updated')for t in st) or op=='bind' and a==builder and len(st)==1,'unique builder replacement must immediately bind')
  need('builder-ref' not in st or st[0]=='builder-ref' and st.count('builder-ref')==1 and op not in ('jump','jump_false','bind','unbind','dup','pop','list'),'no branch/alias/escape with outstanding builder')
  if op=='list':
   need(not initialized and local[builder]is None and not st,'builder initialized exactly once');initialized=True;st.append('builder-new')
  elif op=='const_int':st.append('byte8'if r['literal']['type']==U8 else old.bitliteral(r['literal'])[0])
  elif op=='const':st.append('bool'if type(r['literal'])is bool else'i64')
  elif op=='load':
   if a==builder:need(initialized and local[a]=='builder'and not st,'load sole initialized unique builder only at empty stack');st.append('builder-ref')
   else:need(local[a]in old.SCALAR|{'span8'},'load initialized verified local only');st.append(local[a])
  elif op=='bind':
   v=pop()
   if a==builder:
    need(initialized and ((v=='builder-new'and local[a]is None)or(v=='builder-updated'and local[a]=='builder')),'exact unique private builder replacement');local[a]='builder'
   else:need(v in old.SCALAR and local[a]in(None,v),'no stored borrowed descriptor or byte; scalar local only');local[a]=v
  elif op=='unbind':need(a>=len(ps)and a!=builder,'cannot unbind public input port or builder');local[a]=None
  elif op=='dup':need(st and st[-1]in old.SCALAR,'scalar dup only');st.append(st[-1])
  elif op=='pop':need(pop()in old.SCALAR,'scalar pop only')
  elif op in ('int_binary','bit_binary','int_compare'):
   rgt,lft=pop(),pop();need(rgt==lft and lft in old.INTS,'equal integer operands');st.append('bool'if op=='int_compare'else lft)
  elif op=='bit_unary':
   v=pop();need(v in old.INTS,'integer bitwise');st.append(v)
  elif op=='shift':
   cnt,v=pop(),pop();need(cnt=='u32' and v in old.INTS and (r['operator']!='ashr'or v=='i64'),'typed shift');st.append(v)
  elif op=='cast_int':
   need(pop()in old.INTS|{'byte8'},'integer cast');st.append('byte8'if r['to']==U8 else old.typename(r['to']))
  elif op=='prim':
   name=r['primitive']
   if name=='len':need(pop()=='span8','borrowed input only');st.append('i64')
   elif name=='get':need(pop()=='i64'and pop()=='span8','borrowed input index must be i64');st.append('byte8')
   elif name=='append':need(st==['builder-ref','byte8'],'exact unique builder and byte append');st=['builder-updated']
   elif name in old.BOOL_PRIM:
    need(pop()=='bool','bool operand')
    if name!='not':need(pop()=='bool','bool operand')
    st.append('bool')
   elif name=='select':
    no,yes,cond=pop(),pop(),pop();need(no==yes and no in old.SCALAR and cond=='bool','scalar select only');st.append(yes)
   else:
    right,left=pop(),pop();need(right==left and left in old.SCALAR and (name in ('eq','ne')or left=='i64'),'legacy scalar primitive only');st.append('i64'if name in old.INT_BIN else'bool')
  elif op=='jump':succ=[a]
  elif op=='jump_false':need(pop()=='bool','bool condition');succ=[pc+1,a]
  elif op=='end':need(initialized and pop()==ret and not st,'return sole current unique builder value');succ=[]
  else:raise Refuse('unsupported instruction '+op)
  peak=max(peak,len(st),len(stack));need(peak<=64,'operand stack bound')
  for dst in succ:q.append((dst,tuple(st),tuple(local),initialized))
 frame=((8*(len(ls)+peak+3+8)+MAX_OUTPUT+15)//16)*16+16
 need(frame<=4096,'bounded private descriptors and scalar frame')
 return p,{pc:(st,loc)for pc,(st,loc,_)in states.items()},peak,frame,builder
def independent(root,raw):
 core=root/'bind-v37-flow-fix/bind-core-flow-fix';need(sha(core.read_bytes())==CORE,'exact original independent core')
 with tempfile.TemporaryDirectory(prefix='bind-borrowed-admission-')as td:
  q=Path(td)/'ir.json';q.write_bytes(raw)
  r=subprocess.run([core,'check-ir',q,'--expect-ir-sha',sha(raw)],capture_output=True,timeout=60);z=json.loads(r.stdout)
  need(r.returncode==0 and z.get('ok')is True and z.get('independent_transport_verified')is True and z.get('checked_ir_sha256')==sha(raw),'exact original independent checked wire admission')
 return z
if __name__=='__main__':
 try:
  root,ir=map(Path,sys.argv[1:]);raw=ir.read_bytes();need(len(raw)<=4*1024*1024,'IR transport bound');z=independent(root,raw);p,st,peak,frame,builder=admit(root,raw)
  print(canon({'ok':True,'checked_ir_sha256':sha(raw),'independent_core_sha256':CORE,'actual_independent_core_admitted':True,'reachable_pcs':len(st),'physical_input_span_limit':MAX_LENGTH,'operand_peak':peak,'bounded_frame_proposal_bytes':frame,'builder_local_slot':builder,'max_generated_bytes':MAX_OUTPUT,'native_emitted':False,'source_rewritten':False}).decode())
 except Exception as e:print(canon({'ok':False,'error':str(e),'native_emitted':False}).decode());raise SystemExit(1)
