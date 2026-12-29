"""Public source-only exact Pin glue; the current ordinary graph is sole authority."""
from pathlib import Path
import hashlib,importlib.util,os,sys,tempfile
from experiments.object_view import Error,need,canon,sha
H=Path(__file__).resolve().parent
FILES={'constant_eval.py': 'b825b0825d101234b3b89b46e56e16c7b7df3cab7f352ba2e10f6011deadc815', 'project.py': '9871ade896fafc0e6d0a425cb5a5f118bf82f0c39ca5274dc753d867aa620a00', 'body_engine.py': 'ea0640cb9d67c53fb5cf6538c268f51706aa97ca42d1d985aa06c9335ed465e5', 'c_integer_promotion.py': 'b3d875927005af8d4a6f352834e2da7f5dd0249bd420a41278c9d1a92c2a159d', 'bind_checked_width.h': '2fa94fa78cbd341fdffeb09f49e61e7499808a05023dea3ae7386b74c23d35fc', 'cpp_closed.py': '0f7b642e2f09d36fdda696f5a41172060c68659c32cec50cc002329374f115b1'}
EXTERNAL={'bind-c-multitu-next/src/multitu.py':'a6bf4ab893a0deed30c040394f191c4f0242ac6e5de930aadef8f9c0f2e689bb','bind-c-const-data-next/src/const_data.py':'78b4d559a8513891a0c197d714728f04ad08dbfdfa87f7363a1458c868f921fa','bind-selfhost-v2/experiments/c-bidir/bridge.py':'9e95d8192e807fac3a721426c2249bdc735a06b1fb1073e3c6ac690ca12d19bd','bind-selfhost-v2/experiments/c-bidir-typed32/bridge.py':'f292800ea7f819ff93ec35f51f637d3472c3295afa184d213a9f9fd5450787ee','bind-selfhost-v2/experiments/c-bidir-typed32/bind_checked32.h':'55d0aec794ae864c14f50724a52f962e3024739a4f99354940b4e0f41a3d16ad'}
def invoke(a,*,root,core_identity,core_call,file_pin,pin_validate,read_json,parse,publish_files,bounded,rawsha,load_c_vendor):
 inbound=a.from_language=='c'and a.to_language=='bind';outbound=a.from_language=='bind'and a.to_language=='c'
 need(inbound or outbound,'E_PROFILE','explicit width project C ↔ Bind only')
 need(a.output and not a.apply_to and not any((a.entry,a.notes,a.runtime_out,a.notes_out)),'E_INPUT','manifest entry, new checked outputs only; no file/Project CAS')
 need((inbound and not a.identity_map and not a.pin)or(outbound and a.identity_map and not a.map),'E_INPUT','import optional --map or export --identity-map required')
 p=a.map if inbound else a.identity_map;mapping=parse(bounded(p))if p else None;map_sha=sha(mapping)if mapping is not None else None
 need((p is None and a.expect_map_sha256 is None)or(p is not None and isinstance(mapping,dict)and mapping.get('schema')in ('bind-c-width-project-identity-v1','bind-c-width-view-project-identity-v1')and a.expect_map_sha256==map_sha),'E_MAP','exact prior width project map SHA and schema required')
 def deps():
  need(all((H/n).is_file()and rawsha(H/n)==v for n,v in FILES.items())and all((root/n).is_file()and rawsha(root/n)==v for n,v in EXTERNAL.items()),'E_ENGINE','exact project conversion dependencies differ')
 deps();load_c_vendor(parse)
 q=H/'project.py';spec=importlib.util.spec_from_file_location('_bind_public_width_project',q);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.configure(root)
 core,core_sha=core_identity(a);raw=bounded(a.source);raw_sha=hashlib.sha256(raw).hexdigest()
 need(a.expect_input_sha256 is None or a.expect_input_sha256==raw_sha,'E_PIN','actual source bytes differ')
 out=a.output.absolute();need(not os.path.lexists(out)and out.parent.is_dir(),'E_OUTPUT','new output file/directory required')
 try:
  with tempfile.TemporaryDirectory(prefix='bind-width-project-public-',dir='/tmp')as td:
   d=Path(td)
   def constant_runner(graph,digest):
    f=d/('constant-'+digest+'.json');f.write_bytes(canon(graph))
    checked,crc=core_call([str(core),'check',str(f),'--expect-source-sha',digest],core,core_sha)
    if crc or not checked.get('ok'):return checked,crc,{},1
    run,rrc=core_call([str(core),'run',str(f),'--expect-source-sha',digest,'--args','{}','--budget','200000'],core,core_sha)
    return checked,crc,run,rrc
   def constant_factory(abi):return m.ceval.Evaluator(m.w,abi,core_sha,constant_runner)
   if inbound:
    graph,identity,notes=m.import_project(a.source,mapping,constant_evaluator_factory=constant_factory);abi=identity['abi']['id'];program=file_pin(graph)
   else:
    graph=parse(raw);program=file_pin(graph);abi=mapping['abi']['id']
    if a.pin:pin_validate(read_json(a.pin),program)
    need(mapping['source_sha256']==program['source_sha256'] or a.pin is not None,'E_STALE','edited graph needs exact current ProgramPin plus prior map SHA')
   need(a.c_abi is None or a.c_abi==abi,'E_ABI','CLI ABI and source/map identity differ')
   f=d/'source.json';f.write_bytes(canon(graph))
   receipt,rc=core_call([str(core),'check',str(f),'--expect-source-sha',program['source_sha256']],core,core_sha)
   if rc or not receipt.get('ok'):return {'ok':False,'published':False,'code':receipt.get('code','E_CHECK'),'error':receipt.get('message','actual core rejected source'),'core':receipt},1
   need(receipt.get('source_sha256')==program['source_sha256']and receipt.get('source_schema')=='bind-bundle-v1','E_PIN','exact actual ordinary bundle check required')
   if outbound:
    notes=m.export_project(graph,mapping,d/'projection',explicit_rebind=bool(a.pin));identity=parse((d/'projection'/'identity.map.json').read_bytes())
   deps();need(rawsha(core)==core_sha and hashlib.sha256(bounded(a.source)).hexdigest()==raw_sha,'E_PIN','source/core changed before publication')
   if p:need(sha(parse(bounded(p)))==map_sha,'E_PIN','prior identity changed')
   if inbound:
    # Re-read all exact complete source/header bytes and actual helper bytes.
    verify=m.Project(a.source,constant_factory)
    need(sha(verify.doc)==notes['project_manifest_sha256'] and {k:hashlib.sha256(v).hexdigest()for k,v in verify.raw.items()}==notes['source_files'],'E_PIN','actual project inputs changed')
    if verify.cpp is not None:need(notes.get('preprocessing')==m.cpp.receipt(verify.cpp),'E_PIN','actual re-expanded CPP provenance changed before publication')
    else:need('preprocessing'not in notes,'E_PIN','preprocessor mode changed before publication')
    if verify.constant_eval.uses:need(notes.get('constant_evaluation',{}).get('projection')==verify.constant_eval.projection(),'E_PIN','actual re-evaluated constant projection changed before publication')
    else:need('constant_evaluation'not in notes,'E_PIN','constant evaluation uses changed before publication')
    if verify.implementation_symbols:need(notes.get('implementation_symbol_admission')==verify.implementation_admission(),'E_PIN','actual implementation declaration owner/site/toolchain changed before publication')
    else:need('implementation_symbol_admission'not in notes,'E_PIN','implementation symbol ownership changed before publication')
    files=[(out,canon(graph)+b'\n'),(Path(str(out)+'.map.json'),canon(identity)+b'\n'),(Path(str(out)+'.notes.json'),canon(notes)+b'\n')]
    publish_files(files)
   else:
    files=[(out/f.name,f.read_bytes())for f in sorted((d/'projection').iterdir())if f.is_file()]
    out.mkdir(mode=0o700)
    try:publish_files(files)
    except BaseException:
     try:out.rmdir()
     except OSError:pass
     raise
   need(all(rawsha(q)==hashlib.sha256(v).hexdigest()for q,v in files),'E_OUTPUT','actual published bytes differ')
   return {'ok':True,'published':True,'profile_selection':m.PROFILE,'program':program,'c_abi':abi,'checked_core_sha256':core_sha,'translator_sha256':FILES['project.py'],'body_engine_sha256':FILES['body_engine.py'],'runtime_adapter_sha256':FILES['bind_checked_width.h'],'core':receipt,'input_raw_sha256':raw_sha,'input_map_sha256':map_sha,'output_map_sha256':sha(identity),'exact_current_graph_reimport':outbound,'actual_cpp_expansion':inbound and 'preprocessing'in notes,'project_angle_headers':notes.get('preprocessing',{}).get('project_angle_headers',{}),'bounded_view_projection':identity['schema']==m.VIEWMAP,'arbitrary_macros_supported':False,'authority_scope':'new checked ordinary source candidate, no Project commit'if inbound else 'derived current ordinary graph, not second authority','artifacts':[{'path':str(q),'sha256':hashlib.sha256(v).hexdigest(),'bytes':len(v)}for q,v in files],'translation_evidence':notes},0
 except (m.w.BridgeError,m.old.Error,m.const.Error,m.cpp.CppError) as e:return {**e.data(),'published':False,'profile_selection':m.PROFILE},1
 except (KeyError,TypeError,ValueError,AttributeError,RecursionError,UnicodeError)as e:
  if isinstance(e,Error):raise
  return {'ok':False,'published':False,'code':'E_SCHEMA','error':str(e)},1
