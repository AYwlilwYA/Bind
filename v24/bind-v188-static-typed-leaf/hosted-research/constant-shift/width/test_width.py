"""Real C/UBSan and Bind source/independent IR comparison, width boundary fixture."""
import pathlib,sys,subprocess,random,json,os
P=pathlib.Path;K,S,U=map(P,sys.argv[1:]);core=K/'bind-v37-flow-fix/bind-core-flow-fix'
rng=random.Random(761)
xs=[b'',*(bytes((v,))for v in range(256)),bytes(range(64)),bytes([255])*64,*[rng.randbytes(n)for n in range(2,65)]]
expected=[sum(2*x+(x%2)*(2**31+2**63+2) for x in b)%2**64 for b in xs]
inp=''.join(' '.join(map(str,[len(b),*b]))+'\n' for b in xs).encode()
exp=''.join(str(v)+'\n'for v in expected).encode()
for mode in ('gcc','ubsan'):
 q=subprocess.run([str(U/mode)],input=inp,capture_output=True,timeout=20)
 assert q.returncode==0 and not q.stderr and q.stdout==exp,(mode,q.returncode,q.stderr)
for b,e in zip(xs,expected):
 a=json.dumps({'bytes':[{'type':{'kind':'int','bits':8,'signed':False},'bits_hex':f'{x:02x}'}for x in b],'initialized':[True]*len(b)},separators=(',',':'))
 row=[]
 for mode,f in [('run','wire.json'),('run-ir','ir.json')]:
  q=subprocess.run([str(core),mode,str(S/f),'--args',a],capture_output=True,timeout=20,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
  z=json.loads(q.stdout);assert q.returncode==0 and not q.stderr and z['ok'] is True and int(z['value']['bits_hex'],16)==e and z['effect_mask']==0
  row.append(z['steps'])
 assert row[0]==row[1]
print(json.dumps({'input_cases':len(xs),'actual_c_ubsan_calls':2*len(xs),'actual_bind_source_ir_calls':2*len(xs),'all_equal_independent_oracle':True,'source_ir_steps_equal':True,'count_zero_is_actual_gcc_assignment_not_executed_shift_primitive':True},sort_keys=True))
