"""Public explicit ordinary scalar GCC14 source import; no implicit profile or authority changes."""
import pathlib,hashlib,subprocess,tempfile,sys,os,json,shutil
CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8';OLD='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73';PROFILE='c-gcc14-closed-ssa'
H=lambda b:hashlib.sha256(b).hexdigest()
PINS={'compiler_ingest.py': '7e13629c45bccabedb1a22545e2e21b767ad29893df5234a74fa522c39f2075d', 'ssa_bridge.py': '95a40d43e8f5c52e60b3ed1d807ebb28132ad43dc5744d5478da90057f3da053', 'derive_c.py': '188aae338de2b7265bf484c49e1468472b2eda069882a9c1facfef8d931441ef'}

def invoke(a,*,root,bounded,need,canon,parse,core_identity,core_call,publish_files,file_pin,pin_validate,read_json):
    inbound=a.from_language=='c' and a.to_language=='bind';outbound=a.from_language=='bind' and a.to_language=='c'
    need(a.profile==PROFILE and (inbound or outbound),'E_PROFILE','explicit GCC14 closed scalar C ↔ Bind only')
    need(a.output and not any(getattr(a,k,None)for k in ('apply_to','notes','notes_out','runtime_out','typescript_dir','cpp_namespace','cpp_entry_symbol','cpp_base_source','c_callback_namespace','c_callback_base_source','java_namespace','java_entry_name','java_entry_descriptor','java_base_source','java_managed_selection','entry','map','identity_map','expect_map_sha256')) and (not inbound or a.pin is None) and a.c_abi in (None,'lp64-signed-char'),'E_INPUT','manifest contains exact entry/configuration; new checked output directory only')
    # Explicit profile selects the exact already-released checker, never silently changes ordinary CLI default.
    historical_default=root/'bind-native-v19-gc-resource-runtime-kit/shared/bind-core';
    if a.core_sha256 is None and a.core.resolve()==historical_default.resolve():
        need(H(historical_default.read_bytes())==OLD,'E_ENGINE','current default historical core differs');core=root/'bind-v37-flow-fix/bind-core-flow-fix';engine=H(core.read_bytes())
    else:core,engine=core_identity(a)
    need(engine==CORE,'E_ENGINE','exact supported GCC14 checked core required');comp=root/'bind-c-gcc14-ssa';
    def verify():
        need(PINS and all((comp/k).is_file()and H((comp/k).read_bytes())==v for k,v in PINS.items()),'E_ENGINE','exact GCC14 SSA translator components differ')
    verify();raw=bounded(a.source);source_raw=H(raw);need(a.expect_input_sha256 is None or a.expect_input_sha256==source_raw,'E_PIN','manifest raw source identity differs');out=a.output.absolute();need(out.parent.is_dir() and not os.path.lexists(out),'E_OUTPUT','new output directory required')
    if outbound:
        g=parse(raw);pin=file_pin(g)
        if a.pin:pin_validate(read_json(a.pin),pin)
        with tempfile.TemporaryDirectory(prefix='bind-public-gcc14-c-derived-')as tmp:
            p=pathlib.Path(tmp);snapshot=p/'source.json';snapshot.write_bytes(canon(g));flat=p/'projection.json';r=subprocess.run([sys.executable,str(comp/'derive_c.py'),str(snapshot),str(flat),str(core)],capture_output=True,timeout=180)
            if r.returncode:return {'ok':False,'code':'E_TARGET_UNSUPPORTED','error':'exact independently admitted ordinary scalar projection refused: '+r.stderr.decode(errors='replace').splitlines()[-1][:512],'published':False},1
            d=parse(r.stdout);need(d.get('exact_independently_checked_ir_equal') and d['original_source_sha256']==pin['source_sha256'],'E_PIN','actual original/projection equality proof differs')
            target=p/'derived';target.mkdir();r=subprocess.run([str(pathlib.Path(__file__).resolve().parent/'bind'),'compile-target','--target','c','--source',str(flat),'--output',str(target/'program.c')],capture_output=True,timeout=180);x=parse(r.stdout)
            if r.returncode or not x.get('ok'):return {**x,'published':False},1
            need(x['checked_ir_sha256']==d['checked_ir_sha256'],'E_PIN','existing checked C target diverged from original wire');verify();need(bounded(a.source)==raw and H(core.read_bytes())==engine,'E_PIN','source/core changed before publication');d.update({'authority':'derived C source only; current original ordinary bundle remains owner','backend_receipt':x});files=[(out/q.name,q.read_bytes())for q in sorted(target.iterdir())if q.is_file()]+[(out/'projection.json',flat.read_bytes()),(out/'projection-proof.json',canon(d))];out.mkdir(mode=0o700)
            try:publish_files(files)
            except BaseException:
                try:out.rmdir()
                except OSError:pass
                raise
            need(all(H(f.read_bytes())==H(b)for f,b in files),'E_OUTPUT','actual derived C artifact differs')
        return {'ok':True,'profile_selection':PROFILE,'published':True,'derived_from_current_source':True,'source_sha256':pin['source_sha256'],'checked_ir_sha256':d['checked_ir_sha256'],'exact_independent_wire_equal':True,'authority_scope':'derived executable C source, not a second authority','artifacts':[{'path':str(f),'sha256':H(b),'bytes':len(b)}for f,b in files]},0
    with tempfile.TemporaryDirectory(prefix='bind-public-gcc14-ssa-')as tmp:
        p=pathlib.Path(tmp)/'artifact';r=subprocess.run([sys.executable,str(comp/'compiler_ingest.py'),str(a.source.absolute()),str(p),str(core)],capture_output=True,timeout=180);x=parse(r.stdout);need(isinstance(x,dict)and type(x.get('ok'))is bool,'E_ENGINE','invalid GCC actual source translator receipt')
        if r.returncode or not x['ok']:return {**x,'published':False},1
        g=parse(bounded(p/'source.json'));m=parse(bounded(p/'map.json'));need(H(canon(g))==x['actual_source_sha256']==m['source_sha256'],'E_PIN','actual exact ordinary graph differs');tr,rc=core_call([str(core),'translate',str(p/'source.json'),'--expect-source-sha',m['source_sha256']],core,engine);need(rc==0 and tr.get('ok')and tr.get('checked_ir_serializable')and tr.get('independent_transport_verified'),'E_CHECK','actual independent checked IR admission required');wire=canon(tr['ir']);need(H(wire)==tr['checked_ir_sha256'],'E_PIN','actual checked wire digest differs');(p/'checked-ir.json').write_bytes(wire);check,rc=core_call([str(core),'check-ir',str(p/'checked-ir.json'),'--expect-ir-sha',H(wire)],core,engine);need(rc==0 and check.get('ok')and check.get('independent_transport_verified'),'E_CHECK','actual independent checked-wire admission failed');(p/'checked-ir-receipt.json').write_bytes(canon(check));verify();need(bounded(a.source)==raw and H(core.read_bytes())==engine,'E_PIN','manifest/core changed before publication')
        # Keep raw compiler evidence next to exact source/map; no existing path replaced.
        files=[(out/q.relative_to(p),q.read_bytes())for q in sorted(p.rglob('*'))if q.is_file()];out.mkdir(mode=0o700)
        try:
            for f,_ in files:f.parent.mkdir(parents=True,exist_ok=True)
            publish_files(files)
        except BaseException:
            # Do not remove anything not created by this invocation.
            for d in sorted({f.parent for f,_ in files},key=lambda x:len(x.parts),reverse=True):
                try:d.rmdir()
                except OSError:pass
            raise
        need(all(H(f.read_bytes())==H(b)for f,b in files),'E_OUTPUT','actual published artifact differs')
    return {'ok':True,'profile_selection':PROFILE,'published':True,'source_sha256':m['source_sha256'],'checked_ir_sha256':H(wire),'checked_core_sha256':engine,'actual_functions':x['actual_functions'],'authority_scope':'new ordinary source candidate; existing graph/project untouched','artifacts':[{'path':str(f),'sha256':H(b),'bytes':len(b)}for f,b in files]},0
