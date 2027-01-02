#!/usr/bin/env python3
"""Actual admitted O0 only; never load the diagnostic rejected O2 object."""
import argparse,ctypes as c,hashlib,json,struct,subprocess,tempfile
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
IR='6f28e8cc7ac674b6a4fc7bf82f827258804c162e2513c10a10e7b389df682265'
SRC='f798b656fb4e86977b1ec3e6743af1b0ab7a1b3fda3af8356ee7e9d36e56a0d9'
OBJ='c329c30e57f3889735053698c41a375e8542d6fac374ba6cec479ebaefac57a4'
SENT=0x1122334455667788
LO,HI=-(1<<63),(1<<63)-1;MASK=(1<<64)-1
def model(a,b):
 z=a+b
 if not LO<=z<=HI:return 10,1,0
 d=z*2
 if not LO<=d<=HI:return 24,1,0
 r=d+5
 if not LO<=r<=HI:return 29,1,0
 return 31,0,r
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('core','source','ir','object','output'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args()
 assert H(a.source.read_bytes())==SRC and H(a.ir.read_bytes())==IR and H(a.object.read_bytes())==OBJ
 m=json.load(open(Path(str(a.object)+'.manifest.json')))
 assert m['optimization']=='O0' and m['checked_ir_sha256']==IR and m['object']['object_sha256']==OBJ and m['object']['no_undefined'] and m['object']['nonexecutable_stack'] and m['object']['machine_stack_proof']['object_sha256']==OBJ
 inputs=[(0,0),(1,2),(-1,0),(-2,-3),(LO,HI),(LO,-1),(HI,1),(HI,0),(LO,0),(HI//2,0),(LO//2,0),(LO//2-1,0),(42,-41),(HI,-HI),(LO,1)]
 actual=bytearray();expected=bytearray();corehash=hashlib.sha256();vm=0;counts={0:0,1:0,2:0}
 with tempfile.TemporaryDirectory(dir=a.output.parent,prefix='admitted-o0-link-')as tmp:
  lib=Path(tmp)/'O0.so';subprocess.run(['/usr/bin/gcc','-shared','-Wl,-z,noexecstack','-o',str(lib),str(a.object)],check=True)
  libsha=H(lib.read_bytes());f=getattr(c.CDLL(str(lib)),'bind_'+H(b'main')[:24]);f.argtypes=[c.POINTER(c.c_uint64),c.POINTER(c.c_uint32),c.c_uint64,c.c_uint64];f.restype=c.c_uint32
  for i,(x,y)in enumerate(inputs):
   ticks,status,value=model(x,y)
   for budget in sorted({0,1,7,8,9,max(0,ticks-2),ticks-1,ticks,ticks+1,40}):
    rc=2 if budget<ticks else status;left=budget-min(budget,ticks);out=value&MASK if rc==0 else SENT
    aa=(c.c_uint64*3)(0xAA11,SENT,0xBB22);bb=(c.c_uint32*3)(0xCC33,budget,0xDD44)
    z=f(c.cast(c.byref(aa,8),c.POINTER(c.c_uint64)),c.cast(c.byref(bb,4),c.POINTER(c.c_uint32)),x&MASK,y&MASK)
    got=(i,budget,z,bb[1],aa[1]);want=(i,budget,rc,left,out);assert got==want and (aa[0],aa[2],bb[0],bb[2])==(0xAA11,0xBB22,0xCC33,0xDD44),(got,want)
    counts[rc]+=1;actual.extend(struct.pack('<IIIIQ',*got));expected.extend(struct.pack('<IIIIQ',*want))
   for mode,path in (('run',a.source),('run-ir',a.ir)):
    for budget in (ticks-1,ticks):
     r=subprocess.run([str(a.core),mode,str(path),'--args',json.dumps({'a':x,'b':y}),'--budget',str(budget),'--revision','1'],capture_output=True)
     o=json.loads(r.stdout);assert not r.stderr and o['checked_ir_sha256']==IR and o['independent_transport_verified'] and o['steps']==budget
     if budget<ticks:assert r.returncode!=0 and o['code']=='E_BUDGET'
     elif status:assert r.returncode!=0 and o['code']=='E_OVERFLOW',(r.stdout,x,y)
     else:
      assert r.returncode==0 and o['ok'];v=o['value'];assert (int(v['bits_hex'],16) if isinstance(v,dict)else v&MASK)==value&MASK
     vm+=1;corehash.update(r.stdout)
  assert actual==expected
  result={'scope':'admitted original O0 only; O2 rejected and not executed','native_rows':sum(counts.values()),'native_status_counts':counts,'expected_sha':H(expected),'actual_sha':H(actual),'source_ir_calls':vm,'source_ir_receipts_concatenated_sha':corehash.hexdigest(),'temporary_link_sha':libsha,'link_rebuild':['gcc','-shared','-Wl,-z,noexecstack','-o','new/O0.so','original-O0.o']}
  with a.output.open('x')as f:json.dump(result,f,indent=2)
  print(json.dumps(result,indent=2))
if __name__=='__main__':main()
