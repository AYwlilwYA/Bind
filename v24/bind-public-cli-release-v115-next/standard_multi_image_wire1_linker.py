#!/usr/bin/env python3
"""Existing checked wire1 pure native activation, single approved-root ELF.
Current source checker and exact older native ABI checker both verify union.
"""
from pathlib import Path
import argparse,hashlib,json,os,shlex,subprocess,sys
HERE=Path(__file__).resolve().parent
COMMON_SHA='fdedd0a1208af3092ecbde4d392176c39b94f8d762f2a1a5351cfd94c17f0f58'
NEW_DRIVER_SOURCE_SHA='46a74b63e6162c113e685f245a5a34db84c83175ec1d7b850483404a5860aefb'
NEW_DRIVER_OBJECT_SHA='c7401a3ccda37c9ad7946a910ee9627f010eea2b8945790268687fed24fe645e'
CURRENT_CORE_SHA='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
LEGACY_CORE_SHA='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
COMPONENT_SHA='d72b59834693d4203c93f8a18306267fee3a98a5409151972dc461c8d65b944d'
def raw(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def need(x,msg):
 if not x:raise ValueError(msg)
need(raw(HERE/'standard_multi_image_linker.py')==COMMON_SHA,'exact prior approved stable union component differs')
import standard_multi_image_linker as U
sha=U.sha;canonical=U.canonical
def build_driver(T,root,kit,work):
 import build_large_driver as D
 mpath=root/'bind-v35-bounded-large-native/driver-build-lock.json';m=U.read(mpath)
 need(raw(mpath)==D.LOCK_SHA,'E_ENGINE exact historical native driver build lock differs')
 work.mkdir();old,proof=D.build_driver(root,kit,work)
 oldsha=raw(old);need(oldsha==m['expected_driver_sha256'],'E_ENGINE exact original verified driver rebuild differs')
 source=HERE/'standard_multi_image_wire1_driver.cpp';need(raw(source)==NEW_DRIVER_SOURCE_SHA,'E_ENGINE exact new approved-root wire1 driver differs')
 p=work/'src/host_driver.cpp';p.write_bytes(source.read_bytes())
 q=subprocess.run([m['compiler'],*m['flags']],cwd=work,capture_output=True,timeout=150,env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C','TZ':'UTC','TMPDIR':str(work)})
 need(q.returncode==0 and not q.stdout and not q.stderr,'E_ENGINE actual new approved-root wire1 compile refused: '+q.stderr.decode(errors='replace')[-1000:])
 dep=(work/'build/large-driver.d').read_text().replace('\\\n',' ');tokens=shlex.split(dep.split(':',1)[1]);local={p for p in tokens if not Path(p).is_absolute()};system={p for p in tokens if Path(p).is_absolute()}
 need(local==set(m['source_sha256']) and system==set(m['system_headers']),'E_ENGINE actual new driver dependency sets differ')
 for f,h in m['source_sha256'].items():need(raw(work/f)==(NEW_DRIVER_SOURCE_SHA if f=='src/host_driver.cpp'else h),'E_ENGINE exact local header/source changed '+f)
 for f,x in m['system_headers'].items():need(str(Path(f).resolve())==x['resolved'] and raw(f)==x['sha256'],'E_ENGINE exact system header changed')
 need(T.link.verify_kit(root)==kit and raw(old)==NEW_DRIVER_OBJECT_SHA,'E_ENGINE exact new verified wire1 driver object differs')
 return old,{'source_sha256':NEW_DRIVER_SOURCE_SHA,'object_sha256':raw(old),'original_rebuilt_driver_sha256':oldsha,'original_driver_build':proof,'original_driver_source_lock_sha256':D.LOCK_SHA,'local_dependency_hashes':{f:raw(work/f)for f in sorted(local)},'system_dependency_count':len(system)}
def run(root,req,out):
 comp=root/'bind-v35-bounded-large-native/component';need(raw(comp/'large_module_build.py')==COMPONENT_SHA,'E_ENGINE exact historical pure native module compiler differs')
 sys.path.insert(0,str(comp));import large_module_build as T
 T.verify_components();link=T.link;E=T.E;S=T.S;kit,legacy,base=T.V.load_components(root,root/'bind-public-cli-release-v26-next/bind')
 current=root/'bind-v37-flow-fix/bind-core-flow-fix';need(raw(current)==CURRENT_CORE_SHA and raw(legacy)==LEGACY_CORE_SHA==kit['core_sha256'],'E_ENGINE exact current source checker and native ABI checker required')
 need(set(req)=={'schema','source','source_sha256','revision','primary','entries'} and req['schema']=='bind-fresh-multi-entry-image-request-v1','E_INPUT exact fresh root request')
 source=req['source'];need(sha(source)==req['source_sha256'] and set(source)=={'schema','entry','packages'}and source['schema']=='bind-bundle-v1','E_PIN exact ordinary derived root transport')
 primary=req['primary'];entries=req['entries'];roots=sorted(entries);need(2<=len(roots)<=32 and primary in roots and source['entry']==U.original_root(source,primary),'E_SCOPE explicit original export roots and primary required')
 rev=req['revision'];need(type(rev)is int and rev>0,'E_INPUT exact runtime revision label')
 irs={};proof={}
 for j,f in enumerate(roots):
  coord=U.original_root(source,f);transport={**source,'entry':coord};e=entries[f]
  need(set(e)=={'transport_source_sha256','checked_ir_sha256','resolved_graph_sha256'} and sha(transport)==e['transport_source_sha256'],'E_PIN exact entry-only ordinary transport')
  p=out/f'root-{j}.json';p.write_bytes(canonical(transport));z,_=link.call([current,'translate',p,'--expect-source-sha',sha(transport),'--revision',str(rev)],out,'E_TARGET_UNSUPPORTED');tr=link.parse(z)
  need(tr.get('ok')and tr.get('independent_transport_verified')is True and tr.get('checked_ir_serializable')is True and tr.get('entry')==f and tr.get('source_sha256')==sha(transport)and tr.get('revision')==rev and tr['checked_ir_sha256']==e['checked_ir_sha256']==sha(tr['ir'])and tr['resolved_graph_sha256']==e['resolved_graph_sha256'],'E_PIN actual fresh current source-derived wire1 checked receipt differs')
  T.validate_large(base.old,tr['ir']);irs[f]=tr['ir'];proof[f]={'actual_translate_receipt_sha256':sha(tr),'transport_source_sha256':sha(transport),'source_checked_ir_sha256':tr['checked_ir_sha256'],'function_count':len(tr['ir']['functions'])}
 union,descriptors=U.merge(S,irs,primary);T.validate_large(base.old,union);h=sha(union);ip=out/'union-ir.json';ip.write_bytes(canonical(union));checks={};old_checks={}
 for f in roots:
  for core,store in ((current,checks),(legacy,old_checks)):
   z,_=link.call([core,'check-ir',ip,'--expect-ir-sha',h,'--entry',f,'--revision',str(rev)],out,'E_TARGET_UNSUPPORTED');x=link.parse(z)
   need(x.get('ok')and x.get('independent_transport_verified')is True and x.get('checked_ir_sha256')==h==x.get('checked_ir_raw_sha256')and x.get('entry')==f and x.get('effect_mask')==0 and x.get('requires_atomic')is False and x.get('may_pause')is False,'E_PIN actual independent current/native ABI root check differs')
   store[f]=x
 driver,driver_proof=build_driver(T,root,kit,out/'driver');runtime=[root/rel for rel in kit['runtime_objects']]
 for rel,p in zip(kit['runtime_objects'],runtime):need(raw(p)==kit['files'][rel],'E_ENGINE exact historical native ABI object differs')
 rb=canonical(roots);rh=sha(roots);env={**base.env,'target':'wire1-single-verified-multi-entry-image-v1','new_large_driver_sha256':raw(driver),'roots_sha256':rh,'compiler_component_sha256':COMPONENT_SHA}
 mods=T.LargeObjects(base.rc,kit,env);dispatch,objects,rows=mods.generate(source,union);dp=out/'dispatch.o';dp.write_bytes(dispatch);paths=[]
 for j,(_,d)in enumerate(objects.items()):
  p=out/f'part-{j}.o';p.write_bytes(d);paths.append(p)
 ro=rb+b'\0'+rh.encode()+b'\0';roobj=out/'roots.o';roobj.write_bytes(E.elf_part(b'',[],[],ro,[('bind_host_multi_entry_roots',0,len(rb)+1),('bind_host_multi_entry_roots_sha256',len(rb)+1,65)]));exe=out/'program.elf';arc=root/kit['archive'];argv=[kit['compiler'],*kit['flags'],'-o',exe,driver,dp,roobj,*paths,*runtime,arc,*kit['link_tail']]
 z,_=link.call(argv,out,'E_LINK');trace=z.decode().splitlines();expected=[driver.resolve(),dp.resolve(),roobj.resolve(),*[p.resolve()for p in paths],*[p.resolve()for p in runtime],arc.resolve()];actually=[];systems=set()
 for line in trace:
  p=Path(line.strip())
  if p.resolve()in expected:actually.append(p.resolve())
  else:need(str(p)in kit['system_link_inputs'],'E_ENGINE unlocked actual system linker input');systems.add(str(p))
 need(actually==expected and systems==set(kit['system_link_inputs']),'E_LINK actual exact new root driver and historical runtime link order/set differs')
 binary=exe.read_bytes();need(len(binary)<=T.MAX_ELF_BYTES,'E_RESOURCE single image too large');audit=mods.audit(binary,union);im=S.Image(binary)
 for n,v in [('bind_host_multi_entry_roots',rb+b'\0'),('bind_host_multi_entry_roots_sha256',rh.encode()+b'\0')]:
  addr,size=im.symbol(n);need(size==len(v)and im.bytes_at(addr,size,'data')==v,'E_LINK linked readonly approved-root metadata differs')
 need(link.verify_kit(root)==kit and raw(driver)==NEW_DRIVER_OBJECT_SHA and raw(ip)==h and raw(current)==CURRENT_CORE_SHA,'E_PIN actual verified wire1 link inputs changed')
 receipt={'ok':True,'schema':'bind-single-verified-multi-entry-image-build-v1','wire_schema':1,'primary_transport_sha256':sha(source),'primary':primary,'roots':roots,'roots_sha256':rh,'original_root_source_proofs':proof,'union_ir_sha256':h,'union_check_receipts':checks,'native_abi_union_check_receipts':old_checks,'union_stable_descriptor_sha256':descriptors,'compiler_sha256':COMPONENT_SHA,'driver_build':driver_proof,'core_sha256':CURRENT_CORE_SHA,'native_abi_core_sha256':LEGACY_CORE_SHA,'kit_sha256':link.KIT_SHA,'actual_link_input_trace':trace,'linked_image_audit':audit,'partitions':rows,'function_count':len(union['functions']),'native_image_sha256':raw(exe),'single_linked_image':True,'no_interpreted_native_fallback':True}
 (out/'receipt.json').write_bytes(canonical(receipt));return receipt
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--request',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 try:a.output.mkdir();x=run(a.root.resolve(),U.read(a.request),a.output.resolve());print(json.dumps(x,sort_keys=True,separators=(',',':')))
 except Exception as e:print(json.dumps({'ok':False,'code':'E_MULTI_IMAGE_WIRE1_LINK','error':str(e)}));sys.exit(1)
