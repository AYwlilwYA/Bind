"""Current-install entry and beginner project aliases, without a new authority.
The release manifest and existing new-project command remain the only
sources of executable identity and program/workspace creation.
"""
from __future__ import annotations
import argparse,ctypes,errno,hashlib,json,os,platform,re,shutil,subprocess,sys,tempfile
from pathlib import Path
import project_inspect
import project_context_pack
import standard_entry

SCHEMA='bind-beginner-project-v2'
FOLDER=re.compile(r'bind-public-cli-release-v([0-9]+)-next\Z')
POLICY={'hello':'hello-exact-v1','add':'add-three-cases-v1'}
NATIVE_PROFILES=('pure-advanced-v30','pure-persistent-v31','pure-collections-v32','pure-typed-exits-v33','pure-typed-exits-v37')
UTC_APP='bind-v34-stdlib-utc/fixtures/from_unix_seconds.json'
UTC_LIBRARY='bind-v34-stdlib-utc/library/Bind.Time.UTC@1.json'
UTC_EXPECTED_LOCK='bind-v34-stdlib-utc/fixtures/library.lock.json'
UTC_EXPECTED={'case':'Ok','value':{'year':1969,'month':12,'day':31,'hour':23,'minute':59,'second':59}}
def fail(code,error,**details):return {'ok':False,'code':code,'error':error,**details},1
def digest(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for x in iter(lambda:f.read(1024*1024),b''):h.update(x)
 return h.hexdigest()
def register(subs):
 p=subs.add_parser('project',help='Verified current entry and beginner project creation')
 q=p.add_subparsers(dest='project_action',required=True)
 project_inspect.register(q)
 project_inspect.register_compare(q)
 project_context_pack.register(q)
 standard_entry.register_project(q)
 import standard_scope_view
 standard_scope_view.register(q)
 doc=q.add_parser('doctor',help='Identify newest complete install, entry and core; no writes by default')
 doc.add_argument('--workspace',type=Path,help='Exact accepted workspace for read-only capability discovery')
 doc.add_argument('--pin',type=Path,help='Exact accepted ProgramPin; no implicit head')
 doc.add_argument('--historical',action='store_true',help='Explicit exact historical accepted pin')
 doc.add_argument('--test-native',nargs='?',const='pure-typed-exits-v37',choices=NATIVE_PROFILES,help='Explicit temporary pure-native compile and actual run test; no user project or cache writes')
 n=q.add_parser('new',help='Existing new-project, with explicit optional editable demo')
 n.add_argument('--template',choices=tuple(POLICY)+('utc',),required=True)
 n.add_argument('--directory',type=Path)
 n.add_argument('--describe',action='store_true')
 n.add_argument('--editable',action='store_true',help='Create a fresh node-edit-v1 demo workspace instead of an ordinary file')
 n.add_argument('--accept-example-policy',action='store_true',help='Accept only the displayed synthetic practice cases')
def locate(root,cli=None):
 root=Path(root).resolve()
 candidates=[]
 for p in root.iterdir() if root.is_dir() else ():
  m=FOLDER.fullmatch(p.name)
  if m and p.is_dir():candidates.append((int(m[1]),p))
 if not candidates:return fail('E_INSTALL','No complete versioned Bind installation found; do not use a source-only preview as a kit')
 version,folder=max(candidates,key=lambda x:x[0])
 if folder.resolve()!=folder:return fail('E_INSTALL','Version directory must be local inside the selected kit')
 entry=folder/'bind';studio=folder/'studio.py';manifest=folder/'PACK-MANIFEST.json'
 if cli is not None and Path(cli).resolve()!=entry:
  return fail('E_VERSION','This is a historical entry. Use the explicitly reported latest installed entry; no automatic fallback.',current_cli=str(entry),running_cli=str(Path(cli).resolve()),release='V'+str(version))
 if not manifest.is_file() or manifest.is_symlink() or manifest.stat().st_size>64*1024*1024:
  return fail('E_INSTALL','Newest version has no bounded installation manifest; repair/install it, do not fall back',current_cli=str(entry))
 try:m=json.loads(manifest.read_bytes());files=m['files']
 except (ValueError,KeyError,TypeError):return fail('E_INSTALL','Newest package manifest malformed; no fallback',current_cli=str(entry))
 expected={'entry':entry,'studio_entry':studio}
 for k,p in expected.items():
  rel=str(p.relative_to(root))
  rec=files.get(rel,{})
  if m.get(k)!=rel or not p.is_file() or p.resolve()!=p or digest(p)!=rec.get('sha256') or p.stat().st_size!=rec.get('bytes'):
   return fail('E_ENGINE','Newest installed entry or Studio does not match the package manifest; do not use a historical replacement',current_cli=str(entry),failed_path=rel)
 if not os.access(entry,os.X_OK):return fail('E_INSTALL','Current CLI is not executable',current_cli=str(entry))
 core=root/'bind-native-v19-gc-resource-runtime-kit/shared/bind-core';ref=m.get('default_core_sha256')
 if not core.is_file() or core.resolve()!=core or digest(core)!=ref:
  return fail('E_ENGINE','Exact default core absent or mismatched',current_cli=str(entry))
 return {'ok':True,'schema':SCHEMA,'release':'V'+str(version),'root':str(root),'current_cli':str(entry),'studio':str(studio),'entry_sha256':digest(entry),'studio_sha256':digest(studio),'default_core_sha256':ref,'scope':'Entry, Studio and default core match the selected installed manifest; not a whole installation or optional profile test.'},0
def delegation(entry,*args):
 try:p=subprocess.run([str(entry),*map(str,args)],capture_output=True,text=True,timeout=120,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
 except subprocess.TimeoutExpired:return fail('E_RESOURCE','Existing command timed out; no completed beginner result claimed')
 try:x=json.loads(p.stdout)
 except ValueError:return fail('E_ENGINE','Existing onboarding command returned no valid JSON')
 return x,p.returncode
def verified_pack_file(root,entry,rel):
 root=Path(root).resolve();p=root/rel
 m=json.loads((Path(entry).parent/'PACK-MANIFEST.json').read_bytes())
 rec=m['files'].get(rel,{})
 if not p.is_file() or p.resolve()!=p or not p.is_relative_to(root) or sha_size_mismatch(p,rec):
  raise ValueError('Installed reviewed sample/library differs: '+rel)
 return p
def sha_size_mismatch(p,rec):
 return digest(p)!=rec.get('sha256') or p.stat().st_size!=rec.get('bytes')
def describe_utc(root,entry):
 try:
  app=verified_pack_file(root,entry,UTC_APP)
  lib=verified_pack_file(root,entry,UTC_LIBRARY)
  lock=verified_pack_file(root,entry,UTC_EXPECTED_LOCK)
  pins=json.loads(lock.read_bytes())
  assert pins['schema']=='bind-library-lock-v1' and len(pins['packages'])==1
  assert pins['packages'][0]['id']=='Bind.Time.UTC' and pins['packages'][0]['version']=='1'
 except (AssertionError,ValueError,KeyError,OSError,TypeError):
  return fail('E_ENGINE','Reviewed installed UTC sample/library/pin unavailable; no implicit substitution')
 return {'ok':True,'template':'utc','files_created':False,'approval_granted':False,'kind':'ordinary_local_package','library':pins['packages'][0],'example':{'entry':'main','args':{'seconds':-1},'expected':UTC_EXPECTED},'scope':'Exact installed local pure example. Lock identifies a package version/content only; no business approval or host grant.'},0
def exclusive_publish(stage,dest):
 # Linux renameat2(NO_REPLACE): a concurrent create must not overwrite even
 # an empty directory. No fallback to replacing rename or a writable copy.
 libc=ctypes.CDLL(None,use_errno=True);rename=getattr(libc,'renameat2',None)
 if rename is None:raise OSError(errno.ENOSYS,'exclusive directory publication unavailable')
 rename.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint]
 rename.restype=ctypes.c_int
 parent=os.open(dest.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC|os.O_NOFOLLOW)
 try:
  if rename(parent,os.fsencode(stage.name),parent,os.fsencode(dest.name),1)!=0:
   err=ctypes.get_errno();raise OSError(err,os.strerror(err))
 finally:os.close(parent)
def make_utc(a,result):
 entry=result['current_cli'];root=Path(result['root']);description,rc=describe_utc(root,entry)
 if rc:return description,rc
 if a.editable or a.accept_example_policy:return fail('E_SCOPE','UTC is an ordinary package template, not an approved editable workspace')
 if a.describe:
  if a.directory:return fail('E_INPUT','--describe makes no files; omit --directory')
  return description,0
 if a.directory is None:return fail('E_INPUT','Choose a new directory, or use --describe')
 dest=Path(a.directory).absolute()
 if not dest.name or dest.name in ('.','..') or dest.parent.resolve()!=dest.parent or not dest.parent.is_dir() or dest.resolve().is_relative_to(root):
  return fail('E_OUTPUT','Choose a new ordinary directory outside the exact installed kit')
 if os.path.lexists(dest):return fail('E_OUTPUT','Project directory already exists; no overwrite')
 stage=Path(tempfile.mkdtemp(prefix='.bind-utc-project-',dir=dest.parent))
 try:
  libdir=stage/'library';libdir.mkdir()
  shutil.copyfile(verified_pack_file(root,entry,UTC_APP),stage/'main.package.json')
  lib=verified_pack_file(root,entry,UTC_LIBRARY);shutil.copyfile(lib,libdir/lib.name)
  expected=json.loads(verified_pack_file(root,entry,UTC_EXPECTED_LOCK).read_bytes())
  app=stage/'main.package.json';lock=stage/'library.lock.json'
  args=['--package',app,'--package-entry','main','--library-dir',libdir]
  x,rc=delegation(entry,'package-lock',*args,'--output',lock)
  if rc or not x.get('ok'):return x,rc or 1
  actual=json.loads(lock.read_bytes())
  if actual!=expected:return fail('E_PIN','Generated package lock does not match exact shipped reviewed coordinate')
  y,rc=delegation(entry,'run',*args,'--library-lock',lock,'--args','{"seconds":-1}')
  if rc or not y.get('ok'):return y,rc or 1
  if y.get('core',{}).get('value')!=UTC_EXPECTED:return fail('E_VALIDATOR','Reviewed UTC application example returned a different value')
  # No absolute/private install path in the README. Use the current verified
  # Bind entry, and this project-owned copy of the exact local library.
  readme='# UTC time example\n\nThis ordinary pure Bind package owns a local copy of the exact Bind.Time.UTC@1. The library.lock.json pins its contents, not authority.\n\nFrom this directory, using the current verified Bind entry as "$B":\n\n    "$B" run --package main.package.json --package-entry main --library-dir library --library-lock library.lock.json --args \'{"seconds":-1}\'\n\nExpected: Ok 1969-12-31 23:59:59 UTC. No business approval or host grant was created. Never change the lock just to silence a version mismatch.\n'
  (stage/'README.md').write_text(readme,encoding='utf-8')
  receipt={'schema':SCHEMA,'template':'utc','library':description['library'],'source_sha256':digest(app),'library_lock_sha256':digest(lock),'local_library_sha256':digest(libdir/lib.name),'actual_example_result':UTC_EXPECTED,'approval_granted':False,'host_granted':False}
  (stage/'project.json').write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False)+'\n',encoding='utf-8')
  exclusive_publish(stage,dest)
  return {'ok':True,'project_quickstart_schema':SCHEMA,'release':result['release'],'current_cli':entry,'directory':str(dest),'kind':'ordinary_local_package','entry':'main','source':str(dest/'main.package.json'),'library_dir':str(dest/'library'),'library_lock':str(dest/'library.lock.json'),**receipt},0
 except OSError as e:
  if e.errno in (errno.EEXIST,errno.ENOTEMPTY):return fail('E_OUTPUT','Project directory appeared; concurrent creation not overwritten')
  if e.errno in (errno.ENOSYS,errno.EOPNOTSUPP,errno.EINVAL):return fail('E_TARGET_UNSUPPORTED','Exclusive new-directory publication unavailable; no replacing fallback')
  return fail('E_OUTPUT','Unable to prepare or exclusively publish fresh UTC project; no existing project changed')
 except (ValueError,KeyError,TypeError):return fail('E_PIN','Reviewed template or returned library lock differs')
 finally:
  if stage.is_dir():shutil.rmtree(stage)
def native_test(result,profile):
 entry=result['current_cli']
 with tempfile.TemporaryDirectory(prefix='bind-project-doctor-native-') as t:
  p=Path(t);demo=p/'demo';elf=p/'add.elf';receipt=Path(str(elf)+'.manifest.json')
  a,rc=delegation(entry,'new-project','--template','add','--directory',demo)
  if rc or not a.get('ok'):return {'profile':profile,'status':'refused','stage':'ordinary_file_template','code':a.get('code','E_ENGINE'),'error':a.get('error','Template failed')},1
  q,rc=delegation(entry,'compile','--source',demo/'main.bind.json','--language-profile',profile,'-o',elf)
  if rc or not q.get('ok'):return {'profile':profile,'status':'refused','stage':'actual_compile','code':q.get('code','E_ENGINE'),'error':q.get('error','Compile failed')},1
  if not elf.is_file() or not receipt.is_file() or elf.read_bytes()[:6]!=b'\x7fELF\x02\x01':
   return {'profile':profile,'status':'failed','stage':'actual_artifact','code':'E_ENGINE','error':'Expected actual ELF and construction manifest absent'},1
  y,rc=delegation(elf,'--args','{"a":2,"b":3}')
  if rc or not y.get('ok') or y.get('value')!=5:
   return {'profile':profile,'status':'failed','stage':'actual_run','code':y.get('code','E_VALIDATOR'),'error':'Actual compiled add did not return 5'},1
  return {'profile':profile,'status':'actual_compile_and_run_pass','native_value':5,'artifact_sha256':digest(elf),'manifest_sha256':digest(receipt),'source_sha256':digest(demo/'main.bind.json'),'scope':'Verified only this temporary ordinary pure file program, not existing constrained workspaces or every feature; temporary outputs removed'},0
def invoke(a,*,root,cli=None):
 result,rc=locate(root,cli)
 if rc:return result,rc
 entry=result['current_cli']
 from standard_capabilities import is_discovery,original_standard_argv
 from experiments.object_view import need
 if is_discovery(a):
  args=original_standard_argv(a,need)+['--capabilities-only']
  return delegation(entry,*args)
 if a.project_action=='inspect':return project_inspect.invoke(a,entry=entry,release=result['release'],cli_sha=result['entry_sha256'])
 if a.project_action=='compare-impact':return project_inspect.compare_impact(a,entry=entry,release=result['release'],cli_sha=result['entry_sha256'])
 if a.project_action=='context-pack':return project_context_pack.invoke(a,entry=entry,release=result['release'],cli_sha=result['entry_sha256'])
 if a.project_action=='doctor':
  response,rc=delegation(entry,'new-project','--template','add','--describe','--edit-profile','node-edit-v1')
  if rc or not response.get('ok') or response.get('files_created') or response.get('approval_granted'):
   return fail('E_ENGINE','Read-only onboarding descriptor failed',current_cli=entry)
  result.update({'platform':{'system':platform.system(),'machine':platform.machine()},'visible_tools':{k:bool(shutil.which(k))for k in ('python3','node','gcc-14','g++-14','java')},'tool_scope':'Presence only, not exact optional compiler, runtime or JDK verification','ordinary_demo_descriptor':response,'when_to_choose':{'ordinary_file':'new-project then run --source','editable_demo':'new-project --edit-profile node-edit-v1 with explicit demo policy acceptance','ordinary_file_or_locked_pure_package_native':'pure-typed-exits-v37, exact external toolchain still verified on compile','existing_workspace':'retain original accepted profile/core; do not switch to a named pure file profile','typed_workspace':'explicit typed-node-edit-v1 init; typed-port-edit-v1 is a separately initialized authority for persistent PortID and display order when supported. Neither is a new-project template','host_effect':'explicit precise host profile and grants, not pure native'},'known_tested_boundary':'V34 ordinary constrained demonstration workspace native emit refused E_PENDING, retain constraints; do not treat this doctor as proof a later version admits it'})
  standard_demo,standard_rc=delegation(entry,'new-project','--template','add','--describe','--standard','bind-0.1')
  if standard_rc or not standard_demo.get('ok') or standard_demo.get('files_created') or standard_demo.get('approval_granted'):
   return fail('E_ENGINE','Read-only standard onboarding descriptor failed',current_cli=entry)
  result.update({'standard_demo_descriptor':standard_demo,'recommended_new_project':'new-project --standard bind-0.1 --template add --describe','standard_workspace_workflow':'new-project or init --standard bind-0.1, independent policy, exact ProgramPin; then run/compile/query on the same workspace','legacy_workflows_scope':'The original when_to_choose and ordinary_demo_descriptor are retained for compatibility only, not recommended as another language standard.'})
  result['unified_standard_discovery']={'id':standard_entry.STANDARD,'normative_sha256':standard_entry.NORMATIVE_SHA256,'accepted_workspace_capability_command':'bind project doctor --workspace WORKSPACE --pin PROGRAM_PIN','same_capability_command':'bind project standard --workspace WORKSPACE --pin PROGRAM_PIN --capabilities-only','internal_engineering_scope_is_not_language_version':True,'no_automatic_migration_or_authorization':True}
  if getattr(a,'test_native',None):
   check,nrc=native_test(result,a.test_native);result['native_selfcheck']=check
   if nrc:result.update(ok=False,code=check['code'],error=check['error']);return result,nrc
  return result,0
 if a.template=='utc':return make_utc(a,result)
 if a.describe:
  if a.directory or a.accept_example_policy:return fail('E_INPUT','--describe is read-only; no directory or approval needed')
  args=['new-project','--template',a.template,'--describe']
  if a.editable:args+=['--edit-profile','node-edit-v1']
  return delegation(entry,*args)
 if a.directory is None:return fail('E_INPUT','Choose a new project directory, or use --describe')
 if a.accept_example_policy and not a.editable:return fail('E_INPUT','Only an explicitly editable demo accepts an example policy')
 if a.editable and not a.accept_example_policy:
  d,rc=delegation(entry,'new-project','--template',a.template,'--describe','--edit-profile','node-edit-v1')
  if rc:return d,rc
  return fail('E_APPROVAL','Review the synthetic practice cases and rerun with --accept-example-policy only if you accept them; no files created',demo=d)
 args=['new-project','--template',a.template,'--directory',a.directory]
 if a.editable:args+=['--demo-policy',POLICY[a.template],'--edit-profile','node-edit-v1']
 x,rc=delegation(entry,*args)
 if not rc and x.get('ok'):x['project_quickstart_schema']=SCHEMA;x['current_cli']=entry;x['release']=result['release']
 return x,rc
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--kit',type=Path,required=True)
 subs=p.add_subparsers(dest='command',required=True)
 register(subs)
 a=p.parse_args()
 x,rc=invoke(a,root=a.kit)
 print(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')))
 raise SystemExit(rc)
if __name__=='__main__':main()
