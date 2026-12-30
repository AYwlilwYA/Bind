"""Public inbound C++ closed semantic body translator, exact component glue only."""
import hashlib,json,os,re,subprocess,sys,tempfile
from pathlib import Path
SHA='4d8b3dbeda7638e0427dd93cc23ded90075a82ab05e7399a84823ad4491bbbcf'
MAPPER='dfdc9af263fbe5e428d4c954eab994cfdc8b5ee8db735209994948c7a4e45043'
CONTROL='ca7ec9655a33a94760a096c088080319c72cc847c2cbe240b05fb3d64a8ee3ca'
CORE='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
def h(b):return hashlib.sha256(b).hexdigest()
def invoke(a,*,root,bounded,need,canon,parse,file_pin,core_identity,core_call,publish_files):
    need(a.from_language=='cpp' and a.to_language=='bind' and a.profile in ('cpp-gcc14-closed','cpp-gcc14-control','cpp-gcc14-width'),'E_PROFILE','explicit supported C++ import profile required')
    need(a.output and not any((a.apply_to,a.identity_map,a.expect_map_sha256,a.entry,a.notes,a.notes_out,a.runtime_out,a.pin,a.c_abi,a.typescript_dir)),'E_INPUT','C++ semantic import creates ordinary graph, map and IR only; no authority mutation')
    need(isinstance(a.cpp_namespace,str) and re.fullmatch(r'[A-Za-z0-9_.-]{1,128}',a.cpp_namespace) and isinstance(a.cpp_entry_symbol,str) and re.fullmatch(r'_Z[A-Za-z0-9_]+',a.cpp_entry_symbol),'E_INPUT','explicit C++ namespace and exact GCC entry symbol required')
    base=root/'bind-cpp-executable-v32/translate_cpp.py';mapper=root/'bind-cpp-semantic-v27/inspect_cpp.py'
    selected_control=a.profile=='cpp-gcc14-control';selected_width=a.profile=='cpp-gcc14-width'
    tool=root/'bind-cpp-width-v53/translate_control.py' if selected_width else root/'bind-cpp-control-v34/translate_control.py' if selected_control else base
    def verify():
        need(base.is_file() and mapper.is_file() and h(base.read_bytes())==SHA and h(mapper.read_bytes())==MAPPER and tool.is_file() and h(tool.read_bytes())==('816e17bcc0afd1047841e1a9246011256ac1b4637798d6547a9ba6adbe913923' if selected_width else CONTROL if selected_control else SHA),'E_ENGINE','exact C++ semantics mapper differs')
        if selected_width:need(h((tool.parent/'translate_cpp.py').read_bytes())=='da4dc834831d25caf33d57367556c9c1c190248308f95079009a142cc52bc066','E_ENGINE','exact C++ width semantic base differs')
    verify()
    core,core_sha=core_identity(a);need(core_sha==CORE,'E_ENGINE','exact supported C++ import core required')
    raw=bounded(a.source);raw_sha=h(raw)
    need(a.expect_input_sha256 is None or a.expect_input_sha256==raw_sha,'E_PIN','C++ input differs')
    out=a.output.absolute();mp=(a.map or Path(str(out)+'.map.json')).absolute();ip=Path(str(out)+'.ir.json')
    outputs=(out,mp,ip);need(len({p.resolve()for p in outputs})==3 and all(not os.path.lexists(p) and p.parent.is_dir()for p in outputs),'E_OUTPUT','new distinct C++ graph/map/IR paths required')
    with tempfile.TemporaryDirectory(prefix='bind-public-cpp-')as td:
        p=Path(td)/'translated'
        cmd=[sys.executable,str(tool),'--source',str(a.source.absolute()),'--namespace',a.cpp_namespace,'--entry-symbol',a.cpp_entry_symbol,'--core',str(core),'--core-sha256',core_sha,'--expect-input-sha256',raw_sha,'--output',str(p)]
        try:r=subprocess.run(cmd,capture_output=True,timeout=120)
        except subprocess.TimeoutExpired:return {'ok':False,'code':'E_TIMEOUT','error':'actual GCC semantic import timeout','published':False},1
        result=parse(r.stdout);need(isinstance(result,dict) and type(result.get('ok'))is bool,'E_ENGINE','invalid GCC import receipt')
        if r.returncode or not result['ok']:return {**result,'published':False},1
        g=parse(bounded(p/'source.json'));m=parse(bounded(p/'mapping.json'));ir=parse(bounded(p/'checked-ir.json'));pin=file_pin(g)
        need(result['source_sha256']==pin['source_sha256']==m['program_source_sha256'] and m['source_sha256']==raw_sha and m['checked_core_sha256']==core_sha and m['entry_symbol']==a.cpp_entry_symbol and g['schema']==1,'E_PIN','actual C++ ordinary graph identity differs')
        check,rc=core_call([str(core),'check',str(p/'source.json'),'--expect-source-sha',pin['source_sha256']],core,core_sha)
        need(rc==0 and check.get('ok') and check.get('independent_transport_verified') and check.get('checked_ir_sha256')==h(canon(ir)),'E_CHECK','independent public same-source IR check differed')
        verify();need(h(bounded(a.source))==raw_sha and h(core.read_bytes())==core_sha,'E_PIN','C++ source/core changed before publication')
        files=[(out,canon(g)+b'\n'),(mp,canon(m)+b'\n'),(ip,canon(ir))]
        publish_files(files)
    return {'ok':True,'program':pin,'profile_selection':a.profile,'published':True,'checked_core_sha256':core_sha,'checked_ir_sha256':h(canon(ir)),'input_raw_sha256':raw_sha,'artifacts':[{'path':str(p),'sha256':h(b),'bytes':len(b)}for p,b in files],'authority_scope':'new_checked_ordinary_source_candidate_not_workspace_commit','runtime_scope':m['coverage'],'undefined_domain':m['undefined_domain']},0
