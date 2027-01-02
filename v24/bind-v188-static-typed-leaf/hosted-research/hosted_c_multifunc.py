"""One/two static functions: actual u64 pure scalar leaf call from guarded readonly DAG."""
import pathlib,sys,hashlib,types,json,inspect,subprocess
P=pathlib.Path;HOST=P(__file__).resolve().parent;U=(64,False)
def need(v,m):
    if not v:raise ValueError(m)
def pin_module(p,h,n):
    b=p.read_bytes();need(hashlib.sha256(b).hexdigest()==h,'exact research pin differs: '+p.name)
    m=types.ModuleType(n);m.__file__=str(p);exec(compile(b,str(p),'exec'),m.__dict__);return m
def edit(s,a,b):
    need(s.count(a)==1,'exact source anchor differs');return s.replace(a,b)
def dags(M,f):
    a=M.analyze(f);d={k:len(x)for k,x in a['pred'].items()};q=[k for k,v in d.items()if not v];n=0
    while q:
        k=q.pop();n+=1
        for z in a['succ'][k]:
            d[z]-=1
            if not d[z]:q.append(z)
    need(n==len(f.blocks),'pure helper requires actual DAG')
def scalar_leaf(M,h):
    need(h.link=='static' and len(h.params)==1 and h.params[0][1]==U and h.returns==U,'exact private u64->u64 helper required')
    need(not h.arrays and not h.access and all(t==U for t in h.declared.values()),'helper must remain wholly typed u64 scalar')
    dags(M,h)
    for rows in h.blocks.values():
        for z in rows:
            need(z[0] in ('assign','phi','branch','goto','return'),'no helper call, lifetime, or mutation')
            if z[0]=='assign':need(z[1] in ('ssa_name','integer_cst','var_decl','parm_decl','plus_expr','minus_expr','mult_expr','bit_and_expr','bit_ior_expr','bit_xor_expr'),'helper only total unsigned scalar operations')
    return {'helper_symbol':h.name,'actual_type':'u64->u64','actual_dag':True,'no_calls_memory_effects':True}
def load(R=HOST,common_source=None,offset_source=None):
    common=pin_module(common_source or R/'hosted_c_research.py','0e39be0fb90eac26fa6d4d2c3e23d8acde12b9f8011b3772701f8e0c72b3d778','common_hosted')
    m=common.load(R,offset_source)
    o=pin_module(offset_source or R/'guarded-offset/guarded_offset.py','e9efdd80bd9ef0b279cae594a90cd5c1430697c0e783c8ebd0ad2d6e7977c064','offset_scope')
    S=inspect.getsource(o.proof)
    S=edit(S,"need(x[0]not in('call','store','clobber'),'no foreign call/mutation/lifetime')","need(x[0]not in('store','clobber'),'no mutation/lifetime; actual preverified call only')")
    exec(compile(S,'actual-preverified-call-offset-proof','exec'),o.__dict__)
    def qualify(M,fs,entry):
        need(len(fs)in(1,2)and len({f.name for f in fs})==len(fs) and all(f.link=='static'for f in fs),'one or two actual private functions')
        f=next((f for f in fs if f.name==entry),None);need(f is not None,'selected static root absent')
        if len(fs)==1:
            p=m.prove_span(M,f);g,meta=M.lower(f,fs,{},False);need(meta['actual_byte_stores']==0 and not meta['actual_calls'],'readonly private compiled graph only')
            return f,p,{f.defid:g}
        h=next(x for x in fs if x is not f);hp=scalar_leaf(M,h)
        need(common.route(M,f)=='dag-fixed-offset','two-function root must be actual DAG')
        M.analyze(f)
        calls=[x for rows in f.blocks.values()for x in rows if x[0]=='call']
        need(len(calls)==1,'exact one direct private scalar call')
        _,target,d,args=calls[0]
        need(target==h.name and len(args)==1 and f.scalar_type(args[0])==U and f.scalar_type(d)==U,'exact actual one helper u64 argument/result; no external/recursive/pointer call')
        p=o.proof(M,f);g,meta=M.lower(f,fs,{},False);hg,hm=M.lower(h,fs,{},False)
        need(meta['actual_byte_stores']==0 and len(meta['actual_calls'])==1 and meta['actual_calls'][0]['symbol']==h.name and not hm['actual_calls'] and hm['actual_byte_stores']==hm['actual_byte_loads']==hm['actual_pointer_additions']==0,'actual lower call/effect graph closure')
        return f,{**p,'actual_scope_route':'dag-fixed-offset-one-pure-u64-helper','helper':hp,'actual_caller':f.name,'actual_call':meta['actual_calls'][0]},{f.defid:g,h.defid:hg}
    Q=inspect.getsource(m.source_gate)
    Q=edit(Q,r"    need(len(re.findall(r'\bstatic\b',clean))==1,'only one static function; no static local/global storage')","    global expected_private_count\n    expected_private_count=len(re.findall(r'\\bstatic\\b',clean))\n    need(expected_private_count in (1,2),'one/two static declarations; compiler must prove exact private function set')")
    S=inspect.getsource(m.run)
    # Exact original assembly/function closure, widened only from one to at most two private symbols.
    S=edit(S,r"        need(re.findall(r'(?m)^\s*\.type\s+([A-Za-z_]\w*),\s*@function',aa)==[entry],'exact single static compiler symbol')",r"        syms=re.findall(r'(?m)^\s*\.type\s+([A-Za-z_]\w*),\s*@function',aa);need(len(syms)==expected_private_count and len(set(syms))==len(syms) and entry in syms,'exact one/two compiler symbols')")
    S=edit(S,"        lk=old.parse_linkage(A);need(set(lk)=={entry}and lk[entry][0]=='static','one actual private static declaration required')","        lk=old.parse_linkage(A);need(set(lk)==set(syms)and all(v[0]=='static'for v in lk.values()),'exact actual private static declarations')")
    S=edit(S,"        fs=M.parse_ssa('HostedResearch','source',S,lk,tp);need(len(fs)==1,'one actual function required');f=fs[0]\n        proof=prove_span(M,f);g,meta=M.lower(f,fs,{},False);need(meta['actual_byte_stores']==0 and not meta['actual_calls'],'readonly private compiled graph only')","        fs=M.parse_ssa('HostedResearch','source',S,lk,tp);f,proof,defs=qualify(M,fs,entry)")
    S=edit(S,"'defs':{f.defid:g,'value_span_research':fixture}","'defs':{**defs,'value_span_research':fixture}")
    S=edit(S,"research hosted C11 one static bounded scan; not registered; value span is Bind-only, not C ABI","research hosted C11 one or two strictly proven private functions; not registered; value span is Bind-only, not C ABI")
    m.__dict__['qualify']=qualify;exec(compile(Q,'strict-multi-source-gate','exec'),m.__dict__);exec(compile(S,'strict-multi-root-run','exec'),m.__dict__);m.run_text=S
    return m
if __name__=='__main__':
    try:
        need(len(sys.argv)==6,'usage: KIT SOURCE ENTRY LIMIT NEW_OUT')
        load().run(P(sys.argv[1]),P(sys.argv[2]),sys.argv[3],int(sys.argv[4]),P(sys.argv[5]))
    except (ValueError,OSError,KeyError,TypeError,subprocess.TimeoutExpired)as e:
        print(json.dumps({'ok':False,'error':str(e),'published':False,'scope':'research two private functions only'},sort_keys=True));sys.exit(1)
