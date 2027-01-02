#!/usr/bin/env python3
"""Run ordinary attested detached LLVM levels for exact public settlement fixture.
This source-only test does not install/register a tool or edit accepted graphs.
"""
import argparse,ctypes as c,hashlib,json,os,shutil,signal,struct,subprocess,time
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
sha=lambda p:H(p.read_bytes())
SOURCE='552eeb4e7b52a59427982dcc1e2f2003e25ad11d7f1ca76d1094337981951182'
IR='cb39613297ecc2d1ec74b9b041c61f12041b6b82878c0432525185759208f62f'
CLI='1bb5cb40b4d868d08f922841f5b29b10e33b1f4bcb09110fd5ba44f19932d023'
SYMBOL='bind_a75c433ab2ae1daf8b032d38'
LO,HI=-(1<<31),(1<<31)-1
SENT=0x1122334455667788
def model(a):
 n,q,unit,rebate=a;t=6;total=0
 for j in range(n):
  t+=4+4+3+3;gross=q*unit
  if not LO<=gross<=HI:return t,1,0,'product'
  t+=1+4+3;net=gross-rebate
  if not LO<=net<=HI:return t,1,0,'rebate'
  t+=1+3+6+(3 if net<0 else 0)+2+1+4;total+=max(0,net)
  if not LO<=total<=HI:return t,1,0,'total'
  t+=4+5
  if j+1<n:
   t+=3;q+=1
   if not LO<=q<=HI:return t,1,0,'quantity'
   t+=3
  else:t+=1
 return t+4+2,0,total&0xffffffff,None
def matrix():
 # Independent mathematical inputs include all four overflow sites, zero,
 # negative credit, normal loop, and final-budget exact boundary.
 inputs=[(0,-3,-2,-2),(1,0,2,1),(1,7,3,2),(5,7,3,2),(1,-7,3,2),(2,-1,-2,0),
 (1,LO,-1,0),(1,LO,0,LO),(1,LO,1,1),(1,HI,1,-1),(1,HI,2,0),
 (2,1,800000000,0),(2,1,HI,0),(2,HI,0,0),(2,HI,1,0),(3,0,HI,0),
 (20,-9,3,5),(32,17,5,11)]
 rows=[];stages=set()
 for i,a in enumerate(inputs):
  ticks,status,value,stage=model(a);stages.add(stage)
  args=(a[0],a[1]&0xffffffff,a[3]&0xffffffff,a[2]&0xffffffff)
  for fuel in sorted({0,1,max(0,ticks-2),ticks-1,ticks,ticks+1,15000000}):
   rc=2 if fuel<ticks else status
   rows.append((args,(i,fuel,rc,fuel-min(fuel,ticks),value if rc==0 else SENT)))
 assert stages=={None,'product','rebate','total','quantity'}
 for j in range(3):
  args=[0,0,0,0];args[j+1]=1<<32;rows.append((args,(len(inputs)+j,15000000,3,15000000,SENT)))
 return rows
def native(lib,rows):
 f=getattr(c.CDLL(str(lib)),SYMBOL)
 f.argtypes=[c.POINTER(c.c_uint64),c.POINTER(c.c_uint32),*[c.c_uint64]*4];f.restype=c.c_uint32
 out=bytearray()
 for args,(i,fuel,rc,left,value)in rows:
  # Adjacent words are caller canaries; no use of invalid pointers.
  a=(c.c_uint64*3)(0xAA11,SENT,0xBB22);b=(c.c_uint32*3)(0xCC33,fuel,0xDD44)
  x=c.cast(c.byref(a,8),c.POINTER(c.c_uint64));y=c.cast(c.byref(b,4),c.POINTER(c.c_uint32))
  z=f(x,y,*args);got=(i,fuel,z,b[1],a[1])
  assert got==(i,fuel,rc,left,value) and (a[0],a[2],b[0],b[2])==(0xAA11,0xBB22,0xCC33,0xDD44),(lib,got,(i,fuel,rc,left,value))
  out.extend(struct.pack('<IIIIQ',*got))
 return bytes(out)
def main():
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
 for name in ('cli','source','attestation','output','existing-o0','existing-o2'):p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--attestation-sha256',required=True);p.add_argument('--max-task-bytes',type=int);p.add_argument('--task-root',type=Path);p.add_argument('--min-free-bytes',type=int,default=0);a=p.parse_args()
 assert sha(a.cli)==CLI and sha(a.source)==SOURCE and sha(a.attestation)==a.attestation_sha256
 assert a.output.is_absolute() and a.output.resolve()==a.output and a.output.is_dir()
 def space():
  assert shutil.disk_usage(a.output).free>=a.min_free_bytes,'disk below preflight floor'
  if a.task_root:assert int(subprocess.check_output(['du','-s','-B1',str(a.task_root)]).split()[0])<=a.max_task_bytes,'task byte limit'
 def run(name,args):
  space();start=time.perf_counter()
  with (a.output/(name+'.stdout')).open('xb')as so,(a.output/(name+'.stderr')).open('xb')as se:
   proc=subprocess.Popen(list(map(str,args)),env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','TMPDIR':str(a.output)},stdout=so,stderr=se,start_new_session=True)
   try:
    while proc.poll()is None:
     time.sleep(.10);space()
     if time.perf_counter()-start>90:raise TimeoutError(name)
   except BaseException:os.killpg(proc.pid,signal.SIGTERM);proc.wait(timeout=5);raise
  assert proc.returncode==0,(name,proc.returncode)
  space();return time.perf_counter()-start
 objects={'0':a.existing_o0,'2':a.existing_o2};rows=matrix();expected=b''.join(struct.pack('<IIIIQ',*x)for _,x in rows);result=[]
 for lev in ('1','3','s'):
  out=a.output/f'new-O{lev}.o';t=run(f'compile-O{lev}',[a.cli,'project','source-local','compile','--source',a.source,'--attestation',a.attestation,'--attestation-sha256',a.attestation_sha256,'-O',lev,'--target','x86_64','-o',out])
  r=json.loads((a.output/f'compile-O{lev}.stdout').read_text())
  assert r['ok']is True and r['checked_ir_sha256']==IR and r['object_sha256']==sha(out) and r['optimization']=='O'+lev and r['local_source_authority']is False and r['approval_granted']is False
  objects[lev]=out;print('compiled',lev,t,flush=True)
 for lev in ('0','1','2','3','s'):
  obj=objects[lev];m=json.loads(Path(str(obj)+'.manifest.json').read_text())
  o=m['object'];assert m['checked_ir_sha256']==IR and o['object_sha256']==sha(obj) and o['no_undefined'] and o['nonexecutable_stack'] and o['machine_stack_proof']['object_sha256']==sha(obj) and all(x['verified_before_after'] is True for x in m['build']['builds'])
  lib=a.output/f'linked-O{lev}.so';run(f'link-O{lev}', ['/usr/bin/gcc','-shared','-Wl,-z,noexecstack','-o',lib,obj])
  got=native(lib,rows);assert got==expected
  r={'level':'O'+lev,'text_bytes':o['text_bytes'],'object_bytes':obj.stat().st_size,'functions':len(o['functions']),'machine_stack_max':o['machine_stack_proof']['maximum_bytes_including_root_return'],'rows':len(rows),'status_counts':{str(k):sum(x[1][2]==k for x in rows)for k in (0,1,2,3)},'actual_sha':H(got),'expected_sha':H(expected),'object_sha':sha(obj)}
  result.append(r);print(json.dumps(r),flush=True);space()
 (a.output/'FIVE-LEVELS-GO.json').write_text(json.dumps({'scope':'actual independent source-only unified524 detached LLVM objects; exact public settlement source; finite aligned nonoverlap carrier ABI, no registration or universal performance claim','records':result},indent=2));space()
if __name__=='__main__':main()
