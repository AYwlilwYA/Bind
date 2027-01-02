"""Actual Bind source/IR regression against independent private helper business result."""
import pathlib,sys,json,subprocess,random
P=pathlib.Path;K,S=map(P,sys.argv[1:]);C=K/'bind-v37-flow-fix/bind-core-flow-fix'
rng=random.Random(444);xs=[b'',b'\xff',b'\xff\xff',*(bytes((1,2,v))for v in range(256)),*[rng.randbytes(n)for n in range(65)]]
steps=[]
for mode,n in [('run','wire.json'),('run-ir','ir.json')]:
 row=[]
 for b in xs:
  a=json.dumps({'bytes':[{'type':{'kind':'int','bits':8,'signed':False},'bits_hex':f'{x:02x}'}for x in b],'initialized':[True]*len(b)})
  q=subprocess.run([str(C),mode,str(S/n),'--args',a],capture_output=True,timeout=10);z=json.loads(q.stdout);assert q.returncode==0 and not q.stderr and z['effect_mask']==0 and int(z['value']['bits_hex'],16)==(0 if len(b)<3 else 3*b[2]+1)
  row.append(z['steps'])
 for init,e in [([False,False],0),([False,False,True],7),([True,True,False],None)]:
  a=json.dumps({'bytes':[{'type':{'kind':'int','bits':8,'signed':False},'bits_hex':'02'}for _ in init],'initialized':init})
  q=subprocess.run([str(C),mode,str(S/n),'--args',a],capture_output=True,timeout=10);z=json.loads(q.stdout)
  if e is None:assert q.returncode and z['code']=='E_BOUNDS'
  else:assert q.returncode==0 and int(z['value']['bits_hex'],16)==e
 steps.append(row)
assert steps[0]==steps[1]
print(json.dumps({'cases':len(xs),'actual_source_ir_calls':2*len(xs),'steps_equal':True,'independent_oracle':True,'unread_uninit_success':4,'read_uninit_refusal':2}))
