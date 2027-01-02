"""Finite independent C/UBSan/Bind source/IR regression for the three private functions."""
import pathlib,sys,json,gzip,subprocess,random
P=pathlib.Path;K,S,T=map(P,sys.argv[1:]);C=K/'bind-v37-flow-fix/bind-core-flow-fix'
rng=random.Random(971);xs=[b'',b'\xff',b'\xff\xff',*(bytes((1,2,v))for v in range(256)),*[rng.randbytes(n)for n in range(65)]]
exp=[0 if len(b)<3 else 3*(b[2]+1)for b in xs]
inp=''.join(' '.join(map(str,[len(b),*b]))+'\n'for b in xs).encode();out=''.join(str(v)+'\n'for v in exp).encode()
for m in ('gcc','ubsan'):
 p=subprocess.run([str(T/m)],input=inp,capture_output=True,timeout=10);assert p.returncode==0 and not p.stderr and p.stdout==out
steps=[]
def args(b,i):return json.dumps({'bytes':[{'type':{'kind':'int','bits':8,'signed':False},'bits_hex':f'{x:02x}'}for x in b],'initialized':i})
for mode,n in [('run','wire.json'),('run-ir','ir.json')]:
 p=S/n;restored=False
 if not p.exists():
  z=S/(n+'.gz');raw=gzip.decompress(z.read_bytes());p.write_bytes(raw);restored=True
 row=[]
 for b,e in zip(xs,exp):
  q=subprocess.run([str(C),mode,str(p),'--args',args(b,[True]*len(b))],capture_output=True,timeout=10);z=json.loads(q.stdout);assert q.returncode==0 and not q.stderr and z['effect_mask']==0 and int(z['value']['bits_hex'],16)==e
  row.append(z['steps'])
 for init,e in [([False,False],0),([False,False,True],9),([True,True,False],None)]:
  q=subprocess.run([str(C),mode,str(p),'--args',args([2]*len(init),init)],capture_output=True,timeout=10);z=json.loads(q.stdout)
  if e is None:assert q.returncode and z['code']=='E_BOUNDS'
  else:assert q.returncode==0 and int(z['value']['bits_hex'],16)==e
 steps.append(row)
 # Only remove the successful, byte-verified temporary decompression; compressed original retained.
 if restored:
  assert p.read_bytes()==gzip.decompress((S/(n+'.gz')).read_bytes());p.unlink()
assert steps[0]==steps[1]
print(json.dumps({'cases':len(xs),'actual_c_ubsan_calls':2*len(xs),'actual_source_ir_calls':2*len(xs),'independent_oracle':True,'steps_equal':True,'unread_uninit_success':4,'read_uninit_refusal':2}))
