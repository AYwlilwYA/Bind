"""Current-install entry and beginner project aliases, without a new authority.
The release manifest and existing new-project command remain the only
sources of executable identity and program/workspace creation.
"""
from __future__ import annotations
import argparse,ctypes,errno,hashlib,json,os,platform,re,shutil,subprocess,sys,tempfile,stat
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
 goal_path=Path(__file__).resolve().parent/'standard_goal_diagnose.py'
 if not goal_path.is_file() or goal_path.is_symlink() or digest(goal_path)!='45780999faf6d8039f7ad1d9ac39bd822db0e2d18c7382f352d752aabd431fa8':raise ValueError('exact project goal diagnostic adapter differs')
 import standard_goal_diagnose
 standard_goal_diagnose.register(q,'goal')
 import standard_scope_view
 standard_scope_view.register(q)
 if digest(Path(__file__).resolve().parent/'project_file_recipe.py')!='dcdafc5c1ae9a373834b798689d872d89a7a70bdc75fbdca3fc08c774af39956':raise ValueError('exact file recipe adapter differs')
 import project_file_recipe
 project_file_recipe.register(q)
 if digest(Path(__file__).resolve().parent/'project_library_workflow.py')!='233113e59fa9c7728cbc74f10b325847aec1e76d614bb8d572cf574738dd3db2':raise ValueError('exact library workflow adapter differs')
 import project_library_workflow
 project_library_workflow.register(q)
 if digest(Path(__file__).resolve().parent/'source_local_workspace.py')!='b5150954c54f4d1126512532cf22b066d33a4baa351516635c92d19348656618' or digest(Path(__file__).resolve().parent/'source_local_text.py')!='294cfacaf1fec8a712c5c4045fa11ab24769539bb64ee7e6d7d6868977e5702e' or digest(Path(__file__).resolve().parent/'source_local_text_edit.py')!='8daa440172cd5a45b07802ce029d48740b2b847efe0d9b3fa2c3ba9d2054fc60':raise ValueError('exact local source development adapter differs')
 import source_local_workspace
 source_local_workspace.register(q)
 g=q.add_parser('guide',help='Small read-only workflow/route index; exact accepted capability only when explicit workspace/Pin supplied')
 gsel=g.add_mutually_exclusive_group()
 gsel.add_argument('--topic',dest='guide_topic',choices=('start','terminal','graph','native','library','file','interop','goal','inspect','update'))
 gsel.add_argument('--route',dest='guide_route',help='Exact actual command path such as project/library/prepare')
 gsel.add_argument('--feature',dest='guide_feature',help='Single original accepted capability feature ID')
 g.add_argument('--workspace',dest='guide_workspace',type=Path)
 g.add_argument('--pin',dest='guide_pin',type=Path)
 g.add_argument('--historical',dest='guide_historical',action='store_true')
 g.add_argument('--max-bytes',dest='guide_max_bytes',type=int,default=8192)
 g.add_argument('--offset',dest='guide_offset',type=int,default=0)
 g.add_argument('--limit',dest='guide_limit',type=int,default=8)
 g.set_defaults(_guide_route_tree=subs)
 doc=q.add_parser('doctor',help='Identify newest complete install, entry and core; no writes by default')
 doc.add_argument('--workspace',type=Path,help='Exact accepted workspace for read-only capability discovery')
 doc.add_argument('--pin',type=Path,help='Exact accepted ProgramPin; no implicit head')
 doc.add_argument('--historical',action='store_true',help='Explicit exact historical accepted pin')
 doc.add_argument('--test-native',nargs='?',const='pure-typed-exits-v37',choices=NATIVE_PROFILES,help='Explicit temporary pure-native compile and actual run test; no user project or cache writes')
 n=q.add_parser('new',help='Existing new-project, with explicit optional editable demo')
 n.add_argument('--template',choices=tuple(POLICY)+('utc','graph','terminal','terminal-stdin','receiving'),required=True)
 n.add_argument('--standard',choices=('bind-0.1',),help='Use the same frozen standard as new-project')
 n.add_argument('--demo-policy',choices=('hello-exact-v1','add-three-cases-v1','graph-four-cases-v1','terminal-six-cases-v1','terminal-stdin-nine-cases-v1'),help='Explicit standard practice policy, not production approval')
 n.add_argument('--directory',type=Path)
 n.add_argument('--describe',action='store_true')
 n.add_argument('--editable',action='store_true',help='Create a fresh node-edit-v1 demo workspace instead of an ordinary file')
 n.add_argument('--accept-example-policy',action='store_true',help='Accept only the displayed synthetic practice cases')
 local=q.add_parser('rules',help='Review a local independent policy and its exact digest; no approval')
 local.add_argument('--policy',type=Path,default=Path('policy.json'))
 local.add_argument('--previous-workspace',type=Path,help='Compare against explicit current accepted finite-policy workspace, read-only')
 local.add_argument('--previous-pin',type=Path,help='Exact original current ProgramPin paired with --previous-workspace')
 local.add_argument('--transition-offset',type=int,default=0)
 local.add_argument('--transition-limit',type=int,default=32)
 local.add_argument('--expected-transition-sha256')
 local=q.add_parser('policy-branch',help='Explicit separately approved finite rules + authenticated structural draft into NEW independent graph Store; never rewrites old policy')
 for flag in ('previous-workspace','previous-pin','policy','draft','directory'):
  local.add_argument('--'+flag,type=Path,required=True)
 for flag in ('approved-spec-sha256','policy-raw-sha256','draft-sha256','expected-transition-sha256'):
  local.add_argument('--'+flag,required=True)
 local=q.add_parser('policy-epoch-transition',help='Explicit independently approved SAME Store policy epoch + exact graph request, complete new Gate and atomic SQLite CAS')
 for flag in ('previous-workspace','previous-pin','policy','request','directory'):
  local.add_argument('--'+flag,type=Path,required=True)
 for flag in ('approved-spec-sha256','policy-raw-sha256','request-raw-sha256','expected-transition-sha256'):
  local.add_argument('--'+flag,required=True)
 local.add_argument('--allow-ordinary-edit',action='store_true',help='Explicit first interval-aware epoch authoring; existing prior epoch locators must be explicitly adopted')
 local.add_argument('--structural-draft-sha256',help='Explicit exact checked v2 structural draft raw SHA; required for independent policy transition using v2 request only')
 local.add_argument('--preview-token',help='Exact original locked scalar proposal preview token; only locked ordinary policy epoch transition')
 local=q.add_parser('policy-epoch-adopt',help='Explicit exact current old epoch Pin to new interval-aware locator; no DB write or policy migration')
 local.add_argument('--locator',type=Path,required=True)
 local.add_argument('--pin',type=Path,required=True)
 local.add_argument('--directory',type=Path,required=True)
 local.add_argument('--allow-ordinary-edit',action='store_true',help='Explicit ordinary edit within already authorized epoch scope')
 local=q.add_parser('policy-epoch-read',help='Read exact current or historical Pin under its authenticated epoch; read-only, no Gate rerun or run/edit grant')
 local.add_argument('--locator',type=Path,required=True)
 local.add_argument('--pin',type=Path,help='Explicit prior/current Pin; omit to recover verified current Pin after publication interruption')
 local=q.add_parser('batch-gate-audit',help='Read-only reconstruct original exact pure Gate from separate pinned source and independent IR batches')
 for flag in ('workspace','pin'):
  local.add_argument('--'+flag,type=Path,required=True)
 local=q.add_parser('batch-gate-start',help='Explicit fresh pure batch Store with independently approved policy; never migrate existing authority')
 for flag in ('source','policy','directory'):
  local.add_argument('--'+flag,type=Path,required=True)
 for flag in ('source-raw-sha256','policy-raw-sha256','approved-spec-sha256'):
  local.add_argument('--'+flag,required=True)
 local=q.add_parser('batch-gate-read',help='Read exact explicit fresh batch scope; no ordinary legacy authority migration')
 local.add_argument('--locator',type=Path,required=True)
 local.add_argument('--pin',type=Path,help='Exact separate Pin; omit only for anchored recovery locator')
 local=q.add_parser('plan',help='Read-only exact ordinary pure single-root source admission; no approval or project creation')
 local.add_argument('--source',type=Path)
 local.add_argument('--policy',type=Path)
 local.add_argument('--text-source',type=Path,help='Fresh ordinary Bind text draft (no accepted source yet)')
 local.add_argument('--rules-text',type=Path,help='Separately authored literal independent cases')
 local.add_argument('--review',type=Path,help='New cold text review receipt, includes complete independent rules')
 local.add_argument('--text-package',default=None)
 local.add_argument('--text-version',default=None)
 local.add_argument('--text-entry',default=None)
 local.add_argument('--library-lock',type=Path,help='Optional existing exact local lock, paired with --library-dir; omit both for default authenticated installed catalogue use.')
 local.add_argument('--library-dir',type=Path,help='Optional explicit local sources; omit for default current installed catalogue use (requires authentic installed catalogue).')
 local=q.add_parser('start',help='Start a new standard workspace from local source + explicitly approved rules; never overwrite or migrate')
 local.add_argument('--source',type=Path)
 local.add_argument('--policy',type=Path)
 local.add_argument('--approved-spec-sha256')
 local.add_argument('--review',type=Path,help='Exact cold text review receipt created by project plan')
 local.add_argument('--review-sha256',help='Exact token returned by project plan; copy the complete start_command')
 local.add_argument('--accept-reviewed-rules',action='store_true',help='Explicit acceptance of the independently authored complete rules in the exact reviewed draft')
 editor=local.add_mutually_exclusive_group();editor.add_argument('--edit-graph',action='store_true');editor.add_argument('--edit-multi-entry',action='store_true')
 for cmd,help in (('run','Run the explicit accepted local pin'),('compile','Compile the explicit accepted local pin to a new artifact'),('graph','Read the accepted local graph directory and chosen definitions')):
  local=q.add_parser(cmd,help=help);local.add_argument('--pin',type=Path,default=None if cmd=='run' else Path('pin.json'))
  if cmd=='run':local.add_argument('--locator',type=Path,help='Explicit pinned authority locator; no implicit migration')
  if cmd=='run':
   inputs=local.add_mutually_exclusive_group();inputs.add_argument('--args-file',type=Path);inputs.add_argument('--args');inputs.add_argument('--args-text',type=Path,help='Readable literal data for exact current locked or unlocked single-value static scalar GraphMove Bind 0.1 workspace');local.add_argument('--entry',help='Explicit accepted entry DefID for a multi-entry project')
  elif cmd=='compile':
   local.add_argument('--output',type=Path,required=True);local.add_argument('--manifest',type=Path);local.add_argument('--single-image',action='store_true');local.add_argument('--target',choices=('tool','terminal','terminal-stdin','freestanding-object','freestanding-borrowed-object','freestanding-borrowed-view-object','freestanding-byte-output-object','c-abi-native-product'),default='tool',help='tool retains JSON artifact; terminal and terminal-stdin emit apps; freestanding-object emits checked scalar AMD64 .o; freestanding-borrowed-object emits checked read-only byte-span AMD64 .o; freestanding-borrowed-view-object returns checked read-only byte view AMD64 .o; freestanding-byte-output-object returns bounded generated byte output AMD64 .o (not executable); c-abi-native-product emits checked fixed i64/Bool product ELF, C header and manifest')
   local.add_argument('--cabi-export',action='append',default=[],help='Explicit alias=exact accepted root DefID for c-abi-native-product')
   local.add_argument('--cabi-fuel',type=int,help='Explicit bounded per-call fuel for c-abi-native-product')
   local.add_argument('-O',dest='optimization',choices=('0','1','2','3','s'),help='Explicit LLVM on current accepted pure signed-i64 GraphMove checked schema1 freestanding-object; omitted keeps original backend')
  else:
   local.add_argument('--definition',help='Exact DefID for one local source graph');local.add_argument('--max-bytes',type=int,default=65536);local.add_argument('--references',action='store_true',help='Show exact incoming call-site witnesses for selected definition')
 imp=q.add_parser('impact',help='Read-only current ordinary graph edit impact: original finite Gate, explicit input probes and optional independent reference',description='Exact current installed ordinary unlocked static scalar GraphMove only. Observe one stable scalar literal or binary comparator edit with the original finite Gate and source/checked-IR probes. No commit, new approval, host grant, or proof of all inputs.')
 imp.add_argument('--pin',type=Path,required=True,help='Exact current accepted ProgramPin in ordinary project directory')
 imp.add_argument('--request-file',type=Path,required=True,help='One exact supported ordinary graph leaf/comparator edit request')
 imp.add_argument('--cases-file',type=Path,help='Optional explicit finite cases / independent expected+reference or bounded i64 domain; no approval')
 flow=q.add_parser('flow',help='Read-only ordinary checked static flow outline and optional new diagram',description='Exact current ordinary GraphMove static CFG, possible paths, not actual execution or causal target comparison. No Store writes, approval or runtime.')
 flow.add_argument('--pin',type=Path,required=True,help='Exact current accepted ProgramPin')
 flow.add_argument('--definition',help='Exact checked DefID for expanded flow; omit for call overview')
 flow.add_argument('--output',type=Path,help='Optional new .dot or .svg outside installed kit; bounded exact static diagram')
 branch=q.add_parser('branch',help='Exact ordinary scalar branch observation and optional bounded witness',description='Read-only selected ordinary pure acyclic scalar GraphMove. No approval or Store write; without request-file static branch catalog only. With request observe original cases and optionally search one explicit missing target; no inferred expected values.')
 branch.add_argument('--pin',type=Path,required=True,help='Exact current accepted ProgramPin')
 branch.add_argument('--request-file',type=Path,help='Explicit typed domain, independent reference cases and optional exact branch target. Omit for static catalog only')
 branch.add_argument('--searches',type=int,choices=(0,1),default=0,help='Explicit at most one selected missing outcome search; default none')
 branch.add_argument('--trace-limit',type=int,default=640,help='Bounded actual trace 1..640; incomplete UNKNOWN')
 branch.add_argument('--output',type=Path,required=True,help='NEW external evidence directory, outside project authority and installed kit')
 for cmd in ('preview','commit'):
  local=q.add_parser(cmd,help='Original exact pinned small-submit '+cmd+'; explicit request'+(' and prior preview token'if cmd=='commit'else''))
  local.add_argument('--pin',type=Path);local.add_argument('--locator',type=Path,help='Explicit pinned authority locator; no implicit migration');local.add_argument('--request-file',type=Path,required=True)
  if cmd=='commit':
   local.add_argument('--preview-token',required=True)
   local.add_argument('--next-locator-directory',type=Path,help='New explicit epoch locator output directory (epoch scope only)')
   local.add_argument('--next-pin',type=Path,help='Save this exact accepted commit Pin as a NEW file, not a later head; no overwrite')
 local=q.add_parser('current-pin',help='Explicitly save the actual currently accepted pin as a new file; never overwrite an old pin')
 local.add_argument('--output',type=Path,required=True)
 local=q.add_parser('snapshot-source',help='Write a new exact accepted ordinary editable source snapshot for a separately approved new project')
 local.add_argument('--pin',type=Path,default=Path('pin.json'));local.add_argument('--output',type=Path,required=True)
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

LOCAL_ACTIONS=('policy-epoch-adopt','policy-epoch-transition', 'policy-epoch-read', 'batch-gate-audit', 'batch-gate-start', 'batch-gate-read', 'policy-branch', 'rules', 'plan', 'start', 'run', 'compile', 'graph', 'preview', 'commit', 'current-pin', 'snapshot-source')
def policy_read(path):
 # Match canonical JSON hashing used by original approval module, but never
 # claim these rules approved or semantically valid from parsing alone.
 def pairs(xs):
  d={}
  for k,v in xs:
   if k in d:raise ValueError('duplicate JSON key')
   d[k]=v
  return d
 def invalid(x):raise ValueError('nonfinite JSON value')
 fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK)
 with os.fdopen(fd,'rb')as f:
  st=os.fstat(f.fileno())
  if not stat.S_ISREG(st.st_mode)or st.st_size>8*1024*1024:raise ValueError('expected bounded regular policy JSON')
  b=f.read(8*1024*1024+1)
  if len(b)>8*1024*1024:raise ValueError('policy too large')
 v=json.loads(b,object_pairs_hook=pairs,parse_constant=invalid)
 if not isinstance(v,dict)or v.get('schema')!='bind-approved-flat-workspace-v1' or not isinstance(v.get('cases'),list):raise ValueError('expected original independent workspace policy')
 raw=json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
 return v,hashlib.sha256(raw).hexdigest()

def new_source_snapshot(path):
 # This is input capture, not a second persistent authority. The strict
 # checker and delegated init consume the very same private temporary bytes.
 def pairs(xs):
  d={}
  for k,v in xs:
   if k in d:raise ValueError('duplicate JSON key')
   d[k]=v
  return d
 def invalid(x):raise ValueError('nonfinite JSON value')
 fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK)
 with os.fdopen(fd,'rb')as f:
  a=os.fstat(f.fileno())
  if not stat.S_ISREG(a.st_mode)or a.st_size>8*1024*1024:raise ValueError('expected bounded regular canonical source JSON')
  raw=f.read(8*1024*1024+1);b=os.fstat(f.fileno())
 def identity(x):return (x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
 if len(raw)>8*1024*1024 or identity(a)!=identity(b)or identity(b)!=identity(path.stat()):raise ValueError('source changed during exact input capture')
 source=json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid)
 return source,raw

def pure_single_root(source,rules):
 # Reject unknown execution, constraints, ambiguous roots or callable source.
 # Does not validate source or grant any scope; exact check/init still required.
 if not isinstance(source,dict)or source.get('schema')!=standard_entry.SOURCE_SCHEMA or source.get('constraints') or 'execution'in rules:return None
 if source.get('port_encoding')!=standard_entry.DIRECT_ENCODING or source.get('invoke_encoding')!=standard_entry.INVOKE_ENCODING:return None
 roles=source.get('role_scope');entry=source.get('entry');cases=rules.get('cases')
 if not isinstance(roles,list)or not isinstance(entry,dict)or not isinstance(cases,list)or not cases:return None
 if set(entry)!={'package','version','def'}or not all(isinstance(v,str)and v for v in entry.values()):return None
 root=entry['package']+'@'+entry['version']+'::'+entry['def']
 if any(not isinstance(c,dict)or c.get('entry')!=root for c in cases):return None
 return root

def plan_pure_source(entry,path,source,raw,rules,h):
 root=pure_single_root(source,rules)
 if root is None:return fail('E_SCOPE','This read-only plan only covers one ordinary pure direct-static root; use the existing explicit standard workflow for other scopes. No permission or approval inferred.')
 # The default checker is still authoritative. The only fallback is its exact
 # known old role/keep refusal, and then the existing strict role-control check.
 x,rc=delegation(entry,'check','--standard','bind-0.1','--source',path)
 chosen='ordinary';default_refusal=None
 if rc or not x.get('ok'):
  if not (source['role_scope'] and x.get('code')=='E_SCOPE'and x.get('error')=='only existing once activation in role block'):
   return x,rc or 1
  default_refusal={'code':x['code'],'error':x['error']}
  x,rc=delegation(entry,'check','--standard','bind-0.1','--role-control','--source',path)
  if rc or not x.get('ok'):return {**x,'default_refusal':default_refusal,'approval_granted':False,'workspace_created':False},rc or 1
  chosen='role_control'
 c=x.get('core',{});p=x.get('program',{});st=x.get('standard',{})
 # Never interpret a receipt as a grant or accepted Store. Bind exactly the
 # canonical source hash, standard, core, entry and actual independent IR.
 source_sha=hashlib.sha256(json.dumps(source,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
 if not(x.get('business_accepted')is False and x.get('workspace_created')is False and p.get('store_id')is None and p.get('snapshot_sha256')is None and p.get('source_sha256')==source_sha and st.get('id')==standard_entry.STANDARD and st.get('normative_sha256')==standard_entry.NORMATIVE_SHA256 and x.get('engine',{}).get('sha256')==standard_entry.CORE_SHA and c.get('entry')==root and type(c.get('effect_mask'))is int and c['effect_mask']==0 and c.get('requires_atomic')is False and c.get('may_pause')is False and c.get('independent_transport_verified')is True and c.get('checked_ir_serializable')is True and isinstance(c.get('checked_ir_sha256'),str)and re.fullmatch(r'[0-9a-f]{64}',c['checked_ir_sha256']) and (chosen!='role_control' or st==standard_entry.standard_meta(standard_entry.ROLE_CONTROL))):
  return fail('E_ENGINE','Exact read-only pure source preflight evidence differs; no scope selected')
 if digest(path)!=hashlib.sha256(raw).hexdigest():return fail('E_STALE','Captured canonical source changed during exact preflight')
 return {'ok':True,'schema':'bind-project-pure-admission-plan-v1','standard':standard_entry.STANDARD,'normative_sha256':standard_entry.NORMATIVE_SHA256,'selection':chosen,'source_sha256':source_sha,'input_bytes_sha256':hashlib.sha256(raw).hexdigest(),'policy_sha256':h,'entry':root,'checked_ir_sha256':c['checked_ir_sha256'],'original_case_count':len(rules['cases']),'default_refusal':default_refusal,'business_accepted':False,'approval_granted':False,'workspace_created':False,'scope':'Read-only exact pure source preflight only; project start repeats admission as needed and the original independent full Gate before accepting a new Store. No host permission, editor promotion or migration.'},0

def save_exact_pin(path,pin):
 # Same-directory exclusive publish; no replace even if another writer races.
 if not isinstance(pin,dict)or set(pin)!={'store_id','revision','snapshot_sha256','source_schema','source_sha256'} or not isinstance(pin.get('store_id'),str)or type(pin.get('revision'))is not int:raise ValueError('missing actual accepted ProgramPin')
 for k in ('snapshot_sha256','source_sha256'):
  if not isinstance(pin[k],str)or not re.fullmatch(r'[0-9a-f]{64}',pin[k]):raise ValueError('invalid actual ProgramPin digest')
 return save_new_json(path,pin)

def save_new_json(path,value):
 path=Path(path).absolute()
 if not path.parent.is_dir()or os.path.lexists(path):raise FileExistsError(str(path))
 fd,n=tempfile.mkstemp(prefix='.bind-project-pin-',dir=path.parent);tmp=Path(n)
 try:
  with os.fdopen(fd,'wb')as f:
   f.write(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()+b'\n');f.flush();os.fsync(f.fileno())
  exclusive_publish(tmp,path)
 finally:
  if tmp.exists():tmp.unlink()

def terminal_adapter():
 if digest(Path(__file__).resolve().parent/'project_terminal.py')!='55c69c19f053f889208cf028ea19bf562b2de1b2268d2d3c0fef028c061aa6f2':raise ValueError('exact terminal project adapter differs')
 import project_terminal
 return project_terminal

def stdin_terminal_adapter():
 if digest(Path(__file__).resolve().parent/'project_stdin_terminal.py')!='f5abfc14265e6e06db4cd51fa94e5d5bec46f1123a15297868ac1b7df1963e5a':raise ValueError('exact stdin terminal project adapter differs')
 import project_stdin_terminal
 return project_stdin_terminal

def freestanding_adapter():
 if digest(Path(__file__).resolve().parent/'project_freestanding.py')!='77fd5cde19862bb030b3ab04d00bf038423c5fdd864b8e74228cf0029baff73f':raise ValueError('exact accepted freestanding project adapter differs')
 import project_freestanding
 return project_freestanding

def borrowed_adapter():
 if digest(Path(__file__).resolve().parent/'project_borrowed_object.py')!='c10a21f15573a84c7ddd4ce9d63f79501c25d2ab58275e4aac0f758583a9f5eb':raise ValueError('exact accepted borrowed object project adapter differs')
 import project_borrowed_object
 return project_borrowed_object

def borrowed_view_adapter():
 if digest(Path(__file__).resolve().parent/'project_borrowed_view_object.py')!='1ce9d39a86cd85b340a7a04034cdf671d988e8691208e30e3aeff7528ee7f5a7':raise ValueError('exact accepted borrowed view object project adapter differs')
 import project_borrowed_view_object
 return project_borrowed_view_object

def byte_output_adapter():
 if digest(Path(__file__).resolve().parent/'project_byte_output_object.py')!='3d9b2ade379f313bce42c22e3025437f4d9cc9f8c9b0e524ab7c8d54b0f4716b':raise ValueError('exact accepted byte-output object project adapter differs')
 import project_byte_output_object
 return project_byte_output_object

EPOCH_V114_SHA='be04583f757a0c99c802ccd883da9f58e6bc968cca1fd3e84e977a509e8e3668'
EPOCH_INTERVAL_SHA='2929d1d44b76209cae016fc38a511df4798fbd415174c6534d8a7eefcf2e0ec6'
EPOCH_V2_SHA='91a6dce18ed3945ba315111ff5135b6e79a408c7c8c0adfcddbb8eb80a9e7193'
EPOCH_SCALAR_SHA='7219e694f25f4b45851ead9399cb3887a879823ea22be373a3af64eb90124c23'
EPOCH_BATCH_SHA='224e0e3967a879e88ef94c99784c24cb3cbb38f2b332bb9b17d5c4007d5b9a21'
EPOCH_LOCKED_SHA='633162d6fd791da4599d9145e911855b243bf8e0a1fbaf145a1d7353e0873944'
EPOCH_LOCATOR_SCHEMA='bind-standard-policy-epoch-locator-v1'
def plain_locked_epoch_locator(loc,root):
 return (type(loc)is dict and set(loc)=={'schema','kind','database','store_id','writable','policy','approved_spec_sha256','core','core_sha256','edit_profile'} and loc.get('schema')=='bind-public-workspace-v1' and loc.get('kind')=='flat' and loc.get('edit_profile')=='standard-0.1-workbench-direct-large-locked' and loc.get('writable') is True and loc.get('core_sha256')=='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8' and loc.get('core')==str(Path(root)/'bind-v37-flow-fix/bind-core-flow-fix'))
def locator_document(path):
 p=Path(__file__).resolve().parent/'project_policy_transition_review.py'
 if not p.is_file()or p.is_symlink()or digest(p)!='73a1db0f9c4f5db375a83d1acce3420d2095655d856f4d0d428639fe0ae9648a':raise ValueError('Exact explicit locator reader differs')
 from project_policy_transition_review import capture,parse,need
 value=parse(capture(Path(path).absolute(),65536)[0]);need(type(value)is dict,'E_INPUT','explicit exact locator object required');return value
def epoch_module(which):
 p=Path(__file__).resolve().parent/('project_policy_epochs.py' if which==EPOCH_V114_SHA else 'project_policy_epoch_structural_v2.py' if which==EPOCH_V2_SHA else 'project_policy_epoch_scalar_formal.py' if which==EPOCH_SCALAR_SHA else 'project_policy_epoch_fresh_batch.py' if which==EPOCH_BATCH_SHA else 'project_policy_epoch_locked.py' if which==EPOCH_LOCKED_SHA else 'project_policy_epoch_ordinary.py')
 if which not in (EPOCH_V114_SHA,EPOCH_INTERVAL_SHA,EPOCH_V2_SHA,EPOCH_SCALAR_SHA,EPOCH_BATCH_SHA,EPOCH_LOCKED_SHA) or not p.is_file()or p.is_symlink()or digest(p)!=which:raise ValueError('Exact independent policy epoch adapter differs')
 if which==EPOCH_V114_SHA:
  import project_policy_epochs
  return project_policy_epochs
 if which==EPOCH_V2_SHA:
  import project_policy_epoch_structural_v2
  return project_policy_epoch_structural_v2
 if which==EPOCH_SCALAR_SHA:
  import project_policy_epoch_scalar_formal
  return project_policy_epoch_scalar_formal
 if which==EPOCH_BATCH_SHA:
  import project_policy_epoch_fresh_batch
  return project_policy_epoch_fresh_batch
 if which==EPOCH_LOCKED_SHA:
  import project_policy_epoch_locked
  return project_policy_epoch_locked
 import project_policy_epoch_ordinary
 return project_policy_epoch_ordinary

def epoch_route(which,method,a,result,**kwargs):
 if which not in (EPOCH_V2_SHA,EPOCH_SCALAR_SHA,EPOCH_BATCH_SHA,EPOCH_LOCKED_SHA):return getattr(epoch_module(which),method)(a,result,**kwargs)
 from project_policy_transition_review import capture,need
 path=Path(__file__).resolve().parent/('project_policy_epoch_structural_v2.py' if which==EPOCH_V2_SHA else 'project_policy_epoch_scalar_formal.py' if which==EPOCH_SCALAR_SHA else 'project_policy_epoch_locked.py' if which==EPOCH_LOCKED_SHA else 'project_policy_epoch_fresh_batch.py');raw=capture(path);need(hashlib.sha256(raw[0]).hexdigest()==which and stat.S_IMODE(raw[1][2])==0o644,'E_ENGINE','exact installed v2 adapter bytes/mode required')
 module=epoch_module(which);need(Path(module.__file__).absolute()==path and capture(path)==raw,'E_ENGINE','exact dispatched v2 adapter file identity required')
 return getattr(module,method)(a,result,adapter=(path,raw,which),**kwargs)

def local_project(a,result,Workspace=None,exact_config=None,read_json=None,publish_files=None):
 entry=result['current_cli'];cwd=Path.cwd()
 if cwd.is_relative_to(Path(result['root'])):return fail('E_SCOPE','Use an ordinary project directory outside the installed kit')
 workspace=cwd/'workspace.json';pin=cwd/'pin.json';db=cwd/'program.sqlite'
 if (a.project_action=='plan' and any(getattr(a,k,None) is not None for k in ('text_source','rules_text','review','text_package','text_version','text_entry','library_lock','library_dir'))) or (a.project_action=='start' and (a.review is not None or a.accept_reviewed_rules or a.review_sha256 is not None)):
  p=Path(__file__).resolve().parent/'project_text_bootstrap.py'
  if not p.is_file()or p.is_symlink()or digest(p)!='12ff10582e045901f77ab816aa12f597761ca8746fb14a409b44561d45d52103':return fail('E_ENGINE','Exact cold text drafting adapter differs')
  import project_text_bootstrap,text_projection
  try:
   # Explicit legacy-refused all-module manifest uses a separate review schema.
   # Old single-file/source-local/catalogue routes remain exactly below.
   multi=False
   if a.project_action=='plan' and a.text_source is not None:
    import ast
    _,raw=project_text_bootstrap.capture(a.text_source);tree=project_text_bootstrap.parse(raw)
    multi=any(isinstance(n,ast.Expr)and isinstance(n.value,ast.Call)and isinstance(n.value.func,ast.Name)and n.value.func.id=='module'for n in tree.body)
   elif a.project_action=='start' and a.review is not None:
    _,raw=project_text_bootstrap.capture(a.review);doc=__import__('library_lock').parse(raw)
    multi=type(doc)is dict and type(doc.get('schema'))is str and doc['schema'].startswith('bind-cold-module-text-')
   if multi:
    mod=Path(__file__).resolve().parent/'project_multifile_text.py'
    if not mod.is_file()or mod.is_symlink()or mod.resolve()!=mod or digest(mod)!='90a0f52cf478c1ab5a5b45cd313a8ddc8bda195effb761052101eb95dae26565':return fail('E_ENGINE','Exact multi-file text drafting adapter differs')
    sys.dont_write_bytecode=True # new selected adapter only
    import project_multifile_text
    if Path(project_multifile_text.__file__).absolute()!=mod:return fail('E_ENGINE','Exact multi-file drafting adapter module differs')
    return project_multifile_text.run(a,result,sys.modules[__name__],Workspace=Workspace,exact_config=exact_config)
   # Existing explicit lock and source-local paths stay under the old pinned
   # bootstrap. A reserved catalogue-review dependency path must never fall
   # back to ordinary start if its exact provenance is absent or changed.
   c=Path(__file__).resolve().parent/'project_catalog_text_bootstrap.py'
   if not c.is_file()or c.is_symlink()or digest(c)!='526a3514190ec5fcda7131a0397bb7e2efa33b2410c7914fa0bb5815fe0903e1':return fail('E_ENGINE','Exact catalogue cold-text adapter differs')
   import project_catalog_text_bootstrap
   if Path(project_catalog_text_bootstrap.__file__).absolute()!=c:return fail('E_ENGINE','Exact dispatched catalogue cold-text adapter differs')
   if project_catalog_text_bootstrap.selected(a):
    return project_catalog_text_bootstrap.run(a,result,sys.modules[__name__],Workspace=Workspace,exact_config=exact_config)
   return project_text_bootstrap.run(a,result,sys.modules[__name__],Workspace=Workspace,exact_config=exact_config)
  except (text_projection.TextRefusal,OSError,ValueError,TypeError,KeyError)as e:return fail(getattr(e,'code','E_INPUT'),str(e))
 # Readable data is initially admitted only on the normal installed workspace.
 if a.project_action=='run' and getattr(a,'args_text',None) is not None:
  if a.pin is None:return fail('E_PIN','Readable args requires an explicit current --pin')
  if a.locator is not None or a.entry is not None:return fail('E_SCOPE','Readable args currently supports only ordinary default checked root, no explicit alternate locator or entry')
 # Explicit locator routes are separate authority scopes, never fallback.
 if a.project_action in ('run','preview','commit'):
  if a.locator is not None:
   if a.pin is None:return fail('E_PIN','Explicit locator requires a separately selected --pin')
   try:loc=locator_document(a.locator)
   except (OSError,ValueError,TypeError,KeyError)as e:return fail(getattr(e,'code','E_INPUT'),str(e))
   if loc.get('schema')==EPOCH_LOCATOR_SCHEMA:
    if loc.get('epoch_adapter_sha256') not in (EPOCH_INTERVAL_SHA,EPOCH_V2_SHA,EPOCH_SCALAR_SHA,EPOCH_BATCH_SHA,EPOCH_LOCKED_SHA):return fail('E_SCOPE','Old epoch locator requires explicit policy-epoch-adopt; recovery reader remains separate')
    if loc.get('epoch_adapter_sha256')==EPOCH_LOCKED_SHA and a.project_action=='commit':return fail('E_SCOPE','Locked epoch currently supports rule transition, read/run/preview only; same-policy commit not admitted')
    if getattr(a,'next_pin',None) is not None:return fail('E_INPUT','Epoch commit needs --next-locator-directory, not --next-pin')
    if a.project_action=='commit' and a.next_locator_directory is None:return fail('E_OUTPUT','Epoch commit requires a new explicit --next-locator-directory')
    import sqlite3
    try:return epoch_route(loc['epoch_adapter_sha256'],'ordinary',a,result,publish_files=publish_files)
    except sqlite3.Error as e:return fail('E_STORE',str(e))
    except (OSError,ValueError,TypeError,KeyError)as e:return fail(getattr(e,'code','E_INPUT'),str(e))
   if getattr(a,'next_locator_directory',None) is not None:return fail('E_SCOPE','Next locator directory requires explicit supported epoch scope')
   p=Path(__file__).resolve().parent/'project_batch_ordinary.py'
   old=p.with_name('project_batch_gate.py')
   if not p.is_file()or p.is_symlink()or digest(p)!='25437e218109c8d54e59143e63f0e03d0adfbc2f1ea6baf6094bd4814d175aac'or not old.is_file()or old.is_symlink()or digest(old)!='715e30399fd9fe2865300dfab7302d4f3d8cbda1ed5a6a8fea49963296e87a79':return fail('E_ENGINE','Exact explicit batch ordinary adapter differs')
   import sqlite3,project_batch_ordinary
   try:
    kind=project_batch_ordinary.locator_kind(a.locator)
    if kind!=project_batch_ordinary.batch.LOCATOR or loc.get('schema')!=kind:return fail('E_SCOPE','Unsupported explicit ordinary locator schema; no fallback or recovery edit')
    return project_batch_ordinary.invoke(a,result,publish_files=publish_files)
   except project_batch_ordinary.Error as e:return fail(e.code,str(e))
   except sqlite3.Error as e:return fail('E_STORE',str(e))
   except (OSError,ValueError,TypeError,KeyError)as e:return fail(getattr(e,'code','E_INPUT'),str(e))
  if getattr(a,'next_locator_directory',None) is not None:return fail('E_SCOPE','Next locator directory requires explicit supported epoch scope')
  if a.pin is None:a.pin=Path('pin.json')
 if a.project_action in ('policy-epoch-transition','policy-epoch-read','policy-epoch-adopt'):
  import sqlite3
  try:
   if a.project_action=='policy-epoch-read':
    loc=locator_document(a.locator)
    if loc.get('schema')!=EPOCH_LOCATOR_SCHEMA:return fail('E_SCOPE','Explicit epoch locator required; no fallback')
    return epoch_route(loc.get('epoch_adapter_sha256'),'read',a,result)
   if a.project_action=='policy-epoch-adopt':
    loc=locator_document(a.locator)
    if loc.get('schema')!=EPOCH_LOCATOR_SCHEMA or loc.get('epoch_adapter_sha256') not in (EPOCH_V114_SHA,EPOCH_INTERVAL_SHA,EPOCH_V2_SHA,EPOCH_SCALAR_SHA):return fail('E_SCOPE','Exact old epoch locator only; no implicit upgrade or recovery edit')
    return epoch_route(EPOCH_INTERVAL_SHA if loc['epoch_adapter_sha256']==EPOCH_V114_SHA else EPOCH_V2_SHA if loc['epoch_adapter_sha256']==EPOCH_INTERVAL_SHA else EPOCH_SCALAR_SHA if loc['epoch_adapter_sha256']==EPOCH_V2_SHA else EPOCH_BATCH_SHA,'adopt',a,result,publish_files=publish_files)
   loc=locator_document(a.previous_workspace)
   if loc.get('schema')==EPOCH_LOCATOR_SCHEMA:
    which=loc.get('epoch_adapter_sha256')
    if a.allow_ordinary_edit:return fail('E_SCOPE','Do not change an existing epoch permission during transition; explicit adoption required')
   elif loc.get('schema')=='bind-public-workspace-v1':which=EPOCH_LOCKED_SHA if plain_locked_epoch_locator(loc,result['root']) else EPOCH_V2_SHA if a.structural_draft_sha256 is not None else EPOCH_INTERVAL_SHA if a.allow_ordinary_edit else EPOCH_V114_SHA
   else:return fail('E_SCOPE','Exact original ordinary or existing epoch locator required')
   if a.structural_draft_sha256 is not None and which not in (EPOCH_V2_SHA,EPOCH_SCALAR_SHA,EPOCH_BATCH_SHA):return fail('E_SCOPE','Explicit v2 structural epoch adapter requires authenticated adoption; no implicit upgrade')
   if getattr(a,'preview_token',None) is not None and which!=EPOCH_LOCKED_SHA:return fail('E_SCOPE','Locked preview token is not accepted on other epoch routes')
   return epoch_route(which,'transition',a,result,Workspace=Workspace,exact_config=exact_config,publish_files=publish_files)
  except sqlite3.Error as e:return fail('E_STORE',str(e))
  except (OSError,ValueError,TypeError,KeyError)as e:return fail(getattr(e,'code','E_POLICY'),str(e))
 if a.project_action in ('batch-gate-audit','batch-gate-start','batch-gate-read'):
  p=Path(__file__).resolve().parent/'project_batch_gate.py'
  if not p.is_file()or p.is_symlink()or digest(p)!='715e30399fd9fe2865300dfab7302d4f3d8cbda1ed5a6a8fea49963296e87a79':return fail('E_ENGINE','Exact explicit pure batch Gate adapter differs')
  import project_batch_gate
  try:
   if a.project_action=='batch-gate-audit':return project_batch_gate.audit(a,result,Workspace=Workspace,exact_config=exact_config)
   if a.project_action=='batch-gate-start':return project_batch_gate.start(a,result,publish_files=publish_files)
   return project_batch_gate.read(a,result)
  except project_batch_gate.Error as e:return fail(e.code,str(e))
  except project_batch_gate.sqlite3.Error as e:return fail('E_STORE',str(e))
  except (OSError,ValueError,TypeError,KeyError)as e:return fail(getattr(e,'code','E_POLICY'),str(e))
 if a.project_action=='policy-branch':
  p=Path(__file__).resolve().parent/'project_independent_policy_branch.py'
  if not p.is_file()or p.is_symlink()or digest(p)!='3050ca7dca4718f601f57233a61f8021b00f2092fecc3978cdae4248d208bf3b':return fail('E_ENGINE','Exact independent authority branch adapter differs')
  import project_independent_policy_branch
  try:return project_independent_policy_branch.invoke(a,result,Workspace=Workspace,exact_config=exact_config,read_json=read_json,publish_files=publish_files)
  except (OSError,ValueError,TypeError,KeyError)as e:return fail(getattr(e,'code','E_POLICY'),str(e))
 if a.project_action=='rules' and (a.previous_workspace is not None or a.previous_pin is not None or a.transition_offset!=0 or a.transition_limit!=32 or a.expected_transition_sha256 is not None):
  p=Path(__file__).resolve().parent/'project_policy_transition_review.py'
  if not p.is_file()or p.is_symlink()or digest(p)!='73a1db0f9c4f5db375a83d1acce3420d2095655d856f4d0d428639fe0ae9648a':return fail('E_ENGINE','Exact independent policy transition review adapter differs')
  import project_policy_transition_review
  # The ordinary flat/legacy path below is unchanged. Only an explicitly
  # recognized epoch locator enters this separate authenticated read route.
  loc=None
  if a.previous_workspace is not None:
   try:loc=locator_document(a.previous_workspace)
   except (OSError,ValueError,TypeError,KeyError):pass
  if loc is not None and loc.get('schema')==EPOCH_LOCATOR_SCHEMA:
   adapter=Path(__file__).resolve().parent/'project_epoch_rules_review.py'
   import sqlite3
   try:
    raw=project_policy_transition_review.capture(adapter,256*1024)
    expected='31c94f53135f36ce8045d22945c05a90811f91ec997319a97dc801556e3611be'
    if hashlib.sha256(raw[0]).hexdigest()!=expected or stat.S_IMODE(raw[1][2])!=0o644:return fail('E_ENGINE','Exact epoch rules review adapter differs')
    import project_epoch_rules_review
    if Path(project_epoch_rules_review.__file__).absolute()!=adapter or project_policy_transition_review.capture(adapter)!=raw:return fail('E_ENGINE','Exact dispatched epoch review adapter identity differs')
    return project_epoch_rules_review.invoke(a,result,q=sys.modules[__name__],detected=loc,adapter_self=(adapter,raw,expected))
   except sqlite3.Error as e:return fail('E_STORE',str(e))
   except (OSError,ValueError,TypeError,KeyError)as e:return fail(getattr(e,'code','E_POLICY'),str(e))
  if plain_locked_epoch_locator(loc,result['root']):
   try:return epoch_route(EPOCH_LOCKED_SHA,'initial_review',a,result,Workspace=Workspace,exact_config=exact_config,read_json=read_json)
   except (OSError,ValueError,TypeError,KeyError)as e:return fail(getattr(e,'code','E_POLICY'),str(e))
  try:return project_policy_transition_review.invoke(a,result,Workspace=Workspace,exact_config=exact_config,read_json=read_json)
  except (OSError,ValueError,TypeError,KeyError)as e:return fail(getattr(e,'code','E_POLICY'),str(e))
 if a.project_action in ('rules','plan','start'):
  if a.project_action in ('plan','start'):
   a.source=a.source or Path('app.bind.json');a.policy=a.policy or Path('policy.json')
  try:rules,h=policy_read(a.policy)
  except (OSError,ValueError,TypeError)as e:return fail('E_POLICY','Cannot read exact independent policy: '+str(e))
  if a.project_action=='rules':return {'ok':True,'policy':rules,'policy_sha256':h,'approval_granted':False,'scope':'Read-only policy review; not validation, authorization or execution'},0
  if a.project_action=='start'and a.approved_spec_sha256!=h:return fail('E_PIN','Explicit policy digest differs from independently supplied rules; review again')
  for p in (workspace,db,Path(str(db)+'-wal'),Path(str(db)+'-shm'),Path(str(db)+'-journal'),pin):
   if os.path.lexists(p):return fail('E_OUTPUT','project output already exists; no overwrite: '+str(p))
  args=['init','--standard','bind-0.1','--workspace',workspace,'--database',db,'--policy',a.policy,'--approved-spec-sha256',h]
  if getattr(a,'edit_graph',False):args+=['--graph-move-editor']
  if getattr(a,'edit_multi_entry',False):args+=['--multi-entry-editor']
  # Preserve explicit old workflows; only a new ordinary role source can
  # ask the original pure checker for a deterministic compatible execution scope.
  if a.project_action=='plan' or (not getattr(a,'edit_graph',False)and not getattr(a,'edit_multi_entry',False)and 'execution'not in rules):
   try:source,raw=new_source_snapshot(a.source)
   except (OSError,ValueError,TypeError)as e:return fail('E_INPUT','Cannot capture exact canonical source: '+str(e))
   eligible=pure_single_root(source,rules)
   if a.project_action=='plan' or (eligible is not None and source['role_scope']):
    with tempfile.TemporaryDirectory(prefix='bind-new-pure-source-')as td:
     captured=Path(td)/'source.json';captured.write_bytes(raw)
     selection,rc=plan_pure_source(entry,captured,source,raw,rules,h)
     if a.project_action=='plan' or rc:return selection,rc
     if selection['selection']=='role_control':args+=['--role-control']
     # Source/policy are checked again by original init. Policy retains its
     # original path; the captured source never persists as another authority.
     x,rc=delegation(entry,*args,'--source',captured)
    if not rc and x.get('ok'):x['pure_admission_plan']=selection
   elif (eligible is None and isinstance(source,dict)and source.get('schema')==standard_entry.SOURCE_SCHEMA and source.get('port_encoding')==standard_entry.DIRECT_ENCODING and source.get('invoke_encoding')==standard_entry.INVOKE_ENCODING and source.get('role_scope')and not source.get('constraints')):
    # Preserve old supported multi-root sources, but do not create even a
    # placeholder database for an already known role-control ambiguity.
    with tempfile.TemporaryDirectory(prefix='bind-new-pure-source-')as td:
     captured=Path(td)/'source.json';captured.write_bytes(raw)
     default,dr=delegation(entry,'check','--standard','bind-0.1','--source',captured)
     if dr and default.get('code')=='E_SCOPE' and default.get('error')=='only existing once activation in role block':
      return fail('E_SCOPE','Role-control automatic admission is limited to one exact independently specified ordinary root; no scope guessed, review the project rules.',default_refusal=default,approval_granted=False,workspace_created=False)
    x,rc=delegation(entry,*args,'--source',a.source)
   else:x,rc=delegation(entry,*args,'--source',a.source)
  else:x,rc=delegation(entry,*args,'--source',a.source)
  if rc or not x.get('ok'):
   # Do not remove or reinterpret files after original init refusal. Some
   # original Gate failures leave an unaccepted SQLite placeholder; the
   # user needs to know why the new-directory guard will refuse a retry.
   if os.path.lexists(db)and not os.path.lexists(workspace)and not os.path.lexists(pin):
    return {**x,'local_init_refusal':{'database_path_present':str(db),'acceptance_state':'unconfirmed','workspace_locator_present':False,'pin_file_written':False,'next':'Original init did not complete. The database path remains; inspect original artifacts or use a new directory after independently confirming no accepted authority. No automatic cleanup or retry.'}},rc or 1
   return x,rc or 1
  try:save_exact_pin(pin,x['program'])
  except (KeyError,ValueError,OSError)as e:return fail('E_OUTPUT','Original init succeeded; pin file was not published, use explicit current-pin to a new file',accepted_program=x.get('program'),accepted_workspace=str(workspace))
  return {**x,'local_pin_file':str(pin),'local_workspace':str(workspace),'local_workflow':'Original exact independent Gate; same accepted authority'},0
 if not workspace.is_file():return fail('E_INPUT','No local workspace.json; start an explicitly approved project first')
 if a.project_action in ('current-pin','snapshot-source'):
  if a.output.resolve().is_relative_to(Path(result['root'])):return fail('E_OUTPUT','Choose pin output outside the installed kit')
  if os.path.lexists(a.output):return fail('E_OUTPUT','New output file required; old file preserved')
  if Workspace is None or exact_config is None:return fail('E_ENGINE','Use the actual Bind CLI for authenticated current accepted pin')
  from experiments.object_view import need
  c=exact_config(workspace)
  need(c.get('kind')=='flat'and c.get('edit_profile')in standard_entry.INTERNALS and c.get('core_sha256')==(standard_entry.ATOMIC_CORE_SHA if c.get('edit_profile')==standard_entry.ATOMIC else standard_entry.CORE_SHA),'E_SCOPE','Exact current standard workspace required; no migration or alternate core')
  w=Workspace(c,write=False)
  try:
   if a.project_action=='snapshot-source':
    need(read_json is not None and c['edit_profile']in (standard_entry.GRAPH_MOVE,standard_entry.MULTI_EDIT),'E_SCOPE','Source snapshot supported only for exact ordinary graph/multi-entry editing authority; no locked or host scope')
    actual=read_json(a.pin);snap=w.read(actual)
    need('library_lock_provenance'not in snap['relation_report'],'E_SCOPE','Locked package source is not a standalone editable export')
    source=snap['source'];raw=json.dumps(source,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
    need(hashlib.sha256(raw).hexdigest()==actual['source_sha256'],'E_PIN','Exact original source snapshot digest differs')
   else:
    actual=w.head_pin();w.read(actual)
  finally:w.close()
  if a.project_action=='snapshot-source':
   try:save_new_json(a.output,source)
   except (KeyError,ValueError,OSError):return fail('E_OUTPUT','Exact source snapshot was not published; existing file unchanged')
   return {'ok':True,'program':actual,'source_file':str(a.output),'source_sha256':actual['source_sha256'],'scope':'Immutable exact accepted source snapshot only; no policy, approval, new authority or identity migration'},0
  try:save_exact_pin(a.output,actual)
  except (KeyError,ValueError,OSError):return fail('E_OUTPUT','Exact accepted pin was not published; no existing pin overwritten')
  return {'ok':True,'program':actual,'pin_file':str(a.output),'scope':'Explicit actual accepted pin; may become historical after a concurrent commit; original operations still verify it'},0
 if not a.pin.is_file():return fail('E_PIN','Missing explicit accepted local pin; use project current-pin --output NEW then select --pin NEW')
 if a.project_action=='run':
  args=['run','--standard','bind-0.1','--workspace',workspace,'--pin',a.pin]
  if a.entry:args+=['--entry',a.entry]
  if a.args is not None:args+=['--args',a.args]
  elif a.args_text is not None:args+=['--args-text',a.args_text]
  else:args+=['--args-file',a.args_file or Path('input.json')]
 elif a.project_action in ('preview','commit'):
  args=[a.project_action,'--standard','bind-0.1','--workspace',workspace,'--pin',a.pin,'--request-file',a.request_file]
  if a.project_action=='commit':
   args+=['--preview-token',a.preview_token]
   if a.next_pin is not None:
    dest=a.next_pin.absolute()
    if os.path.lexists(dest)or not dest.parent.is_dir()or dest.parent.resolve()!=dest.parent or dest.resolve().is_relative_to(Path(result['root'])):return fail('E_OUTPUT','New commit Pin path required outside kit; original commit not requested')
    x,rc=delegation(entry,*args)
    if rc or not x.get('ok'):return x,rc or 1
    if x.get('status')!='committed' or not isinstance(x.get('program'),dict):return fail('E_ENGINE','Original commit response lacked exact committed ProgramPin; no pin published',original_result=x)
    try:save_exact_pin(dest,x['program'])
    except (KeyError,ValueError,OSError):
     # Database publication and a local file are not one transaction.
     # The original Gate already accepted this exact revision: never
     # retry, roll back, read a newer head, or overwrite a competing file.
     return {**x,'ok':False,'code':'E_PIN_PUBLISH_AFTER_COMMIT','error':'Original commit accepted; requested Pin file was NOT created; retain exact returned program, do not retry commit','committed':True,'pin_file_written':False,'requested_pin_file':str(dest)},1
    return {**x,'committed':True,'pin_file_written':True,'next_pin_file':str(dest),'pin_scope':'Exact result of this accepted commit; later head may differ; no old Pin overwritten'},0
 elif a.project_action=='compile':
  if a.optimization is not None:
   if a.target!='freestanding-object' or a.cabi_export or a.cabi_fuel is not None:return fail('E_INPUT','ordinary project -O requires --target freestanding-object and no C ABI options')
   p=Path(__file__).resolve().parent/'project_llvm_schema1.py'
   if not p.is_file() or p.resolve()!=p or digest(p)!='267e5cf5e31259815c17da9f92d18aa15cf612ac40eb122e5b785d660d7bf014':return fail('E_ENGINE','Exact ordinary LLVM schema1 current project adapter differs')
   sys.dont_write_bytecode=True
   import project_llvm_schema1
   if Path(project_llvm_schema1.__file__).resolve()!=p:return fail('E_ENGINE','Exact ordinary LLVM schema1 adapter import differs')
   return project_llvm_schema1.compile(a,result,sys.modules[__name__],workspace,Workspace=Workspace,exact_config=exact_config,read_json=read_json,publish_files=publish_files)
  if a.target=='c-abi-native-product':
   p=Path(__file__).resolve().parent/'project_product_cabi.py'
   if not p.is_file() or p.resolve()!=p or digest(p)!='77556a9124b14ac2bd4c77e561b39b4717a02184bfb2e755f8f4d7a69a3876c0':return fail('E_ENGINE','Exact current product C ABI adapter differs')
   sys.dont_write_bytecode=True
   import project_product_cabi
   if Path(project_product_cabi.__file__).resolve()!=p:return fail('E_ENGINE','Exact product C ABI adapter import differs')
   return project_product_cabi.compile(a,result,sys.modules[__name__],workspace,Workspace=Workspace,exact_config=exact_config,read_json=read_json,publish_files=publish_files)
  if a.cabi_export or a.cabi_fuel is not None:return fail('E_INPUT','--cabi-export and --cabi-fuel require c-abi-native-product target')
  if a.target=='terminal':return terminal_adapter().compile(a,result,sys.modules[__name__],workspace)
  if a.target=='terminal-stdin':return stdin_terminal_adapter().compile(a,result,sys.modules[__name__],workspace)
  if a.target=='freestanding-byte-output-object':return byte_output_adapter().compile(a,result,sys.modules[__name__],workspace,Workspace=Workspace,exact_config=exact_config,read_json=read_json,publish_files=publish_files)
  if a.target=='freestanding-borrowed-view-object':return borrowed_view_adapter().compile(a,result,sys.modules[__name__],workspace,Workspace=Workspace,exact_config=exact_config,read_json=read_json,publish_files=publish_files)
  if a.target=='freestanding-borrowed-object':return borrowed_adapter().compile(a,result,sys.modules[__name__],workspace,Workspace=Workspace,exact_config=exact_config,read_json=read_json,publish_files=publish_files)
  if a.target=='freestanding-object':return freestanding_adapter().compile(a,result,sys.modules[__name__],workspace,Workspace=Workspace,exact_config=exact_config,read_json=read_json,publish_files=publish_files)
  args=['compile','--standard','bind-0.1','--workspace',workspace,'--pin',a.pin,'--output',a.output]
  if a.manifest:args+=['--manifest',a.manifest]
  if a.single_image:args+=['--single-image']
 else:
  if a.references and not a.definition:return fail('E_INPUT','Choose --definition for exact reference query')
  request={'relation':'standard-refs'if a.references else'standard-definition'if a.definition else'standard-project','max_bytes':a.max_bytes}
  if a.definition:request['definition_id']=a.definition
  args=['query','--standard','bind-0.1','--workspace',workspace,'--pin',a.pin,'--request',json.dumps(request,separators=(',',':'))]
 return delegation(entry,*args)

def invoke(a,*,root,cli=None,Workspace=None,exact_config=None,read_json=None,publish_files=None):
 result,rc=locate(root,cli)
 if rc:
  # Source-only route introspection is an explicit narrow exception to
  # missing installation manifest, never to malformed/changed installed
  # metadata, missing binary under a manifest, or historical CLI fallback.
  if a.project_action=='guide' and result.get('code')=='E_INSTALL' and cli is not None:
   root=Path(root).resolve();entry=Path(cli).resolve();folder=entry.parent
   found=sorted((int(m[1]),p)for p in root.iterdir()if(m:=FOLDER.fullmatch(p.name))and p.is_dir())
   mf=folder/'PACK-MANIFEST.json'
   if found and found[-1][1]==folder and folder.resolve()==folder and entry==folder/'bind' and entry.is_file() and not os.path.lexists(mf):
    guide=folder/'project_workflow_guide.py'
    if not guide.is_file() or guide.resolve()!=guide or digest(guide)!='91a51cd4faaef1046fbcd78b1b3824675a7e66aa165d7115a16287aa09bc67cf':return fail('E_ENGINE','Exact source guide module missing or differs')
    import project_workflow_guide
    return project_workflow_guide.invoke_source(a,entry)
  return result,rc
 entry=result['current_cli']
 if a.project_action=='guide':
  guide=Path(__file__).resolve().parent/'project_workflow_guide.py'
  if not guide.is_file() or guide.is_symlink() or digest(guide)!='91a51cd4faaef1046fbcd78b1b3824675a7e66aa165d7115a16287aa09bc67cf':return fail('E_ENGINE','Exact workflow guide module missing or differs')
  import project_workflow_guide
  return project_workflow_guide.invoke(a,result,delegation)
 if a.project_action=='goal':
  path=Path(__file__).resolve().parent/'standard_goal_diagnose.py'
  if not path.is_file()or path.resolve()!=path or digest(path)!='45780999faf6d8039f7ad1d9ac39bd822db0e2d18c7382f352d752aabd431fa8':return fail('E_ENGINE','Exact current diagnostic facade differs')
  import standard_goal_diagnose
  if Path(standard_goal_diagnose.__file__).absolute()!=path:return fail('E_ENGINE','Exact current diagnostic facade import differs')
  return standard_goal_diagnose.invoke_project_goal(a,Workspace,exact_config,read_json,Path(entry),result)
 if a.project_action=='impact':
  path=Path(__file__).resolve().parent/'ordinary_project_impact.py'
  if not path.is_file() or path.resolve()!=path or digest(path)!='51ec6dede31f3814fd1d3581150370a892eb064a93296ec2a99b89d2ac02c933':return fail('E_ENGINE','Exact ordinary impact observer adapter differs')
  sys.dont_write_bytecode=True
  import ordinary_project_impact
  if Path(ordinary_project_impact.__file__).absolute()!=path:return fail('E_ENGINE','Exact active ordinary impact adapter module path differs')
  return ordinary_project_impact.invoke(a,result,Workspace=Workspace,exact_config=exact_config,helper_sha='51ec6dede31f3814fd1d3581150370a892eb064a93296ec2a99b89d2ac02c933')
 if a.project_action=='flow':
  path=Path(__file__).resolve().parent/'ordinary_project_flow.py'
  if not path.is_file() or path.resolve()!=path or digest(path)!='74dd652f340ea4923f8650eeef8c54219ffb213a903b731db01544d82ff04e1e':return fail('E_ENGINE','Exact ordinary checked-flow facade differs')
  sys.dont_write_bytecode=True
  import ordinary_project_flow
  if Path(ordinary_project_flow.__file__).absolute()!=path:return fail('E_ENGINE','Exact active ordinary flow facade differs')
  return ordinary_project_flow.invoke(a,result,Workspace=Workspace,exact_config=exact_config,publish_files=publish_files,helper_sha='74dd652f340ea4923f8650eeef8c54219ffb213a903b731db01544d82ff04e1e')
 if a.project_action=='branch':
  path=Path(__file__).resolve().parent/'ordinary_project_branch.py'
  if not path.is_file() or path.resolve()!=path or digest(path)!='9f5e0677f7da157d9a741930caafe2d12f92064c7c3b5c6ee1f09b5190d51839':return fail('E_ENGINE','Exact ordinary branch observer differs')
  sys.dont_write_bytecode=True
  import ordinary_project_branch
  if Path(ordinary_project_branch.__file__).absolute()!=path:return fail('E_ENGINE','Exact active ordinary branch observer differs')
  return ordinary_project_branch.invoke(a,result,Workspace=Workspace,exact_config=exact_config,helper_sha='9f5e0677f7da157d9a741930caafe2d12f92064c7c3b5c6ee1f09b5190d51839')
 if a.project_action in LOCAL_ACTIONS:return local_project(a,result,Workspace,exact_config,read_json,publish_files)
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
 if a.template=='receiving':
  p=Path(__file__).resolve().parent/'project_receiving_template.py'
  if not p.is_file() or p.is_symlink() or digest(p)!='ed75d0db9e47726f7e72e665bf20e1f87213e259a02cc629c30f191258c06895':return fail('E_ENGINE','Exact receiving practice template missing or differs')
  import project_receiving_template
  return project_receiving_template.make(a,result,sys.modules[__name__])
 if a.template=='terminal':return terminal_adapter().make(a,result,sys.modules[__name__])
 if a.template=='terminal-stdin':return stdin_terminal_adapter().make(a,result,sys.modules[__name__])
 if a.standard=='bind-0.1':
  if a.template=='utc' or a.editable or a.accept_example_policy:return fail('E_INPUT','Choose standard hello/add/graph and explicit --demo-policy; legacy options do not apply')
  args=['new-project','--standard','bind-0.1','--template',a.template]
  if a.describe:args+=['--describe']
  if a.directory is not None:args+=['--directory',a.directory]
  if a.demo_policy:args+=['--demo-policy',a.demo_policy]
  return delegation(entry,*args)
 if a.demo_policy or a.template=='graph':return fail('E_INPUT','Use --standard bind-0.1 for standard graph/demo policy')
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
