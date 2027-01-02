"""Independent bounded constant offset C/UBSan/Bind source and IR comparison."""
import pathlib,sys,json,subprocess,random
P=pathlib.Path;K,S,T=map(P,sys.argv[1:]);C=K/'bind-v37-flow-fix/bind-core-flow-fix'
rng=random.Random(991)
xs=[b'',b'\xff',b'\xff\xff',*(bytes((x,0,255-x))for x in range(256)),*[rng.randbytes(n)for n in range(65)]]
expect=[0 if len(b)<3 else b[0]+b[2]for b in xs]
exp=''.join(str(e)+'\n'for e in expect).encode()
inp=''.join(' '.join(map(str,[len(b),*b]))+'\n'for b in xs).encode()
for m in ('gcc','ubsan'):
 p=subprocess.run([str(T/m)],input=inp,capture_output=True,timeout=10);assert p.returncode==0 and not p.stderr and p.stdout==exp
def args(b,i):return json.dumps({'bytes':[{'type':{'kind':'int','bits':8,'signed':False},'bits_hex':f'{v:02x}'}for v in b],'initialized':i})
routes=[('run','wire.json'),('run-ir','ir.json')]
for b,e in zip(xs,expect):
 steps=[]
 for mode,f in routes:
  p=subprocess.run([str(C),mode,str(S/f),'--args',args(b,[True]*len(b))],capture_output=True,timeout=10);z=json.loads(p.stdout);assert p.returncode==0 and not p.stderr and int(z['value']['bits_hex'],16)==e and z['effect_mask']==0
  steps.append(z['steps'])
 assert steps[0]==steps[1]
for mode,f in routes:
 for i,e in [([False,False],0),([True,False,True],4),([False,True,True],None),([True,True,False],None)]:
  p=subprocess.run([str(C),mode,str(S/f),'--args',args([2]*len(i),i)],capture_output=True,timeout=10);z=json.loads(p.stdout)
  if e is None:assert p.returncode and z['code']=='E_BOUNDS'
  else:assert p.returncode==0 and int(z['value']['bits_hex'],16)==e
print(json.dumps({'cases':len(xs),'actual_c_ubsan_calls':2*len(xs),'actual_source_ir_calls':2*len(xs),'independent_oracle':True,'steps_equal':True,'unread_uninit_success':4,'read_uninit_reject':4},sort_keys=True))
