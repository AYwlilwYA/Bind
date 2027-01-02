#!/usr/bin/env python3
"""Finite independent bool predicate verification for checked-IR research O2."""
import argparse,ctypes as c,hashlib,itertools,json,subprocess,struct
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
IR='e8d5c82a69c37218265e17b6158dea8b7a9cdb2e068358b4b4ea89d56e4eb280'
SOURCE='d25d5f45959b7574afd937fef495f2e10b62ec6095b8cb7fc3f145f064830f0d'
MASK=(1<<64)-1
SENT=0x1122334455667788
SYMBOL='bind_'+H(b'eligible')[:24]
def verify(core,source,ir,lib):
 assert H(source.read_bytes())==SOURCE and H(ir.read_bytes())==IR
 xs=[-(1<<63),-(1<<63)+1,-1,0,1,(1<<63)-2,(1<<63)-1]
 matrix=list(itertools.product(xs,repeat=2));vrows=[];rcount=0
 for j,(x,y)in enumerate(matrix):
  want=x<y
  for mode,p in (('run',source),('run-ir',ir)):
   for n in ([7,8]if j in (0,1,7,48)else [8]):
    q=subprocess.run([str(core),mode,str(p),'--args',json.dumps({'input':x,'limit':y}),'--budget',str(n),'--revision','1'],capture_output=True,timeout=10)
    a=json.loads(q.stdout);assert not q.stderr and a['independent_transport_verified'] and a['checked_ir_sha256']==IR
    assert a['steps']==n
    if n==8:assert q.returncode==0 and a['ok']is True and type(a['value'])is bool and a['value']==want
    else:assert q.returncode!=0 and a['ok']is False and a['code']=='E_BUDGET'
    vrows.append({'mode':mode,'input':x,'limit':y,'budget':n,'ok':a['ok'],'result':a.get('value'),'code':a.get('code'),'path':a.get('path'),'steps':a['steps'],'receipt_sha':H(q.stdout)})
 f=getattr(c.CDLL(str(lib)),SYMBOL)
 f.argtypes=[c.POINTER(c.c_uint64),c.POINTER(c.c_uint32),c.c_uint64,c.c_uint64];f.restype=c.c_uint32
 actual=bytearray();expected=bytearray()
 for j,(x,y)in enumerate(matrix):
  for budget in range(10):
   a=(c.c_uint64*3)(0xAA11,SENT,0xBB22);b=(c.c_uint32*3)(0xCC33,budget,0xDD44)
   out=c.cast(c.byref(a,8),c.POINTER(c.c_uint64));fuel=c.cast(c.byref(b,4),c.POINTER(c.c_uint32))
   st=f(out,fuel,x&MASK,y&MASK);want=(0,budget-8,int(x<y)) if budget>=8 else (2,0,SENT)
   got=(st,b[1],a[1]);assert got==want and (a[0],a[2],b[0],b[2])==(0xAA11,0xBB22,0xCC33,0xDD44)
   actual.extend(struct.pack('<IIIIQ',j,budget,*got));expected.extend(struct.pack('<IIIIQ',j,budget,*want));rcount+=1
 # Accessible aligned overlapping carrier locations: reject before any mutation.
 a=(c.c_uint64*2)(SENT,0x99AA);before=bytes(a)
 for offset in (0,4):
  assert f(c.cast(a,c.POINTER(c.c_uint64)),c.cast(c.byref(a,offset),c.POINTER(c.c_uint32)),0,1)==3 and bytes(a)==before
 assert actual==expected
 return {'scope':'original actual source and independent IR, plus isolated research O2 bool predicate ABI, no default/formal registration','source_ir_calls':len(vrows),'source_ir_rows':vrows,'native_rows':rcount,'native_invalid_overlap':2,'native_expected_sha':H(expected),'native_actual_sha':H(actual)}
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('core','source','ir','lib','output'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();result=verify(a.core,a.source,a.ir,a.lib)
 with a.output.open('x')as f:json.dump(result,f,indent=2)
 print(json.dumps({k:v for k,v in result.items()if k!='source_ir_rows'},indent=2))
if __name__=='__main__':main()
