"""Opt-in exact ordinary package data, not a library registry or a host grant.

Uses existing package-lock, standard init, and run without modifying original
runtime, policies, package versions, or dependency semantics.
"""
import hashlib,json,os,shutil,subprocess
from pathlib import Path
CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def need(ok,msg):
 if not ok:raise SystemExit(msg)
def install_and_test(source,install,work,entry):
 source,install,work,entry=map(Path,(source,install,work,entry))
 plan=json.loads((source/'PURE-LIBRARY-STARTER-LOCK-V64.json').read_bytes())
 rows=plan['original_packages'];library=install/'library';library.mkdir()
 env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
 for row in rows:
  p=source/row['public_path']
  need(p.is_file()and sha(p)==row['file_sha256'],'E_LIBRARY_LOCK: reviewed original library source differs')
  shutil.copyfile(p,library/(row['coordinate']+'.json'))
 core=install/'bind-v37-flow-fix/bind-core-flow-fix'
 need(sha(core)==CORE,'E_ENGINE: exact already verified pure core differs')
 def invoke(*args,expected_error=None):
  q=subprocess.run([str(entry),*[str(x)for x in args]],capture_output=True,text=True,timeout=180,env=env)
  try:x=json.loads(q.stdout)
  except ValueError:raise SystemExit('E_ENGINE: package CLI returned invalid JSON')
  if expected_error:
   need(q.returncode!=0 and not x.get('ok')and x.get('code')==expected_error,'E_VALIDATOR: actual library refusal differs')
  else:need(q.returncode==0 and x.get('ok'),'E_VALIDATOR: actual package CLI failed: '+str(x.get('error',x.get('code'))))
  return x
 out=[]
 for sample in plan['examples']:
  n=sample['name'];p=source/'docs/examples/pure-libraries'/n
  need(all((p/f).is_file()and sha(p/f)==s for f,s in sample['files'].items()),'E_PIN: exact independently authored library lesson changed')
  dst=install/'examples/pure-libraries'/n;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copytree(p,dst)
  w=work/('test-library-'+n);w.mkdir()
  app=dst/'app.json';lock=dst/'libraries.lock.json'
  l=invoke('package-lock','--package',app,'--package-entry',sample['entry'],'--library-dir',library,'--output',lock,'--core',core,'--core-sha256',CORE)
  need(not l['business_approval']and not l['runtime_execution'],'E_VALIDATOR: deriving lock is not approval')
  observed={r['id']+'@'+r['version']:r['sha256']for r in l['lock']['packages']}
  need(observed==sample['locked_packages'],'E_LIBRARY_LOCK: exact original dependency closure differs')
  policy=json.loads((dst/'demo-policy.json').read_bytes())
  args=('init','--standard','bind-0.1','--package',app,'--package-entry',sample['entry'],'--library-dir',library,'--library-lock',lock,'--workspace',w/'workspace.json','--database',w/'program.sqlite','--policy',dst/'demo-policy.json','--approved-spec-sha256',(dst/'demo-policy.sha256').read_text().strip())
  a=invoke(*args)
  need(len(a['gate']['cases'])==sample['case_count']and not any(c['actual']['effect_mask']for c in a['gate']['cases']),'E_VALIDATOR: pure independent business Gate failed')
  pin=w/'pin.json';pin.write_text(json.dumps(a['program']))
  for c in policy['cases']:
   r=invoke('run','--standard','bind-0.1','--workspace',w/'workspace.json','--pin',pin,'--args',json.dumps(c['args']))
   need(r['core']['value']==c['expected']and r['core']['effect_mask']==0,'E_VALIDATOR: accepted pure library run differs')
  out.append({'sample':n,'exact_locked_packages':observed,'independent_gate':sample['case_count'],'actual_run':sample['case_count'],'effect_mask':0})
 # No source or actual library directory is modified. Explicitly omitted
 # transitive UTC and altered package content fail in separate directories.
 d=work/'negative-libraries';d.mkdir();app=install/'examples/pure-libraries/date/app.json';bad=d/'missing.lock.json';missing=d/'missing';missing.mkdir()
 shutil.copyfile(library/'Bind.Date@1.json',missing/'Bind.Date@1.json')
 invoke('package-lock','--package',app,'--package-entry','main','--library-dir',missing,'--output',bad,'--core',core,'--core-sha256',CORE,expected_error='E_LIBRARY_LOCK')
 need(not bad.exists(),'E_VALIDATOR: failed lock output was published')
 changed=d/'altered';shutil.copytree(library,changed)
 f=changed/'Bind.Date@1.json';x=json.loads(f.read_bytes());x['exports'].remove('parse');f.write_text(json.dumps(x))
 demo=install/'examples/pure-libraries/date';neg=invoke('init','--standard','bind-0.1','--package',demo/'app.json','--package-entry','main','--library-dir',changed,'--library-lock',demo/'libraries.lock.json','--workspace',d/'bad-workspace.json','--database',d/'bad.sqlite','--policy',demo/'demo-policy.json','--approved-spec-sha256',(demo/'demo-policy.sha256').read_text().strip(),expected_error='E_LIBRARY_LOCK')
 need(not(d/'bad-workspace.json').exists()and not(d/'bad.sqlite').exists(),'E_VALIDATOR: altered package created authority')
 shutil.copyfile(source/'docs/PURE-LIBRARY-STARTER-V64.zh-CN.md',install/'LIBRARIES-START-HERE.zh-CN.md')
 return {'packages':{r['coordinate']:r['canonical_sha256']for r in rows},'examples':out,'negative_missing_dependency':'E_LIBRARY_LOCK','negative_altered_package':'E_LIBRARY_LOCK','scope':'six exact local original packages, example reachable pure functions only, no host grant, no implicit upgrade, no claim full Std API or full native kit'}
