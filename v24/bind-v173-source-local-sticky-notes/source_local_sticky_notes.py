"""Independent non-executing sticky notes for an explicit source-local graph.
Uses original CLI current-Pin queries; never opens the program Store or policy.
Sidecar note CAS is separate from program CAS. A note is authored at the exact
verified revision, not an assertion that no external graph edit followed it.
"""
import copy,fcntl,hashlib,json,os,pathlib,re,stat,uuid
MAX_EVENTS=256
MAX_TEXT=4096
MAX_RAW=2*1024*1024
FILE='annotations.json';LOCK='annotations.lock'
SCHEMA='bind-source-local-annotation-sidecar-v1'
PIN_KEYS={'store_id','revision','snapshot_sha256','source_sha256','source_schema'}
NOTE_PIN_KEYS={'store_id','revision','notes_sha256'}
class StickyNoteError(ValueError):
 def __init__(self,code,message):super().__init__(message);self.code=code
def need(ok,code,msg):
 if not ok:raise StickyNoteError(code,msg)
def j(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True,allow_nan=False).encode()
def sha(x):return hashlib.sha256(j(x)).hexdigest()
def hexsha(x):return type(x)is str and re.fullmatch('[0-9a-f]{64}',x)is not None
def ident(x):return type(x)is str and 0<len(x)<=512
def nid(x):return type(x)is str and re.fullmatch('[0-9a-f]{32}',x)is not None
def exact(x,k):return type(x)is dict and set(x)==set(k)
def textok(t):return type(t)is str and bool(t.strip())and len(t.encode('utf8'))<=MAX_TEXT and not any(ord(c)<32 and c not in '\n\t\r'for c in t)
def program(x,sid):return exact(x,PIN_KEYS)and x['store_id']==sid and type(x['revision'])is int and x['revision']>=1 and hexsha(x['snapshot_sha256'])and hexsha(x['source_sha256']) and type(x['source_schema'])in (str,int)
def np(x,sid):return exact(x,NOTE_PIN_KEYS)and x['store_id']==sid and type(x['revision'])is int and 0<=x['revision']<=MAX_EVENTS and hexsha(x['notes_sha256'])
def empty(sid):return {'store_id':sid,'revision':0,'notes_sha256':sha({'schema':SCHEMA,'store_id':sid,'empty':True})}
def parse(raw):
 def pairs(xs):
  d={}
  for k,v in xs:need(k not in d,'E_NOTE_INTEGRITY','duplicate sidecar field');d[k]=v
  return d
 return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x:need(False,'E_NOTE_INTEGRITY','nonfinite sidecar field'))
def shape_anchor(a,sid):
 if type(a)is not dict or a.get('kind')not in ('definition','port','node'):return False
 k=a['kind'];fields={'kind','definition_id','program','target_sha256'}|({'port_identity'}if k=='port'else {'node_id','node_kind'}if k=='node'else set())
 return exact(a,fields)and ident(a['definition_id'])and program(a['program'],sid)and hexsha(a['target_sha256'])and(k!='port'or ident(a['port_identity']))and(k!='node'or(ident(a['node_id'])and ident(a['node_kind'])))
def shape_note(n,sid):
 return exact(n,{'note_id','version','text','anchor','created_program','updated_program','deleted'})and nid(n['note_id'])and type(n['version'])is int and 1<=n['version']<=MAX_EVENTS and textok(n['text'])and shape_anchor(n['anchor'],sid)and program(n['created_program'],sid)and program(n['updated_program'],sid)and type(n['deleted'])is bool
def replay(doc,sid):
 need(exact(doc,{'schema','store_id','events'})and doc['schema']==SCHEMA and doc['store_id']==sid and type(doc['events'])is list and len(doc['events'])<=MAX_EVENTS,'E_NOTE_INTEGRITY','exact note sidecar identity and bound')
 prev=empty(sid);notes={};latest_program=0
 for e in doc['events']:
  need(exact(e,{'revision','parent_sha256','program','op','note'})and e['revision']==prev['revision']+1 and type(e['revision'])is int and e['parent_sha256']==prev['notes_sha256'] and program(e['program'],sid)and e['program']['revision']>=latest_program,'E_NOTE_INTEGRITY','annotation append chain differs')
  latest_program=e['program']['revision'];n=e['note'];need(shape_note(n,sid)and n['updated_program']==e['program'],'E_NOTE_INTEGRITY','invalid note event')
  old=notes.get(n['note_id']);op=e['op']
  if op=='create':need(old is None and n['version']==1 and not n['deleted'] and n['created_program']==n['anchor']['program']==e['program'],'E_NOTE_INTEGRITY','invalid creation')
  else:
   need(op in ('edit','delete','reanchor') and old is not None and not old['deleted']and n['version']==old['version']+1,'E_NOTE_INTEGRITY','invalid note transition')
   allowed={'version','updated_program'}|({'text'}if op=='edit'else {'deleted'}if op=='delete'else {'anchor'})
   need(all(n[k]==old[k]for k in n if k not in allowed),'E_NOTE_INTEGRITY','unrelated note metadata changed')
   if op=='edit':need(n['text']!=old['text'],'E_NOTE_INTEGRITY','unchanged edit')
   elif op=='delete':need(n['deleted'],'E_NOTE_INTEGRITY','explicit tombstone required')
   else:need(n['anchor']!=old['anchor'] and n['anchor']['program']==e['program'],'E_NOTE_INTEGRITY','exact reanchor required')
  notes[n['note_id']]=copy.deepcopy(n)
  prev={'store_id':sid,'revision':e['revision'],'notes_sha256':sha(e)}
 return prev,notes
def read_at(fd):
 try:f=os.open(FILE,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
 except FileNotFoundError:return None
 try:
  t=os.fstat(f);need(stat.S_ISREG(t.st_mode)and t.st_nlink==1 and 0<t.st_size<=MAX_RAW,'E_NOTE_INTEGRITY','bounded regular notes file required')
  chunks=[];size=0
  while True:
   b=os.read(f,65536)
   if not b:break
   size+=len(b);need(size<=MAX_RAW,'E_NOTE_INTEGRITY','notes file grew over limit');chunks.append(b)
  s=os.fstat(f);need((t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns)==(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)and size==t.st_size,'E_NOTE_INTEGRITY','notes changed during capture')
  return b''.join(chunks)
 finally:os.close(f)
def decode(raw,sid):
 if raw is None:return {'schema':SCHEMA,'store_id':sid,'events':[]}
 try:d=parse(raw)
 except (ValueError,UnicodeError)as e:raise StickyNoteError('E_NOTE_INTEGRITY','invalid sidecar JSON')from e
 need(j(d)+b'\n'==raw,'E_NOTE_INTEGRITY','exact canonical sidecar required')
 return d
class StickyNotes:
 def __init__(self,directory,session,allow):
  self.directory=pathlib.Path(directory).absolute();self.s=session;self.allow=allow
  p=session.loc.parent.resolve(strict=True);w=session.work.resolve(strict=True)
  need(self.directory.resolve(strict=True)==self.directory and self.directory.is_dir(),'E_NOTE_INPUT','explicit existing ordinary notes directory required')
  need(not self.directory.is_relative_to(p) and not p.is_relative_to(self.directory) and not self.directory.is_relative_to(w) and not w.is_relative_to(self.directory),'E_NOTE_INPUT','notes directory must be separate from program and one-session files')
  z=self.directory.stat();self.identity=(z.st_dev,z.st_ino);self.sid=session.pin['store_id']
 def fd(self):
  f=os.open(self.directory,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC);s=os.fstat(f)
  if (s.st_dev,s.st_ino)!=self.identity:os.close(f);raise StickyNoteError('E_NOTE_STALE','notes directory identity changed')
  return f
 def verify_dir(self,f):
  a=os.fstat(f);b=self.directory.stat();need(self.directory.resolve()==self.directory and (a.st_dev,a.st_ino)==(b.st_dev,b.st_ino)==self.identity,'E_NOTE_STALE','notes directory changed')
 def anchor(self,spec):
  need(type(spec)is dict and spec.get('kind')in ('definition','port','node') and ident(spec.get('definition_id')),'E_NOTE_ANCHOR','select actual stable definition/port/node')
  k=spec['kind'];f=spec['definition_id'];fields={'kind','definition_id'}|({'port_identity'}if k=='port'else {'node_id'}if k=='node'else set())
  need(exact(spec,fields),'E_NOTE_ANCHOR','exact stable anchor fields required')
  anchor={**spec,'program':self.s.pin.copy()}
  if k=='definition':
   d=self.s.query({'relation':'standard-definition','definition_id':f,'max_bytes':65536});anchor['target_sha256']=d['definition_sha256']
  elif k=='port':
   need(ident(spec['port_identity']),'E_NOTE_ANCHOR','actual PortID required')
   q=self.s.query({'relation':'standard-ports','definition_id':f,'max_bytes':65536})
   p=[x for x in q['ports']if x['port_identity']==spec['port_identity']]
   need(len(p)==1,'E_NOTE_TARGET_MISSING','current port not found')
   anchor['target_sha256']=sha(p[0])
  else:
   need(ident(spec['node_id']),'E_NOTE_ANCHOR','actual NodeID required')
   q=self.s.node(spec['node_id']);need(q['definition_id']==f,'E_NOTE_OWNER_CHANGED','node belongs to a different definition')
   anchor['target_sha256']=q['node_sha'];anchor['node_kind']=q['kind']
  need(shape_anchor(anchor,self.sid),'E_NOTE_INTEGRITY','actual stable anchor receipt differs')
  return anchor
 def spec(self,a):return {k:a[k]for k in a if k in ('kind','definition_id','port_identity','node_id')}
 def attachment(self,a):
  if self.s.pin['revision']<a['program']['revision']:return {'status':'not_yet_anchored','attached':False}
  try:b=self.anchor(self.spec(a))
  except Exception as e:
   code=getattr(e,'code',None)
   if code is None and hasattr(e,'result'):code=e.result.get('code')
   if code=='E_ID_RETIRED':return {'status':'retired','attached':False}
   if code in ('E_REFERENCE','E_NOT_FOUND','E_NOTE_TARGET_MISSING'):return {'status':'missing_or_unknown_current_target','attached':False}
   if code=='E_NOTE_OWNER_CHANGED':return {'status':'owner_changed_needs_review','attached':False}
   if code=='E_BUDGET':return {'status':'current_target_not_verified_budget','attached':False}
   raise
  same=b['target_sha256']==a['target_sha256']and b.get('node_kind')==a.get('node_kind')
  if a['program']==self.s.pin:need(same,'E_NOTE_INTEGRITY','same-revision anchor fingerprint differs')
  return {'status':('attached_exact'if a['program']==self.s.pin else 'attached_unchanged')if same else 'same_identity_changed_needs_review','attached':same,'current_target_sha256':b['target_sha256']}
 def list(self,body):
  need(type(body)is dict and set(body)<={'definition_id','offset','include_deleted'} and ident(body.get('definition_id')),'E_NOTE_INPUT','explicit definition note view required')
  f=body['definition_id'];off=body.get('offset',0);inc=body.get('include_deleted',False);need(type(off)is int and off>=0 and type(inc)is bool,'E_NOTE_INPUT','bounded offset and boolean required')
  self.s.call('check');fd=self.fd()
  try:doc=decode(read_at(fd),self.sid);self.verify_dir(fd)
  finally:os.close(fd)
  pin,notes=replay(doc,self.sid)
  selected=sorted((n for n in notes.values()if n['anchor']['definition_id']==f and (inc or not n['deleted'])),key=lambda n:n['note_id'])
  need(off<=len(selected),'E_NOTE_INPUT','note offset beyond result')
  rows=[{'note':n,'attachment':{'status':'deleted','attached':False}if n['deleted']else self.attachment(n['anchor'])}for n in selected[off:off+16]]
  self.s.call('check')
  return {'ok':True,'program':self.s.pin,'notes_pin':pin,'rows':rows,'total':len(selected),'next_offset':off+len(rows)if off+len(rows)<len(selected)else None,'scope':'independent note sidecar, not executable or approval'}
 def history(self,body):
  need(exact(body,{'note_id','offset'})and nid(body['note_id'])and type(body['offset'])is int and body['offset']>=0,'E_NOTE_INPUT','exact note history id/offset')
  self.s.call('check');fd=self.fd()
  try:doc=decode(read_at(fd),self.sid);self.verify_dir(fd)
  finally:os.close(fd)
  pin,_=replay(doc,self.sid);events=[e for e in doc['events']if e['note']['note_id']==body['note_id']]
  need(bool(events)and body['offset']<=len(events),'E_NOTE_INPUT','note history not found or bad offset')
  rows=events[body['offset']:body['offset']+16];self.s.call('check')
  return {'ok':True,'program':self.s.pin,'notes_pin':pin,'rows':rows,'total':len(events),'next_offset':body['offset']+len(rows)if body['offset']+len(rows)<len(events)else None}
 def mutate(self,body):
  need(self.allow,'E_NOTE_READONLY','note editing not explicitly enabled')
  need(exact(body,{'expected_notes_pin','request'})and np(body['expected_notes_pin'],self.sid),'E_NOTE_INPUT','exact prior NotePin required')
  req=body['request'];need(type(req)is dict and req.get('op')in ('create','edit','delete','reanchor'),'E_NOTE_INPUT','explicit note operation required')
  op=req['op'];fields={'op','anchor','text'}if op=='create'else {'op','note_id','expected_note_version'}|({'text'}if op=='edit'else {'anchor'}if op=='reanchor'else set())
  need(exact(req,fields),'E_NOTE_INPUT','unexpected note mutation fields')
  if op in ('create','edit'):need(textok(req['text']),'E_NOTE_INPUT','bounded nonempty UTF-8 note text required')
  if op!='create':need(nid(req['note_id'])and type(req['expected_note_version'])is int and req['expected_note_version']>=1,'E_NOTE_INPUT','exact prior note identity/version required')
  self.s.call('check')
  fd=self.fd();lock=None;tmp=None;published=False
  try:
   lock=os.open(LOCK,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=fd)
   st=os.fstat(lock);need(stat.S_ISREG(st.st_mode)and st.st_nlink==1,'E_NOTE_INTEGRITY','exact regular note lock')
   fcntl.flock(lock,fcntl.LOCK_EX)
   self.verify_dir(fd);before=read_at(fd);doc=decode(before,self.sid);pin,notes=replay(doc,self.sid)
   need(pin==body['expected_notes_pin'],'E_NOTE_STALE','note metadata head changed; reread')
   need(pin['revision']<MAX_EVENTS,'E_NOTE_LIMIT','note event bound reached')
   anchor=self.anchor(req['anchor'])if op in ('create','reanchor')else None
   now=self.s.pin.copy()
   if op=='create':
    i=uuid.uuid4().hex;need(i not in notes,'E_NOTE_INTEGRITY','note id collision')
    n={'note_id':i,'version':1,'text':req['text'],'anchor':anchor,'created_program':now,'updated_program':now,'deleted':False}
   else:
    n=copy.deepcopy(notes.get(req['note_id']));need(n is not None and not n['deleted'],'E_NOTE_INPUT','active note not found')
    need(n['version']==req['expected_note_version'],'E_NOTE_STALE','note version changed');n['version']+=1;n['updated_program']=now
    if op=='edit':need(n['text']!=req['text'],'E_NOTE_INPUT','note unchanged');n['text']=req['text']
    elif op=='delete':n['deleted']=True
    else:need(n['anchor']!=anchor,'E_NOTE_INPUT','anchor unchanged');n['anchor']=anchor
   e={'revision':pin['revision']+1,'parent_sha256':pin['notes_sha256'],'program':now,'op':op,'note':n}
   doc['events'].append(e);new_pin,_=replay(doc,self.sid);data=j(doc)+b'\n';need(len(data)<=MAX_RAW,'E_NOTE_LIMIT','sidecar byte bound')
   self.s.call('check');self.verify_dir(fd);st2=os.stat(LOCK,dir_fd=fd,follow_symlinks=False)
   need((st.st_dev,st.st_ino)==(st2.st_dev,st2.st_ino)and read_at(fd)==before,'E_NOTE_STALE','sidecar input changed before publication')
   tmp='annotations-'+uuid.uuid4().hex+'.tmp';f=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=fd)
   with os.fdopen(f,'wb')as handle:handle.write(data);handle.flush();os.fsync(handle.fileno())
   os.replace(tmp,FILE,src_dir_fd=fd,dst_dir_fd=fd);published=True;tmp=None;os.fsync(fd)
   need(read_at(fd)==data,'E_NOTE_INTEGRITY','published note bytes differ; inspect before retry')
  except Exception as e:
   if published:raise StickyNoteError('E_NOTE_UNCONFIRMED','note may already be published; do not retry; reread note metadata')from e
   raise
  finally:
   if tmp is not None:
    try:os.unlink(tmp,dir_fd=fd)
    except FileNotFoundError:pass
   if lock is not None:os.close(lock)
   os.close(fd)
  # External graph edits do not share this note lock. The note is authored
  # against the verified prior Pin even if an outside commit now wins.
  current=True
  try:self.s.call('check')
  except Exception:current=False
  return {'ok':True,'program':now,'notes_pin':new_pin,'previous_notes_pin':pin,'event':e,'publication':'independent_metadata_only','not_business_approval':True,'current_program_still_verified':current,'do_not_retry':not current}
