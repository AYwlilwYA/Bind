#!/usr/bin/env python3
"""Independent direct i386 scalar backend. No C/C++/assembly code generation.

Input: real checked Bind IR schema 1, independently validated by IR-only CLI.
Output: little endian ELF32 ET_REL, direct machine instructions and PC32
relocations, no runtime libraries. Explicit checked cdecl ABI documented in README.
Unsupported instructions/types/effects are rejected, never interpreted.
"""
import argparse,collections,hashlib,json,os,struct,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
VERIFY=ROOT/'bind-selfhost-v2-ir-cli-probe/build/bind'
class Reject(Exception):pass
def need(x,s):
 if not x:raise Reject(s)
def u32(n):return struct.pack('<I',n&0xffffffff)
def num(n):return isinstance(n,int) and not isinstance(n,bool)
def sym(id):return 'bind_'+hashlib.sha256(id.encode()).hexdigest()[:24]
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def rawsha(b):return hashlib.sha256(b).hexdigest()
def align(n,a):return (n+a-1)//a*a
SCALAR={'i64','bool'}; COMPS={'eq','ne','lt','le','gt','ge'}
BIN={'add','sub','and','or'}|COMPS

# Abstract execution: per-PC operand types + definite-initialized local types.
# Every reachable jump target must agree, and all code (including unreachable)
# must meet the supported-subset structural whitelist. Independent checked IR
# validation remains mandatory. Unreachable valid scalar jumps are not emitted.
def analyze(p):
 fs=p['functions'];need(p['schema']==1 and p['imports']==[],'no imports in scalar i386 profile')
 need(0<len(fs)<=64 and num(p['entry']) and 0<=p['entry']<len(fs),'function/entry bound')
 calls=[set() for f in fs];state_maps=[];max_depth=[];supported={'const','load','bind','unbind','dup','pop','prim','call','jump','jump_false','end'}
 for j,f in enumerate(fs):
  need(f['index']==j and isinstance(f['id'],str) and isinstance(f['returns'],str) and f['returns'] in SCALAR and f['type_params']==[] and f['exits']==['value'] and f['effect_mask']==0 and not f['may_pause'] and not f['requires_atomic'],'unsupported signature/effect for '+f['id'])
  n=len(f['locals']);code=f['code'];ports=f['ports'];need(len(ports)<=n<=64 and 0<len(code)<=8192,'function resource bound')
  need(all(isinstance(x['type'],str) and x['type'] in SCALAR and x['slot']==i and f['locals'][i]==x['id'] for i,x in enumerate(ports)),'scalar stable ports only')
  for pc,i in enumerate(code):
   op=i['op'];a=i['a'];b=i['b'];need(i['pc']==pc and op in supported,'unsupported instruction '+op)
   need(num(a) and num(b),'integer instruction fields')
   if op in {'jump','jump_false'}:need(0<=a<len(code),'invalid jump')
   if op in {'load','bind','unbind'}:need(0<=a<n,'invalid local slot')
   if op=='prim':
    k=i['primitive'];need(k in BIN|{'not'} and b==(1 if k=='not' else 2),'unsupported primitive '+k)
   if op=='const':need(isinstance(i['literal'],bool) or num(i['literal']) and -(1<<63)<=i['literal']<(1<<63),'unsupported literal')
   if op=='call':
    need(0<=a<len(fs),'invalid callee');arity=len(fs[a]['ports'])
    need(b==arity and sorted(i['edges'])==list(range(arity)),'incomplete or duplicate stable ports');calls[j].add(a)
   if op=='end':need(a==0,'multi-exit unsupported')
  # Worklist: join local initialization conservatively (None if any incoming
  # path uninitialized); disagreeing known local types are rejected.
  states={};q=collections.deque([(0,(),tuple([x['type'] for x in ports]+[None]*(n-len(ports))))]);peak=0
  while q:
   pc,st,loc=q.popleft();need(0<=pc<len(code),'reachable fallthrough')
   if pc in states:
    os_,ol=states[pc];need(os_==st,'stack type/height conflict')
    merged=[]
    for x,y in zip(ol,loc):
     need(x is None or y is None or x==y,'local type conflict')
     merged.append(x if x==y else None)
    loc=tuple(merged)
    if loc==ol:continue
   states[pc]=(st,loc);peak=max(peak,len(st));need(peak<=64,'operand stack bound')
   st=list(st);loc=list(loc);i=code[pc];op=i['op'];a=i['a'];b=i['b']
   def pop():
    need(st,'stack underflow');return st.pop()
   succ=[pc+1]
   if op=='const':st.append('bool' if isinstance(i['literal'],bool) else 'i64')
   elif op=='load':need(loc[a] in SCALAR,'uninitialized local');st.append(loc[a])
   elif op=='bind':
    v=pop();need(loc[a] in (None,v),'local type changed');loc[a]=v
   elif op=='unbind':loc[a]=None
   elif op=='dup':need(st,'dup empty');st.append(st[-1])
   elif op=='pop':pop()
   elif op=='prim':
    k=i['primitive'];r=pop()
    if k=='not':need(r=='bool','not expects bool');st.append('bool')
    else:
     l=pop()
     if k in ('add','sub','lt','le','gt','ge'):need(l==r=='i64','i64 operand mismatch')
     elif k in ('and','or'):need(l==r=='bool','bool operand mismatch')
     else:need(l==r and l in SCALAR,'comparison type mismatch')
     st.append('i64' if k in ('add','sub') else 'bool')
   elif op=='call':
    target=fs[a];values=[pop() for _ in range(b)][::-1]
    need(all(values[k]==target['ports'][port]['type'] for k,port in enumerate(i['edges'])),'call type mismatch')
    st.append(target['returns'])
   elif op=='jump':succ=[a]
   elif op=='jump_false':need(pop()=='bool','branch expects bool');succ=[pc+1,a]
   elif op=='end':need(pop()==f['returns'] and not st,'return stack/type mismatch');succ=[]
   for x in succ:q.append((x,tuple(st),tuple(loc)))
  state_maps.append(states);max_depth.append(peak)
 # Only finite acyclic native call stack allowed. Budget fuel prevents
 # arbitrary loop divergence, not uncontrolled recursive native stack growth.
 visited={};chain={}
 def measure(j):
  need(visited.get(j)!=1,'recursive call cycle unsupported')
  if visited.get(j)==2:return chain[j]
  visited[j]=1;f=fs[j];frame=8*(len(f['locals'])+max_depth[j]+1)
  child=max((8+8*len(fs[c]['ports'])+4+measure(c) for c in calls[j]),default=0)
  chain[j]=frame+4+child;visited[j]=2;return chain[j]
 bound=max(measure(j) for j in range(len(fs)));need(bound<=4096,'native static stack bound')
 return state_maps,max_depth,bound

class Code:
 def __init__(self):self.b=bytearray();self.labels={};self.fix=[];self.reloc=[];self.unique=0
 def out(self,*xs):
  for x in xs:self.b.extend(bytes.fromhex(x) if isinstance(x,str) else x)
 def label(self,x):need(x not in self.labels,'duplicate label');self.labels[x]=len(self.b)
 def branch(self,opcode,label):
  self.out(opcode);at=len(self.b);self.out(u32(0));self.fix.append((at,label))
 def cond(self,c,label):self.branch('0f'+c,label)
 def jmp(self,label):self.branch('e9',label)
 def call(self,idx):
  self.out('e8');self.reloc.append((len(self.b),idx));self.out(u32(-4))
 def gensym(self):self.unique+=1;return '$'+str(self.unique)
 def finish(self):
  for at,label in self.fix:
   need(label in self.labels,'missing machine label')
   struct.pack_into('<i',self.b,at,self.labels[label]-(at+4))
  return bytes(self.b)

def emit_fn(c,f,fs,states,peak):
 idx=f['index'];prefix=str(idx)+':';L=lambda pc:prefix+str(pc)
 locals_=len(f['locals']);slot=lambda n:-8*(n+1)
 stk=lambda n:slot(locals_+n)
 scratch=stk(peak)
 # Return eax=status. Every value is an eight-byte slot (bool encoded 0/1).
 def mem(op,d):c.out(op,u32(d))
 def load(d):mem('8b85',d);mem('8b95',d+4)
 def store(d):mem('8985',d);mem('8995',d+4)
 def imm(v):c.out('b8',u32(v),'ba',u32(v>>32))
 c.out('55','89e5','81ec',u32(8*(locals_+peak+1)))
 # cdecl: out at ebp+8, fuel at +12, i64 args from +16
 for k,p in enumerate(f['ports']):
  load(16+8*k)
  if p['type']=='bool':
   c.out('85d2');c.cond('85',prefix+'badarg');c.out('83f801');c.cond('87',prefix+'badarg')
  store(slot(k))
 for ins in f['code']:
  pc=ins['pc']
  if pc not in states:continue
  types,_=states[pc];h=len(types);op=ins['op'];a=ins['a'];b=ins['b']
  c.label(L(pc))
  # Exact one fuel unit for each executed original IR instruction.
  c.out('8b4d0c','833900');c.cond('84',prefix+'budget');c.out('ff09')
  if op=='const':imm(int(ins['literal']));store(stk(h))
  elif op=='load':load(slot(a));store(stk(h))
  elif op=='bind':load(stk(h-1));store(slot(a))
  elif op=='unbind' or op=='pop':pass
  elif op=='dup':load(stk(h-1));store(stk(h))
  elif op=='prim':
   k=ins['primitive']
   if k=='not':load(stk(h-1));c.out('83f001');store(stk(h-1))
   else:
    left,right=stk(h-2),stk(h-1);load(left)
    if k in ('add','sub'):
     mem('0385' if k=='add' else '2b85',right)
     mem('1395' if k=='add' else '1b95',right+4)
     c.cond('80',prefix+'overflow')
    elif k in ('and','or'):mem('2385' if k=='and' else '0b85',right)
    else:
     yes,no,done=c.gensym(),c.gensym(),c.gensym()
     mem('3b95',right+4)
     if k in ('eq','ne'):
      c.cond('85',no if k=='eq' else yes);mem('3b85',right)
      c.cond('84' if k=='eq' else '85',yes);c.jmp(no)
     else:
      c.cond('8c',yes if k in ('lt','le') else no);c.cond('8f',yes if k in ('gt','ge') else no)
      mem('3b85',right)
      c.cond({'lt':'82','le':'86','gt':'87','ge':'83'}[k],yes);c.jmp(no)
     c.label(yes);imm(1);c.jmp(done);c.label(no);imm(0);c.label(done)
    store(left)
  elif op=='jump':c.jmp(L(a))
  elif op=='jump_false':load(stk(h-1));c.out('85c0');c.cond('84',L(a))
  elif op=='call':
   # All expressions already evaluated in source order. Push by callee's
   # stable slot mapping (cdecl right-to-left), not source edge order.
   by_port={port:k for k,port in enumerate(ins['edges'])}
   for port in range(b-1,-1,-1):
    d=stk(h-b+by_port[port]);mem('ffb5',d+4);mem('ffb5',d)
   c.out('ff750c');mem('8d85',scratch);c.out('50');c.call(a)
   c.out('81c4',u32(8+8*b),'85c0');c.cond('85',prefix+'propagate')
   load(scratch);store(stk(h-b))
  elif op=='end':
   load(stk(h-1));c.out('8b4d08','8901','895104','31c0','c9c3')
 c.label(prefix+'overflow');c.out('b801000000','c9c3')
 c.label(prefix+'budget');c.out('b802000000','c9c3')
 c.label(prefix+'badarg');c.out('b803000000','c9c3')
 c.label(prefix+'propagate');c.out('c9c3')

def make_elf(text,entries,relocs):
 # ELF32 little-endian relocatable object. Local branch displacements are
 # already fixed; external-to-function calls have R_386_PC32 relocations.
 strings=bytearray(b'\0');symbols=bytearray(16)
 for name,start,size in entries:
  offset=len(strings);strings.extend(name.encode()+b'\0')
  symbols.extend(struct.pack('<IIIBBH',offset,start,size,0x12,0,1))
 rel=b''.join(struct.pack('<II',offset,((idx+1)<<8)|2) for offset,idx in relocs)
 names=b'\0.text\0.rel.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0'
 sections=[('',0,0,b'',0,0,0,0),('.text',1,6,text,0,0,16,0),('.rel.text',9,0,rel,3,1,4,8),
  ('.symtab',2,0,symbols,4,1,4,16),('.strtab',3,0,strings,0,0,1,0),
  ('.shstrtab',3,0,names,0,0,1,0),('.note.GNU-stack',1,0,b'',0,0,1,0)]
 body=bytearray(52);headers=[]
 for name,typ,flags,data,link,info,al,ent in sections:
  if not typ:headers.append(bytes(40));continue
  at=align(len(body),al);body.extend(bytes(at-len(body)));body.extend(data)
  headers.append(struct.pack('<IIIIIIIIII',names.index(name.encode()+b'\0'),typ,flags,0,at,len(data),link,info,al,ent))
 shoff=align(len(body),4);body.extend(bytes(shoff-len(body)));body.extend(b''.join(headers))
 ident=b'\x7fELF'+bytes([1,1,1,0])+bytes(8)
 body[:52]=struct.pack('<16sHHIIIIIHHHHHH',ident,1,3,1,0,0,shoff,0,52,0,0,40,len(sections),5)
 return bytes(body)

def build(raw):
 # Check exact bytes independently, even though target backend adds its own
 # narrower checks. Never invoke old source lower on the candidate.
 need(len(raw)<=4*1024*1024,'IR transport size bound')
 with tempfile.NamedTemporaryFile(prefix='exact-ir-',suffix='.json',dir=ROOT/'bind-freestanding-i386-probe',delete=True) as f:
  f.write(raw);f.flush()
  r=subprocess.run([VERIFY,'check-ir',f.name],capture_output=True,timeout=30)
 need(r.returncode==0,'independent IR rejected: '+r.stdout.decode(errors='replace')[:500])
 p=json.loads(raw);states,peaks,bound=analyze(p);c=Code();es=[]
 for f,st,peak in zip(p['functions'],states,peaks):
  while len(c.b)%16:c.out('90')
  start=len(c.b);emit_fn(c,f,p['functions'],st,peak);es.append((sym(f['id']),start,len(c.b)-start))
 text=c.finish();artifact=make_elf(text,es,c.reloc)
 return artifact,{'schema':1,'target':'i386-elf32-direct','abi':'bind-i386-cdecl-checked-v1','ir_raw_sha256':rawsha(raw),
  'independent_verifier_sha256':rawsha(VERIFY.read_bytes()),'object_sha256':rawsha(artifact),'text_bytes':len(text),
  'relocations':len(c.reloc),'static_max_internal_stack_bytes':bound,
  'symbols':{f['id']:{'symbol':name,'ports':[p['id'] for p in f['ports']],'types':[p['type'] for p in f['ports']],'returns':f['returns'],'offset':start,'size':size}
             for f,(name,start,size) in zip(p['functions'],es)},'entry':p['functions'][p['entry']]['id']}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('ir',type=Path);ap.add_argument('object',type=Path);ap.add_argument('manifest',type=Path);a=ap.parse_args()
 try:
  need(not a.object.exists() and not a.manifest.exists(),'refuse overwrite')
  obj,m=build(a.ir.read_bytes())
  with a.object.open('xb') as f:f.write(obj)
  with a.manifest.open('x') as f:f.write(canon(m)+'\n')
  print(canon({'ok':True,**m}))
 except (Reject,KeyError,TypeError,ValueError,subprocess.TimeoutExpired) as e:
  print(canon({'ok':False,'code':'E_TARGET_I386','message':str(e)}));raise SystemExit(1)
if __name__=='__main__':main()
