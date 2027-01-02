"""Independent deterministic prefix/marker oracle for actual C and Bind core routes."""
import pathlib,sys,subprocess,json,random,concurrent.futures,os
P=pathlib.Path;kit,out,temp=map(P,sys.argv[1:4]);core=kit/'bind-v37-flow-fix/bind-core-flow-fix';env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
r=random.Random(31)
xs=[b'',*map(lambda n:bytes([n]),range(256)),b'\xff\xc8\x64',b'\x63\x64\xfe\xff\xfe',bytes(range(64)),bytes([100]*64),bytes([254]*64)]
for i in range(64):
 b=bytearray(r.randrange(255)for _ in range(64));b[i]=255;xs.append(bytes(b))
for n in range(65):xs.append(r.randbytes(n))
def expected(b):return sum(x if x>=100 else 1 for x in b.split(b'\xff',1)[0])
inp=''.join(' '.join(map(str,[len(b),*b]))+'\n'for b in xs).encode();exp=''.join(str(expected(b))+'\n'for b in xs).encode()
for mode in ('gcc','ubsan'):
 q=subprocess.run([str(temp/(mode+'.elf'))],input=inp,capture_output=True,env=env,timeout=20);assert q.returncode==0 and q.stdout==exp and not q.stderr
def args(b,init=None):return json.dumps({'bytes':[{'type':{'kind':'int','bits':8,'signed':False},'bits_hex':f'{x:02x}'}for x in b],'initialized':[True]*len(b)if init is None else init},separators=(',',':'))
def call(op,fn,a,ok=True):
 q=subprocess.run([str(core),op,str(out/fn),'--args',a],capture_output=True,env=env,timeout=20);z=json.loads(q.stdout);assert (q.returncode==0)==ok and z['ok']==ok and not q.stderr,z;return z
routes=[('run','wire.json'),('run-ir','ir.json')]
def run(b):
 results=[]
 for op,fn in routes:
  z=call(op,fn,args(b));assert int(z['value']['bits_hex'],16)==expected(b) and z['effect_mask']==0;results.append((z['value']['bits_hex'],z['steps']))
 assert results[0]==results[1]
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as ex:list(ex.map(run,xs))
control=[]
for op,fn in routes:
 z=call(op,fn,args(bytes([100,255,200]),[True,True,False]));assert int(z['value']['bits_hex'],16)==100;control.append({'case':'uninitialized-suffix-not-read','route':op,'value':100})
 for label,b,init in [('marker-itself-uninitialized',bytes([100,255,200]),[True,False,True]),('read-before-marker-uninitialized',bytes([100,255,200]),[False,True,True]),('overcapacity',bytes([255]*65),[True]*65)]:
  z=call(op,fn,args(b,init),False);assert z['code']=='E_BOUNDS';control.append({'case':label,'route':op,'code':z['code']})
print(json.dumps({'actual_original_c_ubsan_calls':2*len(xs),'actual_bind_source_ir_calls':2*len(xs),'cases':len(xs),'source_ir_value_steps_exact':True,'early_controls':control},sort_keys=True))
