"""Existing compile-target -> real Java8 classfile/JAR from authoritative
checked canonical standard source. No foreign origin or interpreter wrapper.
"""
import copy,hashlib,json,os,re,subprocess,sys,tempfile,zipfile,shutil
from pathlib import Path
import direct_translation_candidate as direct
from normalize_translation_candidate import NORMATIVE_SHA
import standard_entry
CODEGEN_SHA='967c68d124c107633783342e55b3a34fe794a68dac1d2d116a0c792ff7b277a8'
CORE_SHA='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
JDK_PINS={'bin/java':'4b384afb65f3d79edb5b8d0a089e7d50073c954e7a0b2775fc4c47ca50355d70','lib/modules':'04c6a3549da9ce4b86d5c84c786709531dec5cb1f28389b719ec64bd75e023ac','release':'7c62f38a96da5ad023e5884844cf1b64b05d01b346065ae234d3b330995a7a11'}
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
 here=Path(__file__).resolve().parent;root=here.parent;cli=here/'bind';comp=root/'bind-java-execution-target-v85'
 def verify():
  need((comp/'java_codegen.py').is_file()and fileh(comp/'java_codegen.py')==CODEGEN_SHA,'E_ENGINE','exact installed Java target codegen differs')
 verify();need('java_codegen'not in sys.modules,'E_ENGINE','fresh isolated Java target generator');sys.path.insert(0,str(comp));import java_codegen as G
 try:
  need(args.standard=='bind-0.1'and args.source is not None and args.package is None and not any((args.package_entry,args.library_lock,args.library_dir,args.core_sha256))and args.core.resolve()==args.target_default_core.resolve(),'E_INPUT','Java target requires exact ordinary canonical --source --standard bind-0.1; no alternate authority/core/lock')
  need(args.source.is_file()and not args.source.is_symlink()and args.source.stat().st_size<=8*1024*1024,'E_INPUT','bounded exact regular canonical source')
  raw=fileh(args.source);s=read_json(args.source);p=file_pin(s);need(fileh(args.source)==raw,'E_STALE','source changed')
  if args.pin:pin_validate(read_json(args.pin),p)
  need(s.get('schema')=='bind-standard-bundle-v0.1'and s.get('port_encoding')=='direct-static-v1' and s.get('invoke_encoding')=='named-callable-compat-v1' and s.get('types')=={}and s.get('role_scope')==[] and not s.get('constraints'),'E_TARGET_UNSUPPORTED','ordinary role-free pure direct static source only')
  need(isinstance(s.get('packages'),list)and all(not pac.get('imports')and not any(m.get('imports')for m in pac.get('modules',{}).values())for pac in s['packages']),'E_TARGET_UNSUPPORTED','explicit host/library imports have no reviewed Java target capability mapping; no implicit grant')
  d=direct.mod();wire,registry,labels=direct.decode(s);defs=d.defs_raw(s);pub=set()
  for pac in s['packages']:
   coord=pac['id']+'@'+pac['version']+'::'
   pub.update(coord+x for x in pac.get('exports',[])if coord+x in defs)
  exports={}
  for a in args.java_export:
   need(isinstance(a,str)and a.count('=')==1,'E_INPUT','--java-export alias=qualified DefID');alias,f=a.split('=',1);need(alias not in exports and f in pub,'E_SCOPE','explicit unique alias and actual exported canonical DefID required');exports[alias]=f
  need(rootid(s) in exports.values(),'E_SCOPE','primary actual source root must be explicitly Java-exported')
  gen=G.Generator(defs,exports,args.java_package,args.java_class);java_src,mapping=gen.generate()
  out=args.output.absolute();need(out.suffix=='.jar','E_OUTPUT','Java output must be a new .jar path')
  src=out.parent/(args.java_class+'.java');mf=(args.manifest or Path(str(out)+'.manifest.json')).absolute()
  need(len({v.resolve()for v in (out,src,mf)})==3 and all(v.parent.is_dir()and not os.path.lexists(v)for v in (out,src,mf)),'E_OUTPUT','new distinct .jar, generated Java source and manifest paths required')
  core=root/standard_entry.CORE_REL;need(core.is_file()and fileh(core)==CORE_SHA==standard_entry.CORE_SHA,'E_ENGINE','exact standard checker unavailable')
  j=shutil.which('java');need(j is not None,'E_ENGINE','verified local JDK21 module tools unavailable');java=Path(j).resolve();jdk=java.parent.parent
  def verify_jdk():
   need(all((jdk/n).is_file()and fileh(jdk/n)==v for n,v in JDK_PINS.items()),'E_ENGINE','exact verified local JDK21 compiler/runtime modules differ; no fallback install')
  verify_jdk()
  with tempfile.TemporaryDirectory(prefix='bind-java-target-')as td:
   w=Path(td);env={'PATH':os.defpath,'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','HOME':str(w),'PYTHONDONTWRITEBYTECODE':'1'}
   def call(cmd,timeout=120,expect_json=True):
    try:r=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=timeout,env=env,cwd=w)
    except subprocess.TimeoutExpired as e:raise G.Refusal('E_TIMEOUT','actual Java target checker/tool timed out')from e
    need(len(r.stdout)<=64*1024*1024 and len(r.stderr)<=4*1024*1024,'E_RESOURCE','actual tool output exceeds bound')
    if expect_json:
     try:x=json.loads(r.stdout)
     except (ValueError,UnicodeError)as e:raise G.Refusal('E_ENGINE','actual checker returned no valid JSON')from e
     need(isinstance(x,dict)and type(x.get('ok'))is bool and (r.returncode==0)==x['ok'],'E_ENGINE','actual checker status mismatch')
     if not x['ok']:raise G.Refusal(x.get('code','E_TARGET_UNSUPPORTED'),x.get('error',x.get('message','actual checker rejected')))
     return x
    need(r.returncode==0,'E_TARGET_UNSUPPORTED','actual JDK tool refused: '+r.stderr.decode('utf8','replace')[:4000])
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
   jp=w/(args.java_class+'.java');jp.write_text(java_src,encoding='utf8');classes=w/'classes';classes.mkdir()
   jcmd=[java,'-Duser.home='+str(w),'-m','jdk.compiler/com.sun.tools.javac.Main'];jt=[java,'-Duser.home='+str(w),'-m','jdk.jartool/sun.tools.jar.Main'];javap=[java,'-Duser.home='+str(w),'-m','jdk.jdeps/com.sun.tools.javap.Main']
   version=call(jcmd+['-version'],expect_json=False);need('21.0.13.1'in version['stdout']+version['stderr'],'E_ENGINE','actual pinned JDK version differs')
   javac=call(jcmd+['-source','8','-target','8','-g:none','-encoding','UTF-8','-d',classes,jp],expect_json=False)
   jar=w/'target.jar';jarbuild=call(jt+['--create','--file',jar,'--date=2000-01-01T00:00:00Z','-C',classes,'.'],expect_json=False)
   members=call(jt+['--list','--file',jar],expect_json=False);dis=call(javap+['-public','-s','-classpath',jar,mapping['java_class']],expect_json=False)
   code=call(javap+['-private','-c','-classpath',jar,mapping['java_class']],expect_json=False)
   class_prefix=mapping['java_class'].replace('.','/');class_paths={class_prefix+'.class',class_prefix+'$BindTrap.class'}
   with zipfile.ZipFile(jar)as z:
    names=z.namelist();need(len(names)==len(set(names))and set(names)==set(members['stdout'].splitlines())and {n for n in names if n.endswith('.class')}==class_paths and all(n.endswith('/')or n=='META-INF/MANIFEST.MF'or n in class_paths for n in names),'E_ENGINE','actual JAR member set differs')
    classes_receipt={}
    for name in sorted(class_paths):
     b=z.read(name);need(b[:4]==b'\xca\xfe\xba\xbe' and int.from_bytes(b[6:8],'big')==52,'E_ENGINE','actual Java8 classfile major differs')
     classes_receipt[name]={'sha256':h(b),'classfile_major':52}
   # Local JDK modules lack ct.sym, so --release 8 is not available.
   # Explicit source/target8 produces only classfile52; audit all actual
   # external method/field references instead of claiming Java8 API baseline.
   whitelist={'java/lang/Object."<init>":()V','java/lang/RuntimeException."<init>":(Ljava/lang/String;)V',
              'java/lang/Math.addExact:(JJ)J','java/lang/Math.subtractExact:(JJ)J','java/lang/Math.multiplyExact:(JJ)J'}
   external=set();verbose={}
   allowed_owners={name[:-6]for name in class_paths}
   for name in sorted(class_paths):
    v=call(javap+['-private','-verbose','-classpath',jar,name[:-6].replace('/','.')],expect_json=False)
    verbose[name]=v
    for line in v['stdout'].splitlines():
     need(not re.search(r'=\s*(?:InvokeDynamic|Dynamic|MethodHandle)\s',line),'E_ENGINE','unexpected dynamic linkage in actual generated class')
     m=re.search(r'=\s*(?:Methodref|InterfaceMethodref|Fieldref)\s+[^/]+//\s+(.+)$',line)
     if re.search(r'=\s*(?:Methodref|InterfaceMethodref|Fieldref)\s',line):need(m is not None,'E_ENGINE','actual javap member reference not completely audited')
     if not m:continue
     ref=m[1].strip();owner=ref.split(':',1)[0].rsplit('.',1)[0]
     if owner in allowed_owners:continue
     need(ref in whitelist,'E_ENGINE','actual class references outside explicit local Java API allowlist: '+ref)
     external.add(ref)
   observed={};prev=None
   for line in dis['stdout'].splitlines():
    mm=re.fullmatch(r'\s*public static (?:long|boolean) ([A-Za-z][A-Za-z0-9_]*)\([^)]*\);\s*',line)
    if mm:prev=mm[1];continue
    mm=re.fullmatch(r'\s*descriptor:\s*([()JZ]+)\s*',line)
    if prev and mm:need(prev not in observed,'E_ENGINE','unexpected duplicate public Java method');observed[prev]=mm[1];prev=None
   need(observed=={k:v['descriptor']for k,v in mapping['exports'].items()},'E_ENGINE','actual javap public descriptors differ from stable ABI map')
   need('invokestatic'in code['stdout'],'E_ENGINE','actual Java code not directly linked static functions')
   verify();verify_jdk();need(fileh(core)==CORE_SHA and fileh(args.source)==raw,'E_STALE','exact source/checker/tool changed')
   data=jar.read_bytes();jb=jp.read_bytes()
   receipt={'schema':'bind-java-target-public-manifest-v1','target':'java','program':p,'source_sha256':p['source_sha256'],'source_graph_without_entry_sha256':h(canon(common)),'checked_ir_sha256':checked[rootid(s)]['checked_ir_sha256'],'checked_roots':checked,'core_sha256':CORE_SHA,'normative_sha256':NORMATIVE_SHA,'artifact_basename':out.name,'artifact_sha256':h(data),'source_basename':src.name,'java_source_sha256':h(jb),'source_map':mapping,'actual_javap_public':dis,'actual_javap_code':code,'actual_verbose_classfiles':verbose,'actual_external_member_references':sorted(external),'javac_api_baseline_verified':False,'javac_target_flags':['-source','8','-target','8'],'actual_javac':javac,'actual_jar':jarbuild,'actual_jar_member_sha256':classes_receipt,'actual_jdk_pins':JDK_PINS,'actual_jdk_version':version,'target_classfile_major':52,'authority_scope':'source-checked derived Java JAR only; not business accepted, no workspace created, no new language primitive','business_accepted':False,'platform_scope':'real local OpenJDK21 compiler with -source/-target 8 and actual Java8 classfile format; ct.sym/--release unavailable, no Java8 API certification or Java8/Android/Windows execution claim','resource_scope':'finite terminating exact supported scalar computation, sufficient host resources; no VM budget/step/stack/timing equivalence'}
   mb=canon(receipt)+b'\n';publish_files([(out,data),(src,jb),(mf,mb)])
   need(fileh(out)==h(data)and fileh(src)==h(jb)and fileh(mf)==h(mb),'E_OUTPUT','published Java artifacts changed')
  return {'ok':True,'status':'compiled','target':'java','artifact':str(out),'artifact_sha256':h(data),'java_source':str(src),'java_source_sha256':h(jb),'manifest':str(mf),'manifest_sha256':h(mb),'program':p,'checked_ir_sha256':receipt['checked_ir_sha256'],'java_class':mapping['java_class'],'exports':mapping['exports'],'business_accepted':False,'publication':'derived_artifact_only','execution':'actual_javac_java8_classfiles_jar'},0
 except G.Refusal as e:return {'ok':False,'code':e.code,'error':str(e),'published':False},1
