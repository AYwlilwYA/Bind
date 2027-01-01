"""Accepted current ordinary direct-product C ABI, original machine backend only.
New artifact adapter; no Store writes, generated application C, or implicit grant.
"""
from pathlib import Path
import ctypes,hashlib,json,os,re,stat,struct,subprocess,sys,tempfile
CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
TARGET_PIN='672afb4ce8224dd12a98b3536cfa87b461ee856bea60ac4c285aaf4be76a5d65'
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
def layout(t,offset=0,path=(),depth=0):
 need(depth<=32,'E_RESOURCE','fixed product nesting bound')
 if t in ('i64','bool'):return 8,[{'field_path':list(path),'offset':offset,'type':t,'bytes':8}]
 need(type(t)is dict and set(t)=={'record'}and type(t['record'])is dict and 0<len(t['record'])<=32,'E_SCOPE','fixed i64/Bool nonempty product only')
 n=0;leaves=[]
 for k,v in sorted(t['record'].items()):
  z,ls=layout(v,offset+n,path+(k,),depth+1);n+=z;leaves+=ls
 need(0<n<=256,'E_RESOURCE','bounded fixed product layout')
 return n,leaves
def bits(t,v):
 if t=='bool':need(type(v)is bool,'E_TYPE','exact Bool value');return int(v)
 need(t=='i64'and type(v)is int and -(1<<63)<=v<(1<<63),'E_TYPE','exact i64 value');return v&((1<<64)-1)
def flatten(t,v):
 if t in ('i64','bool'):return [bits(t,v)]
 need(type(v)is dict and set(v)==set(t['record']),'E_TYPE','exact fixed record value fields')
 return [item for k in sorted(t['record'])for item in flatten(t['record'][k],v[k])]
def checked_abi(a,root,ck,defs,alias):
 f=defs[root];ports=f['ports'];need(type(a['input_ports'])is list and a['definition_id']==root and a['input_c_type']==alias+'_input'and a['output_c_type']==alias+'_output','E_PIN','exact original export identity')
 def portkey(k):need(type(k)is str and re.fullmatch(r'port:[1-9][0-9]*',k),'E_PIN','exact stable PortID');return int(k[5:])
 ordered=sorted(ports,key=portkey);ip=a['input_ports'];need(len(ip)==len(ordered)and 1<=len(ip)<=16,'E_SCOPE','bounded exact root ports')
 offset=0;il=[]
 for i,(pid,p)in enumerate(zip(ordered,ip)):
  z=ports[pid];size,ls=layout(z['type'],offset,(pid,));need(p['port_id']==pid and p['abi_name']==z['abi_name']and p['type']==z['type']and p['offset']==offset and p['bytes']==size and p['c_field']=='p'+str(i),'E_PIN','checked exact input port layout differs');offset+=size;il+=ls
 size,ol=layout(f['returns'])
 need(a['input_bytes']==offset and a['input_leaves']==il and 0<offset<=256 and a['output_type']==f['returns']and a['output_bytes']==size and a['output_leaves']==ol and ck['returns']==f['returns'],'E_PIN','exact derived product layout differs')
 names={p['abi_name']:p['type']for p in ip};need(len(names)==len(ip)and names=={p['id']:p['type']for p in ck['ports']},'E_PIN','checked formal port bijection differs')
 by_name={p['abi_name']:p for p in ip}
 need(a['checked_carrier_order']==[{'name':p['id'],'offset':by_name[p['id']]['offset'],'type':by_name[p['id']]['type']}for p in ck['ports']],'E_PIN','exact original checked carrier order differs')
 def tag(x):
  s=sha(x);return {'schema_sha256':s,'tag_hi':int(s[:16],16),'tag_lo':int(s[16:32],16)}
 need(a['input_layout']==tag({'schema':'bind-direct-product-input-layout-v1','def_id':root,'ports':[{k:p[k]for k in ('port_id','abi_name','type','offset','bytes')}for p in ip]})and a['output_layout']==tag({'schema':'bind-direct-product-output-layout-v1','def_id':root,'returns':f['returns']}),'E_PIN','exact original layout fingerprint differs')
 return a
def probe(plan_path,so_path):
 # Trusted isolated C ABI caller, NOT application implementation.
 # Actual native application library validated by original compiler, no
 # loader references, generated C body or VM. All buffers live and aligned.
 cwd=Path.cwd();ds=cwd.stat(follow_symlinks=False)
 need(cwd.resolve()==cwd and stat.S_ISDIR(ds.st_mode) and stat.S_IMODE(ds.st_mode)==0o700 and ds.st_uid==os.geteuid() and cwd.name.startswith('bind-product-project-cabi-'),'E_SCOPE','internal native probe requires its owned private stage cwd')
 need(plan_path.is_absolute() and so_path.is_absolute() and plan_path.parent==so_path.parent==cwd and plan_path.name=='native-probe.json' and re.fullmatch(r'lib[A-Za-z][A-Za-z0-9_]{0,50}\.so',so_path.name),'E_SCOPE','exact private native probe inputs only')
 need(plan_path.lstat().st_uid==os.geteuid() and stat.S_IMODE(plan_path.lstat().st_mode)&0o077==0,'E_SCOPE','owned private plan input')
 p=read(plan_path);need(type(p)is dict and set(p)=={'alias','abi','shared_sha256','rows'} and type(p['alias'])is str and re.fullmatch(r'bind_[A-Za-z][A-Za-z0-9_]{0,50}',p['alias']),'E_PIN','exact internal probe plan')
 fd=os.open(so_path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
 try:
  z=os.fstat(fd);need(stat.S_ISREG(z.st_mode) and z.st_uid==os.geteuid() and z.st_nlink==1 and stat.S_IMODE(z.st_mode)&0o077==0 and 0<z.st_size<=16*M,'E_SCOPE','owned private regular native artifact')
  ident=lambda t:(t.st_dev,t.st_ino,t.st_mode,t.st_uid,t.st_nlink,t.st_size,t.st_mtime_ns,t.st_ctime_ns)
  b=os.pread(fd,z.st_size+1,0);need(len(b)==z.st_size and h(b)==p['shared_sha256'] and b[:6]==b'\x7fELF\x02\x01' and len(b)>=64 and struct.unpack_from('<HH',b,16)==(3,62),'E_PIN','exact native AMD64 ELF shared artifact')
  descriptor=Path('/proc/self/fd')/str(fd)
  need(descriptor.exists() and ident(z)==ident(os.fstat(fd))==ident(so_path.lstat())==ident(descriptor.stat()),'E_PIN','native probe verified descriptor identity differs')
  a=p['abi'];lib=ctypes.CDLL(str(descriptor),mode=ctypes.RTLD_LOCAL)
  need(ident(z)==ident(os.fstat(fd))==ident(so_path.lstat()) and h(os.pread(fd,z.st_size+1,0))==p['shared_sha256'],'E_STALE','native artifact changed while loading verified descriptor')
  result=probe_loaded(p,a,lib)
  need(ident(z)==ident(os.fstat(fd))==ident(so_path.lstat()) and h(os.pread(fd,z.st_size+1,0))==p['shared_sha256'],'E_STALE','native artifact changed during actual probe')
  return result
 finally:os.close(fd)
def probe_loaded(p,a,lib):
 f=getattr(lib,p['alias']);f.restype=ctypes.c_int32;f.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint64]
 tagi=a['input_layout'];tago=a['output_layout'];n=a['input_bytes']//8;m=a['output_bytes']//8
 canary=0xAD5C93B4F0E17362;sent=0xA5A5A5A5A5A5A5A5;rows=[]
 need(1<=n<=32 and 1<=m<=32 and 1<=len(p['rows'])<=256,'E_RESOURCE','bounded native cases')
 for r in p['rows']:
  iv=r['input'];expected=r['expected'];need(len(iv)==n and len(expected)==m,'E_PIN','native probe exact carrier sizes')
  I=(ctypes.c_uint64*(n+2))(canary,*iv,canary);O=(ctypes.c_uint64*(m+2))(canary,*([sent]*m),canary)
  before=list(I)
  status=f(ctypes.addressof(I)+8,a['input_bytes'],tagi['tag_hi'],tagi['tag_lo'],ctypes.addressof(O)+8,a['output_bytes'],tago['tag_hi'],tago['tag_lo'])
  need(status==0 and list(I)==before and O[0]==O[m+1]==canary and list(O)[1:m+1]==expected,'E_VALIDATOR','actual native product differs from independently expected case '+r['id'])
  rows.append({'id':r['id'],'status':status,'output_bits_sha256':sha(list(O)[1:m+1]),'input_and_canaries_unchanged':True})
 return {'ok':True,'shared_sha256':p['shared_sha256'],'cases':rows,'actual_native_case_count':len(rows)}
def compile(a,result,q,workspace,*,Workspace,exact_config,read_json,publish_files):
 w=None;attempted=False;published=False
 try:
  need(all(x is not None for x in (Workspace,exact_config,read_json,publish_files)),'E_ENGINE','actual exact original authority and publisher required')
  need(not a.single_image and type(a.cabi_export)is list and len(a.cabi_export)==1,'E_INPUT','one explicit alias=exact current root DefID, no single-image or alternate export scope')
  fuel=a.cabi_fuel if a.cabi_fuel is not None else 10_000_000
  need(type(fuel)is int and 1<=fuel<=10_000_000,'E_INPUT','exact bounded per-call fuel')
  alias,sep,rootid=a.cabi_export[0].partition('=');need(sep and re.fullmatch(r'bind_[A-Za-z][A-Za-z0-9_]{0,50}',alias),'E_INPUT','explicit safe C ABI symbol')
  root=Path(result['root']).resolve();entry=Path(result['current_cli']);here=entry.parent
  out=a.output.absolute();manifest=(a.manifest or Path(str(out)+'.manifest.json')).absolute();hdr=out.parent/'bind_product_cabi.h';arc=out.with_suffix('.a');obj=out.with_suffix('.o')
  dest=(out,arc,obj,hdr,manifest);need(re.fullmatch(r'lib[A-Za-z][A-Za-z0-9_]{0,50}\.so',out.name)and len(set(dest))==5,'E_OUTPUT','new distinct libNAME.so/.a/.o/header/manifest required')
  parents={}
  for p in dest:
   need(p.parent.is_dir()and p.parent.resolve()==p.parent and not p.is_relative_to(root)and not os.path.lexists(p),'E_OUTPUT','new exact output path outside installed kit; no overwrite: '+str(p));z=p.parent.stat();parents[p.parent]=(z.st_dev,z.st_ino,z.st_mode)
  def guard_out():
   for p,z in parents.items():
    a=p.stat();need(p.resolve()==p and (a.st_dev,a.st_ino,a.st_mode)==z,'E_OUTPUT','output parent changed')
   need(not any(os.path.lexists(p)for p in dest),'E_OUTPUT','output appeared; no overwrite')
  helper=Path(__file__).resolve();target=q.verified_pack_file(root,str(entry),str((here/'product_cabi_target_cli.py').relative_to(root)))
  need(h(target.read_bytes())==TARGET_PIN and q.verified_pack_file(root,str(entry),str(helper.relative_to(root)))==helper,'E_ENGINE','exact original product target and project adapter')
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
  need(len(protected)==4 and not (protected & {v[1][:2]for v in installed.values()}),'E_INPUT','distinct authority files outside installed kit')
  prohibited=set(ps)|{Path(str(db)+'-'+x)for x in ('wal','shm','journal')}
  need(not set(dest)&prohibited,'E_OUTPUT','no output at an authority input or SQLite sidecar path')
  sync=[]
  def sync_guard(label):sync.append({'phase':label,**flow.sidecar_state(db,protected)})
  def input_guard():
   need(all(flow.stamp(p,64*M if p==db else 4*M)==v for p,v in inputs.items()) and exact_config(wp)==cfg and flow.guard.capture_input(wp)==wc and flow.guard.capture_input(ppin)==pc and flow.guard.capture(policyfile,4*M)==pol,'E_STALE','exact full authority input stamp changed')
   need(all(p.resolve()==p and root_dir(p)==z for p,z in identities.items()) and all(flow.stamp(p,64*M if p==pack else 32*M)==v for p,v in installed.items()),'E_STALE','installed root/entry/core/pack/component identity changed')
  input_guard();sync_guard('before_open')
  w=Workspace(cfg,write=False,local_query_current=True);eng=w.impl.profile.engine;policy=w.impl.policy
  sync_guard('after_open');s,data_version=flow.read_current(w,pin,cfg['approved_spec_sha256']);sync_guard('after_read_transaction')
  need(eng.core==core and policy.hash==cfg['approved_spec_sha256'],'E_PIN','exact authority core and policy')
  source=s['source'];need(sha(source)==pin['source_sha256']and eng.core_sha==CORE and policy.doc.get('ordinary_rule_pins')is None and 'execution'not in policy.doc and source.get('schema')=='bind-standard-bundle-v0.1'and source.get('port_encoding')=='direct-static-v1'and source.get('invoke_encoding')=='named-callable-compat-v1'and source.get('types')=={}and source.get('role_scope')==[]and not source.get('constraints')and 'library_lock_provenance'not in s['relation_report'],'E_SCOPE','ordinary pure canonical standalone graph only')
  root0=source['entry'];need(rootid==root0['package']+'@'+root0['version']+'::'+root0['def'],'E_SCOPE','explicit export must be the exact accepted primary entry')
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
  tr=eng.call(eng.lower(source),pin['revision'],'translate');ir=tr['ir'];ih=sha(ir);ck=gate['checked'];need(tr['checked_ir_sha256']==ck['checked_ir_sha256']==ih and tr['resolved_graph_sha256']==ck['resolved_graph_sha256']and tr['independent_transport_verified']is True and ir.get('imports')==[]and not ir.get('constraints')and not ir.get('atomic_regions'),'E_PIN','exact accepted original checked IR differs')
  cases=policy.doc['cases'];need(1<=len(cases)<=256 and len(gate['cases'])==len(cases)and all(c['entry']==rootid for c in cases),'E_SCOPE','every original independent case must target the exported primary root')
  with tempfile.TemporaryDirectory(prefix='bind-product-project-cabi-')as td:
   work=Path(td).resolve();need(not work.is_relative_to(root) and not work.is_relative_to(db.parent),'E_SCOPE','external private scratch only');stage_id=root_dir(work)
   need(stat.S_IMODE(stage_id[2])==0o700,'E_SCOPE','private native stage permissions')
   src=work/'accepted-source.json';src.write_bytes(canon(source));ip=work/'checked.json';ip.write_bytes(canon(ir));private=work/out.name;mf=work/'original-native-target-manifest.json'
   emitted=call([entry,'compile-target','--target','c-abi-native-product','--standard','bind-0.1','--source',src,'--cabi-export',a.cabi_export[0],'--cabi-fuel',fuel,'--output',private,'--manifest',mf],work)
   mr,_=capture(mf,32*M);m=json.loads(mr)
   need(emitted['execution']=='direct_bind_amd64_fixed_product_machine_library'and emitted['business_accepted']is False and emitted['program']['source_sha256']==pin['source_sha256'] and emitted['manifest_sha256']==h(mr)and m['schema']=='bind-direct-native-product-c-abi-target-public-manifest-v1'and m['source_sha256']==pin['source_sha256']and m['checked_ir_sha256']==emitted['checked_ir_sha256']==ih and m['core_sha256']==CORE and m['checked_roots'][rootid]['exact_same_current_and_original_function_table']is True and m['source_map']['no_c_or_assembly_codegen'] is True and m['source_map']['no_embedded_vm']is True and not m['actual_undefined_symbols']['stdout'].strip(),'E_PIN','original native target artifact does not match exact accepted source/IR')
   privates=(private,private.with_suffix('.a'),private.with_suffix('.o'),work/'bind_product_cabi.h')
   blobs=[]
   for p,z in zip(privates,dest[:4]):
    b,_=capture(p,16*M);need(m['artifacts'].get(p.name)==h(b),'E_PIN','original artifact content differs');blobs.append((z,b))
   need(set(m['artifacts'])=={p.name for p in privates},'E_PIN','exact original artifact inventory')
   rrdesc=[v for v in ir['functions'] if v['id']==rootid];need(len(rrdesc)==1,'E_PIN','exact checked root function descriptor')
   private_inputs={p:capture(p,32*M) for p in (src,ip,mf,*privates)}
   abi=checked_abi(m['source_map']['exports'][alias],rootid,rrdesc[0],defs,alias)
   rows=[];ledger=[]
   for c,g in zip(cases,gate['cases']):
    need(g['id']==c['id']and g['entry']==rootid and g['args_sha256']==sha(c['args'])and g['expected_sha256']==g['actual_sha256']==sha(c['expected'])and g['actual']['ok'] is True and g['actual']['checked_ir_sha256']==ih and canon(g['actual']['value'])==canon(c['expected']),'E_GATE','original independent case identity differs')
    argsfile=work/'case.json';argsfile.write_bytes(canon(c['args']))
    rr=call([eng.core,'run-ir',ip,'--expect-ir-sha',ih,'--entry',rootid,'--revision',pin['revision'],'--budget',15_000_000,'--args-file',argsfile],work)
    need(rr['independent_transport_verified']is True and rr['checked_ir_sha256']==rr['checked_ir_raw_sha256']==ih and rr['entry']==rootid and rr['revision']==pin['revision']and rr['steps']==g['actual']['steps']and canon(rr['value'])==canon(c['expected']),'E_VALIDATOR','actual independent IR differs from original approved case')
    need(set(c['args'])=={p['abi_name']for p in abi['input_ports']},'E_PIN','exact approved root input names')
    iv=[x for p in abi['input_ports']for x in flatten(p['type'],c['args'][p['abi_name']])];ov=flatten(abi['output_type'],c['expected'])
    rows.append({'id':c['id'],'input':iv,'expected':ov})
    ledger.append({'id':c['id'],'args_sha256':g['args_sha256'],'expected_sha256':g['expected_sha256'],'independent_ir_receipt_sha256':sha(rr),'source_ir_steps':rr['steps'],'expected_native_bits_sha256':sha(ov)})
   plan=work/'native-probe.json';fd=os.open(plan,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
   with os.fdopen(fd,'wb') as f:f.write(canon({'alias':alias,'abi':abi,'shared_sha256':h(blobs[0][1]),'rows':rows}))
   private_inputs[plan]=capture(plan,32*M)
   need(work.resolve()==work and root_dir(work)==stage_id and all(capture(p,32*M)==v for p,v in private_inputs.items()),'E_STALE','private original native stage before probe changed')
   probe_result=call([sys.executable,'-I','-S','-B',helper,plan,private],work)
   need(probe_result['shared_sha256']==h(blobs[0][1])and len(probe_result['cases'])==len(ledger) and probe_result['actual_native_case_count']==len(ledger),'E_VALIDATOR','actual native C ABI case inventory differs')
   for n,l in zip(probe_result['cases'],ledger):
    need(n=={'id':l['id'],'status':0,'output_bits_sha256':l['expected_native_bits_sha256'],'input_and_canaries_unchanged':True},'E_VALIDATOR','actual native product proof differs');l['native_case']=n
   need(work.resolve()==work and root_dir(work)==stage_id and all(capture(p,32*M)==v for p,v in private_inputs.items()),'E_STALE','private original native stage, source, IR or evidence changed')
   guard('before_publish');guard_out()
   receipt={'schema':'bind-project-native-product-c-abi-v1','target':'c-abi-native-product','program':pin,'source_sha256':pin['source_sha256'],'checked_ir_sha256':ih,'approved_spec_sha256':policy.hash,'original_gate_sha256':sha(gate),'native_target_manifest_sha256':h(mr),'native_target_manifest':m,'all_original_cases_actual':ledger,'actual_native_case_count':len(ledger),'artifacts':{p.name:h(b)for p,b in blobs},'scope':'derived actual machine AMD64 product shared/static/object and C header; exact current accepted graph + independent source/IR/native case agreement; finite only, no new authority or host grant, no C application code generation'}
   receipt['read_admission']={'original_current_read_transaction':True,'full_authority_file_stamps_verified_before_publish':True,'sqlite_sync_samples_before_publish':sync.copy(),'sidecar_policy':'bounded empty WAL and SHM synchronization only; sampled not continuous; no recovery'}
   mb=canon(receipt)+b'\n';attempted=True;publish_files([*blobs,(manifest,mb)]);published=True
   need(all(h(p.read_bytes())==h(b)for p,b in [*blobs,(manifest,mb)]),'E_OUTPUT','published actual artifact bytes differ')
   guard('after_publish');w.close();w=None;sync_guard('after_close');input_guard()
   return {'ok':True,'target':'c-abi-native-product','output':str(out),'header':str(hdr),'direct_object':str(obj),'static_archive':str(arc),'manifest':str(manifest),'manifest_sha256':h(mb),'program':pin,'checked_ir_sha256':ih,'native_case_count':len(ledger),'scope':receipt['scope']},0
 except Exception as e:return {'ok':False,'code':getattr(e,'code','E_TARGET_UNSUPPORTED'),'error':str(e),'published':None if attempted else False,'publication_state':'UNKNOWN_POTENTIALLY_PUBLISHED' if attempted else 'NOT_ATTEMPTED','publication_verified':False,'do_not_overwrite_existing_artifacts':True},1
 finally:
  if w is not None:
   try:w.close()
   except Exception:pass # A prior failure stays a failure/UNKNOWN; never replace that receipt.
if __name__=='__main__':
 try:need(len(sys.argv)==3,'E_INPUT','private native test arguments');print(json.dumps(probe(Path(sys.argv[1]),Path(sys.argv[2])),ensure_ascii=False))
 except Exception as e:print(json.dumps({'ok':False,'code':getattr(e,'code','E_ENGINE'),'error':str(e)},ensure_ascii=False));raise SystemExit(1)
