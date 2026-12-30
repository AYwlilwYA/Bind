"""Public exact attributed Java/JVM static method source projection."""
import hashlib,os,re,subprocess,sys,tempfile
from pathlib import Path
AST='3e76d23a462521681ec63f1f618477a309f657e6d88d1c38af9fa72ec65b4b67'
IMPORT='4d18a822cf352719aef64d330106dd42d2cb57a4e728acad24a23ed0f05656b1'
EXPORT='21c0cca2d387ec3af7a608b3928c5a8f0dfcfe7fbb0eb02b7d4517bea0b40127'
CORE='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
PROFILE='java-javac21-static'
def h(b):return hashlib.sha256(b).hexdigest()
def invoke(a,*,root,bounded,need,canon,parse,read_json,file_pin,pin_validate,core_identity,core_call,publish_files):
    inbound=a.from_language=='java'and a.to_language=='bind';outbound=a.from_language=='bind'and a.to_language=='java'
    need(a.profile==PROFILE and (inbound or outbound),'E_PROFILE','explicit Java static import/projection only')
    need(a.output and not any((a.apply_to,a.entry,a.notes,a.notes_out,a.runtime_out,a.typescript_dir,a.cpp_namespace,a.cpp_entry_symbol,a.cpp_base_source,a.c_abi,a.c_callback_namespace,a.c_callback_base_source)),'E_INPUT','new Java static projection artifacts only; no authority apply or other profile flags')
    d=root/'bind-java-ast-v36';imp=d/'java_bridge.py';exp=d/'java_export.py';ast=d/'BindJavaAst.java'
    def verify():
        for p,s in ((imp,IMPORT),(exp,EXPORT),(ast,AST)):
            need(p.is_file()and h(p.read_bytes())==s,'E_ENGINE','exact official Java AST component differs')
    verify();core,core_sha=core_identity(a);need(core_sha==CORE,'E_ENGINE','exact supported Java static core required')
    raw=bounded(a.source);raw_sha=h(raw);need(a.expect_input_sha256 is None or a.expect_input_sha256==raw_sha,'E_PIN','input raw SHA differs')
    out=a.output.absolute();mp=(a.map or Path(str(out)+'.map.json')).absolute();ip=Path(str(out)+'.ir.json');rp=Path(str(out)+'.receipt.json')
    if inbound:
        need(a.java_namespace and re.fullmatch('[A-Za-z0-9_.-]{1,128}',a.java_namespace)and a.java_entry_name and re.fullmatch('[A-Za-z_][A-Za-z_0-9]*',a.java_entry_name)and a.java_entry_descriptor and re.fullmatch(r'\([IJZ]*\)[IJZ]',a.java_entry_descriptor)and not any((a.identity_map,a.expect_map_sha256,a.pin,a.java_base_source)),'E_INPUT','explicit Java namespace plus actual entry name/descriptor required; new candidate only')
        outputs=(out,mp,ip)
    else:
        need(a.identity_map and not any((a.java_namespace,a.java_entry_name,a.java_entry_descriptor)),'E_INPUT','reverse requires exact earlier Java map; no new method/namespace selector')
        pr=bounded(a.identity_map);pr_sha=h(canon(parse(pr)));need(a.expect_map_sha256 is None or a.expect_map_sha256==pr_sha,'E_PIN','prior Java identity map differs')
        base=a.java_base_source or a.source;br=bounded(base);pin=file_pin(parse(raw))
        if a.pin:pin_validate(read_json(a.pin),pin)
        outputs=(out,mp,ip,rp)
    need(len({p.resolve()for p in outputs})==len(outputs)and all(p.parent.is_dir()and not os.path.lexists(p)for p in outputs),'E_OUTPUT','new distinct Java graph/projection/map/IR paths required')
    with tempfile.TemporaryDirectory(prefix='bind-public-java-static-')as td:
        p=Path(td)/'artifact'
        if inbound:cmd=[sys.executable,str(imp),'--source',str(a.source.absolute()),'--namespace',a.java_namespace,'--entry-name',a.java_entry_name,'--entry-descriptor',a.java_entry_descriptor,'--expect-input-sha256',raw_sha]
        else:cmd=[sys.executable,str(exp),'--source',str(a.source.absolute()),'--base-source',str(base.absolute()),'--identity-map',str(a.identity_map.absolute()),'--expect-source-sha256',pin['source_sha256']]
        cmd+=['--core',str(core),'--core-sha256',core_sha,'--output',str(p)]
        try:r=subprocess.run(cmd,capture_output=True,timeout=120)
        except subprocess.TimeoutExpired:return {'ok':False,'code':'E_TIMEOUT','error':'actual official javac analysis/roundtrip timed out','published':False},1
        x=parse(r.stdout);need(isinstance(x,dict)and type(x.get('ok'))is bool,'E_ENGINE','invalid Java AST receipt')
        if r.returncode or not x['ok']:return {**x,'published':False},1
        m=parse(bounded(p/'map.json'));ir=parse(bounded(p/'checked-ir.json'))
        if inbound:
            g=parse(bounded(p/'source.json'));pin=file_pin(g)
            need(m['source_raw_sha256']==raw_sha and m['program_source_sha256']==pin['source_sha256']==x['source_sha256']and m['checked_core_sha256']==core_sha,'E_PIN','actual attributed Java import identity differs')
            check_source=p/'source.json';files=[(out,canon(g)+b'\n'),(mp,canon(m)+b'\n'),(ip,canon(ir))]
        else:
            rpt=parse(bounded(p/'receipt.json'));basename=rpt['java_basename'];need(basename==out.name and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*\.java',basename),'E_OUTPUT','Java output filename must match actual generated class '+basename)
            j=bounded(p/basename);need(x['reimport_exact']and rpt['canonical_graph_byte_identical']and rpt['method_identity_exact']and h(j)==rpt['java_sha256']==x['java_sha256']and pin['source_sha256']==rpt['current_source_sha256']==m['program_source_sha256']and rpt['prior_map_sha256']==pr_sha and rpt['actual_reimport_ir_sha256']==h(canon(ir)),'E_PIN','actual Java projection/reimport identity differs')
            check_source=a.source.absolute();files=[(out,j),(mp,canon(m)+b'\n'),(ip,canon(ir)),(rp,canon(rpt)+b'\n')]
        check,rc=core_call([str(core),'check',str(check_source),'--expect-source-sha',pin['source_sha256']],core,core_sha)
        need(rc==0 and check.get('ok')and check.get('independent_transport_verified')and check.get('effect_mask')==0 and check.get('checked_ir_sha256')==h(canon(ir)),'E_CHECK','actual public independent Java IR identity differs')
        verify();need(bounded(a.source)==raw and h(core.read_bytes())==core_sha,'E_PIN','source/core changed before publication')
        if outbound:need(bounded(base)==br and bounded(a.identity_map)==pr,'E_PIN','earlier graph/map changed before publication')
        publish_files(files)
    result={'ok':True,'program':pin,'profile_selection':PROFILE,'published':True,'input_raw_sha256':raw_sha,'checked_core_sha256':core_sha,'checked_ir_sha256':h(canon(ir)),'semantic_contract':m['semantic_contract'],'authority_scope':'new_checked_ordinary_source_candidate_not_workspace_commit'if inbound else 'derived_java_source_not_second_authority','artifacts':[{'path':str(p),'sha256':h(b),'bytes':len(b)}for p,b in files]}
    if outbound:result.update(exact_reimport=True,input_map_sha256=pr_sha,semantic_edit_definitions=rpt['semantic_edit_definitions'],execution_contract=rpt['execution_contract'])
    return result,0
