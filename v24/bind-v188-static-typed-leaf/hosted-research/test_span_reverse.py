"""Actual reverse C and original C against independent finite oracle, accepted graph IR."""
import sys,pathlib,json,subprocess,os,random,concurrent.futures
P=pathlib.Path;kit,cdir,mode,temp=P(sys.argv[1]),P(sys.argv[2]),sys.argv[3],P(sys.argv[4]);core=kit/'bind-v37-flow-fix/bind-core-flow-fix';env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
need=lambda x,m:None if x else (_ for _ in ()).throw(AssertionError(m))
def invoke(a,ok=True):
 p=subprocess.run([str(core),*map(str,a)],capture_output=True,env=env,timeout=20);z=json.loads(p.stdout)
 need((p.returncode==0)==ok and z['ok']==ok and not p.stderr,z);return z
tr=invoke(['translate',cdir/'flat.json']);ip=temp/'checked-ir.json';ip.write_text(json.dumps(tr['ir'],sort_keys=True,separators=(',',':')));ck=invoke(['check-ir',ip])
rec=json.loads((cdir/'receipt.json').read_text());need(ck['checked_ir_sha256']==rec['actual_checked_ir_sha256'],'exact accepted graph IR')
if mode=='tally':
 r=random.Random(429);xs=[b'',*map(lambda n:bytes([n]),range(256)),bytes(range(64)),bytes([255]*64),bytes([31]*64),bytes([219]*64)]
 for n in range(65):xs.append(r.randbytes(n))
 def oracle(b):return sum(x for x in b if 11<=x<=31 or 201<=x<=219)
else:
 need(mode=='early','fixture mode');r=random.Random(31);xs=[b'',*map(lambda n:bytes([n]),range(256)),b'\xff\xc8\x64',b'\x63\x64\xfe\xff\xfe',bytes(range(64)),bytes([100]*64),bytes([254]*64)]
 for i in range(64):
  b=bytearray(r.randrange(255)for _ in range(64));b[i]=255;xs.append(bytes(b))
 for n in range(65):xs.append(r.randbytes(n))
 def oracle(b):return sum(x if x>=100 else 1 for x in b.split(b'\xff',1)[0])
inp=''.join(' '.join(map(str,[len(b),*b]))+'\n'for b in xs).encode();exp=''.join(str(oracle(b))+'\n'for b in xs).encode()
for m in ('gcc','ubsan'):
 q=subprocess.run([str(temp/('original-'+m))],input=inp,capture_output=True,env=env,timeout=20);need(q.returncode==0 and q.stdout==exp and not q.stderr,'actual original C oracle mismatch')
def args(b,init=None):
 return json.dumps({'bytes':[{'type':{'kind':'int','bits':8,'signed':False},'bits_hex':f'{x:02x}'}for x in b],'initialized':[True]*len(b)if init is None else init},separators=(',',':'))
def ccall(m,bits,init,expect=None,code=None):
 q=subprocess.run([str(temp/('derived-'+m)),bits,init],capture_output=True,env=env,timeout=10)
 if code is None:need(q.returncode==0 and not q.stderr and q.stdout==str(expect).encode()+b'\n',(q,expect))
 else:need(q.returncode==70 and q.stderr==code.encode()+b'\n' and not q.stdout,(q,code))
def run(b):
 e=oracle(b);rr=[]
 for op,fn in [('run',cdir/'flat.json'),('run-ir',ip)]:
  z=invoke([op,fn,'--args',args(b)]);need(int(z['value']['bits_hex'],16)==e and z['effect_mask']==0,(b,z))
  rr.append((z['value']['bits_hex'],z['steps']))
 need(rr[0]==rr[1],'source/IR step mismatch')
 for m in ('gcc','ubsan'):ccall(m,b.hex(),'1'*len(b),e)
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as ex:list(ex.map(run,xs))
controls=[]
for m in ('gcc','ubsan'):
 for label,hexv,init,code in [('too-long','00'*65,'1'*65,'E_BOUNDS'),('metadata-length','00','','E_BOUNDS'),('uninitialized','00','0','E_BOUNDS'),('bad-hex','zz','1','E_TYPE'),('odd-hex','0','1','E_TYPE'),('bad-init-bit','00','x','E_TYPE'),('value-cap','00'*1025,'1'*1025,'E_BOUNDS')]:
  ccall(m,hexv,init,code=code);controls.append([m,label,code])
 if mode=='early':
  ccall(m,'64ffc8','110',expect=100);controls.append([m,'suffix-uninitialized-not-read',100])
  ccall(m,'64ffc8','101',code='E_BOUNDS');controls.append([m,'marker-uninitialized','E_BOUNDS'])
print(json.dumps({'mode':mode,'cases':len(xs),'actual_original_c_ubsan_calls':2*len(xs),'actual_accepted_graph_source_ir_calls':2*len(xs),'actual_derived_c_ubsan_calls':2*len(xs),'source_ir_value_steps_exact':True,'actual_cli_controls':controls,'checked_ir_sha256':rec['actual_checked_ir_sha256']},sort_keys=True))
