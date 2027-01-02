"""Narrow acyclic private byte-span constant-offset research candidate."""
import pathlib,sys,hashlib,types,json,re,subprocess
P=pathlib.Path
def proof(M,f):
    need=lambda c,m:None if c else (_ for _ in ()).throw(ValueError(m))
    need(len(f.params)==2 and f.params[0][1]==M.RO and f.params[1][1]==(64,False)and M.isscalar(f.returns),'exact readonly span scalar boundary')
    need(not f.arrays and not f.access,'no stack arrays or implicit access authority')
    a=M.analyze(f);B=f.blocks;dom=a['dom'];pred=a['pred'];ptr,ln=(f.params[i][0]for i in(0,1))
    def base(n,p):return n.endswith('(D)')and f.paramof(n)==p
    # Entire CFG DAG; no implicit loop/cycle or effects.
    indeg={k:len(v)for k,v in pred.items()};todo=[k for k,v in indeg.items()if not v];seen=0
    while todo:
        k=todo.pop();seen+=1
        for n in a['succ'][k]:
            indeg[n]-=1
            if not indeg[n]:todo.append(n)
    need(seen==len(B),'fixed-offset profile requires actual acyclic CFG')
    guards=[];adds={};loads=[]
    for bb,rows in B.items():
        z=rows[-1]
        if z[0]=='branch' and z[1]in('gt_expr','le_expr') and base(z[2],ln) and re.fullmatch(r'[0-9]+',z[3]):
            yes=z[4] if z[1]=='gt_expr'else z[5]
            if pred[yes]=={bb}:guards.append((bb,yes,int(z[3])))
        for x in rows:
            need(x[0]not in('call','store','clobber'),'no foreign call/mutation/lifetime')
            if x[0]=='phi':need(not M.isptr(f.typeof(x[1])),'no pointer phi')
            if x[0]!='assign':continue
            _,op,d,y,z=x;t=f.typeof(d)
            if op=='pointer_plus_expr':
                need(t==M.RO and base(y,ptr) and re.fullmatch(r'[0-9]+',z) and 0<=int(z)<64,'only direct literal readonly forward byte offset')
                adds[d]=(bb,int(z));continue
            if op=='mem_ref':
                need(t==(8,False)and z=='NULL'and y.startswith('*'),'only true byte reads');loads.append((bb,y[1:]));continue
            need(not M.isptr(t),'no pointer alias, assignment or escape')
            if t==M.CB:continue
            if op in('ssa_name','integer_cst','var_decl','parm_decl'):continue
            if op=='nop_expr':
                yt=f.scalar_type(y);need(M.isscalar(t)and M.isscalar(yt)and not t[1]and not yt[1],'only unsigned casts');continue
            need(op in ('plus_expr','minus_expr','mult_expr','bit_and_expr','bit_ior_expr','bit_xor_expr')and M.isscalar(t)and not t[1],'unsupported or undefined arithmetic')
    need(loads,'explicit actual byte reads required')
    used=set();rows=[]
    for bb,p in loads:
        if base(p,ptr):off=0;addbb=bb
        else:
            need(p in adds,'unknown derived pointer read');addbb,off=adds[p];used.add(p)
            need(addbb in dom[bb],'pointer value must dominate read')
        hit=[(g,edge,n)for g,edge,n in guards if off<=n and edge in dom[addbb] and edge in dom[bb]]
        need(hit,'fixed read lacks actual dominating length>offset edge')
        g,edge,n=hit[0];rows.append({'offset':off,'read_block':bb,'pointer_block':addbb,'length_gt':n,'guard_block':g,'guard_edge':edge})
    need(used==set(adds),'pointer arithmetic must be consumed by actual byte reads')
    return {'acyclic':True,'readonly_loads':len(rows),'literal_offset_guards':rows,'no_pointer_escape_calls_stores':True}
def load(R):
    p=R/'hosted_leaf.py';b=p.read_bytes()
    if hashlib.sha256(b).hexdigest()!='bdf84f709cfb7ae911e5a37ebb858ea60ce48335c057fb8f284514abdc39b726':raise ValueError('original adapter pin differs')
    m=types.ModuleType('guarded_offset_candidate');m.__file__=str(p)
    exec(compile(b,str(p),'exec'),m.__dict__);m.prove_span=proof
    return m
if __name__=='__main__':
    try:
        if len(sys.argv)!=7:raise ValueError('usage: HOSTED_ROOT KIT SOURCE ENTRY LIMIT NEW_OUT')
        load(P(sys.argv[1]).resolve()).run(P(sys.argv[2]),P(sys.argv[3]),sys.argv[4],int(sys.argv[5]),P(sys.argv[6]))
    except (ValueError,OSError,KeyError,TypeError,subprocess.TimeoutExpired)as e:
        print(json.dumps({'ok':False,'error':str(e),'published':False},sort_keys=True));sys.exit(1)
