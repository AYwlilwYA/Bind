"""Bounded detached Bind 0.1 source compatibility: original check only.
No choice, approval, run/host, compile, migration, or second graph authority."""
import hashlib,json,os,pathlib,stat,subprocess,tempfile,re
STANDARD='bind-0.1'
NORM='a89f4c878f649afe7d8a2b0b69dcefcc20fb57cb742d03e8f2c5e71884244bd3'
DEFAULT='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
FLOAT='6e49b825ad19fb01936cfb785c0a3c72bed2f60ffd950f208de1e9d9090d45ad'
DEFAULT_CORES={DEFAULT:'bind-v37-flow-fix/bind-core-flow-fix',FLOAT:'bind-v99-pure-float-runtime/bind-core-float-native'}
ROUTES=(
 {'id':'standard_default','kind':'original ordinary standard dispatcher'},
 {'id':'concrete_generic_data','kind':'explicit detached concrete generic Float data checker','core':'bind-v108-generic-data-interpreted-candidate/bind-core','core_sha':'50be087831ee0a05ad69ba856cc58ae74f598d9d57f831f7568f1f5a6e3a34e7','adapter':'standard_generic_data_float_source.py','adapter_sha':'2afadc899ddb843dbea3ee255b55404022f22b412f2a957eb4efea214cc16e83','reader':'checked-generic-data-float','reader_sha':'034d33ba12503ae267142589a001e4635c4d8302d7f0b86c9cc9939364350d44','source_manifest_sha':'32e2e51da6a51c0ac556f15e222e3754fdc5a24a27909894a860836a52f56422','proof':'checked_generic_data_proof','native_rel':'bind-v109-generic-data-native-candidate','native_manifest_sha':'c9fc2d6700bf8c0b67b1b84fb731ad5a76f6ed138983ce14a030f5297b644ce0','native_adapter':'standard_generic_data_float_native_source.py','native_adapter_sha':'f63dd6a7baed34a51f5a2e527541c0fbe4ba71aae8e6beb3329232a58cb9bee1'},
 {'id':'concrete_generic_callable','kind':'explicit detached concrete rank1 generic callable Float checker','core':'bind-v110-generic-callable-interpreted-candidate/bind-core','core_sha':'e264308532870509c1dca45812665499ff6454ca5164017105428b3ddef65a5d','adapter':'standard_generic_callable_float_source.py','adapter_sha':'7a25f628e74238cb181de102c251fd983219ea9c2548037c1c0eb57b9b492d9e','reader':'checked-generic-callable-float-precise','reader_sha':'0ce888cb472e44e635f11daef06c51e6155770ddd817e0c4b65f15fdc7928a9f','source_manifest_sha':'e0f0cd52db220a15b2c09151f77df72ae6ed40f573e5ef727755df0b81836b35','proof':'checked_generic_callable_proof','native_rel':'bind-v111-generic-callable-native-candidate','native_manifest_sha':'990c610a95e8c1e4bd6b0ae12e7f5f2e104890e7d53e9f728bf24a3c44132296','native_adapter':'standard_generic_callable_float_native_source.py','native_adapter_sha':'14849e7a0687f299ac4b61da92fac8403f053071e1d6b8d0a77d8541b7196eed'},
 {'id':'concrete_repeated_generic_callable','kind':'optional explicit detached repeated concrete rank1 callable Float checker','optional':True,'core':'bind-v112-repeated-generic-callable-verifier/bind-core','core_sha':'6e0f4578d6f10eeb134a8a558a285ea9b12349079f43918f2758ebd7e376b59e','adapter':'standard_repeated_generic_callable_source.py','adapter_sha':'8d0c2e7ff20d2a297d679d4809ba79ce221f57d216666ba3eef9596babd39751','reader':'checked-repeated-generic-callable','reader_sha':'72a56f3a8354ef67e24114305516aec8865b262e35608541d2b2aa78f3dec347','source_manifest_sha':'2f041ca5d8b1008c613581eccae967c7e6bead57e0ec4d3bd2a09c1f538bdc08','proof':'checked_generic_callable_proof','native_rel':'bind-v112-repeated-generic-callable-native-candidate','native_manifest_sha':'0a46ae2c7b00e73647cdb3ef2536086b1ca768abc3acbe0552a5a6b779273565','native_adapter':'standard_repeated_generic_callable_source.py','native_adapter_sha':'8d0c2e7ff20d2a297d679d4809ba79ce221f57d216666ba3eef9596babd39751'})
REFUSAL={'E_SCOPE','E_TYPE','E_TARGET_UNSUPPORTED','E_UNSUPPORTED','E_REF','E_SCHEMA','E_PENDING','E_LINK','E_GATE','E_BOUNDS','E_ARITY'}
HEX=re.compile(r'^[0-9a-f]{64}$')
MAX=1024*1024
class Unknown(ValueError):pass
def require(x,why):
 if not x:raise Unknown(why)
def sk(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def pairs(items):
 d={}
 for k,v in items:require(k not in d,'ambiguous JSON');d[k]=v
 return d
def parse(raw):return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x:require(False,'nonfinite JSON'))
def capture(path,limit,*,digest_only=False):
 p=pathlib.Path(path);require(p.is_absolute()and p.resolve()==p,'regular explicit file path required')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
 try:
  a=os.fstat(fd);require(stat.S_ISREG(a.st_mode)and a.st_size<=limit,'bounded regular file required')
  with os.fdopen(fd,'rb',closefd=False)as f:
   if digest_only:x=hashlib.file_digest(f,'sha256').hexdigest()
   else:x=f.read(limit+1);require(len(x)<=limit,'bounded file required')
  b=os.fstat(fd);require(sk(a)==sk(b)==sk(p.stat())and p.resolve()==p,'file changed during read');return x,sk(a)
 finally:os.close(fd)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def invoke(a,root,cli,need):
 need(a.source is not None and a.workspace is None and a.pin is None and not a.historical and not a.capabilities_only,'E_INPUT','detached source compatibility excludes accepted Pin, history and capability-card selectors')
 root=pathlib.Path(root).resolve();cli=pathlib.Path(cli)
 src=a.source.absolute()
 try:raw,source_stat=capture(src,MAX);s=parse(raw)
 except (OSError,ValueError,RecursionError):need(False,'E_INPUT','bounded regular canonical source required')
 need(type(s)is dict and s.get('schema')=='bind-standard-bundle-v0.1'and not s.get('constraints'),'E_SCOPE','canonical detached Bind 0.1 source without independent runtime constraints required')
 entry=s.get('entry');need(type(entry)is dict and set(entry)=={'package','version','def'}and all(type(v)is str and v for v in entry.values()),'E_INPUT','exact canonical root required')
 # External declarations are not an alternative route through this pure probe.
 pk=s.get('packages');need(type(pk)is list and pk,'E_SCOPE','bounded direct canonical bundle required')
 for p in pk:
  need(type(p)is dict and type(p.get('modules'))is dict,'E_SCOPE','exact canonical package modules required')
  for mod in p['modules'].values():need(type(mod)is dict and not mod.get('imports'),'E_SCOPE','external import source not probed by this pure compatibility view')
 rootdef=entry['package']+'@'+entry['version']+'::'+entry['def'];source_sha=digest(canonical(s));raw_sha=digest(raw)
 mp=cli.parent/'PACK-MANIFEST.json'
 try:mraw,mstat=capture(mp,64*1024*1024);manifest=parse(mraw)
 except (OSError,ValueError,RecursionError):need(False,'E_ENGINE','exact installed manifest unavailable')
 try:
  msha=digest(mraw);files=manifest['files'];require(manifest['paths_relative_to']=='extraction root'and manifest['entry']==str(cli.relative_to(root))and str(manifest['schema']).startswith('bind-public-pack-v'),'exact active installed entry required')
  cli_rel=str(cli.relative_to(root));prefix=str(cli.parent.relative_to(root))
  def verify(rel,h=None):
   r=pathlib.Path(rel);require(not r.is_absolute()and all(k not in ('.','..')for k in r.parts),'relative exact installed component required')
   p=root/r;row=files.get(str(r),{});want=row.get('sha256')
   require(type(want)is str and HEX.fullmatch(want) and (h is None or want==h),'installed component pin missing or differs: '+str(r))
   actual,ss=capture(p,128*1024*1024,digest_only=True)
   require(actual==want and ss[3]==row.get('bytes') and oct(stat.S_IMODE(ss[2]))==row.get('mode'),'installed component bytes/mode differ: '+str(r))
   return p,(actual,ss)
  _,cli_identity=verify(cli_rel);require(os.access(cli,os.X_OK),'active installed executable required')
  # Active public dispatch pins the exact loaded module before import. This
  # read-only inspector also checks its own immutable local identity across
  # the operation (candidate direct tests use the separately pinned source).
  self_path=pathlib.Path(__file__).resolve();self_identity=capture(self_path,MAX,digest_only=True)
  self_verified=False
  if self_path.parent==cli.parent:
   _,g=verify(prefix+'/standard_source_compatibility.py',self_identity[0]);require(g==self_identity,'active compatibility adapter manifest identity');self_verified=True
 except (Unknown,ValueError,KeyError,OSError,TypeError):need(False,'E_ENGINE','exact active CLI and compatibility manifest identity required')
 def guard():
  try:
   now,ss=capture(src,MAX);mh,ms=capture(mp,64*1024*1024,digest_only=True);ch,cs=capture(cli,128*1024*1024,digest_only=True)
   need(digest(now)==raw_sha and ss==source_stat and mh==msha and ms==mstat and (ch,cs)==cli_identity and capture(self_path,MAX,digest_only=True)==self_identity,'E_STALE','input/manifest/CLI changed during source compatibility review')
  except (Unknown,OSError):need(False,'E_STALE','input/manifest/CLI changed during source compatibility review')
 def source_manifest(rel,expected,records):
  p,g=verify(rel,expected);records[rel]=g
  for line in p.read_text().splitlines():
   h,n=line.split('  ',1);rr=str(pathlib.Path(rel).parent/pathlib.Path(n));_,g=verify(rr,h);records[rr]=g
 def recheck(records):
  for rel,want in records.items():
   _,actual=verify(rel,want[0]);require(actual==want,'component changed during check')
 def native_install(r):
  # Read-only existing adapter/manifests never call compiler/linker.
  # This verifies installed runtime file closure, not toolchain nor a specific
  # source's native eligibility. Actual compile needs independent args.
  records={}
  try:
   for rel,h in ((prefix+'/'+r['native_adapter'],r['native_adapter_sha']),(r['native_rel']+'/runtime-manifest.json',r['native_manifest_sha'])):
    p,g=verify(rel,h);records[rel]=g
   mm=parse((root/r['native_rel']/'runtime-manifest.json').read_bytes());require(mm['core_sha256']==r['core_sha']and mm['core']==r['core']and mm['standard_id']==STANDARD,'native manifest core identity')
   for rel,h in mm['files'].items():
    _,g=verify(rel,h);records[rel]=g
   source_manifest(r['native_rel']+'/SOURCE.sha256',mm['source_manifest_sha256'],records)
   source_manifest(str(pathlib.Path(r['core']).parent/'SOURCE.sha256'),mm['independent_source_manifest_sha256'],records)
   recheck(records)
   return {'installation_status':'exact_native_candidate_runtime_files_verified','runtime_manifest_sha256':r['native_manifest_sha'],'verified_component_count':len(records),'native_target_for_selected_source':'UNKNOWN_NOT_COMPILED','toolchain_and_inputs_not_tested':True,'explicit_compile_arguments':['compile','--standard','bind-0.1','--source','<SOURCE>','--core','<INSTALL_ROOT>/'+r['core'],'--core-sha256',r['core_sha'],'--target','amd64','--emit','executable','--native-check-args-file','<INDEPENDENT_ARGS>','--output','<NEW_ELF>']}
  except (Unknown,OSError,ValueError,KeyError,TypeError):
   return {'installation_status':'UNKNOWN_REQUIRED_NATIVE_INSTALLATION_NOT_VERIFIED','native_target_for_selected_source':'UNKNOWN_NOT_COMPILED'}
 rows=[]
 with tempfile.TemporaryDirectory(prefix='bind-detached-source-compatibility-')as td:
  copy=pathlib.Path(td)/'source.json';copy.write_bytes(raw)
  for r in ROUTES:
   guard();row={'route':r['id'],'description':r['kind'],'status':'UNKNOWN','native':{'native_target_for_selected_source':'UNKNOWN_NOT_COMPILED'}}
   if 'core' in r:row['requested_engine_sha256']=r['core_sha'];row['explicit_check_arguments']=['check','--standard','bind-0.1','--source','<SOURCE>','--core','<INSTALL_ROOT>/'+r['core'],'--core-sha256',r['core_sha']]
   else:row['explicit_check_arguments']=['check','--standard','bind-0.1','--source','<SOURCE>']
   # Optional new route is explicitly absent in an older complete manifest.
   # A partial or altered installation is UNKNOWN, not automatically absent.
   if r.get('optional'):
    required=(r['core'],prefix+'/'+r['adapter'],str(pathlib.Path(r['core']).parent/r['reader']),r['native_rel']+'/runtime-manifest.json')
    if all(k not in files and not os.path.lexists(root/k)for k in required):
     row['status']='NOT_INSTALLED_NOT_PROBED';row['checker_installation_status']='exact_optional_route_absent';rows.append(row);continue
   try:
    records={}
    if 'core' in r:
     base=str(pathlib.Path(r['core']).parent)
     for rel,h in ((r['core'],r['core_sha']),(prefix+'/'+r['adapter'],r['adapter_sha']),(base+'/'+r['reader'],r['reader_sha'])):
      p,g=verify(rel,h);records[rel]=g
     source_manifest(base+'/SOURCE.sha256',r['source_manifest_sha'],records)
     if r.get('optional'):
      row['native']=native_install(r);require(row['native']['installation_status']=='exact_native_candidate_runtime_files_verified','optional repeated checker requires exact original runtime/source manifest closure')
     flags=['--core',str(root/r['core']),'--core-sha256',r['core_sha']]
    else:
     for h,rel in DEFAULT_CORES.items():_,g=verify(rel,h);records[rel]=g
     _,g=verify(prefix+'/standard_entry.py');records[prefix+'/standard_entry.py']=g
     _,g=verify(prefix+'/standard_float_project.py','f0ca24b11225c4e5632b19e04d9a80bcf916ad11a39d02c858416a7bea1416d1');records[prefix+'/standard_float_project.py']=g
     flags=[]
    row['checker_installation_status']='exact_installed_checker_components_verified'
    proc=subprocess.run([str(cli),'check','--standard','bind-0.1','--source',str(copy),*flags],capture_output=True,timeout=180,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    require(len(proc.stdout)<=MAX,'bounded original checker receipt');x=parse(proc.stdout);require(type(x)is dict and type(x.get('ok'))is bool and (proc.returncode==0)==x['ok'],'original checker status mismatch')
    recheck(records);guard()
    row['actual_check_receipt_sha256']=digest(proc.stdout)
    if not x['ok']:
     code=x.get('code');row['actual_refusal_code']=code if type(code)is str and re.fullmatch(r'E_[A-Z0-9_]{1,48}',code) else 'UNKNOWN'
     row['status']='CHECKED_ROUTE_REFUSED'if code in REFUSAL else'UNKNOWN_CHECKER_REFUSAL'
     reason=x.get('error',x.get('message'))
     if code in REFUSAL and type(reason)is str:row['actual_refusal_reason']=reason.replace(str(copy),'<SOURCE>').replace(str(root),'<INSTALL_ROOT>').replace(str(src),'<SOURCE>')[:240]
    else:
     expected={'store_id':None,'revision':'sha256:'+source_sha,'snapshot_sha256':None,'source_sha256':source_sha,'source_schema':s['schema']}
     c=x['core'];engine=x['engine']['sha256'];ih=c['checked_ir_sha256']
     require(x['status']=='standard_source_checked_not_business_accepted'and x['program']==expected and x['business_accepted']is False and x['workspace_created']is False and type(ih)is str and HEX.fullmatch(ih) and c['source_sha256']==x['transport_source_sha256']and c['entry']==rootdef and c['independent_transport_verified']is True and c['checked_ir_serializable']is True and c['requires_atomic']is False and type(c['effect_mask'])is int and c['effect_mask'] in (0,129),'exact detached source/checked evidence differs')
     if 'core' in r:
      ic=x['actual_independent_ir'];proof=x[r['proof']]
      require(engine==r['core_sha']and x['native_admitted']is False and ic['checked_ir_sha256']==ic['checked_ir_raw_sha256']==ih and ic['independent_transport_verified']is True and proof['checked_ir_sha256']==proof['checked_ir_raw_sha256']==ih and proof['status']=='COMPLETE_STATIC_SEEDS'and proof['generic_call_sites']>0 and proof['complete_positive_sites']==proof['generic_call_sites']and proof['unknown_sites']==0 and proof['approval_granted']is False and proof['activation_types_observed']is False,'explicit independent generic static proof differs')
      row['actual_independent_ir_receipt_sha256']=digest(canonical(ic));row['actual_static_generic_sites']=proof['generic_call_sites'];row['proof_sha256']=digest(canonical(proof));row['native']=native_install(r)
      if r.get('optional'):
       require(proof.get('schema')=='bind.checked-closed-float-repeated-generic-callable-seed-proof-v1'and proof.get('precise_direct_creation_projection')=='supported_straight_line_only','exact repeated static proof required')
       counts=[]
       for z in proof['proof_rows']:
        instance=z.get('precise_callable_instance')
        if instance is not None:
         pcs=instance['invoke_pcs'];require(type(pcs)is list and 1<=len(pcs)<=16 and all(type(pc)is int and pc>=0 for pc in pcs)and pcs==sorted(set(pcs))and instance['runtime_activation_observed']is False,'exact static ordered invocation PCs required');counts.append(len(pcs))
       require(counts,'actual static callable sites required');row['actual_static_callable_invoke_site_counts']=counts
     else:
      require(engine in DEFAULT_CORES,'unexpected default selected engine')
      if 'actual_independent_ir'in x:
       ic=x['actual_independent_ir'];require(ic['checked_ir_sha256']==ih and ic['independent_transport_verified']is True,'default independent checked receipt differs');row['actual_independent_ir_receipt_sha256']=digest(canonical(ic))
     row.update(status='SOURCE_CHECKED_NOT_EXECUTION_OR_NATIVE',actual_checked_engine_sha256=engine,checked_ir_sha256=ih,actual_effect_mask=c['effect_mask'],independent_transport_verified=True)
   except Unknown as why:
    row['status']='UNKNOWN_CHECK_OR_INSTALLATION_NOT_VERIFIED';row['reason']=str(why)[:240]
   except (OSError,ValueError,KeyError,TypeError,subprocess.TimeoutExpired,RecursionError):
    row['status']='UNKNOWN_CHECK_OR_INSTALLATION_NOT_VERIFIED'
   rows.append(row)
 guard()
 return {'ok':True,'schema':'bind.standard-detached-source-compatibility-v1','standard_id':STANDARD,'normative_sha256':NORM,'canonical_source_sha256':source_sha,'input_bytes_sha256':raw_sha,'entry':rootdef,'installed_manifest_sha256':msha,'compatibility_adapter_installation_verified':self_verified,'routes':rows,'other_routes':'NOT_PROBED (including role/control, closed/nested, multi-entry, file/host, accepted edit scopes)','automatic_engine_selection':False,'authorization_granted':False,'approval_granted':False,'business_accepted':False,'workspace_created':False,'any_program_execution':False,'native_compilation_performed':False,'scope':'bounded actual original detached pure checks and exact installed component identity only; not all implementation coverage or workspace/native admission'},0
