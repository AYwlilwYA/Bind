"""Narrow hosted C11 research import: one private bounded byte-scan leaf.
Fresh compiler evidence only, no public registration, ABI execution or host effects.
"""
import pathlib,sys,os,re,json,hashlib,subprocess,tempfile,stat,resource
P=pathlib.Path; SELF=P(__file__).resolve().parent
sys.path.insert(0,str(SELF.parent))
G=P('/usr/bin/x86_64-linux-gnu-gcc-14');CC=P('/usr/libexec/gcc/x86_64-linux-gnu/14/cc1')
H=lambda b:hashlib.sha256(b).hexdigest()
CAN=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
class Refusal(ValueError):pass
def need(x,m):
    if not x:raise Refusal(m)
def pinned(p,d):
    need(p.is_file()and not p.is_symlink()and H(p.read_bytes())==d,'exact pin differs: '+p.name)
def regular(p,maxsize):
    need(p.is_file()and not p.is_symlink()and p.stat().st_size<=maxsize,'bounded regular source required');return p.read_bytes()
def resources():
    resource.setrlimit(resource.RLIMIT_CPU,(8,8));resource.setrlimit(resource.RLIMIT_AS,(384*1024**2,384*1024**2));resource.setrlimit(resource.RLIMIT_FSIZE,(384*1024,384*1024))
def compiler(args,t,inp=None):
    env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C','HOME':str(t),'TMPDIR':str(t),'PYTHONDONTWRITEBYTECODE':'1'}
    r=subprocess.run([str(G),*map(str,args)],cwd=t,env=env,input=inp,capture_output=True,timeout=15,preexec_fn=resources)
    need(r.returncode==0 and not r.stderr,'actual hosted GCC refused: '+r.stderr.decode(errors='replace')[:500]);return r.stdout
def corecall(c,args):
    r=subprocess.run([str(c),*map(str,args)],capture_output=True,timeout=60,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    x=json.loads(r.stdout);need(r.returncode==0 and x.get('ok')is True,'actual checker rejected '+str(x.get('code')));return x
def source_gate(raw,kit):
    # No user macro definition/option/conditional, direct literal includes only.
    need(raw.isascii()and b'\0'not in raw and b'\\'not in raw and b'??'not in raw and b'%:'not in raw and b'##'not in raw,'alternate preprocessing or non-ASCII source outside research scope')
    pinned(kit/'bind-c-gcc14-byte-memory/memory_ingest.py','4e93f3245bb86d38ed473da01af1f2ec56379f9dcba525ea38a9d85dd2716a0e')
    import memory_ingest as I
    clean=I.lex_directives(raw.decode());headers=[]
    for l in clean.splitlines():
        if l.lstrip().startswith('#'):
            m=re.fullmatch(r'\s*#\s*include\s*<(stdint\.h|stddef\.h)>\s*',l);need(m,'unknown header or user preprocessing directive');headers.append(m.group(1))
        else:
            need('#' not in l and not re.search(r'\b(?:__\w*|_Pragma|asm|volatile|extern|register)\b',l),'forbidden compiler extension/extern/volatile source token')
    need(sorted(headers)==['stddef.h','stdint.h'],'exact two explicit hosted header imports')
    need(len(re.findall(r'\bstatic\b',clean))==1,'only one static function; no static local/global storage')
def safe_output(source,kit,out):
    need(not out.exists()and not out.is_symlink()and out.parent.is_dir(),'new output directory required')
    need('..'not in out.parts,'no output traversal')
    if not out.is_absolute():out=P.cwd()/out
    for q in out.parents:
        m=q.lstat();need(stat.S_ISDIR(m.st_mode)and m.st_uid in(0,os.geteuid())and(not m.st_mode&0o022 or m.st_mode&stat.S_ISVTX),'unsafe output ancestor')
    out=out.resolve()
    for protected in (source.parent.resolve(),kit.resolve()):
        need(out!=protected and protected not in out.parents,'output inside source/kit forbidden')
    return out
def prove_span(M,f):
    """Narrow general canonical induction scan; no hidden raw pointer/ABI or UB domain."""
    need(len(f.params)==2 and f.params[0][1]==M.RO and f.params[1][1]==(64,False)and M.isscalar(f.returns),'readonly byte span + explicit LP64 length + scalar return required')
    need(not f.arrays,'stack/object memory outside research scope')
    a=M.analyze(f);B=f.blocks;orig=a['orig'];D=a['defs'];dom=a['dom'];pred=a['pred']
    ptr,ln=f.params[0][0],f.params[1][0]
    def base(name,p):
        return name.endswith('(D)')and f.paramof(name)==p
    loads=[];adds={};induction=None
    for bb,rows in B.items():
        for x in rows:
            need(x[0]not in('call','store','clobber'),'external call or mutation outside readonly leaf')
            if x[0]=='phi':need(not M.isptr(f.typeof(x[1])),'pointer phi outside readonly scan')
            if x[0]!='assign':continue
            _,op,d,y,z=x;t=f.typeof(d)
            if op=='pointer_plus_expr':
                need(t==M.RO and base(y,ptr) and f.scalar_type(z)==(64,False),'direct readonly byte induction pointer only')
                adds[d]=(bb,z);continue
            if op=='mem_ref':
                need(y.startswith('*'),'direct byte load required');loads.append((bb,y[1:]));continue
            need(not M.isptr(t),'pointer assignment outside bounded scan')
            if t==M.CB:continue # exact local Bool operations checked by candidate lower
            if op in ('ssa_name','integer_cst','var_decl','parm_decl'):continue
            if op=='nop_expr':
                yt=f.scalar_type(y);need(M.isscalar(t)and M.isscalar(yt)and not t[1]and not yt[1],'only unsigned integer casts in this scan')
                continue
            need(op in('plus_expr','minus_expr','mult_expr','bit_and_expr','bit_ior_expr','bit_xor_expr') and M.isscalar(t)and not t[1],'arithmetic undefined-domain or unsupported operation outside bounded scan')
    need(adds and len(loads)==len(adds) and {p for _,p in loads}==set(adds),'exact pointer additions paired one-to-one with byte reads')
    for lbb,p in loads:
        bb,i=adds[p];need(bb in dom[lbb],'pointer value must dominate read')
        q=orig.get(i);need(q and q[0]=='phi'and len(q[2])==2,'actual canonical induction phi required')
        h=D[i][0];c=B[h][-1];need(c[0]=='branch'and c[1]=='lt_expr'and c[2]==i and base(c[3],ln),'actual strict index<length gate required')
        yes,no=c[4:6];need(pred[yes]=={h}and yes in dom[bb]and yes in dom[lbb],'read not dominated by exact true bound edge')
        zeros=[];increments=[]
        for prior,x in q[2]:
            zz=orig.get(x)
            if x=='0' or zz and zz[0]=='assign'and zz[1]=='integer_cst'and zz[3]=='0':zeros.append(prior)
            elif zz and zz[0]=='assign'and zz[1]=='plus_expr'and zz[3]==i and zz[4]=='1':
                need(yes in dom[D[x][0]] and D[x][0]in dom[prior]and h in dom[prior],'increment not dominated by true gate');increments.append(prior)
        need(len(zeros)==len(increments)==1 and h not in dom[zeros[0]],'zero origin and one unit increment required')
        row=(h,increments[0],i);need(induction is None or induction==row,'single induction loop only');induction=row
    h,back,i=induction
    # All remaining CFG edges must form a DAG: no other loop/cycles.
    edges={k:set(v)for k,v in a['succ'].items()};need(h in edges[back],'actual backedge required');edges[back].remove(h)
    indeg={k:0 for k in edges}
    for v in edges.values():
        for k in v:indeg[k]+=1
    q=[k for k,v in indeg.items()if v==0];seen=0
    while q:
        k=q.pop();seen+=1
        for n in edges[k]:
            indeg[n]-=1
            if not indeg[n]:q.append(n)
    need(seen==len(edges),'other loop/cycle outside bounded scan')
    return {'index_initial':0,'index_increment':1,'strict_less_than_length':True,'bounded_by_fixture_length':True,'one_loop':True,'readonly_loads':len(loads),'no_pointer_escape_calls_stores':True,'unsigned_arithmetic_only':True}
def run(kit,source,entry,limit,out):
    need(type(limit)is int and 1<=limit<=64 and re.fullmatch(r'[A-Za-z_]\w*',entry),'explicit bounded fixture length and static symbol required')
    kit=kit.resolve();source=source.absolute();out=safe_output(source,kit,out)
    need(kit.is_dir(),'exact kit directory required')
    pinned(G,'a23ecab8ff08f09ad8c80602c2c5df7f49e09c25905cb8975902e101bf72635f');pinned(CC,'02675980109a4a5496cddf67d5286de57942759edc830deaa525e36f9a2a0291')
    pinned(SELF.parent/'local_bool_candidate.py','50e45efbda9acdcea45ba485feb85e2e3b8964a370984e196891be61ce5ff269')
    from local_bool_candidate import load_candidate,aliases,install_aliases
    old,M=load_candidate(kit);raw=regular(source,32768);source_gate(raw,kit)
    lock=SELF/'header-lock.json';pinned(lock,'8bc55219b91c76cfe58a30ea05d299042294c7d41ccce64fbb47e9ed178b3ff1');L=json.loads(lock.read_bytes())
    C=kit/'bind-v37-flow-fix/bind-core-flow-fix';pinned(C,'72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8')
    with tempfile.TemporaryDirectory(prefix='bind-hosted-research-',dir='/tmp') as d:
        t=P(d);src=t/'source.c';src.write_bytes(raw);staged={str(src):H(raw)}
        for row in L['headers']:
            orig=P(L['roots'][row['include_root']],row['relative']);pinned(orig,row['sha256'])
            dst=t/str(row['include_root'])/row['relative'];dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(orig.read_bytes());staged[str(dst)]=row['sha256']
        opts=['-std=c11','-m64','-fsigned-char','-O1','-fkeep-static-functions','-nostdinc']
        for i in range(len(L['roots'])):opts+=['-isystem',t/str(i)]
        macros=compiler([*opts,'-dM','-E','-x','c','-'],t,b'').decode()
        for define in ('#define __STDC_HOSTED__ 1','#define __STDC_VERSION__ 201112L','#define __SIZEOF_POINTER__ 8','#define __SIZEOF_LONG__ 8'):
            need(define in macros.splitlines(),'actual hosted LP64 macro missing')
        need(not re.search(r'(?m)^#define __CHAR_UNSIGNED__\b',macros),'actual signed-char ABI differs')
        ast=t/'actual.ast';ssa=t/'actual.ssa';asm=t/'actual.s';dep=t/'actual.d'
        compiler([*opts,'-S','-MD','-MF',dep,'-fdump-tree-original-raw='+str(ast),'-fdump-tree-ssa-raw='+str(ssa),src,'-o',asm],t)
        observed=dep.read_text().replace('\\\n',' ').split(':',1)[1].split()
        need(set(observed)==set(staged)and len(observed)==len(staged),'actual full -MD closure differs')
        need(all(H(P(q).read_bytes())==staged[q]for q in observed),'staged dependency changed')
        A=regular(ast,384*1024).decode();S=regular(ssa,384*1024).decode()
        # Single static function, no external symbol/object/alias; source is never linked/executed by importer.
        aa=asm.read_text()
        need(not re.search(r'(?m)^\s*\.(?:globl|global|weak|comm|lcomm|set|equ|symver|data|bss)\b|^\s*\.type\s+[^,]+,\s*@object|^\s*\.section\s+(?!\.note\.GNU-stack\b|\.text\b)',aa),'compiler emitted external symbol/object/alias')
        need(re.findall(r'(?m)^\s*\.type\s+([A-Za-z_]\w*),\s*@function',aa)==[entry],'exact single static compiler symbol')
        lk=old.parse_linkage(A);need(set(lk)=={entry}and lk[entry][0]=='static','one actual private static declaration required')
        tp=old.official_type_proofs(A);added=aliases(A,S,M);install_aliases(M,added)
        fs=M.parse_ssa('HostedResearch','source',S,lk,tp);need(len(fs)==1,'one actual function required');f=fs[0]
        proof=prove_span(M,f);g,meta=M.lower(f,fs,{},False);need(meta['actual_byte_stores']==0 and not meta['actual_calls'],'readonly private compiled graph only')
        try:M.build('HostedResearch',[('source',A,S)],entry);raise Refusal('expected static root refusal')
        except M.Refuse as e:need(str(e)=='actual external scalar root absent','unexpected original root refusal')
        # Bind-only explicit value span boundary: no C external callable is exported.
        r,v,prim=M.ref,M.v,M.prim
        call={'op':'call','target':{'package':f.pkg,'version':'1','def':f.defid},'args':[
          {'port':M.MEM_PORT,'value':M.lst(M.record(alive=v(True),bytes=r('bytes'),init=r('initialized')))},
          {'port':f.port(f.params[0][0]),'value':M.pairptr(v(0),v(0))},
          {'port':f.port(f.params[1][0]),'value':M.cast(prim('len',r('bytes')),M.U64,'checked')}]}
        fixture=M.fn({'bytes':{'list':M.U8},'initialized':{'list':M.BOOL}},M.type_of(f.returns),[
          M.iff(prim('or',prim('gt',prim('len',r('bytes')),v(limit)),prim('ne',prim('len',r('bytes')),prim('len',r('initialized')))),[M.bind('bounds',M.mcall('bounds_failure')),M.end(M.lit(f.returns,0))]),
          M.bind('result',call),M.end(M.get(r('result'),'value'))])
        wire={'schema':'bind-bundle-v1','entry':{'package':f.pkg,'version':'1','def':'value_span_research'},'packages':[{'id':f.pkg,'version':'1','exports':['value_span_research'],'defs':{f.defid:g,'value_span_research':fixture}},M.make_helpers()]}
        wp=t/'wire.json';wp.write_bytes(CAN(wire));chk=corecall(C,['check',wp,'--expect-source-sha',H(CAN(wire))]);tr=corecall(C,['translate',wp]);need(chk['effect_mask']==0 and tr['independent_transport_verified'],'ordinary core effect/IR proof')
        ip=t/'ir.json';ip.write_bytes(CAN(tr['ir']));ic=corecall(C,['check-ir',ip]);need(ic['checked_ir_sha256']==tr['checked_ir_sha256'],'exact independently checked IR')
        rec={'scope':'research hosted C11 one static bounded scan; not registered; value span is Bind-only, not C ABI','actual_compiler':str(G),'flags':['-std=c11','-m64','-fsigned-char','-O1','-fkeep-static-functions','-nostdinc','explicit pinned staged isystem roots'], 'actual_hosted':True,'actual_source_sha256':H(raw),'actual_ast_sha256':H(A.encode()),'actual_ssa_sha256':H(S.encode()),'actual_header_lock_sha256':H(lock.read_bytes()),'actual_dependencies':len(observed),'full_dependency_exact_set':True,'selected_static':entry,'aliases':added,'span_proof':proof,'local_bool_count':sum(z==M.CB for z in f.declared.values()),'effect_mask':0,'checked_ir_sha256':tr['checked_ir_sha256'],'wire_sha256':H(CAN(wire)),'business_accepted':False,'workspace_created':False}
        # Exact existing standard constructor + formal CLI preflight, not a registration.
        cli=kit/'bind-public-cli-release-v186-next';pinned(cli/'direct_translation_candidate.py','1378c7c0149a4f1781533c9b468ab185611653cff2f4728b3a9b7745dd8dc769')
        sys.path.insert(0,str(cli));import direct_translation_candidate as D
        std,mig=D.fresh(wire,expected_source_sha256=H(CAN(wire)),source_origin_sha=H(CAN(rec)))
        sp=t/'standard.json';sp.write_bytes(CAN(std));sc=corecall(cli/'bind',['check','--standard','bind-0.1','--source',sp])
        need(sc['core']['checked_ir_sha256']==tr['checked_ir_sha256']and sc['business_accepted']is False and sc['workspace_created']is False,'actual standard checker IR/preflight mismatch')
        rec['standard_source_sha256']=H(CAN(std));rec['status']=sc['status']
        need(regular(source,32768)==raw,'original source changed')
        for row in L['headers']:pinned(P(L['roots'][row['include_root']],row['relative']),row['sha256'])
        out.mkdir(mode=0o700)
        for n,vv in [('wire.json',wire),('standard.json',std),('ir.json',tr['ir']),('receipt.json',rec),('check.json',sc)]:
            with (out/n).open('xb')as fh:fh.write(CAN(vv))
        print(json.dumps(rec,sort_keys=True))
if __name__=='__main__':
    try:
        need(len(sys.argv)==6,'usage: KIT SOURCE ENTRY LIMIT NEW_EXTERNAL_OUT')
        run(P(sys.argv[1]),P(sys.argv[2]),sys.argv[3],int(sys.argv[4]),P(sys.argv[5]))
    except (Refusal,ValueError,OSError,KeyError,TypeError,subprocess.TimeoutExpired) as e:
        print(json.dumps({'ok':False,'error':str(e),'published':False,'scope':'research hosted C11 admission only'},sort_keys=True));sys.exit(1)
