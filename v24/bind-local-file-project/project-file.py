#!/usr/bin/env python3
"""Explicit independent local source-built file project; original graph/CAS, no formal Pin."""
import argparse,ctypes,hashlib,json,os,stat,sys,tempfile
from pathlib import Path
import local_file_project as L
os.environ['PYTHONDONTWRITEBYTECODE']='1'
SCHEMA='bind-local-file-project-locator-v1'
PAIR_LIB=('Bind.IO.InputPair@1',('Bind.IO.InputPair@1.json','3b0facc83ce1607efbb3b53f22c832e693252ab6602c1d93dcbf3849799e99d8'))
LIBS={
'Bind.Config.Input@1':('v24/bind-v58-stdlib-config/library/Bind.Config.Input@1.json','a335428e845a0245e48ef9b03c6e0c9c811ed123db25a788368940e153d1f536'),
'Bind.IO.InputCursor@1':('v24/bind-v43-stdlib-input/library/Bind.IO.InputCursor@1.json','fc8afbddfb2b81736a2914d458ab961e9f354ec58efcb34c7c7d9b5b2105aaad'),
'Bind.IO.OutputCursor@1':('v24/bind-v44-stdlib-output/library/Bind.IO.OutputCursor@1.json','3e7ed07be09dfd664d3c798c2ccbc9f87a5264e331c70534acc9287688efd13e'),
'Bind.Std@9':('v24/v15-standard-library/stdlib/Bind.Std@9.json','0e2c2add94c217565bd6d29af1b2d7380b558c4f107f7fb78ae292b960a161d9')}
def read(p,lim=1024*1024):
 p=Path(p).absolute()
 if p.resolve(strict=True)!=p:raise ValueError('exact non-symlink file required')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  s=os.fstat(fd)
  if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or not 0<s.st_size<=lim:raise ValueError('bounded ordinary file required')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(lim+1)
  key=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_size,x.st_mtime_ns,x.st_ctime_ns,x.st_nlink)
  if len(b)!=s.st_size or key(s)!=key(os.fstat(fd))or key(s)!=key(p.lstat()):raise ValueError('input changed')
  return b
 finally:os.close(fd)
def h(b):return hashlib.sha256(b).hexdigest()
def strict(raw):
 def pairs(rows):
  d={}
  for k,v in rows:
   if k in d:raise ValueError('duplicate JSON field')
   d[k]=v
  return d
 return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite JSON')))
def name(n):
 import re
 if type(n)is not str or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}',n)or n in ('.','..'):raise ValueError('explicit direct child name required')
 return n
def rename_new(src,dst):
 # Linux renameat2 RENAME_NOREPLACE: no final project directory until Gate/init complete.
 libc=ctypes.CDLL(None,use_errno=True);fn=libc.renameat2;fn.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];fn.restype=ctypes.c_int
 if fn(-100,os.fsencode(src),-100,os.fsencode(dst),1)!=0:raise OSError(ctypes.get_errno(),'exclusive new project publication refused',str(dst))
def main():
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
 for k in ('repo','context','build-receipt','core-sha256','build-receipt-sha256','directory'):p.add_argument('--'+k,required=True)
 p.add_argument('--provider',choices=('single','pair'),default='single',help='explicit provider scope; never migration')
 p.add_argument('--editor',choices=('leaf','structural'),default='leaf',help='explicit new local structural authority; no automatic migration')
 sub=p.add_subparsers(dest='action',required=True)
 a=sub.add_parser('init',allow_abbrev=False)
 for k in ('text-source','approved-draft-sha256','policy','approved-rules-sha256','package','entry'):a.add_argument('--'+k,required=True)
 for n in ('nodes','node-options','affected','preview','commit','run'):
  q=sub.add_parser(n,allow_abbrev=False);q.add_argument('--pin',required=True,help='explicit local project pin filename')
  if n in ('nodes','affected'):q.add_argument('--definition',required=True)
  if n=='node-options':q.add_argument('--node-id',required=True)
  if n in ('preview','commit'):q.add_argument('--request',required=True)
  if n=='commit':
   q.add_argument('--preview-token',required=True);q.add_argument('--next-pin',required=True);q.add_argument('--accept-edit',required=True,action='store_true')
  if n=='run':
   for k in ('case','output'):q.add_argument('--'+k,required=True)
   for k in ('input','first','second'):q.add_argument('--'+k)
   q.add_argument('--grant',required=True,choices=['stdlib-stream','stdlib-pair-stream'])
 a=p.parse_args();repo=Path(a.repo).absolute();destination=Path(a.directory).absolute()
 # Must be explicit new independent context, never discover or migrate old Store.
 cli=L.original(repo,a.context)
 adapter=L
 if a.editor=='structural':
  if a.provider!='single':raise ValueError('structural editor currently admitted only for new single-stream projects')
  import structural_file_project as adapter
 elif a.provider=='pair':
  import pair_file_project as adapter
 P,Q,Project,pin,fs,lib=adapter.make_adapter(cli,a.build_receipt,a.core_sha256,a.build_receipt_sha256)
 from flat_profile import sha,canon,need
 locbase={'schema':SCHEMA,'profile':adapter.PROFILE,'core_sha256':a.core_sha256,'build_receipt_sha256':a.build_receipt_sha256,'official_installation':False,'native_admitted':False}
 if a.action=='init':
  need(destination.parent.resolve()==destination.parent and not os.path.lexists(destination) and not destination.is_relative_to(repo),'E_OUTPUT','new local file project directory outside checkout required')
  source=read(a.text_source);rulebytes=read(a.policy);policy=strict(rulebytes)
  need(h(source)==a.approved_draft_sha256 and h(rulebytes)==a.approved_rules_sha256 and canon(policy)==rulebytes,'E_POLICY','explicit exact selected draft and canonical independent rules required')
  po=P(policy,a.approved_rules_sha256)
  stage=Path(tempfile.mkdtemp(prefix='.bind-file-project-',dir=destination.parent));(stage/'library').mkdir()
  try:
   selected=LIBS if a.provider=='single'else {k:v for k,v in LIBS.items()if k in ('Bind.IO.OutputCursor@1','Bind.Std@9')}
   if a.provider=='pair':selected={**selected,PAIR_LIB[0]:PAIR_LIB[1]}
   for n,(rel,digest)in selected.items():
    origin=adapter.PAIR/rel if a.provider=='pair' and n==PAIR_LIB[0]else repo/rel
    r=read(origin);need(sha(strict(r))==digest,'E_LIBRARY_LOCK','original library bytes differ');(stage/'library'/(n+'.json')).write_bytes(r)
   lock=lib.pin(stage/'library',sorted(selected));(stage/'library.lock.json').write_bytes(canon(lock))
   import project_text_bootstrap as T
   app,params,_=T.source_draft(source,a.package,'1',a.entry,lock,stage/'library',allow_operator_helpers=False)
   s,proof=fs.formation(app,a.entry,lock,stage/'library');q=Q(po,proof)
   db=stage/'program.sqlite';fd=os.open(db,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_CLOEXEC,0o600);os.close(fd)
   project=Project(db,po,q)
   try:accepted=project.init(s)
   finally:project.close()
   pp=pin(accepted);(stage/'pin.json').write_bytes(canon(pp));(stage/'independent-policy.json').write_bytes(rulebytes);(stage/'draft.bind').write_bytes(source);(stage/'work').mkdir(mode=0o700)
   # Original lock evidence uses digest and package coordinates, never filesystem grants.
   locator={**locbase,'store_id':pp['store_id'],'approved_rules_sha256':po.hash}
   (stage/'locator.json').write_bytes(canon(locator));rename_new(stage,destination)
   print(json.dumps({'ok':True,'profile':adapter.PROFILE,'local_file_pin':pp,'gate_cases':len(accepted['gate']['cases']),'host_granted':False,'formal_installation':False,'native_admitted':False,'directory':str(destination)},ensure_ascii=False));return
  except BaseException as e:
   print('Failed private project staging retained (not published): '+str(stage),file=sys.stderr);raise
 need(destination.resolve()==destination and destination.is_dir(),'E_INPUT','explicit existing local file project')
 locator=strict(read(destination/'locator.json'));need(set(locator)==set(locbase)|{'store_id','approved_rules_sha256'}and all(locator[k]==v for k,v in locbase.items()),'E_STORE','not the exact separate source-built file project')
 pb=read(destination/'independent-policy.json');need(h(pb)==locator['approved_rules_sha256'],'E_POLICY','original independent rules altered')
 po=P(strict(pb),locator['approved_rules_sha256']);q=Q(po)
 pp=strict(read(destination/name(a.pin)))
 db=destination/'program.sqlite';need(db.resolve()==db and db.is_file(),'E_STORE','explicit real local authority database')
 project=Project(db,po,q,readonly=a.action!='commit',create=False)
 try:
  s=project.head(locator['store_id']);need(pin(s)==pp,'E_STALE','explicit current local file Pin required')
  if a.action=='nodes':r={'ok':True,'local_file_pin':pp,'nodes':q.nodes(s,a.definition)}
  elif a.action=='node-options':
   need(a.editor=='structural','E_SCOPE','explicit new structural authority required');r={'ok':True,'local_file_pin':pp,'options':q.node_options(s,a.node_id)}
  elif a.action=='affected':
   need(a.editor=='structural','E_SCOPE','explicit new structural authority required');r={'ok':True,'local_file_pin':pp,'impact':q.affected(s,a.definition)}
  elif a.action=='preview':
   req=strict(read(a.request));report=project.preview(pp['store_id'],pp['revision'],pp['snapshot_sha256'],req)
   r={'ok':True,'local_file_pin':pp,'preview':report}
  elif a.action=='commit':
   req=strict(read(a.request));dest=destination/name(a.next_pin);need(not os.path.lexists(dest),'E_OUTPUT','new pin filename required')
   accepted=project.commit(pp['store_id'],pp['revision'],pp['snapshot_sha256'],req,preview_token=a.preview_token);np=pin(accepted)
   try:
    fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    with os.fdopen(fd,'wb')as f:f.write(canon(np));f.flush();os.fsync(f.fileno())
   except OSError:
    print(json.dumps({'ok':False,'code':'E_OUTPUT','committed':True,'local_file_pin':np,'error':'Original CAS accepted; requested new pin file unavailable; preserve returned current pin, do not retry commit'},ensure_ascii=False));raise SystemExit(1)
   r={'ok':True,'committed':True,'local_file_pin':np,'gate_cases':len(accepted['gate']['cases'])}
  else:
   if a.provider=='single':
    need(a.input is not None and a.first is None and a.second is None and a.grant=='stdlib-stream','E_SCOPE','explicit single file scope required');r=L.run_live(project,pp,a.case,a.grant,destination/'work',a.input,a.output)
   else:
    need(a.input is None and a.first is not None and a.second is not None and a.grant=='stdlib-pair-stream','E_SCOPE','explicit two-role file scope required');r=adapter.run_live(project,pp,a.case,a.grant,destination/'work',a.first,a.second,a.output)
 finally:project.close()
 print(json.dumps(r,ensure_ascii=False))
if __name__=='__main__':
 try:main()
 except Exception as e:
  print(json.dumps({'ok':False,'code':getattr(e,'code','E_INPUT'),'error':str(e)},ensure_ascii=False));raise SystemExit(1)
