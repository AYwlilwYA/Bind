"""Research-only in-memory candidate for pinned original memory_ssa lower.
No production importer, no arbitrary compiler dump authority, no bool at ABI,
no new primitive. Caller must establish actual fresh compiler evidence.
"""
import sys,re,types,hashlib,pathlib,json
P=pathlib.Path
def need(x,m):
    if not x: raise ValueError(m)
def load_candidate(root):
    source=root/'bind-c-gcc14-byte-memory'/'memory_ssa.py'
    raw=source.read_bytes()
    need(hashlib.sha256(raw).hexdigest()=='cc5ad4ce3ef468c3ead8a9000068bbba691df224f3288f4abd954aa462afe0a6','old exact source mismatch')
    sys.path.insert(0,str(source.parent))
    import memory_ssa as Old
    t=raw.decode()
    def edit(old,new):
        nonlocal t
        need(t.count(old)==1,'exact original source anchor differs')
        t=t.replace(old,new)
    edit("isptr=lambda t:t in (RW,RO);", "CB='_gcc_local_bool';TYPES['_Bool']=CB;TYPEPAT='(?:'+'|'.join(sorted(map(re.escape,TYPES),key=len,reverse=True))+')'\nisptr=lambda t:t in (RW,RO);")
    edit('else S.typ(t)\ndef lit(t,x):return S.lit(t,x)','else BOOL if t==CB else S.typ(t)\ndef lit(t,x):\n if t==CB:need(type(x)is int and x in (0,1),\'exact GCC _Bool literal domain\');return v(bool(x))\n return S.lit(t,x)')
    edit("need(isscalar(t),'integer literal for noninteger type')","need(isscalar(t)or t==CB,'integer literal for noninteger type')")
    edit("need(not isptr(ret),'pointer return/lifetime escape unsupported')","need(not isptr(ret)and ret!=CB,'pointer return/lifetime escape or GCC _Bool ABI unsupported')")
    edit("q and TYPES[q.group(1)]!=VOID,'actual scalar/byte pointer named parameter '","q and TYPES[q.group(1)]not in(VOID,CB),'actual scalar/byte pointer named parameter '")
    edit("not l.strip().startswith('// predicted unlikely by early return (on trees) predictor.')","l.strip() not in ('// predicted unlikely by early return (on trees) predictor.','// predicted unlikely by continue predictor.')")
    edit('t=f.typeof(d)\n  if op==\'mem_ref\':', '''t=f.typeof(d)
  if t==CB:
   if op in CMP:
    xt=f.scalar_type(x)or f.scalar_type(y);need(isscalar(xt)and y!='NULL','GCC _Bool comparison requires exact typed integer inputs');return S.cmp(CMP[op],f.value(x,xt),f.value(y,xt))
   if op in ('bit_and_expr','bit_ior_expr','bit_xor_expr'):
    need(f.scalar_type(x)==CB and f.scalar_type(y)==CB,'GCC local Bool logical operands required')
    xx,yy=f.value(x,CB),f.value(y,CB)
    return prim('and' if op=='bit_and_expr' else 'or' if op=='bit_ior_expr' else 'ne',xx,yy)
   if op in('ssa_name','integer_cst'):
    need(y=='NULL','GCC Bool direct assignment has no third operand');return f.value(x,CB)
   raise Refuse('unsupported GCC local _Bool assignment '+op)
  if op=='mem_ref':''')
    edit("return cast(f.value(x,xt),type_of(t),'wrap')","need(xt!=CB,'GCC _Bool-to-integer cast unsupported');return cast(f.value(x,xt),type_of(t),'wrap')")
    edit("t=f.scalar_type(x)or f.scalar_type(y);need(isscalar(t),'pointer comparisons not admitted');return S.cmp(CMP[op],f.value(x,t),f.value(y,t))", """t=f.scalar_type(x)or f.scalar_type(y)
  if t==CB:
   need(op in ('eq_expr','ne_expr'),'GCC local Bool only eq/ne condition')
   return prim('eq' if op=='eq_expr' else 'ne',f.value(x,CB),f.value(y,CB))
  need(isscalar(t),'pointer comparisons not admitted');return S.cmp(CMP[op],f.value(x,t),f.value(y,t))""")
    m=types.ModuleType('_bind_candidate_local_bool');m.__file__=str(source);sys.modules[m.__name__]=m;exec(compile(t,str(source)+':candidate-local-bool','exec'),m.__dict__)
    return Old,m
def trusted_fixture_inputs(ast,ssa):
    # Exact own-source compiler replay pins, not a generic raw-loader authority.
    need(hashlib.sha256(ast.read_bytes()).hexdigest()=='9fde39fabbd06283e7a3e63c5509bbe6856b1a345911911523e10619daa95e6e','unproved research AST')
    need(hashlib.sha256(ssa.read_bytes()).hexdigest()=='89fe40b45a6db923f9c9418b8e574e4865c57ace968ad637f7939158b2a986a5','unproved research SSA')
def section(raw,name):return next(x for x in re.split(r'(?m)(?=^;; Function )',raw) if re.match(r';; Function '+re.escape(name)+r'\s*\(',x))
def aliases(raw,ss,M):
    """Canonical raw integer aliases, only exact width/sign and qualified byte pointer.
    No arbitrary pointer or alias by spelling alone."""
    nodes={int(m.group(1)):(m.group(2),m.group(3))for m in re.finditer(r'(?m)^@(\d+)\s+(\w+)\s+([^\n]*(?:\n[ \t]+[^\n]*)*)',raw)}
    def val(n,k):
        m=re.search(r'\b'+re.escape(k)+r'\s*:\s*(\S+)',n[1]);return m.group(1)if m else None
    def edge(n,k):return int(val(n,k)[1:])
    def ident(n):
        m=re.search(r'\bstrg:\s+(.*?)\s+lngt:',n[1]);return m.group(1)if m else None
    def width(n):
        if n[0]!='integer_type':return None
        width=val(n,'prec');sign=val(n,'sign')
        if not width or sign not in ('signed','unsigned'):return None
        return (int(width),sign=='signed')
    proven={}
    for i,n in nodes.items():
        if n[0]!='type_decl' or not val(n,'name') or not val(n,'type'):continue
        alias=ident(nodes[edge(n,'name')])
        if not alias or not re.fullmatch(r'[A-Za-z_]\w*',alias) or not re.search(r'\b'+alias+r'\b',ss):continue
        z=nodes[edge(n,'type')];w=width(z)
        if w not in ((8,False),(8,True),(16,False),(16,True),(32,False),(32,True),(64,False),(64,True)):continue
        need(val(z,'sign')in('signed','unsigned') and not val(z,'qual'),'unqualified integer sign evidence')
        if val(z,'unql'):need(width(nodes[edge(z,'unql')])==w,'canonical width conflict')
        need(alias not in proven or proven[alias]==w,'ambiguous compiler typedef '+str((alias,proven.get(alias),w)))
        proven[alias]=w
    added={}
    for alias,w in proven.items():
        if alias in M.TYPES:need(M.TYPES[alias]==w,'existing alias conflict')
        else:added[alias]=w
        # Check actual AST const qualified pointer (not arbitrary pointer width or write).
        for i,n in nodes.items():
            if n[0]!='pointer_type' or not val(n,'ptd') or val(n,'algn')!='64' or val(nodes[edge(n,'size')],'int')!='64':continue
            z=nodes[edge(n,'ptd')]
            if width(z)!= (8,False) or val(z,'qual')!='c' or not val(z,'name'):continue
            td=nodes[edge(z,'name')]
            if td[0]!='type_decl' or ident(nodes[edge(td,'name')])!=alias:continue
            need(w==(8,False) and val(z,'unql') and width(nodes[edge(z,'unql')])==w,'const byte canonical proof')
            added['const '+alias+' *']=M.RO
    return added
def install_aliases(M,added):
    M.TYPES.update(added);M.TYPEPAT='(?:'+'|'.join(sorted(map(re.escape,M.TYPES),key=len,reverse=True))+')'
def main(root,ast,ssa,name,limit,out):
    need(type(limit)is int and 1<=limit<=64,'explicit private fixture bound 1..64')
    need(not out.exists() and not out.is_symlink() and out.parent.is_dir() and root.resolve() not in out.resolve().parents,'new external research output required')
    trusted_fixture_inputs(ast,ssa)
    old,new=load_candidate(root);raw=section(ast.read_text(),name);ss=section(ssa.read_text(),name)
    lk=old.parse_linkage(raw);need(lk[name][0]=='static','research internal static leaf only')
    tp=old.official_type_proofs(raw);added=aliases(raw,ss,new)
    install_aliases(old,added);install_aliases(new,added)
    try:old.parse_ssa('LocalCandidate','source',ss,lk,tp);old_error='admitted'
    except old.Refuse as e:old_error=str(e)
    fs=new.parse_ssa('LocalCandidate','source',ss,lk,tp);need(len(fs)==1,'exact selected function')
    f=fs[0];g,meta=new.lower(f,fs,{},False);need(meta['actual_byte_stores']==0 and not meta['actual_calls'],'research readonly leaf only')
    try:new.build('LocalCandidate',[('source',raw,ss)],name);raise RuntimeError('static root guard failed')
    except new.Refuse as e:root_error=str(e)
    # All admitted operations come from original GIMPLE lowering; fixture only packages value span.
    need(len(f.params)==2 and f.params[0][1]==new.RO and f.params[1][1]==(64,False),'fixture expects readonly byte span and length')
    r,v,Pm=new.ref,new.v,new.prim
    ret=new.type_of(f.returns);need(new.isscalar(f.returns),'scalar return required')
    call={'op':'call','target':{'package':f.pkg,'version':'1','def':f.defid},'args':[
      {'port':new.MEM_PORT,'value':new.lst(new.record(alive=v(True),bytes=r('bytes'),init=r('initialized')))},
      {'port':f.port(f.params[0][0]),'value':new.pairptr(v(0),v(0))},
      {'port':f.port(f.params[1][0]),'value':new.cast(Pm('len',r('bytes')),new.U64,'checked')}]}
    # Explicit caller fixture bound; no function-name-specific length semantics.
    # Independent source-domain evidence remains a separate prerequisite of the caller.
    fix=new.fn({'bytes':{'list':new.U8},'initialized':{'list':new.BOOL}},ret,[
      new.iff(Pm('or',Pm('gt',Pm('len',r('bytes')),v(limit)),Pm('ne',Pm('len',r('bytes')),Pm('len',r('initialized')))),
      [new.bind('bounds',new.mcall('bounds_failure')),new.end(new.lit(f.returns,0))]),
      new.bind('result',call),new.end(new.get(r('result'),'value'))])
    bundle={'schema':'bind-bundle-v1','entry':{'package':f.pkg,'version':'1','def':'private_fixture'},'packages':[{'id':f.pkg,'version':'1','exports':['private_fixture'],'defs':{f.defid:g,'private_fixture':fix}},new.make_helpers()]}
    with out.open('xb') as fd:fd.write(new.can(bundle))
    print(json.dumps({'scope':'private readonly static leaf research; fixture not original ABI; no formal hosted C11 admission','selected':name,'actual_ast_sha256':hashlib.sha256(ast.read_bytes()).hexdigest(),'actual_ssa_sha256':hashlib.sha256(ssa.read_bytes()).hexdigest(),'aliases':added,'comparison_old_parser':old_error,'static_root_refusal':root_error,'actual_cfg':meta['cfg_blocks'],'actual_phi':meta['actual_phi_nodes'],'actual_byte_loads':meta['actual_byte_loads'],'actual_byte_stores':meta['actual_byte_stores'],'actual_calls':meta['actual_calls'],'local_bool_count':sum(t==new.CB for t in f.declared.values()),'source_sha256':new.sha(new.can(bundle))},sort_keys=True))
if __name__=='__main__':
    main(P(sys.argv[1]),P(sys.argv[2]),P(sys.argv[3]),sys.argv[4],int(sys.argv[5]),P(sys.argv[6]))
