"""Existing compile-target -> real direct Bind AMD64 fixed product C ABI shared/static library from authoritative
checked canonical standard source. No foreign origin, C/assembly generation, or interpreter wrapper.
"""
import copy,hashlib,json,os,re,subprocess,sys,tempfile,zipfile,shutil
from pathlib import Path
import direct_translation_candidate as direct
from normalize_translation_candidate import NORMATIVE_SHA
import standard_entry
CORE_SHA='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
CARRIER_CORE_REL='bind-native-v19-gc-resource-runtime-kit/shared/bind-core'
CARRIER_CORE_SHA='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
MERGE_SHA='fdedd0a1208af3092ecbde4d392176c39b94f8d762f2a1a5351cfd94c17f0f58'
KIT_PINS={'bind-native-product-io-next/src/direct_product_io.py': '9da869892b36842b3af7c14c6049641fa5548a281fce2c19616ebcda088a95f2', 'bind-native-product-io-next/src/product_io_plan.py': 'fb06c0b6f8b843348b9f2da9169425388540e5460427a83363ae1b792fcaa5ac', 'bind-native-product-next/src/direct_product.py': 'cf52bd9258c4ac1b0a5ec63c32f35d62b821afeea9ea891098d64cb480eaf0ea', 'bind-native-product-next/src/product_plan.py': 'a9b9db5c8ee3bfc90b183c4cee3cecab462ad9a2861961f23b67731aa2dfe415', 'bind-native-recursive-next/src/direct_recursive.py': '81dc30bd012ddc7460018728b0b20cdbdc5bd9f25b469ebbe03c8f9754b9b2d6', 'bind-native-recursive-next/src/recursive_plan.py': 'f7741aeb4a185362cfa2d1238355010bb1aca76381a855ed02a64c96994eda6f', 'bind-native-recursive-next/src/legacy_recursive_admission.py': '355df177662a9d6361491b9dc8c29db40f8939cafe0bdcad736da5142b469e13', 'bind-native-recursive-next/src/mixed_recursive_admission.py': 'efb539343966fcb7ce75aa18ec9803e53ef01996641abd532354867f8a2a3ac3', 'bind-native-mixed-next/src/direct_mixed.py': 'c59d7e6005f911de9f44c97945a7a5244ca5e2464238064887eea305fa7e9d81', 'bind-native-mixed-next/src/mixed_admission.py': '79cdfaad72f00de888b1988261c5e07437b34d3b2c6058a84f8cd70c8558c41b', 'bind-native-mixed-next/src/mixed_numeric.py': '2dcd4a0f0f0fd932dfc39a6d63100c157950aacfcf8cb25e2e28fc189007afa2', 'bind-native-scalar-next/src/direct_typed.py': '63236e0aabc3b3eee78b541b00a8744dd4ca941be7b64b7524567a96be000581', 'bind-native-scalar-next/src/typed_admission.py': '3115520015d2a3645f603b60ebb25515cb535f3cf34dd1fb7e56e0cf8d8f67bb', 'bind-native-scalar-next/src/abi64.py': 'fffb9c49c142ecba5aa7650dc68ea01f7fd50b3931f66d9385673527aa3a9d3a', 'bind-machine-core-probe/src/layout.py': 'cf3e1fb2052f5a36abcb82323643ed7819a49d139ed3378812165831125ca556', 'bind-machine-core-probe/src/typed32.py': 'e3d8ec6bb8be68d019ad63a8c61dd63402fe4e6b70059b6bed120a97f03e078d', 'bind-machine-core-probe/src/x86_operands.py': 'cc96121bc70eb8f06240171fa992c355c42fa83c7321d79043ac7fb8e630df65', 'bind-freestanding-i386-probe/src/i386.py': 'ffcccc3fc779c729c2b44d8ceef1d0eb38bed7f0937ad5858883b92a2ac0fd36', 'bind-freestanding-i386-probe/src/x86_64.py': '6af03c903554228d817ad7d3786aef247036f3a6e537dc4b852b426d8283f2ec', 'bind-selfhost-v2-ir-cli-probe/build/bind': '055ceacbcc28156825a258634bc4f55dc04db3d43cc21e842d6ef5f6d0fe1830', 'bind-v35-bounded-large-native/component/stable_module_build.py': '42c68590048a4825495215fa41c6bd541935a6403b88e70f1a67699f57d4f332'}
COMPONENT_PINS={'product_cabi.py': '8aeb79c5a3f5745bd2dd3df3e3093c23b76d8f88ee49406653df1609c563235b'}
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
 here=Path(__file__).resolve().parent;root=here.parent;cli=here/'bind';comp=root/'bind-product-cabi-v91';base=root/'bind-native-scalar-next/src';old=root/'bind-freestanding-i386-probe/src'
 def verify():
  need(all((comp/n).is_file()and fileh(comp/n)==v for n,v in COMPONENT_PINS.items())and all((root/n).is_file()and fileh(root/n)==v for n,v in KIT_PINS.items())and fileh(here/'standard_multi_image_linker.py')==MERGE_SHA and fileh(root/CARRIER_CORE_REL)==CARRIER_CORE_SHA,'E_ENGINE','exact historical native carrier/IR verifier/union and current adapter differ')
 verify();need('product_cabi'not in sys.modules,'E_ENGINE','fresh isolated direct native product target');sys.path.insert(0,str(old));sys.path.insert(0,str(base));sys.path.insert(0,str(root/'bind-native-product-next/src'));sys.path.insert(0,str(root/'bind-native-product-io-next/src'));sys.path.insert(0,str(comp));import product_cabi as G
 from i386 import Reject as NativeReject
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
  hdr=out.parent/'bind_product_cabi.h';obj=out.with_suffix('.o');arc=out.with_suffix('.a');mf=(args.manifest or Path(str(out)+'.manifest.json')).absolute()
  need(len({v.resolve()for v in (out,hdr,obj,arc,mf)})==5 and all(v.parent.is_dir()and not os.path.lexists(v)for v in (out,hdr,obj,arc,mf)),'E_OUTPUT','new distinct .so/.a/header/direct object/manifest required')
  core=root/standard_entry.CORE_REL;need(core.is_file()and fileh(core)==CORE_SHA==standard_entry.CORE_SHA,'E_ENGINE','exact standard checker unavailable')
  def verify_tools():
   need(all(Path(n).is_file()and fileh(Path(n))==v for n,v in TOOL_PINS.items()),'E_ENGINE','exact known local GCC/ELF tools differ; no fallback install')
  verify_tools()
  with tempfile.TemporaryDirectory(prefix='bind-native-product-cabi-target-')as td:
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
   checked={};irs={};carrier_irs={};allf=set();common=copy.deepcopy(s);common.pop('entry')
   for i,f in enumerate(sorted(exports.values())):
    projected=copy.deepcopy(s);projected['entry']=split(f);pr=copy.deepcopy(projected);pr.pop('entry');need(canon(pr)==canon(common),'E_PIN','entry projection may differ only in root')
    ss=w/f'source-{i}.json';ss.write_bytes(canon(projected));psh=h(canon(projected))
    pre=call([cli,'check','--standard','bind-0.1','--source',ss]);ck=pre['core']
    need(pre['status']=='standard_source_checked_not_business_accepted'and pre['program']['source_sha256']==psh and pre['business_accepted']is False and pre['workspace_created']is False and pre['engine']['sha256']==CORE_SHA and ck['entry']==f and ck['effect_mask']==0 and ck['requires_atomic']is False and ck['may_pause']is False and ck['independent_transport_verified']is True,'E_PIN','actual public standard source-check root/effects differ')
    lowered=direct.checked_transport_for_target(projected);trp=w/f'transport-{i}.json';trp.write_bytes(canon(lowered));tsh=h(canon(lowered));need(tsh==pre['transport_source_sha256'],'E_PIN','actual source-check lowered transport differs')
    tr=call([core,'translate',trp,'--expect-source-sha',tsh]);ir=tr['ir'];ih=h(canon(ir));ip=w/f'ir-{i}.json';ip.write_bytes(canon(ir))
    need(tr['source_sha256']==tsh and tr['entry']==f and tr['checked_ir_sha256']==ih==ck['checked_ir_sha256'] and tr['resolved_graph_sha256']==ck['resolved_graph_sha256'] and tr['independent_transport_verified']is True,'E_PIN','actual translated independently verified source identity differs')
    need((set(ir)=={'schema','entry','functions','imports'} and ir['schema']==1 and ir['imports']==[]) or (set(ir)=={'schema','source_schema','entry','functions','imports','constraints','atomic_regions'} and ir['schema']==5 and ir['source_schema']==1 and ir['imports']==[] and ir['constraints']==[] and ir['atomic_regions']==[]),'E_TARGET_UNSUPPORTED','actual pure ordinary schema1 or empty-effect schema5 product transport required')
    ic=call([core,'check-ir',ip,'--expect-ir-sha',ih]);need(ic['entry']==f and ic['checked_ir_sha256']==ih and ic['independent_transport_verified']is True and ic['effect_mask']==0 and not ic['requires_atomic']and not ic['may_pause'],'E_PIN','actual independent IR recheck differs')
    fs={x['id']for x in ir['functions']};need(fs<=set(defs)and f in fs,'E_SCOPE','actual checked IR contains unsupported derived/dynamic definitions');allf|=fs
    # Same exact source is actually translated by the original V19
    # product-carrier-era core. We never strip fields or fabricate schema1.
    carrier=root/CARRIER_CORE_REL
    ctr=call([carrier,'translate',trp,'--expect-source-sha',tsh]);ci=ctr['ir'];cih=h(canon(ci));cip=w/f'carrier-{i}.json';cip.write_bytes(canon(ci))
    need(ctr['source_sha256']==tsh and ctr['entry']==f and ctr['checked_ir_sha256']==cih and ctr['resolved_graph_sha256']==tr['resolved_graph_sha256'] and ctr['independent_transport_verified'] is True and set(ci)=={'schema','entry','functions','imports'}and ci['schema']==1 and all(ci[k]==ir[k]for k in ('entry','functions','imports')),'E_PIN','actual original carrier translation not exactly the same current checked function/port/instruction semantics')
    cic=call([carrier,'check-ir',cip,'--expect-ir-sha',cih]);need(cic['checked_ir_sha256']==cih and cic['entry']==f and cic['independent_transport_verified'] is True and cic['effect_mask']==0 and not cic['requires_atomic']and not cic['may_pause'],'E_PIN','actual original carrier checked IR differs')
    carrier_irs[f]=ci
    irs[f]=ir;checked[f]={'actual_public_source_check':pre,'checked_ir_sha256':ih,'wire_schema':ir['schema'],'projected_source_sha256':psh,'transport_source_sha256':tsh,'independent_ir_check':ic,'checked_definition_ids':sorted(fs),'actual_original_carrier_translate_sha256':h(canon(ctr)),'carrier_ir_sha256':cih,'original_carrier_independent_check':cic,'exact_same_current_and_original_function_table':True}
   need(allf==set(defs),'E_SCOPE','selected roots do not actually check every emitted source definition')
   union,descriptors=U.merge(S,irs,rootid(s));uh=h(canon(union));up=w/'union.json';up.write_bytes(canon(union));carrier_union,carrier_descriptors=U.merge(S,carrier_irs,rootid(s));cuh=h(canon(carrier_union));cup=w/'carrier-union.json';cup.write_bytes(canon(carrier_union));need(descriptors==carrier_descriptors and all(union[k]==carrier_union[k]for k in ('entry','functions','imports')),'E_PIN','actual independently translated merged carrier functions differ');union_checks={};carrier_checks={};old_checks={}
   old_verifier=root/'bind-selfhost-v2-ir-cli-probe/build/bind'
   for i,f in enumerate(sorted(irs)):
    x=call([core,'check-ir',up,'--expect-ir-sha',uh,'--entry',f]);need(x['entry']==f and x['checked_ir_sha256']==uh and x['checked_ir_raw_sha256']==uh and x['independent_transport_verified']and x['effect_mask']==0 and not x['requires_atomic']and not x['may_pause'],'E_PIN','actual current independent merged root IR check differs')
    union_checks[f]=x;z=call([root/CARRIER_CORE_REL,'check-ir',cup,'--entry',f,'--expect-ir-sha',cuh]);need(z['entry']==f and z['checked_ir_sha256']==cuh and z['checked_ir_raw_sha256']==cuh and z['independent_transport_verified']and z['effect_mask']==0 and not z['requires_atomic']and not z['may_pause'],'E_PIN','actual original carrier merged root check differs');carrier_checks[f]=z;oo={**carrier_union,'entry':next(k['index']for k in carrier_union['functions']if k['id']==f)};op=w/('legacy-root-'+str(i)+'.json');op.write_bytes(canon(oo))
    y=call([old_verifier,'check-ir',op]);need(y['entry']==f and y['functions']==len(union['functions'])and y['imports']==0 and y['source_kind']=='verified_selfhost_ir','E_PIN','actual historical independent direct carrier checker differs');old_checks[f]={'receipt':y,'checked_input_sha256':h(canon(oo))}
   ob,header,mapping=G.build(carrier_union,defs,exports,fuel)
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
   verify();verify_tools();need(fileh(core)==CORE_SHA and fileh(args.source)==raw and fileh(up)==uh and fileh(cup)==cuh,'E_STALE','exact source/checker/tool/union changed')
   blobs=[(out,shared.read_bytes()),(arc,static.read_bytes()),(obj,localized.read_bytes()),(hdr,header.encode())]
   receipt={'schema':'bind-direct-native-product-c-abi-target-public-manifest-v1','target':'c-abi-native-product','program':p,'source_sha256':p['source_sha256'],'source_graph_without_entry_sha256':h(canon(common)),'checked_ir_sha256':checked[rootid(s)]['checked_ir_sha256'],'checked_roots':checked,'union_ir_sha256':uh,'union_root_checks':union_checks,'original_carrier_core_sha256':CARRIER_CORE_SHA,'carrier_union_ir_sha256':cuh,'carrier_union_root_checks':carrier_checks,'legacy_direct_checker_root_checks':old_checks,'union_def_descriptor_sha256':descriptors,'core_sha256':CORE_SHA,'normative_sha256':NORMATIVE_SHA,'source_map':mapping,'raw_direct_object_sha256':h(ob),'artifacts':{n.name:h(b)for n,b in blobs},'actual_public_symbols':dyn,'actual_static_symbols':sta,'actual_object_symbols':public_object,'actual_undefined_symbols':undefined,'actual_elf_header_dynamic':dynamic,'actual_object_header_relocations':obj_receipt,'actual_objdump':audit,'actual_localize':local,'actual_link':link,'actual_archive':archive,'actual_tool_pins':TOOL_PINS,'authority_scope':'source-checked directly emitted Bind AMD64 machine ET_REL + link; not business accepted, no workspace created, no new language primitive; no C/assembly generator, interpreter or runtime','business_accepted':False,'platform_scope':'real Linux x86-64 SysV ELF; C/C++ consumers verified separately; Rust/Android/Windows untested','resource_scope':'bounded acyclic original product frames; per-call private fuel/activation context, static stack <=16KiB, exact size/tag/aligned/disjoint POD views; caller guarantees valid live memory and no concurrent mutation; all input copied before execution, output only on success; no global context'}
   mb=canon(receipt)+b'\n';publish_files([*blobs,(mf,mb)]);need(all(fileh(n)==h(b)for n,b in [*blobs,(mf,mb)]),'E_OUTPUT','published direct native ABI artifacts changed')
  return {'ok':True,'status':'compiled','target':'c-abi-native-product','artifact':str(out),'artifact_sha256':fileh(out),'static_archive':str(arc),'static_archive_sha256':fileh(arc),'direct_object':str(obj),'direct_object_sha256':fileh(obj),'header':str(hdr),'manifest':str(mf),'manifest_sha256':fileh(mf),'program':p,'checked_ir_sha256':receipt['checked_ir_sha256'],'union_ir_sha256':uh,'carrier_union_ir_sha256':cuh,'exports':mapping['exports'],'fuel':fuel,'business_accepted':False,'publication':'derived_artifact_only','execution':'direct_bind_amd64_fixed_product_machine_library'},0
 except G.Refusal as e:return {'ok':False,'code':e.code,'error':str(e),'published':False},1
 except (NativeReject,ValueError) as e:return {'ok':False,'code':'E_TARGET_UNSUPPORTED','error':str(e),'published':False},1
