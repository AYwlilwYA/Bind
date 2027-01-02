"""Research extension: one/two old routes or a bounded private u64 helper call DAG."""
import pathlib,sys,hashlib,types,json,inspect,subprocess
P=pathlib.Path;HOST=P(__file__).resolve().parent;U=(64,False);MAX=8;MAX_CALLS=16
def need(v,m):
    if not v:raise ValueError(m)
def exact(p,h,n):
    b=p.read_bytes();need(hashlib.sha256(b).hexdigest()==h,'exact research source pin differs: '+p.name)
    m=types.ModuleType(n);m.__file__=str(p);exec(compile(b,str(p),'exec'),m.__dict__);return m
def edit(s,a,b):
    need(s.count(a)==1,'exact source anchor differs');return s.replace(a,b)
def load(R=HOST):
    R=R.resolve()
    prior=exact(R/'hosted_c_multifunc.py','f6ad675ddddbf52e1789b53a4fec12e93f101fe0fe115c7244d4e0faced8bad9','previous_multi')
    common=exact(R/'hosted_c_research.py','0e39be0fb90eac26fa6d4d2c3e23d8acde12b9f8011b3772701f8e0c72b3d778','common')
    orig=exact(R/'hosted_leaf.py','bdf84f709cfb7ae911e5a37ebb858ea60ce48335c057fb8f284514abdc39b726','original')
    off=exact(R/'guarded-offset/guarded_offset.py','e9efdd80bd9ef0b279cae594a90cd5c1430697c0e783c8ebd0ad2d6e7977c064','offset')
    m=prior.load(R);oldqualify=m.qualify
    S=inspect.getsource(off.proof)
    S=edit(S,"need(x[0]not in('call','store','clobber'),'no foreign call/mutation/lifetime')","need(x[0]not in('store','clobber'),'no mutation/lifetime; actual preverified DAG calls only')")
    exec(compile(S,'actual-preverified-DAG-offset-proof','exec'),off.__dict__)
    def qualify(M,fs,entry):
        if len(fs)<=2:return oldqualify(M,fs,entry)
        need(3<=len(fs)<=MAX and len({f.name for f in fs})==len(fs) and all(f.link=='static'for f in fs),'exact bounded private function set')
        by={f.name:f for f in fs};need(entry in by,'selected private root absent');root=by[entry]
        need(all(f.unit==root.unit for f in fs),'same unit private functions only')
        need(common.route(M,root)=='dag-fixed-offset','multi-helper root must be actual DAG')
        for f in fs:
            if f is root:continue
            need(len(f.params)==1 and f.params[0][1]==U and f.returns==U and all(t==U for t in f.declared.values()),'exact private u64->u64 scalar helpers only')
            need(not f.arrays and not f.access,'no helper arrays or implicit memory access')
            prior.dags(M,f)
            for rows in f.blocks.values():
                for z in rows:
                    need(z[0] in ('assign','phi','branch','goto','return','call'),'no helper memory mutation/lifetime')
                    if z[0]=='assign':need(z[1] in ('ssa_name','integer_cst','var_decl','parm_decl','plus_expr','minus_expr','mult_expr','bit_and_expr','bit_ior_expr','bit_xor_expr'),'helper only total unsigned scalar operations')
        edges={}
        for f in fs:
            M.analyze(f)
            calls=[z for rows in f.blocks.values()for z in rows if z[0]=='call'];es=[]
            for _,target,d,args in calls:
                need(target in by and target!=entry and len(args)==1 and d!='NULL' and f.scalar_type(args[0])==U and f.scalar_type(d)==U,'exact private helper u64 direct call/result, no foreign or root call')
                es.append(target)
            edges[f.name]=es
        need(edges[entry] and sum(map(len,edges.values()))<=MAX_CALLS,'at least one root call and bounded actual direct call sites')
        seen=set();active=set()
        def visit(n):
            need(n not in active,'recursive/cyclic actual private call graph')
            if n in seen:return
            active.add(n)
            for v in edges[n]:visit(v)
            active.remove(n);seen.add(n)
        visit(entry);need(seen==set(by),'every actual static function must be reachable from selected root')
        p=off.proof(M,root);defs={};metadata={}
        for f in fs:
            g,meta=M.lower(f,fs,{},False)
            actual=[c['symbol']for c in meta['actual_calls']]
            need(actual==edges[f.name] and all(c['one_shared_memory_state']and c['owner_unit']==root.unit for c in meta['actual_calls']),'exact actual lower call DAG closure')
            need(meta['actual_byte_stores']==0,'no stores')
            if f is not root:need(meta['actual_byte_loads']==meta['actual_pointer_additions']==0,'no helper memory reads or pointer arithmetic')
            need(f.defid not in defs,'duplicate stable definition');defs[f.defid]=g;metadata[f.name]={'def':f.defid,'actual_calls':meta['actual_calls']}
        return root,{**p,'actual_scope_route':'dag-fixed-offset-private-u64-call-dag','root':entry,'actual_call_graph':edges,'all_reachable_acyclic':True,'actual_functions':metadata,'bounded_private_max':MAX,'bounded_call_sites_max':MAX_CALLS},defs
    Q=inspect.getsource(orig.source_gate)
    Q=edit(Q,r"    need(len(re.findall(r'\bstatic\b',clean))==1,'only one static function; no static local/global storage')","    global expected_private_count\n    expected_private_count=len(re.findall(r'\\bstatic\\b',clean))\n    need(1<=expected_private_count<=8,'bounded static declarations; compiler must prove exact private function set')")
    S=edit(m.run_text,"research hosted C11 one or two strictly proven private functions; not registered; value span is Bind-only, not C ABI","research hosted C11 bounded private static call DAG; not registered; value span is Bind-only, not C ABI")
    m.__dict__['qualify']=qualify;exec(compile(Q,'bounded-private-source-gate','exec'),m.__dict__);exec(compile(S,'bounded-private-static-run','exec'),m.__dict__);m.run_text=S
    return m
if __name__=='__main__':
    try:
        need(len(sys.argv)==6,'usage: KIT SOURCE ENTRY LIMIT NEW_OUT')
        load().run(P(sys.argv[1]),P(sys.argv[2]),sys.argv[3],int(sys.argv[4]),P(sys.argv[5]))
    except (ValueError,OSError,KeyError,TypeError,subprocess.TimeoutExpired)as e:
        print(json.dumps({'ok':False,'error':str(e),'published':False,'scope':'research bounded private static call DAG only'},sort_keys=True));sys.exit(1)
