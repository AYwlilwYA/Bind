"""Direct machine object for the verified closed AMD64 schema5 scalar subset.
No C/asm generation, runtime, OS calls, or interpretation fallback.
The caller supplies valid aligned disjoint writable out/fuel cells.
"""
import argparse,hashlib,json,os,pathlib,stat,struct,subprocess,sys,tempfile
H=pathlib.Path(__file__).resolve().parent
CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
ADMISSION='31027413f3ea31142895457eddd780c9546bf49eba75794d63a7da7bf6c6500d'
PINS={
 'bind-native-scalar-next/src/direct_typed.py':'63236e0aabc3b3eee78b541b00a8744dd4ca941be7b64b7524567a96be000581',
 'bind-native-scalar-next/src/typed_admission.py':'3115520015d2a3645f603b60ebb25515cb535f3cf34dd1fb7e56e0cf8d8f67bb',
 'bind-native-scalar-next/src/abi64.py':'fffb9c49c142ecba5aa7650dc68ea01f7fd50b3931f66d9385673527aa3a9d3a',
 'bind-native-mixed-next/src/mixed_numeric.py':'2dcd4a0f0f0fd932dfc39a6d63100c157950aacfcf8cb25e2e28fc189007afa2',
 'bind-native-mixed-next/src/mixed_admission.py':'79cdfaad72f00de888b1988261c5e07437b34d3b2c6058a84f8cd70c8558c41b',
 'bind-machine-core-probe/src/typed32.py':'e3d8ec6bb8be68d019ad63a8c61dd63402fe4e6b70059b6bed120a97f03e078d',
 'bind-machine-core-probe/src/x86_operands.py':'cc96121bc70eb8f06240171fa992c355c42fa83c7321d79043ac7fb8e630df65',
 'bind-freestanding-i386-probe/src/i386.py':'ffcccc3fc779c729c2b44d8ceef1d0eb38bed7f0937ad5858883b92a2ac0fd36',
 'bind-freestanding-i386-probe/src/x86_64.py':'6af03c903554228d817ad7d3786aef247036f3a6e537dc4b852b426d8283f2ec',
}
class Error(ValueError):
 def __init__(self,code,msg):super().__init__(msg);self.code=code
def need(ok,msg,code='E_TARGET_UNSUPPORTED'):
 if not ok:raise Error(code,msg)
def h(b):return hashlib.sha256(b).hexdigest()
def fh(p):return h(pathlib.Path(p).read_bytes())
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def configure(root):
 need(fh(H/'freestanding_admission.py')==ADMISSION,'exact scalar subset verifier changed','E_ENGINE')
 need(all(fh(root/p)==v for p,v in PINS.items()),'exact original direct code components changed','E_ENGINE')
 core=root/'bind-v37-flow-fix/bind-core-flow-fix'
 need(fh(core)==CORE,'exact independent checked core changed','E_ENGINE')
 # Only exact already verified modules from actual kit. No environment modules.
 for p in ('bind-native-scalar-next/src','bind-native-mixed-next/src','bind-machine-core-probe/src','bind-freestanding-i386-probe/src'):
  sys.path.insert(0,str(root/p))
 sys.path.insert(0,str(H))
 return core
def emit_object(root,raw,digest):
 core=configure(root)
 from freestanding_admission import decode_checked_ir,typename,bitliteral,INT_BIN,CMPS
 from direct_typed import Frame,Code,elf64,align,u32,STATUSES,sym
 from abi64 import MAX_PORTS,incoming
 from mixed_numeric import emit as old_numeric
 from x86_operands import X86,R,I,Mem
 need(h(raw)==digest,'exact checked IR raw hash required','E_PIN')
 p,(states,peaks,bound)=decode_checked_ir(raw,'amd64')
 need(canon(p)==raw,'canonical checked IR bytes required','E_PIN')
 # Independent existing checker verifies the exact same original schema5 wire,
 # without any schema4 lowering, type erasure or source rewrite.
 with tempfile.TemporaryDirectory(prefix='bind-freestanding-ir-')as td:
  f=pathlib.Path(td)/'ir.json';f.write_bytes(raw)
  z=subprocess.run([core,'check-ir',f,'--expect-ir-sha',digest],capture_output=True,timeout=60)
  try:ircheck=json.loads(z.stdout)
  except ValueError:raise Error('E_IR','actual independent checker gave no valid receipt')
  need(z.returncode==0 and ircheck.get('ok')and ircheck.get('independent_transport_verified')is True and ircheck.get('checked_ir_sha256')==ircheck.get('checked_ir_raw_sha256')==digest,'actual independent core refused exact wire','E_IR')
 def numeric(c,ins,types,stk,prefix):
  op=ins['op'];n=len(types)
  # Byte operations are lowered with zero-extended carriers and explicit
  # width guards, not by interpreting an instruction or calling a kernel.
  # Existing signed/wide operations remain the exact original encoder.
  if op=='prim' and ins['primitive'] in ('eq','ne') and types[-1]=='u8':
   ins={'op':'int_compare','operator':ins['primitive']};op='int_compare'
  isbyte=(op=='const_int' and bitliteral(ins['literal'])[0]=='u8' or
          op=='cast_int' and 'u8' in (types[-1],typename(ins['to'])) or
          op=='bit_unary' and types[-1]=='u8' or
          op in ('int_binary','int_compare','bit_binary','shift') and types[-2]=='u8')
  if isbyte:
   x=X86(64);rax,rcx=R(0,64),R(1,64);eax,ecx,edx=R(0),R(1),R(2);al,cl=R(0,8),R(1,8);base=R(5,64)
   def out(*seq):
    for a in seq:need(not a.fixups,'unexpected scalar byte fixup');c.out(a.data)
   def mem(k,bits=64):return Mem(bits,base,disp=stk(k))
   def load(k,r=eax):out(x.mov(r,mem(k,r.bits)))
   def store(k):out(x.mov(mem(k),rax))
   def fail(cc,label='overflow'):c.cond(cc,prefix+label)
   def mask():out(x.binary('and',eax,I(255)))
   if op=='const_int':
    out(x.mov(eax,I(bitliteral(ins['literal'])[1])));store(n);return True
   if op=='cast_int':
    src,dst=types[-1],typename(ins['to']);load(n-1,rax)
    if dst=='u8':
     if ins['mode']=='checked':
      # Mathematical negative i64/i32 appears >255 in unsigned carrier order.
      # u64/u32/u8 carriers are also exact under the independent CFG proof.
      out(x.binary('cmp',rax,I(255,64)));fail('87')
     mask()
    else:
     need(src=='u8' and dst in ('i32','u32','u64','i64'),'unsupported byte cast')
     # All mathematical u8 values fit; the full carrier is already canonical.
    store(n-1);return True
   if op=='bit_unary':
    load(n-1);out(x.unary('not',eax));mask();store(n-1);return True
   k=n-2;name=ins['operator'];load(k)
   if op=='bit_binary':out(x.binary(name,eax,mem(n-1,32)))
   elif op=='shift':
    need(name in ('shl','lshr'),'unsigned arithmetic shift forbidden')
    load(n-1,ecx);out(x.binary('cmp',ecx,I(7)));fail('87','bounds')
    out(x.shift('shl'if name=='shl'else'shr',eax,cl,dynamic_count_checked=True));mask()
   elif op=='int_compare':
    out(x.binary('cmp',eax,mem(n-1,32)),x.setcc(name if name in ('eq','ne')else'u'+name,al),x.extend(eax,al,False))
   elif op=='int_binary':
    checked=ins['overflow']=='checked'
    if name in ('add','sub','mul'):
     if name=='mul':out(x.imul_low(eax,mem(n-1,32)))
     else:out(x.binary(name,eax,mem(n-1,32)))
     # unsigned subtraction underflow has huge low32; additions and products
     # stay within low32 for canonical byte inputs (510/65025).
     if checked:out(x.binary('cmp',eax,I(255)));fail('87')
     mask()
    else:
     need(name in ('div','mod'),'unknown byte integer operator')
     load(n-1,ecx);out(x.binary('cmp',ecx,I(0)));fail('84','divzero')
     out(x.mov(edx,I(0)),x.accumulator_div(ecx,signed=False,prechecked=True))
     if name=='mod':out(x.mov(eax,edx))
   else:raise Error('E_TARGET_UNSUPPORTED','unhandled byte numeric operation')
   store(k);return True
  # i32 is a canonical *zero-high32* bit carrier; sign extension is
  # used only to interpret a mathematical signed operand. The original
  # typed32 numeric emitter already handles all non-cast i32 operations.
  if op=='cast_int' and 'i32' in (types[-1],typename(ins['to'])):
   src,dst=types[-1],typename(ins['to']);checked=ins['mode']=='checked'
   x=X86(64);rax,rcx=R(0,64),R(1,64);eax=R(0);base=R(5,64)
   def out(*seq):
    for a in seq:need(not a.fixups,'unexpected signed32 cast fixup');c.out(a.data)
   out(x.mov(rax,Mem(64,base,disp=stk(n-1))))
   if src=='i32':
    if dst in ('i64','u64'):
     out(x.extend(rax,eax,True))
     if checked and dst=='u64':
      out(x.binary('cmp',rax,I(0,64)));c.cond('88',prefix+'overflow')
    elif dst=='u32':
     if checked:
      out(x.binary('cmp',eax,I(0)));c.cond('88',prefix+'overflow')
     out(x.mov(eax,eax))
    else:need(dst=='i32','unsupported signed32 cast target')
   else:
    need(dst=='i32' and src in ('u32','u64','i64'),'unsupported signed32 cast source')
    if checked:
     if src=='i64':
      out(x.extend(rcx,eax,True),x.binary('cmp',rax,rcx));c.cond('85',prefix+'overflow')
     else:
      out(x.binary('cmp',rax,I(0x7fffffff,64)));c.cond('87',prefix+'overflow')
    out(x.mov(eax,eax)) # canonical low32 bits even if sign bit set
   out(x.mov(Mem(64,base,disp=stk(n-1)),rax));return True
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
 fold_proof={}
 class DirectFrame(Frame):
  def enter(self):
   c=self.c;size=align(8*(self.n+self.peak+3),16)
   c.out('55','4889e5','4881ec',u32(size))
   # Null, alignment and overlap checked before any deref/output. The caller
   # must ensure validity, writability and nonconcurrent access of both cells.
   for code in ('4885ff','4885f6'):
    c.out(code);c.cond('84',self.trap('badarg'))
   c.out('f7c707000000');c.cond('85',self.trap('badarg'))
   c.out('f7c603000000');c.cond('85',self.trap('badarg'))
   c.out('4839f7');c.cond('84',self.trap('badarg'))
   c.out('488d4704','4839f0');c.cond('84',self.trap('badarg'))
   self.mem('4889bd',self.outp);self.mem('4889b5',self.fuelp)
   for i,p in enumerate(self.f['ports']):
    if i<4:self.mem(self.regstore[i],self.local(i));self.load(self.local(i))
    else:self.load(incoming(i));self.store(self.local(i))
    t=typename(p['type'])
    if t=='u8':
     c.out('483dff000000');c.cond('87',self.trap('badarg'))
    if t in ('i32','u32','bool'):
     c.out('4889c2','48c1ea20','4885d2');c.cond('85',self.trap('badarg'))
    if t=='bool':c.out('83f801');c.cond('87',self.trap('badarg'))
  def emit(self,states):
   c=self.c;self.enter()
   # O1 isolated research: retain every original PC/tick/IR byte. Only
   # adjacent literal producers on wholly straight-line checked functions.
   code=self.f['code']; folds={}
   if all(i['op'] not in ('jump','jump_false','call') for i in code):
    for j in range(2,len(code)):
     i,u,v=code[j],code[j-2],code[j-1]
     if i['op']=='int_binary' and i['operator'] in ('add','sub','mul') and i['overflow']=='wrap' and u['op']==v['op']=='const_int' and all(k in states for k in (j-2,j-1,j)) and states[j][0][-2:]==('u8','u8'):
      tu,x=bitliteral(u['literal']);tv,y=bitliteral(v['literal'])
      if tu==tv=='u8':folds[j]={'add':x+y,'sub':x-y,'mul':x*y}[i['operator']]&255
   if folds:fold_proof[self.f['id']]=[{'pc':j,'path':code[j]['path'],'source_pcs':[j-2,j-1],'operator':code[j]['operator'],'value_bits':f'{v:02x}'} for j,v in sorted(folds.items())]
   for ins in code:
    pc=ins['pc']
    if pc not in states:continue
    types,_=states[pc];n=len(types);op=ins['op'];a=ins['a']
    c.label(self.label(pc));self.tick()
    if op=='const':self.imm(int(ins['literal']));self.store(self.stk(n))
    elif op=='prim' and ins['primitive'] in ('and','or','not'):
     k=ins['primitive']
     if k=='not':self.load(self.stk(n-1));c.out('83f001');self.store(self.stk(n-1))
     else:self.load(self.stk(n-2));self.mem('2385'if k=='and'else'0b85',self.stk(n-1));self.store(self.stk(n-2))
    elif pc in folds:c.out('b8',u32(folds[pc]));self.store(self.stk(n-2))
    elif numeric(c,ins,types,self.stk,self.prefix):pass
    elif op=='load':self.load(self.local(a));self.store(self.stk(n))
    elif op=='bind':self.load(self.stk(n-1));self.store(self.local(a))
    elif op in ('pop','unbind'):pass
    elif op=='dup':self.load(self.stk(n-1));self.store(self.stk(n))
    elif op=='jump':c.jmp(self.label(a))
    elif op=='jump_false':self.load(self.stk(n-1));c.out('85c0');c.cond('84',self.label(a))
    elif op=='call':self.call(ins,n)
    elif op=='end':self.end(n)
    else:raise Error('E_TARGET_UNSUPPORTED','unsupported scalar instruction '+op)
   for k,status in STATUSES.items():c.label(self.trap(k));c.out('b8',u32(status),'c9c3')
   c.label(self.trap('propagate'));c.out('c9c3')
 fs=p['functions'];c=Code();entries=[]
 for f,st,peak in zip(fs,states,peaks):
  while len(c.b)%16:c.out('90')
  start=len(c.b);DirectFrame(c,'x86_64',f,peak).emit(st);entries.append((sym(f['id']),start,len(c.b)-start))
 need(len(set(x[0]for x in entries))==len(entries),'truncated symbol identity collision')
 text=c.finish();obj=elf64(text,entries,c.reloc)
 audit=audit_elf(obj,entries,c.reloc)
 need(fh(core)==CORE and all(fh(root/p)==v for p,v in PINS.items()),'compiler dependencies changed during build','E_ENGINE')
 receipt={'schema':'bind-freestanding-amd64-scalar-object-v2','abi':'SysV AMD64 integer carriers; uint32_t status(uint64_t* out,uint32_t* fuel,uint64_t...); port order as manifest; valid aligned nonoverlapping writable cells; no exceptions, runtime, libc, syscalls or red-zone','status_codes':{'ok':0,**STATUSES},'ir_raw_sha256':digest,'checked_ir_sha256':digest,'core_sha256':CORE,'independent_check':ircheck,'component_sha256':PINS,'freestanding_source_sha256':{n:fh(H/n)for n in ('freestanding_emit.py','freestanding_admission.py')},'object_sha256':h(obj),'static_max_internal_stack_bytes':bound,'text_bytes':len(text),'functions':len(fs),'instructions':sum(len(f['code'])for f in fs),'symbols':{f['id']:{'symbol':name,'ports':[p['id']for p in f['ports']],'types':[p['type']for p in f['ports']],'returns':f['returns'],'offset':at,'size':size}for f,(name,at,size)in zip(fs,entries)},'entry':fs[p['entry']]['id'],'audit':audit}
 receipt['optimization']={'scope':'private O1 u8 wrap constant ALU only, original IR/tick/PC unchanged','folds':fold_proof}
 return obj,receipt

def audit_elf(b,entries,relocs):
 # Independent structural check of output object. Only text, PC-relative
 # internal function relocs, symbols/strings, and no-execute-stack note.
 need(b[:6]==b'\x7fELF\x02\x01'and struct.unpack_from('<HH',b,16)==(1,62),'ELF64 AMD64 ET_REL required','E_LINK')
 shoff,=struct.unpack_from('<Q',b,40);esz,n,shidx=struct.unpack_from('<HHH',b,58)
 need(esz==64 and n==7 and shidx==5 and shoff+n*esz==len(b),'exact bounded ELF section table','E_LINK')
 sh=[struct.unpack_from('<IIQQQQIIQQ',b,shoff+i*esz)for i in range(n)]
 def data(i):
  x=sh[i];need(x[4]+x[5]<=shoff,'section out of bounds','E_LINK');return b[x[4]:x[4]+x[5]]
 names=data(5);name=lambda i:names[sh[i][0]:].split(b'\0',1)[0]
 need([name(i)for i in range(n)]==[b'',b'.text',b'.rela.text',b'.symtab',b'.strtab',b'.shstrtab',b'.note.GNU-stack'],'unexpected ELF sections','E_LINK')
 need(sh[1][1:3]==(1,6)and sh[6][1:3]==(1,0) and data(6)==b'','text executable only; no executable stack','E_LINK')
 symtab=data(3);strings=data(4);text=data(1);rel=data(2);need(len(symtab)==24*(1+len(entries))and symtab[:24]==bytes(24),'symbol table exact','E_LINK')
 for j,(name0,at,size) in enumerate(entries,1):
  off,info,other,idx,value,length=struct.unpack_from('<IBBHQQ',symtab,24*j)
  need(idx==1 and info==0x12 and other==0 and strings[off:].split(b'\0',1)[0]==name0.encode()and value==at and length==size and at+size<=len(text),'defined function symbol exact','E_LINK')
 need(len(rel)==24*len(relocs),'relocation count','E_LINK')
 for j,(off,idx) in enumerate(relocs):
  ro,info,addend=struct.unpack_from('<QQq',rel,24*j)
  need(ro==off and info==((idx+1)<<32)|2 and addend==-4 and 0<off<=len(text)-4 and text[off-1]==0xe8 and text[off:off+4]==bytes(4) and 0<=idx<len(entries),'only internal PC32 call relocation','E_LINK')
 return {'elf':'AMD64 ET_REL','undefined_symbols':0,'internal_pc32_call_relocations':len(relocs),'executable_stack':False,'sections':7,'all_function_symbols_defined':True}

def publish(a,o,m):
 # Exclusive per-file publication; rollback only exact newly owned inode.
 out=a.output.absolute();receipt=a.manifest.absolute();tmp=[];linked=[]
 try:
  for dest,data in ((out,o),(receipt,canon(m)+b'\n')):
   fd,p=tempfile.mkstemp(prefix='.bind-freestanding-',dir=dest.parent);p=pathlib.Path(p);tmp.append(p)
   with os.fdopen(fd,'wb')as f:f.write(data);f.flush();os.fsync(f.fileno())
   os.link(p,dest);st=p.stat();linked.append((dest,st.st_dev,st.st_ino))
 except BaseException:
  for q,dev,ino in reversed(linked):
   try:
    st=q.lstat()
    if (st.st_dev,st.st_ino)==(dev,ino):q.unlink()
   except FileNotFoundError:pass
  raise
 finally:
  for q in tmp:q.unlink(missing_ok=True)
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for arg in ('kit','ir','output','manifest'):p.add_argument('--'+arg,type=pathlib.Path,required=True)
 p.add_argument('--expect-ir-sha',required=True);a=p.parse_args()
 try:
  root=a.kit.resolve();paths=[a.output.absolute(),a.manifest.absolute()]
  need(paths[0]!=paths[1] and all(q.parent.is_dir()and q.parent.resolve()==q.parent and not q.resolve().is_relative_to(root)and not os.path.lexists(q)for q in paths),'new distinct output paths outside kit','E_OUTPUT')
  need(a.ir.is_file() and not a.ir.is_symlink() and a.ir.stat().st_size<=4*1024**2,'bounded regular IR input','E_INPUT')
  raw=a.ir.read_bytes();o,m=emit_object(root,raw,a.expect_ir_sha);need(fh(a.ir)==a.expect_ir_sha,'original input changed','E_PIN');publish(a,o,m);print(canon({'ok':True,**m}).decode())
 except Exception as e:print(canon({'ok':False,'code':getattr(e,'code','E_TARGET_UNSUPPORTED'),'error':str(e)}).decode());raise SystemExit(1)
if __name__=='__main__':main()
