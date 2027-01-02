#!/usr/bin/env python3
"""Independent exact concrete/symbolic SHLD64 imm1 and dead-flag CFG checks."""
import itertools,random,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from machine_cfg import decode,Reg,Imm,Hold,writes,prove_shld_flag_overwrite
from machine_facts import const,Engine,shld1_effects,State
MASK=(1<<64)-1
def math(dst,src):
 v=((dst<<1)|(src>>63))&MASK;cf=bool(dst>>63);sf=bool(v>>63)
 return v,{'CF':cf,'OF':sf!=cf,'SF':sf,'ZF':v==0,'PF':(v&255).bit_count()%2==0,'AF':None}
def symbolic(v,values):
 if isinstance(v,bool)or v is None:return v
 op=v[0]
 if op=='c':return v[2]
 if op=='u':return values[v[2]]
 if op=='extract':return (symbolic(v[2],values)>>v[3])&((1<<v[1])-1)
 if op=='lshr':return symbolic(v[2],values)>>v[3]
 if op in ('add','or'):
  a,b=map(lambda x:symbolic(x,values),v[2:]);return (a+b if op=='add'else a|b)&((1<<v[1])-1)
 if op=='eq':return symbolic(v[1],values)==symbolic(v[2],values)
 if op=='upper':return symbolic(v[1],values)>>v[2]==0
 if op=='xor_bool':return symbolic(v[1],values)!=symbolic(v[2],values)
 if op=='not':return not symbolic(v[1],values)
 if op=='and':return all(symbolic(x,values)for x in v[1:])
 raise AssertionError(v)
def reject(h,op,arg):
 try:decode(0,bytes.fromhex(h),op,arg)
 except Hold:return
 raise AssertionError(('unadmitted decoded',h,op,arg))
def main():
 x=decode(0x20a,bytes.fromhex('490fa4c801'),'shld','$0x1,%rcx,%r8')
 assert x.args==(Imm(1,8),Reg(1,64),Reg(8,64)) and writes(x)=={8}
 r=Engine();d=r.fresh(64);s=r.fresh(64);sv,sf=shld1_effects(d,s)
 edges=[0,1,2,127,128,255,256,(1<<63)-1,1<<63,(1<<63)+1,MASK]
 rng=random.Random(4950);tests=list(itertools.product(edges,repeat=2))+[(rng.getrandbits(64),rng.getrandbits(64))for _ in range(1024)]
 for dst,src in tests:
  want,flags=math(dst,src);v,f=shld1_effects(const(64,dst),const(64,src));assert v==const(64,want)and f==flags
  vals={d[2]:dst,s[2]:src};assert symbolic(sv,vals)==want and {k:symbolic(v,vals)for k,v in sf.items()}==flags
  regs=[const(64,i)for i in range(16)];regs[8]=const(64,dst);regs[1]=const(64,src)
  before=State(tuple(regs),None,());after=r.transfer(before,x,{})
  assert after.regs[8]==const(64,want) and after.zf==flags['ZF'] and all(after.regs[i]==before.regs[i]for i in range(16)if i!=8)
 for row in [('490fa40801','shld','$0x1,%rcx,(%r8)'),('490fa4c802','shld','$0x2,%rcx,%r8'),('490fa4c800','shld','$0x0,%rcx,%r8'),('490fa4c841','shld','$0x41,%rcx,%r8'),('490fa5c8','shld','%cl,%rcx,%r8'),('490fa6c801','shld','$0x1,%rcx,%r8'),('410fa4c801','shld','$0x1,%ecx,%r8d'),('4b0fa4c801','shld','$0x1,%rcx,%r8'),('480fa4cc01','shld','$0x1,%rcx,%rsp'),('480fa4c901','shld','$0x1,%rcx,%rcx'),('490fa4c801','shld','$0x2,%rcx,%r8'),('490fa4c80100','shld','$0x1,%rcx,%r8')]:reject(*row)
 y=decode(x.nxt,bytes.fromhex('4801c9'),'add','%rcx,%rcx')
 proof=prove_shld_flag_overwrite({x.pc:x,y.pc:y});assert proof[0]['all_flags_overwritten_before_any_use']
 for h,op,arg in [('4811c9','adc','%rcx,%rcx'),('7502','jne',f'{x.nxt+4:x} <target>'),('01c9','add','%ecx,%ecx'),('480108','add','%rcx,(%rax)')]:
  z=decode(x.nxt,bytes.fromhex(h),op,arg)
  try:prove_shld_flag_overwrite({x.pc:x,z.pc:z})
  except Hold:pass
  else:raise AssertionError('flag reader or unreviewed overwrite admitted')
 try:prove_shld_flag_overwrite({x.pc:x})
 except Hold:pass
 else:raise AssertionError('missing flag overwrite admitted')
 print(json.dumps({'ok':True,'concrete_and_symbolic_vectors':len(tests),'exact_all_defined_flags':5,'AF':'undefined','decode_refusals':12,'flag_liveness_refusals':5,'actual_encoding':'490fa4c801'},indent=2))
if __name__=='__main__':main()
