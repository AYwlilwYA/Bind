"""Optional existing C++ route for a fresh source starter. No third-party downloads,
new language rules, historical pin substitutions, or production approval.
"""
import hashlib,json,os,shutil,subprocess
from pathlib import Path
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def need(ok,msg):
 if not ok:raise SystemExit(msg)
def check_dependencies(source):
 source=Path(source);lock=json.loads((source/'CPP-SOURCE-STARTER-LOCK-V62.json').read_bytes());lib=Path(lock['actual_libclang_path'])
 need(lib.is_file(),'E_TOOLCHAIN: missing original official libclang19 at '+str(lib))
 need(sha(lib)==lock['actual_libclang_sha256'],'E_ENGINE: official libclang19 SHA differs; do not replace original pin')
 for p in ('/usr/include/c++/14','/usr/include/x86_64-linux-gnu/c++/14','/usr/include/c++/14/backward','/usr/lib/gcc/x86_64-linux-gnu/14/include','/usr/include/x86_64-linux-gnu','/usr/include'):
  need(Path(p).is_dir(),'E_TOOLCHAIN: missing exact GCC14 include directory '+p)
 return lock
def install_and_test(source,install,work,entry,gxx):
 source,install,work,entry=map(Path,(source,install,work,entry))
 lock=check_dependencies(source)
 env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
 def run(*args):
  p=subprocess.run([str(x)for x in args],capture_output=True,text=True,timeout=120,env=env)
  try:x=json.loads(p.stdout)
  except ValueError:raise SystemExit('E_ENGINE: original C++ starter CLI returned no valid result')
  need(p.returncode==0 and x.get('ok'),'E_VALIDATOR: original C++ sample failed: '+str(x.get('code',x.get('error','unknown'))))
  return x
 results=[]
 for t,x in lock['examples'].items():
  src=source/'docs/examples'/('cpp-'+t)
  need(all((src/n).is_file()and sha(src/n)==h for n,h in x['fixture_files_sha256'].items()),'E_PIN: original independent C++ starter fixture changed')
  # Only exact original adapter sources; original CLI rechecks component pins.
  shutil.copytree(source/x['component'],install/x['component'],ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
  dst=install/'examples'/('cpp-'+t);dst.parent.mkdir(exist_ok=True);shutil.copytree(src,dst)
  w=work/('test-cpp-'+t);w.mkdir()
  base=w/'base.bind.json'
  z=run(entry,'translate-language','--standard','bind-0.1','--from','cpp','--to','bind','--source',dst/'source/project.json','--profile',x['profile'],'--source-dialect','c++20','--source-abi','lp64','--cpp-namespace','parcel','--cpp-entry-symbol',x['entry_symbol'],'--target-package',x['package'],'--target-version','1','--output',base)
  need(z['published'] and not z['business_accepted'] and not z['workspace_created'],'E_VALIDATOR: translation must not grant approval')
  o=Path(str(base)+'.origin.json');rev=w/'projected'
  v=run(entry,'translate-language','--standard','bind-0.1','--from','bind','--to','cpp','--source',base,'--profile',x['profile'],'--source-dialect','c++20','--source-abi','lp64','--standard-base-source',base,'--identity-map',o,'--expect-map-sha256',z['identity_map_sha256'],'--output',rev)
  need(v['projection']['actual_separate_libclang_semantic_reimport_exact'] and v['projection']['actual_direct_authority_reimport_exact'] and not v['projection']['business_accepted'],'E_VALIDATOR: exact C++ reverse identities or approval differ')
  policy=json.loads((dst/'demo-policy.json').read_bytes());cases=policy['cases'];need(len(cases)==8,'E_VALIDATOR: original eight example cases required')
  # Actual original and reverse-projected C++ execute using original exact GCC;
  # source-set is the existing locked header+TU set, not arbitrary user code.
  expected=[c['expected']for c in cases]
  inputs=''.join(str(c['args']['p0'])+' '+str(int(c['args']['p1']))+'\n'for c in cases)
  for name,folder in (('original',dst/'source'),('projected',rev)):
   files=[folder/n for n in json.loads((folder/'project.json').read_bytes())['files']if n.endswith('.cpp')]
   elf=w/(name+'.elf')
   subprocess.run([str(gxx),'-std=c++20','-O1','-Wall','-Wextra','-Werror','-fsanitize=undefined','-fno-sanitize-recover=all','-I'+str(folder),str(dst/'driver.cpp'),*[str(q)for q in files],'-o',str(elf)],check=True,timeout=120,env=env)
   q=subprocess.run([str(elf)],input=inputs,text=True,capture_output=True,timeout=15,env=env)
   need(q.returncode==0 and not q.stderr and [int(v)for v in q.stdout.splitlines()]==expected,'E_VALIDATOR: independent G++ original/reverse example differs')
  a=run(entry,'init','--standard','bind-0.1','--source',base,'--workspace',w/'workspace.json','--database',w/'program.sqlite','--policy',dst/'demo-policy.json','--approved-spec-sha256',(dst/'demo-policy.sha256').read_text().strip())
  need(len(a['gate']['cases'])==8,'E_VALIDATOR: original independent C++ sample Gate')
  pin=w/'pin.json';pin.write_text(json.dumps(a['program']))
  for c in cases:
   r=run(entry,'run','--standard','bind-0.1','--workspace',w/'workspace.json','--pin',pin,'--args',json.dumps(c['args']))
   need(r['core']['value']==c['expected'],'E_VALIDATOR: original accepted Bind sample result differs')
  if t=='template':
   origin=json.loads(o.read_bytes());calls=origin['actual_template_calls'];need(len(calls)==2 and len({c['callee_DefID']for c in calls})==1 and {tuple(c['actual_type_arguments'])for c in calls}=={('bool',),('i64',)},'E_VALIDATOR: original one generic definition/two concrete witnesses')
  results.append({'example':t,'original_cpp_cases':8,'reverse_cpp_cases':8,'original_bind_gate_cases':8,'actual_bind_run_cases':8,'checked_ir_sha256':z['checked_ir_sha256'],'actual_semantic_reimport_exact':True,'actual_direct_identity_roundtrip':True})
 shutil.copyfile(source/'docs/CPP-SOURCE-STARTER-V62.zh-CN.md',install/'CPP-START-HERE.zh-CN.md')
 return {'actual_libclang_sha256':lock['actual_libclang_sha256'],'examples':results,'scope':'verified ordinary C++20 two-TU POD and limited header template source projections; original C++ GCC execution and Bind pure VM. No full C++ compatibility or native Bind shared kit claim.'}
