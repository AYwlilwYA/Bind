"""Explicit Java nominal record value source adapter. Current standard source remains sole authority."""
from pathlib import Path
import hashlib,os,sys,tempfile
import direct_translation_candidate as direct
from normalize_translation_candidate import NORMATIVE_SHA
def h(b):return hashlib.sha256(b).hexdigest()
def invoke(a,*,root,bounded,need,canon,parse,preflight,publish_files):
 component=root/'bind-java-record-v58'
 for name,digest in {'java_record.py':'dcf931170c21a62b2714e5f61a5ddd37ac4b1d4a0590f3c5291c1b250acace36','BindJavaRecordAst.java':'c285b0d98792263e07d381fa13330167003266f33405559b088eb539fbbf28e8'}.items():
  need(h((component/name).read_bytes())==digest,'E_ENGINE','exact Java immutable record frontend differs')
 need('java_record' not in sys.modules,'E_ENGINE','fresh isolated Java AST frontend required')
 sys.path.insert(0,str(component))
 import java_record as pod
 d=direct.mod()
 raw=bounded(a.source);need(not a.source.is_symlink() and (not a.expect_input_sha256 or h(raw)==a.expect_input_sha256),'E_PIN','regular exact supplied source')
 out=a.output.absolute();need(out.parent.is_dir()and not os.path.lexists(out),'E_OUTPUT','new output required')
 need(not any((a.map,a.entry,a.cpp_namespace,a.cpp_entry_symbol,a.java_managed_selection,a.c_callback_namespace,a.c_struct_namespace)),'E_INPUT','unrelated compatibility options')
 try:
  if a.from_language=='java':
   need(a.java_namespace and a.java_entry_name and a.java_entry_descriptor and a.target_package and a.target_version and not any((a.standard_base_source,a.identity_map,a.expect_map_sha256)),'E_INPUT','explicit fresh Java source namespace, entry name/descriptor, target package and version')
   wire,origin=pod.Import(a.source,a.java_namespace,a.target_package,a.target_version,a.java_entry_name,a.java_entry_descriptor).run()
   _,defs=d.up.views(wire);reg=d.tp.initial(d.bn.port_view(defs));names={f['DefID']:{p['id']:p['name']for p in f['ports']}for f in origin['functions']}
   labels={pid:names[row['definition_id'].split('::')[-1]][row['name']]for pid,row in reg['live'].items()}
   source=d.direct_from_wire(wire,reg,labels);fixed,r,l=d.wire_from_direct(source)
   need(canon(fixed)==canon(wire)and canon(r)==canon(reg)and canon(l)==canon(labels),'E_ROUNDTRIP','exact direct constructor inverse')
   with tempfile.TemporaryDirectory(prefix='bind-pod-check-')as td:
    f=Path(td)/'source.json';f.write_bytes(canon(source));ck=preflight(f,source,parse,canon,need,root)
   if not ck['ok']:return ck,1
   origin.update({'normative_sha256':NORMATIVE_SHA,'standard':'bind-0.1','source_abi':'jvm21','machine_aggregate_abi_claimed':False,'canonical_source_sha256':h(canon(source)),'port_registry_sha256':h(canon(reg)),'standard_preflight':ck})
   side=Path(str(out)+'.origin.json');need(bounded(a.source)==raw,'E_PIN','original source changed')
   files=[(out,canon(source)+b'\n'),(side,canon(origin)+b'\n')];publish_files(files)
   return {'ok':True,'published':True,'standard':ck['standard'],'status':ck['status'],'program':ck['program'],'checked_ir_sha256':ck['core']['checked_ir_sha256'],'identity_map_sha256':h(canon(origin)),'business_accepted':False,'workspace_created':False,'artifacts':[{'path':str(p),'sha256':h(b)}for p,b in files]},0
  need(a.standard_base_source and a.identity_map and a.expect_map_sha256 and not any((a.java_namespace,a.java_entry_name,a.java_entry_descriptor,a.target_package,a.target_version)),'E_INPUT','current canonical source plus exact prior canonical and origin')
  base_raw=bounded(a.standard_base_source);origin_raw=bounded(a.identity_map);origin=parse(origin_raw);base=parse(base_raw);current=parse(raw)
  need(h(canon(origin))==a.expect_map_sha256 and origin.get('schema')=='bind-java-record-origin-v1'and origin.get('normative_sha256')==NORMATIVE_SHA and origin.get('source_abi')=='jvm21' and origin.get('canonical_source_sha256')==h(canon(base)),'E_PIN','exact original Java immutable record foreign origin')
  prior,pr,pl=direct.decode(base);wire,r,l=direct.decode(current)
  need(h(canon(prior))==origin['ordinary_compatibility_source_sha256']and h(canon(pr))==origin['port_registry_sha256']and canon(pr)==canon(r)and canon(pl)==canon(l)and current['retired_fields']==base['retired_fields'],'E_SCOPE','original nominal definitions/fields and stable ports required')
  ck=preflight(a.source,current,parse,canon,need,root)
  if not ck['ok']:return ck,1
  need(out.name==origin['class']+'.java','E_OUTPUT','Java projection filename must match exact original public class');derived=pod.emit(wire,origin)
  with tempfile.TemporaryDirectory(prefix='bind-pod-inverse-')as td:
   f=Path(td)/(origin['class']+'.java');f.write_bytes(derived)
   again,identity=pod.Import(f,origin['foreign_namespace'],wire['entry']['package'],wire['entry']['version'],origin['entry_name'],origin['entry_descriptor']).run()
  need(canon(again)==canon(wire)and pod.identity_contract(identity)==pod.identity_contract(origin),'E_ROUNDTRIP','actual Java semantic reimport differs from current graph or nominal identity')
  direct.restore_with_registry(again,r,l,current['retired_fields'],current)
  need(bounded(a.source)==raw and bounded(a.standard_base_source)==base_raw and bounded(a.identity_map)==origin_raw,'E_PIN','projection inputs changed')
  receipt={'schema':'bind-java-record-reverse-v1','standard':'bind-0.1','source_sha256':h(canon(current)),'java_raw_sha256':h(derived),'actual_javac_semantic_reimport_exact':True,'actual_direct_authority_reimport_exact':True,'business_accepted':False,'workspace_created':False}
  files=[(out,derived),(Path(str(out)+'.receipt.json'),canon(receipt)+b'\n')];publish_files(files)
  return {'ok':True,'published':True,'standard':ck['standard'],'status':ck['status'],'projection':receipt,'artifacts':[{'path':str(p),'sha256':h(b)}for p,b in files]},0
 except pod.Refusal as e:return {'ok':False,'code':e.code,'error':str(e),'published':False},1
