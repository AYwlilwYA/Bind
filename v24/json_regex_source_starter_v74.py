"""Exact ordinary JSON validation and Regex examples; no host grants or workspace approval."""
from pathlib import Path
import json,hashlib,os,shutil,subprocess
CASES = {'settings': [{'text': '{"name":"test","port":8080}'}, {'case': 'Ok', 'value': {'case': 'Valid', 'value': {'name': 'test', 'port': 8080}}}], 'orders': [{'text': '{"items":[{"price":0,"qty":1,"sku":"sku1"}],"order":"A123"}'}, {'case': 'Ok', 'value': {'case': 'Valid', 'value': {'items': [{'price': 0, 'qty': 1, 'sku': 'sku1'}], 'order': 'A123'}}}], 'form': [{'text': '{"answers":["yes",1],"consent":true,"contact":{"email":"a@b","name":"Ada"}}'}, {'case': 'Ok', 'value': {'case': 'Valid', 'value': {'answers': ['yes', 1], 'consent': True, 'contact': {'email': 'a@b', 'name': 'Ada'}}}}], 'redact': [{'text': 'INFO ID=12 x ID=3'}, {'case': 'Ok', 'value': {'count': 2, 'text': 'INFO ID=*** x ID=***'}}], 'fields': [{'text': 'a,b; c,,d;'}, {'case': 'Ok', 'value': ['a', 'b', 'c', '', 'd', '']}], 'extract': [{'text': 'REF-AB123 note REF-ZZ0'}, {'case': 'Ok', 'value': [{'end': 9, 'start': 0, 'text': 'REF-AB123'}, {'end': 22, 'start': 15, 'text': 'REF-ZZ0'}]}]}
def install_and_test(source,install,work,entry):
 source,install,work,entry=map(Path,(source,install,work,entry));library=install/'library'
 core=install/'bind-v37-flow-fix/bind-core-flow-fix';digest=hashlib.sha256(core.read_bytes()).hexdigest();assert digest=='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
 env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
 def call(*args):
  q=subprocess.run([str(entry),*map(str,args)],capture_output=True,text=True,timeout=180,env=env);r=json.loads(q.stdout);assert q.returncode==0 and r['ok'],r;return r
 for rel in ('bind-v46-stdlib-json-schema/library/Bind.JSON.Schema@1.json','bind-v76-stdlib-regex/library/Bind.Regex@1.json'):
  src=source/rel;dst=library/src.name
  if not dst.exists():shutil.copy2(src,dst)
  else:assert dst.read_bytes()==src.read_bytes()
 rows=[]
 for comp,lib,names in (('bind-v98-stdlib-json-validate','Bind.JSON.Validate@1.json',('settings','orders','form')),('bind-v99-regex-spans','Bind.Regex@2.json',('redact','fields','extract'))):
  dest=install/comp;shutil.copytree(source/comp,dest,ignore=shutil.ignore_patterns('__pycache__','*.pyc'));shutil.copy2(dest/'library'/lib,library/lib)
  for n in names:
   args,expected=CASES[n];app=dest/'demo'/f'{n}.json';fresh=work/f'v74-{n}.lock.json';base=['--package',app,'--package-entry','run','--library-dir',library,'--core',core,'--core-sha256',digest]
   l=call('package-lock',*base,'--output',fresh);assert not l['business_approval'] and not l['runtime_execution'];assert json.loads(fresh.read_text())==json.loads((dest/'demo'/f'{n}.lock.json').read_text())
   base+=['--library-lock',fresh];c=call('check',*base);ck=c['core'];assert c['engine']['sha256']==digest and ck['effect_mask']==0 and not ck['requires_atomic'] and not ck['may_pause'] and ck['independent_transport_verified'] and ck['checked_ir_serializable'],c
   r=call('run',*base,'--args',json.dumps(args),'--budget','50000000');assert r['engine']['sha256']==digest and r['core']['checked_ir_sha256']==ck['checked_ir_sha256'] and r['core']['value']==expected,(n,r)
   rows.append({'sample':n,'actual':r['core']['value'],'ir':ck['checked_ir_sha256'],'exact_lock':True})
 return {'ok':True,'actual_pure_runs':len(rows),'examples':rows,'host_granted':False,'business_approved':False,'source_native_not_claimed':True}
