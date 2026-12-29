"""Exact ordinary Decimal and FrameStream examples; no host grants or workspace approval."""
from pathlib import Path
import json,hashlib,os,shutil,subprocess
CASES = {'invoice': [{'price': {'scale': 2, 'units': 1999}, 'quantity': {'scale': 2, 'units': 125}}, {'case': 'Ok', 'value': {'scale': 2, 'units': 2499}}], 'measurement': [{'measured': {'scale': 0, 'units': 2}, 'reference': {'scale': 0, 'units': 3}}, {'case': 'Ok', 'value': {'scale': 6, 'units': 666667}}], 'recipe': [{'batch': {'scale': 0, 'units': 1}, 'portions': {'scale': 0, 'units': 3}}, {'case': 'Error', 'value': {'case': 'Inexact', 'value': {'left': {'scale': 0, 'units': 1}, 'operation': 'divide_decimal', 'right': {'scale': 0, 'units': 3}, 'scale': 3}}}], 'batch': [{'lines': [{'price': {'scale': 2, 'units': 1234}, 'quantity': {'scale': 0, 'units': 3}}, {'price': {'scale': 2, 'units': 1999}, 'quantity': {'scale': 2, 'units': 125}}, {'price': {'scale': 3, 'units': 5}, 'quantity': {'scale': 0, 'units': -3}}]}, {'case': 'Ok', 'value': {'lines': [{'scale': 2, 'units': 3702}, {'scale': 2, 'units': 2499}, {'scale': 2, 'units': -2}], 'total': {'scale': 2, 'units': 6199}}}], 'journal': [{'chunks': [[0], [0, 0, 4], [100, 97], [121, 49], [0, 0, 0, 4, 100, 97, 121, 50, 0, 0, 0, 0]]}, {'case': 'Ok', 'value': [{'end': 8, 'payload': [100, 97, 121, 49], 'start': 0}, {'end': 16, 'payload': [100, 97, 121, 50], 'start': 8}, {'end': 20, 'payload': [], 'start': 16}]}], 'records': [{'chunks': [[4], [114, 111], [119, 65, 4], [114], [111, 119, 66, 0]]}, {'case': 'Ok', 'value': [{'end': 5, 'payload': [114, 111, 119, 65], 'start': 0}, {'end': 10, 'payload': [114, 111, 119, 66], 'start': 5}, {'end': 11, 'payload': [], 'start': 10}]}], 'sensor': [{'chunks': [[0], [0], [0, 10], [0, 0, 0], [0, 0, 0, 0, 0, 0, 0], [0, 0, 0, 10, 255, 255, 0, 0, 0], [0, 0, 0, 0, 128, 0, 0, 0, 10, 0, 17, 255, 255, 255, 255, 255, 255, 255, 127, 0, 0, 0, 10, 0, 42, 199, 207, 255, 255, 255, 255, 255, 255]]}, {'case': 'Ok', 'value': [{'device': 0, 'end': 14, 'start': 0, 'value': 0}, {'device': 65535, 'end': 28, 'start': 14, 'value': -9223372036854775808}, {'device': 17, 'end': 42, 'start': 28, 'value': 9223372036854775807}, {'device': 42, 'end': 56, 'start': 42, 'value': -12345}]}]}
def install_and_test(source,install,work,entry):
 source,install,work,entry=map(Path,(source,install,work,entry));library=install/'library'
 core=install/'bind-v37-flow-fix/bind-core-flow-fix';digest=hashlib.sha256(core.read_bytes()).hexdigest();assert digest=='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
 env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
 def call(*args):
  q=subprocess.run([str(entry),*map(str,args)],capture_output=True,text=True,timeout=180,env=env);r=json.loads(q.stdout);assert q.returncode==0 and r['ok'],r;return r
 for rel in ('bind-v65-stdlib-decimal/library/Bind.Decimal.Fixed@1.json','bind-v45-stdlib-binary/library/Bind.Binary@1.json','bind-v66-stdlib-varint/library/Bind.Varint@1.json'):
  src=source/rel;dst=library/src.name
  if not dst.exists():shutil.copy2(src,dst)
  else:assert dst.read_bytes()==src.read_bytes()
 rows=[]
 for comp,lib,names in (('bind-v100-decimal-arithmetic','Bind.Decimal.Fixed@2.json',('invoice','measurement','recipe','batch')),('bind-v101-frame-stream','Bind.Binary.FrameStream@1.json',('journal','records','sensor'))):
  dest=install/comp;shutil.copytree(source/comp,dest,ignore=shutil.ignore_patterns('__pycache__','*.pyc'));shutil.copy2(dest/'library'/lib,library/lib)
  for n in names:
   args,expected=CASES[n];app=dest/'demo'/f'{n}.json';fresh=work/f'v75-{n}.lock.json';base=['--package',app,'--package-entry','run','--library-dir',library,'--core',core,'--core-sha256',digest]
   l=call('package-lock',*base,'--output',fresh);assert not l['business_approval'] and not l['runtime_execution'];assert json.loads(fresh.read_text())==json.loads((dest/'demo'/f'{n}.lock.json').read_text())
   base+=['--library-lock',fresh];c=call('check',*base);ck=c['core'];assert c['engine']['sha256']==digest and ck['effect_mask']==0 and not ck['requires_atomic'] and not ck['may_pause'] and ck['independent_transport_verified'] and ck['checked_ir_serializable'],c
   r=call('run',*base,'--args',json.dumps(args),'--budget','50000000');assert r['engine']['sha256']==digest and r['core']['checked_ir_sha256']==ck['checked_ir_sha256'] and r['core']['value']==expected,(n,r)
   rows.append({'sample':n,'actual':r['core']['value'],'ir':ck['checked_ir_sha256'],'exact_lock':True})
 return {'ok':True,'actual_pure_runs':len(rows),'examples':rows,'host_granted':False,'business_approved':False,'source_native_not_claimed':True}
