#!/usr/bin/env python3
"""Research-only, independently typed test observation on an explicit current521 Pin."""
import argparse,base64,gzip,hashlib,json,os,pathlib,runpy,stat,subprocess,sys
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
C=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
V='e174be73974f736edb131cbb611145906be5880e3d9d35ec8a6a92d712700468'
CLI='0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd'
OBS='0ab2a934da9ce66054f786575f6814f022fb710c0864d3a0c35d0523debde8d8'
FLOW='e05585b958830faa1058cb5a11661103db4839be6f389c95f9b6d6cab6e2a73b'
STRUCT='3709d1b92b913ebbc26f662b3281544deb19698fd9e74af149713c8f5c52a996'
ENV={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
def need(v,m):
 if not v:raise ValueError(m)
def strict(b):
 def pairs(rows):
  d={}
  for k,v in rows:need(k not in d,'duplicate field');d[k]=v
  return d
 return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def absolute(p):
 p=P(p);need(p.is_absolute()and p.resolve()==p,'exact canonical path required');return p
def cap(p,limit):
 p=absolute(p);fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 k=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and a.st_size<=limit and a.st_blocks*512<=max(limit,4096),'bounded regular single-link input')
  with os.fdopen(os.dup(fd),'rb')as f:b=f.read(limit+1)
  need(len(b)==a.st_size and k(a)==k(os.fstat(fd))==k(p.lstat())and p.resolve()==p,'captured bytes changed')
  return b,k(a)
 finally:os.close(fd)
def main(argv=None):
 a=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
 for k in ('context','locator','pin','target','case','output'):a.add_argument('--'+k,type=P,required=True)
 for k in ('target-sha256','case-sha256'):a.add_argument('--'+k,required=True)
 a.add_argument('--test-only',required=True,action='store_true')
 x=a.parse_args(argv);os.environ['PYTHONDONTWRITEBYTECODE']='1';captures={};records=[];archive=None;project=None;count=0;out=None
 def get(path,lim=65536,digest=None):
  p=absolute(path);q=cap(p,lim)
  need(digest is None or H(q[0])==digest,'captured expected SHA differs')
  if p in captures:need(captures[p]==(q,lim),'capture changed')
  else:
   need(q[1][:2] not in [v[0][1][:2]for v in captures.values()],'input inode alias')
   captures[p]=(q,lim)
  return q[0]
 def unchanged():need(all(cap(p,lim)==q for p,(q,lim)in captures.items()),'captured identity changed')
 def record(tag,raw,err=b'',rc=0):
  need(len(raw)<=2*1024*1024 and len(err)<=65536,'bounded receipt')
  row={'tag':tag,'rc':rc,'sha256':H(raw),'stderr_sha256':H(err),'raw_b64':base64.b64encode(raw).decode(),'stderr_b64':base64.b64encode(err).decode()};records.append(row)
  if archive:
   archive.write(C(row)+b'\n');archive.flush()
 def call(tag,cmd):
  z=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=120,env=ENV)
  record(tag,z.stdout,z.stderr,z.returncode);need(z.returncode==0 and not z.stderr,'actual '+tag+' refused: '+z.stdout[:512].decode(errors='replace'))
  q=strict(z.stdout);need(q.get('ok')is True,'actual '+tag+' unavailable');return q
 try:
  ctx=strict(get(x.context));need(type(ctx)is dict and set(ctx)=={'schema','repo','learning'}and ctx['schema']=='bindlang-source-local-context-v1','explicit path-only current521 context without implicit project')
  repo=absolute(ctx['repo']);learning=absolute(ctx['learning']);ver=repo/'v24/bind-current-learning/learn-current.py';vr=get(ver,1024*1024,V)
  info=call('original-versioned-tool-info',[sys.executable,'-I','-S','-B','-c',"import sys;raw=sys.argv[1];sys.argv=sys.argv[2:];exec(compile(raw,sys.argv[0],'exec'),{'__name__':'__main__','__file__':sys.argv[0],'__package__':None})",vr.decode(),ver,'--directory',learning,'tool-info'])
  need(info['source_aggregate']=='09323715f697dce7248789717c8419b815e7865ce937f5d059abb259f8370345' and info['public_commit']=='e74da824a14642047a4e4a0b4311345570f8056b'and info['official_install']is False and info['authority_granted']is False,'exact original combined learning identity')
  cli=absolute(info['bind_executable']);get(cli,2*1024*1024,CLI)
  loc=absolute(x.locator);pf=absolute(x.pin);lc=strict(get(loc));pin=strict(get(pf));policy_path=loc.parent/'policy.json';policyraw=get(policy_path,4*1024*1024,lc['policy_raw_sha256']);policy_doc=strict(policyraw);db=loc.parent/'program.sqlite';get(db,64*1024*1024)
  need(loc.name=='locator.json'and lc['schema']=='bind-local-source-development-locator-v1'and lc['store_id']==pin['store_id']and lc['official_workspace_compatible']is False,'exact normal accepted local authority')
  at=absolute(info['attestation']);need(str(at)==lc['local_build_attestation']and info['attestation_sha256']==lc['local_build_attestation_sha256'],'actual selected build differs from locator');get(at,65536,info['attestation_sha256']);core=at.parent/'bind-core';get(core,64*1024*1024,lc['core_sha256'])
  helper=repo/'v24/bind-structured-relation-research/structured_relation.py';srraw=get(helper,16384,STRUCT);sr={'__name__':'fixed_structured_relation','__file__':str(helper)};exec(compile(srraw,str(helper),'exec'),sr)
  targetraw=get(x.target,16384,x.target_sha256);doc=sr['load'](targetraw);it,rt=sr['prepare'](doc)
  case_raw=get(x.case,16384,x.case_sha256);case=strict(case_raw);need(type(case)is dict and set(case)=={'args','expected','reference'}and type(case['reference'])is str and 0<len(case['reference'])<=512,'explicit independent concrete expectation')
  sr['validate'](it,case['args']);sr['validate'](rt,case['expected']);need(doc['domain']['min_items']<=len(case['args']['ids'])<=doc['domain']['max_items'],'test outside independent explicit domain')
  need(all(q['args']!=case['args']for q in policy_doc['cases']),'test input already in approved concrete cases')
  obs_path=cli.parent/'source_local_impact.py';flow_path=cli.parent/'standard_ordinary_flow_query.py';get(obs_path,1024*1024,OBS);get(flow_path,1024*1024,FLOW)
  # Actual CLI read and same original locked Profile / Project identity.
  base=[cli,'project','source-local'];flags=['--locator',loc,'--local-pin',pf]
  first=call('original-authenticated-read',[*base,'read',*flags]);need(first['program']==pin and first['official_equivalence_claimed']is False,'actual current selected Pin differs')
  sys.path.insert(0,str(cli.parent));m=runpy.run_path(str(cli),run_name='original_local_loader');m['get_flat_project']()
  from flat_profile import FlatPolicy,Project,pin as project_pin,sha as digest,canon
  from source_local_locked import LocalProfile
  import source_local_impact as observer,standard_ordinary_flow_query as flow
  need(P(observer.__file__).resolve()==obs_path and P(flow.__file__).resolve()==flow_path,'active original observer differs')
  policy=FlatPolicy(policy_doc,lc['approved_spec_sha256']);profile=LocalProfile(policy,at,lc['local_build_attestation_sha256']);engine=profile.engine
  need(engine.core==core and engine.core_sha==lc['core_sha256']and digest(engine.pins)==lc['engine_pins_sha256'],'original locked engine differs')
  protected={v[0][1][:2] for v in captures.values()};flow.sidecar_state(db,protected)
  project=Project(db,policy,profile,readonly=True,create=False);version=project.db.execute('PRAGMA data_version').fetchone()[0]
  def watch():
   unchanged();profile.engine.verify_pins();need(project.readonly is True and project.db.execute('PRAGMA query_only').fetchone()==(1,) and project.db.execute('PRAGMA data_version').fetchone()[0]==version,'actual readonly current watcher changed');flow.sidecar_state(db,protected)
  policy.guard=watch;watch();snap=project.head(lc['store_id']);need(project_pin(snap)==pin and snap['source']==first['source']and snap['gate']==first['gate'],'authenticated original snapshot differs')
  anchored=lc['program'];initial=project.historical(anchored['store_id'],anchored['revision'],anchored['snapshot_sha256']);need(project_pin(initial)==anchored and digest(initial['gate'])==lc['gate_sha256'],'original locator initial Gate differs')
  g=snap['gate'];ck=g['checked'];rev=pin['revision'];entry=ck['entry'];need(g['status']=='tested'and g['not_all_inputs_proved']is True and g['pins']==engine.pins==snap['engine_pins'] and g['spec_sha']==policy.hash and g['program_sha']==digest(snap['source']),'exact accepted evidence required')
  need(ck['returns']==rt and ck['ports']==[{'id':'ids','type':it['record']['ids']}] and ck['type_params']==[] and ck['effect_mask']==0 and ck['may_pause']is False and ck['requires_atomic']is False and ck['independent_transport_verified'] is True,'bounded typed pure entry required')
  o=absolute(x.output);need(not os.path.lexists(o)and o.parent.is_dir() and not any(o.is_relative_to(q)for q in (repo,learning,loc.parent,pf.parent,at.parent,x.target.parent,x.case.parent)),'new external output directory required')
  o.mkdir(mode=0o700);out=o;oid=(o.stat().st_dev,o.stat().st_ino);archive=gzip.open(o/'receipts.jsonl.gz','xb',compresslevel=9)
  for row in records:archive.write(C(row)+b'\n')
  archive.flush()
  def out_watch():watch();need(o.resolve()==o and (o.stat().st_dev,o.stat().st_ino)==oid,'output identity changed')
  out_watch();temp=o/'checked-ir.json';transport,wire,ih,_=observer.prepare_observation(engine,snap['source'],rev,ck['checked_ir_sha256'],temp,entry);need(digest(transport)==g['transport_source_sha256'] and ih==ck['checked_ir_sha256'],'actual original accepted pure transport differs')
  wire_raw=wire.read_bytes();need(H(wire_raw)==ih,'checked temporary bytes differ');record('actual-original-checked-ir',wire_raw);out_watch()
  args=o/'args.json';args.write_bytes(canon(case['args']));record('independent-case',case_raw);record('independent-target',targetraw);record('args',args.read_bytes());out_watch()
  src=call('original-source-run',[*base,'run',*flags,'--args-file',args]);count+=1;out_watch();need(src['program']==pin and src['host_granted']is False,'actual original current run differs')
  y=observer.ir_call(engine,'run-ir',wire,ih,rev,case['args']);count+=1;record('original-independent-ir-run',canon(y));out_watch()
  z=src['core'];observer.pure_receipt(z,ih,rev,entry);observer.pure_receipt(y,ih,rev,entry)
  need(y['ok']and z['source_sha256']==digest(transport) and z['source_kind']=='bundle_source'and y['source_kind']=='checked_ir_only'and canon(z['value'])==canon(y['value'])and z['steps']==y['steps']and all(q['host_admission']['default_deny']is True and q['host_admission']['profiles']==[]for q in (z,y)),'actual paired pure result/steps differ')
  m=sr['observe'](doc,case['args'],z['value']);n=sr['observe'](doc,case['args'],y['value']);need(m==n,'independent relation observation differs')
  final=call('reconfirm-original-current-read',[*base,'read',*flags]);need(final==first and project_pin(project.head(lc['store_id']))==pin,'original current read changed');out_watch()
  status='UNKNOWN'if m['status']=='UNKNOWN'else 'CONFLICT'if m['status']=='CONFLICT'or canon(z['value'])!=canon(case['expected'])else'MATCH'
  result={'ok':True,'status':status,'program':pin,'checked_ir_sha256':ih,'actual_test_only_executions':count,'actual_value':z['value'],'independent_expected':case['expected'],'steps':z['steps'],'structured_observation':m,'target_sha256':H(targetraw),'case_sha256':H(case_raw),'authority_unchanged':True,'host_granted':False,'approval_granted':False,'gate':False,'not_all_inputs_proved':True}
  record('summary',C(result));(out/'summary.json').write_bytes(C(result));print(C(result).decode());return 0 if status=='MATCH'else 2
 except Exception as e:
  result={'ok':False,'status':'UNKNOWN','reason':str(e),'actual_test_only_executions':count,'approval_granted':False,'gate':False}
  if archive:record('refusal',C(result))
  print(C(result).decode());return 2
 finally:
  if archive:archive.close()
  if project:project.close()
if __name__=='__main__':raise SystemExit(main())
