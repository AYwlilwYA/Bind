"""Detached research emitter for one exactly checked, pure scalar LLVM IR.
No official install or target-runtime admission is provided."""
import ctypes as C,pathlib as p,hashlib,json,re,struct,sys
H=lambda b:hashlib.sha256(b).hexdigest()
root=p.Path(__file__).resolve().parent
lib=p.Path('/usr/lib/x86_64-linux-gnu/libLLVM.so.19.1'); pin='3523f50f635d2a1ea47518a392451f2854b92823ceaf1345fb806099dd1a3b8a'
assert hashlib.file_digest(lib.open('rb'),'sha256').hexdigest()==pin
raw=(root/'input.ll').read_bytes(); assert H(raw)=='13792794087677c6245031f98b3b7397e296e3a284796382f1c8fddfa7fc4e41'
assert raw.startswith(b'target triple = "x86_64-unknown-linux-gnu"\n') and not re.search(rb'\b(?:asm|x86_intrcc|x86_intrin|x86_fp80|llvm\.x86|llvm\.aarch64)\b',raw)
L=C.CDLL(str(lib));P=C.c_void_p;I=C.c_int;U=C.c_uint;S=C.c_char_p;Z=C.c_size_t;R=C.POINTER(P)
def f(n,r,*a):
 v=getattr(L,n);v.restype=r;v.argtypes=a;return v
for arch in ('X86','AArch64'):
 for tail in ('TargetInfo','Target','TargetMC','AsmPrinter','Disassembler'):
  f('LLVMInitialize'+arch+tail,None)()
v=[U()for i in range(3)];f('LLVMGetVersion',None,*([C.POINTER(U)]*3))(*[C.byref(a)for a in v]);assert [x.value for x in v]==[19,1,7]
assert len(sys.argv)==2 and sys.argv[1] in ('O0','O2')
level=sys.argv[1]; codegen={'O0':0,'O2':2}[level]
targets={'windows-x64':('x86_64-w64-windows-gnu','x86-64',1,'coff',0x8664)}
out=root/('objects-'+level);out.mkdir()

def verify(m):
 err=P();rc=f('LLVMVerifyModule',I,P,I,R)(m,2,C.byref(err));assert rc==0,C.string_at(err) if err else None
 if err:f('LLVMDisposeMessage',None,P)(err)
def section_text(data,fmt,machine):
 if fmt=='elf':
  assert data[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<HH',data,16)==(1,machine)
  off=struct.unpack_from('<Q',data,40)[0];size,n,idx=struct.unpack_from('<HHH',data,58);assert size==64 and 0<idx<n and off+n*size==len(data)
  rows=[struct.unpack_from('<IIQQQQIIQQ',data,off+i*size)for i in range(n)]
  def part(x):assert x[4]+x[5]<=off;return data[x[4]:x[4]+x[5]]
  names=part(rows[idx]); ss=[(names[x[0]:names.index(b'\0',x[0])],x)for x in rows]
  q=[x for k,x in ss if k==b'.text'];assert len(q)==1 and q[0][2]&4 and q[0][5]>0
  return part(q[0])
 assert struct.unpack_from('<H',data,0)[0]==machine
 _,n,_,symoff,syms,opt,flags=struct.unpack_from('<HHIIIHH',data);assert opt==0 and n>0 and symoff+18*syms<=len(data)
 rows=[struct.unpack_from('<8sIIIIIIHHI',data,20+i*40)for i in range(n)]
 q=[x for x in rows if x[0].rstrip(b'\0')==b'.text'];assert len(q)==1 and q[0][9]&0x20000000 and 0<q[0][3] and q[0][3]+q[0][4]<=len(data)
 return data[q[0][4]:q[0][4]+q[0][3]]
results=[]
for name,(triple,cpu,reloc,fmt,machine) in targets.items():
 t=triple.encode();target=P();err=P();assert f('LLVMGetTargetFromTriple',I,S,R,R)(t,C.byref(target),C.byref(err))==0
 ctx=f('LLVMContextCreate',P)();mem=f('LLVMCreateMemoryBufferWithMemoryRangeCopy',P,S,Z,S)(raw,len(raw),b'actual-checked-lowering');mod=P();err=P()
 assert f('LLVMParseIRInContext',I,P,P,R,R)(ctx,mem,C.byref(mod),C.byref(err))==0
 tm=f('LLVMCreateTargetMachine',P,P,S,S,S,I,I,I)(target,t,cpu.encode(),b'',codegen,reloc,0);assert tm
 dl=f('LLVMCreateTargetDataLayout',P,P)(tm);dltext=f('LLVMCopyStringRepOfTargetData',P,P)(dl);layout=C.string_at(dltext);f('LLVMDisposeMessage',None,P)(dltext)
 f('LLVMSetTarget',None,P,S)(mod,t);f('LLVMSetDataLayout',None,P,S)(mod,layout)
 assert f('LLVMPointerSize',U,P)(dl)==8 and f('LLVMByteOrder',I,P)(dl)==1
 i64=f('LLVMInt64TypeInContext',P,P)(ctx);i32=f('LLVMInt32TypeInContext',P,P)(ctx)
 assert f('LLVMABIAlignmentOfType',U,P,P)(dl,i64)==8 and f('LLVMABIAlignmentOfType',U,P,P)(dl,i32)==4
 def irtext():
  msg=f('LLVMPrintModuleToString',P,P)(mod);v=C.string_at(msg);f('LLVMDisposeMessage',None,P)(msg);return v
 before=irtext()
 # LLVM 19 LangRef uwtable(async) and public C API. The documented
 # UWTableKind::Async value is 2; function attribute index is ~0U.
 kind=f('LLVMGetEnumAttributeKindForName',U,S,Z)(b'uwtable',7);assert kind
 index=0xffffffff
 declarations=[]
 def funcs():
  v=f('LLVMGetFirstFunction',P,P)(mod)
  while v:
   n=Z();ptr=f('LLVMGetValueName2',P,P,C.POINTER(Z))(v,C.byref(n));name=C.string_at(ptr,n.value).decode()
   if f('LLVMCountBasicBlocks',U,P)(v)>0:yield v,name
   else:
    assert name.startswith('llvm.')
    declarations.append(name)
   v=f('LLVMGetNextFunction',P,P)(v)
 names=[]
 for val,fnname in funcs():
  names.append(fnname)
  assert not f('LLVMGetEnumAttributeAtIndex',P,P,U,U)(val,index,kind)
  attr=f('LLVMCreateEnumAttribute',P,P,U,C.c_uint64)(ctx,kind,2)
  f('LLVMAddAttributeAtIndex',None,P,U,P)(val,index,attr)
  assert f('LLVMGetEnumAttributeValue',C.c_uint64,P)(f('LLVMGetEnumAttributeAtIndex',P,P,U,U)(val,index,kind))==2
 assert names==['bind_7d0967f21b79ed6a0190544f','closed_0','closed_1','closed_2']
 after=irtext()
 # The only preoptimization IR semantic annotation added is this function
 # attribute; compare exact LLVM-normalized instructions and declarations.
 stripped=re.sub(rb' #0(?= \{)',b'',after)
 stripped=re.sub(rb'(?m)^attributes #0 = \{ uwtable \}\n',b'',stripped)
 (out/'pre-attribute.ll').write_bytes(before);(out/'post-attribute.ll').write_bytes(after)
 stripped=re.sub(rb'(?m)^; Function Attrs: uwtable\n',b'',stripped)
 assert stripped.rstrip()==before.rstrip(),(before[-200:],after[-200:])
 verify(mod);opts=f('LLVMCreatePassBuilderOptions',P)();f('LLVMPassBuilderOptionsSetVerifyEach',None,P,I)(opts,1)
 e=f('LLVMRunPasses',P,P,S,P,P)(mod,('default<'+level+'>').encode(),tm,opts);assert not e
 verify(mod);survivors=[]
 for val,fnname in funcs():
  attr=f('LLVMGetEnumAttributeAtIndex',P,P,U,U)(val,index,kind)
  assert attr and f('LLVMGetEnumAttributeValue',C.c_uint64,P)(attr)==2
  survivors.append(fnname)
 msg=f('LLVMPrintModuleToString',P,P)(mod);opt=C.string_at(msg);f('LLVMDisposeMessage',None,P)(msg)
 (out/(name+'.ll')).write_bytes(opt)
 def emit(kind):
  buf=P();err=P();assert f('LLVMTargetMachineEmitToMemoryBuffer',I,P,P,I,R,R)(tm,mod,kind,C.byref(err),C.byref(buf))==0,C.string_at(err) if err else None
  data=C.string_at(f('LLVMGetBufferStart',P,P)(buf),f('LLVMGetBufferSize',Z,P)(buf));f('LLVMDisposeMemoryBuffer',None,P)(buf);assert 0<len(data)<1<<20;return data
 obj=emit(1);asm=emit(0);text=section_text(obj,fmt,machine)
 (out/(name+('.obj'if fmt=='coff'else'.o'))).write_bytes(obj);(out/(name+'.s')).write_bytes(asm)
 dis=f('LLVMCreateDisasm',P,S,P,I,P,P)(t,None,0,None,None);assert dis
 disasm=[];pos=0;arr=(C.c_ubyte*len(text)).from_buffer_copy(text);buffer=C.create_string_buffer(1024)
 while pos<len(text):
  n=f('LLVMDisasmInstruction',Z,P,P,C.c_uint64,C.c_uint64,S,Z)(dis,C.cast(C.byref(arr,pos),P),len(text)-pos,pos,buffer,len(buffer))
  assert 0<n<=len(text)-pos,(name,pos,text[pos:pos+16].hex())
  disasm.append({'offset':pos,'length':n,'instruction':buffer.value.decode()});pos+=n
 f('LLVMDisasmDispose',None,P)(dis)
 (out/(name+'.dis.json')).write_text(json.dumps(disasm,indent=2)+'\n')
 results.append(dict(name=name,triple=triple,cpu=cpu,layout=layout.decode(),machine=machine,format=fmt,pointer_bytes=8,i64_alignment=8,i32_alignment=4,relocation_mode=reloc,object_sha256=H(obj),object_bytes=len(obj),text_sha256=H(text),text_bytes=len(text),decoded_instructions=len(disasm),optimized_ir_sha256=H(opt),actual_target_emit=True,verify_before_after=True,uwtable_async_applied=names,uwtable_async_survivors=survivors,level=level,only_function_attribute_changed_pre_optimization=True,optimizer_intrinsic_declarations=declarations))
 for n,x in [('LLVMDisposePassBuilderOptions',opts),('LLVMDisposeTargetData',dl),('LLVMDisposeTargetMachine',tm),('LLVMDisposeModule',mod),('LLVMContextDispose',ctx)]:f(n,None,P)(x)
assert hashlib.file_digest(lib.open('rb'),'sha256').hexdigest()==pin
(out/'SUMMARY.json').write_text(json.dumps(dict(llvm=[19,1,7],library_sha256=pin,input_sha256=H(raw),results=results,official_target_admission=False,cross_target_execution=False),indent=2)+'\n')
print(json.dumps(results,indent=2))
