#!/usr/bin/env python3
"""Original admitted objects vs independent C implementation on exact ABI and fuel."""
import argparse,ctypes as c,hashlib,json,struct,subprocess,tempfile,platform,statistics
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
O0='c329c30e57f3889735053698c41a375e8542d6fac374ba6cec479ebaefac57a4'
O2='13c3c0de3bdce30fe1517ea99cff9c47a2e918ec8a3d1be87fa52188b2cbdc8b'
AUDIT='db72dc7fcd41090ffd2d776d17efc7841a2d3316ddece21c3b2684424aff461a'
IR='6f28e8cc7ac674b6a4fc7bf82f827258804c162e2513c10a10e7b389df682265'
EXPECTED='1dc99ec4b4af412d0b334960a752315a9efa5373cc01267e608103dc4757e37b'
SENT=0x1122334455667788;LO,HI=-(1<<63),(1<<63)-1;MASK=(1<<64)-1
def model(a,b):
 z=a+b
 if not LO<=z<=HI:return 10,1,0
 d=z*2
 if not LO<=d<=HI:return 24,1,0
 r=d+5
 if not LO<=r<=HI:return 29,1,0
 return 31,0,r
def run(args):
 p=subprocess.run(list(map(str,args)),capture_output=True,check=True)
 assert not p.stderr,p.stderr
 return p.stdout
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('bind-o0','bind-o2','audit','output'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();here=Path(__file__).resolve().parent
 assert not a.output.exists() and a.bind_o0.resolve()!=a.bind_o2.resolve()
 # Only explicit accepted physical O2 path supplied by user, no fallback to old diagnostic.
 assert H(a.bind_o0.read_bytes())==O0 and H(a.bind_o2.read_bytes())==O2 and H(a.audit.read_bytes())==AUDIT
 assert a.bind_o2.parent.name=='fresh-audit' and a.audit.parent==a.bind_o2.parent.parent
 m=json.load(open(str(a.bind_o0)+'.manifest.json'));assert m['optimization']=='O0' and m['checked_ir_sha256']==IR and m['object']['object_sha256']==O0 and m['object']['machine_stack_proof']['object_sha256']==O0 and m['object']['no_undefined'] and m['object']['nonexecutable_stack']
 q=json.load(open(a.audit));assert q['object_sha256']==O2 and q['schema']=='bind-llvm-scalar-dag-stack-proof-v1' and 0<q['maximum_bytes_including_root_return']<=4096 and [x for r in q['shld_complete_flag_overwrite_proof'].values()for x in r]==[{'pc':522,'overwrite_pc':527,'flags_written':['CF','OF','SF','ZF','PF'],'AF':'undefined','all_flags_overwritten_before_any_use':True}]
 inputs=[(0,0),(1,2),(-1,0),(-2,-3),(LO,HI),(LO,-1),(HI,1),(HI,0),(LO,0),(HI//2,0),(LO//2,0),(LO//2-1,0),(42,-41),(HI,-HI),(LO,1)]
 result={'scope':'one finite checked signed-i64 fixture, not compiler or general language ranking','gcc':run(['/usr/bin/gcc','--version']).decode().splitlines()[0],'machine':platform.machine(),'flags':['-std=c11','-fPIC','-O0/O2'],'implementations':{}}
 with tempfile.TemporaryDirectory(dir=a.output.parent,prefix='gcc-comparison-')as td:
  t=Path(td);libs=[];objs=[a.bind_o0,a.bind_o2];names=['Bind-O0','Bind-O2','GCC-O0','GCC-O2']
  for level in ('0','2'):
   obj=t/('c-O'+level+'.o');run(['/usr/bin/gcc','-std=c11','-O'+level,'-fPIC','-Wall','-Wextra','-Werror','-c',here/'constant.c','-o',obj]);objs.append(obj)
  for name,obj in zip(names,objs):
   lib=t/(name+'.so');run(['/usr/bin/gcc','-shared','-Wl,-z,noexecstack','-o',lib,obj]);libs.append(lib)
   f=getattr(c.CDLL(str(lib)),'bind_0d6e4079e36703ebd37c0072'if name.startswith('Bind')else'c_entry')
   f.argtypes=[c.POINTER(c.c_uint64),c.POINTER(c.c_uint32),c.c_uint64,c.c_uint64];f.restype=c.c_uint32
   actual=bytearray();counts={0:0,1:0,2:0}
   for i,(x,y)in enumerate(inputs):
    ticks,status,value=model(x,y)
    for budget in sorted({0,1,7,8,9,max(0,ticks-2),ticks-1,ticks,ticks+1,40}):
     rc=2 if budget<ticks else status;left=budget-min(budget,ticks);out=value&MASK if rc==0 else SENT
     aa=(c.c_uint64*3)(0xAA11,SENT,0xBB22);bb=(c.c_uint32*3)(0xCC33,budget,0xDD44)
     z=f(c.cast(c.byref(aa,8),c.POINTER(c.c_uint64)),c.cast(c.byref(bb,4),c.POINTER(c.c_uint32)),x&MASK,y&MASK)
     got=(i,budget,z,bb[1],aa[1]);assert got==(i,budget,rc,left,out)and(aa[0],aa[2],bb[0],bb[2])==(0xAA11,0xBB22,0xCC33,0xDD44)
     counts[rc]+=1;actual.extend(struct.pack('<IIIIQ',*got))
   assert H(actual)==EXPECTED and sum(counts.values())==146
   # Invalid but safely representable pointer carriers: null, overlap, misalignment.
   b=(c.c_uint64*4)(SENT,SENT,SENT,SENT);out=c.cast(c.byref(b,8),c.POINTER(c.c_uint64));fuel=c.cast(c.byref(b,0),c.POINTER(c.c_uint32))
   orig=bytes(b);bad=[(None,fuel),(out,None),(out,c.cast(out,c.POINTER(c.c_uint32))),(out,c.cast(c.byref(b,12),c.POINTER(c.c_uint32))),(c.cast(c.byref(b,1),c.POINTER(c.c_uint64)),fuel)]
   for x,y in bad:assert f(x,y,1,2)==3 and bytes(b)==orig
   sections=run(['/usr/bin/size','-A',obj]).decode().splitlines()
   text=sum(int(s.split()[1])for s in sections if s.split()and(s.split()[0]=='.text'or s.split()[0].startswith('.text.')))
   result['implementations'][name]={'rows':146,'counts':counts,'invalid_carrier_controls':len(bad),'oracle_sha256':H(actual),'object_sha256':H(obj.read_bytes()),'object_bytes':obj.stat().st_size,'text_bytes':text}
  assert H(a.bind_o0.read_bytes())==O0 and H(a.bind_o2.read_bytes())==O2 and H(a.audit.read_bytes())==AUDIT
  bench=t/'bench';run(['/usr/bin/gcc','-std=c11','-O2','-Wall','-Wextra','-Werror',here/'bench.c','-ldl','-o',bench])
  raw=run([bench,*libs]).decode().splitlines();rows=[]
  for line in raw:
   r,name,ns,check=line.split(',');rows.append({'round':int(r),'name':name,'ns':int(ns),'checksum':check})
  assert len(rows)==32 and len({r['checksum']for r in rows})==1 and sorted((r['round'],r['name'])for r in rows)==sorted((i,n)for i in range(8)for n in names)
  result['timing']={'calls_per_measurement':4096*128,'paired_rounds':8,'prechecked_mixed_cases':4096,'samples':rows,'median_ns':{n:statistics.median(r['ns']for r in rows if r['name']==n)for n in names}}
  assert H(a.bind_o0.read_bytes())==O0 and H(a.bind_o2.read_bytes())==O2 and H(a.audit.read_bytes())==AUDIT
 with a.output.open('x')as f:json.dump(result,f,indent=2)
 print(json.dumps(result['implementations'],indent=2));print(json.dumps(result['timing']['median_ns']))
if __name__=='__main__':main()
