"""Exact old accepted standard Store compatibility. No source/DB migration.

Select only registered *complete stored engine pin fingerprints*. Historical
CLI still performs its own actual immutable snapshot/policy/engine/CAS checks.
No guessed source profile, no retries under a different engine.
"""
from pathlib import Path
import hashlib,json,os,re,sqlite3,subprocess,sys,tempfile

OLD_BASE='1e6e1ba35761aff74106cf25acb8d2549bfbe9156948df5a382594f84244a474'
OLD_ROLE='52bfd70817240e56db8102fec318b24dce97c77b0c85b1d04d8a7971302bd893'
OLD_CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
HISTORICAL_RELEASES={
 'V47':{'cli':'bind-public-cli-release-v47-next/bind','cli_sha':'84ad11dadb360102bbe779425f0a8f3dbf5c76849f7133ff246e972b3ee6fe7c','codeset':'df09c17e024f727f124bf30b012aa2b08ea76de780a9b017943ec926dc25eef6','count':232},
 'V48':{'cli':'bind-public-cli-release-v48-next/bind','cli_sha':'776edd1a693e59a7174d596456547b366bda471f079c54ae34763e3f8d783c9d','codeset':'eae0df8c065b0b66466a443726a9b6a29d616e94b74999ad398f6d583cae8c85','count':233},
 'V49':{'cli':'bind-public-cli-release-v49-next/bind','cli_sha':'10c6365ad824f88d14b17fc5584d9f5475ee193294ed2db68185ebc0a7f6f6e2','codeset':'383c1242705f128f01d2948fd1fb48946a5bdd6c68df510cc4ca87f1ca1346e7','count':236}}
CORE_REL='bind-v37-flow-fix/bind-core-flow-fix'
ROUTES={
 '2c56154adc9708d3bce433461945517a64f791e4de5a7dbcc058891ac621610f':('standard-0.1-workbench-direct-large','V49'),
 '8b693c973c26c0d77d5fd760e48245b71e326be90f56dc5491a497b2ee15d630':('standard-0.1-workbench-direct-statement','V49')
}
AFFECTED_PROFILES={v[0]for v in ROUTES.values()}|{
 "standard-0.1-workbench-direct-callable","standard-0.1-workbench-direct-callable-closed",
 "standard-0.1-workbench-direct-callable-result","standard-0.1-workbench-direct-callable-result-closed",
 "standard-0.1-workbench-direct-callable-result-lifecycle","standard-0.1-workbench-direct-callable-result-port-lifecycle",
 "standard-0.1-workbench-direct-file-locked","standard-0.1-workbench-direct-large-locked",
 "standard-0.1-workbench-direct-virtual","standard-0.1-workbench-direct-large-lock-revision",
 "standard-0.1-workbench-direct-atomic",
 "standard-0.1-workbench-direct-definition"}
FLOAT_CORE='6e49b825ad19fb01936cfb785c0a3c72bed2f60ffd950f208de1e9d9090d45ad'
FLOAT_CORE_REL='bind-v99-pure-float-runtime/bind-core-float-native'
FLOAT_EDITOR_SHA='e0a089e1f5eb179d330ded4cfcd06149919980d2efaba2a6457f83514fecb97a'
CORE_MAP={FLOAT_CORE:FLOAT_CORE_REL,OLD_CORE:CORE_REL,"61fcc6e43a2f897f531426ffac90e32e2f9356c8a7a2c0cbf01969512dcda824":"bind-v64-atomic-core/bind-core-guarded-bundle"}
# Exact original LockedDirectProfile stores the base direct editor label
# (its inherited verify_snapshot requires it), while its explicit host config
# selects this pinned locked adapter. No other mismatched pair is permitted.
LOCKED_CONFIG='standard-0.1-workbench-direct-large-locked'
LOCKED_SNAPSHOT='standard-0.1-workbench-direct-large'
LOCKED_CLONE_EDITOR_SHA='17baf2471b94b8d99580b567d6e35ea14773ad22374bc24b7fb21e0f3d98da16'
LOCKED_MOVE_EDITOR_SHA='96d61e15ab4ffe75acc8453c3ebfe7280895e20d4ac6f90906980e187677cd29'
ORIGINAL_CLONE_PLANNER_SHA='ba4530668518443552b5c6a1bd6bdf0a4100e43774dd45be8456d350b8aaf878'
TYPED_LITERAL_EDITOR_SHA='054b1426028fcee3b2a7331f6c6ab242fd129319b8ee0aa4fcd6ff9f73f9a3f5'
LOCKED_COMPONENTS={
 'locked_direct_project':'bfb2f9a0907f3fa77e043e1e068c33dfefd40c3952e6e456a039df54d394c14d',
 'locked_ordinary_import':'c19bc2ba0e3bb6c943b57aece4a1692dc287c3545c491e390d4c88f6453cb213',
 'locked_library_loader':'79dcd6a149814b855eb46c9e5e814bd1f61d165296469449f70014a28274459b'}
# The original lock-revision Profile also inherits the exact base-direct
# snapshot label. Admit this one known mismatch only with both the original
# locked components and exact current upgrade component identities. Full
# Profile and complete Engine pins are checked again before dispatch.
LOCK_REVISION_CONFIG='standard-0.1-workbench-direct-large-lock-revision'
UPGRADE_COMPONENTS={
 'standard_upgrade_project':'6fceb10f1fb52e5023c9cadd450de2b191845f1199b6ea86375fd32532d74bb3',
 'standard_lock_upgrade':'e3342f162a146714df982263ac6d3d76a2c7e0066a7e08a37d343d09b17d4942',
 'upgrade_native_helper':'f36983f4e02ec4b98d5c2abc9d96f34f24079b221ac94b8529f89c16710502b9',
 'upgrade_native_kit':'006d9265e158eac10e25f53b08e40972f52958bc3a86bde40cdca0756d9e9856'}
def lock_revision_pair(config,s):
 return config.get('edit_profile')==LOCK_REVISION_CONFIG and s.get('relation_report',{}).get('editor_profile')==LOCKED_SNAPSHOT
def exact_lock_revision_pair(config,s,pins,need):
 r=s.get('relation_report',{});g=s.get('gate',{})
 need(lock_revision_pair(config,s)and all(pins.get(k)==v for k,v in {**LOCKED_COMPONENTS,**UPGRADE_COMPONENTS}.items())and g.get('pins')==pins and isinstance(r.get('library_lock_provenance'),dict)and isinstance(r.get('lock_revisions'),list)and isinstance(r.get('lock_revision_origin_sha256'),str)and isinstance(g.get('native_upgrade_gate'),dict),'E_STORE','unrecognized original lock revision base snapshot profile/engine pairing')
def exact_lock_revision_class(profile,need):
 need(type(profile).__module__=='standard_upgrade_project'and type(profile).__name__=='Profile','E_HISTORY_ENGINE','exact original lock revision Project profile class required')
def locked_pair(config,s):
 return config.get('edit_profile')==LOCKED_CONFIG and s.get('relation_report',{}).get('editor_profile')==LOCKED_SNAPSHOT
def exact_locked_pair(config,s,pins,need):
 need(locked_pair(config,s)and all(pins.get(k)==v for k,v in LOCKED_COMPONENTS.items())and s.get('gate',{}).get('pins')==pins and isinstance(s['relation_report'].get('library_lock_provenance'),dict),'E_STORE','unrecognized locked base snapshot profile/engine pairing')
def exact_locked_class(profile,need,version=None,local_version=None):
 if local_version is not None:
  need(version is None and type(profile).__name__=='Profile' and profile.engine.pins.get('local_closed_data_engine')=='91cd230cd952ee3b99957985c90938ba1dad082a11ac872c744f077beabbe9f4' and ((local_version=='91cd230cd952ee3b99957985c90938ba1dad082a11ac872c744f077beabbe9f4' and type(profile).__module__=='standard_local_closed_project' and 'local_closed_data_editor' not in profile.engine.pins)or(local_version=='538dce828506d65d040d5f5f193f4150d91f30556da888f76ef441d00ded8aa1' and type(profile).__module__=='standard_local_closed_editor' and profile.engine.pins.get('local_closed_data_editor')==local_version and 'closed_capture_signature_editor' not in profile.engine.pins)or(local_version=='346292b3d90a10238ea70562dcdaad0eab908eaa05101269034d349147f07b94' and type(profile).__module__=='standard_closed_capture_signature_project' and profile.engine.pins.get('local_closed_data_editor')=='538dce828506d65d040d5f5f193f4150d91f30556da888f76ef441d00ded8aa1' and profile.engine.pins.get('closed_capture_signature_editor')==local_version and 'closed_capture_retirement_editor' not in profile.engine.pins)or(local_version=='08425122e9b92a3846c59129105647089ed5943ca4a0000e068526a275023505' and type(profile).__module__=='standard_closed_capture_retirement_project' and profile.engine.pins.get('closed_capture_signature_editor')=='346292b3d90a10238ea70562dcdaad0eab908eaa05101269034d349147f07b94' and profile.engine.pins.get('closed_capture_retirement_editor')==local_version)),'E_HISTORY_ENGINE','exact original or fresh local closed data implementation required; no fallback')
 elif version is None:need(type(profile).__module__=='standard_locked_project'and type(profile).__name__=='LockedDirectProfile','E_HISTORY_ENGINE','exact original locked Project profile class required')
 elif version==LOCKED_MOVE_EDITOR_SHA:need(type(profile).__module__=='standard_locked_definition_move_project'and type(profile).__name__=='Profile'and profile.engine.pins.get('locked_definition_move_editor')==version and profile.engine.pins.get('locked_definition_clone_editor')==LOCKED_CLONE_EDITOR_SHA and profile.engine.pins.get('definition_clone_editor')==ORIGINAL_CLONE_PLANNER_SHA,'E_HISTORY_ENGINE','exact locked definition relocation class and components required')
 else:need(version==LOCKED_CLONE_EDITOR_SHA and type(profile).__module__=='standard_locked_definition_clone_project'and type(profile).__name__=='Profile' and profile.engine.pins.get('locked_definition_clone_editor')==version and profile.engine.pins.get('definition_clone_editor')==ORIGINAL_CLONE_PLANNER_SHA,'E_HISTORY_ENGINE','exact current locked clone authoring class and components required')
COMMANDS={'read','query','check','run','compile','preview','commit','project','compile-large-workspace','test','repropose-statement-edit','repropose-lock-local-edit','repropose-local-body-edit','repropose-small-submit'}

def raw(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def digest(canon,x):return hashlib.sha256(canon(x)).hexdigest()
def snapshot_head(config,canon,need):
 # Existing host config and DB already explicitly selected by caller.
 # No CREATE, no migration; verify exact immutable head row before dispatch.
 db=sqlite3.connect(config['database'].as_uri()+'?mode=ro',uri=True,isolation_level=None,timeout=30)
 try:
  db.execute('PRAGMA query_only=ON')
  db.execute('BEGIN')
  row=db.execute('SELECT id,rev,digest,length(snapshot) FROM head WHERE single=1').fetchone()
  need(row is not None and row[0]==config['store_id']and type(row[1])is int and row[1]>0 and isinstance(row[2],str)and re.fullmatch('[a-f0-9]{64}',row[2])and type(row[3])is int and 1<=row[3]<=32*1024*1024,'E_STORE','exact bounded stored head required')
  s=db.execute('SELECT snapshot FROM head WHERE single=1').fetchone()[0];x=json.loads(s)
  need(isinstance(x,dict)and x.get('schema')=='bind-workspace-flat-revision-v1'and x.get('status')=='unpublished_workspace'and x.get('store_id')==row[0]and x.get('revision')==row[1]and digest(canon,x)==row[2]and x.get('approved_spec_sha')==config['approved_spec_sha256'] ,'E_STORE','head digest/store/profile/policy mismatch')
  pins=x.get('engine_pins');need(isinstance(pins,dict)and bool(pins)and all(isinstance(k,str)and isinstance(v,str)and re.fullmatch('[a-f0-9]{64}',v)for k,v in pins.items()),'E_STORE','exact stored engine pins required')
  if x.get('relation_report',{}).get('editor_profile')!=config.get('edit_profile'):
   if lock_revision_pair(config,x):exact_lock_revision_pair(config,x,pins,need)
   else:exact_locked_pair(config,x,pins,need)
  approved=db.execute('SELECT digest,length(data) FROM approved WHERE single=1').fetchone()
  need(approved and approved[0]==config['approved_spec_sha256']and 1<=approved[1]<=32*1024*1024,'E_POLICY','exact approved policy row required')
  policy=json.loads(db.execute('SELECT data FROM approved WHERE single=1').fetchone()[0]);need(digest(canon,policy)==approved[0],'E_POLICY','stored independent policy digest differs')
  db.execute('COMMIT')
  return x,row[2]
 finally:db.close()

def codeset(cli,release,canon,need):
 base=cli.parent;files=list(base.glob('*.py'))+list((base/'vendor').rglob('*.py'))
 need(len(files)==release['count'] and all(f.is_file()and not f.is_symlink()and f.resolve().is_relative_to(base.resolve())for f in files),'E_HISTORY_ENGINE','exact physical historical code set required')
 need(digest(canon,{str(f.relative_to(base)):raw(f)for f in files})==release['codeset'],'E_HISTORY_ENGINE','historical executable Python module bytes differ')
def replacement_args(argv,new_config,need):
 out=list(argv);found=[]
 for i,v in enumerate(out):
  if v=='--workspace':
   need(i+1<len(out),'E_INPUT','workspace option requires exact value');found.append((i+1,False))
  elif v.startswith('--workspace='):found.append((i,True))
 need(len(found)==1,'E_INPUT','exactly one explicit workspace option required for historical core relocation')
 i,eq=found[0];out[i]=('--workspace='+str(new_config))if eq else str(new_config);return out

def invoke(args,*,root,active_cli,argv,exact_config,canon,need,get_flat_project,read_json):
 if args.command not in COMMANDS or not getattr(args,'workspace',None)or not args.workspace.is_file():return None
 config=exact_config(args.workspace)
 if config['kind']!='flat' or config.get('edit_profile')not in AFFECTED_PROFILES:return None
 snapshot,stored=snapshot_head(config,canon,need);pins=snapshot['engine_pins'];fingerprint=digest(canon,pins)
 # Known exact affected historical lowerer pair selects one fixed historical
 # executable, never by source shape. Full actual historical engine pin
 # validation below is mandatory even for previously observed fingerprints.
 old_lowerers=pins.get('unified_project_profile')==OLD_BASE and pins.get('unified_role_lower')==OLD_ROLE
 special_locked=locked_pair(config,snapshot);special_revision=lock_revision_pair(config,snapshot)
 floating=config.get('core_sha256')==FLOAT_CORE
 float_editor=config.get('float_editor_sha256')
 if float_editor is not None:need(floating and float_editor==FLOAT_EDITOR_SHA and pins.get('float_literal_editor')==float_editor,'E_HISTORY_ENGINE','exact stored Float editor pin; no migration')
 typed_literal_version=config.get('typed_literal_editor_sha256')
 if typed_literal_version is not None:need(typed_literal_version==TYPED_LITERAL_EDITOR_SHA and pins.get('typed_literal_editor')==typed_literal_version and config.get('edit_profile')=='standard-0.1-workbench-direct-large','E_HISTORY_ENGINE','exact stored typed literal editor identity; no implicit migration')
 if not old_lowerers and not special_locked and not special_revision and typed_literal_version is None and not floating:return None
 if fingerprint in ROUTES:need(ROUTES[fingerprint][0]==config.get('edit_profile'),'E_HISTORY_ENGINE','registered historical profile differs')
 core_sha=config['core_sha256'];need(pins.get('core_sha256')==core_sha and core_sha in CORE_MAP,'E_HISTORY_ENGINE','exact supported historical core binding')
 root=root.resolve();actual_core=config['core'];relocated=False
 if actual_core.is_file():need(raw(actual_core)==core_sha,'E_PIN','existing core file differs; do not relocate tampered core')
 else:
  need(not actual_core.exists(),'E_PIN','core location not a regular file');actual_core=root/CORE_MAP[core_sha]
  need(actual_core.is_file()and not actual_core.is_symlink()and actual_core.resolve().is_relative_to(root)and raw(actual_core)==core_sha,'E_HISTORY_ENGINE','missing core cannot be resolved to exact installed bytes');relocated=True
 # Prefer current actual complete Engine pins when they equal the stored
 # map. This is not a retry after a failed edit; no Store is opened by
 # this probe and no source/profile guessing. New migration profile is outside
 # historical whitelist and never reaches this branch.
 version=config.get('definition_clone_editor_sha256') if special_locked else None
 if version is not None:need(((version==LOCKED_CLONE_EDITOR_SHA and pins.get('locked_definition_clone_editor')==version)or(version==LOCKED_MOVE_EDITOR_SHA and pins.get('locked_definition_move_editor')==version and pins.get('locked_definition_clone_editor')==LOCKED_CLONE_EDITOR_SHA))and pins.get('definition_clone_editor')==ORIGINAL_CLONE_PLANNER_SHA,'E_HISTORY_ENGINE','stored current locked clone editor version differs; no migration or fallback')
 atomic_batch=config.get('atomic_leaf_batch_sha256')
 if atomic_batch is not None:need(special_locked and version is None and atomic_batch=='aaf2b81fec50d918aa4ed1c6617642d1ff4ecb4ad1aa386bf7f79abf333bb781'and pins.get('atomic_leaf_batch_editor')==atomic_batch and pins.get('atomic_leaf_batch_planner')=='afc6eca381dfbec08112c355009926f83d9c78458b3382029f9f47bfb1ad33fe','E_HISTORY_ENGINE','exact new atomic batch engine; no fallback')
 local_version=config.get('local_closed_data_engine_sha256')
 if local_version is not None:need(special_locked and pins.get('local_closed_data_engine')=='91cd230cd952ee3b99957985c90938ba1dad082a11ac872c744f077beabbe9f4' and ((local_version=='91cd230cd952ee3b99957985c90938ba1dad082a11ac872c744f077beabbe9f4' and 'local_closed_data_editor'not in pins)or(local_version=='538dce828506d65d040d5f5f193f4150d91f30556da888f76ef441d00ded8aa1' and pins.get('local_closed_data_editor')==local_version and 'closed_capture_signature_editor' not in pins)or(local_version=='346292b3d90a10238ea70562dcdaad0eab908eaa05101269034d349147f07b94' and pins.get('local_closed_data_editor')=='538dce828506d65d040d5f5f193f4150d91f30556da888f76ef441d00ded8aa1' and pins.get('closed_capture_signature_editor')==local_version and 'closed_capture_retirement_editor' not in pins)or(local_version=='08425122e9b92a3846c59129105647089ed5943ca4a0000e068526a275023505' and pins.get('closed_capture_signature_editor')=='346292b3d90a10238ea70562dcdaad0eab908eaa05101269034d349147f07b94' and pins.get('closed_capture_retirement_editor')==local_version)) and version is None,'E_HISTORY_ENGINE','exact local closed data history pin; no migration')
 policy_doc=read_json(config['policy']);Policy,Profile,*_=get_flat_project(config['edit_profile'],config.get('source_profile'),policy_doc,version,typed_literal_version,local_closed_data_engine_sha256=local_version,core_sha256=core_sha,float_editor_sha256=float_editor,atomic_leaf_batch_sha256=atomic_batch);pol=Policy(policy_doc,config['approved_spec_sha256']);current=Profile(pol,actual_core,core_sha)
 current.engine.verify_pins();current_match=current.engine.pins==pins
 if typed_literal_version is not None:
  from standard_typed_literal_project import exact_current
  need(exact_current(current,config)and current_match,'E_HISTORY_ENGINE','exact current typed literal editor and full engine pins required; no fallback')
  current.verify_snapshot(snapshot)
 if special_revision:
  exact_lock_revision_class(current,need)
  need(current_match,'E_HISTORY_ENGINE','unknown full original lock revision engine pins; no fallback')
  current.verify_snapshot(snapshot)
 if floating:
  need(type(current).__module__==('standard_float_editor_project'if float_editor is not None else'standard_float_project') and type(current).__name__==('LockedProfile'if special_locked else'Profile') and current_match,'E_HISTORY_ENGINE','exact current Float engine/full original pins required; no migration or fallback')
  current.verify_snapshot(snapshot)
 elif special_locked:
  if atomic_batch is not None:
   need(type(current).__module__=='standard_atomic_leaf_batch_project' and type(current).__name__=='Profile' and current_match and local_version is None,'E_HISTORY_ENGINE','exact atomic leaf batch Project/full engine pins, no fallback');current.verify_snapshot(snapshot)
  else:exact_locked_class(current,need,version,local_version)
  if version is not None or local_version is not None:need(current_match,'E_HISTORY_ENGINE','unknown full current locked clone engine pins; no fallback')
  if current_match:current.verify_snapshot(snapshot)
  else:need(old_lowerers,'E_HISTORY_ENGINE','unknown full original locked engine pins; no fallback')
 if current_match and not relocated:return None
 if current_match:
  # Same current engine, only original host core locator missing. A child
  # invocation with temporary exact config has a present core and normal
  # current path. No historical dispatch or change to persisted config.
  with tempfile.TemporaryDirectory(prefix='bind-current-core-locator-')as td:
   c={k:str(v)if isinstance(v,Path)else v for k,v in config.items()};c['core']=str(actual_core);q=Path(td)/'workspace.json';q.write_bytes(canon(c))
   env={k:v for k,v in os.environ.items()if k not in ('PYTHONPATH','PYTHONHOME','PYTHONSTARTUP')};env.update(PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1',PYTHONPYCACHEPREFIX=td)
   try:r=subprocess.run([sys.executable,str(active_cli),*replacement_args(argv,q,need)],capture_output=True,timeout=600,env=env)
   except subprocess.TimeoutExpired:need(False,'E_TIMEOUT','exact current core locator invocation timed out')
   x=json.loads(r.stdout);need(isinstance(x,dict)and type(x.get('ok'))is bool,'E_HISTORY_ENGINE','current exact locator result');x['engine_locator_relocation']={'complete_engine_pins_sha256':fingerprint,'workspace_migrated':False};return x,r.returncode
 # Known exact complete maps select the latest observed matching release.
 # For other known affected V48 profiles the pinned latest V49 candidate
 # must prove the full actual historical engine map before any operation.
 # No trial with another release and no fallback on rejection.
 release_name=ROUTES[fingerprint][1]if fingerprint in ROUTES else 'V49';release=HISTORICAL_RELEASES[release_name];cli=root/release['cli']
 need(cli.is_file()and not cli.is_symlink()and cli.resolve().is_relative_to(root)and cli.resolve()!=active_cli.resolve()and raw(cli)==release['cli_sha'],'E_HISTORY_ENGINE','exact installed historical CLI absent or changed; no fallback')
 codeset(cli,release,canon,need)
 # Use the actual historical CLI's Workspace and Project implementation
 # read-only first, in an isolated process. It validates *all* engine pins,
 # policy, snapshot, schema, NodeIDs/PortIDs and actual accepted transport.
 # No guessed full pin subset and no retry with another release.
 validation_code="""import sys,runpy,json,hashlib
from pathlib import Path
p=Path(sys.argv[1]);sys.path.insert(0,str(p.parent))
m=runpy.run_path(str(p),run_name='bind_history_validation')
w=None
try:
 c=m['exact_config'](Path(sys.argv[2]));w=m['Workspace'](c,write=False)
 pin=w.head_pin();s=w.impl.head(c['store_id'])
 if c.get('edit_profile')=='standard-0.1-workbench-direct-large-locked' and s.get('relation_report',{}).get('editor_profile')=='standard-0.1-workbench-direct-large':
  profile=w.impl.profile
  if type(profile).__module__!='standard_locked_project' or type(profile).__name__!='LockedDirectProfile':raise ValueError('exact historical locked profile class required')
 data={'ok':True,'program':pin,'full_engine_pins_sha256':hashlib.sha256(m['canon'](s['engine_pins'])).hexdigest()}
 print(json.dumps(data,sort_keys=True,separators=(',',':')))
except Exception as e:
 print(json.dumps({'ok':False,'code':getattr(e,'code','E_HISTORY_ENGINE'),'error':str(e)}));sys.exit(1)
finally:
 if w is not None:w.close()
"""
 env={k:v for k,v in os.environ.items()if k not in ('PYTHONPATH','PYTHONHOME','PYTHONSTARTUP')}
 env.update(PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1')
 def process(command,timeout,env):
  try:return subprocess.run(command,capture_output=True,timeout=timeout,env=env)
  except subprocess.TimeoutExpired:need(False,'E_TIMEOUT','exact historical command timed out; no fallback')
 def call(command,config_path):
  with tempfile.TemporaryDirectory(prefix='bind-history-pycache-')as cache:
   return checked_call(command,config_path,{**env,'PYTHONPYCACHEPREFIX':cache})
 def checked_call(command,config_path,env):
  v=process([sys.executable,'-c',validation_code,str(cli),str(config_path)],180,env)
  try:checked=json.loads(v.stdout)
  except ValueError:need(False,'E_HISTORY_ENGINE','exact historical preflight did not return JSON')
  need(v.returncode==0 and checked.get('ok')and checked.get('full_engine_pins_sha256')==fingerprint and checked.get('program',{}).get('snapshot_sha256')==stored and checked.get('program',{}).get('store_id')==config['store_id'],'E_HISTORY_ENGINE','historical full Engine/Store verification refused; no migration or retry: '+str(checked.get('code','E_PIN'))+' '+str(checked.get('error','')))
  need(raw(cli)==release['cli_sha'],'E_HISTORY_ENGINE','historical CLI changed after validation');codeset(cli,release,canon,need)
  p=process([sys.executable,str(cli),*command],600,env)
  try:r=json.loads(p.stdout)
  except ValueError:need(False,'E_HISTORY_ENGINE','historical CLI did not return exact JSON result')
  need(isinstance(r,dict)and type(r.get('ok'))is bool and raw(cli)==release['cli_sha'],'E_HISTORY_ENGINE','historical CLI result/identity differs');codeset(cli,release,canon,need)
  # Never reinterpret or retry a historical rejection.
  r['historical_engine_dispatch']={'release':release_name,'complete_engine_pins_sha256':fingerprint,'selected_stored_head_sha256':stored,'full_historical_project_head_verified':True,'workspace_migrated':False,'historical_core_path_relocated_for_invocation':relocated}
  return r,p.returncode
 if not relocated:return call(argv,args.workspace)
 # Host path relocation only. Original DB, source, policy, config and engine
 # pins are untouched; historical CLI still actual-validates the same Store.
 with tempfile.TemporaryDirectory(prefix='bind-history-core-')as td:
  c={k:str(v)if isinstance(v,Path)else v for k,v in config.items()};c['core']=str(actual_core);p=Path(td)/'workspace.json';p.write_bytes(canon(c))
  return call(replacement_args(argv,p,need),p)
