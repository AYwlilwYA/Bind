#!/usr/bin/env python3
"""Fresh verified schema5 union link; actual existing four-bank code emitter.
Never fabricate a source Translate receipt for a derived IR union.
"""
from __future__ import annotations
import argparse,copy,hashlib,json,os,re,shlex,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
DRIVER_SOURCE_SHA='7e55d41aa89ddc6f2f709d0c149e82a0a1d73e62e6deb88c35331b65c1dd99a1'
DRIVER_OBJECT_SHA='c4424b86c7cc0c1fb983af66976ad2b7fb684e0c748ef98eba56e908970d48de'
ORIGINAL_DRIVER_SOURCE_SHA='bc14f1100d17f5568e4525ecd57aac6aa5dfed724b65961211d7a600faacb1fa'
TYPED_COMPONENT_SHA='2da506d9b293d76f89a69877b6d0df517bf6211de4755da412c92fd45b7b02bb'
def raw(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def need(ok,code,msg):
 if not ok:raise ValueError(code+': '+msg)
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(canonical(x)).hexdigest()
def read(p):
 need(p.is_file() and p.stat().st_size<=64*1024*1024,'E_RESOURCE','exact bounded JSON input')
 return json.loads(p.read_bytes())
def root_coord(f):
 need(isinstance(f,str)and '::'in f and '@'in f.split('::',1)[0],'E_REF','exact qualified root DefID');pkg,name=f.split('::',1);p,v=pkg.rsplit('@',1);return {'package':p,'version':v,'def':name}
def original_root(source,f):
 c=root_coord(f);pp=[p for p in source['packages']if p['id']==c['package']and p['version']==c['version']]
 need(len(pp)==1 and c['def']in pp[0].get('exports',[]) and sum(c['def']in m.get('defs',{})for m in [pp[0],*pp[0].get('modules',{}).values()])==1,'E_SCOPE','explicit exact ordinary exported root required')
 return c
def build_driver(root,comp,kit,work):
 src=comp/'source';lock=read(comp/'base-runtime-lock.json');expect=read(comp/'runtime-build-expected.json')
 need(raw(src/'src/host_driver.cpp')==ORIGINAL_DRIVER_SOURCE_SHA,'E_ENGINE','exact original driver source differs')
 for rel,h in expect['all_sources_sha256'].items():need(raw(src/rel)==h,'E_ENGINE','exact project native source dependency differs: '+rel)
 for p,v in (kit['toolchain']|kit['system_link_inputs']).items():q=Path(p);need(q.is_file()and str(q.resolve())==v['resolved']and raw(q)==v['sha256'],'E_ENGINE','exact system toolchain differs')
 compiler=Path(kit['compiler']);need(raw(compiler)==lock['compiler_sha256'],'E_ENGINE','exact driver compiler')
 cc1=Path(subprocess.check_output([str(compiler),'-print-prog-name=cc1plus'],text=True).strip());need(str(cc1)==lock['cc1plus']['path']and raw(cc1)==lock['cc1plus']['sha256'],'E_ENGINE','exact driver compiler cc1plus')
 old=next(x for x in lock['compiles']if x['tu']=='host_driver');driver_source=HERE/'standard_multi_image_driver.cpp'
 need(raw(driver_source)==DRIVER_SOURCE_SHA,'E_ENGINE','exact new approved-root process driver differs')
 newsrc=work/'host_driver.cpp';newsrc.write_bytes(driver_source.read_bytes())
 # Exact old compiler flags and dependency set; only program entry grant
 # boundary source is replaced. No old ABI object or source mutated.
 o=work/'host_driver.o';dep=work/'host_driver.d';cmd=[str(compiler),'-std=c++20','-O1','-g0','-Wall','-Wextra','-Werror','-Iinclude','-Isrc','-MD','-MF',str(dep),'-c',str(newsrc),'-o',str(o)]
 q=subprocess.run(cmd,cwd=src,capture_output=True,text=True,env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C','TMPDIR':str(work)},timeout=180)
 need(q.returncode==0,'E_ENGINE','actual driver compile refused: '+q.stderr[-1500:])
 tokens=shlex.split(dep.read_text().replace('\\\n',' ').split(':',1)[1]);local={p:raw(src/p)for p in tokens if not Path(p).is_absolute()};system={p:raw(Path(p))for p in tokens if Path(p).is_absolute()and Path(p)!=newsrc}
 exp={k:v for k,v in old['local_dependencies'].items()if k!='src/host_driver.cpp'};exp['src/region_gate.hpp']=expect['all_sources_sha256']['src/region_gate.hpp']
 need(local==exp and system==old['system_dependencies']and str(newsrc)in tokens and raw(o)==DRIVER_OBJECT_SHA,'E_ENGINE','exact new driver object/dependency set differs')
 return o,{'source_sha256':raw(newsrc),'object_sha256':raw(o),'original_source_sha256':ORIGINAL_DRIVER_SOURCE_SHA,'actual_local_dependency_sha256':local,'actual_system_dependency_sha256':system,'compiler_sha256':raw(compiler)}
def merge(S,irs,primary):
 seen={};source_sets={};meta=None
 for root,ir in irs.items():
  ids=[f['id']for f in ir['functions']];need(len(ids)==len(set(ids))and [f['index']for f in ir['functions']]==list(range(len(ids)))and ids[ir['entry']]==root,'E_PIN','exact original dense checked function table')
  m={k:v for k,v in ir.items()if k not in ('functions','entry')};need(meta is None or meta==m,'E_PIN','incompatible checked global metadata');meta=m
  source_sets[root]=set(ids)
  for f in ir['functions']:
   d=S.descriptor(f,ids);need(f['id']not in seen or seen[f['id']]==d,'E_DIFF','overlapping checked DefID semantics differ');seen[f['id']]=d
 ids=sorted(seen);index={id:j for j,id in enumerate(ids)};fs=[]
 for f in ids:
  d=seen[f];code=[{**i,'a':index[i['a']]}if i['op']=='call'else i for i in d['code']];z={**d,'index':index[f],'code':code}
  need(S.descriptor(z,ids)==d,'E_DIFF','union stable descriptor identity differs');fs.append(z)
 # Each exact original root retains precisely its own original reachable
 # function set. No accidentally additional target or dropped call.
 for r,expected in source_sets.items():
  reached=set();todo=[r]
  while todo:
   f=todo.pop()
   if f in reached:continue
   reached.add(f);todo.extend(i['a']for i in seen[f]['code']if i['op']=='call')
  need(reached==expected,'E_DIFF','checked original root reachability differs from merged IR')
 return {**meta,'entry':index[primary],'functions':fs},{f:sha(d)for f,d in seen.items()}
def run(root,req,out):
 comp=root/'bind-v41-typed-project-native';C=comp/'component';sys.path.insert(0,str(C))
 # Exact established V41 compiler components and runtime kit only.
 need(raw(C/'typed_project256_build.py')==TYPED_COMPONENT_SHA,'E_ENGINE','exact existing four-bank checked emitter differs')
 import typed_project256_build as T
 link=T.link;E=T.E;S=T.S;T.verify_components();kit=T.verify_kit(root,root)
 core=root/kit['core'];need(raw(core)==T.V33_CORE,'E_ENGINE','exact existing checked core')
 need(set(req)=={'schema','source','source_sha256','revision','primary','entries'} and req['schema']=='bind-fresh-multi-entry-image-request-v1','E_INPUT','exact fresh multi-root request')
 source=req['source'];need(sha(source)==req['source_sha256']and isinstance(source,dict)and set(source)=={'schema','entry','packages'}and source['schema']=='bind-bundle-v1','E_PIN','exact ordinary derived primary transport')
 primary=req['primary'];entries=req['entries'];roots=sorted(entries);need(2<=len(roots)<=32 and primary in roots and source['entry']==original_root(source,primary),'E_SCOPE','exact approved roots/primary')
 rev=req['revision'];need(type(rev)is int and rev>0,'E_INPUT','exact accepted revision runtime label')
 rc=T.load_v33_emitter(root);irs={};proof={}
 for j,f in enumerate(roots):
  coord=original_root(source,f);transport={**source,'entry':coord};expected=entries[f]
  need(set(expected)=={'transport_source_sha256','checked_ir_sha256','resolved_graph_sha256'} and sha(transport)==expected['transport_source_sha256'],'E_PIN','exact original entry-only derived transport')
  p=out/f'root-{j}.json';p.write_bytes(canonical(transport))
  z,_=link.call([core,'translate',p,'--expect-source-sha',sha(transport),'--revision',str(rev)],out,'E_TARGET_UNSUPPORTED');tr=link.parse(z)
  need(tr.get('ok')and tr.get('independent_transport_verified')is True and tr.get('checked_ir_serializable')is True and tr.get('entry')==f and tr.get('source_sha256')==sha(transport)and tr.get('revision')==rev and tr['checked_ir_sha256']==expected['checked_ir_sha256']==sha(tr['ir'])and tr['resolved_graph_sha256']==expected['resolved_graph_sha256'],'E_PIN','actual fresh source-derived root translation differs')
  T.validate_typed(rc.old,tr['ir']);irs[f]=tr['ir'];proof[f]={'actual_translate_receipt_sha256':sha(tr),'transport_source_sha256':sha(transport),'source_checked_ir_sha256':tr['checked_ir_sha256'],'function_count':len(tr['ir']['functions'])}
 union,descriptors=merge(S,irs,primary);T.validate_typed(rc.old,union);h=sha(union);ip=out/'union-ir.json';ip.write_bytes(canonical(union));checks={}
 for f in roots:
  z,_=link.call([core,'check-ir',ip,'--expect-ir-sha',h,'--entry',f,'--revision',str(rev)],out,'E_TARGET_UNSUPPORTED');x=link.parse(z);need(x.get('ok')and x.get('independent_transport_verified')is True and x.get('checked_ir_sha256')==h==x.get('checked_ir_raw_sha256')and x.get('entry')==f and x.get('effect_mask')==0 and x.get('requires_atomic')is False and x.get('may_pause')is False,'E_PIN','actual independent linked union root check differs');checks[f]=x
 driver,driver_proof=build_driver(root,comp,kit,out);runtime=[T.path_for(root,root,rel)for rel in kit['runtime_objects']]
 for rel,p in zip(kit['runtime_objects'],runtime):need(raw(p)==kit['files'][rel],'E_ENGINE','exact existing ABI runtime object differs')
 rb=canonical(roots);rh=sha(roots);env={'target':'single-verified-multi-entry-image-v1','core_sha256':T.V33_CORE,'driver_sha256':raw(driver),'compiler_component_sha256':TYPED_COMPONENT_SHA,'roots_sha256':rh,'kit_sha256':T.V33_KIT_SHA}
 mods=T.TypedObjects(rc,kit,env);dispatch,objects,rows=mods.generate(source,union);dp=out/'dispatch.o';dp.write_bytes(dispatch);paths=[]
 for j,(_,d)in enumerate(objects.items()):
  p=out/f'part-{j}.o';p.write_bytes(d);paths.append(p)
 ro=rb+b'\0'+rh.encode()+b'\0';roobj=out/'roots.o';roobj.write_bytes(E.elf_part(b'',[],[],ro,[('bind_host_multi_entry_roots',0,len(rb)+1),('bind_host_multi_entry_roots_sha256',len(rb)+1,65)]));exe=out/'program.elf';arc=root/kit['archive'];argv=[kit['compiler'],*kit['flags'],'-o',exe,driver,dp,roobj,*paths,*runtime,arc,*kit['link_tail']]
 z,_=link.call(argv,out,'E_LINK');trace=z.decode().splitlines();expected=[driver.resolve(),dp.resolve(),roobj.resolve(),*[p.resolve()for p in paths],*[p.resolve()for p in runtime],arc.resolve()];actual=[];systems=set()
 for line in trace:
  p=Path(line.strip())
  if p.resolve()in expected:actual.append(p.resolve())
  else:need(str(p)in kit['system_link_inputs'],'E_ENGINE','unlocked real link input');systems.add(str(p))
 need(actual==expected and systems==set(kit['system_link_inputs']),'E_LINK','exact linker input order/set differs')
 binary=exe.read_bytes();need(len(binary)<=T.MAX_ELF_BYTES,'E_RESOURCE','single image too large');audit=mods.audit(binary,union);im=S.Image(binary)
 for n,v in [('bind_host_multi_entry_roots',rb+b'\0'),('bind_host_multi_entry_roots_sha256',rh.encode()+b'\0')]:
  addr,size=im.symbol(n);need(size==len(v)and im.bytes_at(addr,size,'data')==v,'E_LINK','linked readonly approved root list differs')
 need(T.verify_kit(root,root)==kit and raw(driver)==DRIVER_OBJECT_SHA and raw(ip)==h,'E_PIN','linked verified inputs changed')
 receipt={'ok':True,'schema':'bind-single-verified-multi-entry-image-build-v1','primary_transport_sha256':sha(source),'primary':primary,'roots':roots,'roots_sha256':rh,'original_root_source_proofs':proof,'union_ir_sha256':h,'union_check_receipts':checks,'union_stable_descriptor_sha256':descriptors,'compiler_sha256':TYPED_COMPONENT_SHA,'driver_build':driver_proof,'core_sha256':T.V33_CORE,'kit_sha256':T.V33_KIT_SHA,'actual_link_input_trace':trace,'linked_image_audit':audit,'partitions':rows,'function_count':len(union['functions']),'native_image_sha256':raw(exe),'single_linked_image':True,'no_interpreted_native_fallback':True}
 (out/'receipt.json').write_bytes(canonical(receipt));return receipt
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--request',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 try:a.output.mkdir();x=run(a.root.resolve(),read(a.request),a.output.resolve());print(json.dumps(x,sort_keys=True,separators=(',',':')))
 except Exception as e:print(json.dumps({'ok':False,'code':'E_MULTI_IMAGE_LINK','error':str(e)}));sys.exit(1)
