"""Fresh explicitly locked multi-file text draft. One ordinary source authority.
Only module placement is added; original parser/checker/formation/approval/init."""
import ast,contextlib,ctypes,errno,hashlib,importlib,io,json,os,re,secrets,shlex,shutil,stat,sys,tokenize
from pathlib import Path
SCHEMA='bind-cold-module-text-project-review-v1'
CATALOGUE_SCHEMA='bind-cold-module-text-catalogue-review-v1'
PREFIX='bind-cold-module-text-'
LIMIT=1024*1024; MAX_MODULES=32; CATALOGUE_PREFIX='.bind-catalog-review-'
PINS={'project_text_bootstrap':'12ff10582e045901f77ab816aa12f597761ca8746fb14a409b44561d45d52103','text_projection':'56715ea957217f40624fdba927c42cdca2b9e19fad4e0e6a2fe97a699cc84bd7','library_lock':'79dcd6a149814b855eb46c9e5e814bd1f61d165296469449f70014a28274459b','standard_direct_large':'2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08','standard_locked_import':'c19bc2ba0e3bb6c943b57aece4a1692dc287c3545c491e390d4c88f6453cb213'}
class Refusal(ValueError):
 def __init__(self,code,msg):super().__init__(msg);self.code=code
def need(ok,code,msg):
 if not ok:raise Refusal(code,msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def absolute(p):
 p=Path(p).absolute();need(p.is_absolute()and '..'not in p.parts,'E_INPUT','normalized absolute path required');return p
def anchor_dir(p):
 p=absolute(p);fd=os.open('/',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC);rows=[];cur=Path('/')
 def add():
  z=os.fstat(fd);need(stat.S_ISDIR(z.st_mode),'E_INPUT','regular anchored directory');rows.append([str(cur),z.st_dev,z.st_ino,z.st_mode,z.st_ctime_ns])
 try:
  add()
  for part in p.parts[1:]:
   n=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd);os.close(fd);fd=n;cur=cur/part;add()
  return fd,rows
 except BaseException:os.close(fd);raise
def directory(p):
 fd,rows=anchor_dir(p);os.close(fd);return [z[:4]for z in rows]
def fid(z):return [z.st_dev,z.st_ino,z.st_mode,z.st_size,z.st_mtime_ns,z.st_ctime_ns,z.st_nlink]
def _capture_dir_identity(p,z):
 need(stat.S_ISDIR(z.st_mode),'E_INPUT','regular anchored directory')
 return [str(p),z.st_dev,z.st_ino,z.st_mode,z.st_uid,z.st_gid]
@contextlib.contextmanager
def _capture_chain(p):
 # Hold every ancestor fd until capture/revalidation finishes. An inode cannot
 # be recycled under us merely because the corresponding directory name moved.
 p=absolute(p);fds=[];rows=[];cur=Path('/')
 try:
  fds.append(os.open('/',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC));rows.append(_capture_dir_identity(cur,os.fstat(fds[-1])))
  for part in p.parts[1:]:
   fds.append(os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fds[-1]));cur=cur/part;rows.append(_capture_dir_identity(cur,os.fstat(fds[-1])))
  yield fds,rows
 finally:
  for fd in reversed(fds):os.close(fd)
def _capture_chain_still_bound(fds,rows):
 for i,(fd,row)in enumerate(zip(fds,rows)):
  p=Path(row[0]);need(_capture_dir_identity(p,os.fstat(fd))==row,'E_STALE','held directory identity changed during anchored capture')
  if i:
   v=os.stat(p.name,dir_fd=fds[i-1],follow_symlinks=False)
   need(_capture_dir_identity(p,v)==row,'E_STALE','directory entry changed during anchored capture')
def capture(p,limit=LIMIT):
 p=absolute(p);need(p.name!=''and p!=Path('/'),'E_INPUT','regular file expected')
 with _capture_chain(p.parent)as (fds,rows):
  fd=fds[-1]
  h=os.open(p.name,os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK|os.O_NOFOLLOW,dir_fd=fd)
  with os.fdopen(h,'rb')as f:
   a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode)and 0<a.st_size<=limit,'E_INPUT','bounded nonempty regular source file')
   b=f.read(limit+1);z=os.fstat(f.fileno());v=os.stat(p.name,dir_fd=fd,follow_symlinks=False)
   need(len(b)==a.st_size and fid(a)==fid(z)==fid(v),'E_STALE','source changed during anchored capture')
   # Directory ctime changes on unrelated sibling creates/deletes. It is not
   # a name-specific identity. Re-open from the root without following any
   # link, keep both complete anchored chains alive, then verify their links
   # and the still-open regular file through BOTH last-parent descriptors.
   with _capture_chain(p.parent)as (other,rr):
    need(rows==rr,'E_STALE','directory identity changed during anchored capture')
    _capture_chain_still_bound(fds,rows);_capture_chain_still_bound(other,rr)
    ob=os.stat(p.name,dir_fd=fd,follow_symlinks=False);nb=os.stat(p.name,dir_fd=other[-1],follow_symlinks=False);end=os.fstat(f.fileno())
    need(fid(a)==fid(ob)==fid(nb)==fid(end),'E_STALE','source identity changed during anchored recapture')
 # Same existing persisted review schema. Owner/group checked within this
 # capture, path/device/inode/mode retained across commands as before; file
 # raw bytes and full original file identity including ctime remain mandatory.
 return p,b,{'path':str(p),'raw_sha256':sha(b),'file_identity':fid(a),'directory_chain':[z[:4]for z in rows]}
def reserved(p):
 # Same exact all-path-component predicate used by V143 source_local_text
 # and source_local_workspace for the generated catalogue owner's stage.
 return p is not None and any(n.startswith(CATALOGUE_PREFIX)for n in Path(p).absolute().parts)
def unowned_lock(paths):
 need(not any(reserved(paths.get(k))for k in ('library_lock','library_dir')),'E_PIN','reserved catalogue stage requires its exact original reviewed owner; multi-file explicit-lock route does not borrow it')
def sealed_dirs(root):
 # Trusted verified ordinary local kit, including root/subdirectory inode aliases.
 root=absolute(root);need(root.resolve(strict=True)==root,'E_SCOPE','exact non-symlink installed root')
 root_chain=directory(root);seen=set()
 def scan_error(e):raise e
 for current,dirs,_ in os.walk(root,topdown=True,followlinks=False,onerror=scan_error):
  p=Path(current);z=p.lstat();need(stat.S_ISDIR(z.st_mode)and not stat.S_ISLNK(z.st_mode),'E_SCOPE','regular sealed kit directory')
  key=(z.st_dev,z.st_ino);need(key not in seen,'E_SCOPE','ambiguous installed directory alias');seen.add(key);need(len(seen)<=100000,'E_RESOURCE','bounded installed directory identities')
  dirs[:]=[n for n in dirs if not (p/n).is_symlink()]
 need(directory(root)==root_chain,'E_STALE','installed root changed during read-only directory identity inventory')
 return root_chain,seen
class Output:
 """Hold exact regular absolute parent fd. Only exclusive same-dir publication."""
 def __init__(self,p,root,root_chain,forbidden):
  self.p=absolute(p);self.root=root;self.root_chain=root_chain;self.forbidden=forbidden
  need(self.p.resolve(strict=True)==self.p and not self.p.is_relative_to(root),'E_SCOPE','exact output parent outside sealed installation')
  self.fd,rows=anchor_dir(self.p);self.chain=[z[:4]for z in rows]
  try:self.check()
  except BaseException:os.close(self.fd);raise
 def __enter__(self):return self
 def __exit__(self,*a):os.close(self.fd)
 def check(self):
  z=os.fstat(self.fd)
  need(directory(self.root)==self.root_chain and self.p.resolve(strict=True)==self.p and directory(self.p)==self.chain and [str(self.p),z.st_dev,z.st_ino,z.st_mode]==self.chain[-1] and not self.p.is_relative_to(self.root)and not any((x[1],x[2])in self.forbidden for x in self.chain),'E_STALE','exact output parent moved, aliased sealed directory, or redirected')
 def absent(self,names):
  self.check()
  for n in names:
   need(type(n)is str and n not in ('','.','..')and '/' not in n,'E_OUTPUT','single regular output name')
   try:os.stat(n,dir_fd=self.fd,follow_symlinks=False)
   except FileNotFoundError:continue
   raise Refusal('E_OUTPUT','new output already exists: '+n)
 def save(self,n,value):
  self.absent([n]);raw=canon(value)+b'\n';stage='.bind-module-output-'+secrets.token_hex(16);published=False
  f=os.open(stage,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=self.fd);created=fid(os.fstat(f))[:3]
  try:
   with os.fdopen(f,'wb')as rule:
    rule.write(raw);rule.flush();os.fsync(rule.fileno());z=fid(os.fstat(rule.fileno()))
   self.absent([n]);need(fid(os.stat(stage,dir_fd=self.fd,follow_symlinks=False))==z,'E_STALE','exclusive staged output identity changed')
   libc=ctypes.CDLL(None,use_errno=True);rename=getattr(libc,'renameat2',None)
   if rename is None:raise OSError(errno.ENOSYS,'exclusive publication unavailable')
   rename.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];rename.restype=ctypes.c_int
   if rename(self.fd,os.fsencode(stage),self.fd,os.fsencode(n),1)!=0:
    err=ctypes.get_errno();raise OSError(err,os.strerror(err))
   published=True
   os.fsync(self.fd) # directory publication durability requested; error is explicitly unconfirmed
   # Rename changes ctime; prove same actual stage inode/mode/bytes and final
   # captured file identity while verifying the held parent is still exact.
   self.check();p,b,rec=capture(self.p/n,16*LIMIT)
   need(b==raw and rec['file_identity'][:4]==z[:4],'E_OUTPUT','published output raw or inode differs')
   return p,b,rec
  except BaseException as e:
   if published:
    problem=Refusal(getattr(e,'code','E_OUTPUT'),'exclusive publication occurred but final identity unconfirmed: '+str(e));problem.output_published_unconfirmed=True;raise problem from e
   raise
  finally:
   if not published:
    # Only own exclusive temp, never remove unknown replacement.
    try:
     a=os.stat(stage,dir_fd=self.fd,follow_symlinks=False)
     if fid(a)[:3]==created:os.unlink(stage,dir_fd=self.fd)
    except OSError:pass
@contextlib.contextmanager
def temporary(root,root_chain,forbidden,warnings):
 # No ambient TMPDIR placement into an installation. Child original commands
 # inherit env; require any explicit temp env path outside sealed directories.
 for key in ('TMPDIR','TEMP','TMP'):
  v=os.environ.get(key)
  if v:
   with Output(absolute(v),root,root_chain,forbidden):pass
 with Output(Path('/tmp'),root,root_chain,forbidden)as parent:
  name='.bind-multi-module-'+secrets.token_hex(16);parent.absent([name])
  os.mkdir(name,0o700,dir_fd=parent.fd)
  z=os.stat(name,dir_fd=parent.fd,follow_symlinks=False);key=(z.st_dev,z.st_ino,z.st_mode)
  try:
   with Output(parent.p/name,root,root_chain,forbidden)as stage:
    need(tuple(stage.chain[-1][1:])==key,'E_STALE','exact private staging directory identity');yield stage
  finally:
   # Only this adapter-owned exclusive scratch, never a redirected directory.
   try:
    zz=os.stat(name,dir_fd=parent.fd,follow_symlinks=False)
    if (zz.st_dev,zz.st_ino,zz.st_mode)==key and stat.S_ISDIR(zz.st_mode):shutil.rmtree(name,dir_fd=parent.fd)
    else:warnings.append({'directory':str(parent.p/name),'note':'scratch identity changed; retained, not deleted'})
   except FileNotFoundError:pass
   except Exception as e:warnings.append({'directory':str(parent.p/name),'note':'scratch cleanup incomplete; no authority status changed','error':str(e)})
def receipt_without_derived_labels(x):
 # Existing outer annotator must compute project start head from the actual
 # confirmed_accepted state, not stale inherited inner-init labels.
 return {k:v for k,v in x.items()if k not in ('head_program','selected_program','base_program','program_scope','pin_labels_status')}
def exact_pin(p,d):
 need(type(p)is dict and set(p)=={'store_id','revision','snapshot_sha256','source_schema','source_sha256'}and type(p['revision'])is int and p['revision']==1 and type(p['store_id'])is str and bool(p['store_id']) and p['source_schema']=='bind-standard-bundle-v0.1'and p['source_sha256']==d['source_sha256']and all(type(p[k])is str and re.fullmatch('[0-9a-f]{64}',p[k])for k in ('snapshot_sha256','source_sha256')),'E_PIN','actual exact new accepted ProgramPin')
 return p
def ascii_ast(b,old):
 t=old.parse(b)
 try:
  for z in tokenize.generate_tokens(io.StringIO(b.decode('utf-8')).readline):
   if z.type==tokenize.NAME:need(re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',z.string)is not None,'E_TEXT','exact ASCII identifier required (no NFKC name substitution)')
   need(z.type!=tokenize.ERRORTOKEN,'E_TEXT','unknown lexical token')
 except (tokenize.TokenError,UnicodeError,IndentationError)as e:raise Refusal('E_TEXT','invalid bounded UTF8 text: '+str(e))from e
 return t
def strarg(n):
 need(isinstance(n,ast.Constant)and type(n.value)is str,'E_TEXT','explicit literal module name and relative source path');return n.value
def clean_relative(s):
 need(type(s)is str and len(s)<=256 and '\\'not in s and s.endswith('.bind'),'E_TEXT','explicit relative .bind source file path')
 parts=s.split('/')
 need(1<=len(parts)<=8 and all(re.fullmatch(r'[A-Za-z0-9_.-]{1,128}',x)and x not in ('.','..') and not x.startswith('.')for x in parts),'E_TEXT','clean bounded relative component only')
 return Path(*parts)
TYPED_LOCAL_TYPES=frozenset(('i64','bool','text','unit'))
def read_modules(manifest,old):
 mp,b,mi=capture(manifest);tree=ascii_ast(b,old);need(1<=len(tree.body)<=MAX_MODULES,'E_SCOPE','explicit bounded module declarations')
 mods={};paths=set();ids={(mi['file_identity'][0],mi['file_identity'][1])};defs={};aliases=set();typed_aliases=set();payloads=[];records=[]
 for row in tree.body:
  need(isinstance(row,ast.Expr)and isinstance(row.value,ast.Call)and isinstance(row.value.func,ast.Name)and row.value.func.id=='module'and len(row.value.args)==2 and not row.value.keywords,'E_TEXT','module("name","relative.bind") declarations only; no mixed or executable top-level')
  name,rel=map(strarg,row.value.args);need(re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,63}',name)and not name.startswith('__')and name not in mods,'E_TEXT','unique explicit module placement name')
  rel=clean_relative(rel);p=mp.parent/rel;need(p not in paths,'E_TEXT','unique source path per module');paths.add(p)
  p,raw,r=capture(p);ident=tuple(r['file_identity'][:2]);need(ident not in ids,'E_INPUT','distinct regular file identity; no aliases or manifest as module');ids.add(ident)
  t=ascii_ast(raw,old);names=[];adapters=[];typed_locals=set()
  for n in t.body:
   if isinstance(n,ast.FunctionDef):
    f=old.word(n.name);need(f not in defs and f not in aliases,'E_TEXT','same-package unique function & alias names across modules');defs[f]=name;names.append(f)
    # Discover ownership only. The original parser alone admits or refuses
    # declarations, including exact spelling, first write, and nesting.
    for st in n.body:
     if isinstance(st,ast.AnnAssign)and isinstance(st.annotation,ast.Name)and st.annotation.id in TYPED_LOCAL_TYPES:typed_locals.add(st.annotation.id)
   elif isinstance(n,ast.Expr)and isinstance(n.value,ast.Call)and isinstance(n.value.func,ast.Name)and n.value.func.id=='use':
    x=n.value;need(len(x.args)in (2,3) and not x.keywords,'E_TEXT','exact use declaration with optional explicit closed type arguments');a=old.word(strarg(x.args[1]));need(a not in defs and a not in aliases,'E_TEXT','globally unique library alias');aliases.add(a)
    if len(x.args)==3:
     typed_aliases.add(a);adapters.append({'alias':a,'target':strarg(x.args[0]),'type_arguments':old.text.literal(x.args[2])})
   else:raise Refusal('E_TEXT','module file only existing def/use statements (no module nesting/import/exec)')
  need(names,'E_TEXT','each module contains an actual definition')
  mods[name]=names+[x['alias']for x in adapters];payloads.append(raw);records.append({'module':name,'relative_path':str(rel),'capture':r,'definitions':names,**({'generic_adapters':adapters}if adapters else {}),**({'typed_local_types':sorted(typed_locals)}if typed_locals else {})})
 merged=b'\n'.join(payloads)+b'\n'
 # Single existing private identity helper per scalar type. The first
 # manifest module with that top-level declaration owns it; every module
 # can reference its ordinary same-package global DefID. No new profile.
 owners={}
 for rec in records:
  for key in rec.get('typed_local_types',[]):owners.setdefault(key,rec['module'])
 helpers=old.sugar_helpers(set(owners))
 need(not set(helpers)&(set(defs)|aliases),'E_TEXT','authored function or alias collides with deterministic typed-local helper DefID')
 for key in sorted(owners):mods[owners[key]].append(old.SUGAR_HELPER_NAMES[key])
 need(len(merged)<=LIMIT and len(defs)+len(typed_aliases)+len(helpers)<=128,'E_RESOURCE','combined authored plus private adapter definition bound')
 # Existing parser remains sole expression/body/typing syntax reader.
 # Each file parsed independently before joining; no cross-file continuation.
 ascii_ast(merged,old)
 return mp,mi,records,mods,merged,ids,typed_aliases
def owned_draft(old,merged,options,lock,library_dir,mapping,files,typed_aliases):
 # The original parser remains the sole declaration/expression reader.
 keys={k for row in files for k in row.get('typed_local_types',[])}
 helpers=old.sugar_helpers(keys)
 app,params,_=old.source_draft(merged,options['package'],options['version'],options['entry'],lock,library_dir,allow_operator_helpers=bool(typed_aliases or keys))
 flat=app['modules']['main']['defs'];expected={f for fs in mapping.values()for f in fs}
 need(not set(flat)-expected,'E_SCOPE','multi-file implicit arithmetic syntax helpers remain unsupported; typed-local identities and explicit generic adapters only')
 need(set(flat)==expected,'E_DIFF','exact original parser and module membership differ')
 need(all(flat.get(k)==value for k,value in helpers.items()),'E_DIFF','exact original typed-local identity helper body differs')
 need(app['exports']==[options['entry']] and not (typed_aliases|set(helpers))&set(app['exports']),'E_DIFF','only authored root exported; generated helpers private to application package')
 # Only original graph definition placement changes; no call/body rewrite.
 app={**app,'modules':{m:{'defs':{f:flat[f]for f in fs}}for m,fs in mapping.items()}}
 return app,params
def installed(result,q):
 root=absolute(result['root']);entry=absolute(result['current_cli']);here=Path(__file__).absolute().parent
 need(entry.parent==here and not Path.cwd().is_relative_to(root),'E_SCOPE','ordinary installed CLI/new local project only')
 e,b,er=capture(entry,64*LIMIT);need(sha(b)==result['entry_sha256'],'E_PIN','actual selected CLI changed')
 flat=q.verified_pack_file(root,entry,'bind-flat-authority-next/src/flat_profile.py');sys.path.insert(0,str(flat.parent)) if str(flat.parent) not in sys.path else None
 deps={'cli':er};mods={}
 for n,pin in PINS.items():
  p=here/(n+'.py');need(q.verified_pack_file(root,entry,str(p.relative_to(root)))==p,'E_ENGINE','exact installed parser/checker component '+n)
  p,b,rec=capture(p,16*LIMIT);need(sha(b)==pin,'E_ENGINE','exact V143 parser/checker source '+n)
  m=importlib.import_module(n);need(Path(m.__file__).absolute()==p,'E_ENGINE','exact actual imported module '+n);mods[n]=m;deps[n]=rec
 # Self and outer dispatcher bound to exact installed manifest row.
 for p,n in [(Path(__file__).absolute(),'adapter'),(Path(q.__file__).absolute(),'dispatcher')]:
  need(p.parent==here and q.verified_pack_file(root,entry,str(p.relative_to(root)))==p,'E_ENGINE','exact installed multi-file component '+n)
  _,_,deps[n]=capture(p,16*LIMIT)
 _,_,deps['formal_manifest']=capture(here/'PACK-MANIFEST.json',64*LIMIT)
 return root,entry,mods,deps
def derive(paths,options,mods,stage,result=None,q=None):
 if set(paths)=={'manifest','rules_text'}:
  need(result is not None and q is not None,'E_ENGINE','actual current catalogue module authority required')
  p=Path(__file__).absolute().parent/'project_multifile_catalogue.py';root=Path(result['root']).resolve()
  need(p.resolve()==p and q.verified_pack_file(root,result['current_cli'],str(p.relative_to(root)))==p and sha(p.read_bytes())=='87ba80cd756d35d9643e2e39ca0fefde375f7353c80fcd6327c6c1ab234b0cf1','E_ENGINE','exact current catalogue module adapter differs')
  import project_multifile_catalogue
  need(Path(project_multifile_catalogue.__file__).resolve()==p,'E_ENGINE','exact catalogue module adapter import')
  return project_multifile_catalogue.derive(paths,options,mods,stage,result,q,sys.modules[__name__])
 old=mods['project_text_bootstrap'];L=mods['library_lock'];d=mods['standard_direct_large'];locked=mods['standard_locked_import']
 need(set(paths)=={'manifest','rules_text','library_lock','library_dir'}and set(options)=={'package','version','entry'},'E_INPUT','exact explicit multi-file locked inputs')
 unowned_lock(paths)
 L.coord(options['package'],options['version']);old.word(options['entry'])
 mp,mi,files,mapping,merged,ids,typed_aliases=read_modules(paths['manifest'],old)
 rp,rraw,ri=capture(paths['rules_text']);ascii_ast(rraw,old);lp,lraw,li=capture(paths['library_lock']);ld=absolute(paths['library_dir']);di=directory(ld)
 for row in (ri,li):
  k=tuple(row['file_identity'][:2]);need(k not in ids,'E_INPUT','rules/lock/source must be distinct regular files');ids.add(k)
 lock=L.parse(lraw);rows=L.validate_lock(lock);need(bool(rows),'E_LIBRARY_LOCK','explicit nonempty ordinary library lock required')
 lib=stage/'captured-libraries';lib.mkdir();library_bytes={};lr=[];total=len(lraw)
 for row in rows:
  n=row['id']+'@'+row['version']+'.json';remaining=8*LIMIT-total;need(remaining>0,'E_RESOURCE','incremental bounded exact library capture before staging');p,b,i=capture(ld/n,min(LIMIT,remaining));total+=len(b);need(total<=8*LIMIT,'E_RESOURCE','incremental library capture bound');k=tuple(i['file_identity'][:2])
  need(k not in ids,'E_INPUT','distinct source/rules/library file identities');ids.add(k)
  obj=L.parse(b);need(L.package_coordinate(obj)==(row['id'],row['version'])and L.digest(obj)==row['sha256'],'E_LIBRARY_LOCK','exact locked library content differs')
  library_bytes[n]=b;lr.append({'file':n,'capture':i});(lib/n).open('xb').write(b)
 need(total<=8*LIMIT and directory(ld)==di,'E_RESOURCE','bounded exact library capture')
 app,params=owned_draft(old,merged,options,lock,lib,mapping,files,typed_aliases)
 root=options['package']+'@'+options['version']+'::'+options['entry'];rules=old.rules_draft(rraw,root,params)
 src,proof=locked.formation(app,options['entry'],lock,lib,d)
 wire,_,_=d.wire_from_direct(src);orig,definitions=d.up.views(wire)
 for name,fs in mapping.items():
  for f in fs:
   k=options['package']+'@'+options['version']+'::'+f
   need(k in definitions and orig[k]['module']==name and orig[k]['definition']==f,'E_DIFF','exact actual package global DefID/module placement differs')
 inputs={'manifest':mi,'module_files':files,'rules_text':ri,'library_lock':li,'library_dir':str(ld),'library_directory_chain':di,'library_raw_files':lr}
 value={'inputs':inputs,'options':options,'source':src,'app':app,'lock':lock,'library_dir':ld,'library_bytes':library_bytes,'proof':proof,'rules':rules,'entry':root,'source_sha256':sha(canon(src)),'policy_sha256':sha(canon(rules)),'module_mapping':mapping}
 verify_inputs(value)
 return value
def verify_inputs(d):
 if 'catalogue_guard'in d:return d['catalogue_guard']()
 x=d['inputs']
 for row in [x['manifest'],x['rules_text'],x['library_lock'],*[r['capture']for r in x['module_files']],*[r['capture']for r in x['library_raw_files']]]:
  need(capture(row['path'])[2]==row,'E_STALE','exact reviewed file bytes/path identity changed: '+row['path'])
 need(directory(x['library_dir'])==x['library_directory_chain'],'E_STALE','exact library directory changed')
def summary(d,entry,checked,deps,old,outputs):
 r=old.summary(d,entry,checked);return {**r,'schema':CATALOGUE_SCHEMA if 'catalogue_guard'in d else SCHEMA,'adapter_and_cli_inputs':deps,'output_binding':outputs,'module_mapping':d['module_mapping'],'application_sha256':sha(canon(d['app'])),'scope':('multi-file cold installed-catalogue review; exact original lock re-derived on start, no authority or approval; explicit independent rules required' if 'catalogue_guard'in d else 'multi-file cold locked ordinary text review only; no authority or approval; explicit exact independent rules required')}
def review_paths(r):
 x=r['inputs']
 if r.get('schema')==CATALOGUE_SCHEMA:
  need(set(x)=={'manifest','module_files','rules_text','catalogue_origin'} and type(x['catalogue_origin'])is dict and x['catalogue_origin'].get('schema')=='bind-module-catalogue-origin-v1','E_PIN','exact reviewed catalogue module input shape')
  return {'manifest':Path(x['manifest']['path']),'rules_text':Path(x['rules_text']['path'])}
 need(r.get('schema')==SCHEMA,'E_PIN','exact ordinary reviewed module schema')
 return {'manifest':Path(x['manifest']['path']),'rules_text':Path(x['rules_text']['path']),'library_lock':Path(x['library_lock']['path']),'library_dir':Path(x['library_dir'])}
def run(a,result,q,Workspace=None,exact_config=None):
 root,entry,mods,deps=installed(result,q)
 need(a.review is not None,'E_INPUT','explicit review path required')
 cwd=Path.cwd();dest=absolute(a.review)
 need(not reserved(cwd)and not reserved(dest),'E_PIN','reserved catalogue owner paths cannot be multi-file output cwd or review destination')
 root_chain,forbidden=sealed_dirs(root)
 # Reject both symlink parent and actual root directory aliases before any writes.
 with Output(cwd,root,root_chain,forbidden)as project, Output(dest.parent,root,root_chain,forbidden)as review:
  outputs={'project_directory':str(cwd),'project_directory_chain':project.chain,'review_path':str(dest),'review_parent_chain':review.chain}
  warnings=[];r,rc=run_anchored(a,result,q,root,entry,mods,deps,project,review,outputs,root_chain,forbidden,warnings,Workspace,exact_config)
  if warnings:r={**r,'temporary_cleanup_warnings':warnings}
  return r,rc
def run_anchored(a,result,q,root,entry,mods,deps,project,review,outputs,root_chain,forbidden,warnings,Workspace=None,exact_config=None):
 old=mods['project_text_bootstrap'];L=mods['library_lock']
 def output_guard():
  project.check();review.check();need(Path.cwd()==project.p and directory(Path.cwd())==project.chain,'E_STALE','exact bound output cwd changed')
  need(not reserved(Path.cwd())and not reserved(Path(outputs['review_path'])),'E_PIN','reserved catalogue owner paths cannot be multi-file outputs')
 def verify_deps():
  _,e,m,d=installed(result,q);need(e==entry and d==deps and all(m[k]is mods[k]for k in mods),'E_STALE','exact CLI/adapter/parser identity changed')
 cwd=project.p
 if a.project_action=='plan':
  need(a.text_source is not None and a.rules_text is not None and a.review is not None and (a.library_lock is None)==(a.library_dir is None) and a.source is None and a.policy is None,'E_INPUT','multi-file text requires independent rules, new review and either both explicit lock/directory or neither for installed catalogue; no mixed JSON')
  dest=absolute(a.review);output_guard();need(dest.parent!=project.p or dest.name not in ('workspace.json','program.sqlite','program.sqlite-wal','program.sqlite-shm','program.sqlite-journal','pin.json','policy.json'),'E_OUTPUT','review cannot occupy reserved project authority output');review.absent([dest.name])
  paths={'manifest':a.text_source,'rules_text':a.rules_text}
  if a.library_lock is not None:paths.update(library_lock=a.library_lock,library_dir=a.library_dir)
  unowned_lock(paths)
  options={'package':a.text_package or 'App.Local','version':a.text_version or '1','entry':a.text_entry or 'main'}
  with temporary(root,root_chain,forbidden,warnings)as scratch:
   parent=scratch.p;scratch.check();stage=parent/'derive';stage.mkdir();d=derive(paths,options,mods,stage,result,q)
   preview=parent/'preflight';preview.mkdir();checked=old.preview(d,q,entry,preview)
   scratch.check();verify_inputs(d);verify_deps();r=summary(d,entry,checked,deps,old,outputs)
   need(len(canon(r))+1<=LIMIT,'E_RESOURCE','bounded review receipt for original CLI dispatch')
   output_guard();scratch.check()
   try:_,rr,identity=review.save(dest.name,r);need(L.parse(rr)==r,'E_OUTPUT','exact created review differs')
   except (Refusal,OSError,ValueError)as e:return q.fail(getattr(e,'code','E_OUTPUT'),str(e),review_file=str(dest)if getattr(e,'output_published_unconfirmed',False)else None,review_publication_unconfirmed=bool(getattr(e,'output_published_unconfirmed',False)),workspace_created=False,approval_granted=False)
  token=sha(rr);cmd=' '.join(shlex.quote(x) for x in [str(entry),'project','start','--review',str(dest),'--accept-reviewed-rules','--review-sha256',token])
  return {**r,'ok':True,'review_file':str(dest),'review_sha256':token,'start_command':cmd,'next':'Read complete independent rules and module list; explicitly accept the exact review token. No authority created.'},0
 need(a.project_action=='start'and a.review is not None and a.accept_reviewed_rules and type(a.review_sha256)is str and re.fullmatch('[0-9a-f]{64}',a.review_sha256)and a.approved_spec_sha256 is None and not a.edit_graph and not a.edit_multi_entry and a.source is None and a.policy is None,'E_INPUT','explicit reviewed-rule acceptance only; no mixed source/scope flags')
 rp,rr,rrid=capture(a.review);need(sha(rr)==a.review_sha256,'E_PIN','exact reviewed receipt/token required')
 r=L.parse(rr);need(type(r)is dict and r.get('schema')in (SCHEMA,CATALOGUE_SCHEMA) and r.get('approval_granted')is False and r.get('business_accepted')is False and r.get('workspace_created')is False and r.get('cli_sha256')==sha(Path(entry).read_bytes()) and r.get('adapter_and_cli_inputs')==deps and r.get('output_binding')==outputs,'E_PIN','exact current reviewed module receipt/CLI/adapter required')
 paths=review_paths(r);unowned_lock(paths);output_guard();workspace=cwd/'workspace.json';db=cwd/'program.sqlite';pin=cwd/'pin.json';policy=cwd/'policy.json'
 project.absent(['workspace.json','program.sqlite','program.sqlite-wal','program.sqlite-shm','program.sqlite-journal','pin.json','policy.json'])
 def same_review():output_guard();need(capture(rp)[2]==rrid,'E_STALE','exact review file identity changed');unowned_lock(paths)
 with temporary(root,root_chain,forbidden,warnings)as scratch:
  parent=scratch.p;scratch.check();stage=parent/'derive';stage.mkdir();d=derive(paths,r['options'],mods,stage,result,q)
  preview=parent/'preflight';preview.mkdir();checked=old.preview(d,q,entry,preview)
  need(canon(summary(d,entry,checked,deps,old,outputs))==canon(r),'E_STALE','source, module placement, independent policy, lock or exact preflight changed')
  verify_inputs(d);same_review();verify_deps()
  # Re-derive from current original captures once more before original init;
  # original preview's private exact package/lock/library bytes are unchanged.
  freshdir=parent/'fresh';freshdir.mkdir();fresh=derive(paths,r['options'],mods,freshdir,result,q)
  need(fresh['inputs']==d['inputs']and fresh['source_sha256']==d['source_sha256']and fresh['policy_sha256']==d['policy_sha256']and canon(fresh['proof'])==canon(d['proof']),'E_STALE','exact final draft re-derivation changed')
  scratch.check();verify_inputs(d);same_review();verify_deps()
  project.absent(['workspace.json','program.sqlite','program.sqlite-wal','program.sqlite-shm','program.sqlite-journal','pin.json','policy.json'])
  try:_,_,policy_capture=project.save('policy.json',d['rules'])
  except (Refusal,OSError,ValueError)as e:return q.fail(getattr(e,'code','E_OUTPUT'),str(e),original_init_invoked=False,accepted_program=None,acceptance_state='not_invoked',generated_policy_file=str(policy)if getattr(e,'output_published_unconfirmed',False)else None,policy_publication_unconfirmed=bool(getattr(e,'output_published_unconfirmed',False)))
  # Generated policy is not a Store; explicitly preserve/report partial output.
  try:
   need(capture(policy)[2]==policy_capture and q.policy_read(policy)[1]==d['policy_sha256'],'E_PIN','exact generated independent policy')
   verify_inputs(d);same_review();verify_deps()
   need(capture(preview/'package.json',8*LIMIT)[1]==canon(d['app'])and capture(preview/'lock.json')[1]==canon(d['lock'])and all(capture(preview/'libraries'/n)[1]==b for n,b in d['library_bytes'].items()),'E_STALE','exact original preview package/lock/dependency inputs changed')
   scratch.check();output_guard();project.absent(['workspace.json','program.sqlite','program.sqlite-wal','program.sqlite-shm','program.sqlite-journal','pin.json']);need(capture(policy)[2]==policy_capture,'E_STALE','exact generated policy changed before original init')
  except (Refusal,old.text.TextRefusal,OSError,ValueError,KeyError,TypeError)as e:
   return q.fail(getattr(e,'code','E_OUTPUT'),str(e),generated_policy_file=str(policy),original_init_invoked=False,accepted_program=None,acceptance_state='not_invoked',pin_file_written=False,note='No init invoked by this adapter; generated policy retained. Inspect the output before using a separate empty project.')
  # Any lost/failed receipt after the original init call is explicitly unconfirmed
  # unless the original read-only Store reader re-authenticates this exact accepted source,
  # independent policy/Gate, checked IR and locked formation.
  def recovered():
   try:output_guard()
   except Exception:return None
   p=old.recover(q,Workspace,exact_config,workspace,db,d,checked)
   if p is None:return None
   w=None
   try:
    c=exact_config(workspace);w=Workspace(c,write=False);z=w.read(p)
    output_guard();need(w.head_pin()==p and canon(z['relation_report']['library_lock_provenance'])==canon(d['proof']),'E_PIN','exact accepted current locked proof')
    return exact_pin(p,d)
   except Exception:return None
   finally:
    if w is not None:w.close()
  x={};rc=1;invoked=False
  try:
   scratch.check();output_guard();project.absent(['workspace.json','program.sqlite','program.sqlite-wal','program.sqlite-shm','program.sqlite-journal','pin.json']);need(capture(policy)[2]==policy_capture,'E_STALE','exact policy/cwd immediately before original init')
   invoked=True
   reply,rc=q.delegation(entry,'init','--standard','bind-0.1','--workspace',workspace,'--database',db,'--policy',policy,'--approved-spec-sha256',d['policy_sha256'],'--package',preview/'package.json','--package-entry',d['options']['entry'],'--library-lock',preview/'lock.json','--library-dir',preview/'libraries')
   need(type(reply)is dict,'E_ENGINE','original init receipt is not an object');x=reply
   if rc or x.get('ok')is not True:
    helper=Path(entry).parent/'ordinary_initial_stage.py'
    need(helper.is_file()and helper.resolve()==helper and sha(helper.read_bytes())=='29dd32575aeec559c081836cea4589bb912c0852b60b40571aeaf1e800191079','E_ENGINE','exact ordinary initial stage adapter')
    import ordinary_initial_stage as initial_stage
    need(Path(initial_stage.__file__).resolve()==helper,'E_ENGINE','exact dispatched ordinary stage adapter')
    if initial_stage.is_rejected_clean(x):
     output_guard()
     owned=(tuple(policy_capture['directory_chain'][-1][1:3]),tuple(policy_capture['file_identity'][:6]),policy_capture['raw_sha256'])
     removed=initial_stage.remove_owned_policy(policy,owned,workspace,db,pin)
     return {**receipt_without_derived_labels(x),'ok':False,'generated_policy_file':None if removed else str(policy),'generated_policy_removed':removed,'pin_file_written':False,'note':'Original Gate rejected; exact owned policy removed only if safe. New review required before retry.' if removed else 'Original Gate rejected; generated policy retained. Inspect; never overwrite.'},rc or 1
    accepted=recovered()
    return {**receipt_without_derived_labels(x),'ok':False,'acceptance_state':'confirmed_accepted'if accepted else x.get('acceptance_state','unconfirmed'),'accepted_program':accepted,'generated_policy_file':str(policy),'pin_file_written':False,'note':'Original init refused or no completed result. Inspect exact authority; never retry/overwrite.'},rc or 1
   verify_deps();verify_inputs(d);same_review();need(capture(policy)[2]==policy_capture,'E_STALE','generated policy identity changed after init')
   need(x['program']['source_sha256']==d['source_sha256']and x['gate']['spec_sha']==d['policy_sha256']and x['gate']['status']=='tested'and x['gate']['checked']['checked_ir_sha256']==checked['checked_ir_sha256']and canon(x.get('library_lock_provenance'))==canon(d['proof']),'E_ENGINE','original full Gate/formation receipt differs')
   exact_pin(x['program'],d);output_guard();project.save('pin.json',x['program'])
  except (Refusal,old.text.TextRefusal,OSError,ValueError,KeyError,TypeError)as e:
   accepted=recovered()if invoked else None
   return {**receipt_without_derived_labels(x),'ok':False,'original_init_invoked':invoked,'code':getattr(e,'code','E_OUTPUT'),'error':str(e),'acceptance_state':'confirmed_accepted'if accepted else('unconfirmed'if invoked else'not_invoked'),'accepted_program':accepted,'generated_policy_file':str(policy),'pin_file_written':None if getattr(e,'output_published_unconfirmed',False)else False,'pin_publication_unconfirmed':bool(getattr(e,'output_published_unconfirmed',False)),'note':'Inspect exact existing authority; never retry/overwrite. Recover accepted Pin to a new file if confirmed.'},rc or 1
 return {**x,'local_pin_file':str(pin),'local_workspace':str(workspace),'generated_policy_file':str(policy),'review_file':str(rp),'editor_scope':checked['mode'],'text_is_historical_draft':True,'module_mapping':d['module_mapping'],'note':'Original Gate accepted one canonical graph. Use accepted graph/text views for edits; initial files are historical drafts only.'},0
