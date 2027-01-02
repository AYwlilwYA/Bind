"""Finite actual C/UBSan/Bind source and IR comparisons, independent Python expectation."""
import subprocess,sys,pathlib,random,json,os
P=pathlib.Path;kit,out,T=map(P,sys.argv[1:]);core=kit/'bind-v37-flow-fix/bind-core-flow-fix'
rng=random.Random(75021)
xs=[b'',*(bytes((v,)) for v in range(256)),bytes(range(64)),bytes([255])*64,*[rng.randbytes(i) for i in range(2,65)]]
# Independent arithmetic oracle: shifts are multiplication/division and XOR disjoint high/low bit fields.
expect=[sum(x*137438953472+x//4 for x in b)%(2**64) for b in xs]
inp=''.join(' '.join(map(str,[len(b),*b]))+'\n' for b in xs).encode();exp=''.join(str(v)+'\n' for v in expect).encode()
for mode in ('gcc','ubsan'):
 r=subprocess.run([str(T/mode)],input=inp,capture_output=True,timeout=20)
 assert r.returncode==0 and not r.stderr and r.stdout==exp,(mode,r.returncode,r.stderr)
def enc(b,init=None):return json.dumps({'bytes':[{'type':{'kind':'int','bits':8,'signed':False},'bits_hex':f'{v:02x}'} for v in b],'initialized':[True]*len(b) if init is None else init},separators=(',',':'))
def run(mode,f,a,err=None):
 r=subprocess.run([str(core),mode,str(out/f),'--args',a],capture_output=True,timeout=20,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
 z=json.loads(r.stdout)
 if err:assert r.returncode and z['ok'] is False and z['code']==err and not r.stderr
 else:assert r.returncode==0 and z['ok'] and not r.stderr and z['effect_mask']==0
 return z
routes=[('run','wire.json'),('run-ir','ir.json')]
for b,e in zip(xs,expect):
 r=[run(m,f,enc(b)) for m,f in routes]
 assert all(int(z['value']['bits_hex'],16)==e for z in r) and r[0]['steps']==r[1]['steps']
errors=[]
for label,b,init in [('overbound',[1]*65,None),('metadata',[1],[]),('uninit',[1],[False])]:
 for m,f in routes:
  run(m,f,enc(b,init),'E_BOUNDS');errors.append([label,m,'E_BOUNDS'])
for m,f in routes:
 a=json.dumps({'bytes':[{'type':{'kind':'int','bits':64,'signed':False},'bits_hex':'0000000000000000'}],'initialized':[True]})
 run(m,f,a,'E_TYPE');errors.append(['wrong-type',m,'E_TYPE'])
print(json.dumps({'input_cases':len(xs),'actual_c_ubsan':2*len(xs),'actual_bind_source_ir':2*len(xs),'all_equal_independent_oracle':True,'source_ir_steps_equal':True,'runtime_refusals':errors},sort_keys=True))
