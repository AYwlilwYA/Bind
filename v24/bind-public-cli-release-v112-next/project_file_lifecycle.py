"""Explicit current approved finite file test on isolated lifecycle successor.

Original accepted Project/engine remains authoritative; diagnostic executes
only in temporary private output, not user's live output, grants no authority.
"""
import hashlib,json,os,pathlib,shutil,stat,subprocess,tempfile
from project_file_recipe import need,read,sha,canon,load,write
PROFILE='standard-0.1-workbench-direct-file-locked'
CORE='304d74ecca336586a07d9cdb972bcc51a7ce66afee69b04ccd3b3fff0ec01c66'
CANDIDATE='bind-v138-file-lifecycle-observation/bind-core-file-lifecycle'
CANDIDATE_SHA='c40a61212039e19f40644b921552e4e916d2e61559bf5f9b5b897bcdb5d2668c'
RENDER='bind-v138-file-lifecycle-observation/render_file_lifecycle.py'
RENDER_SHA='95fd6cd28e26bb1d4acec0536f039b56993a9fa9b56a4a2312bf694a733f19c4'
FILE_ENGINE_SHA='de789ac0c70433f5fd1a2c06a12e93e7713d6860050445e5784dbce1c6df97d3'
FILE_SOURCE_SHA='a7f635d02fd906a54b01dfdca693c7ecde51e9ab589a8be592cda6563a6fcf01'
def stat_key(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def file_guard(path,limit=64*1024*1024):
 p=pathlib.Path(path);need(p.is_absolute()and p.resolve()==p,'E_PIN','exact regular non-symlink local file required')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_size<=limit,'E_RESOURCE','bounded regular authority component required')
  with os.fdopen(fd,'rb',closefd=False)as f:h=hashlib.file_digest(f,'sha256').hexdigest()
  b=os.fstat(fd);need(stat_key(a)==stat_key(b)==stat_key(p.stat())and p.resolve()==p,'E_STALE','authority component changed during read')
  return (stat_key(a),h)
 finally:os.close(fd)
def db_guard(path):
 p=pathlib.Path(path);need(p.resolve()==p and p.is_file(),'E_PIN','regular original database path required')
 # Original read verifies contents; cheap database/WAL identity adds fail-closed
 # replacement detection. SHM changes read marks on normal readonly access.
 def identity(q):
  if not os.path.lexists(q):return None
  s=q.lstat();need(stat.S_ISREG(s.st_mode),'E_PIN','regular local database component required');return stat_key(s)
 return identity(p),identity(pathlib.Path(str(p)+'-wal'))
def installed(root,cli):
 root=pathlib.Path(root);m=read(cli.parent/'PACK-MANIFEST.json');out=[]
 for rel,h,mode in ((CANDIDATE,CANDIDATE_SHA,0o755),(RENDER,RENDER_SHA,0o644)):
  p=root/rel;r=m['files'].get(rel,{});g=file_guard(p)
  need(g[1]==h==r.get('sha256')and r.get('bytes')==g[0][3]and r.get('mode')==oct(mode)and stat.S_IMODE(g[0][2])==mode,'E_ENGINE','exact installed lifecycle component differs')
  out.append(p)
 return tuple(out)
def subprocess_receipt(core,transport,*,mode,revision,args,inp,out,budget,expected):
 opts=[str(core),'run'if mode=='source'else'run-ir',str(transport),'--expect-source-sha'if mode=='source'else'--expect-ir-sha',expected,'--revision',str(revision),'--args-file',str(args),'--budget',str(budget),'--allow-host','stdlib-stream','--stdlib-input',str(inp),'--stdlib-output',str(out),'--file-lifecycle-evidence']
 # Bounded runtime emitter (2048 lifecycle events; original finite policy);
 # still reject unexpectedly oversized transport rather than projecting it.
 try:r=subprocess.run(opts,capture_output=True,timeout=180)
 except subprocess.TimeoutExpired:need(False,'E_RESOURCE','detached diagnostic timed out; no live output or automatic retry')
 need(r.returncode==0 and len(r.stdout)<=1024*1024,'E_ENGINE','candidate diagnostic failed or oversized; no diagnostic publication')
 try:
  def pairs(items):
   d={}
   for k,v in items:need(k not in d,'E_ENGINE','ambiguous candidate receipt');d[k]=v
   return d
  x=json.loads(r.stdout,object_pairs_hook=pairs)
 except ValueError:need(False,'E_ENGINE','malformed candidate receipt')
 need(type(x)is dict and x.get('ok')is True,'E_ENGINE','candidate did not return a typed value')
 return x,hashlib.sha256(r.stdout).hexdigest()
def invoke(a,root,cli,A,*,Workspace,exact_config,read_json):
 need(Workspace is not None and exact_config is not None and read_json is not None,'E_SCOPE','original current Project dispatch required')
 need(a.grant=='stdlib-stream','E_FFI_DENIED','explicit existing single-stream grant required')
 d=a.directory.absolute();need(d.is_dir()and d.resolve()==d and not d.is_relative_to(root),'E_INPUT','ordinary local project directory outside installed kit required')
 workspace=d/'workspace.json';pinfile=(a.pin or d/'pin.json').absolute()
 dest=a.evidence.absolute();need(dest.parent.is_dir()and dest.parent.resolve()==dest.parent and not dest.is_relative_to(root)and not os.path.lexists(dest),'E_OUTPUT','new diagnostic evidence directory outside installed kit required')
 # No host endpoint access yet. Authenticate original accepted scope.
 core,render=installed(root,cli)
 fixed=[workspace,pinfile,cli,cli.parent/'PACK-MANIFEST.json',core,render,pathlib.Path(__file__).resolve(),cli.parent/'standard_file_project.py',cli.parent/'standard_file_source.py']
 need(file_guard(fixed[-2])[1]==FILE_ENGINE_SHA and file_guard(fixed[-1])[1]==FILE_SOURCE_SHA,'E_ENGINE','original exact file components required')
 cfg=exact_config(workspace);pin=read_json(pinfile)
 need(cfg.get('kind')=='flat'and cfg.get('edit_profile')==PROFILE and cfg.get('core_sha256')==CORE and not cfg.get('frozen_head_sha256'),'E_SCOPE','exact current original file-locked workspace only')
 fixed.extend((cfg['policy'],cfg['core'],pathlib.Path(A.__file__).resolve(),cli.parent/'project_file_recipe.py',cli.parent/'project_quickstart.py'))
 before={str(p):file_guard(p)for p in fixed}
 db_before=db_guard(cfg['database'])
 def check_guards():
  need({str(p):file_guard(p)for p in fixed}==before and db_guard(cfg['database'])==db_before and exact_config(workspace)==cfg and read_json(pinfile)==pin,'E_STALE','original authority or diagnostic component changed')
 ws=Workspace(cfg,write=False,local_query_current=True)
 try:
  s=ws.read(pin,False);eng=ws.impl.engine
  import standard_file_project as f
  need(type(ws.impl.profile)is f.Profile and type(eng)is f.Engine and eng.core_sha==CORE and eng.policy.hash==s['approved_spec_sha']==cfg['approved_spec_sha256'],'E_PIN','exact original accepted file project/engine/policy required')
  eng.verify_pins();scope=eng.policy.execution;g=s['gate'];need(scope['grant']==a.grant,'E_FFI_DENIED','grant differs from original approved scope')
  cs=[c for c in eng.policy.doc['cases']if c['id']==a.case];need(len(cs)==1,'E_POLICY','exact independently approved finite case required')
  case=cs[0];row=scope['cases'][case['id']];inp=A.approved_input_snapshot(a.input,row['input_hex'])
  # Original engine preflight, no user endpoints and no fresh old Gate.
  p=eng.prepare(s['source'],s['revision']);need(p['check']==g['checked']and p['projection']==g['projection']and p['check']['checked_ir_sha256']==sha(p['ir']),'E_PIN','original current checked source differs from accepted receipt')
  w=eng.lower(s['source']);need(sha(w)==p['transport_source_sha256']and p['projection']['source_sha256']==pin['source_sha256'],'E_PIN','original authority source/transport identity differs')
  old=[z for z in g['cases']if z['id']==case['id']];need(len(old)==1,'E_PIN','original accepted case receipt missing or ambiguous');old=old[0]
  check_guards()
  renderer=load(render,'bind_file_lifecycle_offline_inspector');need(pathlib.Path(renderer.__file__).resolve()==render,'E_ENGINE','exact lifecycle projection module required')
  runs=[]
  with tempfile.TemporaryDirectory(prefix='bind-file-diagnostic-private-')as td:
   t=pathlib.Path(td);source=t/'source.json';wire=t/'checked.json';source_bytes,wire_bytes=canon(w),canon(p['ir']);need(len(source_bytes)+len(wire_bytes)+len(inp)*2+len(canon(case['args']))*2<=1536*1024,'E_RESOURCE','bounded diagnostic private transport');source.write_bytes(source_bytes);wire.write_bytes(wire_bytes)
   for mode in ('source','ir'):
    check_guards();q=t/mode;q.mkdir(mode=0o700);i=q/'input';i.write_bytes(inp);arg=q/'args.json';arg.write_bytes(canon(case['args']));out=q/'private-output'
    x,receipt_sha=subprocess_receipt(core,source if mode=='source'else wire,mode=mode,revision=s['revision'],args=arg,inp=i,out=out,budget=row['budget'],expected=sha(w)if mode=='source'else sha(p['ir']))
    identity=x.get('source_sha256')==sha(w)if mode=='source'else x.get('checked_ir_raw_sha256')==sha(p['ir'])
    need(identity and x.get('checked_ir_sha256')==sha(p['ir'])and x.get('revision')==s['revision']and x.get('entry')==case['entry']and x.get('mode')=='interpreted'and x.get('independent_transport_verified')is True,'E_PIN','candidate actual source/IR identity differs')
    need(x.get('value')==case['expected']and x.get('steps')==old['actual']['steps']and x.get('atomic_output')==old['actual']['atomic_output'] and i.read_bytes()==inp,'E_VALIDATOR','diagnostic actual independent case/host receipt differs')
    output_hex=row['output_hex'];actual_output=None
    if output_hex is None:need(not os.path.lexists(out),'E_VALIDATOR','unexpected private output on independent error case')
    else:actual_output=A.approved_input_snapshot(out,output_hex)
    inspection=renderer.summarize(x)
    runs.append({'mode':mode,'candidate_stdout_sha256':receipt_sha,'actual_checked_ir_sha256':sha(p['ir']),'actual_result_sha256':sha(x['value']),'expected_result_sha256':sha(case['expected']),'actual_private_output_sha256':None if actual_output is None else hashlib.sha256(actual_output).hexdigest(),'actual_host_receipt':x['atomic_output'],'actual_steps':x['steps'],'actual_owned_runtime_observation':'captured_here_from_pinned_candidate_process','inspection':inspection})
   need(runs[0]['inspection']==runs[1]['inspection']and runs[0]['actual_private_output_sha256']==runs[1]['actual_private_output_sha256'],'E_VALIDATOR','candidate source and independent IR lifecycle differ')
  # Private output gone; validate original exact head/engine before any report.
  check_guards();z=ws.read(pin,False);need(z==s,'E_STALE','original current accepted snapshot changed during diagnosis');eng.verify_pins();check_guards()
  report={'ok':True,'schema':'bind.project-file-lifecycle-report-v1','program':pin,'original_approved_spec_sha256':eng.policy.hash,'original_checked_ir_sha256':sha(p['ir']),'original_stored_gate_case_count':len(g['cases']),'original_full_gate_reexecuted':False,'selected_case':case['id'],'explicit_grant':a.grant,'candidate_interpreter_sha256':CANDIDATE_SHA,'input_snapshot_sha256':hashlib.sha256(inp).hexdigest(),'actual_modes':runs,'old_authority_mutated':False,'live_business_output_published':False,'private_output_compared_and_removed':True,'scope':'actual local candidate diagnostic, not original live run, new approval, external attestation, or general resource leak proof; offline imported receipts remain unverified'}
  from project_quickstart import exclusive_publish
  stage=pathlib.Path(tempfile.mkdtemp(prefix='.bind-file-diagnostic-',dir=dest.parent));published=False
  try:
   need(len(canon(report))<=512*1024,'E_RESOURCE','bounded diagnostic report; no partial publication')
   write(stage/'report.json',report)
   for r in runs:
    # Pure renderer remains offline-untrusted; this call's provenance is
    # bound to the actual local child above, not inferred from file content.
    dot=renderer.to_dot(r['inspection']).replace('UNVERIFIED SUPPLIED RECEIPT | reported events only','Actual pinned local diagnostic process | offline reload unverified')
    need(len(dot.encode('utf-8'))<=256*1024,'E_RESOURCE','bounded diagnostic timeline')
    (stage/(r['mode']+'.dot')).write_text(dot,encoding='utf-8')
   check_guards();need(not os.path.lexists(dest),'E_OUTPUT','diagnostic destination already exists')
   exclusive_publish(stage,dest);published=True
  finally:
   if not published and stage.exists():shutil.rmtree(stage)
  return {'ok':True,'schema':report['schema'],'program':pin,'selected_case':case['id'],'candidate_interpreter_sha256':CANDIDATE_SHA,'report_sha256':sha(report),'actual_modes':runs,'live_business_output_published':False,'original_full_gate_reexecuted':False,'evidence_created':True}
 finally:ws.close()
