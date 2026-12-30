"""Explicit compact text result projection; no graph authority or execution.
The full bytes are the original public receipt, never a second source. Optional
archive failure must not replace the original accepted/uncertain outcome.
"""
from pathlib import Path
import hashlib,json,os,re,stat
import cli_receipt_help as labels
SCHEMA='bind-text-edit-compact-receipt-v1'
MAX_BYTES=16*1024
PIN_KEYS=('program','new_program','base_program','selected_program','head_program')
HEX=re.compile(r'[0-9a-f]{64}\Z')
def digest(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')
def same(x,y):return canonical(x)==canonical(y)
def issha(s):return type(s)is str and HEX.fullmatch(s)is not None
def size(x):return len(canonical(x))+1
def shape(x):return x if type(x)is dict else {}
def source_local(a):
 return getattr(a,'command',None)=='project' and getattr(a,'project_action',None)=='source-local' and getattr(a,'source_local_action',None)=='text' and getattr(a,'local_text_action',None) in ('preview','commit')

def local_output_guard(a,dst,need):
 # Explicit output path only. No authority reads except the bounded exact
 # reviewed text request to identify its already-declared future output.
 loc=Path(a.locator).absolute();parent=loc.parent
 need(dst not in {parent/n for n in ('program.sqlite','program.sqlite-wal','program.sqlite-shm','program.sqlite-journal','policy.json','locator.json','pin.json','initial-recovery.json')} and not (dst.parent==parent and (dst.name.startswith('commit-recovery-r') or dst.name.startswith('init-recovery-'))),'E_OUTPUT','full receipt must not overlap original project or reserved recovery paths; original edit not requested')
 for k in ('locator','local_pin','review','text_file','next_pin'):
  other=getattr(a,k,None)
  if other is not None:need(Path(other).absolute().resolve()!=dst,'E_OUTPUT','full receipt must not overlap '+k+'; original edit not requested')
 if a.local_text_action=='commit':
  review=Path(a.review).absolute();need(review.resolve()==review,'E_OUTPUT','exact reviewed file required to reserve distinct full receipt; original edit not requested')
  fd=os.open(review,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
  with os.fdopen(fd,'rb') as f:
   s=os.fstat(f.fileno());need(stat.S_ISREG(s.st_mode) and s.st_size<=4*1024*1024,'E_OUTPUT','bounded review required for full receipt preflight; original edit not requested')
   raw=f.read(4*1024*1024+1);t=os.fstat(f.fileno())
  identity=lambda q:(q.st_dev,q.st_ino,q.st_mode,q.st_size,q.st_mtime_ns,q.st_ctime_ns)
  need(len(raw)<=4*1024*1024 and identity(s)==identity(t)==identity(review.lstat()) and digest(raw)==a.review_sha256,'E_PIN','exact reviewed token required for distinct full receipt; original edit not requested')
  try:r=json.loads(raw.decode('utf8'))
  except (ValueError,UnicodeError):need(False,'E_OUTPUT','valid reviewed file required for full receipt preflight; original edit not requested')
  need(type(r)is dict and r.get('schema')=='bind-local-source-text-edit-review-v1' and all(type(r.get(k))is str for k in ('next_pin','text_file')),'E_OUTPUT','exact reviewed text output paths required; original edit not requested')
  for k in ('next_pin','text_file'):
   need(Path(r[k]).absolute().resolve()!=dst,'E_OUTPUT','full receipt must not overlap reviewed '+k+'; original edit not requested')

def destination(a,root,need):
 p=getattr(a,'full_receipt',None)
 if p is None:return None
 dst=Path(p).absolute();parent=dst.parent
 try:os.fspath(p).encode('utf-8');os.fspath(dst).encode('utf-8')
 except UnicodeError:need(False,'E_OUTPUT','full receipt path must be valid UTF-8; original edit not requested')
 need(parent.is_dir()and parent.resolve()==parent and dst.resolve()==dst and not os.path.lexists(dst)and not dst.is_relative_to(Path(root).resolve()),'E_OUTPUT','new absent full receipt file outside installed kit; original edit not requested')
 for key in ('workspace','pin','text_file','paste_template','request_output','next_pin'):
  other=getattr(a,key,None)
  if other is not None:need(Path(other).absolute().resolve()!=dst,'E_OUTPUT','full receipt must not overlap '+key+'; original edit not requested')
 if source_local(a):local_output_guard(a,dst,need)
 s=parent.stat();need(stat.S_ISDIR(s.st_mode),'E_OUTPUT','existing exact full receipt output directory required')
 return dst,(s.st_dev,s.st_ino,s.st_mode)
def guard_destination(dest):
 p,identity=dest;s=p.parent.stat()
 if p.parent.resolve()!=p.parent or (s.st_dev,s.st_ino,s.st_mode)!=identity or p.resolve()!=p or os.path.lexists(p):raise ValueError('full receipt output path occupied or changed')
def save_archive(dest,raw,publish_files):
 if dest is None:return {'full_receipt_requested':False,'full_receipt_saved':False}
 p,identity=dest
 out={'full_receipt_requested':True,'full_receipt_saved':False,'requested_full_receipt_file':str(p)}
 try:
  guard_destination(dest);publish_files([(p,raw)])
  fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
  with os.fdopen(fd,'rb')as f:
   a=os.fstat(f.fileno());actual=f.read(len(raw)+1);b=os.fstat(f.fileno())
  s=p.parent.stat();identity_file=lambda q:(q.st_dev,q.st_ino,q.st_mode,q.st_size,q.st_mtime_ns,q.st_ctime_ns)
  if actual!=raw or not stat.S_ISREG(a.st_mode) or identity_file(a)!=identity_file(b) or identity_file(a)!=identity_file(p.lstat()) or p.parent.resolve()!=p.parent or (s.st_dev,s.st_ino,s.st_mode)!=identity:raise ValueError('full receipt publication could not be confirmed exactly')
 except Exception as e:
  # If a late I/O/readback exception occurs, a file may or may not exist.
  # Do not infer rollback, delete anything, or alter original (ok,rc,head).
  out['full_receipt_error']=str(e)
  out['full_receipt_recovery']='Optional receipt save not confirmed; original edit outcome above is unchanged. Do not retry an accepted commit.'
  return out
 out['full_receipt_saved']=True;out['full_receipt_file']=str(p);return out

def encoded_info(v):
 try:b=canonical(v);return {'sha256':digest(b),'canonical_bytes':len(b)}
 except UnicodeError:
  b=json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
  return {'sha256':digest(b),'escaped_json_bytes':len(b),'encoding':'ascii_escaped_json'}
def small_pin(x):
 try:return labels.accepted_pin(x) and size(x)<=1024
 except (TypeError,ValueError,UnicodeError):return False

class Budget:
 """All measurements are serialized canonical JSON, including escapes.
 Retain mandatory receipts first. Reserve room for explicit omissions.
 Never truncate an identifier or silently substitute another accepted Pin.
 """
 RESERVE=6144
 def __init__(self,raw,ok):
  self.out={'schema':SCHEMA,'ok':ok,'full_receipt_raw_sha256':digest(raw),'full_receipt_bytes':len(raw),'compact_limit_bytes':MAX_BYTES};self.omitted={}
 def omit(self,key,value):
  self.omitted[key]=encoded_info(value)
 def can_add(self,key,value,limit=None):
  try:return (limit is None or size(value)<=limit) and size({**self.out,key:value})<=MAX_BYTES-self.RESERVE
  except UnicodeError:return False
 def add(self,key,value,limit=None):
  # Candidate inputs are trusted serializable original public receipt fields.
  if not self.can_add(key,value,limit):self.omit(key,value);return False
  self.out[key]=value;return True
 def finish(self):
  # The bounded field-name set and fixed-size omissions ledger fit the
  # reserved bytes in ordinary results. An unexpected numerous omission set
  # gets an aggregate digest/count and prioritized exact omitted identities.
  out=dict(self.out)
  if self.omitted:
   info={'count':len(self.omitted),'details_sha256':digest(canonical(self.omitted))}
   if size({**out,'omissions':{**info,'fields':self.omitted}})<=MAX_BYTES:
    out['omissions']={**info,'fields':self.omitted}
   else:
    exact={}
    for k in self.omitted:
     candidate={**exact,k:self.omitted[k]}
     if size({**out,'omissions':{**info,'partial_field_details':candidate}})<=MAX_BYTES:exact=candidate
    out['omissions']={**info,'partial_field_details':exact}
  # Invariant by construction: core payload <= MAX_BYTES-RESERVE; every
  # omission addition is measured as the whole final encoded response.
  return out

def project(full,raw,archive,rendering_unavailable=False,local=False):
 r=shape(full);b=Budget(raw,r.get('ok')is True)
 if rendering_unavailable:
  b.out['original_result_raw_sha256']=b.out.pop('full_receipt_raw_sha256');b.out['original_result_bytes']=b.out.pop('full_receipt_bytes')
  b.add('compact_projection_status','original_public_receipt_rendering_unavailable')
 # File success/failure markers before variable path/message strings.
 for k in ('full_receipt_requested','full_receipt_saved','full_receipt_preflight_refused'):
  if k in archive:b.add(k,archive[k])
 # Original acceptance / selected Pins and exact status/code take precedence.
 for k in PIN_KEYS+(('previous_program','actual_current_head') if local else ()):
  if k in r:
   if r[k]is None or small_pin(r[k]):b.add(k,r[k])
   else:b.omit(k,r[k])
 for k in ('program_scope','status','publication','code','acceptance_state','pin_labels_status'):
  if k in r:b.add(k,r[k],256)
 for k in ('committed','pin_file_written','retry_same_proposal','recovery_locator_verified')+(('next_pin_written','current_head_matches','normal_output_publication_complete','do_not_retry','approval_granted','captured_inputs_still_exact') if local else ()):
  if k in r and (type(r[k])is bool or r[k]is None):b.add(k,r[k])
 if 'committed'not in b.out and r.get('ok')is True and r.get('publication')=='published_by_original_Project_Gate_CAS' and small_pin(r.get('head_program')) and small_pin(r.get('new_program')) and same(r['head_program'],r['new_program']):b.add('committed',True)
 pr=shape(r.get('preview'));req=shape(r.get('request') if 'request'in r else pr.get('request'));ch=shape(pr.get('change'));gate=shape(r.get('gate'));ck=shape(gate.get('checked'));ev=shape(r.get('evidence'))
 top=r.get('preview_token');nested=pr.get('preview_token')
 if local:
  for k in ('review_sha256','gate_sha256','identity_registry_sha256','engine_pins_sha256','locked_provenance_sha256'):
   if issha(r.get(k)):b.add(k,r[k])
  original=r.get('original_preview_token')
  if issha(original):b.add('original_preview_token',original)
  elif original is not None:b.omit('original_preview_token',original)
  tokens=[(k,v)for k,v in (('top_preview_token',top),('nested_preview_token',nested),('original_preview_token',original)) if v is not None]
  if tokens and any(not same(tokens[0][1],v)for _,v in tokens[1:]):
   b.add('compact_projection_status','conflicting_original_preview_tokens')
   for k,v in tokens:
    if k=='original_preview_token':continue
    if issha(v):b.add(k,v)
    else:b.omit(k,v)
  elif tokens:
   if issha(tokens[0][1]):b.add('preview_token',tokens[0][1])
   else:b.omit('preview_token',tokens[0][1])
  if 'cause_code'in r:b.add('cause_code',r['cause_code'],256)
 elif top is not None and nested is not None and not same(top,nested):b.add('compact_projection_status','conflicting_original_preview_tokens')
 else:
  token=top if top is not None else nested
  if issha(token):b.add('preview_token',token)
  elif token is not None:b.omit('preview_token',token)
 for k in ('candidate_source_sha256','checked_receipt_sha256','approved_spec_sha256'):
  v=r.get(k,pr.get(k))
  if issha(v):b.add(k,v)
 if type(pr.get('candidate_revision'))is int:b.add('candidate_revision',pr['candidate_revision'],128)
 if type(pr.get('status'))is str:b.add('preview_status',pr['status'],256)
 if type(pr.get('runtime_cases'))is str:b.add('runtime_cases',pr['runtime_cases'],256)
 elif type(r.get('runtime_cases'))is str:b.add('runtime_cases',r['runtime_cases'],256)
 if req:b.add('request_sha256',digest(canonical(req)))
 if pr:b.add('preview_receipt_sha256',digest(canonical(pr)))
 # Gate identity, checked IR and actual count remain mandatory tiny facts,
 # independent of optional edit metadata or archive paths/messages.
 if gate:
  small={'sha256':digest(canonical(gate))}
  for k in ('status','mode','spec_sha','program_sha','not_all_inputs_proved'):
   if k in gate:
    if size(gate[k])<=256:small[k]=gate[k]
    else:b.omit('gate.'+k,gate[k])
  if type(gate.get('cases'))is list:small['actual_case_count']=len(gate['cases'])
  if issha(ck.get('checked_ir_sha256')):small['checked_ir_sha256']=ck['checked_ir_sha256']
  b.add('gate',small)
 if ev:
  # Preserve actual failing case, expected and observed values exactly when
  # small enough; unbounded case IDs are NEVER replaced by truncated IDs.
  fail={'sha256':digest(canonical(ev))};case=ev.get('case',ev.get('failed_case'))
  if type(case)is str:
   if b.can_add('error_evidence',{**fail,'failed_case':case}):fail['failed_case']=case
   else:b.omit('error_evidence.failed_case',case)
  elif type(case)is dict:
   for k in ('id','case','constraint_id'):
    if k in case:
     if b.can_add('error_evidence',{**fail,k:case[k]}):fail[k]=case[k]
     else:b.omit('error_evidence.'+k,case[k])
  for k in ('expected','actual'):
   if k in ev:
    if b.can_add('error_evidence',{**fail,k:ev[k]})and size(ev[k])<=512:fail[k]=ev[k]
    else:b.omit('error_evidence.'+k,ev[k])
  b.add('error_evidence',fail)
 if local:
  # Exact review paths and copyable command are bounded optional display;
  # they never displace original Pin, review token, Gate or failure evidence.
  for k in ('review_file','commit_command'):
   if k in r:b.add(k,r[k],2048)
  td=shape(r.get('text_delta'));delta={}
  for k in ('node_id','edited_draft_sha256','original_view_sha256','exact_other_text_unchanged'):
   if k not in td:continue
   if type(td[k])is bool or issha(td[k]) or k=='node_id' and type(td[k])is str and size(td[k])<=512:delta[k]=td[k]
   else:b.omit('text_delta.'+k,td[k])
  if delta:b.add('text_delta',delta)
 # Optional stable identity summaries, original legacy path or digests.
 ident={}
 for k in ('definition_id','node_id','locator_scope'):
  v=r.get(k,req.get(k,ch.get(k)))
  if v is not None:
   if size(v)<=512:ident[k]=v
   else:b.omit('edit.'+k,v)
 if 'relative_path'in req:
  if type(req['relative_path'])is list and size(req['relative_path'])<=512:ident['legacy_relative_path']=req['relative_path']
  else:b.omit('edit.legacy_relative_path',req['relative_path'])
 if ident:b.add('edit',ident)
 change={}
 for k in ('old_node_sha','new_node_sha','old_node_sha256'):
  for src in (r,req,ch):
   if issha(src.get(k)):change[k]=src[k];break
 for k in ('operation','preserved_node_identity','all_node_ids_preserved','inverse_source_exact'):
  if k in ch:
   if size(ch[k])<=256:change[k]=ch[k]
   else:b.omit('change.'+k,ch[k])
 for k in ('allocated_node_ids','retired_node_ids','shifted_node_ids','changed_definitions'):
  xs=ch.get(k)
  if type(xs)is list:
   change[k+'_count']=len(xs);change[k+'_sha256']=digest(canonical(xs))
   if len(xs)<=32 and size(xs)<=512:change[k]=xs
   else:b.omit('change.'+k,xs)
 oldchanges=ch.get('changes')
 if type(oldchanges)is list:
  change['legacy_changes_count']=len(oldchanges);change['legacy_changes_sha256']=digest(canonical(oldchanges))
  if len(oldchanges)==1 and type(oldchanges[0])is dict:
   for k in ('old_node_sha','new_node_sha'):
    if issha(oldchanges[0].get(k)):change[k]=oldchanges[0][k]
 if change:b.add('change',change)
 for k in ('next_pin_file','requested_pin_file','recovery_locator','next','error')+(('next_pin','locator','local_pin','definition','text_file') if local else ()):
  if k in r:b.add(k,r[k],1024)
 for k in ('full_receipt_file','requested_full_receipt_file','full_receipt_error','full_receipt_recovery'):
  if k in archive:b.add(k,archive[k],1024)
 return b.finish()

def original_error(e,receipt_helper,argv):
 full={'ok':False,'code':getattr(e,'code','E_INPUT'),'error':str(e),**({'evidence':e.evidence}if hasattr(e,'evidence')else {})}
 full=receipt_helper.annotate_error(argv,full)
 return full,json.dumps(full,ensure_ascii=False).encode('utf-8')+b'\n'

def execute(args,dispatch,receipt_helper,canon,publish_files,root,need,original_errors,argv):
 local=source_local(args)
 try:dest=destination(args,root,need)
 except Exception as e:
  if not isinstance(e,original_errors)and not hasattr(e,'code'):raise
  # No original edit invoked for invalid destination; no archive attempt.
  try:full,raw=original_error(e,receipt_helper,argv)
  except UnicodeError:
   full={'ok':False,'code':'E_OUTPUT','error':'Full receipt path validation failed; original edit not requested'}
   full=receipt_helper.annotate_error(argv,full);raw=json.dumps(full,ensure_ascii=False).encode('utf-8')+b'\n'
  return project(full,raw,{'full_receipt_requested':getattr(args,'full_receipt',None)is not None,'full_receipt_saved':False,'full_receipt_preflight_refused':True},local=local),2 if local else 1
 try:result,rc=dispatch()
 except Exception as e:
  # Same original known-exception classification/encoded output only.
  if not isinstance(e,original_errors)and not hasattr(e,'code'):raise
  full,raw=original_error(e,receipt_helper,argv);rc=1
 else:
  try:full=receipt_helper.annotate(args,result,rc);raw=canon(full)+b'\n'
  except Exception:
   # Original trusted result already returned. No claim of a public full
   # receipt if its formatting failed; preserve original rc and accepted Pins.
   full=result;raw=canon(result)+b'\n'
   return project(full,raw,{'full_receipt_requested':dest is not None,'full_receipt_saved':False},rendering_unavailable=True,local=local),rc
 return project(full,raw,save_archive(dest,raw,publish_files),local=local),rc
