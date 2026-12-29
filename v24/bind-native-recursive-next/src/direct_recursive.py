"""AMD64 direct scalar machine code, explicit bounded activation count and
new private stack ABI. Original frozen scalar backend/ELF remains untouched.
"""
from pathlib import Path
import sys,argparse,subprocess,tempfile
H=Path(__file__).resolve().parents[1];R=H.parent
sys.path.insert(0,str(R/'bind-native-mixed-next/src'))
sys.path.insert(0,str(R/'bind-native-scalar-next/src'))
from direct_mixed import MixedFrame,Frame,Code,elf64,align,u32,rawsha,canon,sym,need,STATUSES,Reject
from abi64 import incoming
from mixed_admission import typename
from mixed_numeric import emit as numeric
from recursive_plan import parse_plan
from i386 import VERIFY

class RecursiveFrame(MixedFrame):
 def enter(self):
    c=self.c
    # R15 points to trusted root context (remaining, peak, frame_limit).
    # Match VM::push before materializing the frame; CALL tick already ran.
    c.out('41833f00');c.cond('84',self.trap('depth_unadmitted'))
    c.out('41ff0f','418b4708','412b07','413b4704');done=c.gensym();c.cond('86',done)
    c.out('41894704');c.label(done)
    size=align(8*(self.n+self.peak+3),16)
    c.out('55','4889e5','4881ec',u32(size));self.mem('4889bd',self.outp);self.mem('4889b5',self.fuelp)
    for k,p in enumerate(self.f['ports']):
        if k<4:self.mem(self.regstore[k],self.local(k));self.load(self.local(k))
        else:self.load(incoming(k));self.store(self.local(k))
        t=p['type'] if isinstance(p['type'],str)else typename(p['type'])
        if t!='i64':
            c.out('4889c2','48c1ea20','4885d2');c.cond('85',self.trap('badarg'))
        if t=='bool':c.out('83f801');c.cond('87',self.trap('badarg'))
 def admitted_exit(self):
    self.c.out('41ff07','c9c3') # restore activation quota even on trap
 def end(self,h):
    self.load(self.stk(h-1));self.mem('488b8d',self.outp);self.c.out('488901','31c0');self.admitted_exit()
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
        else:raise ValueError('unimplemented recursive profile instruction '+op)
    for k,status in STATUSES.items():c.label(self.trap(k));c.out('b8',u32(status));self.admitted_exit()
    c.label(self.trap('propagate'));self.admitted_exit()
    # Rejected CALL has return address only; no frame to leave/restore.
    c.label(self.trap('depth_unadmitted'));c.out('b8',u32(8),'c3')
def build(raw,target):
 need(target=='x86_64','recursive native target AMD64 only')
 p,states,peaks,plan=parse_plan(raw)
 if p['schema']==1:
    # Reuse actual old independent loader for exact serialized legacy input;
    # the target-specific shape/typing verifier above imposes scalar subset.
    with tempfile.NamedTemporaryFile(dir=H/'evidence',suffix='.json') as f:
        f.write(raw);f.flush();rr=subprocess.run([str(VERIFY),'check-ir',f.name],capture_output=True,timeout=30)
    need(rr.returncode==0,'legacy independent IR rejected: '+rr.stdout.decode(errors='replace')[:500])
 c=Code();entries=[]
 for f,st,peak in zip(p['functions'],states,peaks):
    while len(c.b)%16:c.out('90')
    start=len(c.b);RecursiveFrame(c,target,f,peak).emit(st);entries.append((sym(f['id']),start,len(c.b)-start))
 text=c.finish();obj=elf64(text,entries,c.reloc)
 fs=p['functions'];paths=[H/'src'/n for n in ('direct_recursive.py','recursive_plan.py','legacy_recursive_admission.py','mixed_recursive_admission.py')]+[R/'bind-native-mixed-next/src'/n for n in ('direct_mixed.py','mixed_admission.py','mixed_numeric.py')]+[R/'bind-native-scalar-next/src'/n for n in ('direct_typed.py','typed_admission.py','abi64.py')]+[R/'bind-machine-core-probe/src'/n for n in ('typed32.py','x86_operands.py')]+[R/'bind-freestanding-i386-probe/src'/n for n in ('i386.py','x86_64.py')]
 if p['schema']==1:paths.append(VERIFY)
 return obj,{'schema':p['schema'],'target':'x86_64-direct-recursive-scalar','abi':'bind-amd64-checked-recursive-v3',
    'ir_raw_sha256':rawsha(raw),'object_sha256':rawsha(obj),'producer_sources_sha256':{str(q.relative_to(R)):rawsha(q.read_bytes()) for q in paths},
    'text_bytes':len(text),'relocations':len(c.reloc),'activation_layout':plan,
    'symbols':{f['id']:{'symbol':n,'ports':[p['id'] for p in f['ports']],'types':[p['type'] for p in f['ports']],'returns':f['returns'],'offset':at,'size':size} for f,(n,at,size)in zip(fs,entries)},'entry':fs[p['entry']]['id'],
    'scope':'private launcher ABI only: R15=root activation context; not callable through old C ABI'}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('target');ap.add_argument('ir',type=Path);ap.add_argument('object',type=Path);ap.add_argument('manifest',type=Path);a=ap.parse_args()
 try:
    need(not a.object.exists() and not a.manifest.exists(),'refuse overwrite')
    obj,m=build(a.ir.read_bytes(),a.target)
    with a.object.open('xb')as f:f.write(obj)
    with a.manifest.open('x')as f:f.write(canon(m)+'\n')
    print(canon({'ok':True,**m}))
 except (Reject,ValueError,KeyError,TypeError,IndexError,subprocess.TimeoutExpired)as e:
    print(canon({'ok':False,'code':'E_TARGET_RECURSIVE_SCALAR','message':str(e)}));raise SystemExit(1)
if __name__=='__main__':main()
