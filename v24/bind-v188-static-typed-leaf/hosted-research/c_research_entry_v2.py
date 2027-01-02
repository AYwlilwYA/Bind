"""Explicit eight-route C entry. Delegate exact implementations; no profile inference/fallback."""
import pathlib,sys,hashlib,json,subprocess,os
P=pathlib.Path;HOST=P(__file__).resolve().parent
PINS={'c_research_entry.py':'87dc3cb934485c379a5f169b595eb06eafdc0529919857f36da9d6f38a424283','c_array_ref_read.py':'f040a7a28835ace7474a190d6faf5c0dba8073d7f59dba02ea372523da64fbfb','c_pure_record.py':'7237dd67a8f7c4b7286f7651439d9b29d9f1fc0d14823ec38db03d3b7c05919f','reverse_pure_record_manifest.py':'06e834e19f1f8fec1e5a5f26350d9b5df36e6276557eb89f1cd414955d403b3f','c_mixed_record.py':'12f73766c2851fbf1dd6b2502d43f80b9998eeba78456468bf177d58a0ce4e20','reverse_mixed_record.py':'d8c201913436e948365c0d0ce8a603964a19b5a0ef5cbe9f14980866d9a1cb05','ilp32_value_research.py':'3a651d70ce96111a6626276b361659b41a2fd21dd2145842545bd0c40340dfbf'}
def need(v,m):
    if not v:raise ValueError(m)
def pinned(p,n):
    need(p.is_file()and not p.is_symlink()and hashlib.sha256(p.read_bytes()).hexdigest()==PINS[n],'exact delegated candidate missing/different: '+n)
    return p
def manifest_schema(p,schema):
    need(p.is_file()and not p.is_symlink()and p.stat().st_size<=256*1024,'bounded ordinary explicit manifest required')
    def pairs(a):
        d={}
        for k,v in a:need(k not in d,'duplicate manifest key');d[k]=v
        return d
    obj=json.loads(p.read_bytes(),object_pairs_hook=pairs)
    need(isinstance(obj,dict)and obj.get('schema')==schema,'explicit route manifest schema differs')
def command(root,route,argv,*,pure_test_path=None):
    root=root.resolve()
    need(route in ('hosted','byte-region-manifest','array-ref-read-manifest','pure-record-manifest','pure-record-reverse-manifest','mixed-record-manifest','mixed-record-reverse-manifest','ilp32-value-research'),'unknown route; explicit route required')
    if route in('hosted','byte-region-manifest'):
        need(len(argv)==(5 if route=='hosted'else 3),'exact existing route arguments required')
        p=pinned(root/'c_research_entry.py','c_research_entry.py')
        return [sys.executable,'-B',str(p),route,*argv]
    if route=='array-ref-read-manifest':
        need(len(argv)==3,'KIT MANIFEST NEW_OUT required')
        manifest_schema(P(argv[1]),'bind-c-gcc14-byte-memory-project-v1')
        p=pinned(root/'c_array_ref_read.py','c_array_ref_read.py')
        return [sys.executable,'-B',str(p),*argv]
    if route=='pure-record-reverse-manifest':
        need(len(argv)==7,'pure-record-reverse-manifest KIT MANIFEST PACKAGE VERSION CHECKED_BASE DETACHED_NEW NEW_EXTERNAL_C_DIR required')
        manifest_schema(P(argv[1]),'bind-c-embedded-array-project-v1')
        for name in (argv[4],argv[5]):
            p=P(name)
            need(p.is_file()and not p.is_symlink(),'regular explicit checked base and detached new graph required')
        p=pinned(root/'reverse_pure_record_manifest.py','reverse_pure_record_manifest.py')
        return [sys.executable,'-B',str(p),*argv]
    if route=='mixed-record-manifest':
        need(len(argv)==5,'mixed-record-manifest KIT MANIFEST PACKAGE VERSION NEW_OUT required')
        manifest_schema(P(argv[1]),'bind-c-embedded-array-project-v1')
        p=pinned(root/'c_mixed_record.py','c_mixed_record.py')
        return [sys.executable,'-B',str(p),*argv]
    if route=='mixed-record-reverse-manifest':
        need(len(argv)==7,'mixed-record-reverse-manifest KIT MANIFEST PACKAGE VERSION CHECKED_BASE DETACHED_NEW NEW_EXTERNAL_C_DIR required')
        manifest_schema(P(argv[1]),'bind-c-embedded-array-project-v1')
        for name in (argv[4],argv[5]):
            p=P(name)
            need(p.is_file()and not p.is_symlink(),'regular explicit checked base and detached new graph required')
        p=pinned(root/'reverse_mixed_record.py','reverse_mixed_record.py')
        return [sys.executable,'-B',str(p),*argv]
    if route=='ilp32-value-research':
        need(len(argv)==7,'ilp32-value-research KIT PUBLIC_V180_RESEARCH SOURCE ENTRY GNU89 ILP32_ABI NEW_EXTERNAL_OUT required')
        need((argv[4],argv[5])==('gnu89','ilp32-signed-char'),'explicit research GNU89/ILP32 only; no automatic ABI or dialect')
        r=P(argv[1]);s=P(argv[2])
        need(r.is_dir()and not r.is_symlink(),'explicit regular research source directory required')
        need(s.is_file()and not s.is_symlink()and s.stat().st_size<=16*1024,'explicit regular bounded pure C source required')
        p=pinned(r.resolve()/'ilp32_value_research.py','ilp32_value_research.py')
        return [sys.executable,'-B',str(p),*argv]
    need(route=='pure-record-manifest'and len(argv)==5,'pure-record-manifest KIT MANIFEST PACKAGE VERSION NEW_OUT required')
    manifest_schema(P(argv[1]),'bind-c-embedded-array-project-v1')
    # Only the precise code hash is admissible. Private test path is not a CLI option.
    p=pinned(pure_test_path or root/'c_pure_record.py','c_pure_record.py')
    return [sys.executable,'-B',str(p),*argv]
def operation(root,route,argv,*,pure_test_path=None):
    q=subprocess.run(command(root,route,argv,pure_test_path=pure_test_path),env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    return q.returncode
if __name__=='__main__':
    try:
        need(len(sys.argv)>1,'explicit route required: hosted | byte-region-manifest | array-ref-read-manifest | pure-record-manifest | pure-record-reverse-manifest | mixed-record-manifest | mixed-record-reverse-manifest | ilp32-value-research')
        sys.exit(operation(HOST,sys.argv[1],sys.argv[2:]))
    except (ValueError,OSError,KeyError,TypeError)as e:
        print(json.dumps({'ok':False,'error':str(e),'published':False,'scope':'explicit unified C research routes only'},sort_keys=True));sys.exit(1)
