"""Pin-checked public glue for the explicit new value-only C width profile."""
from pathlib import Path
import hashlib,importlib.util,os,sys,tempfile,subprocess
from experiments.object_view import Error,need,canon,sha
H=Path(__file__).resolve().parent
FILES={'bridge.py':'ad2e6ef9ccef71a519dd43cedcb33da322a736c2bfb176e5b5e8f69e66751f17','c_integer_promotion.py':'b3d875927005af8d4a6f352834e2da7f5dd0249bd420a41278c9d1a92c2a159d','bind_checked_width.h':'2fa94fa78cbd341fdffeb09f49e61e7499808a05023dea3ae7386b74c23d35fc'}
def invoke(a,*,root,core_identity,core_call,file_pin,pin_validate,read_json,parse,publish_files,bounded,rawsha,load_c_vendor):
    inbound=a.from_language=='c' and a.to_language=='bind';outbound=a.from_language=='bind' and a.to_language=='c'
    need(inbound or outbound,'E_PROFILE','c-fixed-width is explicitly C ↔ Bind')
    need(a.output and not a.apply_to and not a.notes,'E_INPUT','new checked files only; exact identity map, not notes or Project/CAS')
    need(not (inbound and (a.identity_map or a.pin or a.runtime_out)) and not(outbound and (a.entry or a.notes_out)),'E_INPUT','input/output identity/provenance flags conflict')
    p=a.map if inbound else a.identity_map
    mapping=parse(bounded(p))if p else None;map_sha=sha(mapping)if mapping is not None else None
    need((p is None and a.expect_map_sha256 is None)or(p is not None and isinstance(mapping,dict) and mapping.get('schema')=='bind-c-fixed-width-projection-v1' and a.expect_map_sha256 is not None and a.expect_map_sha256==map_sha),'E_MAP','prior identity map requires exact canonical SHA and known schema')
    abi=a.c_abi or (mapping.get('abi',{}).get('id')if isinstance(mapping,dict)else None)
    need(abi in ('lp64-signed-char','lp64-unsigned-char'),'E_ABI','explicit pinned GNU LP64 char ABI or prior identity required')
    need(not mapping or isinstance(mapping,dict)and mapping.get('abi',{}).get('id')==abi,'E_ABI','stale or different ABI')
    need(all((H/n).is_file()and rawsha(H/n)==h for n,h in FILES.items()),'E_ENGINE','exact width projection dependencies differ')
    core,core_sha=core_identity(a);load_c_vendor(parse)
    q=H/'bridge.py';spec=importlib.util.spec_from_file_location('_bind_public_width_bridge',q);mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod);mod.configure(root)
    source=bounded(a.source);raw=hashlib.sha256(source).hexdigest()
    need(a.expect_input_sha256 is None or raw==a.expect_input_sha256,'E_PIN','actual source input differs')
    out=a.output.absolute();need(not os.path.lexists(out)and out.parent.is_dir(),'E_OUTPUT','new output required')
    helper=H/'bind_checked_width.h';adjacent=None;reused=[]
    try:
        if inbound:
            g,m,notes=mod.import_c(source.decode('utf-8'),abi,mapping,a.entry);program=file_pin(g)
            if notes['uses_exact_generated_helper']:
                adjacent=a.source.absolute().parent/helper.name
                need(adjacent.is_file()and not adjacent.is_symlink()and rawsha(adjacent)==FILES[helper.name],'E_PIN','generated C input requires exact adjacent checked helper bytes')
            files=[(out,canon(g)+b'\n'),(Path(str(out)+'.map.json'),canon(m)+b'\n'),((a.notes_out or Path(str(out)+'.notes.json')).absolute(),canon(notes)+b'\n')]
        else:
            g=parse(source);program=file_pin(g)
            if a.pin:pin_validate(read_json(a.pin),program)
            if mapping and mapping.get('source_sha256')!=program['source_sha256']:
                need(a.pin is not None,'E_STALE','edited Bind source requires current ProgramPin and exact old identity')
            text,m=mod.export_c(g,abi,mapping)
            mp=(a.map or Path(str(out)+'.map.json')).absolute();rt=(a.runtime_out or out.parent/helper.name).absolute()
            need(rt.name==helper.name and rt.parent.resolve()==out.parent.resolve(),'E_OUTPUT','exact helper must be adjacent to new C')
            files=[(out,text.encode()),(mp,canon(m)+b'\n')]
            if os.path.lexists(rt):
                need(rt.is_file()and not rt.is_symlink()and rawsha(rt)==FILES[helper.name],'E_OUTPUT','existing helper not exact')
                reused.append({'path':str(rt),'sha256':FILES[helper.name]})
            else:files.append((rt,helper.read_bytes()))
            notes={}
    except mod.BridgeError as e:
        return {**e.data(),'published':False},1
    except (KeyError,TypeError,ValueError,AttributeError,RecursionError,UnicodeError)as e:
        if isinstance(e,Error):raise
        return {'ok':False,'code':'E_SCHEMA','error':str(e),'published':False},1
    with tempfile.TemporaryDirectory(prefix='bind-width-check-')as td:
        f=Path(td)/'source.json';f.write_bytes(canon(g))
        receipt,rc=core_call([str(core),'check',str(f),'--expect-source-sha',program['source_sha256']],core,core_sha)
    if rc or not receipt.get('ok'):return {'ok':False,'code':receipt.get('code','E_CHECK'),'error':receipt.get('message','actual core rejected projection'),'core':receipt,'published':False},1
    need(receipt.get('source_sha256')==program['source_sha256']and receipt.get('source_schema')==1 and receipt.get('effect_mask')==0,'E_PIN','actual independent ordinary source admission differs')
    need(rawsha(core)==core_sha and hashlib.sha256(bounded(a.source)).hexdigest()==raw and all(rawsha(H/n)==v for n,v in FILES.items()) and rawsha(root/'bind-selfhost-v2/experiments/c-bidir/bridge.py')==mod.BASE_SHA,'E_PIN','source/component/core changed before publication')
    if p:need(sha(parse(bounded(p)))==map_sha,'E_PIN','prior map changed')
    if adjacent:need(not adjacent.is_symlink()and rawsha(adjacent)==FILES[helper.name],'E_PIN','input checked helper changed')
    need(len({p.resolve()for p,_ in files})==len(files)and all(not os.path.lexists(p)and p.parent.is_dir()for p,_ in files),'E_OUTPUT','distinct new outputs only')
    need(all(len(v)<=16*1024*1024 for _,v in files),'E_RESOURCE','projection output exceeds transport bound')
    publish_files(files)
    need(all(rawsha(p)==hashlib.sha256(v).hexdigest()for p,v in files),'E_OUTPUT','actual published file identity differs')
    return {'ok':True,'program':program,'profile_selection':'c-fixed-width','c_abi':abi,'authority_scope':'checked_source_candidate_no_workspace_commit'if inbound else'derived_current_Bind_graph_exact_reimport_not_second_authority','checked_core_sha256':core_sha,
            'input_map_sha256':map_sha,'output_map_sha256':sha(m),'runtime_adapter_sha256':FILES[helper.name],'translator_sha256':FILES['bridge.py'],'input_raw_sha256':raw,
            'core':receipt,'published':True,'exact_current_graph_reimport':outbound,'arbitrary_macros_supported':False,
            'artifacts':[{'path':str(p),'sha256':hashlib.sha256(v).hexdigest(),'bytes':len(v)}for p,v in files],'reused_artifacts':reused},0
