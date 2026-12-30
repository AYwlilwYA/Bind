"""Explicit GCC14 selected reachable source-set peripheral for Bind 0.1.

Fresh source: official compiler output only, actual standard preflight. Derived C:
exact current checked graph, not a textual inverse or reimport guarantee.
"""
from pathlib import Path,PurePosixPath
import hashlib,os,subprocess,sys,tempfile
import direct_translation_candidate as direct
from normalize_translation_candidate import Refusal,NORMATIVE_SHA
PINS={'compiler_ingest.py': '09267a6f38e562d11cc1dd70c1ef9dbabdc06e1b2e7e7ee0e5d0dee5afde330e', 'derive_c.py': '188aae338de2b7265bf484c49e1468472b2eda069882a9c1facfef8d931441ef', 'ssa_bridge.py': '7cdaf8a70375536dbe6cc2a965c2150c928bf6246db3e0e4759724b2592651b3'}
CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
PROFILE='c-gcc14-reachable-ssa'
def h(x):return hashlib.sha256(x).hexdigest()
def invoke(a,*,root,bounded,need,canon,parse,preflight,publish_files):
 comp=root/'bind-c-gcc14-reachable-ssa-v114';core=root/'bind-v37-flow-fix/bind-core-flow-fix'
 def verify():
  need(all((comp/k).is_file()and h((comp/k).read_bytes())==v for k,v in PINS.items())and core.is_file()and h(core.read_bytes())==CORE,'E_ENGINE','exact selected GCC compiler adapter/core differs')
 verify()
 need(not any(getattr(a,k,None)for k in ('standard_base_source','identity_map','map','expect_map_sha256','target_package','target_version','entry','cpp_namespace','cpp_entry_symbol','java_namespace','java_entry_name','java_entry_descriptor','java_managed_selection','c_callback_namespace','c_struct_namespace')),'E_INPUT','selected entry is in explicit source-set manifest; no prior authority overrides')
 raw=bounded(a.source);need(a.expect_input_sha256 is None or h(raw)==a.expect_input_sha256,'E_PIN','exact input hash differs')
 out=a.output.absolute();need(out.parent.is_dir()and not os.path.lexists(out),'E_OUTPUT','new output required')
 def run(argv):
  r=subprocess.run([str(x)for x in argv],capture_output=True,timeout=180)
  if r.returncode:
   try:x=parse(r.stdout)
   except Exception:x={'ok':False,'code':'E_TARGET_UNSUPPORTED','error':r.stderr.decode(errors='replace')[-400:]}
   return {**x,'published':False},r.returncode
  return parse(r.stdout),0
 if a.to_language=='bind':
  op=Path(str(out)+'.origin.json');need(not os.path.lexists(op),'E_OUTPUT','new origin required')
  def source_members():
   m=parse(bounded(a.source));need(not a.source.is_symlink()and m.get('schema')=='bind-c-gcc14-reachable-ssa-project-v1','E_INPUT','explicit selected GCC source manifest')
   names=m.get('files');need(isinstance(names,list)and 1<=len(names)<=256 and all(isinstance(k,str)for k in names)and len(set(names))==len(names),'E_INPUT','bounded source file closure')
   rows={}
   for n in names:
    pp=PurePosixPath(n);need(pp.parts and not pp.is_absolute()and str(pp)==n and all(k not in ('.','..')for k in pp.parts)and n!=a.source.name,'E_INPUT','safe source path')
    p=a.source.absolute().parent
    for k in pp.parts:p=p/k;need(not p.is_symlink(),'E_SCOPE','source symlink forbidden')
    need(p.is_file(),'E_INPUT','source member missing');rows[n]=h(bounded(p))
   return rows
  members=source_members()
  with tempfile.TemporaryDirectory(prefix='bind-gcc-reachable-')as td:
   w=Path(td);p=w/'compiler-result';r,rc=run([sys.executable,comp/'compiler_ingest.py',a.source.absolute(),p,core])
   if rc or not r.get('ok'):return r,rc or 1
   old=parse(bounded(p/'source.json'));m=parse(bounded(p/'map.json'));receipt=parse(bounded(p/'receipt.json'))
   digest=h(canon(old));need(receipt==r and digest==r['actual_source_sha256']==m['source_sha256'] and r['manifest_sha256']==h(raw) and r['source_inputs']==members,'E_PIN','actual compiler receipt/source set differs')
   tr,rc=run([core,'translate',p/'source.json','--expect-source-sha',digest])
   need(rc==0 and tr.get('ok')and tr.get('independent_transport_verified')and h(canon(tr['ir']))==tr['checked_ir_sha256'],'E_CHECK','actual independent checked compiler graph required')
   meta={'map':m,'compiler_receipt_sha256':h(canon(r)),'compiler_inputs':members,'compiler_units':r['actual_compiler_units'],'compiler_identity':{k:r[k]for k in ('gcc_sha256','cc1_sha256','core_sha256')}}
   try:source,mig=direct.fresh(old,expected_source_sha256=digest,source_origin_sha=h(canon(meta)))
   except Refusal as e:return {'ok':False,'code':e.code,'error':str(e),'published':False},1
   s=w/'standard.json';s.write_bytes(canon(source));ck=preflight(s,source,parse,canon,need,root)
   if not ck['ok']:return ck,1
   need(ck['core']['checked_ir_sha256']==tr['checked_ir_sha256'],'E_PIN','standard and selected GCC ordinary checked IR differ')
   verify();need(bounded(a.source)==raw and source_members()==members,'E_PIN','source closure changed during translation')
   origin={'schema':'bind-standard-external-origin-v0.1','standard':'bind-0.1','normative_sha256':NORMATIVE_SHA,'source_language':'c','source_dialect':a.source_dialect,'source_abi':a.source_abi,'external_adapter':PROFILE,'source_raw_sha256':h(raw),'source_closure':members,'migration':mig,'compiler_metadata':meta,'standard_preflight':ck,'authority':'foreign projection metadata only, not second source'}
   publish_files([(out,canon(source)+b'\n'),(op,canon(origin)+b'\n')])
   return {'ok':True,'published':True,'status':ck['status'],'standard':ck['standard'],'program':ck['program'],'checked_ir_sha256':tr['checked_ir_sha256'],'actual_functions':r['actual_functions'],'unselected':m['unselected'],'identity_map_sha256':h(canon(origin)),'business_accepted':False,'workspace_created':False,'artifacts':[{'path':str(q),'sha256':h(q.read_bytes())}for q in (out,op)]},0
 need(a.from_language=='bind' and a.to_language=='c','E_INPUT','explicit C projection direction')
 current=parse(raw);ck=preflight(a.source.absolute(),current,parse,canon,need,root)
 if not ck['ok']:return ck,1
 try:lowered=direct.checked_transport_for_target(current)
 except Refusal as e:return {'ok':False,'code':e.code,'error':str(e),'published':False},1
 need(h(canon(lowered))==ck['transport_source_sha256'],'E_PIN','actual standard transport differs')
 with tempfile.TemporaryDirectory(prefix='bind-gcc-reachable-export-')as td:
  w=Path(td);source=w/'wire.json';source.write_bytes(canon(lowered))
  tr,rc=run([core,'translate',source,'--expect-source-sha',h(canon(lowered))]);need(rc==0 and tr.get('independent_transport_verified')and h(canon(tr['ir']))==ck['core']['checked_ir_sha256'],'E_CHECK','actual independently checked source IR differs')
  qualified,aliases=direct.qualify_target_transport(lowered);q=w/'qualified.json';q.write_bytes(canon(qualified))
  qt,rc=run([core,'translate',q,'--expect-source-sha',h(canon(qualified))]);need(rc==0 and qt.get('independent_transport_verified')and canon(qt['ir'])==canon(tr['ir']),'E_PIN','qualified transport changes checked IR')
  flat,rc=run([sys.executable,'-I','-c','import sys,json;sys.path.insert(0,sys.argv[1]);from derive_c import convert;print(json.dumps(convert(json.load(open(sys.argv[2])))))',comp,q]);need(rc==0,'E_TARGET_UNSUPPORTED','exact ordinary scalar projection refused')
  reachable={f['id']for f in tr['ir']['functions']};need(reachable<=set(flat['defs']) and flat['entry']in reachable,'E_PIN','actual selected reachable function identity differs')
  omitted=sorted(set(flat['defs'])-reachable);flat['defs']={k:v for k,v in flat['defs'].items()if k in reachable};f=w/'flat.json';f.write_bytes(canon(flat))
  ft,rc=run([core,'translate',f,'--expect-source-sha',h(canon(flat))]);need(rc==0 and ft.get('independent_transport_verified')and canon(ft['ir'])==canon(tr['ir']),'E_PIN','actual flattening changes checked IR')
  z=w/'target';z.mkdir();target,rc=run([Path(__file__).resolve().parent/'bind','compile-target','--target','c','--source',f,'--output',z/'program.c'])
  if rc or not target.get('ok'):return target,rc or 1
  need(target['checked_ir_sha256']==tr['checked_ir_sha256'],'E_PIN','actual C target checked IR differs')
  files=[]
  for k,n in (('artifact','program.c'),('helper','bind_checked_width.h'),('manifest','program.c.manifest.json')):
   p=Path(target[k]);need(p.resolve().parent==z.resolve()and p.name==n and not p.is_symlink(),'E_OUTPUT','target artifact escaped scratch');data=bounded(p);need(h(data)==target[k+'_sha256'],'E_PIN','target artifact hash differs');files.append((out/n,data))
  proof={'schema':'bind-standard-executable-c-projection-v0.1','source_sha256':h(canon(current)),'transport_source_sha256':h(canon(lowered)),'checked_ir_sha256':tr['checked_ir_sha256'],'exact_independent_checked_ir_equal':True,'included_reachable_DefIDs':sorted(reachable),'omitted_unreachable_DefIDs':omitted,'explicit_static_target_aliases':aliases,'authority':'derived executable C source only, not source-grammar or roundtrip guarantee','business_accepted':False,'standard_preflight':ck}
  verify();need(bounded(a.source)==raw,'E_PIN','canonical source changed')
  files.append((out/'standard-receipt.json',canon(proof)+b'\n'));out.mkdir(mode=0o700)
  try:publish_files(files)
  except BaseException:
   try:out.rmdir()
   except OSError:pass
   raise
 return {'ok':True,'published':True,'status':'derived_c_projection_exact_independently_checked_ir','standard':ck['standard'],'program':ck['program'],'checked_ir_sha256':tr['checked_ir_sha256'],'business_accepted':False,'workspace_created':False,'artifacts':[{'path':str(q),'sha256':h(b)}for q,b in files]},0
