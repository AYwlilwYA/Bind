"""Existing compile-target -> real direct Bind AMD64 C ABI library using source-built independent loader from authoritative
checked canonical standard source. No foreign origin, C/assembly generation, or interpreter wrapper.
"""
import copy,hashlib,json,os,re,subprocess,sys,tempfile,zipfile,shutil
from pathlib import Path
import direct_translation_candidate as direct
from normalize_translation_candidate import NORMATIVE_SHA
import standard_entry
CORE_SHA='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
SOURCE_CHECKER_HELPER_SHA='f59af65b00c311e0c1225a7faa73927b82f636073e77e69f59d37b054a2dbaaf'
MERGE_SHA='fdedd0a1208af3092ecbde4d392176c39b94f8d762f2a1a5351cfd94c17f0f58'
KIT_PINS={'bind-native-scalar-next/src/direct_legacy_amd64.py': '0bd94d3b6587a86e50d095938856283f29ca82d955ff80179eeac98b7887da16', 'bind-native-scalar-next/src/legacy_admission.py': '2d9e774eddbda0784710c0250f36cdb0a95abe6070e877f53507b535d8ef0b5f', 'bind-native-scalar-next/src/abi64.py': 'fffb9c49c142ecba5aa7650dc68ea01f7fd50b3931f66d9385673527aa3a9d3a', 'bind-freestanding-i386-probe/src/i386.py': 'ffcccc3fc779c729c2b44d8ceef1d0eb38bed7f0937ad5858883b92a2ac0fd36', 'bind-freestanding-i386-probe/src/x86_64.py': '6af03c903554228d817ad7d3786aef247036f3a6e537dc4b852b426d8283f2ec', 'bind-v35-bounded-large-native/component/stable_module_build.py': '42c68590048a4825495215fa41c6bd541935a6403b88e70f1a67699f57d4f332'}
COMPONENT_PINS={'native_library.py': '88c780a86c28b82216f05c875794b10c151a04b9793c417a25e587dde262e998', 'native_emit.py': '27a4eca2fce6412400b655f22e5519dafa97ff7154941c533c86244619691e51', 'native_admission.py': '50898475847cafe75e84ec5dc0abaf7da0f248f63c08548129458374954499e3'}
TOOL_PINS={'/usr/bin/objcopy': '403f90bbd5d26c8ab9a2ad51f56255b812e8858a83aa8740ee71791071ddb580', '/usr/bin/ld': 'd2766988b6a1b1d1518cdc09242e726d1f24e151e16410ada3092b11ffd9081b', '/usr/bin/ar': 'f8fe09d485b40b1d47c534c96f5cbaaa9148e247aa0494c087104421f48ac5eb', '/usr/bin/nm': 'ddb55c0685721bf494aa2d090056b8b32a40614ad4464b305896f527d882c3c1', '/usr/bin/readelf': '4a387d80a70e6e97ef940a666fab59d5c38e7cf19ff907192fa983cb8505a7de', '/usr/bin/objdump': '96afb8521834982d0e711b5d6e9785252bf82129fb0106b93a6bd54d83fae11f'}
def h(b):return hashlib.sha256(b).hexdigest()
def fileh(p):
 z=hashlib.sha256()
 with p.open('rb')as f:
  for v in iter(lambda:f.read(1024*1024),b''):z.update(v)
 return z.hexdigest()
def rootid(s):
 e=s['entry'];return e['package']+'@'+e['version']+'::'+e['def']
def split(f):
 c,n=f.split('::',1);p,v=c.split('@',1);return {'package':p,'version':v,'def':n}
def invoke(args,*,read_json,canon,file_pin,pin_validate,core_identity,publish_files,need):
 here=Path(__file__).resolve().parent;root=here.parent;cli=here/'bind';comp=root/'bind-native-cabi-v90';source_verifier=root/'bind-source-independent-checker-v92';base=root/'bind-native-scalar-next/src';old=root/'bind-freestanding-i386-probe/src'
 def verify():
  need(all((comp/n).is_file()and fileh(comp/n)==v for n,v in COMPONENT_PINS.items())and all((root/n).is_file()and fileh(root/n)==v for n,v in KIT_PINS.items())and fileh(here/'standard_multi_image_linker.py')==MERGE_SHA and (source_verifier/'source_checker_build.py').is_file()and fileh(source_verifier/'source_checker_build.py')==SOURCE_CHECKER_HELPER_SHA,'E_ENGINE','exact historical native carrier/IR verifier/union and current adapter differ')
 verify();need('native_library'not in sys.modules,'E_ENGINE','fresh isolated direct native target');sys.path.insert(0,str(old));sys.path.insert(0,str(base));sys.path.insert(0,str(comp));import native_library as G
 from i386 import Reject as NativeReject
 sys.path.insert(0,str(source_verifier));import source_checker_build as SC
 import standard_multi_image_linker as U
 sys.path.insert(0,str(root/'bind-v35-bounded-large-native/component'));import stable_module_build as S
 try:
  need(args.standard=='bind-0.1'and args.source is not None and args.package is None and not any((args.package_entry,args.library_lock,args.library_dir,args.core_sha256))and args.core.resolve()==args.target_default_core.resolve(),'E_INPUT','C ABI target requires exact ordinary canonical --source --standard bind-0.1; no alternate authority/core/lock')
  need(args.source.is_file()and not args.source.is_symlink()and args.source.stat().st_size<=8*1024*1024,'E_INPUT','bounded exact regular canonical source')
  raw=fileh(args.source);s=read_json(args.source);p=file_pin(s);need(fileh(args.source)==raw,'E_STALE','source changed')
  if args.pin:pin_validate(read_json(args.pin),p)
  need(s.get('schema')=='bind-standard-bundle-v0.1'and s.get('port_encoding')=='direct-static-v1' and s.get('invoke_encoding')=='named-callable-compat-v1' and s.get('types')=={}and s.get('role_scope')==[] and not s.get('constraints'),'E_TARGET_UNSUPPORTED','ordinary role-free pure direct static source only')
  need(isinstance(s.get('packages'),list)and all(not pac.get('imports')and not any(m.get('imports')for m in pac.get('modules',{}).values())for pac in s['packages']),'E_TARGET_UNSUPPORTED','explicit host/library imports have no reviewed C ABI target capability mapping; no implicit grant')
  d=direct.mod();wire,registry,labels=direct.decode(s);defs=d.defs_raw(s);pub=set()
  for pac in s['packages']:
   coord=pac['id']+'@'+pac['version']+'::'
   pub.update(coord+x for x in pac.get('exports',[])if coord+x in defs)
  exports={}
  for a in args.cabi_export:
   need(isinstance(a,str)and a.count('=')==1,'E_INPUT','--cabi-export alias=qualified DefID');alias,f=a.split('=',1);need(alias not in exports and f in pub,'E_SCOPE','explicit unique alias and actual exported canonical DefID required');exports[alias]=f
  need(rootid(s) in exports.values(),'E_SCOPE','primary actual source root must be explicitly C-ABI-exported')
  fuel=args.cabi_fuel if args.cabi_fuel is not None else 10_000_000
  need(type(fuel)is int and 1<=fuel<=10_000_000,'E_INPUT','native C ABI per-call fuel 1..10000000')
  out=args.output.absolute();need(re.fullmatch(r'lib[A-Za-z][A-Za-z0-9_]{0,50}\.so',out.name),'E_OUTPUT','C ABI output requires new libNAME.so')
  hdr=out.parent/'bind_cabi.h';obj=out.with_suffix('.o');arc=out.with_suffix('.a');mf=(args.manifest or Path(str(out)+'.manifest.json')).absolute()
  need(len({v.resolve()for v in (out,hdr,obj,arc,mf)})==5 and all(v.parent.is_dir()and not os.path.lexists(v)for v in (out,hdr,obj,arc,mf)),'E_OUTPUT','new distinct .so/.a/header/direct object/manifest required')
  core=root/standard_entry.CORE_REL;need(core.is_file()and fileh(core)==CORE_SHA==standard_entry.CORE_SHA,'E_ENGINE','exact standard checker unavailable')
  def verify_tools():
   need(all(Path(n).is_file()and fileh(Path(n))==v for n,v in TOOL_PINS.items()),'E_ENGINE','exact known local GCC/ELF tools differ; no fallback install')
  verify_tools()
  with tempfile.TemporaryDirectory(prefix='bind-native-cabi-source-target-')as td:
   w=Path(td);env={'PATH':os.defpath,'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','HOME':str(w),'PYTHONDONTWRITEBYTECODE':'1'}
   def call(cmd,timeout=120,expect_json=True):
    try:r=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=timeout,env=env,cwd=w)
    except subprocess.TimeoutExpired as e:raise G.Refusal('E_TIMEOUT','actual C ABI target checker/tool timed out')from e
    need(len(r.stdout)<=64*1024*1024 and len(r.stderr)<=4*1024*1024,'E_RESOURCE','actual tool output exceeds bound')
    if expect_json:
     try:x=json.loads(r.stdout)
     except (ValueError,UnicodeError)as e:raise G.Refusal('E_ENGINE','actual checker returned no valid JSON')from e
     need(isinstance(x,dict)and type(x.get('ok'))is bool and (r.returncode==0)==x['ok'],'E_ENGINE','actual checker status mismatch')
     if not x['ok']:raise G.Refusal(x.get('code','E_TARGET_UNSUPPORTED'),x.get('error',x.get('message','actual checker rejected')))
     return x
    need(r.returncode==0,'E_TARGET_UNSUPPORTED','actual native ELF/link tool refused: '+r.stderr.decode('utf8','replace')[:4000])
    return {'stdout':r.stdout.decode('utf8','replace'),'stderr':r.stderr.decode('utf8','replace'),'exit_code':r.returncode}
   # Each explicit export is a separately checked root projection of the
   # exact same graph, not a second saved authority or a manufactured Gate.
   checked={};irs={};allf=set();common=copy.deepcopy(s);common.pop('entry')
   for i,f in enumerate(sorted(exports.values())):
    projected=copy.deepcopy(s);projected['entry']=split(f);pr=copy.deepcopy(projected);pr.pop('entry');need(canon(pr)==canon(common),'E_PIN','entry projection may differ only in root')
    ss=w/f'source-{i}.json';ss.write_bytes(canon(projected));psh=h(canon(projected))
    pre=call([cli,'check','--standard','bind-0.1','--source',ss]);ck=pre['core']
    need(pre['status']=='standard_source_checked_not_business_accepted'and pre['program']['source_sha256']==psh and pre['business_accepted']is False and pre['workspace_created']is False and pre['engine']['sha256']==CORE_SHA and ck['entry']==f and ck['effect_mask']==0 and ck['requires_atomic']is False and ck['may_pause']is False and ck['independent_transport_verified']is True,'E_PIN','actual public standard source-check root/effects differ')
    lowered=direct.checked_transport_for_target(projected);trp=w/f'transport-{i}.json';trp.write_bytes(canon(lowered));tsh=h(canon(lowered));need(tsh==pre['transport_source_sha256'],'E_PIN','actual source-check lowered transport differs')
    tr=call([core,'translate',trp,'--expect-source-sha',tsh]);ir=tr['ir'];ih=h(canon(ir));ip=w/f'ir-{i}.json';ip.write_bytes(canon(ir))
    need(tr['source_sha256']==tsh and tr['entry']==f and tr['checked_ir_sha256']==ih==ck['checked_ir_sha256'] and tr['resolved_graph_sha256']==ck['resolved_graph_sha256'] and tr['independent_transport_verified']is True and ir.get('schema')==1 and ir.get('imports')==[] and not ir.get('constraints')and not ir.get('atomic_regions'),'E_PIN','actual translated independently verified pure IR differs')
    ic=call([core,'check-ir',ip,'--expect-ir-sha',ih]);need(ic['entry']==f and ic['checked_ir_sha256']==ih and ic['independent_transport_verified']is True and ic['effect_mask']==0 and not ic['requires_atomic']and not ic['may_pause'],'E_PIN','actual independent IR recheck differs')
    fs={x['id']for x in ir['functions']};need(fs<=set(defs)and f in fs,'E_SCOPE','actual checked IR contains unsupported derived/dynamic definitions');allf|=fs
    irs[f]=ir;checked[f]={'actual_public_source_check':pre,'checked_ir_sha256':ih,'wire_schema':ir['schema'],'projected_source_sha256':psh,'transport_source_sha256':tsh,'independent_ir_check':ic,'checked_definition_ids':sorted(fs)}
   need(allf==set(defs),'E_SCOPE','selected roots do not actually check every emitted source definition')
   union,descriptors=U.merge(S,irs,rootid(s));uh=h(canon(union));up=w/'union.json';up.write_bytes(canon(union));union_checks={};old_checks={}
   try:source_checker,built_checker=SC.build(source_verifier,w/'source-checker')
   except SC.Refusal as e:raise G.Refusal('E_ENGINE','actual independent verifier source build refused: '+str(e))from e
   for i,f in enumerate(sorted(irs)):
    x=call([core,'check-ir',up,'--expect-ir-sha',uh,'--entry',f]);need(x['entry']==f and x['checked_ir_sha256']==uh and x['checked_ir_raw_sha256']==uh and x['independent_transport_verified']and x['effect_mask']==0 and not x['requires_atomic']and not x['may_pause'],'E_PIN','actual current independent merged root IR check differs')
    union_checks[f]=x;oo={**union,'entry':next(k['index']for k in union['functions']if k['id']==f)};op=w/('source-check-root-'+str(i)+'.json');op.write_bytes(canon(oo))
    y=call([source_checker,'check-ir',op]);need(y['entry']==f and y['functions']==len(union['functions'])and y['imports']==0 and y['source_kind']=='source_built_wave1_independent_ir','E_PIN','actual source-built independent carrier verifier differs');old_checks[f]={'receipt':y,'checked_input_sha256':h(canon(oo))}
   ob,header,mapping=G.build(union,defs,exports,fuel)
   raw_obj=w/'raw.o';raw_obj.write_bytes(ob);localized=w/'direct.o';shared=w/out.name;static=w/arc.name
   internals=[v['internal_symbol']for v in mapping['functions'].values()]
   local=call(['/usr/bin/objcopy',*['--localize-symbol='+n for n in sorted(internals)],raw_obj,localized],expect_json=False)
   link=call(['/usr/bin/ld','-shared','--no-undefined','-soname',out.name,'--build-id=none','-z','noexecstack','-o',shared,localized],expect_json=False)
   archive=call(['/usr/bin/ar','rcsD',static,localized],expect_json=False)
   nm='/usr/bin/nm';elf='/usr/bin/readelf'
   dyn=call([nm,'-D','--defined-only',shared],expect_json=False);syms={r.split()[-1]for r in dyn['stdout'].splitlines()if r.strip()}
   sta=call([nm,'-g','--defined-only',static],expect_json=False);sy2={r.split()[-1]for r in sta['stdout'].splitlines()if len(r.split())==3}
   public_object=call([nm,'-g','--defined-only',localized],expect_json=False);sy3={r.split()[-1]for r in public_object['stdout'].splitlines()if len(r.split())==3}
   need(syms==sy2==sy3==set(exports),'E_ENGINE','actual direct object/shared/archive public symbols differ from stable explicit ABI')
   undefined=call([nm,'-D','--undefined-only',shared],expect_json=False);need(not undefined['stdout'].strip(),'E_ENGINE','direct native shared library unexpected dynamic references')
   obj_undefined=call([nm,'-u',localized],expect_json=False);need(not obj_undefined['stdout'].strip(),'E_ENGINE','direct native object unexpected external symbols')
   dynamic=call([elf,'-h','-l','-d','-r','-W',shared],expect_json=False);text=dynamic['stdout'];need('ELF64'in text and 'Advanced Micro Devices X86-64'in text and 'DYN (Shared object file)'in text and ('['+out.name+']')in text and '(NEEDED)'not in text and '(INIT)'not in text and '(FINI)'not in text and '(INIT_ARRAY)'not in text and '(FINI_ARRAY)'not in text and 'There are no relocations in this file.'in text,'E_ENGINE','actual direct library platform/dependency/initializer/relocations differ')
   obj_receipt=call([elf,'-h','-r','-W',localized],expect_json=False);need('REL (Relocatable file)'in obj_receipt['stdout'] and 'R_X86_64_PC32'in obj_receipt['stdout'],'E_ENGINE','actual direct ET_REL relocation evidence missing')
   audit=call(['/usr/bin/objdump','-dr',localized],expect_json=False)
   verify();verify_tools()
   try:SC.verify(source_verifier,SC.load(source_verifier))
   except SC.Refusal as e:raise G.Refusal('E_ENGINE','source checker build pins changed: '+str(e))from e
   need(fileh(core)==CORE_SHA and fileh(args.source)==raw and fileh(up)==uh and fileh(source_checker)==built_checker['actual_checker_sha256'],'E_STALE','exact source/checker/tool/union changed')
   blobs=[(out,shared.read_bytes()),(arc,static.read_bytes()),(obj,localized.read_bytes()),(hdr,header.encode())]
   receipt={'schema':'bind-direct-native-c-abi-source-checker-target-manifest-v1','target':'c-abi-native-source','program':p,'source_sha256':p['source_sha256'],'source_graph_without_entry_sha256':h(canon(common)),'checked_ir_sha256':checked[rootid(s)]['checked_ir_sha256'],'checked_roots':checked,'union_ir_sha256':uh,'union_root_checks':union_checks,'source_built_independent_root_checks':old_checks,'independent_verifier_source_build':built_checker,'historical_verifier_binary_required':False,'union_def_descriptor_sha256':descriptors,'core_sha256':CORE_SHA,'normative_sha256':NORMATIVE_SHA,'source_map':mapping,'raw_direct_object_sha256':h(ob),'artifacts':{n.name:h(b)for n,b in blobs},'actual_public_symbols':dyn,'actual_static_symbols':sta,'actual_object_symbols':public_object,'actual_undefined_symbols':undefined,'actual_elf_header_dynamic':dynamic,'actual_object_header_relocations':obj_receipt,'actual_objdump':audit,'actual_localize':local,'actual_link':link,'actual_archive':archive,'actual_tool_pins':TOOL_PINS,'authority_scope':'source-checked directly emitted Bind AMD64 machine ET_REL + link; not business accepted, no workspace created, no new language primitive; no C/assembly generator, interpreter or runtime','business_accepted':False,'platform_scope':'real Linux x86-64 SysV ELF; C/C++ consumers verified separately; Rust/Android/Windows untested','resource_scope':'bounded acyclic internal calls, private per-call exact instruction fuel 1..10000000, caller valid aligned live output pointer; error status and output unchanged on non-success; no global context'}
   mb=canon(receipt)+b'\n';publish_files([*blobs,(mf,mb)]);need(all(fileh(n)==h(b)for n,b in [*blobs,(mf,mb)]),'E_OUTPUT','published direct native ABI artifacts changed')
  return {'ok':True,'status':'compiled','target':'c-abi-native-source','artifact':str(out),'artifact_sha256':fileh(out),'static_archive':str(arc),'static_archive_sha256':fileh(arc),'direct_object':str(obj),'direct_object_sha256':fileh(obj),'header':str(hdr),'manifest':str(mf),'manifest_sha256':fileh(mf),'program':p,'checked_ir_sha256':receipt['checked_ir_sha256'],'union_ir_sha256':uh,'exports':mapping['exports'],'fuel':fuel,'business_accepted':False,'publication':'derived_artifact_only','execution':'direct_bind_amd64_machine_library_source_checker'},0
 except G.Refusal as e:return {'ok':False,'code':e.code,'error':str(e),'published':False},1
 except (NativeReject,ValueError) as e:return {'ok':False,'code':'E_TARGET_UNSUPPORTED','error':str(e),'published':False},1
