"""Bounded Java21 enhanced-for source roundtrip using exact existing local JDK, no approval."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys
def install_and_test(source,install,work,entry):
 source,install,work,entry=map(Path,(source,install,work,entry));comp='bind-java-record-project-v101';dest=install/comp
 if not dest.exists():shutil.copytree(source/comp,dest,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
 tests=dest/'tests';w=work/'test-java-record-project';w.mkdir();env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
 for k in ('JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 java=Path('/usr/bin/java').resolve();jdk=java.parent.parent
 for n,h in {'bin/java':'4b384afb65f3d79edb5b8d0a089e7d50073c954e7a0b2775fc4c47ca50355d70','lib/modules':'04c6a3549da9ce4b86d5c84c786709531dec5cb1f28389b719ec64bd75e023ac','release':'7c62f38a96da5ad023e5884844cf1b64b05d01b346065ae234d3b330995a7a11'}.items():
  with (jdk/n).open('rb')as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h,('E_ENGINE exact JDK module pin differs',n)
 def call(*args):return subprocess.check_output([str(x)for x in args],env=env,text=True,timeout=180)
 args=['--profile','java-javac21-record-project','--standard','bind-0.1','--source-dialect','java21','--source-abi','jvm21'];c=w/'candidate.json';proj=w/'projected';origin=Path(str(c)+'.origin.json')
 z=json.loads(call(entry,'translate-language','--from','java','--to','bind',*args,'--source',tests/'fixture/project.json','--java-namespace','warehouse','--java-entry-name','report','--java-entry-descriptor','(JJJJJZ)J','--target-package','Import.Java.Warehouse','--target-version','1','--output',c));assert z['ok'] and not z['business_accepted'] and not z['workspace_created'] and json.loads(origin.read_text())['role_control_scope']=='standard-0.1-workbench-direct-role-control'
 old=subprocess.run([str(entry),'check','--standard','bind-0.1','--source',str(c)],capture_output=True,text=True,env=env,timeout=180);assert old.returncode and json.loads(old.stdout)['code']=='E_SCOPE'
 r=json.loads(call(entry,'check','--standard','bind-0.1','--role-control','--source',c));assert r['ok'] and not r['business_accepted'] and not r['workspace_created'] and r['core']['checked_ir_sha256']==z['checked_ir_sha256']
 q=json.loads(call(entry,'translate-language','--from','bind','--to','java',*args,'--source',c,'--standard-base-source',c,'--identity-map',origin,'--expect-map-sha256',z['identity_map_sha256'],'--output',proj));assert q['projection']['actual_javac_semantic_reimport_exact'] and q['projection']['actual_direct_authority_reimport_exact'] and not q['projection']['business_accepted']
 empty=w/'empty';empty.mkdir()
 for name,folder in [('original',tests/'fixture'),('projected',proj)]:
  classes=w/(name+'-classes');classes.mkdir()
  files=[folder/x for x in ['demo/catalog/Catalog.java','demo/ledger/Summary.java','demo/report/Report.java']]
  call(java,'-Xmx256m','-m','jdk.compiler/com.sun.tools.javac.Main','-source','21','-target','21','-proc:none','-classpath',empty,'-sourcepath',empty,'-d',classes,*files,tests/'Runner.java')
 rows=json.loads(call(sys.executable,tests/'oracle.py',w/'original-classes',w/'projected-classes'));assert len(rows)==153 and sum(x['ok']for x in rows)==149 and all(x.get('code')=='E_OVERFLOW' for x in rows if not x['ok'])
 return {'ok':True,'actual_local_JDK21_source_original_reverse_cases':153,'normal':149,'checked_overflow':4,'actual_javac_semantic_reimport_exact':True,'actual_direct_identity_roundtrip':True,'source_sha256':z['program']['source_sha256'],'checked_ir_sha256':z['checked_ir_sha256'],'business_approved':False,'source_native_bind_not_claimed':True,'explicit_role_control_preflight':True,'old_default_refusal':'E_SCOPE','no_JDK_distributed':True}
