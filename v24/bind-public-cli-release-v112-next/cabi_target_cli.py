"""Existing compile-target -> real C ABI shared/static library from authoritative
checked canonical standard source. No foreign origin or interpreter wrapper.
"""
import copy,hashlib,json,os,re,subprocess,sys,tempfile,zipfile,shutil
from pathlib import Path
import direct_translation_candidate as direct
from normalize_translation_candidate import NORMATIVE_SHA
import standard_entry
BASE_SHA='967c68d124c107633783342e55b3a34fe794a68dac1d2d116a0c792ff7b277a8'
CORE_SHA='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
CODEGEN_SHA='3972f6152014b117409779732bee0feee6c425969a135b901e61e3f6f1b3a29d'
TOOL_PINS={'/usr/bin/x86_64-linux-gnu-gcc-14': 'a23ecab8ff08f09ad8c80602c2c5df7f49e09c25905cb8975902e101bf72635f', '/usr/bin/x86_64-linux-gnu-ar': 'f8fe09d485b40b1d47c534c96f5cbaaa9148e247aa0494c087104421f48ac5eb', '/usr/bin/x86_64-linux-gnu-nm': 'ddb55c0685721bf494aa2d090056b8b32a40614ad4464b305896f527d882c3c1', '/usr/bin/x86_64-linux-gnu-readelf': '4a387d80a70e6e97ef940a666fab59d5c38e7cf19ff907192fa983cb8505a7de', '/usr/libexec/gcc/x86_64-linux-gnu/14/cc1': '02675980109a4a5496cddf67d5286de57942759edc830deaa525e36f9a2a0291', '/usr/bin/as': '07dd8551ea0aa065975e4dddb8e1bb7dc308d12d54eca22c3858db79467c7cb9', '/usr/bin/ld': 'd2766988b6a1b1d1518cdc09242e726d1f24e151e16410ada3092b11ffd9081b', '/usr/libexec/gcc/x86_64-linux-gnu/14/collect2': 'ea31a4cebd9df1b6428c463428d461ccecfe66c897936409d5b2cde0b3af9e27'}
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
 here=Path(__file__).resolve().parent;root=here.parent;cli=here/'bind';comp=root/'bind-c-abi-target-v89';base=root/'bind-java-execution-target-v85'
 def verify():
  need((comp/'cabi_codegen.py').is_file()and fileh(comp/'cabi_codegen.py')==CODEGEN_SHA and (base/'java_codegen.py').is_file()and fileh(base/'java_codegen.py')==BASE_SHA,'E_ENGINE','exact installed C ABI and structural generator differ')
 verify();need('cabi_codegen'not in sys.modules and 'java_codegen'not in sys.modules,'E_ENGINE','fresh isolated C ABI target generator');sys.path.insert(0,str(base));sys.path.insert(0,str(comp));import cabi_codegen as G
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
  gen=G.Generator(defs,exports);c_src,c_header,mapping=gen.generate()
  out=args.output.absolute();need(re.fullmatch(r'lib[A-Za-z][A-Za-z0-9_]{0,50}\.so',out.name),'E_OUTPUT','C ABI output requires new libNAME.so')
  hdr=out.parent/'bind_cabi.h';src=out.parent/'bind_cabi.c';arc=out.with_suffix('.a');mf=(args.manifest or Path(str(out)+'.manifest.json')).absolute()
  need(len({v.resolve()for v in (out,hdr,src,arc,mf)})==5 and all(v.parent.is_dir()and not os.path.lexists(v)for v in (out,hdr,src,arc,mf)),'E_OUTPUT','new distinct .so/.a/header/generated C/manifest required')
  core=root/standard_entry.CORE_REL;need(core.is_file()and fileh(core)==CORE_SHA==standard_entry.CORE_SHA,'E_ENGINE','exact standard checker unavailable')
  def verify_tools():
   need(all(Path(n).is_file()and fileh(Path(n))==v for n,v in TOOL_PINS.items()),'E_ENGINE','exact known local GCC/ELF tools differ; no fallback install')
  verify_tools()
  with tempfile.TemporaryDirectory(prefix='bind-c-abi-target-')as td:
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
    need(r.returncode==0,'E_TARGET_UNSUPPORTED','actual C compiler/ELF tool refused: '+r.stderr.decode('utf8','replace')[:4000])
    return {'stdout':r.stdout.decode('utf8','replace'),'stderr':r.stderr.decode('utf8','replace'),'exit_code':r.returncode}
   # Each explicit export is a separately checked root projection of the
   # exact same graph, not a second saved authority or a manufactured Gate.
   checked={};allf=set();common=copy.deepcopy(s);common.pop('entry')
   for i,f in enumerate(sorted(exports.values())):
    projected=copy.deepcopy(s);projected['entry']=split(f);pr=copy.deepcopy(projected);pr.pop('entry');need(canon(pr)==canon(common),'E_PIN','entry projection may differ only in root')
    ss=w/f'source-{i}.json';ss.write_bytes(canon(projected));psh=h(canon(projected))
    pre=call([cli,'check','--standard','bind-0.1','--source',ss]);ck=pre['core']
    need(pre['status']=='standard_source_checked_not_business_accepted'and pre['program']['source_sha256']==psh and pre['business_accepted']is False and pre['workspace_created']is False and pre['engine']['sha256']==CORE_SHA and ck['entry']==f and ck['effect_mask']==0 and ck['requires_atomic']is False and ck['may_pause']is False and ck['independent_transport_verified']is True,'E_PIN','actual public standard source-check root/effects differ')
    lowered=direct.checked_transport_for_target(projected);trp=w/f'transport-{i}.json';trp.write_bytes(canon(lowered));tsh=h(canon(lowered));need(tsh==pre['transport_source_sha256'],'E_PIN','actual source-check lowered transport differs')
    tr=call([core,'translate',trp,'--expect-source-sha',tsh]);ir=tr['ir'];ih=h(canon(ir));ip=w/f'ir-{i}.json';ip.write_bytes(canon(ir))
    need(tr['source_sha256']==tsh and tr['entry']==f and tr['checked_ir_sha256']==ih==ck['checked_ir_sha256'] and tr['resolved_graph_sha256']==ck['resolved_graph_sha256'] and tr['independent_transport_verified']is True and ir.get('schema')in (1,4,5)and ir.get('imports')==[] and not ir.get('constraints')and not ir.get('atomic_regions'),'E_PIN','actual translated independently verified pure IR differs')
    ic=call([core,'check-ir',ip,'--expect-ir-sha',ih]);need(ic['entry']==f and ic['checked_ir_sha256']==ih and ic['independent_transport_verified']is True and ic['effect_mask']==0 and not ic['requires_atomic']and not ic['may_pause'],'E_PIN','actual independent IR recheck differs')
    fs={x['id']for x in ir['functions']};need(fs<=set(defs)and f in fs,'E_SCOPE','actual checked IR contains unsupported derived/dynamic definitions');allf|=fs
    checked[f]={'actual_public_source_check':pre,'checked_ir_sha256':ih,'wire_schema':ir['schema'],'projected_source_sha256':psh,'transport_source_sha256':tsh,'independent_ir_check':ic,'checked_definition_ids':sorted(fs)}
   need(allf==set(defs),'E_SCOPE','selected roots do not actually check every emitted source definition')
   cp=w/'bind_cabi.c';hp=w/'bind_cabi.h';cp.write_text(c_src,encoding='utf8');hp.write_text(c_header,encoding='utf8')
   obj=w/'bind_cabi.o';shared=w/out.name;static=w/arc.name
   gcc='/usr/bin/x86_64-linux-gnu-gcc-14';ar='/usr/bin/x86_64-linux-gnu-ar';nm='/usr/bin/x86_64-linux-gnu-nm';elf='/usr/bin/x86_64-linux-gnu-readelf'
   version=call([gcc,'--version'],expect_json=False)
   built=call([gcc,'-std=c11','-O2','-fPIC','-fno-stack-protector','-fno-ident','-Wall','-Wextra','-Werror=return-type','-c',cp,'-o',obj],expect_json=False)
   link=call([gcc,'-shared','-nostdlib','-Wl,--no-undefined','-Wl,-soname,'+out.name,'-Wl,--build-id=none','-o',shared,obj],expect_json=False)
   archive=call([ar,'rcsD',static,obj],expect_json=False)
   dyn=call([nm,'-D','--defined-only',shared],expect_json=False);syms={r.split()[-1]for r in dyn['stdout'].splitlines()if r.strip()}
   sta=call([nm,'-g','--defined-only',static],expect_json=False);sy2={r.split()[-1]for r in sta['stdout'].splitlines()if len(r.split())==3}
   need(syms==sy2==set(exports),'E_ENGINE','compiled shared/archive actual symbol sets differ from explicit stable ABI')
   undefined=call([nm,'-D','--undefined-only',shared],expect_json=False);need(not undefined['stdout'].strip(),'E_ENGINE','generated library unexpected dynamic references')
   dynamic=call([elf,'-h','-d','-W',shared],expect_json=False);text=dynamic['stdout'];need('ELF64'in text and 'Advanced Micro Devices X86-64'in text and 'DYN (Shared object file)'in text and ('['+out.name+']')in text and '(NEEDED)'not in text and '(INIT)'not in text and '(FINI)'not in text and '(INIT_ARRAY)'not in text and '(FINI_ARRAY)'not in text,'E_ENGINE','actual shared library platform/dependency/initializer differs')
   verify();verify_tools();need(fileh(core)==CORE_SHA and fileh(args.source)==raw,'E_STALE','exact source/checker/tool changed')
   blobs=[(out,shared.read_bytes()),(arc,static.read_bytes()),(src,cp.read_bytes()),(hdr,hp.read_bytes())]
   receipt={'schema':'bind-c-abi-target-public-manifest-v1','target':'c-abi','program':p,'source_sha256':p['source_sha256'],'source_graph_without_entry_sha256':h(canon(common)),'checked_ir_sha256':checked[rootid(s)]['checked_ir_sha256'],'checked_roots':checked,'core_sha256':CORE_SHA,'normative_sha256':NORMATIVE_SHA,'source_map':mapping,'artifacts':{n.name:h(b)for n,b in blobs},'actual_public_symbols':dyn,'actual_static_symbols':sta,'actual_undefined_symbols':undefined,'actual_elf_header_dynamic':dynamic,'actual_compiler':version,'actual_compile':built,'actual_link':link,'actual_archive':archive,'actual_tool_pins':TOOL_PINS,'authority_scope':'source-checked derived GCC C ABI libraries; not business accepted, no workspace created, no new language primitive; not direct Bind native backend','business_accepted':False,'platform_scope':'real Linux x86-64 GCC14 C11 ELF shared/static library; C/C++ consumers verified separately; Rust/Android/Windows untested','resource_scope':'finite terminating scalar computations, caller valid aligned live output pointer, no VM budget/step/stack/timing equivalence; traps return fixed status and leave output unmodified'}
   mb=canon(receipt)+b'\n';publish_files([*blobs,(mf,mb)]);need(all(fileh(n)==h(b)for n,b in [*blobs,(mf,mb)]),'E_OUTPUT','published C ABI artifacts changed')
  return {'ok':True,'status':'compiled','target':'c-abi','artifact':str(out),'artifact_sha256':fileh(out),'static_archive':str(arc),'static_archive_sha256':fileh(arc),'c_source':str(src),'header':str(hdr),'manifest':str(mf),'manifest_sha256':fileh(mf),'program':p,'checked_ir_sha256':receipt['checked_ir_sha256'],'exports':mapping['exports'],'business_accepted':False,'publication':'derived_artifact_only','execution':'actual_gcc_c11_elf_library'},0
 except G.Refusal as e:return {'ok':False,'code':e.code,'error':str(e),'published':False},1
