"""Exact ordinary SemVer examples; no host grants or workspace approval."""
from pathlib import Path
import json,hashlib,os,shutil,subprocess
CASES = {'compatibility': [{'version': '3.0.0-beta'}, {'case': 'Ok', 'value': True}], 'release': [{'candidate': '1.0.0-rc.10', 'previous': '1.0.0-rc.2'}, {'case': 'Ok', 'value': 1}], 'tag': [{'tag': '1.0.0+build.001'}, {'case': 'Ok', 'value': {'build': ['build', '001'], 'major': '1', 'minor': '0', 'patch': '0', 'prerelease': []}}]}
def install_and_test(source,install,work,entry):
 source,install,work,entry=map(Path,(source,install,work,entry));library=install/'library'
 core=install/'bind-v37-flow-fix/bind-core-flow-fix';digest=hashlib.sha256(core.read_bytes()).hexdigest();assert digest=='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
 env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
 def call(*args):
  q=subprocess.run([str(entry),*map(str,args)],capture_output=True,text=True,timeout=180,env=env);r=json.loads(q.stdout);assert q.returncode==0 and r['ok'],r;return r
 for rel in ():
  src=source/rel;dst=library/src.name
  if not dst.exists():shutil.copy2(src,dst)
  else:assert dst.read_bytes()==src.read_bytes()
 rows=[]
 for comp,lib,names in (('bind-v105-semver','Bind.Version.SemVer@1.json',('compatibility','release','tag')),):
  dest=install/comp;shutil.copytree(source/comp,dest,ignore=shutil.ignore_patterns('__pycache__','*.pyc'));shutil.copy2(dest/'library'/lib,library/lib)
  for n in names:
   args,expected=CASES[n];app=dest/'examples'/f'{n}.json';fresh=work/f'v78-{n}.lock.json';base=['--package',app,'--package-entry','run','--library-dir',library,'--core',core,'--core-sha256',digest]
   l=call('package-lock',*base,'--output',fresh);assert not l['business_approval'] and not l['runtime_execution'];assert json.loads(fresh.read_text())==json.loads((dest/'examples'/f'{n}.lock.json').read_text())
   base+=['--library-lock',fresh];c=call('check',*base);ck=c['core'];assert c['engine']['sha256']==digest and ck['effect_mask']==0 and not ck['requires_atomic'] and not ck['may_pause'] and ck['independent_transport_verified'] and ck['checked_ir_serializable'],c
   r=call('run',*base,'--args',json.dumps(args),'--budget','50000000');assert r['engine']['sha256']==digest and r['core']['checked_ir_sha256']==ck['checked_ir_sha256'] and r['core']['value']==expected,(n,r)
   rows.append({'sample':n,'actual':r['core']['value'],'ir':ck['checked_ir_sha256'],'exact_lock':True})
 return {'ok':True,'actual_pure_runs':len(rows),'examples':rows,'host_granted':False,'business_approved':False,'source_native_not_claimed':True}
