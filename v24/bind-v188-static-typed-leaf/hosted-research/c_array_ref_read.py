"""Research candidate: actual GCC direct byte stack-array read via existing checked add/read."""
import pathlib,sys,hashlib,types,os,stat,json,subprocess
P=pathlib.Path
def need(x,m):
    if not x:raise ValueError(m)
def pin(p,h):
    need(p.is_file()and not p.is_symlink()and hashlib.sha256(p.read_bytes()).hexdigest()==h,'exact original adapter pin differs: '+p.name)
def edit(s,a,b):
    need(s.count(a)==1,'exact original code anchor differs');return s.replace(a,b)
def load(kit):
    comp=kit/'bind-c-gcc14-byte-memory'
    pins={'memory_ssa.py':'cc5ad4ce3ef468c3ead8a9000068bbba691df224f3288f4abd954aa462afe0a6','memory_ingest.py':'4e93f3245bb86d38ed473da01af1f2ec56379f9dcba525ea38a9d85dd2716a0e','scalar_base.py':'460d67a93376cbcfacd0dc98b4967c03f5516be67daa17c1ccc25ad044634200','scalar-dependency/ssa_bridge.py':'95a40d43e8f5c52e60b3ed1d807ebb28132ad43dc5744d5478da90057f3da053','scalar-dependency/derive_c.py':'188aae338de2b7265bf484c49e1468472b2eda069882a9c1facfef8d931441ef'}
    for n,h in pins.items():pin(comp/n,h)
    need('memory_ssa'not in sys.modules and 'scalar_base'not in sys.modules,'fresh isolated research module required')
    f=comp/'memory_ssa.py';s=f.read_text()
    s=edit(s,"x[1]in('mem_ref','pointer_plus_expr')","x[1]in('mem_ref','pointer_plus_expr','array_ref')")
    a="""  if op=='mem_ref':
   need(t==(8,False) and y=='NULL'and re.fullmatch(MEM_TOKEN,x),'actual byte load required');loads+=1;return mcall('read',memory=ref(MEM_SLOT),pointer=f.ptr_operand(x))"""
    b="""  if op=='array_ref':
   need(is_entry and t==(8,False) and y=='NULL' and not x.startswith('*'),'actual root stack byte array read only')
   arr,index=f.array_index(x)
   need(1<=f.arrays[arr]<=MAX_REGION,'actual bounded byte array extent')
   if re.fullmatch(r'-?[0-9]+',index):need(0<=int(index)<f.arrays[arr],'literal stack byte read outside actual extent')
   else:need(f.scalar_type(index)==(64,False),'actual unsigned64 direct array read index required')
   loads+=1;return mcall('read',memory=ref(MEM_SLOT),pointer=f.ptr_operand(x))
"""+a
    s=edit(s,a,b)
    sys.path.insert(0,str(comp))
    m=types.ModuleType('memory_ssa');m.__file__=str(f);sys.modules[m.__name__]=m;exec(compile(s,str(f),'exec'),m.__dict__)
    need(P(sys.modules['scalar_base'].__file__).resolve()==(comp/'scalar_base.py').resolve(),'actual scalar dependency differs')
    p=comp/'memory_ingest.py';i=types.ModuleType('arrayref_ingest');i.__file__=str(p);exec(compile(p.read_bytes(),str(p),'exec'),i.__dict__)
    return m,i
def output(manifest,kit,out):
    need(manifest.is_file()and not manifest.is_symlink(),'ordinary explicit manifest required')
    need(not out.exists()and not out.is_symlink()and '..'not in out.parts and out.parent.is_dir(),'new external output required')
    out=out.absolute()
    for q in out.parents:
        st=q.lstat();need(stat.S_ISDIR(st.st_mode)and st.st_uid in (0,os.geteuid())and (not st.st_mode&0o022 or st.st_mode&stat.S_ISVTX),'unsafe output parent')
    out=out.resolve()
    need(all(out!=q and q not in out.parents for q in (manifest.parent.resolve(),kit.resolve())),'output inside source or original kit forbidden')
    return out
if __name__=='__main__':
    try:
        need(len(sys.argv)==4,'usage: EXACT_KIT MANIFEST NEW_EXTERNAL_OUT')
        k,p,o=map(P,sys.argv[1:]);o=output(p,k,o)
        m,i=load(k.resolve());r=i.ingest(p,o,k/'bind-v37-flow-fix/bind-core-flow-fix');print(json.dumps({**r,'research_candidate':'root-byte-array-ref-read','formal_standard_registered':False},sort_keys=True))
    except (ValueError,OSError,KeyError,TypeError,subprocess.TimeoutExpired)as e:
        print(json.dumps({'ok':False,'error':str(e),'published':False,'scope':'root byte-array read research only'},sort_keys=True));sys.exit(1)
