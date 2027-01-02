#!/usr/bin/env python3
"""Verify same finite native matrix only after the exact new SHLD audit passes."""
import argparse,ctypes as c,hashlib,json,struct,subprocess,tempfile
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
OBJ='13c3c0de3bdce30fe1517ea99cff9c47a2e918ec8a3d1be87fa52188b2cbdc8b'
EXPECTED='1dc99ec4b4af412d0b334960a752315a9efa5373cc01267e608103dc4757e37b'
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
 for n in ('object','audit','output'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args()
 assert H(a.object.read_bytes())==OBJ
 proof=json.load(open(a.audit))
 assert proof['object_sha256']==OBJ and proof['schema']=='bind-llvm-scalar-dag-stack-proof-v1' and 0<proof['maximum_bytes_including_root_return']<=4096
 # New full machine audit must actually admit exact SHLD and complete flags
 # overwrite; old rejected diagnostic receipt cannot satisfy this contract.
 sites=[v for rows in proof['shld_complete_flag_overwrite_proof'].values()for v in rows]
 assert len(sites)==1 and sites[0]=={'pc':0x20a,'overwrite_pc':0x20f,'flags_written':['CF','OF','SF','ZF','PF'],'AF':'undefined','all_flags_overwritten_before_any_use':True}
 inputs=[(0,0),(1,2),(-1,0),(-2,-3),(LO,HI),(LO,-1),(HI,1),(HI,0),(LO,0),(HI//2,0),(LO//2,0),(LO//2-1,0),(42,-41),(HI,-HI),(LO,1)]
 actual=bytearray();expected=bytearray();counts={0:0,1:0,2:0}
 with tempfile.TemporaryDirectory(dir=a.output.parent,prefix='new-audited-o2-link-')as tmp:
  lib=Path(tmp)/'new-O2.so';subprocess.run(['/usr/bin/gcc','-shared','-Wl,-z,noexecstack','-o',str(lib),str(a.object)],check=True)
  libsha=H(lib.read_bytes());f=getattr(c.CDLL(str(lib)),'bind_'+H(b'main')[:24]);f.argtypes=[c.POINTER(c.c_uint64),c.POINTER(c.c_uint32),c.c_uint64,c.c_uint64];f.restype=c.c_uint32
  for i,(x,y)in enumerate(inputs):
   ticks,status,value=model(x,y)
   for budget in sorted({0,1,7,8,9,max(0,ticks-2),ticks-1,ticks,ticks+1,40}):
    rc=2 if budget<ticks else status;left=budget-min(budget,ticks);out=value&MASK if rc==0 else SENT
    aa=(c.c_uint64*3)(0xAA11,SENT,0xBB22);bb=(c.c_uint32*3)(0xCC33,budget,0xDD44)
    z=f(c.cast(c.byref(aa,8),c.POINTER(c.c_uint64)),c.cast(c.byref(bb,4),c.POINTER(c.c_uint32)),x&MASK,y&MASK)
    got=(i,budget,z,bb[1],aa[1]);want=(i,budget,rc,left,out);assert got==want and (aa[0],aa[2],bb[0],bb[2])==(0xAA11,0xBB22,0xCC33,0xDD44)
    counts[rc]+=1;actual.extend(struct.pack('<IIIIQ',*got));expected.extend(struct.pack('<IIIIQ',*want))
  assert actual==expected and H(actual)==EXPECTED
  out={'scope':'only freshly produced O2 object after complete independent new three-component audit; original rejected object unexecuted','native_rows':sum(counts.values()),'native_status_counts':counts,'expected_sha':H(expected),'actual_sha':H(actual),'temporary_link_sha':libsha,'new_machine_audit_sha':H(a.audit.read_bytes())}
  with a.output.open('x')as f:json.dump(out,f,indent=2)
  print(json.dumps(out,indent=2))
if __name__=='__main__':main()
