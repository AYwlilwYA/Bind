"""One explicitly retained ordinary data-only archive; no registry or authority."""
from pathlib import Path
import hashlib,os,stat,tempfile,re,json
SCHEMA='bind-portable-local-library-install-v1'
ARCHIVE='archive.bindpkg';DESCRIPTOR='install.receipt.json';PACKAGES='packages'
MAX=64*1024*1024;MAX_DESCRIPTOR=1024*1024
SHA=re.compile(r'[0-9a-f]{64}\Z')

def need(ok,message,code='E_PIN'):
 if not ok:
  e=ValueError(message);e.code=code;raise e
def digest(x):return hashlib.sha256(x).hexdigest()
def is_sha(x):return isinstance(x,str)and SHA.fullmatch(x)is not None
def bounded(path,limit):
 p=Path(path).absolute();need(p.resolve()==p,'regular non-symlink local install file required')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and 0<=a.st_size<=limit,'bounded regular local install file required','E_RESOURCE')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(limit+1)
  z=os.fstat(fd);need(len(b)==a.st_size and (a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_size,z.st_mtime_ns,z.st_ctime_ns),'local install file changed while reading','E_STALE')
  need(p.resolve()==p,'local install path changed','E_STALE')
  return b,oct(stat.S_IMODE(a.st_mode))
 finally:os.close(fd)
def decode(raw):
 def pairs(items):
  d={}
  for k,v in items:need(k not in d,'duplicate portable install field','E_INPUT');d[k]=v
  return d
 def bad(_):need(False,'nonfinite portable install field','E_INPUT')
 return json.loads(raw,object_pairs_hook=pairs,parse_constant=bad)
def app_rows(w,H,identity):
 need(isinstance(identity,dict)and set(identity)=={'application','lock','checked_build','licenses'},'exact install identity fields')
 a=identity['application'];l=identity['lock'];r=identity['checked_build'];lic=identity['licenses']
 need(isinstance(a,dict)and set(a)=={'id','version','entry','sha256'} and is_sha(a['sha256'])and isinstance(a['entry'],str)and 0<len(a['entry'])<=128,'exact installed application identity')
 L=w.resolver.L;ak=L.coord(a['id'],a['version']);locked=L.validate_lock(l)
 rows=[{'id':ak[0],'version':ak[1],'sha256':a['sha256']},*locked]
 names={};need(len(rows)<=257,'bounded install members')
 for x in rows:
  k=L.coord(x['id'],x['version']);name='@'.join(k)+'.json'
  need(name not in names and is_sha(x['sha256']),'duplicate or invalid installed coordinate');names[name]=x['sha256']
 need(isinstance(r,dict)and set(r)=={'application_sha256','checked_ir_sha256','core_sha256','derived_bundle_sha256','entry','independent_transport_verified','lock_sha256'}and r['application_sha256']==a['sha256']and r['lock_sha256']==H.sha(H.canonical(l))and r['independent_transport_verified']is True and all(is_sha(r[k])for k in ('checked_ir_sha256','core_sha256','derived_bundle_sha256')) and isinstance(r['entry'],str)and r['entry'].startswith('@'.join(ak)+'::'),'exact checked selected-entry identity')
 need(isinstance(lic,dict)and set(lic)=={n[:-5]for n in names}and all(isinstance(v,str)and 0<len(v)<=200 and v.strip()==v and v.isprintable()for v in lic.values()),'exact declared license metadata')
 return names
def receipt_identity(w,H,x,expected_sha):
 need(x.get('ok')is True and x.get('schema')=='bind-package-install-result-v1'and x.get('archive_sha256')==expected_sha and x.get('authority_granted')is False and x.get('runtime_execution')is False,'original exact local archive install receipt required')
 y={k:x[k]for k in ('application','lock','checked_build','licenses')};app_rows(w,H,y);return y

def member_records(w,H,folder,identity):
 names=app_rows(w,H,identity);need(folder.is_dir()and folder.resolve()==folder,'regular local package directory required')
 need({p.name for p in folder.iterdir()}==set(names),'installed package set differs','E_LIBRARY_LOCK')
 rows={};total=0
 for n,h in sorted(names.items()):
  b,mode=bounded(folder/n,MAX);total+=len(b);need(total<=MAX+257,'combined local package bytes exceed bound','E_RESOURCE')
  z=decode(b);k=w.resolver.L.package_coordinate(z)
  need('@'.join(k)+'.json'==n and H.sha(H.canonical(z))==h,'installed exact package canonical identity differs','E_LIBRARY_LOCK')
  rows[n]={'raw_sha256':digest(b),'canonical_sha256':h,'bytes':len(b),'mode':mode}
 return rows

def retain(a,w,H,root):
 dest=Path(a.directory).absolute()
 need(dest.name not in ('','.','..')and dest.parent.is_dir()and dest.parent.resolve()==dest.parent and not dest.resolve().is_relative_to(root)and not os.path.lexists(dest),'choose a new absent private local-install directory outside kit','E_OUTPUT')
 need(is_sha(a.archive_sha256),'explicit trusted archive raw SHA required','E_INPUT')
 raw,_=bounded(a.archive,MAX);need(digest(raw)==a.archive_sha256,'archive raw SHA differs from trusted pin','E_PIN')
 # Existing original installer is the only archive parser, validator and
 # independent selected build admission. Preserve a private raw snapshot.
 with tempfile.TemporaryDirectory(prefix='.bind-retained-install-',dir=dest.parent)as td:
  t=Path(td)/'install';t.mkdir();arc=t/ARCHIVE
  with arc.open('xb')as f:f.write(raw)
  actual=w.cli('package-install','--archive',arc,'--archive-sha256',a.archive_sha256,'--directory',t/PACKAGES)
  identity=receipt_identity(w,H,actual,a.archive_sha256)
  members=member_records(w,H,t/PACKAGES,identity)
  again,mode=bounded(arc,MAX);need(digest(again)==a.archive_sha256 and len(again)==len(raw),'archive changed before publication')
  descriptor={'schema':SCHEMA,'archive':{'sha256':a.archive_sha256,'bytes':len(raw),'mode':mode},'identity':identity,'members':members}
  H.write(t/DESCRIPTOR,descriptor);db,_=bounded(t/DESCRIPTOR,MAX_DESCRIPTOR);need(decode(db)==descriptor,'exact descriptor snapshot differs')
  H.publish_dir(t,dest)
 return {'ok':True,'schema':SCHEMA,'directory':str(dest),'descriptor_sha256':digest(db),'coordinate':identity['application']['id']+'@'+identity['application']['version'],'archive_sha256':a.archive_sha256,'exact_member_count':len(members),'authority_granted':False,'runtime_execution':False,'business_approval':False,'scope':'explicit portable retained data-only install, not registry or approval; later use still independently verifies original archive'}

def read_local(w,H,root,directory,trusted,stage,index):
 need(is_sha(trusted),'explicit trusted local descriptor SHA required','E_INPUT')
 p=Path(directory).absolute();need(p.is_dir()and p.resolve()==p and not p.is_relative_to(root),'explicit regular portable directory outside installed kit required','E_INPUT')
 need({f.name for f in p.iterdir()}=={ARCHIVE,DESCRIPTOR,PACKAGES},'exact portable install directory members required')
 dr,_=bounded(p/DESCRIPTOR,MAX_DESCRIPTOR);need(digest(dr)==trusted,'portable descriptor SHA differs from explicit trusted input')
 d=decode(dr);need(isinstance(d,dict)and set(d)=={'schema','archive','identity','members'}and d['schema']==SCHEMA,'exact portable local descriptor schema')
 ar=d['archive'];need(isinstance(ar,dict)and set(ar)=={'sha256','bytes','mode'}and is_sha(ar['sha256'])and type(ar['bytes'])is int and 0<=ar['bytes']<=MAX and isinstance(ar['mode'],str),'exact retained archive identity')
 actual_members=member_records(w,H,p/PACKAGES,d['identity']);need(actual_members==d['members'],'portable installed member raw identity differs','E_LIBRARY_LOCK')
 raw,mode=bounded(p/ARCHIVE,MAX);need(digest(raw)==ar['sha256']and len(raw)==ar['bytes']and mode==ar['mode'],'retained archive bytes or mode differs')
 need(digest(bounded(p/DESCRIPTOR,MAX_DESCRIPTOR)[0])==trusted and member_records(w,H,p/PACKAGES,d['identity'])==actual_members,'portable descriptor or member changed while reading','E_STALE')
 q=stage/(str(index)+'.bindpkg')
 with q.open('xb')as f:f.write(raw)
 return q,ar['sha256'],d['identity']

def flatten(a,w,H,root,stage):
 need(a.library_action in ('find','inspect','prepare')and not a.archive and not a.archive_sha256,'portable local installs are explicit alternatives to raw archive inputs','E_INPUT')
 need(len(a.local_install)==len(a.local_install_sha256)and 1<=len(a.local_install)<=32,'one trusted descriptor SHA per explicit portable local directory','E_INPUT')
 need(len({str(p.absolute())for p in a.local_install})==len(a.local_install),'duplicate portable local directory','E_INPUT')
 archives=[];hashes=[];expected={}
 for i,(p,h)in enumerate(zip(a.local_install,a.local_install_sha256)):
  q,raw,identity=read_local(w,H,root,p,h,stage,i);need(raw not in hashes,'duplicate retained archive identity','E_INPUT')
  archives.append(q);hashes.append(raw);expected[str(q)]=identity
 return archives,hashes,expected
