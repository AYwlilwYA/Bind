"""Explicit isolated checked durable worker, and read-only pinned modern snapshots.
No ordinary Bind runtime substitution, no network/provider service contact,
no hidden payment dispatch, no user approval manufactured.
"""
from __future__ import annotations
from pathlib import Path
import argparse,hashlib,json,os,re,sqlite3,stat,subprocess,tempfile
from experiments.object_view import Error,need,canon,sha
ROOT=Path(__file__).resolve().parent.parent
WORKER=ROOT/'bind-durable-checked-runtime-kit/bin/bind-durable-worker'
WORKER_SHA='1d196d84b2d0782e7fabf9b1eb95c0107480e7016d73691ce5c976b4b22657a6'
CORE_SHA='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
PROFILE='bind.durable.checked-v1'
PROVIDER='local-synthetic-charge-v1'
MAX_REPORT=16*1024*1024
MAX_DB=16*1024*1024
def digest(b):return hashlib.sha256(b).hexdigest()
def is_digest(s):return type(s)is str and re.fullmatch('[0-9a-f]{64}',s)is not None
def exact_file(path,limit):
 p=Path(path);fd=os.open(p,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  st=os.fstat(fd);need(stat.S_ISREG(st.st_mode) and st.st_size<=limit,'E_RESOURCE','bounded regular durable input required')
  with os.fdopen(fd,'rb',closefd=False)as f:raw=f.read(limit+1)
  need(len(raw)==st.st_size and len(raw)<=limit,'E_PIN','durable input changed size while reading')
  return raw
 finally:os.close(fd)
def json_exact(raw):
 def pairs(xs):
  d={}
  for k,v in xs:need(k not in d,'E_PIN','duplicate durable JSON field');d[k]=v
  return d
 return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
def pinned(path,digest_,limit):
 need(is_digest(digest_),'E_PIN','explicit external SHA256 required')
 raw=exact_file(path,limit);need(digest(raw)==digest_,'E_PIN','durable evidence/input SHA differs')
 return raw
def catalog(path,digest_):
 raw=pinned(path,digest_,8*1024*1024);x=json_exact(raw)
 need(isinstance(x,dict)and x.get('schema')=='bind.durable.catalog-v1'and x.get('compiler_sha256')==CORE_SHA and x.get('provider')==PROVIDER and x.get('endpoint')=='simulated_charge','E_DURABLE_EVIDENCE','only exact measured checked-worker local synthetic profile')
 return raw,x
def identity(worker=WORKER,worker_sha=WORKER_SHA):
 raw=pinned(worker,worker_sha,16*1024*1024)
 need(raw[:4]==b'\x7fELF'and os.access(worker,os.X_OK),'E_ENGINE','actual frozen durable worker executable required')
def register(subs):
 s=subs.add_parser('durable-worker',help='explicit isolated checked local synthetic worker or immutable modern evidence read')
 p=s.add_subparsers(dest='durable_action',required=True)
 r=p.add_parser('run',help='explicit local synthetic execution; no ordinary runtime substitution')
 r.add_argument('--profile',choices=('checked-v1','checked-v2'),default='checked-v1',help='explicit separate worker; v1 remains default, no migration')
 r.add_argument('--grant-local-synthetic',action='store_true')
 r.add_argument('--catalog',type=Path,required=True);r.add_argument('--catalog-sha256',required=True)
 r.add_argument('--journal',type=Path,required=True);r.add_argument('--service',type=Path,required=True)
 r.add_argument('--script',type=Path,required=True,help='explicit checked synthetic host command array')
 r.add_argument('--initialize',action='store_true',help='new pair only; both files absent')
 o=p.add_parser('observe',help='read exact quiescent archived modern snapshot; never execute worker')
 o.add_argument('--profile',choices=('checked-v1','checked-v2'),default='checked-v1',help='explicit archived snapshot profile, never run')
 o.add_argument('--snapshot-dir',type=Path,required=True);o.add_argument('--manifest-sha256',required=True)
 o.add_argument('--catalog',type=Path,required=True);o.add_argument('--catalog-sha256',required=True)
def run(a, worker=WORKER, worker_sha=WORKER_SHA, profile=PROFILE):
 need(a.grant_local_synthetic,'E_FFI_DENIED','explicit --grant-local-synthetic is required; no execution or files created')
 raw,c=catalog(a.catalog,a.catalog_sha256);job=exact_file(a.script,4*1024*1024);x=json_exact(job)
 need(isinstance(x,list)and 0<=len(x)<=256 and all(isinstance(z,dict)and type(z.get('op'))is str and 'expect_error'not in z for z in x),'E_INPUT','bounded explicit command array (0..256), no test-only expected-error overrides')
 identity(worker,worker_sha)
 # Pass the exact hash-pinned catalog via a private copy; the actual worker
 # checks its catalog source/IR/goal and owns local pair paths/locks/admission.
 # Never supply fault-injection flags or permit source-authored host settings.
 with tempfile.TemporaryDirectory(prefix='bind-checked-durable-')as td:
  d=Path(td);cat=d/'catalog.json';cat.write_bytes(raw);cat.chmod(0o600)
  cmd=[str(worker),'--grant-local-synthetic','--catalog',str(cat),'--catalog-sha256',a.catalog_sha256,'--journal',str(a.journal.absolute()),'--service',str(a.service.absolute())]
  if a.initialize:cmd.append('--initialize')
  # No shell. Worker is the already verified actual machine executable.
  # A failed invocation is not an assertion that earlier committed work rolled
  # back; no automatic retry. Durable pair primitive locking stays in worker.
  out=d/'out';err=d/'err'
  try:
   with out.open('wb')as o,err.open('wb')as e:r=subprocess.run(cmd,input=job,stdout=o,stderr=e,timeout=90,env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8'})
  except subprocess.TimeoutExpired:return {'ok':False,'code':'E_TIMEOUT','error':'worker transport timed out; persisted synthetic pair outcome may already have changed; inspect with explicit report, do not auto-retry','catalog_sha256':a.catalog_sha256,'script_sha256':digest(job)},1
  identity(worker,worker_sha);stdout=exact_file(out,MAX_REPORT);stderr=exact_file(err,MAX_REPORT)
 provenance={'worker_sha256':worker_sha,'shared_compiler_profile_sha256':CORE_SHA,'catalog_sha256':a.catalog_sha256,'script_sha256':digest(job),'scope':'explicit local synthetic single-dispatcher durable worker; no remote effects; possible earlier local commits on failure'}
 if r.returncode==0:
  v=json_exact(stdout);need(not stderr and v.get('ok')is True and v.get('profile')==profile and v.get('provider')==PROVIDER and v.get('catalog_sha256')==a.catalog_sha256,'E_DURABLE_EVIDENCE','actual returned worker identity differs')
  return {'ok':True,'worker':v,'engine':provenance},0
 if r.returncode==1 and not stdout:
  v=json_exact(stderr);need(v.get('ok')is False,'E_RUNTIME','unexpected actual worker error response')
  return {'ok':False,'code':v.get('code','E_RUNTIME'),'error':v.get('message'),'worker':v,'engine':provenance},1
 return {'ok':False,'code':'E_RUNTIME','error':'worker process ended without verified result; local persisted state may have changed, no automatic retry','worker_exit':r.returncode,'engine':provenance},1
def open_db(path,expected):
 p=Path(path);need(not Path(str(p)+'-wal').exists()and not Path(str(p)+'-shm').exists(),'E_DURABLE_EVIDENCE','snapshot must be a quiescent backup, no WAL sidecars')
 pinned(p,expected,MAX_DB)
 d=sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 d.row_factory=sqlite3.Row;d.execute('PRAGMA query_only=ON');d.execute('PRAGMA trusted_schema=OFF')
 need(d.execute('PRAGMA integrity_check').fetchone()[0]=='ok','E_DURABLE_EVIDENCE','snapshot integrity check failed')
 return d
def rows(db,sql,args=(),decode=()):
 r=db.execute(sql,args).fetchmany(4097);need(len(r)<=4096,'E_RESOURCE','durable read-only row budget')
 result=[dict(x)for x in r]
 for x in result:
  for k in decode:
   if x[k]is not None:x[k]=json_exact(x[k])
 return result
def by(xs,fields):return sorted(xs,key=lambda x:tuple(str(x[k])for k in fields))
def equal_rows(a,b,keys,scope):
 need(by(a,keys)==by(b,keys),'E_DURABLE_EVIDENCE','archived report and '+scope+' backup differ')
def observe(a):
 d=a.snapshot_dir.resolve();mp=d/'manifest.json';m=json_exact(pinned(mp,a.manifest_sha256,65536))
 need(m.get('schema')=='bind.durable.checked-observation-v1'and m.get('worker_sha256')==WORKER_SHA and m.get('core_sha256')==CORE_SHA and m.get('catalog_sha256')==a.catalog_sha256,'E_DURABLE_EVIDENCE','only exact modern checked worker snapshot profile; old V1.1 requires durable-claim')
 raw,c=catalog(a.catalog,a.catalog_sha256);versions={}
 for i in c['versions']:
  v=i['version'];need(i['id']==sha(v)and i['id']not in versions and v['compiler_sha256']==CORE_SHA and v['goal_pin']==m['goal_pin'],'E_DURABLE_EVIDENCE','catalog version / old GoalPin identity differs');versions[i['id']]=v
 rp=d/'report.json';r=json_exact(pinned(rp,m['report_sha256'],MAX_REPORT))
 need(r.get('ok')is True and r.get('profile')==PROFILE and r.get('provider')==PROVIDER and r.get('catalog_sha256')==a.catalog_sha256 and len(r.get('results',[]))==2,'E_DURABLE_EVIDENCE','expected archived report + synthetic provider observation')
 v,pr=r['results'];root=v['root']['id'];jp=d/'journal.sqlite';pp=d/'provider.sqlite'
 need(not jp.samefile(pp),'E_DURABLE_EVIDENCE','independent physical backups required')
 j=open_db(jp,m['journal_sha256'])
 try:
  p=open_db(pp,m['provider_sha256'])
  try:
   need(rows(j,'SELECT * FROM roots WHERE id=?',(root,),('state','reconcile'))==[v['root']],'E_DURABLE_EVIDENCE','root backup differs')
   equal_rows(rows(j,'SELECT * FROM operations WHERE root=?',(root,),('payload',)),v['operations'],('root','op_key'),'operation')
   equal_rows(rows(j,'SELECT * FROM activation_receipts WHERE root=?',(root,),('goal_pin',)),v['activation_receipts'],('root','event_id'),'checked activation')
   equal_rows(rows(j,'SELECT * FROM published_versions',decode=('goal_pin',)),v['published_versions'],('id',),'published version')
   equal_rows(rows(j,'SELECT * FROM terminal_claims WHERE root=?',(root,),('identity','assertion')),v['terminal_claims'],('delivery_id',),'terminal claim')
   equal_rows(rows(j,'SELECT * FROM receipts WHERE root=?',(root,),('envelope',)),v['receipts'],('id',),'receipt')
   out=rows(j,'SELECT seq,time,name,value FROM outputs WHERE root=? ORDER BY seq',(root,),('value',))
   need([{k:x[k]for k in ('time','name','value')}for x in out]==v['outputs'],'E_DURABLE_EVIDENCE','output backup differs')
   for t in v['published_versions']+v['activation_receipts']:
    key=t.get('id',t.get('version'));need(key in versions and t['checked_ir_sha256']==versions[key]['checked_ir_sha256']and t['goal_pin']==versions[key]['goal_pin'],'E_DURABLE_EVIDENCE','actual historical activation/publication binding differs')
   equal_rows(rows(p,'SELECT * FROM requests',decode=('payload',)),pr['requests'],('id',),'provider request')
   effects=rows(p,'SELECT seq,key,payload,amount,request FROM effects ORDER BY seq',decode=('payload',))
   need(len(effects)==len(pr['debits'])and all(e['amount']==q['amount']and e['key']==q['key']and e['request']==q['request']and e['seq']==q['receipt']for e,q in zip(effects,pr['debits'])),'E_DURABLE_EVIDENCE','synthetic effect backup differs')
   opening=rows(p,"SELECT value FROM settings WHERE key='opening'")
   need(len(opening)==1 and int(opening[0]['value'])-sum(e['amount']for e in effects)==pr['balance'],'E_DURABLE_EVIDENCE','synthetic provider balance differs')
   deliveries={x['id']:x for x in rows(p,'SELECT * FROM deliveries',decode=('receipt',))}
   receipts={x['id']:x for x in v['receipts']}
   for claim in v['terminal_claims']:
    i=claim['delivery_id'];need(i in deliveries and i in receipts and deliveries[i]['receipt']==receipts[i]['envelope'],'E_DURABLE_EVIDENCE','local terminal claim and actual provider envelope differ')
   # No attempt to choose a terminal identity or independently infer
   # confirmed from timeout/queued receipt. Expose actual persisted facts.
   return {'ok':True,'value':{'schema':'bind.durable.checked-archived-observation-v1','profile':PROFILE,'scope':'pinned archive and selected actual read-only backup rows corroborated; not live execution, remote verification or new terminal decision','manifest_sha256':a.manifest_sha256,'catalog_sha256':a.catalog_sha256,'worker_sha256':WORKER_SHA,'goal_pin':m['goal_pin'],'report':r,'actual_root_output_sequence':out,'corroborated':['root','operations','activation_receipts','published_versions','terminal_claims','receipts','ordered_outputs','provider_requests','provider_effects','provider_balance'],'all_business_semantics_proven':False}},0
  finally:p.close()
 finally:
  j.close()
  for path,expected,limit in ((mp,a.manifest_sha256,65536),(rp,m['report_sha256'],MAX_REPORT),(jp,m['journal_sha256'],MAX_DB),(pp,m['provider_sha256'],MAX_DB),(a.catalog,a.catalog_sha256,8*1024*1024)):pinned(path,expected,limit)
def invoke(a):
 try:
  if a.profile=='checked-v2':
   from durable_worker_v2 import invoke as v2
   return v2(a)
  return run(a) if a.durable_action=='run' else observe(a)
 except (Error,ValueError,KeyError,TypeError,sqlite3.Error,OSError)as e:
  return {'ok':False,'code':getattr(e,'code','E_DURABLE_EVIDENCE'),'error':str(e)},1
