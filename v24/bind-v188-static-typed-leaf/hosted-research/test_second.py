"""Independent C reference and bounded value-span research regression. No business admission."""
import subprocess,sys,pathlib,random,json,concurrent.futures,os
P=pathlib.Path;kit,out,temp=map(P,sys.argv[1:4]);core=kit/'bind-v37-flow-fix/bind-core-flow-fix';r=random.Random(429)
xs=[b'',*map(lambda n:bytes([n]),range(256)),bytes(range(64)),bytes([255]*64),bytes([31]*64),bytes([219]*64)]
for n in range(65):xs.append(r.randbytes(n))
expected=[sum(x for x in b if 11<=x<=31 or 201<=x<=219)for b in xs]
inp=''.join(' '.join(map(str,[len(x),*x]))+'\n'for x in xs).encode();exp=''.join(str(x)+'\n'for x in expected).encode()
env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
for mode in ('gcc','ubsan'):
    q=subprocess.run([str(temp/(mode+'.elf'))],input=inp,capture_output=True,timeout=20,env=env)
    assert q.returncode==0 and q.stdout==exp and not q.stderr
def invoke(args,success=True):
    p=subprocess.run([str(core),*map(str,args)],capture_output=True,timeout=20,env=env);z=json.loads(p.stdout)
    assert (p.returncode==0)==success and z['ok']==success and not p.stderr,z
    return z
def encode(bs,init=None):
    return json.dumps({'bytes':[{'type':{'kind':'int','bits':8,'signed':False},'bits_hex':f'{x:02x}'}for x in bs],'initialized':[True]*len(bs)if init is None else init},separators=(',',':'))
def run(case):
    b,e=case;a=encode(b);rr=[]
    for route,fn in [('run','wire.json'),('run-ir','ir.json')]:
        z=invoke([route,out/fn,'--args',a]);assert int(z['value']['bits_hex'],16)==e and z['effect_mask']==0
        rr.append((z['value']['bits_hex'],z['steps']))
    assert rr[0]==rr[1];return rr[0]
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as ex:rows=list(ex.map(run,zip(xs,expected)))
neg=[]
for label,bs,init in [('overbound',[0]*65,[True]*65),('mismatched-init',[0],[]),('uninitialized',[0],[False])]:
    for route,fn in [('run','wire.json'),('run-ir','ir.json')]:
        z=invoke([route,out/fn,'--args',encode(bs,init)],False);assert z['code']=='E_BOUNDS';neg.append([label,route,z['code']])
for route,fn in [('run','wire.json'),('run-ir','ir.json')]:
    z=invoke([route,out/fn,'--args','{"bytes":[{"type":{"kind":"int","bits":64,"signed":false},"bits_hex":"0000000000000000"}],"initialized":[true]}'],False);assert z['code']=='E_TYPE';neg.append(['wrong-type',route,z['code']])
print(json.dumps({'cases':len(xs),'original_c_ubsan_calls':2*len(xs),'actual_bind_source_ir_calls':2*len(xs),'source_ir_value_steps_exact':True,'actual_runtime_refusals':neg,'standards_preflight_only':True},sort_keys=True))
