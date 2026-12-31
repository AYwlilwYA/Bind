"""Use the installed LLVM 19 shared library C ABI, no new installation."""
import ctypes as C,pathlib,hashlib,sys,json
libpath=pathlib.Path('/usr/lib/x86_64-linux-gnu/libLLVM.so.19.1');expected='3523f50f635d2a1ea47518a392451f2854b92823ceaf1345fb806099dd1a3b8a';assert hashlib.file_digest(libpath.open('rb'),'sha256').hexdigest()==expected
L=C.CDLL(str(libpath));P=C.c_void_p;I=C.c_int;U=C.c_uint;S=C.c_char_p;Z=C.c_size_t;R=C.POINTER(P)
def fn(n,r,*a):f=getattr(L,n);f.restype=r;f.argtypes=a;return f
for n in ('LLVMInitializeX86TargetInfo','LLVMInitializeX86Target','LLVMInitializeX86TargetMC','LLVMInitializeX86AsmPrinter'):fn(n,None)()
v=[U() for _ in range(3)];fn('LLVMGetVersion',None,*([C.POINTER(U)]*3))(*[C.byref(x)for x in v]);version=[x.value for x in v];assert version==[19,1,7]
triple=b'x86_64-unknown-linux-gnu';target=P();msg=P();assert fn('LLVMGetTargetFromTriple',I,S,R,R)(triple,C.byref(target),C.byref(msg))==0
src=pathlib.Path('input.ll').read_bytes();results=[]
levels=dict([('O0',0),('O1',1),('O2',2),('O3',3),('Os',2)])
assert len(sys.argv)==2 and sys.argv[1] in levels
for level,codegen in [(sys.argv[1],levels[sys.argv[1]])]:
 ctx=fn('LLVMContextCreate',P)();mem=fn('LLVMCreateMemoryBufferWithMemoryRangeCopy',P,S,Z,S)(src,len(src),b'checked-lowering');mod=P();err=P()
 rc=fn('LLVMParseIRInContext',I,P,P,R,R)(ctx,mem,C.byref(mod),C.byref(err));assert rc==0,(level,C.string_at(err) if err else None)
 tm=fn('LLVMCreateTargetMachine',P,P,S,S,S,I,I,I)(target,triple,b'x86-64',b'',codegen,1,0);assert tm
 dl=fn('LLVMCreateTargetDataLayout',P,P)(tm);text=fn('LLVMCopyStringRepOfTargetData',P,P)(dl);fn('LLVMSetDataLayout',None,P,S)(mod,C.string_at(text));fn('LLVMDisposeMessage',None,P)(text)
 def verify():
  m=P();rc=fn('LLVMVerifyModule',I,P,I,R)(mod,2,C.byref(m));assert rc==0,C.string_at(m)if m else None
  if m:fn('LLVMDisposeMessage',None,P)(m)
 verify();opt=fn('LLVMCreatePassBuilderOptions',P)();fn('LLVMPassBuilderOptionsSetVerifyEach',None,P,I)(opt,1)
 pipeline=f'default<{level}>';e=fn('LLVMRunPasses',P,P,S,P,P)(mod,pipeline.encode(),tm,opt)
 if e:raise RuntimeError(C.string_at(fn('LLVMGetErrorMessage',P,P)(e)).decode())
 verify();m=fn('LLVMPrintModuleToString',P,P)(mod);out=C.string_at(m);pathlib.Path(level+'.ll').write_bytes(out);fn('LLVMDisposeMessage',None,P)(m)
 buf=P();err=P();rc=fn('LLVMTargetMachineEmitToMemoryBuffer',I,P,P,I,R,R)(tm,mod,1,C.byref(err),C.byref(buf));assert rc==0,C.string_at(err)if err else None
 data=C.string_at(fn('LLVMGetBufferStart',P,P)(buf),fn('LLVMGetBufferSize',Z,P)(buf));assert len(data)<1<<20 and data[:6]==b'\x7fELF\x02\x01';pathlib.Path(level+'.o').write_bytes(data)
 results.append({'level':level,'pipeline':pipeline,'codegen_level':codegen,'object_sha256':hashlib.sha256(data).hexdigest(),'object_bytes':len(data),'llvm_ir_sha256':hashlib.sha256(out).hexdigest(),'verified_before_after':True})
 for n,x in [('LLVMDisposeMemoryBuffer',buf),('LLVMDisposePassBuilderOptions',opt),('LLVMDisposeTargetData',dl),('LLVMDisposeTargetMachine',tm),('LLVMDisposeModule',mod),('LLVMContextDispose',ctx)]:fn(n,None,P)(x)
assert hashlib.file_digest(libpath.open('rb'),'sha256').hexdigest()==expected
pathlib.Path('build.json').write_text(json.dumps({'version':version,'library_sha256':expected,'input_sha256':hashlib.sha256(src).hexdigest(),'builds':results},indent=2)+'\n');print(version,results)
