#!/usr/bin/env python3
"""Optional Bind graph-first terminal adapter. Original CLI remains unchanged.
Usage: python3 -I -S -B bind-brief.py --bind /absolute/path/bind
       --receipt-dir /new/explicit/separate/receipt [--next-pin /new/pin.json]
       -- project source-local query ...
Full original byte streams and exit result are retained. No automatic start/commit.
"""
import argparse,hashlib,json,os,pathlib,re,shlex,stat,subprocess,sys
P=pathlib.Path;MAX=8192;PARSE_LIMIT=16*1024*1024
ORIGINAL_INVOKED=False;ORIGINAL_RC=None;RECEIPT_PATH=None
def shell_exit(rc):return 2 if rc is None else 128-rc if rc<0 else rc
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def size(x):return len(canon(x))+1
def need(ok,msg):
 if not ok:raise ValueError(msg)
def path(x):
 p=P(x).absolute();need('..' not in p.parts and p.resolve()==p,'exact normalized non-symlink path required: '+str(p));return p
def ident(s):return(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)
def cap(p,limit):
 p=path(p);a=p.lstat();need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=limit,'bounded regular file required: '+str(p))
 with p.open('rb')as f:
  z=os.fstat(f.fileno());b=f.read(limit+1);end=os.fstat(f.fileno())
 need(ident(a)==ident(z)==ident(end)==ident(p.lstat())and len(b)==a.st_size,'file identity changed: '+str(p))
 return b
def one(args,flag):
 hits=[i for i,x in enumerate(args)if x==flag]
 need(len(hits)<=1,'one explicit '+flag)
 if not hits:return None
 i=hits[0];need(i+1<len(args) and not args[i+1].startswith('--'),'value required '+flag);return args[i+1]
def pin(x):
 return type(x)is dict and set(x)=={'store_id','revision','snapshot_sha256','source_schema','source_sha256'} and type(x['revision'])is int and x['revision']>=1 and all(type(x[k])is str for k in ('store_id','source_schema','snapshot_sha256','source_sha256'))and all(re.fullmatch('[0-9a-f]{64}',x[k])for k in ('snapshot_sha256','source_sha256'))
def route(args):
 # Deliberately support only daily ordinary routes, not all internal commands.
 if args[:2]==['project','source-local']:
  need(len(args)>=3 and args[2]in ('plan','start','query','preview','commit','run','check','read','impact','text'),'ordinary source-local operation required')
  if args[2]=='text':need(len(args)>=4 and args[3]in ('view','preview','commit'),'source-local text operation required');return 'local-text-'+args[3]
  return 'local-'+args[2]
 if args and args[0]=='project':
  need(len(args)>=2 and args[1]in ('plan','start','preview','commit','run','graph','flow','branch','impact','rules','current-pin','compile','guide'),'ordinary project operation required');return 'project-'+args[1]
 if args and args[0]=='query':return 'query'
 raise ValueError('ordinary project or query operation required')
class Receipt:
 def __init__(self,p,cli,cwd):
  self.p=path(p);need(self.p!=cwd and not self.p.is_relative_to(cwd) and not cwd.is_relative_to(self.p),'receipt directory must be separate from working directory')
  kit=cli.parent.parent;need(not self.p.is_relative_to(kit)and not kit.is_relative_to(self.p),'receipt directory must be outside installed/source kit')
  need(self.p.name and self.p.parent.is_dir() and not os.path.lexists(self.p),'new explicit external receipt directory required')
  self.fds=[];self.streams={}
  try:
   flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
   self.fds.append(os.open('/',flags));cur=P('/')
   self.rows=[(str(cur),*self.dir_id(self.fds[-1]))]
   for part in self.p.parent.parts[1:]:
    self.fds.append(os.open(part,flags,dir_fd=self.fds[-1]));cur=cur/part;self.rows.append((str(cur),*self.dir_id(self.fds[-1])))
   os.mkdir(self.p.name,0o700,dir_fd=self.fds[-1]);self.fds.append(os.open(self.p.name,flags,dir_fd=self.fds[-1]));self.rows.append((str(self.p),*self.dir_id(self.fds[-1])))
   self.fd=self.fds[-1];need(self.rows[-1][-1]==os.getuid() and stat.S_IMODE(self.rows[-1][3])==0o700,'private owned receipt directory required')
   self.check()
   for n in ('stdout.raw','stderr.raw','child-result.json'):
    fd=os.open(n,os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=self.fd)
    self.streams[n]=os.fdopen(fd,'w+b',buffering=0)
  except BaseException:self.close();raise
 @staticmethod
 def dir_id(fd):
  s=os.fstat(fd);need(stat.S_ISDIR(s.st_mode),'regular anchored receipt directory');return s.st_dev,s.st_ino,s.st_mode,s.st_uid
 def check(self):
  for i,(f,row)in enumerate(zip(self.fds,self.rows)):
   p=P(row[0]);need((str(p),*self.dir_id(f))==row,'held receipt directory changed')
   if i:
    z=os.stat(p.name,dir_fd=self.fds[i-1],follow_symlinks=False);need((str(p),z.st_dev,z.st_ino,z.st_mode,z.st_uid)==row,'receipt directory name changed')
  need(self.p.resolve()==self.p,'receipt path redirected')
 def stream_info(self,n,parse=False):
  f=self.streams[n];os.fsync(f.fileno());a=os.fstat(f.fileno());v=os.stat(n,dir_fd=self.fd,follow_symlinks=False)
  need(ident(a)==ident(v) and stat.S_ISREG(a.st_mode) and a.st_nlink==1,'receipt member changed')
  f.seek(0);h=hashlib.sha256();total=0;data=[]
  while True:
   b=f.read(65536)
   if not b:break
   total+=len(b);h.update(b)
   if parse and a.st_size<=PARSE_LIMIT:data.append(b)
  need(total==a.st_size and ident(a)==ident(os.fstat(f.fileno()))==ident(os.stat(n,dir_fd=self.fd,follow_symlinks=False)),'receipt bytes changed during readback')
  return {'path':str(self.p/n),'sha256':h.hexdigest(),'bytes':total},b''.join(data) if parse and a.st_size<=PARSE_LIMIT else None
 def close(self):
  for f in self.streams.values():f.close()
  for fd in reversed(self.fds):os.close(fd)
def decode(b):
 def pairs(xs):
  d={}
  for k,v in xs:need(k not in d,'duplicate result field');d[k]=v
  return d
 def bad(x):raise ValueError('nonfinite result')
 x=json.loads(b,object_pairs_hook=pairs,parse_constant=bad);need(type(x)is dict,'original stdout is not one JSON object');return x
def info(x):
 b=canon(x);return {'canonical_sha256':sha(b),'canonical_bytes':len(b)}
def brief(raw,rc,files,kind,requested,command=None,command_note=None):
 # Presentation only, do not normalize original program label semantics.
 out={'schema':'bind-external-brief-v1','original_exit_code':rc,'original_ok':raw.get('ok')if type(raw.get('ok'))is bool else None,'route':kind,'archive_status':'confirmed','full_original_stdout':files['stdout.raw'],'full_original_stderr':files['stderr.raw'],'child_result':files['child-result.json'],'scope':'terminal projection only; exact raw original receipts retained, no authority added'}
 omitted={}
 def add(k,v,limit=2048):
  if v is None or (size(v)<=limit and size({**out,k:v})<=MAX-2048):out[k]=v
  else:omitted[k]=info(v)
 for k in ('code','error','cause_code','program_scope','status','publication','acceptance_state','next','committed','approval_granted','business_accepted','workspace_created','native_admitted','host_granted','official_equivalence_claimed','next_pin_written','current_head_matches','do_not_retry','pin_file_written','normal_output_publication_complete','recovery_locator'):
  if k in raw:add(k,raw[k],2048)
 for k in ('program','base_program','selected_program','head_program','new_program','previous_program','actual_current_head'):
  if k in raw:add(k,raw[k],1024)
 for k in ('review_file','review_sha256','next_pin_file','next_pin','locator','local_pin','definition_id','node_id','relation','total_matches','next_cursor','app_owned','operator_edit_supported','reason','source_result_type'):
  if k in raw:add(k,raw[k],2048)
 if kind.endswith('-plan'):add('rule_review_required','Read complete original independent rules in the reviewed receipt before explicitly accepting start. Summary is not approval.')
 pr=raw.get('preview')if type(raw.get('preview'))is dict else {}
 for k in ('preview_token','candidate_source_sha256','candidate_revision','checked_receipt_sha256','approved_spec_sha256'):
  if k in pr:add('preview_'+k if k in raw and raw[k]!=pr[k]else k,pr[k])
  elif k in raw:add(k,raw[k])
 if 'status'in pr:add('preview_status',pr['status'])
 ch=pr.get('change')
 if type(ch)is dict:
  sub={k:ch[k]for k in ('operation','definition_id','node_id','old_node_sha','new_node_sha','preserved_node_identity','unrelated_source_unchanged','checked_root_result_type','allocated_node_ids','retired_node_ids','old_operator','new_operator')if k in ch}
  if sub:add('change',sub,3072)
 if requested is not None:add('requested_edit_not_an_observed_difference',requested,1024)
 if type(raw.get('gate'))is dict:
  g=raw['gate'];q={k:g[k]for k in ('status','program_sha','spec_sha','not_all_inputs_proved')if k in g};q['receipt']=info(g)
  if type(g.get('cases'))is list:q['actual_case_count']=len(g['cases'])
  add('gate',q)
 def mismatch_fields(ev):
  q={'full_original_evidence':info(ev)}
  for k in ('case','failed_case','constraint_id','candidate_source_sha256','expected','actual'):
   if k in ev:
    if size(ev[k])<=1536:q[k]=ev[k]
    else:q[k+'_omitted']=info(ev[k])
  return q
 if type(raw.get('independent_case_mismatch'))is dict:
  ev=raw['independent_case_mismatch']
  if size(ev)<=4096:add('independent_case_mismatch',ev,4096)
  else:add('independent_case_mismatch',mismatch_fields(ev),4096)
 elif 'evidence'in raw and raw.get('ok')is False:
  ev=raw['evidence']
  if type(ev)is dict:add('error_evidence',mismatch_fields(ev),4096)
  else:add('error_evidence',ev,2048)
 core=raw.get('core')
 if type(core)is dict:
  sub={k:core[k]for k in ('status','reason','value','steps')if k in core};add('run',sub,4096)
 for k in ('matches','ports','replace_expression','request_template','allowed_operators','node','operations','module_mapping'):
  if k in raw:add(k,raw[k],4096)
 if command is not None:add('next_command',command,4096)
 if command_note is not None:add('next_command_note',command_note,1024)
 # Account explicitly for omitted source fields, even those not selected by
 # compact projector. Original raw never truncated or silently changed.
 for k,v in raw.items():
  if k not in out and k not in ('preview','gate','core')and k not in omitted:omitted[k]=info(v)
 for k in ('preview','gate','core'):
  if k in raw and k not in omitted:omitted['full_'+k]=info(raw[k])
 if omitted:
  q={'count':len(omitted),'manifest':info(omitted)};out['omissions']=q
  if size({**out,'omissions':{**q,'fields':omitted}})<=MAX:out['omissions']['fields']=omitted
 need(size(out)<=MAX,'bounded brief encoding');return out
def main():
 global ORIGINAL_INVOKED,ORIGINAL_RC,RECEIPT_PATH
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--bind',type=P,required=True);ap.add_argument('--expect-bind-sha256');ap.add_argument('--receipt-dir',type=P,required=True);ap.add_argument('--next-pin',type=P);ap.add_argument('original',nargs=argparse.REMAINDER);a=ap.parse_args()
 args=list(a.original);need(args and args.pop(0)=='--','explicit original argument separator -- required');kind=route(args)
 B=path(a.bind);cwd=path(P.cwd());need(a.bind.is_absolute() and os.access(B,os.X_OK),'explicit actual executable absolute BIND path required');raw_cli=cap(B,16*1024*1024);h=sha(raw_cli)
 if a.expect_bind_sha256:need(h==a.expect_bind_sha256,'actual selected BIND hash differs')
 A=path(a.receipt_dir);need(a.receipt_dir.is_absolute(),'explicit absolute receipt directory required')
 # Reject overlap with any explicit source/authority/output path in supported
 # routes. Runtime itself still owns all input validation and authority.
 for k in ('--directory','--source','--policy','--review','--text-source','--rules-text','--library-dir','--attestation','--locator','--local-pin','--pin','--workspace','--request-file','--next-pin','--output','--full-receipt','--args-file','--args-text','--text-file'):
  s=one(args,k)
  if s is not None:
   q=P(s).absolute();need(not(A==q or A.is_relative_to(q)or q.is_relative_to(A)),'receipt directory overlaps explicit original '+k)
 reqpath=one(args,'--request-file');request=None;request_raw=None
 if reqpath and kind in ('project-preview','local-preview','project-commit','local-commit'):
  request_raw=cap(P(reqpath),1024*1024);request=decode(request_raw)
 reqbrief={k:request[k]for k in ('op','node_id','definition_id','old_node_sha')if k in request} if request is not None else None
 if a.next_pin is not None:
  need(kind in ('project-preview','local-preview'),'--next-pin wrapper option only drafts a command after ordinary graph preview')
  n=path(a.next_pin);need(a.next_pin.is_absolute() and n.parent.is_dir() and not os.path.lexists(n) and not n.is_relative_to(B.parent.parent) and not n.is_relative_to(A)and not A.is_relative_to(n),'fresh explicit next Pin outside kit and receipt directory required')
  pflag='--local-pin'if kind=='local-preview'else '--pin';p=one(args,pflag)
  need(p and reqpath,'copyable commit requires explicit original Pin and request')
  pp=path(p);praw=cap(pp,65536);original_pin=decode(praw);need(pin(original_pin),'exact original ProgramPin')
  lp=path(one(args,'--locator'))if kind=='local-preview'else None
 receipt=Receipt(A,B,cwd);RECEIPT_PATH=str(A);rc=None;invoked=False
 try:
  try:
   receipt.check();need(cap(B,16*1024*1024)==raw_cli,'BIND changed before original call')
   invoked=True;ORIGINAL_INVOKED=True
   child=subprocess.run([str(B),*args],cwd=cwd,stdout=receipt.streams['stdout.raw'],stderr=receipt.streams['stderr.raw'],env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
   rc=child.returncode;ORIGINAL_RC=rc
  except BaseException as e:
   result_error=str(e)
  else:result_error=None
  try:bind_same=cap(B,16*1024*1024)==raw_cli
  except Exception:bind_same=False
  try:
   receipt.check();f,stdout=receipt.stream_info('stdout.raw',parse=True);err,_=receipt.stream_info('stderr.raw')
   meta={'original_invoked':invoked,'original_exit_code':rc,'original_command':[str(B),*args],'original_cwd':str(cwd),'bind_sha256':h,'selected_bind_bytes_reconfirmed':bind_same,'stdout':f,'stderr':err,'invocation_error':result_error}
   m=receipt.streams['child-result.json'];m.write(canon(meta)+b'\n');meta_info,_=receipt.stream_info('child-result.json');os.fsync(receipt.fd);receipt.check()
   files={'stdout.raw':f,'stderr.raw':err,'child-result.json':meta_info}
  except BaseException as e:
   print(json.dumps({'schema':'bind-external-brief-v1','original_invoked':invoked,'original_exit_code':rc,'archive_status':'unconfirmed','receipt_directory':str(A),'error':str(e),'do_not_retry':'Original action may have committed; recover actual current Pin/locator before retrying.'},ensure_ascii=False));return shell_exit(rc)
  if result_error is not None or stdout is None or not bind_same:
   print(json.dumps({'schema':'bind-external-brief-v1','original_invoked':invoked,'original_exit_code':rc,'original_ok':None,'archive_status':'confirmed','full_original_stdout':f,'full_original_stderr':err,'child_result':meta_info,'error':result_error or ('Selected BIND bytes changed during original action; inspect raw result, no generated next command.' if not bind_same else 'Original output exceeds brief parser bound; inspect exact raw bytes.'),'do_not_retry':'Inspect original action and current Pin before retrying.'},ensure_ascii=False));return shell_exit(rc)
  r={}
  try:
   r=decode(stdout);command=None;note=None
   if kind.endswith('-plan')and r.get('ok') is True and type(r.get('start_command'))is str:
    proposed=shlex.split(r['start_command']);need(proposed and proposed[0]==str(B),'original start command does not select actual BIND')
    command='cd -- '+shlex.quote(str(cwd))+' && '+shlex.join(proposed);note='Review full independent rules first; then explicitly run proposed original start command.'
   elif a.next_pin is not None and r.get('ok')is True:
    pr=r.get('preview');need(type(pr)is dict and pr.get('status')=='checked_candidate_execution_pending'and re.fullmatch('[0-9a-f]{64}',pr.get('preview_token','')),'actual checked proposal token required')
    need(pr.get('program')==original_pin and pr.get('request')==request and cap(pp,65536)==praw and cap(P(reqpath),1024*1024)==request_raw and not os.path.lexists(n),'current preview inputs changed; no copyable commit')
    argv=[str(B),'project']
    if kind=='local-preview':argv+=['source-local','commit','--locator',str(lp),'--local-pin',str(pp)]
    else:argv+=['commit','--pin',str(pp)]
    argv+=['--request-file',str(path(reqpath)),'--preview-token',pr['preview_token'],'--next-pin',str(n)]
    command='cd -- '+shlex.quote(str(cwd))+' && '+shlex.join(argv);note='Candidate type-checked only. Explicit original commit runs independent Gate and CAS; preview does not approve execution.'
   elif kind.startswith('local-text-')and r.get('ok')is True and type(r.get('commit_command'))is str:
    x=shlex.split(r['commit_command']);need(x and x[0]==str(B),'original commit command does not select actual BIND');command='cd -- '+shlex.quote(str(cwd))+' && '+shlex.join(x);note='Explicit user review required; original Gate/CAS unchanged.'
   print(json.dumps(brief(r,rc,files,kind,reqbrief,command,note),sort_keys=True,ensure_ascii=False,separators=(',',':')))
  except Exception as e:
   print(json.dumps({'schema':'bind-external-brief-v1','original_invoked':invoked,'original_exit_code':rc,'original_ok':r.get('ok')if type(r.get('ok'))is bool else None,'program':r.get('program')if pin(r.get('program'))else None,'archive_status':'confirmed','full_original_stdout':f,'full_original_stderr':err,'child_result':meta_info,'projection_error':str(e),'do_not_retry':'Original response retained; recover actual result before retrying.'},ensure_ascii=False))
  return shell_exit(rc)
 finally:receipt.close()
if __name__=='__main__':
 try:sys.exit(main())
 except (ValueError,OSError,TypeError,KeyError)as e:
  x={'schema':'bind-external-brief-v1','original_invoked':ORIGINAL_INVOKED,'original_exit_code':ORIGINAL_RC,'archive_status':'unconfirmed'if ORIGINAL_INVOKED else 'preflight_refused','error':str(e)}
  if ORIGINAL_INVOKED:x.update({'receipt_directory':RECEIPT_PATH,'do_not_retry':'Original action may have committed; recover actual result before retrying.'})
  print(json.dumps(x,ensure_ascii=False));sys.exit(shell_exit(ORIGINAL_RC))
