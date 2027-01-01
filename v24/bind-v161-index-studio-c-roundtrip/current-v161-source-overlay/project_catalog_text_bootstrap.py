"""Exact installed-catalogue bridge for ordinary cold text use declarations.
No new evaluator, permission, profile, approval, Store or Gate implementation.
The original text bootstrap owns the complete independent review and start.
"""
import ast,copy,hashlib,json,os,re,stat,sys,tempfile,contextlib,io,ctypes,shutil
from pathlib import Path
import project_text_bootstrap as old
import library_lock as L
import text_projection as text
SCHEMA='bind-catalog-review-dependency-origin-v1'
PREFIX='.bind-catalog-review-'
OLD_SHA='12ff10582e045901f77ab816aa12f597761ca8746fb14a409b44561d45d52103'
WORKFLOW_SHA='233113e59fa9c7728cbc74f10b325847aec1e76d614bb8d572cf574738dd3db2'
HELPER='bind-v161-data-index-catalog/source/library_project.py'
HELPER_SHA='1fa6164ea26409795ee5380c9ff67d3e38371ef15376b79b668b213dcbd84b04'
CAPTURE_SHA='73a1db0f9c4f5db375a83d1acce3420d2095655d856f4d0d428639fe0ae9648a'
def need(x,c,m):old.need(x,c,m)
def sha(b):return hashlib.sha256(b).hexdigest()
def declares(tree):
 return [n.value for n in tree.body if isinstance(n,ast.Expr)and isinstance(n.value,ast.Call)and isinstance(n.value.func,ast.Name)and n.value.func.id=='use']
def owner_prefix(review):
 return PREFIX+sha(os.fsencode(str(Path(review).absolute())))[:24]+'-'
def selected(a):
 if a.project_action=='plan':
  if a.text_source is None or a.library_dir is not None or a.library_lock is not None:return False
  return bool(declares(old.parse(old.capture(a.text_source)[1])))
 if a.project_action=='start' and a.review is not None:
  _,r=old.capture(a.review);doc=L.parse(r)
  if not isinstance(doc,dict)or doc.get('schema')!=old.SCHEMA:return False
  inp=doc.get('inputs')
  if not isinstance(inp,dict):return False
  # Namespace reserved for generated review-owned staging. Never fall back
  # to ordinary explicit-lock start if its provenance sidecar is missing.
  for k in ('library_dir','library_lock'):
   z=inp.get(k)
   if isinstance(z,str)and Path(z).parent.name.startswith(PREFIX):return True
 return False
def uses(content,package,version):
 app=L.coord(package,version);tree=old.parse(content);declared=set(declares(tree));out={};locals=set()
 for n in tree.body:
  if isinstance(n,ast.FunctionDef):
   k=old.word(n.name);need(k not in locals and k not in out,'E_TEXT','duplicate local definition/alias');locals.add(k)
  elif isinstance(n,ast.Expr)and n.value in declared:
   x=n.value;need(len(x.args)in (2,3)and not x.keywords,'E_TEXT','use("Package@Version::export", "alias", optional_explicit_type_arguments)')
   target,alias=map(text.literal,x.args[:2]);old.word(alias)
   need(type(target)is str and target.count('::')==1,'E_TEXT','exact catalogue exported coordinate')
   coord,export=target.split('::');need(coord.count('@')==1,'E_TEXT','exact Package@Version::export required')
   p,v=L.coord(*coord.split('@'));need(0<len(export)<=128,'E_TEXT','bounded exact exported function name')
   need((p,v)!=app,'E_LIBRARY_LOCK','application cannot shadow its own declared library')
   need(alias not in out and alias not in locals,'E_TEXT','duplicate local alias')
   out[alias]={'coordinate':coord,'export':export}
   if len(x.args)==3:out[alias]['type_arguments']=text.literal(x.args[2])
  else:raise text.TextRefusal('E_TEXT','only ordinary def and explicit use declarations; no executable top-level code')
 need(0<len(out)<=128,'E_RESOURCE','bounded explicit use declarations')
 return out
def capture_setup(result):
 root=Path(result['root']).resolve();entry=Path(result['current_cli']).absolute();folder=entry.parent
 # Original bounded regular capture, stat identity and safe path. This also
 # watches installed exact component identity across private resolution.
 cp=folder/'project_policy_transition_review.py';need(cp.is_file()and not cp.is_symlink()and cp.resolve()==cp and sha(cp.read_bytes())==CAPTURE_SHA,'E_ENGINE','exact original capture helper required')
 import project_policy_transition_review as pr
 need(Path(pr.__file__).absolute()==cp,'E_ENGINE','exact dispatched capture helper required')
 watched={}
 def add(p,limit=8*1024*1024,expected=None):
  p=Path(p).absolute();b,ident=pr.capture(p,limit);z={'sha256':sha(b),'identity':list(ident),'bytes':len(b),'mode':oct(stat.S_IMODE(ident[2]))}
  need(expected is None or z['sha256']==expected,'E_ENGINE','exact installed component differs: '+p.name)
  if p in watched:
   former,former_limit=watched[p]
   need(former==z,'E_STALE','installed evidence changed: '+p.name)
   # A selected library can have already been read by the catalogue
   # descriptor validator under a broader bound. Bind unchanged actual
   # identity, and keep the tighter proven limit for every future check.
   watched[p]=(z,min(former_limit,limit))
  else:watched[p]=(z,limit)
  return b,z
 def recheck():
  for p,(z,limit) in list(watched.items()):
   # capture+raw/mode/stat, no reassignment or trust of prior client receipt
   add(p,limit,z['sha256'])
 def facts():
  return [{'path':str(p.relative_to(root)),**z}for p,(z,_)in sorted(watched.items(),key=lambda kv:str(kv[0]))]
 mpath=folder/'PACK-MANIFEST.json';mraw,midentity=add(mpath,64*1024*1024);manifest=L.parse(mraw);files=manifest['files']
 def component(p,expected=None,limit=8*1024*1024):
  p=Path(p).absolute();need(p.is_relative_to(root),'E_PIN','installed component outside selected root');n=str(p.relative_to(root));r=files.get(n);need(isinstance(r,dict),'E_PIN','exact installed manifest row required: '+n)
  b,z=add(p,limit,expected or r.get('sha256'));need(z['sha256']==r.get('sha256')and z['bytes']==r.get('bytes')and z['mode']==r.get('mode'),'E_PIN','installed manifest raw/size/mode differs: '+n);return b,z
 component(cp,CAPTURE_SHA);component(entry,result['entry_sha256']);component(folder/'project_quickstart.py')
 component(folder/'project_catalog_text_bootstrap.py');component(folder/'project_text_bootstrap.py',OLD_SHA);component(folder/'project_library_workflow.py',WORKFLOW_SHA);component(root/HELPER,HELPER_SHA)
 for n,mod in [('project_text_bootstrap.py',old),('library_lock.py',L),('text_projection.py',text)]:
  component(folder/n);need(Path(mod.__file__).absolute()==folder/n,'E_ENGINE','exact dispatched source helper required: '+n)
 component(folder/'package_resolution.py')
 component(root/'bind-v82-library-catalog/catalog.py');component(root/'bind-v82-library-catalog/catalog.json')
 component(root/'bind-v37-flow-fix/bind-core-flow-fix','72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8')
 import project_library_workflow as wmod
 need(Path(wmod.__file__).absolute()==folder/'project_library_workflow.py' and wmod.TOOL==HELPER and wmod.TOOL_SHA==HELPER_SHA,'E_ENGINE','exact dispatched catalogue workflow required')
 helper=wmod.load(root,entry);need(Path(helper.__file__).absolute()==root/HELPER,'E_ENGINE','exact catalogue implementation path')
 # This exact helper consumes the old mandatory descriptor, optional CSV
 # descriptor and the explicitly enumerated current V149 extension groups.
 # Capture all consumed descriptor and current source rows BEFORE Workflow,
 # not only the eventually selected closure. The original exact helper
 # remains responsible for semantic coordinate/row/scope validation.
 def descriptor(rel,expected):
  b,_=component(root/rel,expected);doc=L.parse(b)
  need(isinstance(doc,dict)and isinstance(doc.get('rows'),list)and len(doc['rows'])<=64,'E_PIN','bounded exact installed descriptor rows')
  for row in doc['rows']:
   n=row.get('source_path') if isinstance(row,dict) else None
   need(isinstance(n,str)and not Path(n).is_absolute()and '..' not in Path(n).parts and '\\' not in n,'E_PIN','exact descriptor source path')
   if n in files:component(root/n,row.get('raw_sha256'))
 descriptor(helper.CURRENT_EXTENSION,helper.CURRENT_EXTENSION_SHA)
 csv_pair=(helper.CSV_ENTRY,helper.CSV_SOURCE);csv_present=[n in files for n in csv_pair]
 if any(csv_present):
  need(all(csv_present),'E_PIN','incomplete installed CSV descriptor/source')
  for n in csv_pair:component(root/n)
 for prefix in ('STATS','DISTANCE','SHA256','BASE64URL','ENVTEXT','DELIMITER','LINEDIFF','DEPENDENCY','JSON_POINTER','JSON_MERGE_PATCH','CSV_HEADER','PACKAGE_COMPATIBILITY','CSV_CONTRACT','TABLE_KEY_INTEGRITY','URL_REFERENCE','TABLE_ALIGNMENT'):
  rel=getattr(helper,prefix+'_EXTENSION');src=getattr(helper,prefix+'_SOURCE');present=[n in files for n in (rel,src)]
  if any(present):
   need(all(present),'E_PIN','incomplete exact catalogue descriptor/source pair')
   descriptor(rel,getattr(helper,prefix+'_EXTENSION_SHA'))
 # These are the remaining exact descriptor groups consumed by the current
 # pinned Workflow. Watch every member, not only the dependency closure.
 for rel,expected,sources in (
   (helper.PORTABLE_STREAM_EXTENSION,helper.PORTABLE_STREAM_EXTENSION_SHA,(helper.PORTABLE_UTF8_SOURCE,helper.PORTABLE_CSV_SOURCE)),
   (helper.JSON_PATCH_EXTENSION,helper.JSON_PATCH_EXTENSION_SHA,(helper.JSON_PATCH_SOURCE,)),
   (helper.TIME_DURATION_EXTENSION,helper.TIME_DURATION_EXTENSION_SHA,(helper.TIME_DURATION_SOURCE,)),
   (helper.IPV4_EXTENSION,helper.IPV4_EXTENSION_SHA,(helper.IPV4_SOURCE,)),
   (helper.IPV6_EXTENSION,helper.IPV6_EXTENSION_SHA,(helper.IPV6_SOURCE,)),
   (helper.MAP_PATCH_EXTENSION,helper.MAP_PATCH_EXTENSION_SHA,(helper.MAP_PATCH_SOURCE,)),
   (helper.DATA_INDEX_EXTENSION,helper.DATA_INDEX_EXTENSION_SHA,(helper.DATA_INDEX_SOURCE,))):
  present=[n in files for n in (rel,*sources)]
  if any(present):
   need(all(present),'E_PIN','incomplete exact catalogue descriptor/source group')
   descriptor(rel,expected)
   for n in sources:component(root/n)
 recheck()
 w=helper.Workflow(root,entry)
 need(w.manifest_sha==midentity['sha256'] and w.cli_sha==result['entry_sha256'],'E_STALE','actual catalogue manifest/CLI changed')
 # Existing catalog stage independently verifies this archived formal digest.
 component(root/w.catalog['pack_manifest_relative_path'],w.catalog['pack_manifest_sha256'],64*1024*1024)
 recheck()
 return root,entry,w,component,recheck,facts,midentity
def derive(result,td,options,source_path,rules_path,*,local_capture=None):
 root,entry,w,component,installed_recheck,facts,midentity=capture_setup(result)
 local_fact,local_recheck=local_capture() if local_capture is not None else (None,lambda:None)
 if local_capture is not None:
  for name in ("source_local_text.py","source_local_workspace.py","source_local_locked.py","source_core_build.py","SOURCE-CORE-INPUTS.json","source_local_text_edit.py"):
   component(entry.parent/name)
 def recheck():
  installed_recheck();local_recheck()
 recheck()
 sp,sraw,si=old.capture_ident(source_path);rp,rraw,ri=old.capture_ident(rules_path)
 need(sp!=rp and si[:2]!=ri[:2],'E_INPUT','distinct ordinary source and independent rules required')
 declared=uses(sraw,options['package'],options['version'])
 need(options['package']+'@'+options['version'] not in w.rows,'E_LIBRARY_LOCK','application coordinate collides with installed catalogue')
 roots=sorted({v['coordinate']for v in declared.values()});closure={}
 def add(k):
  if k in closure:return
  need(len(closure)<128 and k in w.rows,'E_LIBRARY_LOCK','unknown/bounded exact installed catalogue coordinate: '+k)
  r=w.rows[k];need(r['scope']=='pure' and r['modules_package'] is True and not r['declared_provider_references'] and not r['declared_provider_import_modules'],'E_SCOPE','catalogue draft only exact pure ordinary libraries, no provider: '+k)
  p=root/r['source_path'];b,z=component(p,r['raw_sha256'],1024*1024);obj=L.parse(b)
  need('@'.join(L.package_coordinate(obj))==k and L.digest(obj)==r['canonical_sha256'],'E_LIBRARY_LOCK','exact catalogue source coordinate differs: '+k)
  deps=sorted({'@'.join(coord)for coord,_,_ in w.resolver.sites(obj)if '@'.join(coord)!=k})
  need(deps==r['direct_source_package_references'] and not any(m.get('imports')for m in obj['modules'].values()),'E_LIBRARY_LOCK','installed semantic source closure or provider differs: '+k)
  closure[k]={'coordinate':k,'path':r['source_path'],'canonical_sha256':r['canonical_sha256'],'raw_sha256':r['raw_sha256'],'source_identity':z['identity'],'bytes':z['bytes'],'mode':z['mode'],'dependencies':deps}
  for dep in deps:add(dep)
 for k in roots:add(k)
 for v in declared.values():
  exp=[e for e in w.rows[v['coordinate']]['exports'] if e.get('name')==v['export']]
  need(len(exp)==1 and exp[0].get('declared_definition_found')is True,'E_LINK','exact declared catalogue export required')
  if exp[0].get('type_params'):
   need('type_arguments'in v,'E_SCOPE','cold generic use requires exact explicit closed type arguments')
   old.explicit_closed_signature(exp[0],v['type_arguments'])
  else:need('type_arguments'not in v,'E_TYPE','explicit type arguments require generic export')
 need(sum(x['bytes']for x in closure.values())<=8*old.LIMIT,'E_RESOURCE','bounded staged exact library bytes')
 recheck();libdir=td/'libraries'
 with contextlib.redirect_stdout(io.StringIO()):w.cat.stage(w.catalog,w.rows,root,libdir,roots,False)
 need(set(p.name for p in libdir.iterdir())=={k+'.json'for k in closure},'E_LIBRARY_LOCK','original staged files differ from exact closure')
 for k,z in closure.items():
  p,b,ident=old.capture_ident(libdir/(k+'.json'));need(sha(b)==z['raw_sha256']and L.digest(L.parse(b))==z['canonical_sha256'],'E_PIN','original staged exact library source differs')
 lock=L.pin(libdir,sorted(closure));app,_,_=old.source_draft(sraw,options['package'],options['version'],options['entry'],lock,libdir,access_sugar=(local_capture is None))
 appfile=td/'package.json';appfile.write_bytes(L.canonical(app)+b'\n');lockfile=td/'library.lock.json'
 lockreceipt=w.cli('package-lock','--package',appfile,'--package-entry',options['entry'],'--library-dir',libdir,'--output',lockfile,*w.typed_flags())
 need(lockreceipt['lock']==lock and L.parse(lockfile.read_bytes())==lock and lockreceipt['lock_sha256']==L.digest(lock)and lockreceipt['application_sha256']==L.digest(app) and lockreceipt['business_approval']is False and lockreceipt['runtime_execution']is False and lockreceipt['checked_library_input']['grant_source']=='none_from_library_lock','E_LIBRARY_LOCK','declared catalogue closure differs from actual selected-entry package lock; remove unused or stale use declarations')
 # Sidecar contains actual catalogue-origin evidence. Its canonical raw
 # digest is encoded into the stable stage directory name, which is then
 # included verbatim in the unmodified original review and original token.
 origin={'schema':SCHEMA,'manifest_sha256':w.manifest_sha,'original_cli_sha256':w.cli_sha,
  'declared_uses':declared,'root_coordinates':roots,'packages':[closure[k]for k in sorted(closure)],
  'lock':lock,'lock_sha256':L.digest(lock),'lock_raw_sha256':sha(lockfile.read_bytes()),
  'actual_selected_application_sha256':lockreceipt['application_sha256'],
  'source_text':str(sp),'source_text_raw_sha256':sha(sraw),'source_text_identity':si,
  'rules_text':str(rp),'rules_text_raw_sha256':sha(rraw),'rules_text_identity':ri,
  'options':options,'installed_components':facts(),
  'authority_granted':False,'business_approval':False,'runtime_execution':False}
 if local_capture is not None:origin['local_build']=local_fact
 recheck()
 need(old.capture_ident(sp)==(sp,sraw,si)and old.capture_ident(rp)==(rp,rraw,ri),'E_STALE','source or rule input changed before catalogue draft')
 return origin,recheck
def parent_fd(parent):
 parent=Path(parent).absolute();need(parent.is_dir()and parent.resolve()==parent,'E_OUTPUT','explicit safe existing review parent required')
 fd=os.open(parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  st=os.fstat(fd);need((st.st_dev,st.st_ino)==(parent.stat().st_dev,parent.stat().st_ino),'E_STALE','review parent changed')
  return fd
 except BaseException:
  os.close(fd);raise
def watch_parent(parent,fd):
 st=os.fstat(fd);p=Path(parent)
 need(p.resolve()==p and (st.st_dev,st.st_ino)==(p.stat().st_dev,p.stat().st_ino),'E_STALE','review parent changed during dependency staging')
def publish_stage(private,dest,fd):
 # Linux exclusive rename of a complete, private same-parent stage. Parent
 # fd anchored so pathname substitution cannot redirect publication.
 watch_parent(dest.parent,fd)
 libc=ctypes.CDLL(None,use_errno=True);need(hasattr(libc,'renameat2'),'E_OUTPUT','exclusive review dependency publication unavailable')
 fn=libc.renameat2;fn.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];fn.restype=ctypes.c_int
 need(private.parent==dest.parent and fn(fd,os.fsencode(private.name),fd,os.fsencode(dest.name),1)==0,'E_OUTPUT','exclusive dependency publication refused')
 # After successful rename this is owned, unaccepted review staging. Never
 # remove it on a later error or overwrite output; callers report its path.
 os.fsync(fd);watch_parent(dest.parent,fd)
def stage_identity(stage):
 # Parent rename changes directory ctime, but not its device/inode/mode.
 # Every generated regular member, including origin itself, is separately
 # bound by identity here. The original review additionally binds full
 # lock/member size/timestamp identity and exact bytes.
 def identity(p,is_dir=False):
  z=p.lstat();need((stat.S_ISDIR(z.st_mode)if is_dir else stat.S_ISREG(z.st_mode))and p.resolve()==p,'E_PIN','exact regular staging identity required')
  return [z.st_dev,z.st_ino,z.st_mode]
 lib=stage/'libraries';need(lib.is_dir()and lib.resolve()==lib,'E_PIN','exact staged library directory required')
 rows={'stage':identity(stage,True),'libraries':identity(lib,True),'origin.json':identity(stage/'origin.json'),'library.lock.json':identity(stage/'library.lock.json'),'package.json':identity(stage/'package.json')}
 for p in sorted(lib.iterdir()):rows['libraries/'+p.name]=identity(p)
 return rows
def verify_stage(stage,origin):
 need(stage.is_dir()and stage.resolve()==stage and stat.S_IMODE(stage.stat().st_mode)==0o700,'E_PIN','exact review-owned private dependency stage required')
 need(set(x.name for x in stage.iterdir())=={'libraries','library.lock.json','origin.json','package.json'},'E_PIN','exact review-owned staged inventory required')
 need(stage_identity(stage)==origin.get('staging_identity'),'E_STALE','review-owned stage or staged member identity changed')
 lp=stage/'library.lock.json';_,lockraw,_=old.capture_ident(lp);need(sha(lockraw)==origin['lock_raw_sha256']and L.parse(lockraw)==origin['lock'],'E_PIN','exact generated staged lock differs')
 app=stage/'package.json';_,appraw,_=old.capture_ident(app);need(L.digest(L.parse(appraw))==origin['actual_selected_application_sha256'],'E_PIN','exact generated staged application differs')
 lib=stage/'libraries';need(lib.is_dir()and lib.resolve()==lib,'E_PIN','exact staged library directory required')
 rows={x['coordinate']+'.json':x for x in origin['packages']};need(set(p.name for p in lib.iterdir())==set(rows),'E_PIN','exact staged library member set differs')
 for n,x in rows.items():
  _,b,_=old.capture_ident(lib/n);need(sha(b)==x['raw_sha256']and L.digest(L.parse(b))==x['canonical_sha256'],'E_PIN','exact staged library bytes differ: '+n)
 return lib,lp
def origin_bytes(origin):return old.canon(origin)+b'\n'
def validate_origin(stage,review,origin):
 b=origin_bytes(origin);expected=owner_prefix(review)+sha(b)
 need(stage.parent==review.parent and stage.name==expected,'E_PIN','review-owned dependency sidecar identity/path differs')
 _,raw,_=old.capture_ident(stage/'origin.json');need(raw==b,'E_PIN','exact installed catalogue origin sidecar differs')
 return verify_stage(stage,origin)
def stage_plan(result,dest,options,source_path,rules_path,original_plan,compare_original,fail,*,local_capture=None):
 fd=parent_fd(dest.parent);stage=None;published=False;private=None;private_id=None
 try:
  watch_parent(dest.parent,fd)
  # Reserve a unique name directly inside the already opened parent. Do
  # not follow a substituted parent or use path-based recursive cleanup.
  for _ in range(8):
   name='.bind-catalog-private-'+os.urandom(16).hex()
   try:os.mkdir(name,0o700,dir_fd=fd);break
   except FileExistsError:continue
  else:raise text.TextRefusal('E_OUTPUT','cannot reserve private review staging')
  private=dest.parent/name
  st=os.stat(name,dir_fd=fd,follow_symlinks=False);private_id=(st.st_dev,st.st_ino)
  watch_parent(dest.parent,fd)
  origin,recheck=derive(result,private,options,source_path,rules_path,local_capture=local_capture)
  # Allocate origin's regular inode before encoding its own stable identity.
  # Its raw bytes bind that identity via the final reviewed stage name.
  origin_path=private/'origin.json'
  with origin_path.open('xb') as o:
   origin['staging_identity']=stage_identity(private)
   ob=origin_bytes(origin);need(len(ob)<=old.LIMIT,'E_RESOURCE','bounded exact catalogue origin')
   o.write(ob);o.flush();os.fsync(o.fileno())
  verify_stage(private,origin);stage=dest.parent/(owner_prefix(dest)+sha(ob))
  need(not os.path.lexists(stage),'E_OUTPUT','review dependency stage already exists; choose a new review path')
  recheck();watch_parent(dest.parent,fd);st=os.stat(private.name,dir_fd=fd,follow_symlinks=False);need((st.st_dev,st.st_ino)==private_id,'E_STALE','private review stage identity changed')
  for f in private.rglob('*'):
   if f.is_file():
    with f.open('rb')as z:os.fsync(z.fileno())
  for d in (private/'libraries',private):
   f=os.open(d,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
   try:os.fsync(f)
   finally:os.close(f)
  try:publish_stage(private,stage,fd);published=True
  except (text.TextRefusal,OSError,ValueError):
   # A rename may have succeeded before the parent fsync/recheck failed.
   # Check the anchored result inode, not the external pathname.
   try:
    st=os.stat(stage.name,dir_fd=fd,follow_symlinks=False);published=(st.st_dev,st.st_ino)==private_id
   except OSError:pass
   raise
  lib,lp=validate_origin(stage,dest,origin);recheck();watch_parent(dest.parent,fd)
  def prepublish():
   recheck();validate_origin(stage,dest,origin);watch_parent(dest.parent,fd)
  x,rc=original_plan(lib,lp,origin,prepublish)
  if rc or not x.get('ok'):
   return {**x,'dependency_stage':str(stage),'stage_published_unaccepted':True,'note':'Dependency staging retained; no business approval. Choose a new review path, do not overwrite.'},rc or 1
  compare_original(x,origin)
  recheck();validate_origin(stage,dest,origin);watch_parent(dest.parent,fd)
  return {**x,'catalogue_dependency_stage':str(stage),'catalogue_origin_sha256':sha(ob),'catalogue_lock_sha256':origin['lock_sha256'],'catalogue_approval_granted':False},rc
 except (text.TextRefusal,OSError,ValueError,TypeError,KeyError)as e:
  if published:
   return fail(getattr(e,'code','E_OUTPUT'),str(e),dependency_stage=str(stage),stage_published_unaccepted=True,note='Dependency staging retained; inspect actual review existence and use a fresh review path. No business approval.')
  raise
 finally:
  # Reclaim only the exact private inode created by this call, never a
  # published stage or an externally substituted path. A cleanup fault
  # leaves an unaccepted machine-named private stage; no authority exists.
  if private is not None and private_id is not None and not published:
   try:
    st=os.stat(private.name,dir_fd=fd,follow_symlinks=False)
    if (st.st_dev,st.st_ino)==private_id and stat.S_ISDIR(st.st_mode) and shutil.rmtree.avoids_symlink_attacks:
     shutil.rmtree(private.name,dir_fd=fd)
   except OSError:pass
  os.close(fd)

@contextlib.contextmanager
def stage_start_guard(result,p,raw0,ident,doc,*,local_capture=None):
 inp=doc['inputs'];lib=Path(inp['library_dir']);lp=Path(inp['library_lock']);stage=lib.parent
 need(lib==stage/'libraries' and lp==stage/'library.lock.json' and stage.parent==p.parent and stage.name.startswith(owner_prefix(p)),'E_PIN','exact review-owned generated dependency paths required')
 _,ob,oi=old.capture_ident(stage/'origin.json');orig=L.parse(ob)
 need(orig.get('schema')==SCHEMA and orig.get('authority_granted')is False and orig.get('business_approval')is False and orig.get('runtime_execution')is False and ob==origin_bytes(orig),'E_PIN','exact unapproved origin sidecar required')
 validate_origin(stage,p,orig)
 with tempfile.TemporaryDirectory(prefix='bind-catalog-recheck-')as t:
  fresh,recheck=derive(result,Path(t),doc['options'],Path(inp['source_text']),Path(inp['rules_text']),local_capture=local_capture)
  # Fresh derive does not reuse any retained stage identity. Compare its
  # complete installed catalogue origin to the reviewed origin's non-stage
  # fields, then independently revalidate the exact retained physical stage.
  need(old.canon(fresh)==old.canon({k:v for k,v in orig.items()if k!='staging_identity'}) and old.capture_ident(stage/'origin.json')==(stage/'origin.json',ob,oi),'E_STALE','installed exact catalogue, source, independent rules or lock changed; plan again')
  def guard():
   validate_origin(stage,p,orig);recheck()
   need(old.capture_ident(stage/'origin.json')==(stage/'origin.json',ob,oi)and old.capture_ident(p)==(p,raw0,ident),'E_STALE','original review or origin changed before original init')
   for prefix in ('source_text','rules_text'):
    path,b,identity=old.capture_ident(Path(orig[prefix]))
    need(str(path)==orig[prefix]and sha(b)==orig[prefix+'_raw_sha256']and identity==orig[prefix+'_identity'],'E_STALE','reviewed source or independent rules changed before original init')
   _,b,identity=old.capture_ident(lp);need(sha(b)==inp['library_lock_raw_sha256']and identity==inp['library_lock_identity'],'E_STALE','reviewed lock changed before original init')
   members=inp['library_raw_files'];expected={x['coordinate']+'.json'for x in orig['packages']}
   need(isinstance(members,list)and len(members)==len(expected)and all(isinstance(x,dict)and set(x)=={'file','raw_sha256','identity'}and isinstance(x['file'],str)and x['file']in expected for x in members)and {x['file']for x in members}==expected,'E_PIN','exact reviewed staged member inventory required')
   for item in members:
    _,b,identity=old.capture_ident(lib/item['file'])
    need(sha(b)==item['raw_sha256']and identity==item['identity'],'E_STALE','reviewed library member changed before original init')
  yield guard

def run(a,result,q,Workspace=None,exact_config=None):
 root=Path(result['root']).resolve();need(not Path.cwd().is_relative_to(root),'E_SCOPE','ordinary project directory outside installation')
 if a.project_action=='plan':
  need(a.text_source is not None and a.rules_text is not None and a.review is not None and a.source is None and a.policy is None and a.library_lock is None and a.library_dir is None,'E_INPUT','explicit independent rules and new review; no mixed JSON or locked flags')
  dest=a.review.absolute()
  need(not dest.is_relative_to(root),'E_OUTPUT','review output is inside installation; choose path outside: '+str(dest))
  need(dest.parent.is_dir()and dest.parent.resolve()==dest.parent,'E_OUTPUT','review output parent missing or not exact ordinary directory: '+str(dest.parent))
  need(not os.path.lexists(dest),'E_OUTPUT','review output already exists; no overwrite: '+str(dest))
  options={'package':a.text_package or 'App.Local','version':a.text_version or '1','entry':a.text_entry or 'main'}
  def original_plan(lib,lp,origin,prepublish):
   b=copy.copy(a);b.library_dir=lib;b.library_lock=lp
   return old.run(b,result,q,Workspace=Workspace,exact_config=exact_config)
  def compare_original(x,origin):
   inp=x['inputs'];need(all(inp[k]==origin[k]for k in ('source_text','source_text_raw_sha256','source_text_identity','rules_text','rules_text_raw_sha256','rules_text_identity'))and inp['library_lock_raw_sha256']==origin['lock_raw_sha256'] and x['checked']['locked_provenance']['ordinary_input']['application_sha256']==origin['actual_selected_application_sha256'] and x['checked']['locked_provenance']['ordinary_input']['lock_sha256']==origin['lock_sha256'],'E_STALE','original review differs from generated catalogue input; review retained but not accepted')
  return stage_plan(result,dest,options,a.text_source,a.rules_text,original_plan,compare_original,q.fail)
 need(a.project_action=='start'and a.review is not None and a.accept_reviewed_rules and type(a.review_sha256)is str and re.fullmatch('[0-9a-f]{64}',a.review_sha256)and a.approved_spec_sha256 is None and not a.edit_graph and not a.edit_multi_entry and a.source is None and a.policy is None,'E_INPUT','explicit reviewed independent rule acceptance; no scope override')
 p,raw0,ident=old.capture_ident(a.review);need(sha(raw0)==a.review_sha256,'E_PIN','exact original reviewed token required');doc=L.parse(raw0)
 need(doc.get('schema')==old.SCHEMA and doc.get('approval_granted')is False and doc.get('business_accepted')is False and doc.get('workspace_created')is False and doc.get('cli_sha256')==result['entry_sha256'],'E_PIN','exact unaccepted original review and installed current CLI required')
 need(set(doc['options'])=={'package','version','entry'},'E_INPUT','exact ordinary text options required')
 with stage_start_guard(result,p,raw0,ident,doc) as guard:
  guard()
  class GuardedQ:
   # Delegate every original quickstart method unchanged. Intercept only
   # old.run's final init call, after its original preview/fresh derive/
   # exclusive generated policy write, immediately before actual original
   # process invocation. A refusal follows old.run's genuine unconfirmed
   # recovery path; no post-CAS invented failure or approval.
   def __getattr__(self,name):return getattr(q,name)
   def delegation(self,entry,*args):
    if args and args[0]=='init':
     try:guard()
     except (text.TextRefusal,OSError,ValueError,KeyError,TypeError)as e:
      return q.fail(getattr(e,'code','E_STALE'),str(e),original_init_not_invoked=True)
    return q.delegation(entry,*args)
  # User's original review path/token, full original Gate and recovery
  # remain unchanged. Provenance checked through init invocation, not an
  # atomic cross-file guarantee after that actual invocation.
  return old.run(a,result,GuardedQ(),Workspace=Workspace,exact_config=exact_config)
