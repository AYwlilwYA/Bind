"""Public derived concrete C++ projection with actual GCC exact reimport."""
import hashlib,os,subprocess,sys,tempfile
from pathlib import Path
SHA='3ae9c43658bcb175d26a450b10dadebdd8cbfa69f628fac507fd7015789c29b9'
IMPORT='4d8b3dbeda7638e0427dd93cc23ded90075a82ab05e7399a84823ad4491bbbcf'
MAPPER='dfdc9af263fbe5e428d4c954eab994cfdc8b5ee8db735209994948c7a4e45043'
CONTROL_IMPORT='ca7ec9655a33a94760a096c088080319c72cc847c2cbe240b05fb3d64a8ee3ca'
CONTROL_EXPORT='0baa93f9d71abe4a222b0216a4ee6c021f1a136a1c8f7319f32a5e35f3669f2f'
CORE='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
def h(b):return hashlib.sha256(b).hexdigest()
def invoke(a,*,root,bounded,need,canon,parse,read_json,file_pin,pin_validate,core_identity,core_call,publish_files):
    need(a.from_language=='bind' and a.to_language=='cpp' and a.profile in ('cpp-gcc14-closed','cpp-gcc14-control','cpp-gcc14-width'),'E_PROFILE','explicit same-origin supported C++ projection profile only')
    need(a.output and a.identity_map and not any((a.apply_to,a.entry,a.notes,a.notes_out,a.runtime_out,a.c_abi,a.typescript_dir,a.cpp_namespace,a.cpp_entry_symbol)),'E_INPUT','C++ projection requires existing identity map and new output paths only; no authority changes')
    base_tool=root/'bind-cpp-roundtrip-v33/export_cpp.py';imp=root/'bind-cpp-executable-v32/translate_cpp.py';mapper=root/'bind-cpp-semantic-v27/inspect_cpp.py'
    selected_control=a.profile=='cpp-gcc14-control';selected_width=a.profile=='cpp-gcc14-width'
    tool=root/'bind-cpp-width-v53/export_control.py' if selected_width else root/'bind-cpp-control-v34/export_control.py' if selected_control else base_tool
    def verify():
        for p,s in ((base_tool,SHA),(imp,IMPORT),(mapper,MAPPER))+(((tool,CONTROL_EXPORT),(root/'bind-cpp-control-v34/translate_control.py',CONTROL_IMPORT)) if selected_control else ()):
            need(p.is_file() and h(p.read_bytes())==s,'E_ENGINE','exact C++ projection component differs')
        if selected_width:
            for name,digest in {'translate_cpp.py': 'da4dc834831d25caf33d57367556c9c1c190248308f95079009a142cc52bc066', 'translate_control.py': '816e17bcc0afd1047841e1a9246011256ac1b4637798d6547a9ba6adbe913923', 'export_cpp.py': 'a27e849ab42cf96c62299f6c985502eff4b91d1c59609ea5402e956cda904d81', 'export_control.py': '3379f63014c31de6f4bc7d06b4936d301ff88c15e10e9d6ed1ae47cc25557daf'}.items():need(h((tool.parent/name).read_bytes())==digest,'E_ENGINE','exact C++ width projection component differs')
    verify();core,core_sha=core_identity(a);need(core_sha==CORE,'E_ENGINE','exact supported C++ projection core required')
    raw=bounded(a.source);raw_sha=h(raw);prior=bounded(a.identity_map);prior_sha=h(canon(parse(prior)))
    base=a.cpp_base_source or a.source;br=bounded(base)
    need(a.expect_input_sha256 is None or a.expect_input_sha256==raw_sha,'E_PIN','Bind input raw SHA differs')
    need(a.expect_map_sha256 is None or a.expect_map_sha256==prior_sha,'E_PIN','prior C++ map canonical SHA differs')
    source=parse(raw);pin=file_pin(source)
    if a.pin:pin_validate(read_json(a.pin),pin)
    out=a.output.absolute();mp=(a.map or Path(str(out)+'.map.json')).absolute();ip=Path(str(out)+'.ir.json');rp=Path(str(out)+'.receipt.json')
    outputs=(out,mp,ip,rp);need(len({p.resolve()for p in outputs})==4 and all(p.parent.is_dir() and not os.path.lexists(p)for p in outputs),'E_OUTPUT','new distinct projection/map/IR/receipt paths required')
    with tempfile.TemporaryDirectory(prefix='bind-public-cpp-projection-')as td:
        p=Path(td)/'projected'
        cmd=[sys.executable,str(tool),'--source',str(a.source.absolute()),'--base-source',str(base.absolute()),'--identity-map',str(a.identity_map.absolute()),'--core',str(core),'--core-sha256',core_sha,'--expect-source-sha256',pin['source_sha256'],'--output',str(p)]
        try:r=subprocess.run(cmd,capture_output=True,timeout=120)
        except subprocess.TimeoutExpired:return {'ok':False,'code':'E_TIMEOUT','error':'actual GCC projection and exact reimport timed out','published':False},1
        x=parse(r.stdout);need(isinstance(x,dict)and type(x.get('ok'))is bool,'E_ENGINE','invalid projection receipt')
        if r.returncode or not x['ok']:return {**x,'published':False},1
        c=bounded(p/'program.cpp');m=parse(bounded(p/'map.json'));ir=parse(bounded(p/'checked-ir.json'));rcpt=parse(bounded(p/'receipt.json'))
        need(h(c)==rcpt['cpp_sha256']==x['cpp_sha256'] and rcpt['canonical_graph_byte_identical'] and x['reimport_exact'] and rcpt['current_source_sha256']==pin['source_sha256']==rcpt['actual_reimport_source_sha256']==m['program_source_sha256'] and rcpt['prior_map_sha256']==prior_sha and rcpt['checked_core_sha256']==core_sha,'E_PIN','actual exact GCC projection identity differs')
        check,rc=core_call([str(core),'check',str(a.source.absolute()),'--expect-source-sha',pin['source_sha256']],core,core_sha)
        need(rc==0 and check.get('ok') and check.get('independent_transport_verified') and check.get('checked_ir_sha256')==h(canon(ir))==rcpt['actual_reimport_ir_sha256'],'E_CHECK','independent public exact source/IR differs')
        verify();need(bounded(a.source)==raw and bounded(base)==br and bounded(a.identity_map)==prior and h(core.read_bytes())==core_sha,'E_PIN','source/base/map/core changed before publication')
        files=[(out,c),(mp,canon(m)+b'\n'),(ip,canon(ir)),(rp,canon(rcpt)+b'\n')]
        publish_files(files)
    return {'ok':True,'program':pin,'profile_selection':a.profile,'published':True,'checked_core_sha256':core_sha,'checked_ir_sha256':h(canon(ir)),'input_raw_sha256':raw_sha,'input_map_sha256':prior_sha,'artifacts':[{'path':str(p),'sha256':h(b),'bytes':len(b)}for p,b in files],'authority_scope':'derived_concrete_cpp_projection_not_second_authority','exact_reimport':True,'semantic_edit_definitions':rcpt['semantic_edit_definitions'],'execution_contract':rcpt['execution_contract'],'template_scope':rcpt['template_scope']},0
