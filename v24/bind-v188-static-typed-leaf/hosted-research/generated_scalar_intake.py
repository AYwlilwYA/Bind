"""Compiler-generated C provenance research: reconstruct a private scalar terminal helper.
Actual fresh compiler AST/SSA only; previous graph only used to authenticate emitted C.
A C terminal stderr/exit is mapped to explicit value tag, never granted host authority.
"""
import pathlib,sys,json,re,hashlib,os,subprocess,tempfile,gzip
P=pathlib.Path;D=P(__file__).resolve().parent
from hosted_leaf import pinned,safe_output,compiler,G,CC
from local_bool_candidate import section
H=lambda b:hashlib.sha256(b).hexdigest();CAN=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
os.environ['PYTHONDONTWRITEBYTECODE']='1'; ENV=dict(os.environ)
def need(x,m):
    if not x:raise ValueError(m)
def call(c,args):
    p=subprocess.run([str(c),*map(str,args)],capture_output=True,timeout=90,env=ENV)
    need(p.returncode==0 and not p.stderr,'actual process failed: '+p.stderr.decode(errors='replace')[:400])
    return json.loads(p.stdout)
TYPES={'char':(8,True),'unsigned char':(8,False),'int':(32,True),'unsigned int':(32,False)}
NAME=r'[A-Za-z_][A-Za-z0-9_.]*';TOKEN=r'(?:-?[0-9]+|'+NAME+r'(?:\(D\))?)'
TP='(?:'+'|'.join(sorted(map(re.escape,TYPES),key=len,reverse=True))+')'
CMP={'eq_expr':'eq','ne_expr':'ne','lt_expr':'lt','le_expr':'le','gt_expr':'gt','ge_expr':'ge'}
def scalar_proof(raw,name):
    nodes={int(m.group(1)):(m.group(2),m.group(3))for m in re.finditer(r'(?m)^@(\d+)\s+(\w+)\s+([^\n]*(?:\n[ \t]+[^\n]*)*)',raw)}
    def v(n,k):
        m=re.search(r'\b'+re.escape(k)+r'\s*:\s*(\S+)',n[1]);return m.group(1)if m else None
    def e(n,k):return int(v(n,k)[1:])
    def ident(n):
        m=re.search(r'\bstrg:\s+(.*?)\s+lngt:',n[1]);return m.group(1)if m else None
    def width(n):
        need(n[0]=='integer_type' and v(n,'sign')in('signed','unsigned') and not v(n,'qual'),'unqualified integer compiler type required')
        return (int(v(n,'prec')),v(n,'sign')=='signed')
    def typename(n):
        z=nodes[e(n,'name')];need(z[0]=='type_decl','actual compiler type declaration');return ident(nodes[e(z,'name')])
    fs=[(i,n)for i,n in nodes.items()if n[0]=='function_decl'and ident(nodes[e(n,'name')])==name]
    need(len(fs)==1 and v(fs[0][1],'link')=='static','actual private helper declaration')
    fid,f=fs[0];ft=nodes[e(f,'type')];need(ft[0]=='function_type','actual function type')
    ret=nodes[e(ft,'retn')];need(width(ret)==(32,False)and typename(ret)=='unsigned int','actual unsigned32 result')
    params=[n for i,n in nodes.items()if n[0]=='parm_decl'and e(n,'scpe')==fid]
    need(len(params)==1 and e(f,'args')in nodes and params[0]==nodes[e(f,'args')],'exact one parameter')
    a=params[0];pt=nodes[e(a,'type')];arg=nodes[e(a,'argt')]
    need(width(pt)==(8,True)and typename(pt)=='char'and width(arg)==(32,True),'plain signed-char canonical type and promoted compiler argt')
    chain=nodes[e(ft,'prms')];need(e(chain,'valu')==e(a,'type')and nodes[e(nodes[e(chain,'chan')],'valu')][0]=='void_type','actual declaration parameter type')
    return {'static':True,'param_name':ident(nodes[e(a,'name')]),'param':'i8','compiler_promoted_argt':'i32','return':'u32','source_location':v(f,'srcp')}
def trap_proof(raw,ssa):
    # Full actual generated trap's only behavior is error text+newline on stderr and exit70.
    need('link: static' in raw,'actual terminal helper linkage')
    ls=[l.strip()for l in ssa.splitlines()if l.strip()]
    # exact actual terminal CFG, not matching a source body or accepting arbitrary host name
    need(len(ls)==12 and ls[1]=='void bw_trap (const char * code)' and ls[2]=='{' and ls[-1]=='}','actual trap signature/shape')
    r=[l for l in ls if l.startswith('gimple_')]
    need(len(r)==5,'actual terminal effect shape')
    a=re.fullmatch(r'gimple_assign <var_decl, ('+NAME+r'), stderr, NULL, NULL>',r[0])
    b=re.fullmatch(r'gimple_assign <var_decl, ('+NAME+r'), stderr, NULL, NULL>',r[2])
    need(a and b and re.fullmatch(r'gimple_call <fputs, NULL, code_\d+\(D\), '+re.escape(a[1])+r'>',r[1]) and r[3]=='gimple_call <fputc, NULL, 10, '+b[1]+'>' and r[4]=='gimple_call <exit, NULL, 70>','actual trap stderr newline exit70')
    return {'actual_terminal':['fputs stderr code','fputc stderr LF','exit 70'],'error_label':'E_TYPE','host_granted':False,'normalization':'tagged value ok=false, reason=E_TYPE, value=0; equivalent observed error boundary, not OS exit'}
def parse(ssa,name,param):
    lines=[l.strip()for l in ssa.splitlines()if l.strip()and l.strip()!='// predicted unlikely by early return (on trees) predictor.']
    need(lines[1]=='unsigned int '+name+' (char '+param+')'and lines[2]=='{','exact actual selected signature')
    lines=lines[3:];decl={param:(8,True)};blocks={};bb=None
    while lines:
        l=lines.pop(0)
        if l=='}':need(not lines,'unexpected selected SSA tail');break
        m=re.fullmatch(r'<bb (\d+)> :',l)
        if m:
            bb=int(m[1]);need(bb not in blocks,'duplicate actual basic block');blocks[bb]=[];continue
        if bb is None:
            m=re.fullmatch(r'('+TP+r') ('+NAME+r');',l);need(m and m[2]not in decl,'unsupported actual scalar local '+l);decl[m[2]]=TYPES[m[1]];continue
        rows=blocks[bb];need(not rows or rows[-1][0]not in('branch','goto','return','trap'),'operation after CFG terminal')
        m=re.fullmatch(r'gimple_assign <(nop_expr|plus_expr|integer_cst|ssa_name), ('+NAME+r'), ('+TOKEN+r'), ('+TOKEN+r'|NULL), NULL>',l)
        if m:rows.append(('assign',*m.groups()));continue
        m=re.fullmatch(r'# gimple_phi <('+NAME+r'), (.*)>',l)
        if m:
            need(all(o[0]=='phi'for o in rows),'phi after assignment');pairs=[]
            for it in m[2].split(', '):
                k=re.fullmatch(r'('+TOKEN+r')\((\d+)\)',it);need(k,'actual phi edge');pairs.append((int(k[2]),k[1]))
            rows.append(('phi',m[1],pairs));continue
        m=re.fullmatch(r'gimple_cond <('+ '|'.join(CMP)+r'), ('+TOKEN+r'), ('+TOKEN+r'), NULL, NULL>',l)
        if m:
            a=re.fullmatch(r'goto <bb (\d+)>; \[INV\]',lines.pop(0));need(lines.pop(0)=='else','actual branch else')
            b=re.fullmatch(r'goto <bb (\d+)>; \[INV\]',lines.pop(0));need(a and b,'actual branch targets')
            rows.append(('branch',*m.groups(),int(a[1]),int(b[1])));continue
        m=re.fullmatch(r'goto <bb (\d+)>; \[INV\]',l)
        if m:rows.append(('goto',int(m[1])));continue
        m=re.fullmatch(r'gimple_return <('+TOKEN+r')>',l)
        if m:rows.append(('return',m[1]));continue
        if l=='gimple_call <bw_trap, NULL, "E_TYPE">':rows.append(('trap',));continue
        raise ValueError('unsupported actual scalar generated helper operation: '+l)
    need(1<=len(blocks)<=64 and min(blocks)==2,'bounded actual CFG')
    keys=list(blocks)
    for i,k in enumerate(keys):
        if not blocks[k]or blocks[k][-1][0]not in ('branch','goto','return','trap'):
            need(i+1<len(keys),'unterminated actual CFG');blocks[k].append(('goto',keys[i+1]))
    return decl,blocks
def lower(S,decl,blocks,param):
    def typ(n):
        if n in decl:return decl[n]
        m=re.fullmatch(r'(.+)_\d+(?:\(D\))?',n);need(m and m[1]in decl,'missing actual typed SSA name '+n);return decl[m[1]]
    def isnum(n):return re.fullmatch(r'-?[0-9]+',n)is not None
    def dom(t):return (-(1<<(t[0]-1)),(1<<(t[0]-1))-1)if t[1]else(0,(1<<t[0])-1)
    pred={k:set()for k in blocks};seen_defs=set()
    for bb,rows in blocks.items():
        for x in rows:
            d=x[2]if x[0]=='assign'else x[1]if x[0]=='phi'else None
            if d is not None:need(d not in seen_defs and not d.endswith('(D)'),'actual SSA unique assignment');seen_defs.add(d);typ(d)
        end=rows[-1];su=set(end[-2:])if end[0]=='branch'else{end[1]}if end[0]=='goto'else set()
        need(su<=blocks.keys(),'actual CFG target present')
        for k in su:pred[k].add(bb)
    need(not pred[2],'no root backedge');vis=set();edges=set();count=[0];controls={'returns':0,'traps':0}
    def slot(n):return 's_'+H(n.encode())[:20]
    def value(env,n,t):
        if isnum(n):
            a=int(n);need(dom(t)[0]<=a<=dom(t)[1],'integer literal outside compiler type');return S.lit(t,a),(a,a)
        nt=typ(n);need(nt==t,'actual SSA operand type mismatch')
        if n.endswith('(D)'):
            need(re.fullmatch(re.escape(param)+r'_\d+\(D\)',n),'actual parameter default definition');return S.ref('char_value'),dom(t)
        need(n in env,'actual SSA not dominated on every compiled path '+n);return S.ref(slot(n)),env[n]
    def outrec(ok,z):return {'op':'record','fields':{'ok':S.v(ok),'reason':S.v('value'if ok else'E_TYPE'),'value':z}}
    def block(k,prior,env,stack):
        need(k not in stack,'cyclic helper outside acyclic scalar subset');count[0]+=1;need(count[0]<=256,'bounded path expansion')
        vis.add(k);stack=stack|{k};env=dict(env);result=[];rows=blocks[k];newphis={}
        for x in rows:
            if x[0]!='phi':break
            _,d,pairs=x;need(len(pairs)==len(dict(pairs))and set(dict(pairs))==pred[k] and prior in dict(pairs),'exact phi predecessor set')
            vv,rr=value(env,dict(pairs)[prior],typ(d));newphis[d]=rr;result.append(S.bind(slot(d),vv))
        env.update(newphis)
        for x in rows:
            op=x[0]
            if op=='phi':continue
            if op=='assign':
                _,a,d,y,z=x;t=typ(d)
                if a=='nop_expr':
                    need(z=='NULL'and not isnum(y),'typed actual cast');u=typ(y);vv,rr=value(env,y,u)
                    if t[1]:need(dom(t)[0]<=rr[0]and rr[1]<=dom(t)[1],'signed cast not range-proved')
                    rr=rr if dom(t)[0]<=rr[0]and rr[1]<=dom(t)[1]else dom(t)
                    expr=S.cast(vv,S.typ(t),'wrap')
                elif a=='plus_expr':
                    A,ra=value(env,y,t);B,rb=value(env,z,t);rr=(ra[0]+rb[0],ra[1]+rb[1])
                    if t[1]:need(dom(t)[0]<=rr[0]and rr[1]<=dom(t)[1],'signed arithmetic UB domain not range-proved')
                    rr=rr if dom(t)[0]<=rr[0]and rr[1]<=dom(t)[1]else dom(t)
                    expr={'op':'int_binary','operator':'add','overflow':'checked'if t[1]else'wrap','args':[A,B]}
                else:
                    need(z=='NULL','direct scalar assignment');expr,rr=value(env,y,t)
                result.append(S.bind(slot(d),expr));env[d]=rr
            elif op=='branch':
                _,cmp,y,z,a,b=x;t=typ(y)if not isnum(y)else typ(z);A,_=value(env,y,t);B,_=value(env,z,t)
                edges.update(((k,a),(k,b)));result.append(S.iff(S.cmp(CMP[cmp],A,B),block(a,k,env,stack),block(b,k,env,stack)))
            elif op=='goto':
                edges.add((k,x[1]));result.extend(block(x[1],k,env,stack))
            elif op=='return':
                z,_=value(env,x[1],(32,False));controls['returns']+=1;result.append(S.end(outrec(True,z)))
            elif op=='trap':
                controls['traps']+=1;result.append(S.end(outrec(False,S.lit((32,False),0))))
        return result
    body=block(2,None,{},set());need(vis==set(blocks),'every actual CFG block analyzed')
    need(controls['returns']>0 and controls['traps']>0,'both actual return and explicit error label required')
    g={'schema':1,'entry':'decode_generated_scalar','defs':{'decode_generated_scalar':{'params':{'char_value':S.typ((8,True))},'returns':{'record':{'ok':'bool','reason':'text','value':S.typ((32,False))}},'body':body}}}
    return g,{'actual_cfg_blocks':len(blocks),'actual_cfg_edges':len(edges),'actual_phi_nodes':sum(x[0]=='phi'for rows in blocks.values()for x in rows),'expanded_paths':count[0],'actual_terminals':controls,'signed_arithmetic_range_checked':True}
def analyze(kit,A,S,entry):
    ra=section(A,entry);ss=section(S,entry);tp=scalar_proof(ra,entry);trap=trap_proof(section(A,'bw_trap'),section(S,'bw_trap'))
    # Observe actual generated CLI dependency; it calls this private helper twice.
    main=section(S,'main');calls=re.findall(r'gimple_call <'+re.escape(entry)+r', ('+NAME+r'), ('+TOKEN+r')>',main)
    need(len(calls)==2,'actual generated CLI calls exact helper twice')
    C1,C2=[x[0]for x in calls]
    d1=re.search(r'gimple_assign <nop_expr, ('+NAME+r'), '+re.escape(C1)+r', NULL, NULL>',main)
    d2=re.search(r'gimple_assign <nop_expr, ('+NAME+r'), '+re.escape(C2)+r', NULL, NULL>',main)
    need(d1 and d2,'actual generated byte combine casts')
    sh=re.search(r'gimple_assign <lshift_expr, ('+NAME+r'), '+re.escape(d1[1])+r', 4, NULL>',main)
    need(sh and re.search(r'gimple_assign <bit_ior_expr, '+NAME+r', '+re.escape(sh[1])+r', '+re.escape(d2[1])+r', NULL>',main),'actual generated two-nibble combine relation')
    sys.path.insert(0,str(kit/'bind-c-gcc14-byte-memory'));import scalar_base as base
    decl,B=parse(ss,entry,tp['param_name']);graph,proof=lower(base,decl,B,tp['param_name'])
    return graph,{'actual_type_proof':tp,'actual_trap_proof':trap,'observed_cli_dependency':{'helper_calls':2,'first_nibble_shift':4,'second_or':True,'not_translated_main':True},'actual_scalar_proof':proof}
# Capture only from an actual regenerated accepted graph, never from caller-supplied raw SSA.
def intake(kit,workspace,pin,generated,out):
    kit=kit.resolve();workspace=workspace.resolve();generated=generated.resolve();out=safe_output(generated/'program.c',kit,out)
    need(workspace!=out and workspace not in out.parents,'output inside accepted workspace forbidden')
    pinned(G,'a23ecab8ff08f09ad8c80602c2c5df7f49e09c25905cb8975902e101bf72635f');pinned(CC,'02675980109a4a5496cddf67d5286de57942759edc830deaa525e36f9a2a0291')
    pinned(D/'span_reverse.py','beab220a9e3eb3efb73b7b2c85025029ffa30394fec24ff15d976a03d171e1b6')
    lock=D/'generated-header-lock.json';pinned(lock,'d8409c65ac18893a09f6d8e5b4ba9c855ed90eb2b96d1c1bae32761bc98c2452');L=json.loads(lock.read_text())
    CORE=kit/'bind-v37-flow-fix/bind-core-flow-fix';pinned(CORE,'72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8')
    # Keep private failure evidence, output directory appears only on verified success.
    t=P(tempfile.mkdtemp(prefix='bind-generated-intake-',dir='/tmp'))
    try:
        regen=t/'regenerated'
        r=subprocess.run([sys.executable,'-B',str(D/'span_reverse.py'),str(kit),str(workspace),str(pin),str(regen)],capture_output=True,env=ENV,timeout=90)
        (t/'regen.stdout').write_bytes(r.stdout);(t/'regen.stderr').write_bytes(r.stderr)
        need(r.returncode==0,'actual provenance regeneration rejected')
        for n in ('program.c','bind_checked_width.h'):
            need((generated/n).read_bytes()==(regen/n).read_bytes(),'candidate-generated source provenance differs: '+n)
        rec=json.loads((regen/'receipt.json').read_text());src=t/'program.c';src.write_bytes((regen/'program.c').read_bytes())
        hdr=t/'bind_checked_width.h';hdr.write_bytes((regen/hdr.name).read_bytes());pinned(hdr,'2fa94fa78cbd341fdffeb09f49e61e7499808a05023dea3ae7386b74c23d35fc')
        staged={str(src):H(src.read_bytes()),str(hdr):H(hdr.read_bytes())}
        for row in L['headers']:
            p=P(row['actual_local_path']);pinned(p,row['sha256'])
            dst=t/str(row['include_root'])/row['relative'];dst.parent.mkdir(exist_ok=True,parents=True);dst.write_bytes(p.read_bytes());staged[str(dst)]=row['sha256']
        opts=['-std=c11','-m64','-fsigned-char','-O1','-fkeep-static-functions','-nostdinc']
        for i in range(3):opts+=['-isystem',t/str(i)]
        # This full generated source capture is larger than ordinary hosted source.
        # Fixed compiler only, resource cap 4MiB each AST/SSA, sequential invocation.
        import resource
        def lim():
            resource.setrlimit(resource.RLIMIT_CPU,(8,8));resource.setrlimit(resource.RLIMIT_AS,(384*1024**2,384*1024**2));resource.setrlimit(resource.RLIMIT_FSIZE,(4*1024**2,4*1024**2))
        ast=t/'actual.ast';ssa=t/'actual.ssa';asm=t/'actual.s';dep=t/'actual.d'
        cmd=[str(G),*map(str,opts),'-S','-MD','-MF',str(dep),'-fdump-tree-original-raw='+str(ast),'-fdump-tree-ssa-raw='+str(ssa),str(src),'-o',str(asm)]
        (t/'compiler-argv.json').write_bytes(CAN(cmd))
        pr=subprocess.run(cmd,cwd=t,env={'PATH':'/usr/bin:/bin','LANG':'C','LC_ALL':'C','HOME':str(t),'TMPDIR':str(t),'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,timeout=20,preexec_fn=lim)
        (t/'compiler.stdout').write_bytes(pr.stdout);(t/'compiler.stderr').write_bytes(pr.stderr)
        need(pr.returncode==0 and not pr.stderr,'actual compiler capture failed')
        observed=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();need(set(observed)==set(staged)and len(observed)==len(staged),'actual generated source dependency set differs')
        need(all(H(P(f).read_bytes())==staged[f]for f in observed),'actual staged dependency contents changed')
        A=ast.read_text();S=ssa.read_text();graph,p=analyze(kit,A,S,'bm_hex_nibble')
        g=t/'scalar.json';g.write_bytes(CAN(graph));chk=call(CORE,['check',g]);tr=call(CORE,['translate',g]);ir=t/'scalar.ir.json';ir.write_bytes(CAN(tr['ir']));ic=call(CORE,['check-ir',ir]);need(chk['effect_mask']==0 and ic['checked_ir_sha256']==tr['checked_ir_sha256'],'new graph independent typed IR required')
        out.mkdir(mode=0o700)
        proof={'scope':'only actual generated scalar helper and normalized terminal contract; no whole generated program reimport, no C ABI/host grant','source_provenance_artifact_sha256':rec['artifact_sha256'],'source_provenance_current_standard_sha256':rec['actual_standard_source_sha256'],'source_provenance_current_ir_sha256':rec['actual_checked_ir_sha256'],'fresh_actual_ast_sha256':H(A.encode()),'fresh_actual_ssa_sha256':H(S.encode()),'actual_dependency_exact_count':len(observed),'actual_dependency_exact_contents':True,'actual_generated_helper':p,'new_graph_sha256':H(CAN(graph)),'new_checked_ir_sha256':tr['checked_ir_sha256'],'effect_mask':0,'business_accepted':False}
        for n,body in [('graph.json',CAN(graph)),('ir.json',CAN(tr['ir'])),('proof.json',CAN(proof))]:
            with (out/n).open('xb')as f:f.write(body)
        # Success capture retained losslessly to avoid oversized duplicate AST; verify bytes before removal.
        with gzip.open(t/'actual.ast.gz','wb')as f:f.write(ast.read_bytes())
        need(gzip.decompress((t/'actual.ast.gz').read_bytes())==ast.read_bytes(),'raw AST compression verification failed');ast.unlink()
        (out/'local-capture-path.txt').write_text(str(t)+'\n')
        print(json.dumps(proof,sort_keys=True))
    except Exception:
        print('retained actual capture at '+str(t),file=sys.stderr);raise
if __name__=='__main__':
    try:need(len(sys.argv)==6,'usage: KIT ACCEPTED_EDIT_WORKSPACE PIN GENERATED_C_DIR NEW_OUT');intake(*map(P,sys.argv[1:]))
    except (ValueError,OSError,KeyError,TypeError,subprocess.TimeoutExpired)as e:print(json.dumps({'ok':False,'error':str(e),'published':False},sort_keys=True));sys.exit(1)
