"""Direct AMD64 ET_REL borrowed read-only byte ABI. No generated C.
Original checked graph is sole authority; input descriptors are private ABI
carriers and never observable Bind pointer values.
"""
import argparse,pathlib,sys,json,hashlib,stat,os
OWN_PINS={'borrowed5_admission.py': '9532cf8bf39e1a4d45553a3b51da4414a94ca35d471b2cad0b34c2909754f990', 'borrowed5_source_admission.py': '2adfa8d034e5a1b30ecef9572bdeb995e6250fb2be4c7935f600c69cee922bae'}
V93_PIN="e237cf72d0530c4a516d47df864f263b4cfe12e075ccedf1dbf935afdbda9f1a"
# Isolated Python removes script-directory imports; admit only our exact
# local source dependencies before loading either one.
_HERE=pathlib.Path(__file__).resolve().parent
if not all(hashlib.sha256((_HERE/n).read_bytes()).hexdigest()==v for n,v in OWN_PINS.items()):
 raise RuntimeError("exact borrowed admission source differs")
sys.path.insert(0,str(_HERE))
from borrowed5_source_admission import prepare
from borrowed5_admission import admit,canon,sha,need,SPAN,MAX_LENGTH
def emit(root,cli,source,digest):
 here=pathlib.Path(__file__).resolve().parent
 need(all(sha((here/n).read_bytes())==v for n,v in OWN_PINS.items()),'exact borrowed admission source')
 prior=root/'bind-v93-freestanding-width-object/freestanding_emit.py'
 need(sha(prior.read_bytes())==V93_PIN,'exact prior native emitter')
 raw,proof=prepare(root,cli,source,digest)
 sys.path.insert(0,str(prior.parent))
 import freestanding_emit as old
 need(pathlib.Path(old.__file__).resolve()==prior.resolve(),'exact prior emitter path')
 old.configure(root)
 from freestanding_admission import typename,bitliteral,INT_BIN,CMPS
 from abi64 import incoming
 from direct_typed import Frame,Code,elf64,align,u32,STATUSES,sym
 from mixed_numeric import emit as old_numeric
 from x86_operands import X86,R,I,Mem
 Error=old.Error
 p,states,peak,frame=admit(root,raw);f=p['functions'][0]
 def numeric(c,ins,types,stk,prefix):
  op=ins['op'];n=len(types)
  # Existing signed/narrow operations remain using exact existing encoder.
  if op=='prim':
   k=ins['primitive']
   if k=='select' or k in ('and','or','not') or types[-1]!='u64':return old_numeric(c,ins,types,stk,prefix)
   need(k in ('eq','ne'),'unsupported legacy u64 primitive')
   ins={'op':'int_compare','operator':k};op='int_compare'
  if op not in ('const_int','int_binary','bit_binary','bit_unary','shift','int_compare','cast_int'):return False
  if op=='const_int':wide=bitliteral(ins['literal'])[0]=='u64'
  elif op=='cast_int':wide=True
  elif op=='bit_unary':wide=types[-1]=='u64'
  else:wide=types[-2]=='u64'
  if not wide:return old_numeric(c,ins,types,stk,prefix)
  x=X86(64);rax,rcx,rdx=R(0,64),R(1,64),R(2,64);eax,ecx,edx=R(0),R(1),R(2);al,cl=R(0,8),R(1,8);base=R(5,64)
  def out(*seq):
   for a in seq:need(not a.fixups,'unexpected external scalar fixup');c.out(a.data)
  def mem(k,bits=64):return Mem(bits,base,disp=stk(k))
  def load(k,r=rax):out(x.mov(r,mem(k,r.bits)))
  def store(k):out(x.mov(mem(k),rax))
  def fail(cc,label='overflow'):c.cond(cc,prefix+label)
  if op=='const_int':out(x.mov(rax,I(bitliteral(ins['literal'])[1],64)));store(n);return True
  if op=='cast_int':
   src,dst=types[-1],typename(ins['to']);load(n-1);checked=ins['mode']=='checked'
   if src==dst:pass
   elif src=='u32':out(x.mov(eax,eax)) # widening unsigned fits both signed and unsigned64
   elif dst=='u32':
    if checked:
     out(x.mov(ecx,eax),x.binary('cmp',rax,rcx));fail('85')
    out(x.mov(eax,eax))
   else:
    need({src,dst}=={'i64','u64'},'unsupported signedness cast')
    # Both directions checked require nonnegative/high-bit-clear; wrapping
    # preserves exactly the 64-bit carrier.
    if checked:out(x.binary('cmp',rax,I(0,64)));fail('88')
   store(n-1);return True
  if op=='bit_unary':load(n-1);out(x.unary('not',rax));store(n-1);return True
  k=n-2;name=ins['operator'];load(k)
  if op=='bit_binary':out(x.binary(name,rax,mem(n-1)))
  elif op=='shift':
   load(n-1,ecx);out(x.binary('cmp',ecx,I(63)));fail('87','bounds')
   need(name in ('shl','lshr'),'unsigned arithmetic shift forbidden')
   out(x.shift('shl'if name=='shl'else'shr',rax,cl,dynamic_count_checked=True))
  elif op=='int_compare':
   out(x.binary('cmp',rax,mem(n-1)),x.setcc(name if name in ('eq','ne')else'u'+name,al),x.extend(eax,al,False))
  elif op=='int_binary':
   checked=ins['overflow']=='checked'
   if name in ('add','sub'):
    out(x.binary(name,rax,mem(n-1)))
    if checked:fail('82') # carry/borrow, not signed OF
   elif name=='mul':
    if checked:
     out(x.accumulator_mul(mem(n-1),signed=False),x.binary('cmp',rdx,I(0,64)));fail('85')
    else:out(x.imul_low(rax,mem(n-1)))
   else:
    need(name in ('div','mod'),'unknown unsigned op')
    load(n-1,rcx);out(x.binary('cmp',rcx,I(0,64)));fail('84','divzero')
    out(x.mov(edx,I(0)),x.accumulator_div(rcx,signed=False,prechecked=True))
    if name=='mod':out(x.mov(rax,rdx))
  else:raise Error('E_TARGET_UNSUPPORTED','unhandled numeric op')
  store(k);return True

 class BorrowFrame(Frame):
  def enter(self):
   c=self.c;ports=proof['ports_by_stable_id'];x=X86(64)
   rax,rcx,rdx,rdi,rsi,r10,r11,rbp=[R(i,64)for i in (0,1,2,7,6,10,11,5)]
   eax=R(0);size=frame-16;carriers=sum(len(z['external_carriers'])for z in ports)
   def out(*seq):
    for a in seq:need(not a.fixups,'unexpected external ABI fixup');c.out(a.data)
   def cell(at,bits=64):return Mem(bits,rbp,disp=at)
   def bad(cond):c.cond(cond,self.trap('badarg'))
   c.out('55','4889e5','4881ec',u32(size))
   # Stage actual incoming registers BEFORE checking ranges or touching
   # caller storage. These are descriptor/scalar slots only, not input bytes.
   self.mem('4889bd',self.outp);self.mem('4889b5',self.fuelp)
   start=self.peak+3
   need(carriers==5,'explicit new five-carrier descriptor')
   for i in range(4):self.mem(self.regstore[i],self.stk(start+i))
   self.load(incoming(4));self.store(self.stk(start+4))
   for r in (rdi,rsi):out(x.binary('cmp',r,I(0,64)));bad('84')
   c.out('f7c707000000');bad('85');c.out('f7c603000000');bad('85')
   # End-exclusive address arithmetic overflow checked before overlap test.
   out(x.mov(r10,rdi),x.binary('add',r10,I(8,64)));bad('82')
   out(x.mov(r11,rsi),x.binary('add',r11,I(4,64)));bad('82')
   c0=self.prefix+'outfuel_disjoint'
   out(x.binary('cmp',rdi,r11));c.cond('83',c0)
   out(x.binary('cmp',rsi,r10));bad('82');c.label(c0)
   used=0;di=0
   for port in ports:
    slot=port['checked_slot'];t=port['type'];tag=self.prefix+'port'+str(slot)+':'
    self.load(self.stk(start+used))
    if t==SPAN:
     out(x.mov(rcx,cell(self.stk(start+used+1))))
     out(x.binary('cmp',rcx,I(MAX_LENGTH,64)));bad('87')
     # For empty views pointer is never dereferenced and NULL is accepted.
     out(x.binary('cmp',rcx,I(0,64)));c.cond('84',tag+'done')
     out(x.binary('cmp',rax,I(0,64)));bad('84')
     out(x.mov(rdx,rax),x.binary('add',rdx,rcx));bad('82')
     # Read/read overlap is intentionally allowed: only writable out/fuel
     # ranges must be disjoint from every nonempty input.
     for end,begin,sub in ((r10,rdi,'out'),(r11,rsi,'fuel')):
      out(x.binary('cmp',rax,end));c.cond('83',tag+sub)
      out(x.binary('cmp',begin,rdx));bad('82');c.label(tag+sub)
     c.label(tag+'done')
     # Contiguous private descriptor {byte_pointer,byte_length}. Not a copy.
     at=self.stk(start+carriers+2*di+1)
     out(x.mov(cell(at),rax),x.mov(cell(at+8),rcx),x.lea(rax,cell(at)))
     self.store(self.local(slot));used+=2;di+=1
    else:
     st=typename(t)
     if st in ('u32','bool'):
      c.out('4889c2','48c1ea20','4885d2');bad('85')
     if st=='bool':c.out('83f801');bad('87')
     self.store(self.local(slot));used+=1
  def emit(self,states):
   c=self.c;self.enter();x=X86(64);rax,rcx,rbp=R(0,64),R(1,64),R(5,64)
   def out(*seq):
    for a in seq:need(not a.fixups,'unexpected external memory fixup');c.out(a.data)
   for ins in self.f['code']:
    pc=ins['pc']
    if pc not in states:continue
    types,_=states[pc];n=len(types);op=ins['op'];a=ins['a']
    c.label(self.label(pc));self.tick()
    if op=='const':self.imm(int(ins['literal']));self.store(self.stk(n))
    elif op=='prim'and ins['primitive']=='len':
     self.load(self.stk(n-1));out(x.mov(rax,Mem(64,rax,disp=8)));self.store(self.stk(n-1))
    elif op=='prim'and ins['primitive']=='get':
     self.load(self.stk(n-2));out(x.mov(rcx,Mem(64,rbp,disp=self.stk(n-1))))
     out(x.binary('cmp',rcx,I(0,64)));c.cond('88',self.trap('bounds'))
     out(x.binary('cmp',rcx,Mem(64,rax,disp=8)));c.cond('83',self.trap('bounds'))
     # Exact caller address byte read. No copy, no hidden lookup table.
     out(x.mov(rax,Mem(64,rax)),x.extend(R(0),Mem(8,rax,index=rcx),False));self.store(self.stk(n-2))
    elif op=='cast_int'and types[-1]=='byte8':
     # get emitted zero-extended 8 bits. It fits all admitted scalar types;
     # existing checked/wrap casts have identical result and still tick.
     need(typename(ins['to'])in ('u32','u64','i64'),'verified byte widening')
    elif op=='prim'and ins['primitive']in ('and','or','not'):
     k=ins['primitive']
     if k=='not':self.load(self.stk(n-1));c.out('83f001');self.store(self.stk(n-1))
     else:self.load(self.stk(n-2));self.mem('2385'if k=='and'else'0b85',self.stk(n-1));self.store(self.stk(n-2))
    elif numeric(c,ins,types,self.stk,self.prefix):pass
    elif op=='load':self.load(self.local(a));self.store(self.stk(n))
    elif op=='bind':self.load(self.stk(n-1));self.store(self.local(a))
    elif op in ('pop','unbind'):pass
    elif op=='dup':self.load(self.stk(n-1));self.store(self.stk(n))
    elif op=='jump':c.jmp(self.label(a))
    elif op=='jump_false':self.load(self.stk(n-1));c.out('85c0');c.cond('84',self.label(a))
    elif op=='end':self.end(n)
    else:raise Error('E_TARGET_UNSUPPORTED','unsupported borrowed instruction '+op)
   for k,status in STATUSES.items():c.label(self.trap(k));c.out('b8',u32(status),'c9c3')
 c=Code();BorrowFrame(c,'x86_64',f,peak).emit(states);name=sym(f['id'])
 entries=[(name,0,len(c.b))];text=c.finish();need(not c.reloc,'single root, no external calls')
 obj=elf64(text,entries,c.reloc);audit=old.audit_elf(obj,entries,c.reloc)
 need(sha(prior.read_bytes())==V93_PIN and all(sha((here/n).read_bytes())==v for n,v in OWN_PINS.items()),'exact component changed')
 proof.update({'schema':'bind-amd64-borrowed-byte-span5-object-v1','actual_object_sha256':sha(obj),'native_artifact_created':True,'symbol':name,'elf_audit':audit,'static_internal_stack_bytes':frame,'code_bytes':len(text),'caller_abi':'uint32_t status(uint64_t* out,uint32_t* fuel,...ports in stable order); span=(const uint8_t*,uint64_t); valid readable unchanged for call; alias allowed between inputs only','original_machine_dependencies':old.PINS,'original_scalar_emitter_sha256':V93_PIN,'own_component_sha256':OWN_PINS,'no_library_or_runtime':True,'zero_copy_input':True,'physical_input_carriers':5,'incoming_stack_carriers':1,'carrier_stack_offset_from_rbp':incoming(4),'original_four_carrier_abi_unchanged':True})
 return obj,proof
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('kit','cli','source','output','manifest'):p.add_argument('--'+n,type=pathlib.Path,required=True)
 p.add_argument('--expect-source-sha',required=True);a=p.parse_args()
 try:
  root=a.kit.resolve();need(a.output.absolute()!=a.manifest.absolute() and all(q.absolute().parent.resolve()==q.absolute().parent and q.absolute().parent.is_dir() and not os.path.lexists(q)and not q.resolve().is_relative_to(root)for q in (a.output,a.manifest)),'new independent object/manifest outputs')
  obj,proof=emit(root,a.cli,a.source,a.expect_source_sha)
  import freestanding_emit as old
  old.publish(a,obj,proof);print(canon(proof).decode())
 except Exception as e:print(canon({'ok':False,'error':str(e),'native_artifact_created':False}).decode());raise SystemExit(1)
if __name__=='__main__':main()
