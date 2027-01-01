"""Accepted ordinary pure schema1 LLVM object from actual current ProgramPin.
No Store writes, source rewriting, generated application C, or new authority.
"""
from pathlib import Path
import ctypes,hashlib,json,os,re,stat,struct,subprocess,sys,tempfile
CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
TARGET_PIN='8e40363da3c837532b31482c9e2c4a6ecc6da9931086fcf86d9f4395c011ab07'
LOWER_PIN='50fc28f98316c16cde35872934e47fc9cf93fcd0a50c28411ef3101492440d2d'
TEST_PIN='77fd5cde19862bb030b3ab04d00bf038423c5fdd864b8e74228cf0029baff73f'
FLOW_PIN='e05585b958830faa1058cb5a11661103db4839be6f389c95f9b6d6cab6e2a73b'
CORE_REL='bind-v37-flow-fix/bind-core-flow-fix'
PROFILE='standard-0.1-workbench-direct-graph-move'
M=1<<20
class Refusal(ValueError):
 def __init__(self,code,msg):super().__init__(msg);self.code=code
def need(x,code,msg):
 if not x:raise Refusal(code,msg)
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def h(b):return hashlib.sha256(b).hexdigest()
def sha(x):return h(canon(x))
def capture(path,limit=4*M):
 p=Path(path).absolute();need(p.resolve()==p,'E_PIN','exact regular local file required')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and 0<a.st_size<=limit,'E_RESOURCE','bounded regular file required')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(limit+1)
  ident=lambda z:(z.st_dev,z.st_ino,z.st_mode,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
  need(len(b)==a.st_size and ident(a)==ident(os.fstat(fd))==ident(p.lstat())and p.resolve()==p,'E_STALE','file identity changed')
  return b,ident(a)
 finally:os.close(fd)
def read(path,limit=32*M):return json.loads(capture(path,limit)[0])
def call(argv,work,timeout=300):
 try:z=subprocess.run(list(map(str,argv)),cwd=work,env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','HOME':str(work),'TMPDIR':str(work),'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,timeout=timeout)
 except subprocess.TimeoutExpired:raise Refusal('E_TIMEOUT','original pure product compiler/verification timed out; no artifact published')
 need(len(z.stdout)<=32*M and len(z.stderr)<=M,'E_RESOURCE','bounded actual receipt')
 try:r=json.loads(z.stdout)
 except (ValueError,UnicodeError)as e:raise Refusal('E_ENGINE','actual compiler/test returned no valid JSON: '+z.stderr.decode(errors='replace')[-1024:])from e
 need(type(r)is dict and type(r.get('ok'))is bool and (z.returncode==0)==r['ok'],'E_ENGINE','original subprocess return status differs')
 if not r['ok']:raise Refusal(r.get('code','E_TARGET_UNSUPPORTED'),r.get('error',r.get('message','original compiler refused')))
 return r
def compile(a,result,q,workspace,*,Workspace,exact_config,read_json,publish_files):
 w=None;attempted=False;published=False
 try:
  need(all(x is not None for x in (Workspace,exact_config,read_json,publish_files)),'E_ENGINE','actual exact original authority and publisher required')
  need(not a.single_image and a.target=='freestanding-object' and a.optimization in ('0','1','2','3','s') and not a.cabi_export and a.cabi_fuel is None,'E_INPUT','explicit freestanding-object -O level, no other native target options')
  level='O'+a.optimization
  root=Path(result['root']).resolve();entry=Path(result['current_cli']);here=entry.parent
  out=a.output.absolute();manifest=(a.manifest or Path(str(out)+'.manifest.json')).absolute()
  dest=(out,manifest);need(out.suffix=='.o' and out!=manifest,'E_OUTPUT','new distinct native .o and manifest required')
  parents={}
  for p in dest:
   need(p.parent.is_dir()and p.parent.resolve()==p.parent and not p.is_relative_to(root)and not os.path.lexists(p),'E_OUTPUT','new exact output path outside installed kit; no overwrite: '+str(p));z=p.parent.stat();parents[p.parent]=(z.st_dev,z.st_ino,z.st_mode)
  def guard_out():
   for p,z in parents.items():
    a=p.stat();need(p.resolve()==p and (a.st_dev,a.st_ino,a.st_mode)==z,'E_OUTPUT','output parent changed')
   need(not any(os.path.lexists(p)for p in dest),'E_OUTPUT','output appeared; no overwrite')
  helper=Path(__file__).resolve();target=q.verified_pack_file(root,str(entry),str((here/'ordinary_llvm_compile.py').relative_to(root)))
  need(h(target.read_bytes())==TARGET_PIN and q.verified_pack_file(root,str(entry),str(helper.relative_to(root)))==helper,'E_ENGINE','exact original LLVM compiler and project adapter')
  import ordinary_llvm_compile as llvm
  need(Path(llvm.__file__).resolve()==target,'E_ENGINE','exact original LLVM adapter import')
  testpath=q.verified_pack_file(root,str(entry),str((here/'project_freestanding.py').relative_to(root)))
  need(h(testpath.read_bytes())==TEST_PIN,'E_ENGINE','exact original native Gate caller')
  import project_freestanding as test
  need(Path(test.__file__).resolve()==testpath and test.FUEL==15_000_000,'E_ENGINE','exact original native Gate caller import and fuel')
  flowpath=q.verified_pack_file(root,str(entry),str((here/'standard_ordinary_flow_query.py').relative_to(root)))
  need(h(flowpath.read_bytes())==FLOW_PIN,'E_ENGINE','exact current pre-open and readonly flow authority checks')
  import standard_ordinary_flow_query as flow
  need(Path(flow.__file__).resolve()==flowpath,'E_ENGINE','exact original flow helper imported')
  root_dir=lambda p:(p.stat().st_dev,p.stat().st_ino,p.stat().st_mode)
  need(root.resolve()==root and here.resolve()==here and entry.resolve()==entry,'E_ENGINE','canonical installed root/entry required')
  identities={p:root_dir(p)for p in (root,here)}
  pack=here/'PACK-MANIFEST.json';core=root/CORE_REL
  installed={p:flow.stamp(p,64*M if p==pack else 32*M)for p in (pack,entry,core,flowpath,target,helper)}
  need(installed[core][0]==CORE and installed[entry][0]==result['entry_sha256'] and installed[flowpath][0]==FLOW_PIN and installed[target][0]==TARGET_PIN,'E_ENGINE','exact installed root/entry/core/component bytes')
  need(q.verified_pack_file(root,str(entry),CORE_REL)==core,'E_ENGINE','exact checked core in current manifest')
  verifier='llvm_ordinary_schema1_o0_stack.py' if level=='O0' else 'llvm_signed_i64_optimized_stack.py'
  pins={llvm.PY:llvm.PY_SHA,llvm.LLVM:llvm.LLVM_SHA,here/'llvm_build_one.py':'b0a584c14fc2dcc7233f60385f2c615a9a8a97c71cf2ed9726ade72bd94dfec3',
   here/'llvm_lower_ordinary_i64_schema1.py':LOWER_PIN,here/'llvm_call_dag_elf.py':'8b2c60767990b0056f51c126f2626305149872e102387b45e54d552317494d4d',
   root/'bind-native-scalar-next/src/abi64.py':llvm.ABI_SHA,root/'bind-native-scalar-next/src/legacy_admission.py':'2d9e774eddbda0784710c0250f36cdb0a95abe6070e877f53507b535d8ef0b5f',
   root/'bind-freestanding-i386-probe/src/i386.py':'ffcccc3fc779c729c2b44d8ceef1d0eb38bed7f0937ad5858883b92a2ac0fd36',
   Path('/usr/bin/x86_64-linux-gnu-objdump'):'96afb8521834982d0e711b5d6e9785252bf82129fb0106b93a6bd54d83fae11f',
   testpath:TEST_PIN,**{Path(k):v for k,v in test.TOOLS.items()}}
  if level=='O0':pins[here/verifier]='0fc6bbdedaf61233bce9fc3a405640a3ee4cb06fa2c7bc129cba579be68f5a0e'
  else:pins.update({here/verifier:'6be422b227360219291a85d5ac52c9ed8fc5488af4229410636349068fd52d80',here/'machine_cfg.py':'47ae456df7c9307f3cc6e5f4c17f63c0b3fbe822e4306fdd39d043325030eeb8',here/'machine_facts.py':'7f9f3fce942e1a0ea20fe630ee9bf86ec860c3b61e4db29172f434a8d900fc75'})
  # Original linker tools may be symlink entry paths; preserve the original exact tool content
  # pins and capture their resolved identity independently (no substitution).
  toolaliases={p:p.resolve() for p in pins if not p.is_relative_to(root)}
  installmap=json.loads(pack.read_bytes())['files'];opt={}
  for p,digest in pins.items():
   z=toolaliases.get(p,p);need(z.is_absolute() and z.resolve()==z,'E_ENGINE','exact canonical optimizer component')
   if p.is_relative_to(root):
    rec=installmap.get(str(p.relative_to(root)),{});need(rec.get('sha256')==digest and rec.get('bytes')==p.stat().st_size and rec.get('mode')==oct(stat.S_IMODE(p.stat().st_mode)),'E_ENGINE','selected optimizer member differs')
   opt[p]=(z,llvm.capture(z,160*M,need,digest,keep=False)[1])
  def optimizer_guard():
   need(all(p.resolve()==z and llvm.capture(z,160*M,need,pins[p],keep=False)[1]==identity for p,(z,identity)in opt.items()),'E_STALE','optimizer/tool component changed')
  optimizer_guard()
  wp=flow.external(Path(workspace).absolute());ppin=flow.external(Path(a.pin).absolute())
  wc=flow.guard.capture_input(wp);pc=flow.guard.capture_input(ppin);rawcfg=wc['doc'];pin=pc['doc'];flow.guard.pin_shape(pin)
  need(len(pin['store_id'].encode())<=128 and pin['revision']<2**63,'E_PIN','bounded exact current ProgramPin')
  cfg=exact_config(wp)
  need(cfg.get('kind')=='flat'and cfg.get('edit_profile')==PROFILE and cfg.get('core_sha256')==CORE and cfg.get('writable')is True and not cfg.get('frozen_head_sha256') and cfg['store_id']==pin['store_id'] and cfg['core']==core,'E_SCOPE','exact current ordinary GraphMove pure project; no alternate/locked/history authority')
  need(set(rawcfg)=={'schema','kind','database','policy','store_id','writable','approved_spec_sha256','core','core_sha256','edit_profile'},'E_SCOPE','exact ordinary GraphMove locator without additional authority flags')
  for field in ('database','policy','core'):
   p=wp.parent/Path(rawcfg[field]);need(p.is_absolute() and p.resolve()==p and p==cfg[field],'E_INPUT','canonical exact authority config reference')
  db=flow.external(cfg['database']);policyfile=flow.external(cfg['policy'])
  pol=flow.guard.capture(policyfile,4*M)
  need(sha(pol['doc'])==cfg['approved_spec_sha256'],'E_POLICY','exact independent policy')
  ps=(wp,ppin,db,policyfile);inputs={p:flow.stamp(p,64*M if p==db else 4*M)for p in ps}
  protected={v[1][:2]for v in inputs.values()}
  need(len(protected)==4 and not (protected & ({v[1][:2]for v in installed.values()}|{v[1][0][:2]for v in opt.values()})),'E_INPUT','distinct authority files outside installed kit')
  prohibited=set(ps)|{Path(str(db)+'-'+x)for x in ('wal','shm','journal')}
  need(not set(dest)&prohibited,'E_OUTPUT','no output at an authority input or SQLite sidecar path')
  sync=[]
  def sync_guard(label):sync.append({'phase':label,**flow.sidecar_state(db,protected)})
  def input_guard():
   need(all(flow.stamp(p,64*M if p==db else 4*M)==v for p,v in inputs.items()) and exact_config(wp)==cfg and flow.guard.capture_input(wp)==wc and flow.guard.capture_input(ppin)==pc and flow.guard.capture(policyfile,4*M)==pol,'E_STALE','exact full authority input stamp changed')
   need(all(p.resolve()==p and root_dir(p)==z for p,z in identities.items()) and all(flow.stamp(p,64*M if p==pack else 32*M)==v for p,v in installed.items()),'E_STALE','installed root/entry/core/pack/component identity changed');optimizer_guard()
  input_guard();sync_guard('before_open')
  w=Workspace(cfg,write=False,local_query_current=True);eng=w.impl.profile.engine;policy=w.impl.policy
  sync_guard('after_open');s,data_version=flow.read_current(w,pin,cfg['approved_spec_sha256']);sync_guard('after_read_transaction')
  need(eng.core==core and policy.hash==cfg['approved_spec_sha256'],'E_PIN','exact authority core and policy')
  source=s['source'];need(sha(source)==pin['source_sha256']and eng.core_sha==CORE and policy.doc.get('ordinary_rule_pins')is None and 'execution'not in policy.doc and source.get('schema')=='bind-standard-bundle-v0.1'and source.get('port_encoding')=='direct-static-v1'and source.get('invoke_encoding')=='named-callable-compat-v1'and source.get('types')=={}and source.get('role_scope')==[]and not source.get('constraints')and 'library_lock_provenance'not in s['relation_report'],'E_SCOPE','ordinary pure canonical standalone graph only')
  root0=source['entry'];rootid=root0['package']+'@'+root0['version']+'::'+root0['def']
  need(type(source['packages'])is list and len(source['packages'])==1 and source['packages'][0]['id']==root0['package'] and source['packages'][0]['version']==root0['version'] and not any(pac.get('imports')or any(m.get('imports')for m in pac.get('modules',{}).values())for pac in source['packages']),'E_SCOPE','one exact standalone package, no host/provider imports or foreign package graph')
  import standard_direct_large as direct
  defs=direct.defs_raw(source);need(rootid in defs,'E_PIN','exact original primary definition')
  def guard(label):
   eng.verify_pins();input_guard();sync_guard(label+'_before_read')
   snap,version=flow.read_current(w,pin,cfg['approved_spec_sha256'])
   need(snap==s and version==data_version and w.impl.db.execute('PRAGMA data_version').fetchone()==data_version,'E_STALE','original current authority/data version changed')
   sync_guard(label+'_after_read');input_guard()
   fresh,rc=q.locate(root,cli=entry);need(rc==0 and fresh==result,'E_STALE','selected installed CLI changed')
   need(h(target.read_bytes())==TARGET_PIN and q.verified_pack_file(root,str(entry),str(helper.relative_to(root)))==helper,'E_ENGINE','exact target adapter changed')
  guard('before_gate');prepared=eng.prepare(source,pin['revision']);gate=eng.verify(source,prepared)
  need(sha(gate)==sha(s['gate']) and gate['spec_sha']==policy.hash,'E_GATE','fresh original complete Gate differs')
  transport=eng.lower(source);tr=eng.call(transport,pin['revision'],'translate');ir=tr['ir'];ih=sha(ir);ck=gate['checked'];need(sha(transport)==tr['source_sha256']==gate['transport_source_sha256']==ck['source_sha256'] and tr['checked_ir_sha256']==ck['checked_ir_sha256']==ih and tr['resolved_graph_sha256']==ck['resolved_graph_sha256']and tr['independent_transport_verified']is True,'E_PIN','exact accepted original checked IR differs')
  need(type(ir.get('schema'))is int and ir['schema']==1 and set(ir)=={'schema','entry','functions','imports'} and ir['imports']==[] and len(canon(ir))<=M,'E_SCOPE','first ordinary LLVM optimizer requires actual pure checked schema1 within 1 MiB; no alternate backend or schema conversion')
  fs=ir['functions'];need(1<=len(fs)<=5 and {f['id']for f in fs}==set(defs) and type(ir['entry'])is int and 0<=ir['entry']<len(fs) and fs[ir['entry']]['id']==rootid and sum(len(f['code'])for f in fs)<=1024,'E_SCOPE','bounded exact complete checked single-package scalar DAG')
  rf=fs[ir['entry']];ports=[p['id']for p in rf['ports']];rawports=defs[rootid]['ports']
  need(1<=len(ports)<=4 and rf['returns']==defs[rootid]['returns']=='i64' and all(p['type']=='i64'for p in rf['ports']) and {p['abi_name']:p['type']for p in rawports.values()}=={p['id']:p['type']for p in rf['ports']} and len(rawports)==len(ports),'E_SCOPE','exact signed i64 checked stable port carrier signature')
  symbol='bind_'+h(rootid.encode())[:24]
  cases=policy.doc['cases'];need(1<=len(cases)<=256 and len(gate['cases'])==len(cases)and all(c['entry']==rootid for c in cases),'E_SCOPE','every original independent case must target the accepted primary root')
  with tempfile.TemporaryDirectory(prefix='bind-project-llvm-')as td:
   work=Path(td).resolve();need(not work.is_relative_to(root) and not work.is_relative_to(db.parent),'E_SCOPE','external private optimizer scratch only');stage_id=root_dir(work)
   need(stat.S_IMODE(stage_id[2])==0o700 and work.stat().st_uid==os.geteuid(),'E_SCOPE','owned private optimizer stage')
   ip=work/'checked.json';ip.write_bytes(canon(ir))
   def run(argv,verification=False,cap=4*M):
    rc,b,e=llvm.child(argv,work,need,verification=verification,cap=cap)
    need(rc==0 and not e,'E_TARGET_UNSUPPORTED','exact original checked compiler/tool refused: '+(e+b).decode(errors='replace')[-1024:])
    return b
   actual_ic=json.loads(run([core,'check-ir',ip,'--expect-ir-sha',ih,'--revision',pin['revision']]))
   need(actual_ic['ok'] is True and actual_ic['independent_transport_verified'] is True and actual_ic['source_kind']=='checked_ir_only' and actual_ic['input_schema']==1 and actual_ic['input_raw_sha256']==actual_ic['checked_ir_raw_sha256']==actual_ic['checked_ir_sha256']==ih and actual_ic['entry']==rootid and actual_ic['revision']==pin['revision'] and actual_ic['effect_mask']==0 and actual_ic['requires_atomic'] is False and actual_ic['may_pause'] is False,'E_PIN','exact actual original schema1 independent check-ir')
   icp=work/'check-ir.json';icp.write_bytes(canon(actual_ic))
   before={ip:capture(ip,M),icp:capture(icp,M)}
   run([llvm.PY,'-I','-S','-B',here/'llvm_lower_ordinary_i64_schema1.py',root,ih,pin['revision']])
   lp=work/'lower-proof.json';inp=work/'input.ll';lower=read(lp,4*M);lb,_=capture(inp,4*M)
   expected=[(f['index'],f['id'],i['pc'],i['path'],i['op'],i.get('primitive'),i['a']if i['op']=='call'else None,i['edges']if i['op']=='call'else None)for f in fs for i in f['code']]
   observed=[(r['function_index'],r['function_id'],r['pc'],r['path'],r['op'],r['primitive'],r.get('target_index'),r.get('stable_port_edges'))for r in lower['ops']]
   need(lower['scope']=='accepted_pure_checked_ordinary_i64_schema1_call_dag' and lower['ir_sha256']==ih and lower['revision']==pin['revision'] and lower['symbol']==symbol and lower['entry']==ir['entry'] and observed==expected and all(r['tick']=='volatile load/check/store'for r in lower['ops']) and 1<=lower['static_max_depth']<=5 and 0<lower['independent_original_static_stack_bound']<=4096,'E_PIN','actual exact original checked schema1 lowering witness differs')
   before.update({p:capture(p,4*M)for p in (lp,inp)})
   run([llvm.PY,'-I','-S','-B',here/'llvm_build_one.py',level])
   targetobj=work/(level+'.o');bp=work/'build.json';optimized=work/(level+'.ll');data,_=capture(targetobj,M);build=read(bp,M);bld=build['builds']
   need(build['version']==[19,1,7] and build['library_sha256']==llvm.LLVM_SHA and build['input_sha256']==h(lb) and len(bld)==1 and bld[0]['level']==level and bld[0]['pipeline']=='default<'+level+'>' and bld[0]['object_sha256']==h(data) and bld[0]['object_bytes']==len(data) and bld[0]['llvm_ir_sha256']==h(capture(optimized,4*M)[0]) and bld[0]['verified_before_after'] is True,'E_PIN','actual LLVM optimization/object identity')
   obj=json.loads(run([llvm.PY,'-I','-S','-B',here/'llvm_call_dag_elf.py',targetobj,symbol],verification=True))
   need(obj['object_sha256']==h(data) and obj['root']==symbol and obj['no_undefined'] is obj['nonexecutable_stack'] is True,'E_LINK','actual exact original ELF object proof')
   op=work/'dag-elf.json';op.write_bytes(canon(obj));dp=work/'dag-disasm.txt';dp.write_bytes(run([Path('/usr/bin/x86_64-linux-gnu-objdump'),'-dw','--section=.text',targetobj]))
   stackraw=run([llvm.PY,'-I','-S','-B',here/verifier,targetobj,op,dp],verification=True);sp=work/'machine-stack.stdout';sp.write_bytes(stackraw);stack=json.loads(stackraw)
   need(stack['object_sha256']==h(data) and stack['schema']=='bind-llvm-scalar-dag-stack-proof-v1' and type(stack['maximum_bytes_including_root_return'])is int and 0<stack['maximum_bytes_including_root_return']<=4096 and stack['signed_division_guards']==[],'E_LINK','actual existing machine stack verifier; no divide scope')
   if level=='O0':need(type(stack.get('setle_register_forms'))is list and all(type(x.get('pc'))is int and x['bytes']=='0f9ec0' and x['operand']=='%al' for x in stack['setle_register_forms']),'E_LINK','exact ordinary SETLE successor receipt')
   obj.update({'artifact_kind':'ELF64_ET_REL','undefined_symbols':False,'symbol':symbol,'machine_stack_proof':stack,'machine_stack_actual_stdout_sha256':h(stackraw),'disassembly_sha256':h(dp.read_bytes()),'checked_transport_schema':1,'machine_verifier':{'name':verifier,'sha256':pins[here/verifier]}})
   before.update({p:capture(p,4*M)for p in (targetobj,bp,optimized,op,dp,sp)})
   rows=[];ledger=[]
   for c,g in zip(cases,gate['cases']):
    actual=g['actual'];need(g['id']==c['id'] and g['entry']==rootid and g['args_sha256']==sha(c['args']) and g['expected_sha256']==g['actual_sha256']==sha(c['expected']) and actual['ok'] is True and actual['checked_ir_sha256']==ih and sha(actual['value'])==sha(c['expected']) and type(actual['steps'])is int and 0<actual['steps']<=test.FUEL,'E_GATE','original approved finite positive case identity differs')
    need(set(c['args'])==set(ports),'E_PIN','exact checked case argument names')
    ap=work/'case.json';ap.write_bytes(canon(c['args']))
    rr=json.loads(run([core,'run-ir',ip,'--expect-ir-sha',ih,'--entry',rootid,'--revision',pin['revision'],'--budget',test.FUEL,'--args-file',ap]))
    need(rr['ok'] is True and rr['independent_transport_verified'] is True and rr['checked_ir_sha256']==rr['checked_ir_raw_sha256']==ih and rr['entry']==rootid and rr['revision']==pin['revision'] and rr['steps']==actual['steps'] and sha(rr['value'])==sha(c['expected']),'E_VALIDATOR','actual independent IR differs from approved case')
    vals=[test.carrier('i64',c['args'][k])for k in ports];want=test.carrier('i64',c['expected'])
    rows.append({'symbol':symbol,'carriers':vals,'expected_bits':want,'steps':actual['steps']})
    ledger.append({'id':c['id'],'entry':rootid,'args_sha256':g['args_sha256'],'expected_sha256':g['expected_sha256'],'independent_ir_receipt_sha256':sha(rr),'source_ir_steps':rr['steps']})
   # Original trusted test-only caller. Application body was lowered from exact
   # checked IR into LLVM; GNU assembler sees only this isolated Gate caller.
   asm=work/'gate-caller.S';asm.write_bytes(test.gate_caller(rows));caller=work/'gate-caller.o';exe=work/'gate-check.elf'
   run(['/usr/bin/as','--64','-o',caller,asm]);trace=run(['/usr/bin/ld','-static','-nostdlib','--no-undefined','-z','noexecstack','-e','_start','-t','-o',exe,caller,targetobj]).decode().splitlines()
   need(trace==[str(caller),str(targetobj)],'E_LINK','actual native Gate linker inputs differ')
   need(not run(['/usr/bin/nm','-u',targetobj]).strip() and not run(['/usr/bin/nm','-u',exe]).strip(),'E_LINK','native Gate has unexpected dependency')
   elf=run(['/usr/bin/readelf','-h','-l','-d','-W',exe]).decode();need('There is no dynamic section in this file.'in elf and 'INTERP'not in elf and '(NEEDED)'not in elf,'E_LINK','actual native Gate no loader/runtime')
   before.update({p:capture(p,4*M)for p in (asm,caller,exe)})
   actual_report=run([exe]);need(len(actual_report)==16*len(rows),'E_VALIDATOR','actual machine finite Gate receipt count differs')
   for i,row in enumerate(rows):
    status,fuel,value=struct.unpack_from('<IIQ',actual_report,16*i)
    need(status==0 and fuel==test.FUEL-row['steps'] and value==row['expected_bits'],'E_VALIDATOR','actual optimized native case differs: '+ledger[i]['id'])
    ledger[i].update({'actual_status':status,'actual_out_bits_hex':f'{value:016x}','actual_fuel_remaining':fuel,'actual_machine_steps':test.FUEL-fuel})
   need(work.resolve()==work and root_dir(work)==stage_id and all(capture(p,4*M)==v for p,v in before.items()),'E_STALE','private LLVM stage exact input/output identity changed')
   guard('before_publish');guard_out()
   abi={'symbol':symbol,'arguments_checked_order':ports,'argument_type':'i64','return_carrier':'aligned disjoint i64 *out','fuel_carrier':'aligned disjoint u32 *fuel','native_status':{'ok':0,'overflow':1,'budget':2,'invalid_carriers':3},'general_c_abi':False}
   report={'schema':'bind-project-ordinary-llvm-schema1-v1','program':pin,'source_sha256':pin['source_sha256'],'transport_source_sha256':sha(transport),'checked_ir_sha256':ih,'checked_ir_schema':1,'approved_spec_sha256':policy.hash,'original_gate_sha256':sha(gate),'actual_check_ir_sha256':sha(actual_ic),'machine_stack_actual_stdout_utf8':stackraw.decode('utf8'),'optimization':level,'backend':'LLVM 19.1.7','build':build,'lowering':lower,'object':obj,'artifact_sha256':h(data),'abi':abi,'all_original_cases_actual':ledger,'gate_test_fuel':test.FUEL,'gate_test_actual_report_sha256':h(actual_report),'gate_test_caller_sha256':h(asm.read_bytes()),'gate_test_static_elf_sha256':h(exe.read_bytes()),'scope':'actual current accepted ordinary pure signed-i64 checked schema1 machine ELF object; finite original source/IR/native Gate equivalence, not all inputs proved; no generated application C/ASM, no host/record/array/recursive/divide support, no new authority','read_admission':{'original_current_read_transaction':True,'full_authority_file_stamps_verified_before_publish':True,'sqlite_sync_samples_before_publish':sync.copy(),'sidecar_policy':'sampled only, no recovery'}}
   mb=canon(report)+b'\n';attempted=True;publish_files([(out,data),(manifest,mb)])
   need(h(out.read_bytes())==h(data) and h(manifest.read_bytes())==h(mb),'E_OUTPUT','published actual LLVM artifacts differ')
   guard('after_publish');w.close();w=None;sync_guard('after_close');input_guard()
   return {'ok':True,'target':'freestanding-object','optimization':level,'backend':'LLVM 19.1.7','output':str(out),'artifact_sha256':h(data),'manifest':str(manifest),'manifest_sha256':h(mb),'program':pin,'checked_ir_sha256':ih,'native_case_count':len(ledger),'entry_symbol':symbol,'abi':abi,'scope':report['scope']},0
 except Exception as e:return {'ok':False,'code':getattr(e,'code','E_TARGET_UNSUPPORTED'),'error':str(e),'published':None if attempted else False,'publication_state':'UNKNOWN_POTENTIALLY_PUBLISHED'if attempted else'NOT_ATTEMPTED','publication_verified':False},1
 finally:
  if w is not None:
   try:w.close()
   except Exception:pass
