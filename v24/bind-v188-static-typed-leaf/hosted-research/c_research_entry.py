"""Explicit common front door: readonly hosted research or already-registered byte-region manifest."""
import pathlib,sys,hashlib,types,subprocess,os,json
P=pathlib.Path;HOST=P(__file__).resolve().parent
def need(v,m):
    if not v:raise ValueError(m)
def pin(p,h):
    need(p.is_file()and not p.is_symlink()and hashlib.sha256(p.read_bytes()).hexdigest()==h,'exact source/tool pin differs: '+p.name)
def fixed_command(route,root,kit,source,out,entry=None,limit=None):
    if route=='hosted':
        need(entry is not None and type(limit)is int and 1<=limit<=64,'hosted requires explicit private span entry and capacity')
        p=root/'hosted_c_static_dag.py';pin(p,'366bc3c67316a6c3d8c2d2cc2bb4225dfbe3731f2cea0b0033c279e4a1baa6a9')
        return [sys.executable,'-B',str(p),str(kit),str(source),entry,str(limit),str(out)]
    need(route=='byte-region-manifest'and entry is None and limit is None,'explicit byte-region manifest scope required; manifest owns exact source closure and scalar entry')
    cli=kit/'bind-public-cli-release-v186-next/bind';pin(cli,'8c11a275dcf11eaaeb93aabf6e61d23d53a8b77d8c2f37dc2ba6d1220d4ad01f')
    return [str(cli),'translate-language','--from','c','--to','bind','--standard','bind-0.1','--profile','c-gcc14-byte-memory','--source-dialect','gnu11','--source-abi','lp64-signed-char','--source',str(source),'--output',str(out)]
def operation(route,root,kit,source,out,entry=None,limit=None):
    kit=kit.resolve();source=source.absolute()
    need(source.is_file()and not source.is_symlink(),'ordinary source/manifest required')
    guard=root/'hosted_leaf.py';pin(guard,'bdf84f709cfb7ae911e5a37ebb858ea60ce48335c057fb8f284514abdc39b726')
    m=types.ModuleType('original_output_boundary');m.__file__=str(guard);exec(compile(guard.read_bytes(),str(guard),'exec'),m.__dict__)
    out=m.safe_output(source,kit,out)
    if route=='byte-region-manifest':
        origin=P(str(out)+'.origin.json');need(not os.path.lexists(origin),'new origin output required')
    q=subprocess.run(fixed_command(route,root,kit,source,out,entry,limit),env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    return q.returncode
if __name__=='__main__':
    try:
        route=sys.argv[1]
        if route=='hosted'and len(sys.argv)==7:rc=operation(route,HOST,P(sys.argv[2]),P(sys.argv[3]),P(sys.argv[6]),sys.argv[4],int(sys.argv[5]))
        elif route=='byte-region-manifest'and len(sys.argv)==5:rc=operation(route,HOST,P(sys.argv[2]),P(sys.argv[3]),P(sys.argv[4]))
        else:raise ValueError('usage: hosted KIT SOURCE ENTRY LIMIT OUT | byte-region-manifest KIT MANIFEST OUT')
        sys.exit(rc)
    except (ValueError,OSError,KeyError,TypeError,IndexError)as e:
        print(json.dumps({'ok':False,'error':str(e),'published':False,'scope':'explicit common route only'},sort_keys=True));sys.exit(1)
