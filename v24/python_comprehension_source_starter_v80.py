"""Actual independent original/reverse CPython authored list-comprehension fixtures."""
from pathlib import Path
import json,os,shutil,subprocess,sys
def install_and_test(source,install,work,entry):
 source,install,work,entry=map(Path,(source,install,work,entry));comp='bind-python-keyword-project-v103';dest=install/comp
 assert dest.is_dir(), 'E_ENGINE: active exact V103 source frontend must be staged before historical source compatibility tests'
 for n in (source/comp).rglob('*'):
  if n.is_file(): assert (dest/n.relative_to(source/comp)).read_bytes()==n.read_bytes()
 tests=dest/'tests';env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
 def call(*args):return subprocess.check_output([str(x)for x in args],env=env,text=True,timeout=180)
 base=['--profile','python-keyword-result-project-v1','--standard','bind-0.1','--source-dialect','python3.12','--source-abi','none']
 variants=[]
 for variant in ('fixture','edited','extra'):
  w=work/('test-python-comprehension-'+variant);w.mkdir();c=w/'candidate.json';proj=w/'projected'
  z=json.loads(call(entry,'translate-language','--from','python','--to','bind',*base,'--source',tests/variant/'project.json','--target-package','Import.Python.Comprehension','--target-version','1','--output',c));assert z['ok'] and not z['business_accepted'] and not z['workspace_created']
  q=json.loads(call(entry,'translate-language','--from','bind','--to','python',*base,'--source',c,'--standard-base-source',c,'--identity-map',Path(str(c)+'.origin.json'),'--expect-map-sha256',z['identity_map_sha256'],'--output',proj));assert q['projection']['actual_cpython_ast_compile_symtable_reimport_exact'] and q['projection']['actual_direct_authority_reimport_exact'] and not q['projection']['business_accepted'] and not q['projection']['workspace_created']
  original=json.loads(call(sys.executable,tests/'oracle.py',tests/variant));projected=json.loads(call(sys.executable,tests/'oracle.py',proj));assert len(original)==229 and original==projected and sum(r['ok'] for r in original)==205 and sum(r.get('code')=='E_DIV_ZERO' or r.get('code')=='DIV_ZERO' for r in original)==22 and sum(r.get('code')=='E_OVERFLOW' or r.get('code')=='OVERFLOW' for r in original)==2
  variants.append({'variant':variant,'actual_independent_cpython_cases':229,'normal':205,'division_by_zero':22,'checked_overflow':2,'canonical_source_sha256':z['program']['source_sha256'],'checked_ir_sha256':z['checked_ir_sha256'],'actual_semantic_reimport_exact':True})
 return {'ok':True,'actual_independent_cpython_cases':687,'variants':variants,'workspace_or_business_approval':False,'source_native_bind_not_claimed':True}
