"""Full actual generated-C business graph reimport: original C, generated C, old/new graph.
Independent finite domain oracle; no old graph used to construct the new graph.
"""
import pathlib,sys,json,subprocess,os,random,concurrent.futures
P=pathlib.Path;kit,new,old,mode,ctemp= P(sys.argv[1]),P(sys.argv[2]),P(sys.argv[3]),sys.argv[4],P(sys.argv[5]);core=kit/'bind-v37-flow-fix/bind-core-flow-fix';env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
def invoke(a,ok=True):
 q=subprocess.run([str(core),*map(str,a)],capture_output=True,env=env,timeout=40);z=json.loads(q.stdout)
 assert (q.returncode==0)==ok and z['ok']==ok and not q.stderr,z
 return z
if mode=='tally':
 r=random.Random(429);xs=[b'',*map(lambda n:bytes([n]),range(256)),bytes(range(64)),bytes([255]*64),bytes([31]*64),bytes([219]*64)]
 for n in range(65):xs.append(r.randbytes(n))
 def oracle(b):return sum(x for x in b if 11<=x<=31 or 201<=x<=219)
else:
 assert mode=='early';r=random.Random(31);xs=[b'',*map(lambda n:bytes([n]),range(256)),b'\xff\xc8\x64',b'\x63\x64\xfe\xff\xfe',bytes(range(64)),bytes([100]*64),bytes([254]*64)]
 for i in range(64):
  b=bytearray(r.randrange(255)for _ in range(64));b[i]=255;xs.append(bytes(b))
 for n in range(65):xs.append(r.randbytes(n))
 def oracle(b):return sum(x if x>=100 else 1 for x in b.split(b'\xff',1)[0])
inp=''.join(' '.join(map(str,[len(b),*b]))+'\n'for b in xs).encode();exp=''.join(str(oracle(b))+'\n'for b in xs).encode()
for m in ('gcc','ubsan'):
 q=subprocess.run([str(ctemp/('original-'+m))],input=inp,capture_output=True,env=env,timeout=20);assert q.returncode==0 and q.stdout==exp and not q.stderr
def args(b,init=None):return json.dumps({'bytes':[{'type':{'kind':'int','bits':8,'signed':False},'bits_hex':f'{x:02x}'}for x in b],'initialized':[True]*len(b)if init is None else init},separators=(',',':'))
oldir=ctemp/'checked-ir.json'
def cvalue(n,b,init,e=None,code=None):
 q=subprocess.run([str(ctemp/('derived-'+n)),b.hex(),''.join('1'if z else'0'for z in init)],capture_output=True,env=env,timeout=15)
 if code:assert q.returncode==70 and q.stderr==code.encode()+b'\n'and not q.stdout,(q,code)
 else:assert q.returncode==0 and not q.stderr and q.stdout==str(e).encode()+b'\n',(q,e)
def run(b):
 e=oracle(b);a=args(b);rr=[]
 for op,p in [('run',new/'graph.json'),('run-ir',new/'ir.json')]:
  z=invoke([op,p,'--args',a,'--budget','5000000']);assert int(z['value']['bits_hex'],16)==e and z['effect_mask']==0,(mode,b,z);rr.append((z['value']['bits_hex'],z['steps']))
 assert rr[0]==rr[1]
 for op,p in [('run',old/'flat.json'),('run-ir',oldir)]:
  z=invoke([op,p,'--args',a,'--budget','5000000']);assert int(z['value']['bits_hex'],16)==e
 for m in ('gcc','ubsan'):cvalue(m,b,[True]*len(b),e)
 return rr[0][1]
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as ex:steps=list(ex.map(run,xs))
controls=[]
for label,b,init in [('too-long',bytes(65),[True]*65),('length-mismatch',b'\0',[]),('uninitialized',b'\0',[False])]+([('marker-uninitialized',b'd\xff\xc8',[True,False,True]),('prefix-uninitialized',b'd\xff\xc8',[False,True,True])]if mode=='early'else[]):
 for op,p in [('run',new/'graph.json'),('run-ir',new/'ir.json'),('run',old/'flat.json'),('run-ir',oldir)]:
  z=invoke([op,p,'--args',args(b,init),'--budget','5000000'],False);assert z['code']=='E_BOUNDS',(label,z);controls.append([label,op,p.parent.name,z['code']])
 for m in ('gcc','ubsan'):cvalue(m,b,init,code='E_BOUNDS')
if mode=='early':
 b=b'd\xff\xc8';init=[True,True,False]
 for op,p in [('run',new/'graph.json'),('run-ir',new/'ir.json'),('run',old/'flat.json'),('run-ir',oldir)]:
  z=invoke([op,p,'--args',args(b,init),'--budget','5000000']);assert int(z['value']['bits_hex'],16)==100;controls.append(['uninitialized-suffix-not-read',op,p.parent.name,100])
 for m in ('gcc','ubsan'):cvalue(m,b,init,e=100)
for op,p in [('run',new/'graph.json'),('run-ir',new/'ir.json')]:
 z=invoke([op,p,'--args','{"bytes":[{"type":{"kind":"int","bits":64,"signed":false},"bits_hex":"0000000000000000"}],"initialized":[true]}','--budget','5000000'],False);assert z['code']=='E_TYPE';controls.append(['wrong-type',op,p.parent.name,'E_TYPE'])
print(json.dumps({'mode':mode,'cases':len(xs),'actual_original_C_gcc_ubsan':2*len(xs),'actual_generated_C_gcc_ubsan':2*len(xs),'actual_old_graph_source_ir':2*len(xs),'actual_new_reimport_source_ir':2*len(xs),'new_source_ir_steps_exact':True,'max_new_steps':max(steps),'actual_controls':controls},sort_keys=True))
