"""Original bounded ordinary C++20 range-for source roundtrip; no business approval."""
from pathlib import Path
import json,os,shutil,subprocess,sys
def install_and_test(source,install,work,entry,gxx):
 source,install,work,entry=map(Path,(source,install,work,entry));comp='bind-cpp-pod-project-v95';dest=install/comp
 if not dest.exists():shutil.copytree(source/comp,dest,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
 tests=dest/'tests';w=work/'test-cpp-range';w.mkdir();env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
 def call(*args):return subprocess.check_output([str(x)for x in args],env=env,text=True,timeout=180)
 base=['--profile','cpp-libclang19-pod-project-v1','--standard','bind-0.1','--source-dialect','c++20','--source-abi','lp64'];c=w/'candidate.json';proj=w/'projected'
 z=json.loads(call(entry,'translate-language','--from','cpp','--to','bind',*base,'--source',tests/'fixture/project.json','--cpp-namespace','inventory','--cpp-entry-symbol','_ZN9inventory5totalEllllllb','--target-package','Import.Cpp.Batch','--target-version','1','--output',c));assert z['ok'] and not z['business_accepted'] and not z['workspace_created']
 q=json.loads(call(entry,'translate-language','--from','bind','--to','cpp',*base,'--source',c,'--standard-base-source',c,'--identity-map',Path(str(c)+'.origin.json'),'--expect-map-sha256',z['identity_map_sha256'],'--output',proj));assert q['projection']['actual_separate_libclang_semantic_reimport_exact'] and q['projection']['actual_direct_authority_reimport_exact'] and not q['projection']['business_accepted']
 for name,folder in [('original',tests/'fixture'),('projected',proj)]:
  call(gxx,'-std=c++20','-O2','-Wall','-Wextra','-Werror','-fsanitize=undefined','-fno-sanitize-recover=all','-I',folder,folder/'pricing.cpp',folder/'report.cpp',tests/'runner.cpp','-o',w/(name+'.elf'))
 rows=json.loads(call(sys.executable,tests/'oracle.py',w/'original.elf',w/'projected.elf'));assert len(rows)==128 and all(r['ok'] for r in rows)
 return {'ok':True,'actual_gcc_ubsan_defined_domain_cases':len(rows),'actual_semantic_reimport_exact':True,'actual_direct_identity_roundtrip':True,'source_sha256':z['program']['source_sha256'],'checked_ir_sha256':z['checked_ir_sha256'],'business_approved':False,'source_native_bind_not_claimed':True}
