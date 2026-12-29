"""Converge ordinary local library lifecycle at `bind project library`.
Existing data-only package pack/install, exact V64 library helper, original Project/Gate/CAS.
No network, automatic versions, arbitrary commands, approvals or host grant inferred from a package.
"""
from pathlib import Path
import hashlib,importlib.util,json,os,shutil,subprocess,sys,tempfile
TOOL='bind-v107-current-library-workflow/source/library_project.py';TOOL_SHA='747112f72f9104889d0b4070aed192a1edd61e5f8c49e67373f12c7f120e4850'
def register(q):
 p=q.add_parser('library',help='Find, package, install, consume and explicitly upgrade local ordinary libraries');s=p.add_subparsers(dest='library_action',required=True)
 def archives(a):
  a.add_argument('--archive',type=Path,action='append',default=[],help='Explicit local data-only package archive; repeat with matching raw SHA');a.add_argument('--archive-sha256',action='append',default=[],help='Independently trusted raw hash for each archive, in the same order')
 a=s.add_parser('find',help='Read installed catalogue and optional explicitly verified local archives');a.add_argument('query');a.add_argument('--all',action='store_true');archives(a)
 a=s.add_parser('pack',help='Actual static package lock and deterministic local archive; no release or publish to network');a.add_argument('--package',type=Path,required=True);a.add_argument('--entry',required=True);a.add_argument('--library-dir',type=Path);a.add_argument('--license',action='append',required=True,help='Explicit caller declaration COORDINATE=LICENSE (including NOASSERTION); one per exact package member');a.add_argument('--output',type=Path,required=True)
 a=s.add_parser('install',help='Install exact local archive using its independently trusted raw digest');a.add_argument('--archive',type=Path,required=True);a.add_argument('--archive-sha256',required=True);a.add_argument('--directory',type=Path,required=True)
 a=s.add_parser('prepare',help='Actual local package lock/check/run; optional explicitly approved original project');a.add_argument('--package',type=Path,required=True);a.add_argument('--entry',required=True);a.add_argument('--directory',type=Path,required=True);a.add_argument('--args-file',type=Path,required=True);a.add_argument('--add',action='append',default=[]);a.add_argument('--policy',type=Path);a.add_argument('--approved-spec-sha256');a.add_argument('--library-upgrades',action='store_true');archives(a)
 a=s.add_parser('run',help='Run exact ordinary project or explicit accepted Pin');a.add_argument('--directory',type=Path,default=Path('.'));a.add_argument('--pin',type=Path);a.add_argument('--args-file',type=Path)
 a=s.add_parser('compile',help='Original exact approved Project compiler; no inferred grant');a.add_argument('--directory',type=Path,default=Path('.'));a.add_argument('--pin',type=Path);a.add_argument('--output',type=Path,required=True);a.add_argument('--manifest',type=Path)
 a=s.add_parser('upgrade-plan',help='Explicit same-identity replacement version; original read-only preview; no publication');a.add_argument('--directory',type=Path,default=Path('.'));a.add_argument('--pin',type=Path);a.add_argument('--replace',action='append',required=True);a.add_argument('--output',type=Path,required=True);archives(a)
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
 def __init__(self,helper,w,td,paths,hashes):
  self.helper=helper;self.original=w.cat;self.catalog_rows=dict(w.rows);self.local={};self.receipts=[];self.location=td/'archives';need(len(paths)==len(hashes)and len(paths)<=32,'E_INPUT','one independently trusted raw SHA per explicit local archive')
  for p,h in zip(paths,hashes):
   # Existing package-install verifies archive digest, exact member set,
   # dependency closure and independently rechecks selected-entry build, then
   # installs only data into this private directory (no application execution).
   x=w.cli('package-install','--archive',p,'--archive-sha256',h,'--directory',self.location);need(x['archive_sha256']==h and x['authority_granted']is False and x['runtime_execution']is False,'E_PIN','actual local archive ungranted receipt required');self.receipts.append(x)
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

def pack(a,w,H,root):
 output_path(a.output,root);need(not os.path.lexists(a.output),'E_OUTPUT','new local archive path required');src=H.read(a.package);entry=H.local_entry(src,a.entry);decl={}
 for x in a.license:
  k,sep,v=x.partition('=');need(sep and k and v and k not in decl,'E_INPUT','one explicit coordinate=license declaration per archive member');decl[k]=v
 with tempfile.TemporaryDirectory(prefix='bind-local-library-pack-')as td:
  t=Path(td);app=t/'app.json';H.snapshot(a.package,src,app);lib=a.library_dir if a.library_dir is not None else t/'empty-library'
  if a.library_dir is None:lib.mkdir()
  lock=t/'lock.json';x=w.cli('package-lock','--package',app,'--package-entry',entry,'--library-dir',lib,'--output',lock);need(x['checked_library_input']['grant_source']=='none_from_library_lock'and x['business_approval']is False,'E_PIN','actual package lock authority differs');license=t/'license.json';H.write(license,decl);z=w.cli('package-pack','--package',app,'--package-entry',entry,'--library-dir',lib,'--library-lock',lock,'--license-file',license,'--output',a.output);need(z['lock']==x['lock']and z['application']['sha256']==H.sha(H.canonical(src))and z['runtime_execution']is False and z['business_approval']is False and rawhash(a.output)==z['archive_sha256'],'E_PIN','actual data-only archive/check identity differs; if artifact exists do not treat as approved')
 return {**z,'scope':'exact local package archive, static selected-entry check only; no network publication or rights/approval inferred'}

def invoke(a,root,cli):
 try:
  root=Path(root).resolve();cli=Path(cli).resolve();H=load(root,cli);w=H.Workflow(root,cli);action=a.library_action
  if action=='pack':return pack(a,w,H,root),0
  if action=='install':
   output_path(a.directory,root);return w.cli('package-install','--archive',a.archive,'--archive-sha256',a.archive_sha256,'--directory',a.directory),0
  if action=='run':return w.run(a),0
  if action=='compile':
   output_path(a.output,root)
   if a.manifest:output_path(a.manifest,root)
   o=['compile',*w.call_scope(a.directory.resolve(),a.pin),'--output',a.output]
   if a.manifest:o+=['--manifest',a.manifest]
   return w.cli(*o),0
  if action=='upgrade-commit':output_path(a.output_pin,root);return w.upgrade_commit(a),0
  if action in ('prepare','upgrade-plan'):output_path(a.directory if action=='prepare'else a.output,root)
  with tempfile.TemporaryDirectory(prefix='bind-local-archives-')as t:
   x=LocalStage(H,w,Path(t),a.archive,a.archive_sha256)
   if action=='find':
    w.rows=x.catalog_rows;z=w.find(a.query,a.all);z['explicit_local_matches']=x.declared_matches(a.query);z['local_archive_checked_entries']=[r['checked_build']['entry']for r in x.receipts];return z,0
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
