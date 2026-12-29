"""Checked schema2 typed 32-bit direct backend driver.
Owns ABI/frames/control/calls/ELF; numeric target ops and independent
typed IR verification are provided by sibling shared machine core.
No target source-to-C/C++ path, no legacy target execution fallback.
"""
import argparse,json,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1];ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'bind-freestanding-i386-probe/src'))
from i386 import Code,make_elf,align,sym,u32,rawsha,canon,Reject,need
from x86_64 import elf as elf64,u64
from abi64 import MAX_PORTS,stack_bytes,incoming,prepare,release
sys.path.insert(0,str(ROOT/'bind-machine-core-probe/src'))
# API locks provided by machine core agent. No permissive fallback validator.
from typed_admission import decode_checked_ir, emit_numeric

STATUSES={'overflow':1,'budget':2,'badarg':3,'divzero':4,'bounds':5}
NUMERIC={'const_int','int_binary','bit_binary','bit_unary','shift','int_compare','cast_int','prim','const'}

class Frame:
 """Direct target-specific ABI and local frame operations.
 Numeric emitter receives actual x86 Code, stack-slot locator and helpers.
 All narrow values returned with high carrier bits zero.
 """
 def __init__(self,c,target,f,peak):
  self.c=c;self.target=target;self.f=f;self.peak=peak;self.prefix=str(f['index'])+':'
  self.n=len(f['locals']);self.x64=target=='x86_64'
  self.scratch=self.stk(peak);self.outp=self.stk(peak+1);self.fuelp=self.stk(peak+2)
  self.regstore=['488995','48898d','4c8985','4c898d']
  self.regload=['488b95','488b8d','4c8b85','4c8b8d']
 def local(self,k):return -8*(k+1)
 def stk(self,k):return self.local(self.n+k)
 def label(self,pc):return self.prefix+str(pc)
 def trap(self,name):return self.prefix+name
 def mem(self,op,d):self.c.out(op,u32(d))
 def load(self,d):
  if self.x64:self.mem('488b85',d)
  else:self.mem('8b85',d);self.mem('8b95',d+4)
 def store(self,d):
  if self.x64:self.mem('488985',d)
  else:self.mem('8985',d);self.mem('8995',d+4)
 def imm(self,x):
  if self.x64:self.c.out('48b8',u64(x))
  else:self.c.out('b8',u32(x),'ba',u32(x>>32))
 def enter(self):
  c=self.c
  if self.x64:
   size=align(8*(self.n+self.peak+3),16)
   c.out('55','4889e5','4881ec',u32(size));self.mem('4889bd',self.outp);self.mem('4889b5',self.fuelp)
  else:
   size=8*(self.n+self.peak+1);c.out('55','89e5','81ec',u32(size))
  for k,p in enumerate(self.f['ports']):
   if self.x64:
    if k<4:self.mem(self.regstore[k],self.local(k));self.load(self.local(k))
    else:self.load(incoming(k));self.store(self.local(k))
    # Valid high bits must be zero even for signed i32.
    c.out('4889c2','48c1ea20','4885d2');c.cond('85',self.trap('badarg'))
   else:
    self.load(16+8*k);c.out('85d2');c.cond('85',self.trap('badarg'));self.store(self.local(k))
   if p['type']['kind']=='bool':
    c.out('83f801');c.cond('87',self.trap('badarg'))
 def tick(self):
  c=self.c
  if self.x64:self.mem('488b8d',self.fuelp)
  else:c.out('8b4d0c')
  c.out('833900');c.cond('84',self.trap('budget'));c.out('ff09')
 def call(self,ins,h):
  c=self.c;a=ins['a'];b=ins['b'];byport={port:k for k,port in enumerate(ins['edges'])}
  if self.x64:
   size=prepare(c,h,b,byport,self.stk,self.load,self.mem,self.regload,u32)
   self.mem('488dbd',self.scratch);self.mem('488bb5',self.fuelp);c.call(a);release(c,size,u32)
  else:
   for port in range(b-1,-1,-1):
    d=self.stk(h-b+byport[port]);self.mem('ffb5',d+4);self.mem('ffb5',d)
   c.out('ff750c');self.mem('8d85',self.scratch);c.out('50');c.call(a);c.out('81c4',u32(8+8*b))
  c.out('85c0');c.cond('85',self.trap('propagate'));self.load(self.scratch);self.store(self.stk(h-b))
 def end(self,h):
  self.load(self.stk(h-1))
  if self.x64:self.mem('488b8d',self.outp);self.c.out('488901')
  else:self.c.out('8b4d08','8901','895104')
  self.c.out('31c0','c9c3')
 def emit(self,states):
  c=self.c;self.enter()
  for ins in self.f['code']:
   pc=ins['pc']
   if pc not in states:continue
   types,_=states[pc];h=len(types);op=ins['op'];a=ins['a']
   c.label(self.label(pc));self.tick()
   if op=='const':self.imm(int(ins['literal']));self.store(self.stk(h))
   elif op=='prim':
    k=ins['primitive']
    if k=='not':
     self.load(self.stk(h-1));c.out('83f001');self.store(self.stk(h-1))
    else:
     self.load(self.stk(h-2));self.mem('2385' if k=='and' else '0b85',self.stk(h-1));self.store(self.stk(h-2))
   elif op in NUMERIC:
    need(emit_numeric(c,ins,types,self.stk,self.prefix,'amd64' if self.x64 else 'i386'),'missing typed numeric encoding')
   elif op=='load':self.load(self.local(a));self.store(self.stk(h))
   elif op=='bind':self.load(self.stk(h-1));self.store(self.local(a))
   elif op in ('pop','unbind'):pass
   elif op=='dup':self.load(self.stk(h-1));self.store(self.stk(h))
   elif op=='jump':c.jmp(self.label(a))
   elif op=='jump_false':self.load(self.stk(h-1));c.out('85c0');c.cond('84',self.label(a))
   elif op=='call':self.call(ins,h)
   elif op=='end':self.end(h)
   else:raise Reject('unimplemented instruction '+op)
  for name,status in STATUSES.items():c.label(self.trap(name));c.out('b8',u32(status),'c9c3')
  c.label(self.trap('propagate'));c.out('c9c3')

def build(raw,target):
 p,(states,peaks,_)=decode_checked_ir(raw,'amd64' if target=='x86_64' else 'i386');fs=p['functions']
 need(target in ('i386','x86_64'),'unknown machine target')
 need(all(len(f['ports'])<=(MAX_PORTS if target=='x86_64' else 4) for f in fs),'target scalar ABI port bound')
 # Separate upper bound including actual ABI overhead, computed after
 # independent verifier proved acyclic call graph.
 bounds={}
 def measure(j):
  if j not in bounds:
   f=fs[j];x64=target=='x86_64'
   frame=(align(8*(len(f['locals'])+peaks[j]+3),16)+16) if x64 else (8*(len(f['locals'])+peaks[j]+1)+4)
   child=max(((stack_bytes(len(fs[i['a']]['ports'])) if x64 else 12+8*len(fs[i['a']]['ports']))+measure(i['a']) for i in f['code'] if i['op']=='call'),default=0)
   bounds[j]=frame+child
  return bounds[j]
 bound=max(measure(j) for j in range(len(fs)));need(bound<=4096,'machine stack bound')
 c=Code();entries=[]
 for f,st,peak in zip(fs,states,peaks):
  while len(c.b)%16:c.out('90')
  start=len(c.b);Frame(c,target,f,peak).emit(st);entries.append((sym(f['id']),start,len(c.b)-start))
 text=c.finish()
 obj=(elf64 if target=='x86_64' else make_elf)(text,entries,c.reloc)
 m={'schema':2,'target':target+'-direct-typed32','abi':'bind-'+target+'-checked-carrier-v2','ir_raw_sha256':rawsha(raw),
    'typed_independent_verifier_encoder_sha256':rawsha((HERE/'src/typed_admission.py').read_bytes()),
    'producer_sources_sha256':{name:rawsha(path.read_bytes()) for name,path in {
      'direct_typed.py':Path(__file__), 'typed_admission.py':HERE/'src/typed_admission.py','abi64.py':HERE/'src/abi64.py', 'typed32.py':ROOT/'bind-machine-core-probe/src/typed32.py',
      'x86_operands.py':ROOT/'bind-machine-core-probe/src/x86_operands.py',
      'i386.py':ROOT/'bind-freestanding-i386-probe/src/i386.py','x86_64.py':ROOT/'bind-freestanding-i386-probe/src/x86_64.py'}.items()},'object_sha256':rawsha(obj),'text_bytes':len(text),'relocations':len(c.reloc),
    'static_max_internal_stack_bytes':bound,'symbols':{f['id']:{'symbol':name,'ports':[p['id'] for p in f['ports']],'types':[p['type'] for p in f['ports']],'returns':f['returns'],'offset':start,'size':size}
     for f,(name,start,size) in zip(fs,entries)},'entry':fs[p['entry']]['id']}
 return obj,m
def main():
 p=argparse.ArgumentParser();p.add_argument('target',choices=['i386','x86_64']);p.add_argument('ir',type=Path);p.add_argument('object',type=Path);p.add_argument('manifest',type=Path);a=p.parse_args()
 try:
  need(not a.object.exists() and not a.manifest.exists(),'refuse overwrite')
  obj,m=build(a.ir.read_bytes(),a.target)
  with a.object.open('xb') as f:f.write(obj)
  with a.manifest.open('x') as f:f.write(canon(m)+'\n')
  print(canon({'ok':True,**m}))
 except (Reject,ValueError,KeyError,TypeError,IndexError) as e:
  print(canon({'ok':False,'code':'E_TARGET_TYPED32','message':str(e)}));raise SystemExit(1)
if __name__=='__main__':main()
