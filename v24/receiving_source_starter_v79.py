"""Run the original receiving application with its exact six ordinary package locks."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys
CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
def install_and_test(source,install,work,entry):
 source,install,work,entry=map(Path,(source,install,work,entry));library=install/'library';core=install/'bind-v37-flow-fix/bind-core-flow-fix'
 assert hashlib.sha256(core.read_bytes()).hexdigest()==CORE
 env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
 # Table@1 already belongs to the reviewed original source inventory, but was
 # not installed by the previous beginner library lessons.
 table=source/'bind-v61-stdlib-table/library/Bind.Table@1.json';target=library/table.name
 if target.exists():assert target.read_bytes()==table.read_bytes()
 else:shutil.copy2(table,target)
 app=install/'bind-v106-receiving-app'
 shutil.copytree(source/app.name,app,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
 w=work/'test-receiving';w.mkdir()
 def call(*args):
  q=subprocess.run([str(entry),*map(str,args)],capture_output=True,text=True,timeout=180,env=env);r=json.loads(q.stdout);assert q.returncode==0 and r['ok'],r;return r
 args=w/'input.args.json'
 q=subprocess.run([sys.executable,str(app/'prepare_args.py'),str(app/'examples/example-input.csv'),'2024','2'],capture_output=True,check=True,env=env)
 args.write_bytes(q.stdout);assert json.loads(args.read_bytes())==json.loads((app/'examples/example.args.json').read_bytes())
 fresh=w/'receiving.lock.json';base=['--package',app/'receiving.json','--package-entry','run','--library-dir',library,'--core',core,'--core-sha256',CORE]
 l=call('package-lock',*base,'--output',fresh);assert not l['business_approval'] and not l['runtime_execution'];assert json.loads(fresh.read_bytes())==json.loads((app/'receiving.lock.json').read_bytes())
 base+=['--library-lock',fresh];c=call('check',*base);ck=c['core'];assert c['engine']['sha256']==CORE and ck['effect_mask']==0 and not ck['requires_atomic'] and not ck['may_pause'] and ck['independent_transport_verified'] and ck['checked_ir_serializable'],c
 r=call('run',*base,'--args-file',args,'--budget','50000000');assert r['engine']['sha256']==CORE and r['core']['checked_ir_sha256']==ck['checked_ir_sha256']
 receipt=w/'receipt.json';receipt.write_text(json.dumps(r))
 result=subprocess.run([sys.executable,str(app/'extract_csv.py'),str(receipt)],capture_output=True,check=True,env=env).stdout
 assert result==(app/'examples/example-report.csv').read_bytes()
 # Source-only install doesn't supply the formal compact/full manifest required
 # by the current library workflow wrapper. Do not synthesize that manifest.
 f=subprocess.run([str(entry),'project','library','find','Bind.Decimal.Fixed@2'],capture_output=True,text=True,timeout=30,env=env);negative=json.loads(f.stdout)
 assert f.returncode!=0 and not negative['ok'] and negative['code'] in ('E_INPUT','E_INSTALL','E_PIN') and 'PACK-MANIFEST.json' in negative.get('error',''),negative
 return {'ok':True,'ordinary_exact_six_library_lock':True,'checked_ir_sha256':ck['checked_ir_sha256'],'csv_bytes':len(result),'csv_sha256':hashlib.sha256(result).hexdigest(),'source_library_workflow_refusal':negative['code'],'source_library_workflow_manifest_required':True,'business_approved':False,'host_granted':False,'source_native_not_claimed':True}
