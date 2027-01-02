#!/usr/bin/env python3
"""Independent expected split results, original actual CLI check + run."""
import argparse,base64,gzip,hashlib,json,os,pathlib,subprocess
P=pathlib.Path
HERE=P(__file__).resolve().parent
H=lambda b:hashlib.sha256(b).hexdigest()
PACKAGE='1779afcfa107c040cac5d5d82f8c0b36f593bb0c989a8eaa921a88ed23360484'
CORE='5799c3b6dd7eceedf05dccba62e07274b53b18f45157607bb8a62f3d87613a01'
CLI='0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd'
def cases():
 successes=[('',',',1),('hello',',',1),('a,,b,',',',4),('::a::::','::',4),('aaaaa','aa',3),('中🙂é🙂A','🙂',3),('é|é|É','|',3),('éé','é',2),('界'*1024,'x',1),(','*1023,',',1024),('a'+'🙂'*128+'b','🙂'*128,2)]
 for t,s,n in successes:yield {'text':t,'delimiter':s,'max_fields':n},{'case':'Ok','value':t.split(s)}
 def err(t,s,n,kind,actual,limit,at=-1):return {'text':t,'delimiter':s,'max_fields':n},{'case':'Error','value':{'kind':kind,'actual':actual,'limit':limit,'at':at}}
 yield err('a','',1,'EmptyDelimiter',0,1)
 yield err('x'*1025,',',1,'TextLimit',1025,1024)
 yield err('a','🙂'*129,2,'DelimiterLimit',129,128)
 yield err('a',',',0,'InvalidFieldLimit',0,1)
 yield err('a',',',1025,'InvalidFieldLimit',1025,1024)
 yield err('a::b::c','::',2,'FieldLimit',3,2,4)
 yield err('😀,é,',',',2,'FieldLimit',3,2,4)
 yield err(','*1024,',',1024,'FieldLimit',1025,1024,1023)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--bind',required=True);p.add_argument('--core',required=True);p.add_argument('--receipt',required=True);a=p.parse_args()
 cli=P(a.bind).resolve();core=P(a.core).resolve();receipt=P(a.receipt).absolute();package=HERE/'Bind.Text.Delimiter@1.json'
 if receipt.exists():raise ValueError('choose absent new receipt')
 if H(package.read_bytes())!=PACKAGE or H(cli.read_bytes())!=CLI or H(core.read_bytes())!=CORE or json.loads((HERE/'empty.lock.json').read_bytes())!={'packages':[],'schema':'bind-library-lock-v1'}:raise ValueError('exact measured source/tool/lock required')
 env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
 args=['--package',str(package),'--package-entry','split','--library-dir',str(HERE),'--library-lock',str(HERE/'empty.lock.json'),'--core',str(core),'--core-sha256',CORE]
 count=0
 with gzip.open(receipt,'wt',encoding='utf-8')as f:
  for tag,extra,expected in [('check',[],None)]+[(str(i),['--args',json.dumps(ar,ensure_ascii=False)],exp) for i,(ar,exp) in enumerate(cases())]:
   z=subprocess.run([str(cli),'check' if tag=='check' else 'run']+args+extra,env=env,capture_output=True,timeout=120);r=json.loads(z.stdout);v=r.get('core',{})
   match=z.returncode==0 and r.get('ok')is True and v.get('effect_mask')==0 and v.get('independent_transport_verified')is True and (tag=='check' or v.get('value')==expected)
   rec={'case':tag,'match':match,'rc':z.returncode,'expected':expected,'actual':v.get('value'),'checked_ir_sha256':v.get('checked_ir_sha256'),'stdout_sha256':H(z.stdout),'stderr_sha256':H(z.stderr),'stdout':base64.b64encode(z.stdout).decode(),'stderr':base64.b64encode(z.stderr).decode()}
   f.write(json.dumps(rec,ensure_ascii=False,separators=(',',':'))+'\n');f.flush();print(tag,match,flush=True)
   if not match:raise ValueError('actual result disagrees; exact raw receipt retained')
   count+=1
 print('PASS',count)
