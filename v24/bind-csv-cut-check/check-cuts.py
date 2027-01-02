#!/usr/bin/env python3
"""Exact ordinary CSV batch library, all cut points of tiny independent fixtures."""
import argparse,base64,csv,gzip,hashlib,io,json,os,pathlib,subprocess
P=pathlib.Path
HERE=P(__file__).resolve().parent
LOCK={'schema':'bind-library-lock-v1','packages':[{'id':'Bind.Bytes.Pure','version':'1','sha256':'f82dce53c0c38d23df7c6396e5d692cc572b3f24e3558d4d8230c8094d90e03f'},{'id':'Bind.CSV.Stream.Portable','version':'2','sha256':'cffbbe2c47f3e3b80ae1cce0a3fc8057ea9055323fd1396fef0b23db208fbd6a'},{'id':'Bind.UTF8.Portable','version':'1','sha256':'974c0a376ec1694fc109f9e5f9a46da3e369e1796cd0849cc9aee7df4f31d437'}]}
H=lambda b:hashlib.sha256(b).hexdigest()
C=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def cases():
 raw='a,"é""B\r\nC",\r\nx,y,z'.encode()
 expected={'case':'Ok','value':list(csv.reader(io.StringIO(raw.decode(),newline=''),strict=True))}
 for i in range(len(raw)+1):yield 'valid-cut-'+str(i),[list(raw[:i]),list(raw[i:])],expected
 yield 'one-byte-with-empty',[[v]for v in raw]+[[]],expected
 yield 'intercalated-empty',[c for v in raw for c in ([],[v])],expected
 # The first complete row must never leak through when an invalid quote later
 # occurs. Absolute offset 6 from explicit fixture; error chunk identifies cut.
 invalid=b'a,b\r\nx"y,z'
 def err(chunk,phase,kind,value):return {'case':'Error','value':{'case':'Stream','value':{'chunk':chunk,'phase':phase,'error':{'case':kind,'value':value}}}}
 for i in range(len(invalid)+1):yield 'invalid-cut-'+str(i),[list(invalid[:i]),list(invalid[i:])],err(0 if i>6 else 1,'feed','UnexpectedQuote',{'offset':6})
 yield 'unterminated-after-valid',[[97,10],[34,98]],err(2,'finish','UnterminatedQuote',{'offset':4,'opening':2})
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--bind',required=True);p.add_argument('--core',required=True);p.add_argument('--package',required=True);p.add_argument('--library-dir',required=True);p.add_argument('--receipt',required=True);a=p.parse_args()
 cli=P(a.bind).resolve();core=P(a.core).resolve();package=P(a.package).resolve();lib=P(a.library_dir).resolve();receipt=P(a.receipt).absolute()
 if receipt.exists():raise ValueError('choose absent new receipt')
 if json.loads((HERE/'csv.lock.json').read_bytes())!=LOCK:raise ValueError('exact dependency lock differs')
 for row in LOCK['packages']:
  raw=(lib/(row['id']+'@'+row['version']+'.json')).read_bytes()
  if H(C(json.loads(raw)))!=row['sha256']:raise ValueError('locked dependency differs')
 if H(core.read_bytes())!='5799c3b6dd7eceedf05dccba62e07274b53b18f45157607bb8a62f3d87613a01':raise ValueError('exact previously verified local core required')
 if H(cli.read_bytes())!='0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd':raise ValueError('exact 521 CLI required')
 env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
 count=0
 with gzip.open(receipt,'wt',encoding='utf-8')as f:
  for tag,chunks,expected in cases():
   z=subprocess.run([str(cli),'run','--package',str(package),'--package-entry','parse','--library-dir',str(lib),'--library-lock',str(HERE/'csv.lock.json'),'--core',str(core),'--core-sha256',H(core.read_bytes()),'--args',json.dumps({'chunks':chunks})],env=env,capture_output=True,timeout=120);r=json.loads(z.stdout);v=r.get('core',{})
   match=z.returncode==0 and r.get('ok')is True and v.get('value')==expected and v.get('effect_mask')==0 and v.get('independent_transport_verified')is True
   rec={'case':tag,'expected':expected,'actual':v.get('value'),'match':match,'rc':z.returncode,'stdout_sha256':H(z.stdout),'stderr_sha256':H(z.stderr),'stdout':base64.b64encode(z.stdout).decode(),'stderr':base64.b64encode(z.stderr).decode(),'checked_ir_sha256':v.get('checked_ir_sha256')}
   f.write(json.dumps(rec,ensure_ascii=False,separators=(',',':'))+'\n');f.flush()
   print(tag,match,flush=True)
   if not match:raise ValueError(rec)
   count+=1
 print('PASS',count)
