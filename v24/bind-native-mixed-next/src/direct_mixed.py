"""Real schema4 checked-IR AMD64 emitter; reuse exact scalar Frame/Code/ELF.
No evaluation, no C/C++ source, no target fallback.
"""
from pathlib import Path
import sys,argparse
H=Path(__file__).resolve().parents[1];R=H.parent
# Dedicated sibling modules, no replacement of the frozen scalar backend.
sys.path.insert(0,str(R/'bind-native-scalar-next/src'))
from direct_typed import Frame,Code,elf64,align,u32,rawsha,canon,sym,need,STATUSES
from abi64 import MAX_PORTS,incoming
from i386 import Reject
from mixed_admission import decode_checked_ir,typename
from mixed_numeric import emit as numeric
class MixedFrame(Frame):
 def enter(self):
  c=self.c;size=align(8*(self.n+self.peak+3),16)
  c.out('55','4889e5','4881ec',u32(size));self.mem('4889bd',self.outp);self.mem('4889b5',self.fuelp)
  for k,p in enumerate(self.f['ports']):
   if k<4:self.mem(self.regstore[k],self.local(k));self.load(self.local(k))
   else:self.load(incoming(k));self.store(self.local(k))
   t=typename(p['type'])
   if t!='i64':
    c.out('4889c2','48c1ea20','4885d2');c.cond('85',self.trap('badarg'))
   if t=='bool':c.out('83f801');c.cond('87',self.trap('badarg'))
 def emit(self,states):
  c=self.c;self.enter()
  for ins in self.f['code']:
   pc=ins['pc']
   if pc not in states:continue
   types,_=states[pc];h=len(types);op=ins['op'];a=ins['a']
   c.label(self.label(pc));self.tick()
   if op=='const':self.imm(int(ins['literal']));self.store(self.stk(h))
   elif op=='prim' and ins['primitive'] in ('and','or','not'):
    k=ins['primitive']
    if k=='not':self.load(self.stk(h-1));c.out('83f001');self.store(self.stk(h-1))
    else:self.load(self.stk(h-2));self.mem('2385' if k=='and' else '0b85',self.stk(h-1));self.store(self.stk(h-2))
   elif numeric(c,ins,types,self.stk,self.prefix):pass
   elif op=='load':self.load(self.local(a));self.store(self.stk(h))
   elif op=='bind':self.load(self.stk(h-1));self.store(self.local(a))
   elif op in ('pop','unbind'):pass
   elif op=='dup':self.load(self.stk(h-1));self.store(self.stk(h))
   elif op=='jump':c.jmp(self.label(a))
   elif op=='jump_false':self.load(self.stk(h-1));c.out('85c0');c.cond('84',self.label(a))
   elif op=='call':self.call(ins,h)
   elif op=='end':self.end(h)
   else:raise ValueError('unimplemented mixed instruction '+op)
  for k,status in STATUSES.items():c.label(self.trap(k));c.out('b8',u32(status),'c9c3')
  c.label(self.trap('propagate'));c.out('c9c3')
def build(raw,target):
 need(target=='x86_64','schema4 direct native target AMD64 only')
 p,(states,peaks,bound)=decode_checked_ir(raw,'amd64');fs=p['functions']
 need(all(len(f['ports'])<=MAX_PORTS for f in fs),'scalar ABI port bound')
 # independent computed bound plus ABI check; includes outgoing stack slots
 c=Code();entries=[]
 for f,st,peak in zip(fs,states,peaks):
  while len(c.b)%16:c.out('90')
  start=len(c.b);MixedFrame(c,target,f,peak).emit(st);entries.append((sym(f['id']),start,len(c.b)-start))
 text=c.finish();obj=elf64(text,entries,c.reloc)
 paths=[H/'src'/n for n in ('direct_mixed.py','mixed_admission.py','mixed_numeric.py')]+[R/'bind-native-scalar-next/src'/n for n in ('direct_typed.py','typed_admission.py','abi64.py')]+[R/'bind-machine-core-probe/src'/n for n in ('typed32.py','x86_operands.py')]+[R/'bind-freestanding-i386-probe/src'/n for n in ('i386.py','x86_64.py')]
 return obj,{'schema':4,'target':'x86_64-direct-mixed-scalar','abi':'bind-x86_64-checked-carrier-v2',
  'ir_raw_sha256':rawsha(raw),'object_sha256':rawsha(obj),'producer_sources_sha256':{str(p.relative_to(R)):rawsha(p.read_bytes()) for p in paths},
  'text_bytes':len(text),'relocations':len(c.reloc),'static_max_internal_stack_bytes':bound,
  'symbols':{f['id']:{'symbol':n,'ports':[p['id'] for p in f['ports']],'types':[p['type'] for p in f['ports']],'returns':f['returns'],'offset':at,'size':size} for f,(n,at,size) in zip(fs,entries)},'entry':fs[p['entry']]['id']}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('target');ap.add_argument('ir',type=Path);ap.add_argument('object',type=Path);ap.add_argument('manifest',type=Path);a=ap.parse_args()
 try:
  need(not a.object.exists() and not a.manifest.exists(),'refuse overwrite')
  obj,m=build(a.ir.read_bytes(),a.target)
  with a.object.open('xb')as f:f.write(obj)
  with a.manifest.open('x')as f:f.write(canon(m)+'\n')
  print(canon({'ok':True,**m}))
 except (ValueError,KeyError,TypeError,IndexError,Reject) as e:
  print(canon({'ok':False,'code':'E_TARGET_MIXED_SCALAR','message':str(e)}));raise SystemExit(1)
if __name__=='__main__':main()
