"""Real immutable structural product AMD64 machine code.
Reuse private recursion context+launcher and existing exact scalar arithmetic;
all product loads, construction, updates, parameters and returns are native
value copies. Internal record carrier pointers never cross the entry ABI.
"""
from pathlib import Path
import sys,argparse,subprocess,tempfile
H=Path(__file__).resolve().parents[1];R=H.parent
sys.path.insert(0,str(R/'bind-native-recursive-next/src'))
sys.path.insert(0,str(R/'bind-native-mixed-next/src'))
sys.path.insert(0,str(R/'bind-native-scalar-next/src'))
from direct_recursive import RecursiveFrame,Code,elf64,align,u32,rawsha,canon,sym,need,STATUSES,Reject,VERIFY
from abi64 import incoming,stack_bytes
from mixed_numeric import emit as numeric
from product_plan import parse_plan,layout,member,product,key,scalar,shape_type,literal,flatten
class ProductFrame(RecursiveFrame):
 def __init__(self,c,f,fs,peak,plan):
    self.stride=plan['slot_stride_bytes'];self.fs=fs;self.plan=plan
    super().__init__(c,'x86_64',f,peak)
 def local(self,k):return -self.stride*(k+1)
 def copy(self,src,dst,t):
    if src==dst:return
    n=layout(t)[0]
    # memcpy for distinct full slots; memmove in either direction for
    # in-slot field views. Machine carrier order is stable field order.
    offsets=range(n-8,-1,-8) if src<dst<src+n else range(0,n,8)
    for o in offsets:self.load(src+o);self.store(dst+o)
 def enter(self):
    c=self.c
    c.out('41833f00');c.cond('84',self.trap('depth_unadmitted'))
    c.out('41ff0f','418b4708','412b07','413b4704');done=c.gensym();c.cond('86',done);c.out('41894704');c.label(done)
    size=align(self.stride*(self.n+self.peak+3),16);need(size==self.plan['local_frame_bytes'],'product frame plan mismatch')
    c.out('55','4889e5','4881ec',u32(size));self.mem('4889bd',self.outp);self.mem('4889b5',self.fuelp)
    # First capture all incoming carriers (some internal pointers); then
    # copy products into the callee's own immutable local slots.
    for k,p in enumerate(self.f['ports']):
       if k<4:self.mem(self.regstore[k],self.local(k))
       else:self.load(incoming(k));self.store(self.local(k))
    for k,p in enumerate(self.f['ports']):
       t=shape_type(p['type']);d=self.local(k)
       if product(t):
          self.mem('4c8b9d',d)
          for off in range(0,layout(t)[0],8):c.out('498b83',u32(off));self.store(d+off)
       elif t=='bool':self.load(d);c.out('4883f801');c.cond('87',self.trap('badarg'))
 def call_value(self,ins,types):
    c=self.c;h=len(types);b=ins['b'];byport={port:k for k,port in enumerate(ins['edges'])}
    n=stack_bytes(b)
    if n:c.out('4881ec',u32(n))
    for port in range(4,b):
       k=h-b+byport[port];d=self.stk(k)
       if product(types[k]):self.mem('488d85',d)
       else:self.load(d)
       c.out('48898424',u32(8*(port-4)))
    addr=['488d95','488d8d','4c8d85','4c8d8d']
    for port in range(min(b,4)):
       k=h-b+byport[port];self.mem(addr[port] if product(types[k])else self.regload[port],self.stk(k))
    self.mem('488dbd',self.scratch);self.mem('488bb5',self.fuelp);c.call(ins['a'])
    if n:c.out('4881c4',u32(n))
    c.out('85c0');c.cond('85',self.trap('propagate'))
    self.copy(self.scratch,self.stk(h-b),shape_type(self.fs[ins['a']]['returns']))
 def end_value(self,h,t):
    self.mem('4c8b9d',self.outp)
    for o in range(0,layout(t)[0],8):self.load(self.stk(h-1)+o);self.c.out('498983',u32(o))
    self.c.out('31c0');self.admitted_exit()
 def product_primitive(self,ins,types):
    c=self.c;h=len(types);k=ins['primitive']
    if k=='get':
       off,t=member(types[-2],types[-1]);self.copy(self.stk(h-2)+off,self.stk(h-2),t);return True
    if k=='put':
       off,t=member(types[-3],types[-2]);rec=types[-3];self.copy(self.stk(h-3),self.scratch,rec)
       self.copy(self.stk(h-1),self.scratch+off,t);self.copy(self.scratch,self.stk(h-3),rec);return True
    if k=='len':self.imm(len(types[-1][1]));self.store(self.stk(h-1));return True
    if k=='has':self.imm(int(any(f==types[-1][1]for f,t in types[-2][1])));self.store(self.stk(h-2));return True
    if k=='select':
       yes,done=c.gensym(),c.gensym();self.load(self.stk(h-3));c.out('4885c0');c.cond('85',yes)
       self.copy(self.stk(h-1),self.stk(h-3),types[-1]);c.jmp(done);c.label(yes)
       self.copy(self.stk(h-2),self.stk(h-3),types[-2]);c.label(done);return True
    if k in ('eq','ne')and product(types[-1]):
       diff,done=c.gensym(),c.gensym()
       for o in range(0,layout(types[-1])[0],8):
          self.load(self.stk(h-2)+o);self.mem('483b85',self.stk(h-1)+o);c.cond('85',diff)
       self.imm(int(k=='eq'));c.jmp(done);c.label(diff);self.imm(int(k=='ne'));c.label(done);self.store(self.stk(h-2));return True
    return False
 def emit(self,states):
    c=self.c;self.enter()
    for ins in self.f['code']:
       pc=ins['pc']
       if pc not in states:continue
       types,locals_=states[pc];h=len(types);op=ins['op'];a=ins['a']
       c.label(self.label(pc));self.tick()
       if op=='const':
          lit=ins['literal'];t=literal(lit)
          if not key(t):
             for k,v in enumerate(flatten(lit,t)):self.imm(v);self.store(self.stk(h)+8*k)
       elif op=='record':
          # Source evaluated each operand already. Scratch avoids in-place
          # overwrite when aggregate becomes the first old operand slot.
          fields=zip(ins['literal'],types[h-a:]);off=0
          for k,t in enumerate(t for _,t in fields):
             self.copy(self.stk(h-a+k),self.scratch+off,t);off+=layout(t)[0]
          # Scratch product copied to destination; exact field widths known.
          for o in range(0,off,8):self.load(self.scratch+o);self.store(self.stk(h-a)+o)
       elif op=='prim':
          if self.product_primitive(ins,types):pass
          elif ins['primitive'] in ('and','or','not'):
             k=ins['primitive']
             if k=='not':self.load(self.stk(h-1));c.out('83f001');self.store(self.stk(h-1))
             else:self.load(self.stk(h-2));self.mem('2385'if k=='and'else'0b85',self.stk(h-1));self.store(self.stk(h-2))
          else:need(numeric(c,ins,types,self.stk,self.prefix),'unsupported scalar primitive encoding')
       elif op=='load':self.copy(self.local(a),self.stk(h),locals_[a])
       elif op=='bind':self.copy(self.stk(h-1),self.local(a),types[-1])
       elif op in ('pop','unbind'):pass
       elif op=='dup':
          if not key(types[-1]):self.copy(self.stk(h-1),self.stk(h),types[-1])
       elif op=='jump':c.jmp(self.label(a))
       elif op=='jump_false':self.load(self.stk(h-1));c.out('85c0');c.cond('84',self.label(a))
       elif op=='call':self.call_value(ins,types)
       elif op=='end':self.end_value(h,types[-1])
       else:raise ValueError('unknown product opcode')
    for k,status in STATUSES.items():c.label(self.trap(k));c.out('b8',u32(status));self.admitted_exit()
    c.label(self.trap('propagate'));self.admitted_exit()
    c.label(self.trap('depth_unadmitted'));c.out('b8',u32(8),'c3')
def build(raw,target):
 need(target=='x86_64','product native target AMD64 only')
 p,states,peaks,plans=parse_plan(raw)
 with tempfile.NamedTemporaryFile(dir=H/'evidence',suffix='.json')as f:
    f.write(raw);f.flush();r=subprocess.run([str(VERIFY),'check-ir',f.name],capture_output=True,timeout=30)
 need(r.returncode==0,'actual independent legacy checked IR rejected: '+r.stdout.decode(errors='replace')[:500])
 c=Code();entries=[];fs=p['functions']
 for f,st,peak,plan in zip(fs,states,peaks,plans):
    while len(c.b)%16:c.out('90')
    at=len(c.b);ProductFrame(c,f,fs,peak,plan).emit(st);entries.append((sym(f['id']),at,len(c.b)-at))
 text=c.finish();obj=elf64(text,entries,c.reloc)
 paths=[H/'src'/n for n in ('direct_product.py','product_plan.py')]+[R/'bind-native-recursive-next/src'/n for n in ('direct_recursive.py','recursive_plan.py','legacy_recursive_admission.py','mixed_recursive_admission.py')]+[R/'bind-native-mixed-next/src'/n for n in ('direct_mixed.py','mixed_admission.py','mixed_numeric.py')]+[R/'bind-native-scalar-next/src'/n for n in ('direct_typed.py','typed_admission.py','abi64.py')]+[R/'bind-machine-core-probe/src'/n for n in ('layout.py','typed32.py','x86_operands.py')]+[R/'bind-freestanding-i386-probe/src'/n for n in ('i386.py','x86_64.py')]+[VERIFY]
 return obj,{'schema':1,'target':'x86_64-direct-fixed-product','abi':'bind-amd64-private-fixed-product-v1',
    'ir_raw_sha256':rawsha(raw),'object_sha256':rawsha(obj),'producer_sources_sha256':{str(q.relative_to(R)):rawsha(q.read_bytes())for q in paths},
    'text_bytes':len(text),'relocations':len(c.reloc),'activation_layout':plans,
    'symbols':{f['id']:{'symbol':n,'ports':[p['id']for p in f['ports']],'types':[p['type']for p in f['ports']],'returns':f['returns'],'offset':at,'size':size}for f,(n,at,size)in zip(fs,entries)},'entry':fs[p['entry']]['id'],
    'scope':'private native product value ABI: internal by-value copies; external scalar entry; R15 bounded activation context; no user-visible pointers'}
def main():
 a=argparse.ArgumentParser();a.add_argument('target');a.add_argument('ir',type=Path);a.add_argument('object',type=Path);a.add_argument('manifest',type=Path);q=a.parse_args()
 try:
    need(not q.object.exists()and not q.manifest.exists(),'refuse overwrite')
    obj,m=build(q.ir.read_bytes(),q.target)
    with q.object.open('xb')as f:f.write(obj)
    with q.manifest.open('x')as f:f.write(canon(m)+'\n')
    print(canon({'ok':True,**m}))
 except (Reject,ValueError,TypeError,KeyError,IndexError,subprocess.TimeoutExpired)as e:print(canon({'ok':False,'code':'E_TARGET_FIXED_PRODUCT','message':str(e)}));raise SystemExit(1)
if __name__=='__main__':main()
