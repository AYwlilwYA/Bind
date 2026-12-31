"""Explicit detached attested source-local optimization, no workspace authority or installation claim."""
from pathlib import Path
import os,tempfile,re
import ordinary_llvm_compile as original
from ordinary_llvm_compile import H,MiB,PY,PY_SHA,LLVM,LLVM_SHA,PINS,ABI_REL,ABI_SHA,ident,capture,child,elf

def invoke(a,*,root,here,parse,canon,file_pin,need,publish_files,get_flat_project):
 level=a.optimization;need(level in ('0','1','2','3','s') and a.target in ('x86_64','amd64'),'E_SCOPE','explicit detached source-local AMD64 object only');level='O'+level
 root=Path(root).resolve();here=Path(here).resolve();src=Path(os.path.abspath(a.source));out=Path(os.path.abspath(a.output));manifest=Path(str(out)+'.manifest.json')
 expected=a.attestation_sha256;need(type(expected)is str and re.fullmatch(r'[0-9a-f]{64}',expected) is not None,'E_PIN','exact reviewed attestation digest');p=Path(os.path.abspath(a.attestation));need(p.name=='attestation.json' and p.resolve()==p and not p.is_relative_to(root),'E_SCOPE','explicit reviewed local build outside source checkout required')
 need(Path(original.__file__).resolve()==here/'ordinary_llvm_compile.py','E_ENGINE','exact original LLVM helper import')
 need(out!=manifest and all(not z.is_relative_to(p.parent) and z.parent.resolve()==z.parent and z.parent.is_dir() and not z.is_relative_to(root) and not os.path.lexists(z) for z in (out,manifest)),'E_OUTPUT','new distinct external output files only')
 parents={z.parent:ident(z.parent.stat())[:3] for z in (out,manifest)}
 def guard_dest():need(all(q.resolve()==q and ident(q.stat())[:3]==v for q,v in parents.items()) and all(not os.path.lexists(z) for z in (out,manifest)),'E_OUTPUT','output destination changed')
 pins={root/ABI_REL:ABI_SHA,PY:PY_SHA,LLVM:LLVM_SHA,**{here/k:v for k,v in PINS.items()},here/'ordinary_llvm_compile.py':'c2c672f42a0cab5c369d468df5ed6c55b93cf22034915d1b66602df6e6076325',here/'source_local_locked.py':'874e319637bd6705273df9684c06b203b9d0adf434728cf45327c0ac4cd4c9f8',here/'source_core_build.py':'79d783401d9fefd4dca8d6dda2c3e823edb119bc0b2e598a0365ccd82d7cbfa6',here/'SOURCE-CORE-INPUTS.json':'374457c92d398ad8accf878bcebd2e0ad9c4c4e7f6ce3e3e36815e2e20f36ef5'}
 captured={q:capture(q,160*MiB,need,h,keep=False)[1]for q,h in pins.items()}
 local={p:expected,p.parent/'bind-core':None,p.parent/'compatibility.json':None,p.parent/'vm.cpp':None}
 for q,h in local.items():captured[q]=capture(q,64*MiB if q.name=='bind-core' else MiB,need,h,keep=False)[1]
 for q in (here/'bind',here/'local_llvm_compile.py',here/'source_local_workspace.py'):
  captured[q]=capture(q,2*MiB,need,keep=False)[1]
 b,sid=capture(src,4*MiB,need);need(len({v[0][:2] for v in captured.values()}|{sid[0][:2]})==len(captured)+1,'E_INPUT','distinct captured component and source files required')
 source=parse(b);need(type(source)is dict and source.get('schema')==1 and not source.get('constraints'),'E_SCOPE','pure ordinary source schema1 only');program=file_pin(source);raw=canon(source);sh=program['source_sha256']
 get_flat_project('standard-0.1-workbench-direct-large-locked')
 import source_local_locked,source_core_build
 need(Path(source_local_locked.__file__).resolve()==here/'source_local_locked.py'and Path(source_core_build.__file__).resolve()==here/'source_core_build.py','E_ENGINE','exact original local verifier import')
 p0,core,proof0,vm,doc=source_local_locked.load_attestation(p,expected)
 need((p0,core,proof0,vm)==(p,p.parent/'bind-core',p.parent/'compatibility.json',p.parent/'vm.cpp') and doc['core_sha256']==captured[core][1],'E_PIN','exact attested local component identity')
 installation='detached_attested_source_local_not_official_installation'
 def guard():
  for q,prior in captured.items():need(capture(q,160*MiB,need,prior[1],keep=False)[1]==prior,'E_STALE','component changed')
  need(capture(src,4*MiB,need)[1]==sid,'E_STALE','source changed')
  need(source_local_locked.load_attestation(p,expected)==(p0,core,proof0,vm,doc),'E_STALE','original local descriptor changed')
 guard()
 guard_dest()
 with tempfile.TemporaryDirectory(prefix='bind-llvm-object-') as t:
  w=Path(t).resolve();need(not w.is_relative_to(root),'E_SCOPE','external LLVM scratch required');(w/'source.json').write_bytes(raw)
  evidence={}
  for op in ('check','translate'):
   rc,b,e=child([core,op,w/'source.json','--expect-source-sha',sh,'--revision','1'],w,need);x=parse(b)
   if rc or not x.get('ok'):return {'ok':False,'program':program,'code':x.get('code','E_COMPILE'),'error':x.get('message','original checker refused'),'core':x},1
   need(not e and x.get('source_sha256')==sh and x.get('independent_transport_verified') is True and (op!='check' or (x.get('effect_mask')==0 and x.get('may_pause') is False and x.get('requires_atomic') is False)),'E_SCOPE','exact original pure checker evidence');evidence[op]=x
  tr=evidence['translate'];ir=tr.get('ir');ibr=canon(ir);ih=H(ibr);need(len(ibr)<=MiB and ih==tr.get('checked_ir_sha256')==evidence['check'].get('checked_ir_sha256') and tr.get('checked_ir_serializable') is True and type(ir)is dict and ir.get('schema')==5 and ir.get('imports')==ir.get('constraints')==ir.get('atomic_regions')==[],'E_SCOPE','exact narrow original checked schema5')
  (w/'checked.json').write_bytes(ibr);rc,b,e=child([core,'check-ir',w/'checked.json','--expect-ir-sha',ih,'--revision','1'],w,need);x=parse(b);need(rc==0 and not e and x.get('ok') and x.get('independent_transport_verified') is True and x.get('checked_ir_sha256')==x.get('checked_ir_raw_sha256')==ih and x.get('revision')==1 and x.get('effect_mask')==0 and x.get('may_pause') is False and x.get('requires_atomic') is False,'E_PIN','actual independent checked IR refusal');(w/'check-ir.json').write_bytes(canon(x))
  fs=ir['functions']
  if len(fs)>1:
   scope,data,build,proof,obj=original.compile_call_dag(root=root,here=here,w=w,ir=ir,ih=ih,level=level,captured=captured,files=None,parse=parse,canon=canon,need=need)
  else:
   fs=ir['functions'];need(len(fs)==1 and len(fs[0]['code'])<=256,'E_SCOPE','one bounded pure scalar root')
   types=[p['type']for p in fs[0]['ports']];u8={'bits':8,'kind':'int','signed':False};u64={'bits':64,'kind':'int','signed':False}
   if types==[u8] and fs[0]['returns']==u8:args=[here/'llvm_lower_u8.py',w/'checked.json',ih];scope='linear_u8'
   elif types==[u64,u64] and fs[0]['returns']==u64:args=[here/'llvm_lower_u64_cfg.py',root,ih];scope='u64_bool_cfg'
   else:need(False,'E_SCOPE','unsupported scalar ABI; no fallback')
   # Formal first version admits only operation variants actually exercised
   # by the independent source/IR/native research corpus. No fixture IDs.
   def proven_op(i):
    op=i['op']
    if scope=='linear_u8':
     return op in ('const_int','load','end') or (op=='int_binary' and i.get('operator')=='add' and i.get('overflow') in ('wrap','checked'))
    if op in ('const_int','load','bind','jump','jump_false','end'):return True
    if op=='int_binary':return (i.get('overflow')=='wrap' and i.get('operator') in ('add','sub','mul')) or (i.get('overflow')=='checked' and i.get('operator')=='add')
    if op=='int_compare':return i.get('operator') in ('lt','eq')
    if op=='bit_binary':return i.get('operator')=='and'
    return False
   for i in fs[0]['code']:
    need(proven_op(i),'E_TARGET_UNSUPPORTED','LLVM optimization scope has no verified operation variant: '+i['op']+' at '+i['path'])
   for cmd in ([PY,'-I','-S','-B',*args],[PY,'-I','-S','-B',here/'llvm_build_one.py',level]):
    rc,b,e=child(cmd,w,need);need(rc==0 and not e,'E_TARGET_UNSUPPORTED','checked LLVM lowering or compiler refused: '+(e+b).decode(errors='replace')[-1024:])
   build=parse((w/'build.json').read_bytes());proof=parse((w/'lower-proof.json').read_bytes());data=(w/(level+'.o')).read_bytes();n=build['builds'];sym='bind_'+H(fs[0]['id'].encode())[:24]
   need(build['version']==[19,1,7] and build['library_sha256']==LLVM_SHA and len(n)==1 and n[0]['level']==level and n[0]['pipeline']=='default<'+level+'>' and n[0]['verified_before_after'] is True and n[0]['object_sha256']==H(data) and proof['ir_sha256']==ih and proof['symbol']==sym and [r['pc']for r in proof['ops']]==list(range(len(fs[0]['code']))),'E_PIN','LLVM build/proof identity differs')
   obj=elf(data,sym,need)
  guard();guard_dest();receipt={'schema':'bind-llvm-checked-scalar-object-v1','program':program,'checked_ir_sha256':ih,'core_sha256':doc['core_sha256'],'local_build_attestation_sha256':expected,'local_source_authority':False,'attestation_native_target_admitted':False,'target':'linux-x86_64','abi':'Bind checked scalar carriers, valid aligned disjoint out/fuel, native status/out/fuel only','optimization':level,'backend':'LLVM 19.1.7','installation_scope':installation,'scope':scope,'approval_granted':False,'gate_run':False,'new_authority':False,'runtime_execution':False,'build':build,'lowering':proof,'object':obj,'target_file_sha256':H(data)};mb=canon(receipt)+b'\n';publish_files([(out,data),(manifest,mb)]);need(H(out.read_bytes())==H(data)and H(manifest.read_bytes())==H(mb),'E_OUTPUT','published artifact identity differs')
  return {'ok':True,'status':'compiled_llvm_object','program':program,'optimization':level,'backend':'LLVM 19.1.7','installation_scope':installation,'core_sha256':doc['core_sha256'],'local_build_attestation_sha256':expected,'local_source_authority':False,'object':str(out),'object_sha256':H(data),'manifest':str(manifest),'manifest_sha256':H(mb),'checked_ir_sha256':ih,'text_bytes':obj['text_bytes'],'approval_granted':False,'runtime_execution':False},0
