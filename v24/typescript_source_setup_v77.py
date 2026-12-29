"""Optional exact local TypeScript source adapters; no official package contents or approval."""
from pathlib import Path
import json,os,shutil,subprocess,sys
DIRECTORIES=('bind-typescript-ast-v27','bind-typescript-readonly-v69','bind-typescript-generic-v70','bind-typescript-discriminated-v99','bind-typescript-sdk-example')
FILES={'bind-typescript-ast-v27':('prepare_vendor.py','typescript-5.9.3.files.json','bind_i64.mts','import_ts.cjs'),'bind-typescript-readonly-v69':('import_readonly_ts.cjs','emit_readonly_ts.py','bind_value.mts'),'bind-typescript-generic-v70':('import_generic_ts.cjs','emit_generic_ts.py','bind_value.mts')}
def install_and_test(source,install,work,entry):
 source,install,work,entry=map(Path,(source,install,work,entry));env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
 for d in DIRECTORIES:
  if d in FILES:
   (install/d).mkdir()
   for f in FILES[d]:shutil.copy2(source/d/f,install/d/f)
  else:shutil.copytree(source/d,install/d,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
 shutil.copyfile(source/'docs/TYPESCRIPT-SOURCE-SETUP-V77.zh-CN.md',install/'TYPESCRIPT-START-HERE.zh-CN.md')
 assert not (install/'bind-typescript-ast-v27/typescript-5.9.3.tgz').exists() and not (install/'bind-typescript-ast-v27/TYPESCRIPT-LICENSE.txt').exists()
 def call(*args):return subprocess.check_output([str(x)for x in args],env=env,text=True,timeout=60)
 x=json.loads(call(entry,'typescript-sdk','status'));assert x['ok'] and x['all_source_adapters_exact'] and len(x['source_adapters'])==13 and x['archive_status']=='missing' and x['license_status']=='missing' and not x['installed_dependency_ready'] and not x['actual_compiler_verified_now'] and not x['network_used'] and not x['authority_changed'],x
 q=subprocess.run([str(entry),'typescript-sdk','status','--verify'],capture_output=True,text=True,env=env,timeout=60);assert q.returncode!=0 and json.loads(q.stdout)['code']=='E_ENGINE'
 d=work/'test-ts-sdk-demo';r=json.loads(call(sys.executable,install/'bind-typescript-sdk-example/prepare-demo.py','--directory',d));assert r['ok'] and not r['policy_approved'] and not (d/'workspace.json').exists()
 p=json.loads(call(sys.executable,install/'bind-typescript-sdk-example/manifest.py','--directory',d,'--kind','readonly','--file','main.mts','--file','bind_i64.mts','--file','bind_value.mts','--output','project-next.json'));assert p['ok']and not p['business_accepted'] and not p['workspace_created'] and (d/'project.json').read_bytes()==(d/'project-next.json').read_bytes()
 return {'ok':True,'exact_original_source_adapters':len(x['source_adapters']),'archive_status':'missing','license_status':'missing','official_compiler_verified_now':False,'verify_without_archive':'E_ENGINE','actual_demo_manifest_exact':True,'policy_approved':False,'workspace_created':False,'network_used':False,'typescript_compile_not_claimed':True}
