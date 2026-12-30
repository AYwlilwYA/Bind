"""Exact bounded C11 compound-if/while source roundtrip using local libclang19 and GCC14."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys
def install_and_test(source,install,work,entry,gcc):
 source,install,work,entry=map(Path,(source,install,work,entry));comp='bind-c-structured-control-project-v102'
 deps=Path('/usr/lib/x86_64-linux-gnu/libclang-19.so.19')
 with deps.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='a376ffcb5b1714685f7deec6ba344cf5e1eadde83c7ccb74bd557d75f9096b6d','E_ENGINE: exact local libclang19 required'
 dest=install/comp;shutil.copytree(source/comp,dest,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
 tests=dest/'tests';env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
 def call(*args):return subprocess.check_output([str(x)for x in args],env=env,text=True,timeout=180)
 base=['--profile','c-lp64-structured-switch-project-v1','--standard','bind-0.1','--source-dialect','c11','--source-abi','lp64-signed-char']
 results=[]
 for variant in ('fixture','edited'):
  w=work/('test-c-control-'+variant);w.mkdir();c=w/'candidate.json';proj=w/'projected'
  z=json.loads(call(entry,'translate-language','--from','c','--to','bind',*base,'--source',tests/variant/'project.json','--c-struct-namespace','invoiceProject','--entry','invoice','--target-package','Import.C.Invoice','--target-version','1','--output',c));assert z['ok'] and not z['business_accepted'] and not z['workspace_created']
  q=json.loads(call(entry,'translate-language','--from','bind','--to','c',*base,'--source',c,'--standard-base-source',c,'--identity-map',Path(str(c)+'.origin.json'),'--expect-map-sha256',z['identity_map_sha256'],'--output',proj));assert q['projection']['actual_separate_libclang_semantic_reimport_exact'] and q['projection']['actual_direct_authority_reimport_exact'] and not q['projection']['business_accepted']
  driver=w/'driver.c';driver.write_text('#include <stdio.h>\n#include "rates.h"\nint main(void){long a,b,c,d;while(scanf("%ld %ld %ld %ld",&a,&b,&c,&d)==4)printf("%ld\\n",invoice(a,b,c,d));return 0;}\n')
  for name,folder in [('original',tests/variant),('projected',proj)]:
   call(gcc,'-std=c11','-O1','-Wall','-Wextra','-fsanitize=undefined','-fno-sanitize-recover=all','-I',folder,folder/'model.c',folder/'service.c',driver,'-o',w/(name+'.elf'))
  rows=json.loads(call(sys.executable,tests/'oracle.py',w/'original.elf',w/'projected.elf'));assert len(rows)==288 and all(r['ok'] for r in rows)
  for name in ('original','projected'):
   for row in [(1,(1<<63)-1,0,0),(1,-(1<<63),0,-1)]:
    b=subprocess.run([str(w/(name+'.elf'))],input=' '.join(map(str,row))+'\n',capture_output=True,text=True,env=env,timeout=15);assert b.returncode and 'runtime error:' in b.stderr
  results.append({'variant':variant,'defined_domain_cases':len(rows),'C_undefined_behavior_diagnostic_pairs':2,'canonical_source_sha256':z['program']['source_sha256'],'checked_ir_sha256':z['checked_ir_sha256'],'actual_semantic_reimport_exact':True,'actual_direct_identity_roundtrip':True})
 return {'ok':True,'actual_gcc_ubsan_defined_domain_cases':576,'variants':results,'business_approved':False,'workspace_created':False,'source_native_bind_not_claimed':True}
