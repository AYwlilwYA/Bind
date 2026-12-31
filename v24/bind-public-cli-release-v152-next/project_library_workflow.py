"""Converge ordinary local library lifecycle at `bind project library`.
Existing data-only package pack/install, exact V64 library helper, original Project/Gate/CAS.
No network, automatic versions, arbitrary commands, approvals or host grant inferred from a package.
"""
from pathlib import Path
import hashlib,importlib.util,json,os,shutil,subprocess,sys,tempfile
TOOL='bind-v152-ipv6-network-catalog/source/library_project.py';TOOL_SHA='aa0c56970047baf2213c91dd4e316ba091fc198878ed6545c23890de8f45ab36'
def register(q):
 p=q.add_parser('library',help='Find, package, install, consume and explicitly upgrade local ordinary libraries');s=p.add_subparsers(dest='library_action',required=True)
 def archives(a,portable=True):
  a.add_argument('--archive',type=Path,action='append',default=[],help='Explicit local data-only package archive; repeat with matching raw SHA');a.add_argument('--archive-sha256',action='append',default=[],help='Independently trusted raw hash for each archive, in the same order')
  if portable:
   a.add_argument('--local-install',type=Path,action='append',default=[],help='Explicit retained portable local directory, no global search')
   a.add_argument('--local-install-sha256',action='append',default=[],help='Independently trusted retained descriptor raw SHA, same order')
 a=s.add_parser('find',help='Read installed catalogue and optional explicitly verified local archives');a.add_argument('query');a.add_argument('--all',action='store_true');archives(a)
 a=s.add_parser('inspect',help='Read exact installed or explicitly verified local archive library coordinate and declared signatures; optional exact export');a.add_argument('coordinate');a.add_argument('--export',dest='selected_export',help='Exact declared export name: return only that signature');archives(a)
 a=s.add_parser('plan',help='Private exact selected-entry static library lock/check; no application execution or publication');a.add_argument('coordinate',nargs='?');a.add_argument('--entry',required=True);a.add_argument('--package',type=Path,help='Detached ordinary package for complete-lock diagnostics');a.add_argument('--library-lock',type=Path,help='Original exact dependency lock to review, never modified')
 a=s.add_parser('pack',help='Actual static package lock and deterministic local archive; no release or publish to network');a.add_argument('--package',type=Path,required=True);a.add_argument('--entry',required=True);a.add_argument('--library-dir',type=Path);a.add_argument('--license',action='append',required=True,help='Explicit caller declaration COORDINATE=LICENSE (including NOASSERTION); one per exact package member');a.add_argument('--output',type=Path,required=True)
 a=s.add_parser('install',help='Install exact local archive using its independently trusted raw digest');a.add_argument('--archive',type=Path,required=True);a.add_argument('--archive-sha256',required=True);a.add_argument('--directory',type=Path,required=True);a.add_argument('--retain-local',action='store_true',help='New portable directory retaining verified exact source archive and descriptor; no automatic grant')
 a=s.add_parser('prepare',help='Actual local package lock/check/run; explicit fresh acceptance of exact detached receiving practice with --from-directory');a.add_argument('--package',type=Path);a.add_argument('--entry');a.add_argument('--directory',type=Path,required=True);a.add_argument('--args-file',type=Path);a.add_argument('--from-directory',type=Path,help='Read the exact detached receiving practice; explicit reviewed policy and new separate directory required');a.add_argument('--practice',choices=['invoice'],help='Fresh exact local closed-data invoice practice; explicit reviewed independent policy required');a.add_argument('--add',action='append',default=[]);a.add_argument('--policy',type=Path);a.add_argument('--approved-spec-sha256');a.add_argument('--library-upgrades',action='store_true');archives(a)
 a=s.add_parser('run',help='Run exact ordinary project or explicit accepted Pin');a.add_argument('--directory',type=Path,default=Path('.'));a.add_argument('--pin',type=Path);a.add_argument('--args-file',type=Path)
 a=s.add_parser('compile',help='Original exact approved Project compiler; no inferred grant');a.add_argument('--directory',type=Path,default=Path('.'));a.add_argument('--pin',type=Path);a.add_argument('--output',type=Path,required=True);a.add_argument('--manifest',type=Path)
 a=s.add_parser('upgrade-plan',help='Explicit same-identity replacement version; original read-only preview; no publication');a.add_argument('--directory',type=Path,default=Path('.'));a.add_argument('--pin',type=Path);a.add_argument('--replace',action='append',required=True);a.add_argument('--output',type=Path,required=True);archives(a,portable=False)
 a=s.add_parser('upgrade-commit',help='Recheck explicitly approved original preview; original Gate and CAS; new Pin file only');a.add_argument('--directory',type=Path,default=Path('.'));a.add_argument('--plan',type=Path,required=True);a.add_argument('--approve-preview',required=True);a.add_argument('--output-pin',type=Path,required=True)
def fail(code,error,detail=None):
 e=ValueError(error);e.code=code;e.detail=detail;raise e
def need(ok,code,message):
 if not ok:fail(code,message)
def rawhash(p):
 with Path(p).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(root,cli):
 p=root/TOOL;manifest=json.loads((cli.parent/'PACK-MANIFEST.json').read_bytes());need(p.is_file()and not p.is_symlink()and p.resolve()==p and rawhash(p)==TOOL_SHA and manifest['files'].get(TOOL,{}).get('sha256')==TOOL_SHA,'E_ENGINE','exact installed current library workflow helper required');s=importlib.util.spec_from_file_location('bind_existing_library_workflow_v64',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def output_path(p,root):need(not Path(p).resolve().is_relative_to(root),'E_OUTPUT','choose local output outside the installed kit')
def locked_rows(receipt):
 a=receipt['application'];return [{'id':a['id'],'version':a['version'],'sha256':a['sha256']},*receipt['lock']['packages']]
class LocalStage:
 def __init__(self,helper,w,td,paths,hashes,portable_module=None,portable_expected=None):
  self.helper=helper;self.original=w.cat;self.catalog_rows=dict(w.rows);self.local={};self.receipts=[];self.location=td/'archives';need(len(paths)==len(hashes)and len(paths)<=32,'E_INPUT','one independently trusted raw SHA per explicit local archive')
  for p,h in zip(paths,hashes):
   # Existing package-install verifies archive digest, exact member set,
   # dependency closure and independently rechecks selected-entry build, then
   # installs only data into this private directory (no application execution).
   x=w.cli('package-install','--archive',p,'--archive-sha256',h,'--directory',self.location);need(x['archive_sha256']==h and x['authority_granted']is False and x['runtime_execution']is False,'E_PIN','actual local archive ungranted receipt required');self.receipts.append(x)
   if portable_expected is not None:
    need(str(p) in portable_expected and portable_module.receipt_identity(w,helper,x,h)==portable_expected[str(p)],'E_PIN','fresh original archive selected-entry receipt differs from explicit retained install')
   for r in locked_rows(x):
    k=r['id']+'@'+r['version'];f=self.location/(k+'.json');z=helper.read(f);need(w.resolver.L.package_coordinate(z)==(r['id'],r['version']) and helper.sha(helper.canonical(z))==r['sha256'],'E_LIBRARY_LOCK','actual installed archive member differs');need(k not in self.local or self.local[k]['canonical_sha256']==r['sha256'],'E_LIBRARY_LOCK','same local coordinate with different content')
    if k in w.rows:need(w.rows[k]['canonical_sha256']==r['sha256'],'E_LIBRARY_LOCK','explicit local archive cannot shadow installed catalogue coordinate with different content')
    self.local[k]={'coordinate':k,'id':r['id'],'version':r['version'],'canonical_sha256':r['sha256'],'purpose_zh':'明确提供、实际验真的本地数据包','category':'本地库','scope':'local_selected_entry_checked_not_runtime_approval','source_visibility':'explicit-local-archive','exports':[{'name':n}for n in z.get('exports',[])],'_path':f}
  w.rows.update({k:v for k,v in self.local.items()if k not in w.rows});w.cat=self
 def stage(self,cat,rows,root,dest,coords,special):
  # Preserve exact original catalogue staging for coordinates not explicitly
  # installed from a selected local archive. The local archive's full exact
  # member set was already independently verified by original install.
  catalog=[k for k in coords if k not in self.local]
  if catalog:self.original.stage(cat,rows,root,dest,catalog,special)
  else:dest.mkdir(parents=True,exist_ok=True)
  for k,row in sorted(self.local.items()):
   src=row['_path'];z=self.helper.read(src);need(self.helper.sha(self.helper.canonical(z))==row['canonical_sha256'],'E_PIN','staged local archive changed');p=dest/(k+'.json')
   if os.path.lexists(p):need(p.is_file()and not p.is_symlink()and self.helper.sha(self.helper.canonical(self.helper.read(p)))==row['canonical_sha256'],'E_LIBRARY_LOCK','local archive and catalogue coordinate differ')
   else:
    with p.open('xb')as f:f.write(self.helper.canonical(z)+b'\n')
 def declared_matches(self,query):
  q=query.casefold();return [{'coordinate':k,'canonical_sha256':r['canonical_sha256'],'exports':[a['name']for a in r['exports']],'scope':r['scope'],'source_visibility':r['source_visibility']}for k,r in sorted(self.local.items())if q in ' '.join([k,*(a['name']for a in r['exports'])]).casefold()]

def installed_row(w,H,root,coordinate):
 need(coordinate in w.rows,'E_LIBRARY_LOCK','unknown exact installed library coordinate (no latest alias)')
 row=w.rows[coordinate];relative=row['source_path'];present=relative in w.standard_core_manifest['files']
 if present:
  p=H.exact_manifest_file(root,w.standard_core_manifest,relative,row['raw_sha256']);src=H.read(p)
  need(H.sha(H.canonical(src))==row['canonical_sha256'],'E_LIBRARY_LOCK','installed library canonical package differs')
 return row,present

def inspect_installed(a,w,H,root):
 row,present=installed_row(w,H,root,a.coordinate)
 return {'ok':True,'schema':'bind-installed-library-inspect-v1','coordinate':a.coordinate,'manifest_sha256':w.manifest_sha,'source_manifest_member_present':present,'row':row,'authority_granted':False,'business_approval':False,'runtime_execution':False,'scope':'declared exact catalogue facts; selected entry must still be checked'}

def select_export(result,selected):
 # Do not change the historical whole-row response unless explicitly selected.
 if selected is None:return result
 row=result['row'];exports=row['exports'];matches=[v for v in exports if v.get('name')==selected]
 need(len(matches)==1 and matches[0].get('declared_definition_found')is True,'E_LINK','exact declared export not found; run inspect without --export for names')
 return {**result,'row':{**row,'exports':matches},'selected_export':selected,'declared_export_count':len(exports),'signature_only_note':'one declared export signature, not proof of arbitrary invocation or grant'}

def inspect_archive(a,w,H,root):
 # Same original LocalStage as find/prepare: the real package installer checks
 # exact raw archive SHA, closure and selected entry before any declared read.
 with tempfile.TemporaryDirectory(prefix='bind-local-library-inspect-')as td:
  x=LocalStage(H,w,Path(td),a.archive,a.archive_sha256,getattr(a,'_portable_module',None),getattr(a,'_portable_expected',None))
  need(a.coordinate in x.local,'E_LIBRARY_LOCK','exact coordinate is not in explicitly verified local archive members')
  row=x.local[a.coordinate];src=H.read(row['_path']);pc=w.resolver.L.package_coordinate(src)
  need('@'.join(pc)==a.coordinate and H.sha(H.canonical(src))==row['canonical_sha256'],'E_LIBRARY_LOCK','verified local member changed')
  need(isinstance(src.get('modules'),dict),'E_SCOPE','ordinary module-package declarations required for local archive signature inspection')
  defs={};imports=[]
  for module,mod in sorted(src['modules'].items()):
   for n,d in mod.get('defs',{}).items():
    need(n not in defs,'E_LINK','ambiguous local declared definition');defs[n]=d
   for n,d in sorted(mod.get('imports',{}).items()):
    imports.append({'module':module,'name':n,'declaration':d})
  exports=src.get('exports')
  need(isinstance(exports,list)and len(exports)==len(set(exports))and all(n in defs for n in exports),'E_LINK','local declared exports differ')
  # Reuse original resolver dependency sites, never guess from matching names
  # or from an archive's selected entry that was checked during installation.
  deps=sorted({'@'.join(dest)for dest,_,_ in w.resolver.sites(src)if dest!=pc})
  evidence=[]
  for r in x.receipts:
   if any(z['id']+'@'+z['version']==a.coordinate for z in locked_rows(r)):
    evidence.append({'archive_sha256':r['archive_sha256'],'selected_application_coordinate':r['application']['id']+'@'+r['application']['version'],'checked_entry':r['checked_build']['entry'],'exact_member_canonical_sha256':row['canonical_sha256']})
  need(bool(evidence),'E_LIBRARY_LOCK','exact member not in actual archive verification receipt')
  out={'ok':True,'schema':'bind-local-archive-library-inspect-v1','coordinate':a.coordinate,'manifest_sha256':w.manifest_sha,'row':{'coordinate':a.coordinate,'id':pc[0],'version':pc[1],'canonical_sha256':row['canonical_sha256'],'modules_package':True,'scope':'local_selected_entry_checked_not_runtime_approval','source_visibility':'explicit-local-archive','exports':[{'name':n,'params':defs[n]['params'],'returns':defs[n]['returns'],'type_params':defs[n].get('type_params',[]),'declared_definition_found':True}for n in exports],'direct_source_package_references':deps,'declared_provider_import_modules':sorted({z['module']for z in imports})},'verified_archive_membership':evidence,'authority_granted':False,'business_approval':False,'runtime_execution':False,'scope':'actual original static archive selected-entry verification and exact member declarations; not every declaration checked as an invocation; no persistent installation'}
  return select_export(out,a.selected_export)

def plan_installed(a,w,H,root):
 row,present=installed_row(w,H,root,a.coordinate)
 need(present and row['modules_package'] and row['scope'] in ('pure','mixed'),'E_SCOPE','installed ordinary pure/mixed source required; no implicit host or historical flat admission')
 with tempfile.TemporaryDirectory(prefix='bind-installed-library-plan-')as td:
  t=Path(td);lib=t/'library'
  import contextlib,io
  with contextlib.redirect_stdout(io.StringIO()):w.cat.stage(w.catalog,w.rows,root,lib,[a.coordinate],False)
  app=lib/(a.coordinate+'.json');src=H.read(app);entry=H.local_entry(src,a.entry);need(entry in {x['name'] for x in row['exports']},'E_LINK','exact exported library entry required')
  lock=t/'library.lock.json';z=w.cli('package-lock','--package',app,'--package-entry',entry,'--library-dir',lib,'--output',lock,*w.typed_flags())
  need(z['application_sha256']==row['canonical_sha256'] and z['checked_library_input']['grant_source']=='none_from_library_lock' and z['business_approval'] is False,'E_PIN','actual selected entry lock/application identity differs')
  check=w.cli('check','--package',app,'--package-entry',entry,'--library-dir',lib,'--library-lock',lock,*w.typed_flags())
  core=check['core'];need(check['engine']['sha256']==w.prepared_core['sha256'] and core['effect_mask']==0 and not core.get('may_pause') and not core.get('requires_atomic') and core['independent_transport_verified'] is True,'E_SCOPE','actual selected library entry is not standard pure checked IR')
  return {'ok':True,'schema':'bind-installed-library-plan-v1','coordinate':a.coordinate,'entry':entry,'manifest_sha256':w.manifest_sha,'application_sha256':row['canonical_sha256'],'direct_source_coordinates':row['direct_source_package_references'],'staged_coordinates':sorted(p.stem for p in lib.glob('*.json')),'lock':z['lock'],'lock_sha256':z['lock_sha256'],'checked_ir_sha256':core['checked_ir_sha256'],'checked_core':w.prepared_core,'grant_source':'none_from_library_lock','authority_granted':False,'business_approval':False,'runtime_execution':False,'scope':'actual private selected-entry package lock + independent checked IR only; no project publication'}

def pack(a,w,H,root):
 output_path(a.output,root);need(not os.path.lexists(a.output),'E_OUTPUT','new local archive path required');src=H.read(a.package);entry=H.local_entry(src,a.entry);decl={}
 for x in a.license:
  k,sep,v=x.partition('=');need(sep and k and v and k not in decl,'E_INPUT','one explicit coordinate=license declaration per archive member');decl[k]=v
 with tempfile.TemporaryDirectory(prefix='bind-local-library-pack-')as td:
  t=Path(td);app=t/'app.json';H.snapshot(a.package,src,app);lib=a.library_dir if a.library_dir is not None else t/'empty-library'
  if a.library_dir is None:lib.mkdir()
  lock=t/'lock.json';x=w.cli('package-lock','--package',app,'--package-entry',entry,'--library-dir',lib,'--output',lock);need(x['checked_library_input']['grant_source']=='none_from_library_lock'and x['business_approval']is False,'E_PIN','actual package lock authority differs');license=t/'license.json';H.write(license,decl);z=w.cli('package-pack','--package',app,'--package-entry',entry,'--library-dir',lib,'--library-lock',lock,'--license-file',license,'--output',a.output);need(z['lock']==x['lock']and z['application']['sha256']==H.sha(H.canonical(src))and z['runtime_execution']is False and z['business_approval']is False and rawhash(a.output)==z['archive_sha256'],'E_PIN','actual data-only archive/check identity differs; if artifact exists do not treat as approved')
 return {**z,'scope':'exact local package archive, static selected-entry check only; no network publication or rights/approval inferred'}

def exact_receiving_origin(a,w,H,root,cli):
 # The previous detached project is a read-only source, never an authority.
 # No archive substitution, extra packages, edited app or current-Pin guess.
 need(a.package is None and a.entry is None and a.args_file is None and not a.archive and not a.archive_sha256 and not a.add and not a.library_upgrades,'E_INPUT','--from-directory is the exact detached receiving practice route; do not combine source/archive/add/upgrades options')
 need(a.policy is not None and isinstance(a.approved_spec_sha256,str),'E_INPUT','Fresh receiving acceptance requires separately reviewed independent policy and explicit approved digest')
 policy=H.read(a.policy);need(H.sha(H.canonical(policy))==a.approved_spec_sha256,'E_POLICY','approved canonical policy SHA differs; review again')
 src=Path(a.from_directory).absolute();dest=Path(a.directory).absolute()
 need(src.is_dir() and src.resolve()==src and not src.is_relative_to(root),'E_INPUT','choose existing ordinary detached practice directory outside installation')
 need(dest.parent.is_dir() and dest.parent.resolve()==dest.parent and not dest.resolve().is_relative_to(root) and not os.path.lexists(dest) and not dest.is_relative_to(src),'E_OUTPUT','choose a separate absent new project directory, not inside the original')
 need(not any(os.path.lexists(src/n)for n in ('workspace.json','project.db','program.sqlite','project.pin','pin.json','accepted-init.json','accepted-workflow.json')),'E_SCOPE','source already has authority or acceptance artifacts; no migration or reuse')
 guide=cli.parent/'project_receiving_template.py';expected_module='ed75d0db9e47726f7e72e665bf20e1f87213e259a02cc629c30f191258c06895'
 need(guide.is_file()and not guide.is_symlink()and rawhash(guide)==expected_module and w.standard_core_manifest['files'].get(str(guide.relative_to(root)),{}).get('sha256')==expected_module,'E_ENGINE','exact receiving practice template required')
 import project_receiving_template as receiving
 files,expected,app=receiving.reviewed(root,cli)
 # No trust in the advisory receipt by itself: current exact shipped source,
 # argument bytes, original lock, each actual local member and catalog agree.
 for n in ('app.json','args.json','library.lock.json','workflow.json','receiving-practice.receipt.json'):
  p=src/n;need(p.is_file()and p.resolve()==p,'E_PIN','detached receiving exact ordinary files required')
 need((src/'app.json').read_bytes()==files['receiving.json'].read_bytes()and (src/'args.json').read_bytes()==files['examples/example.args.json'].read_bytes(),'E_PIN','detached receiving app or arguments changed; use ordinary explicit prepare for other programs')
 oldlock=H.read(src/'library.lock.json');oldmeta=H.read(src/'workflow.json');marker=H.read(src/'receiving-practice.receipt.json')
 app_sha=H.sha(H.canonical(app));lock_sha=H.sha(H.canonical(expected))
 need(oldlock==expected and oldmeta.get('schema')=='bind-library-project-prepared-v1' and oldmeta.get('entry')=='run' and oldmeta.get('detached_only')is True and oldmeta.get('business_approval')is False and oldmeta.get('grant_source')=='none_from_library_lock' and oldmeta.get('application_sha256')==app_sha and oldmeta.get('lock_sha256')==lock_sha,'E_PIN','original detached workflow/lock differs')
 need(marker.get('template')=='receiving'and marker.get('kind')=='ordinary_detached_library_project' and marker.get('accepted_workspace')is False and marker.get('approval_granted')is False and marker.get('lock_sha256')==lock_sha and marker.get('checked_ir_sha256')==oldmeta.get('prepared_checked_ir_sha256') and marker.get('actual_report_sha256')==rawhash(files['examples/example-report.csv']),'E_PIN','detached receiving marker differs; not acceptance proof')
 lib=src/'library';need(lib.is_dir()and lib.resolve()==lib,'E_PIN','original ordinary library directory required')
 coords=[]
 for row in expected['packages']:
  coord=row['id']+'@'+row['version'];coords.append(coord);p=lib/(coord+'.json')
  need(p.is_file()and p.resolve()==p and H.sha(H.canonical(H.read(p)))==row['sha256'],'E_LIBRARY_LOCK','exact detached library member differs: '+coord)
  need(coord in w.rows and w.rows[coord]['canonical_sha256']==row['sha256'],'E_LIBRARY_LOCK','current original catalog differs from exact detached lock: '+coord)
 need(set(p.name for p in lib.iterdir())=={x+'.json'for x in coords},'E_LIBRARY_LOCK','unexpected or missing detached library members')
 return src,dest,files,expected,app_sha,lock_sha,oldmeta,policy

def prepare_receiving_from_directory(a,w,H,root,cli):
 src,dest,files,expected,app_sha,lock_sha,oldmeta,policy=exact_receiving_origin(a,w,H,root,cli)
 # Private snapshots of the already verified original installed exact app/args
 # and independently provided policy; the old directory is never edited.
 with tempfile.TemporaryDirectory(prefix='bind-receiving-accept-input-')as td:
  t=Path(td)
  H.snapshot(files['receiving.json'],H.read(src/'app.json'),t/'app.json')
  H.snapshot(files['examples/example.args.json'],H.read(src/'args.json'),t/'args.json')
  H.write(t/'policy.json',policy)
  a.package=t/'app.json';a.args_file=t/'args.json';a.entry='run';a.policy=t/'policy.json'
  # Keep original Workflow.prepare + original live CLI checks. Require its
  # actual new resolver result and independent checked IR equal the reviewed
  # detached project BEFORE original publication and acceptance.
  real=w.cli
  flags={'lock':False,'check':False}
  def guarded(*args):
   if args and args[0]=='init':
    need(flags['lock']and flags['check'],'E_PIN','original exact detached checks required before acceptance')
    need(H.sha(H.canonical(H.read(dest/'app.json')))==app_sha and H.read(dest/'library.lock.json')==expected and H.sha(H.canonical(H.read(dest/'policy.json')))==a.approved_spec_sha256,'E_PIN','new staged source/lock/policy changed before original Gate')
   x=real(*args)
   if args and args[0]=='package-lock':
    need(x['lock']==expected and x['lock_sha256']==lock_sha and x['application_sha256']==app_sha,'E_LIBRARY_LOCK','original resolver differs from exact detached lock; no acceptance')
    flags['lock']=True
   if args and args[0]=='check':
    need(x['core']['checked_ir_sha256']==oldmeta['prepared_checked_ir_sha256'] and x['core']['independent_transport_verified']is True,'E_PIN','original exact checked IR differs from detached source')
    flags['check']=True
   return x
  w.cli=guarded
  try:z=w.prepare(a)
  finally:w.cli=real
  need(flags['lock']and flags['check']and z.get('lock_sha256')==lock_sha and z.get('detached_only')is False,'E_PIN','original fresh acceptance receipt differs')
  return {**z,'source_detached_directory':str(src),'source_detached_written_by_this_route':False,'exact_detached_lock_preserved':True,'fresh_independent_policy_required':True,'no_approval_transfer':True,'new_separate_accepted_directory':str(dest)}

def exact_portable_module(w,root,cli):
 q=cli.parent/'project_local_install.py';expected='3da9a756f51ed09cf6e085b186cb3c11649e03f022c69a48dc6133ab9a77a1a5'
 need(q.is_file()and q.resolve()==q and rawhash(q)==expected and w.standard_core_manifest['files'].get(str(q.relative_to(root)),{}).get('sha256')==expected,'E_ENGINE','exact portable local install module required')
 import project_local_install
 return project_local_install

def invoke(a,root,cli):
 try:
  root=Path(root).resolve();cli=Path(cli).resolve();H=load(root,cli);w=H.Workflow(root,cli);action=a.library_action
  if getattr(a,'local_install',None) or getattr(a,'local_install_sha256',None):
   module=exact_portable_module(w,root,cli)
   with tempfile.TemporaryDirectory(prefix='bind-explicit-portable-install-')as td:
    paths,hashes,expected=module.flatten(a,w,H,root,Path(td));import copy
    b=copy.copy(a);b.archive=paths;b.archive_sha256=hashes;b.local_install=[];b.local_install_sha256=[];b._portable_module=module;b._portable_expected=expected
    x,rc=invoke(b,root,cli)
    if rc==0:x={**x,'portable_install_receipts_verified':len(expected),'portable_install_scope':'explicit retained exact descriptor and fresh original archive verification; no authorization or global discovery'}
    return x,rc
  if action=='inspect':
   if a.archive or a.archive_sha256:return inspect_archive(a,w,H,root),0
   return select_export(inspect_installed(a,w,H,root),a.selected_export),0
  if action=='plan':
   if a.package is not None or a.library_lock is not None:
    q=cli.parent/'project_library_complete_lock.py';expected='663507046e72fc70ffa068987e05e7ca49adeb710c316ce11d7e128042a0050f'
    need(q.is_file() and q.resolve()==q and rawhash(q)==expected and w.standard_core_manifest['files'].get(str(q.relative_to(root)),{}).get('sha256')==expected,'E_ENGINE','exact complete-lock preview helper required')
    import project_library_complete_lock
    return project_library_complete_lock.preview(a,w,H,root,cli),0
   need(a.coordinate is not None,'E_INPUT','exact installed coordinate required')
   return plan_installed(a,w,H,root),0
  if action=='pack':return pack(a,w,H,root),0
  if action=='install':
   if getattr(a,'retain_local',False):return exact_portable_module(w,root,cli).retain(a,w,H,root),0
   output_path(a.directory,root);return w.cli('package-install','--archive',a.archive,'--archive-sha256',a.archive_sha256,'--directory',a.directory),0
  if action=='run':return w.run(a),0
  if action=='compile':
   output_path(a.output,root)
   if a.manifest:output_path(a.manifest,root)
   o=['compile',*w.call_scope(a.directory.resolve(),a.pin),'--output',a.output]
   if a.manifest:o+=['--manifest',a.manifest]
   return w.cli(*o),0
  if action=='upgrade-commit':output_path(a.output_pin,root);return w.upgrade_commit(a),0
  if action=='prepare':
   if a.practice is not None:
    q=cli.parent/'project_invoice_practice.py';expected='51691be5064072589d388b76f8931a9bb135ca8c443495d07f7a2181fcae278c'
    need(q.is_file()and q.resolve()==q and rawhash(q)==expected and w.standard_core_manifest['files'].get(str(q.relative_to(root)),{}).get('sha256')==expected,'E_ENGINE','exact invoice practice module required')
    import project_invoice_practice
    return project_invoice_practice.prepare(a,w,H,root,cli),0
   if a.from_directory is not None:return prepare_receiving_from_directory(a,w,H,root,cli),0
   need(a.package is not None and a.entry is not None and a.args_file is not None,'E_INPUT','ordinary prepare requires --package, --entry and --args-file, or exact --from-directory')
  if action in ('prepare','upgrade-plan'):output_path(a.directory if action=='prepare'else a.output,root)
  with tempfile.TemporaryDirectory(prefix='bind-local-archives-')as t:
   x=LocalStage(H,w,Path(t),a.archive,a.archive_sha256,getattr(a,'_portable_module',None),getattr(a,'_portable_expected',None))
   if action=='find':
    w.rows=x.catalog_rows;z=w.find(a.query,a.all);z['explicit_local_matches']=x.declared_matches(a.query);z['local_archive_checked_entries']=[r['checked_build']['entry']for r in x.receipts]
    # Workflow has just verified each exact extension source against the actual installed formal manifest, raw and canonical identity; historical public visibility is a separate compatibility field.
    for match in z['matches']:
     ext=w.extensions.get(match['coordinate'])
     if ext is not None:
      need(w.rows[match['coordinate']]==ext,'E_PIN','installed extension catalogue identity differs')
      match['current_installed_source']={'status':'exact_installed_manifest_member_verified','source_manifest_member_present':True}
    z['source_visibility_note_zh']='source_visibility为历史公开源码投影，不表示本次安装是否有源。current_installed_source仅在本次真实验证的当前安装扩展显示；其他坐标用inspect核对实际安装源。均不证明任意调用可运行或授权。'
    return z,0
   if action=='prepare':z=w.prepare(a)
   else:z=w.upgrade_plan(a)
   # Existing workflow writes original authority/preview before this receipt;
   # local archive identifiers are supplementary provenance, not another lock.
   z['explicit_local_archives']=[{'archive_sha256':r['archive_sha256'],'application':r['application'],'checked_entry':r['checked_build']['entry'],'exact_members':locked_rows(r)}for r in x.receipts];z['scope']='actual selected package archive verification + exact current library workflow; no new approval inferred'
   if x.receipts:
    dest=(a.directory if action=='prepare'else a.output).resolve()/'local-archives.receipt.json'
    receipt={'schema':'bind-local-archive-provenance-receipt-v1','action':action,'program':z.get('program'),'base_program':z.get('base_program'),'lock_sha256':z.get('lock_sha256'),'draft_sha256':z.get('draft_sha256'),'preview_token':z.get('preview_token'),'archive_receipts':z['explicit_local_archives'],'authority':'supplementary exact archive provenance only; original lock/Project owns program, approval and execution'}
    try:H.write(dest,receipt);z['local_archive_receipt_file']=str(dest)
    except OSError as ex:z['local_archive_receipt_file']=None;z['local_archive_receipt_write_failure']=str(ex)
   return z,0
 except subprocess.TimeoutExpired:return {'ok':False,'code':'E_RESOURCE','error':'original package/Project command timed out; accepted or published status is unknown; inspect actual target and ProgramPin before retry','accepted_status':'unknown_not_verified'},2
 except (ValueError,OSError,KeyError,TypeError)as e:return {'ok':False,'code':getattr(e,'code','E_INPUT'),'error':str(e),'detail':getattr(e,'detail',None)},2
