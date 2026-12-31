"""Ordinary SysV AMD64 u64 total straight-line leaf from actual checked IR.
No carrier function, hidden output/fuel, C/asm generation or fallback.
"""
import argparse,hashlib,json,pathlib,sys,subprocess
P=pathlib.Path
CORE_SHA='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
ADMISSION_SHA='31027413f3ea31142895457eddd780c9546bf49eba75794d63a7da7bf6c6500d'
COMPONENTS={'bind-freestanding-i386-probe/src/i386.py':'ffcccc3fc779c729c2b44d8ceef1d0eb38bed7f0937ad5858883b92a2ac0fd36','bind-freestanding-i386-probe/src/x86_64.py':'6af03c903554228d817ad7d3786aef247036f3a6e537dc4b852b426d8283f2ec','bind-native-scalar-next/src/abi64.py':'fffb9c49c142ecba5aa7650dc68ea01f7fd50b3931f66d9385673527aa3a9d3a','bind-machine-core-probe/src/x86_operands.py':'cc96121bc70eb8f06240171fa992c355c42fa83c7321d79043ac7fb8e630df65'}
def configure(kit,admission):
 global K,PUB,CORE,PINS
 K=kit.resolve(strict=True);ad=admission.resolve(strict=True);need(ad.name=='freestanding_admission.py' and ad.is_file(),'exact admission filename');PUB=ad.parent;CORE=K/'bind-v37-flow-fix/bind-core-flow-fix';PINS={ad:ADMISSION_SHA,**{K/k:v for k,v in COMPONENTS.items()}};check_pins()
def h(x):return hashlib.sha256(x).hexdigest()
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def need(x,m):
 if not x:raise ValueError(m)
def check_pins():need(h(CORE.read_bytes())==CORE_SHA and all(h(p.read_bytes())==s for p,s in PINS.items()),'exact original component pins')
def emit(raw,digest):
 check_pins();need(h(raw)==digest and len(raw)<=1024*1024,'exact raw checked IR')
 sys.path[:0]=[str(PUB),str(K/'bind-native-scalar-next/src'),str(K/'bind-freestanding-i386-probe/src'),str(K/'bind-machine-core-probe/src')]
 import freestanding_admission as A, i386 as I, x86_64 as E, x86_operands as X
 for m,p in [(A,PUB/'freestanding_admission.py'),(I,K/'bind-freestanding-i386-probe/src/i386.py'),(E,K/'bind-freestanding-i386-probe/src/x86_64.py'),(X,K/'bind-machine-core-probe/src/x86_operands.py')]:need(P(m.__file__)==p,'exact loaded encoder/admission')
 p,(states,peaks,bound)=A.decode_checked_ir(raw,'amd64');need(can(p)==raw and p['entry']==0 and len(p['functions'])==1,'one closed exact canonical function');f=p['functions'][0]
 need(f['id']=='mix8' and [q['id'] for q in f['ports']]==list('abcdefgh') and [A.typename(q['type'])for q in f['ports']]==['u64']*8 and A.typename(f['returns'])=='u64','exact C ABI signature/order')
 need(len(f['locals'])==8 and len(states[0])==len(f['code']) and f['code'][-1]['op']=='end' and sum(q['op']=='end'for q in f['code'])==1,'total straight-line leaf only')
 for q in f['code']:
  op=q['op'];need(op in ('load','const_int','int_binary','bit_binary','end'),'non-total or unadmitted operation')
  if op=='int_binary':need(q['operator']in ('add','sub','mul')and q['overflow']=='wrap','defined unsigned total arithmetic only')
  if op=='bit_binary':need(q['operator']in ('xor','and','or'),'total bit operator only')
  if op=='const_int':need(A.bitliteral(q['literal'])[0]=='u64','exact u64 literal')
  need(all(t=='u64'for t in states[0][q['pc']][0]),'all actual operand widths u64')
 c=I.Code();x=X.X86(64);rbp=X.R(5,64);rax=X.R(0,64);n=len(f['locals']);peak=peaks[0];size=I.align(8*(n+peak),16);need(size<=4096,'bounded local stack')
 def out(*seq):
  for s in seq:need(not s.fixups,'unexpected machine fixup');c.out(s.data)
 def slot(i):return X.Mem(64,rbp,disp=-8*(i+1))
 def stk(i):return slot(n+i)
 c.out('55','4889e5','4881ec',I.u32(size)) # push rbp; mov rbp,rsp; 16-byte aligned frame
 # True C SysV integer ABI: six argument registers, then caller stack at rbp+16/24.
 for i,reg in enumerate((7,6,2,1,8,9)):out(x.mov(slot(i),X.R(reg,64)))
 for i in (6,7):out(x.mov(rax,X.Mem(64,rbp,disp=16+8*(i-6))),x.mov(slot(i),rax))
 for q in f['code']:
  types,_=states[0][q['pc']];d=len(types);op=q['op']
  if op=='load':out(x.mov(rax,slot(q['a'])),x.mov(stk(d),rax))
  elif op=='const_int':c.out('48b8',A.bitliteral(q['literal'])[1].to_bytes(8,'little'));out(x.mov(stk(d),rax))
  elif op in ('int_binary','bit_binary'):
   out(x.mov(rax,stk(d-2)));name=q['operator'];out(x.imul_low(rax,stk(d-1)) if name=='mul' else x.binary(name,rax,stk(d-1)));out(x.mov(stk(d-2),rax))
  elif op=='end':need(d==1,'single return operand');out(x.mov(rax,stk(0)));c.out('c9c3') # leave; ret, RAX value
  else:raise ValueError('unadmitted operation')
 text=c.finish();need(c.reloc==[] and c.fix==[],'no call or relocation')
 obj=E.elf(text,[('bind_sysv_mix8',0,len(text))],[]);check_pins()
 return obj,{'scope':'ordinary SysV u64 total straight-line direct leaf','symbol':'bind_sysv_mix8','signature':'uint64_t bind_sysv_mix8(uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e,uint64_t f,uint64_t g,uint64_t h)','argument_locations':['rdi','rsi','rdx','rcx','r8','r9','[entry rsp+8]','[entry rsp+16]'],'return':'rax','hidden_carriers':False,'code_bytes':len(text),'frame_bytes':size,'instructions':len(f['code']),'ir_sha256':digest,'object_sha256':h(obj),'component_sha256':{str(p):s for p,s in PINS.items()},'core_sha256':CORE_SHA}
def main():
 need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'trusted isolated invocation')
 a=argparse.ArgumentParser();a.add_argument('--kit',type=P,required=True);a.add_argument('--admission',type=P,required=True);a.add_argument('--ir',type=P,required=True);a.add_argument('--expect-ir-sha',required=True);a.add_argument('--output-directory',type=P,required=True);o=a.parse_args()
 configure(o.kit,o.admission);raw=o.ir.read_bytes();digest=o.expect_ir_sha;need(h(raw)==digest and len(raw)<=1024*1024,'exact raw checked IR')
 dest=o.output_directory.absolute();need(not dest.exists() and dest.parent.is_dir() and dest.parent.resolve()==dest.parent,'fresh explicit output directory')
 # Genuine independent original checked IR validation, no receipt provided by caller and no runtime.
 z=subprocess.run([str(CORE),'check-ir',str(o.ir.resolve()),'--expect-ir-sha',digest,'--revision','1'],capture_output=True,timeout=60)
 q=json.loads(z.stdout);need(z.returncode==0 and not z.stderr and q['ok']is True and q['independent_transport_verified']is True and q['checked_ir_sha256']==q['checked_ir_raw_sha256']==digest,'actual original independent check')
 obj,receipt=emit(raw,digest);dest.mkdir(mode=0o700)
 for name,data in [('mix8.o',obj),('abi-manifest.json',can(receipt)+b'\n'),('check-ir.stdout',z.stdout)]:
  with (dest/name).open('xb')as f:f.write(data)
if __name__=='__main__':main()
