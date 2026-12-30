"""Public closed C callback source bridge and derived projection; exact component glue."""
import hashlib,os,re,subprocess,sys,tempfile
from pathlib import Path
IMPORT='c0daaaecab537954ed33e29012048f7e2b637519fef9e7dbfef5bd94006f257b'
EXPORT='ad3bce9c04df3d96bad7b32e0c56c15bd24ad096abbc06164ec5ef15aaf1a159'
DECL='856f3f78e4105bb062367e1a63021cf1e2476692be07ed3cbd9b222dd3d8a5cf'
HELPER='dfdc9af263fbe5e428d4c954eab994cfdc8b5ee8db735209994948c7a4e45043'
CORE='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
PROFILE='c-lp64-closed-callback'
def h(b):return hashlib.sha256(b).hexdigest()
def invoke(a,*,root,bounded,need,canon,parse,read_json,file_pin,pin_validate,core_identity,core_call,publish_files):
    inbound=a.from_language=='c'and a.to_language=='bind';outbound=a.from_language=='bind'and a.to_language=='c'
    need(a.profile==PROFILE and (inbound or outbound),'E_PROFILE','explicit closed C callback import/projection only')
    need(a.output and not any((a.apply_to,a.notes,a.notes_out,a.runtime_out,a.typescript_dir,a.cpp_namespace,a.cpp_entry_symbol,a.cpp_base_source))and a.c_abi in (None,'lp64-signed-char'),'E_INPUT','new closed C callback artifacts only; no authority apply or unrelated profile flags')
    base_tool=root/'bind-c-callback-v35/callback_bridge.py';exporter=root/'bind-c-callback-v35/callback_export.py';decl=root/'bind-c-function-types/declare.py';helper=root/'bind-cpp-semantic-v27/inspect_cpp.py'
    def verify():
        for p,s in ((base_tool,IMPORT),(exporter,EXPORT),(decl,DECL),(helper,HELPER)):
            need(p.is_file()and h(p.read_bytes())==s,'E_ENGINE','exact closed callback component differs')
    verify();core,core_sha=core_identity(a);need(core_sha==CORE,'E_ENGINE','exact supported callback core required')
    raw=bounded(a.source);raw_sha=h(raw);need(a.expect_input_sha256 is None or a.expect_input_sha256==raw_sha,'E_PIN','input raw SHA differs')
    out=a.output.absolute();mp=(a.map or Path(str(out)+'.map.json')).absolute();ip=Path(str(out)+'.ir.json');rp=Path(str(out)+'.receipt.json')
    if inbound:
        need(a.c_callback_namespace and re.fullmatch('[A-Za-z0-9_.-]{1,128}',a.c_callback_namespace)and a.entry and re.fullmatch('[A-Za-z_][A-Za-z_0-9]*',a.entry)and not any((a.identity_map,a.expect_map_sha256,a.pin,a.c_callback_base_source)),'E_INPUT','explicit namespace and scalar C entry required; new candidate only')
        outputs=(out,mp,ip)
    else:
        need(a.identity_map and not any((a.c_callback_namespace,a.entry)),'E_INPUT','reverse requires exact prior callback identity map, no new entry/namespace')
        pr=bounded(a.identity_map);pr_sha=h(canon(parse(pr)));need(a.expect_map_sha256 is None or a.expect_map_sha256==pr_sha,'E_PIN','prior map differs')
        base=a.c_callback_base_source or a.source;br=bounded(base);pin=file_pin(parse(raw))
        if a.pin:pin_validate(read_json(a.pin),pin)
        outputs=(out,mp,ip,rp)
    need(len({p.resolve()for p in outputs})==len(outputs)and all(p.parent.is_dir()and not os.path.lexists(p)for p in outputs),'E_OUTPUT','new distinct callback projection paths required')
    with tempfile.TemporaryDirectory(prefix='bind-public-c-callback-')as td:
        p=Path(td)/'artifact'
        if inbound:cmd=[sys.executable,str(base_tool),'--source',str(a.source.absolute()),'--namespace',a.c_callback_namespace,'--entry',a.entry,'--expect-input-sha256',raw_sha]
        else:cmd=[sys.executable,str(exporter),'--source',str(a.source.absolute()),'--base-source',str(base.absolute()),'--identity-map',str(a.identity_map.absolute()),'--expect-source-sha256',pin['source_sha256']]
        cmd+=['--core',str(core),'--core-sha256',core_sha,'--output',str(p)]
        try:r=subprocess.run(cmd,capture_output=True,timeout=120)
        except subprocess.TimeoutExpired:return {'ok':False,'code':'E_TIMEOUT','error':'actual callback AST/check operation timed out','published':False},1
        x=parse(r.stdout);need(isinstance(x,dict)and type(x.get('ok'))is bool,'E_ENGINE','invalid callback translator receipt')
        if r.returncode or not x['ok']:return {**x,'published':False},1
        m=parse(bounded(p/'map.json'));ir=parse(bounded(p/'checked-ir.json'))
        if inbound:
            g=parse(bounded(p/'source.json'));pin=file_pin(g);need(m['source_raw_sha256']==raw_sha and pin['source_sha256']==x['source_sha256']==m['program_source_sha256'] and m['checked_core_sha256']==core_sha,'E_PIN','actual callback import identity differs')
            check_source=p/'source.json';files=[(out,canon(g)+b'\n'),(mp,canon(m)+b'\n'),(ip,canon(ir))]
        else:
            c=bounded(p/'program.c');rpt=parse(bounded(p/'receipt.json'))
            need(x['reimport_exact']and rpt['adapters_exact']and rpt['canonical_graph_byte_identical']and h(c)==x['c_sha256']==rpt['c_sha256']and pin['source_sha256']==rpt['current_source_sha256']==m['program_source_sha256']and rpt['prior_map_sha256']==pr_sha and rpt['actual_reimport_ir_sha256']==h(canon(ir)),'E_PIN','actual callback reverse identity differs')
            check_source=a.source.absolute();files=[(out,c),(mp,canon(m)+b'\n'),(ip,canon(ir)),(rp,canon(rpt)+b'\n')]
        ch,rc=core_call([str(core),'check',str(check_source),'--expect-source-sha',pin['source_sha256']],core,core_sha)
        need(rc==0 and ch.get('ok')and ch.get('independent_transport_verified')and ch.get('checked_ir_sha256')==h(canon(ir)),'E_CHECK','actual public callback independent IR identity differs')
        verify();need(bounded(a.source)==raw and h(core.read_bytes())==core_sha,'E_PIN','source/core changed before publish')
        if outbound:need(bounded(base)==br and bounded(a.identity_map)==pr,'E_PIN','base/map changed before publish')
        publish_files(files)
    result={'ok':True,'program':pin,'profile_selection':PROFILE,'published':True,'input_raw_sha256':raw_sha,'checked_core_sha256':core_sha,'checked_ir_sha256':h(canon(ir)),'artifacts':[{'path':str(p),'sha256':h(b),'bytes':len(b)}for p,b in files],'callback_contract':m['callback_contract'],'authority_scope':'new_checked_ordinary_source_candidate_not_workspace_commit'if inbound else 'derived_c_callback_projection_not_second_authority'}
    if outbound:result.update(exact_reimport=True,input_map_sha256=pr_sha,semantic_edit_definitions=rpt['semantic_edit_definitions'],native_execution_contract=rpt['native_execution_contract'])
    return result,0
