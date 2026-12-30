"""Static-only public adapter for exact reviewed C CRC32 caller import/export.
No C/library execution, no grant, native compile, Store or alternate CLI/core.
"""
from pathlib import Path
import hashlib,importlib.util,json,os,tempfile

IMPORT_SHA='bcdfa2d972316cee65670ae50b841b074ff6bad9708baae4a4c02ce3ff03d690'
def h(b):return hashlib.sha256(b).hexdigest()
def module(need):
    p=Path(__file__).resolve().parent/'import_crc32.py'
    need(p.is_file()and h(p.read_bytes())==IMPORT_SHA,'E_ENGINE','exact reviewed C source import component differs')
    spec=importlib.util.spec_from_file_location('bind_crc32_source_import_v131',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def fail(code,error):
    return {'ok':False,'code':code,'error':str(error),'published':False,'permission_granted':False,'foreign_execution':False,'business_accepted':False},1
def result(action,ck,ctx,**kwargs):
    return {'ok':True,'status':'checked_candidate_not_business_accepted','action':action,'ordinary_source_scope':'existing legacy-named module package with interpreted reviewed external capability; not pure standard workspace/native or accepted business authority','checked_ir_sha256':ck['checked_ir_sha256'],'effect_mask':ck['effect_mask'],'may_pause':ck['may_pause'],'steps':ck['steps'],'checked_static_only':True,'reviewed_source_pins':ctx.pins(),'default_grants':[],'required_grants_metadata':[ctx.pol['grant']],'permission_granted':False,'foreign_execution':False,'business_accepted':False,'workspace_created':False,**kwargs}
def invoke(a,*,root,entry,canon,publish_files,need):
    m=module(need)
    try:
        m.need(a.library=='zlib','E_SCOPE','only exact reviewed zlib CRC32 source compatibility')
        out=a.output.absolute()
        m.need(out.parent.is_dir()and not os.path.lexists(out),'E_OUTPUT','new output path and existing parent required')
        conraw=m.read(a.contract,a.expect_contract_sha256);con=m.parse(conraw)
        if a.c_library_action=='import-source':
            raw=m.read(a.source,a.expect_source_sha256)
            ctx=m.Context(root,entry);pkg,origin=m.lower(ctx,raw,con,a.target_package,a.target_version)
            with tempfile.TemporaryDirectory(prefix='bind-crc32-import-static-')as td:
                p=Path(td)/'checked';ck=m.static_check(ctx,pkg,p)
                origin.update({'contract_raw_sha256':h(conraw),'source_raw_sha256':h(raw),'checked_ir_sha256':ck['checked_ir_sha256']})
                files={'app.package.json':(p/'app.package.json').read_bytes(),'library/Bind.Zlib@1.3.1.json':(p/'library/Bind.Zlib@1.3.1.json').read_bytes(),'library.lock.json':(p/'library.lock.json').read_bytes(),'origin.json':canon(origin)+b'\n','static-check.json':(p/'check.json').read_bytes(),'static-lock.json':(p/'lock-receipt.json').read_bytes()}
                m.need(m.read(a.source,a.expect_source_sha256)==raw and m.read(a.contract,a.expect_contract_sha256)==conraw,'E_PIN','source/contract changed before publication')
                ctx.verify()
                # Optional directory publication is not crash-atomic. Existing
                # public no-overwrite publisher owns new hardlinks only.
                out.mkdir()
                sub=out/'library'
                try:
                    sub.mkdir();publish_files([(out/n,v)for n,v in files.items()])
                except BaseException:
                    for q in (sub,out):
                        try:q.rmdir()
                        except OSError:pass
                    raise
                m.need(all(h((out/n).read_bytes())==h(v)for n,v in files.items()),'E_PIN','exact newly published static files differ')
                return result('import-source',ck,ctx,published=True,output_directory=str(out),package=str(out/'app.package.json'),package_raw_sha256=h(files['app.package.json']),package_canonical_sha256=h(canon(pkg)),origin=str(out/'origin.json'),origin_raw_sha256=h(files['origin.json']),library_dir=str(sub),library_lock=str(out/'library.lock.json'),core=str(ctx.root/m.CORE_REL),core_sha256=m.CORE_SHA,source_raw_sha256=h(raw),contract_raw_sha256=h(conraw),artifacts={n:h(v)for n,v in files.items()}),0
        m.need(a.c_library_action=='export-source','E_SCOPE','exact CRC32 source action')
        curraw=m.read(a.package,a.expect_package_sha256);baseraw=m.read(a.base_package,a.expect_base_package_sha256);oraw=m.read(a.origin,a.expect_origin_sha256)
        pkg=m.parse(curraw);base=m.parse(baseraw);o=m.parse(oraw)
        m.need(o['contract_raw_sha256']==h(conraw)and o['contract']==con and o['contract_canonical_sha256']==h(canon(con))and o['original_package_sha256']==h(canon(base)),'E_PIN','exact original explicit caller contract and base package identity')
        ctx=m.Context(root,entry)
        # The original base itself must actually still reverse under the
        # declared physical identity; current graph independently checked.
        m.reverse(ctx,base,o)
        with tempfile.TemporaryDirectory(prefix='bind-crc32-export-static-')as td:
            p=Path(td)/'checked';ck=m.static_check(ctx,pkg,p)
            raw=m.reverse(ctx,pkg,o)
            m.need(m.read(a.package,a.expect_package_sha256)==curraw and m.read(a.base_package,a.expect_base_package_sha256)==baseraw and m.read(a.origin,a.expect_origin_sha256)==oraw and m.read(a.contract,a.expect_contract_sha256)==conraw,'E_PIN','original or current input changed before projection publication')
            ctx.verify();publish_files([(out,raw)])
            m.need(h(out.read_bytes())==h(raw),'E_PIN','exact natural C projection bytes')
            return result('export-source',ck,ctx,published=True,output=str(out),output_sha256=h(raw),package_canonical_sha256=h(canon(pkg)),exact_original_base_sha256=h(canon(base)),origin_raw_sha256=h(oraw),contract_raw_sha256=h(conraw),actual_official_C_AST_reimport_exact=True),0
    except m.Refusal as e:return fail(e.code,e)
    except (OSError,ValueError,TypeError,KeyError)as e:return fail('E_INPUT',e)
