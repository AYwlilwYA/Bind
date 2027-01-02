"""Single research C11 entry: one deterministic actual-CFG scope; no fallback."""
import pathlib,sys,hashlib,types,json,subprocess
P=pathlib.Path;HOST=pathlib.Path(__file__).resolve().parent
def need(v,m):
    if not v:raise ValueError(m)
def exact_module(path,sha,name):
    b=path.read_bytes();need(hashlib.sha256(b).hexdigest()==sha,'exact candidate source pin differs: '+path.name)
    m=types.ModuleType(name);m.__file__=str(path);exec(compile(b,str(path),'exec'),m.__dict__);return m
def route(M,f):
    a=M.analyze(f);B=f.blocks;deg={k:len(v)for k,v in a['pred'].items()};q=[k for k,v in deg.items()if v==0];n=0
    while q:
        k=q.pop();n+=1
        for x in a['succ'][k]:
            deg[x]-=1
            if not deg[x]:q.append(x)
    if n==len(B):return 'dag-fixed-offset'
    if any(z[0]=='assign'and z[1]in('lshift_expr','rshift_expr')for rows in B.values()for z in rows):return 'loop-literal-unsigned-shift'
    return 'loop-original-bounded-byte-scan'
def load(R=HOST,offset_source=None):
    R=R.resolve()
    old=exact_module(R/'hosted_leaf.py','bdf84f709cfb7ae911e5a37ebb858ea60ce48335c057fb8f284514abdc39b726','original_hosted')
    literal=exact_module(R/'constant-shift/hosted_literal_shift.py','decba765d20d6335fc7f7ce5f8b328307bd7ce1460f306b406ebf156343dc7e6','literal_hosted').load()
    offset=exact_module(offset_source or R/'guarded-offset/guarded_offset.py','e9efdd80bd9ef0b279cae594a90cd5c1430697c0e783c8ebd0ad2d6e7977c064','guarded_offset_hosted')
    # Exactly one proof is selected from actual typed compiler CFG. No exception fallback.
    scopes={'loop-original-bounded-byte-scan':old.prove_span,'loop-literal-unsigned-shift':literal.prove_span,'dag-fixed-offset':offset.proof}
    def dispatch(M,f):
        chosen=route(M,f);p=scopes[chosen](M,f)
        return {**p,'actual_scope_route':chosen}
    old.prove_span=dispatch
    return old
if __name__=='__main__':
    try:
        need(len(sys.argv)==6,'usage: KIT SOURCE ENTRY LIMIT NEW_OUT')
        load().run(P(sys.argv[1]),P(sys.argv[2]),sys.argv[3],int(sys.argv[4]),P(sys.argv[5]))
    except (ValueError,OSError,KeyError,TypeError,subprocess.TimeoutExpired)as e:
        print(json.dumps({'ok':False,'error':str(e),'published':False,'scope':'unified narrow C11 research only'},sort_keys=True));sys.exit(1)
