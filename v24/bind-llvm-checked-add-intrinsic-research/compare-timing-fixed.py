#!/usr/bin/env python3
"""Same original benchmark harness, 3 lanes, independently verified objects first."""
import argparse,ctypes as c,hashlib,json,struct,subprocess,tempfile,statistics,runpy
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
EXPECTED='1dc99ec4b4af412d0b334960a752315a9efa5373cc01267e608103dc4757e37b'
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('baseline-dir','old-o2','old-audit','new-run','gcc-object','output'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();assert not a.output.exists()and a.old_o2.parent.name=='fresh-audit'and a.old_audit.parent==a.old_o2.parent.parent
 objs=[a.old_o2,a.new_run/'O2.o',a.gcc_object];shas=['13c3c0de3bdce30fe1517ea99cff9c47a2e918ec8a3d1be87fa52188b2cbdc8b','33fab9af7261c29b530ddbf51412241d85513ad39f7736bb82eabc3b25f9c318','d28c1f61a010492cd8e6c45104eaef192dbd999171b0cc2dc79f21b11805a03d']
 assert [H(x.read_bytes())for x in objs]==shas
 for path,sha,obj in ((a.old_audit,'db72dc7fcd41090ffd2d776d17efc7841a2d3316ddece21c3b2684424aff461a',shas[0]),(a.new_run/'O2-original-audit.json','0297d080fd70e48d14a73b5bb2037203dd8ad2161d4132bde2fb51d0884e3036',shas[1]),(a.new_run/'O2-audit.json','b6e7c95313380127d422ffcaba5a5846471451d9056ad73134f693a0dbde683a',shas[1])):
  b=path.read_bytes();assert H(b)==sha and json.loads(b)['object_sha256']==obj
 base=a.baseline_dir/'bench.c';raw=base.read_bytes();assert H(raw)=='ceb54b993adee81e428db2c429f469b01feb8506ce71d328290691a7026b0aee'
 v=a.baseline_dir/'verify.py';assert H(v.read_bytes())=='25369899eba4f6dfc6bb2543d642033872137b11a0db9d8e9430b697956e5888'
 model=runpy.run_path(str(v))['model'];LO,HI=-(1<<63),(1<<63)-1;MASK=(1<<64)-1;SENT=0x1122334455667788
 s=raw.decode()
 for old,new,count in [('argc!=5','argc!=4',1),('entry f[4];void *handles[4]','entry f[3];void *handles[3]',1),('{"Bind-O0","Bind-O2","GCC-O0","GCC-O2"}','{"Bind-old-O2","Bind-new-O2","GCC-O2"}',1),('for(unsigned i=0;i<4;i++)','for(unsigned i=0;i<3;i++)',2),('for(unsigned j=1;j<4;j++)','for(unsigned j=1;j<3;j++)',1),('for(unsigned i=1;i<4;i++)','for(unsigned i=1;i<3;i++)',1),('for(unsigned k=0;k<4;k++)','for(unsigned k=0;k<3;k++)',1),('(r+3-k)%4:(r+k)%4','(r+2-k)%3:(r+k)%3',1)]:
  assert s.count(old)==count;s=s.replace(old,new)
 # Verify actual timed-loop implementation unchanged precisely; check all
 # fixed 4096 loops, actual per-case construction and validation counters.
 batch=lambda x:x[x.index('static uint64_t batch('):x.index('int main(')]
 assert batch(s)==batch(raw.decode()) and s.count('for(unsigned i=0;i<4096;i++)')==3 and 'i<3096' not in s
 assert s.count('batch(f[0],128)')==1 and s.count('batch(f[i],128)')==1 and s.count('batch(f[j],128)')==1
 for old,new in [('uint64_t s=UINT64_C(0x8fc19da972345678);','uint64_t s=UINT64_C(0x8fc19da972345678);unsigned generated=0,validated=0;'),('cases[i]=(Case){a,b,i%8==3?(uint32_t)(s%31):40};','cases[i]=(Case){a,b,i%8==3?(uint32_t)(s%31):40};generated++;'),('if(want!=out||fuel!=left||status!=z)return 4;\n  }\n }','if(want!=out||fuel!=left||status!=z)return 4;\n  }\n  validated++;\n }'),('uint64_t expected=batch(f[0],128);','if(generated!=4096||validated!=4096)return 7;\n printf("coverage,%u,%u,%u\\n",generated,validated,4096u*128u);\n uint64_t expected=batch(f[0],128);')]:
  assert s.count(old)==1;s=s.replace(old,new)
 assert batch(s)==batch(raw.decode()) and s.count('for(unsigned i=0;i<4096;i++)')==3

 names=['Bind-old-O2','Bind-new-O2','GCC-O2'];result={'source_harness_sha256':H(raw),'adapted_harness_sha256':H(s.encode()),'rows':{},'samples':[]}
 def run(cmd,**kw):
  x=subprocess.run(list(map(str,cmd)),capture_output=True,check=True,**kw);assert not x.stderr,x.stderr;return x.stdout
 with tempfile.TemporaryDirectory(dir=a.output.parent,prefix='timing-three-')as tmp:
  t=Path(tmp);bench=t/'bench';run(['/usr/bin/gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-x','c','-','-ldl','-o',bench],input=s.encode())
  libs=[]
  for i,(name,obj)in enumerate(zip(names,objs)):
   lib=t/(name+'.so');run(['/usr/bin/gcc','-shared','-Wl,-z,noexecstack','-o',lib,obj]);libs.append(lib)
   f=getattr(c.CDLL(str(lib)),'bind_0d6e4079e36703ebd37c0072'if i<2 else'c_entry');f.argtypes=[c.POINTER(c.c_uint64),c.POINTER(c.c_uint32),c.c_uint64,c.c_uint64];f.restype=c.c_uint32
   out=bytearray()
   for k,(x,y)in enumerate([(0,0),(1,2),(-1,0),(-2,-3),(LO,HI),(LO,-1),(HI,1),(HI,0),(LO,0),(HI//2,0),(LO//2,0),(LO//2-1,0),(42,-41),(HI,-HI),(LO,1)]):
    ticks,status,value=model(x,y)
    for budget in sorted({0,1,7,8,9,max(0,ticks-2),ticks-1,ticks,ticks+1,40}):
     rc=2 if budget<ticks else status;left=budget-min(budget,ticks);value_out=value&MASK if rc==0 else SENT
     aa=(c.c_uint64*3)(0xAA11,SENT,0xBB22);bb=(c.c_uint32*3)(0xCC33,budget,0xDD44)
     z=f(c.cast(c.byref(aa,8),c.POINTER(c.c_uint64)),c.cast(c.byref(bb,4),c.POINTER(c.c_uint32)),x&MASK,y&MASK)
     got=(k,budget,z,bb[1],aa[1]);assert got==(k,budget,rc,left,value_out)and(aa[0],aa[2],bb[0],bb[2])==(0xAA11,0xBB22,0xCC33,0xDD44);out.extend(struct.pack('<IIIIQ',*got))
   assert H(out)==EXPECTED
   result['rows'][name]={'records':len(out)//24,'oracle_sha256':H(out)}
  lines=run([bench,*libs]).decode().splitlines()
  assert lines[0]=='coverage,4096,4096,524288'
  result['actual_generated_validated_and_planned_calls']=[int(x)for x in lines[0].split(',')[1:]]
  for line in lines[1:]:
   r,n,ns,check=line.split(',');result['samples'].append([int(r),n,int(ns),check])
  rows=result['samples'];assert len(rows)==24 and len({r[3]for r in rows})==1 and sorted((r[0],r[1])for r in rows)==sorted((i,n)for i in range(8)for n in names)
  result['median_ns']={n:statistics.median(r[2]for r in rows if r[1]==n)for n in names}
  result['calls_per_measurement']=4096*128;result['prechecked_mixed_cases']=4096
  assert [H(x.read_bytes())for x in objs]==shas
 with a.output.open('x')as f:json.dump(result,f,indent=2)
 print(json.dumps(result['median_ns']))
if __name__=='__main__':main()
