"""Independent finite semantic positions benchmark. No source acquisition,
Store, Pin, compiler admission, mutation or cross-project cache.

Pass actual original source modules loaded by the original tool and an
independently authenticated existing complete canonical definition mapping.
The candidate semantic_nodes file must be an exact patched independent copy.
"""
import copy,hashlib,importlib.util,sys,types,time,statistics
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
def candidate_bundle(original_bundle,candidate_semantic):
    p=Path(candidate_semantic).resolve();b=p.read_bytes()
    assert H(b)=='5acad51e0cb17d514fb2bf42adfaf3a9157f713191a58bfed4ba9b2dce561383'
    name='_independent_child_semantic';assert name not in sys.modules
    spec=importlib.util.spec_from_file_location(name,p);sem=importlib.util.module_from_spec(spec)
    sys.modules[name]=sem;spec.loader.exec_module(sem)
    src=Path(original_bundle.__file__).read_bytes()
    assert H(src)=='64d4dac83c8a11438666f7174a74e1655f1946e088c3319b3ccf0e2e06dde9f9'
    old=b'from standard_semantic_nodes import semantic_nodes'
    assert src.count(old)==1
    raw=src.replace(old,('from '+name+' import semantic_nodes').encode())
    bundle=types.ModuleType('_independent_child_bundle')
    exec(compile(raw,'<independent-bundle-copy>','exec'),bundle.__dict__)
    return bundle
def benchmark(old,new,defs,canonical,pairs=11):
    assert sys.dont_write_bytecode and not sys.flags.optimize
    assert type(pairs)is int and 1<=pairs<=31
    identity=H(canonical(defs))
    def outcome(m,d):
        try:return ('ok',m.locations(d))
        except Exception as e:return ('error',type(e).__name__,getattr(e,'code',None),str(e))
    a=outcome(old,defs);b=outcome(new,defs)
    assert a==b and a[0]=='ok'
    expected=a[1]
    # Whole actual ordered walker path, kind and original object identity.
    for f,fn in defs.items():
        a=list(old.walk(fn));b=list(new.walk(fn));assert len(a)==len(b)
        for (p,k,x),(p2,k2,y)in zip(a,b):assert p==p2 and k==k2 and x is y
    timing=[]
    for i in range(pairs):
        r={}
        for m in ((old,new)if i%2==0 else(new,old)):
            start=time.perf_counter_ns();z=m.locations(defs);dt=time.perf_counter_ns()-start
            assert z==expected and H(canonical(defs))==identity
            r['original_ns'if m is old else 'candidate_ns']=dt
        timing.append(r)
    controls=[]
    def mutate(kind):
        d=copy.deepcopy(defs);fn=next(x for x in d.values()if x['body'])
        if kind=='missing-params':del fn['params']
        elif kind=='unknown-op':fn['body'][0]['op']='invalid_semantic_test'
        elif kind=='extra-field':fn['body'][0]['unknown_field']=1
        elif kind=='wrong-body':fn['body']='wrong'
        elif kind=='bad-type':fn['params']['test_bad_type']={'bad':'unknown'}
        elif kind=='bad-type-param':fn['type_params']=[False]
        return d
    for k in ('missing-params','unknown-op','extra-field','wrong-body','bad-type','bad-type-param'):
        d=mutate(k);h=H(canonical(d));a=outcome(old,d);b=outcome(new,d)
        assert a==b and a[0]=='error'and H(canonical(d))==h
        controls.append(k)
    return {'definitions':len(defs),'locations':len(expected),'timing':timing,'negative_controls':controls,
        'paired_median_pct':statistics.median(100*(x['candidate_ns']/x['original_ns']-1)for x in timing),
        'candidate_faster_pairs':sum(x['candidate_ns']<x['original_ns']for x in timing)}
