"""Exact, closed C caller -> existing ordinary reviewed CRC32 host package.
Only source and static admission; never calls C or enables a host grant.
"""
from pathlib import Path
import hashlib,json,os,re,stat,subprocess,sys,tempfile
from contextlib import contextmanager

CLANG_REL='bind-c-structured-switch-project-v81/clang_meta.py'
CLANG_SHA='48e73315a01c91d9784a01d1e4214d7207b354f3157f8e45c3052858d41a4697'
BACKEND_SHA='417b92ea9b79f4c8508dd229160fc56c7d3a29333ab585c80e47c81d563ebc63'
CORE_REL='bind-v37-flow-fix/bind-core-flow-fix'
CORE_SHA='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
HEADER='/usr/include/zlib.h'
HEADER_SHA='55190843e28bfeb23d0fc1afb7d067f4443462b42ad81515cc80872da71c95bf'
ABI='lp64-signed-char'
API='unsigned long (unsigned long, const unsigned char *, unsigned int)'
ARGS=['-x','c','-std=c11','-target','x86_64-linux-gnu','-nostdinc','-isystem','/usr/lib/gcc/x86_64-linux-gnu/14/include','-isystem','/usr/include/x86_64-linux-gnu','-isystem','/usr/include']
CONTRACT='bind-reviewed-c-crc32-source-contract-v1'
ORIGIN='bind-reviewed-c-crc32-source-origin-v1'
MEMORY={'valid_readable_bytes':True,'stable_during_entire_frame_call':True,'length_matches_bytes':True,'no_concurrent_mutation':True,'no_pointer_escape':True,'no_write_grant':True}
class Refusal(Exception):
    def __init__(self,code,message):self.code=code;super().__init__(message)
def need(ok,code,msg):
    if not ok:raise Refusal(code,msg)
def can(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def h(b):return hashlib.sha256(b).hexdigest()
def fileh(p):
    with Path(p).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def parse(raw):
    def unique(pairs):
        d={}
        for k,v in pairs:
            need(k not in d,'E_INPUT','duplicate JSON key');d[k]=v
        return d
    try:return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda x:need(False,'E_INPUT','nonfinite JSON'))
    except ValueError as e:raise Refusal('E_INPUT','exact JSON')from e
def read(p,fp,cap=131072):
    p=Path(p)
    need(re.fullmatch('[0-9a-f]{64}',fp or '')is not None,'E_PIN','explicit exact raw SHA256')
    fd=os.open(p,os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK|os.O_NOFOLLOW)
    try:
        s=os.fstat(fd);need(stat.S_ISREG(s.st_mode)and s.st_size<=cap,'E_SCOPE','bounded regular source input')
        with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(cap+1)
        need(len(b)<=cap and h(b)==fp,'E_PIN','exact input bytes differ')
        return b
    finally:os.close(fd)
def ident(x):
    need(isinstance(x,str)and re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,47}',x),'E_C_SCOPE','bounded ordinary ASCII identifier')
    return x
def run(entry,argv):
    r=subprocess.run([str(entry),*map(str,argv)],capture_output=True,timeout=60)
    need(len(r.stdout)<=4*1024*1024,'E_RESOURCE','bounded original CLI metadata')
    z=parse(r.stdout)
    need(r.returncode==0 and z.get('ok'),z.get('code','E_SCOPE'),'original readonly CLI refused: '+z.get('error','unknown'))
    return z

class Context:
    def __init__(self,root,entry):
        self.root=Path(root).resolve();self.entry=Path(entry).resolve()
        need(self.entry.parent.parent==self.root and self.entry.name=='bind','E_ENGINE','current trusted active CLI locator only')
        need(fileh(self.root/CLANG_REL)==CLANG_SHA and fileh(HEADER)==HEADER_SHA and fileh(self.root/CORE_REL)==CORE_SHA,'E_ENGINE','exact original C parser/header/core')
        # The actual old backend inspection validates library, archive, ELF,
        # static provider, compiler ABI and original reviewed policy. It never
        # loads or calls zlib. Keep its exact source and receipt identity.
        backend=self.entry.parent/'c_library_zlib_v87.py'
        need(fileh(backend)==BACKEND_SHA,'E_ENGINE','exact original reviewed C metadata backend')
        if str(self.entry.parent) not in sys.path:sys.path.insert(0,str(self.entry.parent))
        import c_library_zlib_v87 as z
        need(fileh(Path(z.__file__))==BACKEND_SHA,'E_ENGINE','exact original reviewed metadata module')
        self.z=z;self.base=self.root/z.COMP
        self.docs={n:parse(read(self.base/n,z.PINS[n],2*1024*1024))for n in ('generated-final/binding.json','generated-final/Bind.Zlib@1.3.1.json','examples/zlib.host-policy.json')}
        r=run(self.entry,['c-library','inspect','--library','zlib','--symbol','crc32'])
        need(r['status']=='reviewed_library_metadata_only','E_SCOPE','actual original declaration/ABI metadata only')
        self.ins=r['inspection'];rows=self.ins['actual_reviewed_symbol_rows'];need(self.ins['default_grants']==[]and self.ins['permission_granted']is False and self.ins['foreign_execution']is False and self.ins['target']=='linux-x86_64-sysv-lp64-signed-char'and len(rows)==1,'E_SCOPE','no original execution or grant')
        self.actual=rows[0]['actual_declaration'];self.bound=rows[0]['reviewed_static_binding']
        old=self.docs['generated-final/binding.json'];policy=self.docs['examples/zlib.host-policy.json'];pkg=self.docs['generated-final/Bind.Zlib@1.3.1.json']
        need([v for v in old['operations']if v['symbol']=='crc32']==[self.bound]and self.actual['usr']=='c:@F@crc32'and self.actual['declaration_type']['canonical']==API and self.actual['location']['path']==HEADER,'E_PIN','exact actual reviewed crc32 declaration and binding')
        ps=[v for v in policy['operations']if v['symbol']=='crc32'];need(len(ps)==1,'E_PIN','reviewed exact policy operation');self.pol=ps[0]
        self.lib=pkg;self.libpath=self.base/'generated-final/Bind.Zlib@1.3.1.json'
        self.t=self.bound['typed_callable'];need(self.t==pkg['modules']['native']['imports']['native.crc32']and self.t['params']=={'seed':'i64','bytes':{'list':'i64'}}and self.t['returns']=='i64'and self.bound['resources']==[] and self.bound['grant']==self.pol['grant']=='zlib-crc32','E_PIN','exact prior typed capability/grant metadata')
        b=self.bound['ports'];need(len(b)==2 and b[0]['port']=='seed'and b[1]['port']=='bytes'and b[1]['c_parameter']==1 and b[1]['derived_length_parameter']==2 and b[1]['borrow']=='readonly_call_duration'and b[1]['empty_pointer']=='nonnull','E_PIN','exact previously reviewed pointer/length pairing')
        self.range=b[0]['range'];self.cap=b[1]['max_bytes'];need(self.range==self.pol['ports'][0]['range']and self.cap==self.pol['ports'][1]['max_bytes'],'E_PIN','exact prior policy domain')
        self.lock=self.ins['actual_header_include_lock'];self.verify()
    def verify(self):
        need(fileh(self.root/CLANG_REL)==CLANG_SHA and fileh(HEADER)==HEADER_SHA and fileh(self.root/CORE_REL)==CORE_SHA,'E_PIN','original parser/header/core changed')
        need(all(fileh(self.base/n)==self.z.PINS[n]for n in self.docs),'E_PIN','original reviewed source policy/package changed')
        need(all(fileh(n)==v['sha256']and Path(n).stat().st_size==v['bytes']for n,v in self.lock.items()),'E_PIN','actual reviewed header dependency changed')
        actual=self.ins['actual_static_core_link'];need(all(fileh(self.root/p)==actual[k]for p,k in [(self.z.PROVIDER,'provider_sha256'),(self.z.ARCHIVE,'archive_sha256'),(self.z.KIT,'kit_sha256')]),'E_PIN','original existing provider/archive/kit changed')
    def pins(self):
        return {'binding_manifest_sha256':self.z.PINS['generated-final/binding.json'],'typed_package_sha256':self.z.PINS['generated-final/Bind.Zlib@1.3.1.json'],'host_policy_sha256':self.z.PINS['examples/zlib.host-policy.json'],'header_include_lock_sha256':h(can(self.lock)),'reviewed_physical_usr':self.actual['usr'],'existing_core_sha256':CORE_SHA,'existing_archive_sha256':self.ins['actual_static_core_link']['archive_sha256'],'existing_provider_sha256':self.ins['actual_static_core_link']['provider_sha256'],'reviewed_grant_required':self.pol['grant']}
    def descriptor(self,proto,namespace):
        with tempfile.TemporaryDirectory(prefix='bind-crc32-decl-')as td:
            f=Path(td)/'decl.c';f.write_bytes(proto)
            r=run(self.entry,['inspect-c-declaration','--source',f,'--namespace',namespace,'--abi',ABI,'--expect-input-sha256',h(proto)])
            need(r['execution_authority']=='none'and not r['published'],'E_SCOPE','actual declaration AST only')
            return r['descriptor']
    @contextmanager
    def ast(self,raw):
        p=self.root/CLANG_REL;sys.path.insert(0,str(p.parent));import clang_meta as c
        need(Path(c.__file__).resolve()==p.resolve()and fileh(p)==CLANG_SHA,'E_ENGINE','exact official libclang helper')
        old=list(c.ARGS);c.ARGS[:]=ARGS
        try:
            with tempfile.TemporaryDirectory(prefix='bind-crc32-source-')as td:
                f=Path(td)/'frame.c';f.write_bytes(raw)
                with c.Translation(f)as t:
                    need(t.include_lock()==self.lock,'E_PIN','actual C source header closure differs from reviewed original')
                    yield c,t
        except ValueError as e:raise Refusal('E_C_AST','actual official C AST: '+str(e))from e
        finally:c.ARGS[:]=old

def validate_contract(v,ctx):
    need(isinstance(v,dict)and set(v)=={'schema','external_namespace','c_entry','reviewed_library','reviewed_binding_sha256','seed','byte_spans','caller_memory_contract'}and v['schema']==CONTRACT and v['reviewed_library']=='Bind.Zlib@1.3.1'and v['reviewed_binding_sha256']==ctx.pins()['binding_manifest_sha256'],'E_PIN','exact explicit original library contract and binding')
    need(re.fullmatch('[A-Za-z0-9_.-]{1,128}',v['external_namespace'])and ident(v['c_entry'])!='crc32','E_SCOPE','distinct explicit caller namespace/entry')
    mm=v['caller_memory_contract'];need(isinstance(mm,dict)and set(mm)==set(MEMORY)and all(mm[k] is True for k in MEMORY),'E_SCOPE','explicit caller memory validity/stability/length/no-write obligations; no inferred ownership')
    x=v['seed'];need(set(x)=={'physical_position','bind_named_port','min','max'}and type(x['physical_position'])is int and x['physical_position']==0 and type(x['min'])is int and type(x['max'])is int and {'min':x['min'],'max':x['max']}==ctx.range,'E_SCOPE','exact reviewed scalar caller domain')
    names={ident(x['bind_named_port'])};sp=v['byte_spans'];need(isinstance(sp,list)and 1<=len(sp)<=4,'E_SCOPE','one to four explicit pointer/length pairs')
    for i,p in enumerate(sp):
        need(set(p)=={'pointer_position','length_position','bind_named_port','max_bytes','access','nonnull_even_empty'}and type(p['pointer_position'])is int and p['pointer_position']==1+i*2 and type(p['length_position'])is int and p['length_position']==2+i*2 and type(p['max_bytes'])is int and p['max_bytes']==ctx.cap and p['access']=='readonly_call_duration'and p['nonnull_even_empty']is True,'E_SCOPE','exact reviewed physical pair and byte domain; no arbitrary length mapping')
        name=ident(p['bind_named_port']);need(name not in names,'E_SCOPE','unique reviewed caller named ports');names.add(name)
    return v
def package_id(n,v):
    need(re.fullmatch('[A-Za-z][A-Za-z0-9_.-]{0,79}',n)and n!='Bind.Zlib' and re.fullmatch('[A-Za-z0-9_.-]{1,32}',v)and v.lower()not in ('latest','head','stable'),'E_SCOPE','explicit unique package/version')
def proto_type(n,t):return t+' '+n
def call(seed,span):return {'op':'call','target':{'package':'Bind.Zlib','version':'1.3.1','def':'crc32'},'args':[{'port':'seed','value':{'op':'ref','id':seed}},{'port':'bytes','value':{'op':'ref','id':span}}]}
def source_scope(raw):
    head=b'#include <zlib.h>\n';need(raw.startswith(head)and not any(s in raw[len(head):]for s in (b'#',b'\\',b'%:',b'\x00',b'\r',b'??/')),'E_C_SCOPE','one original exact zlib header only; no preprocessing/macros or escaped directives')
    try:raw.decode('ascii')
    except UnicodeDecodeError as e:raise Refusal('E_C_SCOPE','bounded ASCII C source')from e

def lower(ctx,raw,contract,package,version):
    source_scope(raw);validate_contract(contract,ctx);package_id(package,version)
    names={contract['seed']['bind_named_port']}
    names.update(p['bind_named_port']for p in contract['byte_spans'])
    with ctx.ast(raw)as (c,t):
        def k(q):return c.text(c.kindspell(q.kind))
        def nm(q):return c.text(c.spell(q))
        def usr(q):return c.text(c.usr(q))
        def typ(q):return c.type_meta(c.ctype(q))['canonical']
        def children(q):
            out=[]
            @c.Visit
            def cb(v,p,_):out.append(v);return 1
            c.visit(q,cb,None);return out
        DEF=c.fn('clang_isCursorDefinition',c.U,c.Cursor);LINK=c.fn('clang_getCursorLinkage',c.U,c.Cursor);ST=c.fn('clang_Cursor_getStorageClass',c.U,c.Cursor);VAR=c.fn('clang_isFunctionTypeVariadic',c.U,c.Type);CONV=c.fn('clang_getFunctionTypeCallingConv',c.U,c.Type)
        roots=[q for q in children(c.root(t.tu))if c.main(c.loc(q))]
        need(len(roots)==1 and k(roots[0])=='FunctionDecl'and DEF(roots[0]) and LINK(roots[0])==4,'E_C_SCOPE','one external C function definition, no globals/other source declarations')
        f=roots[0];entry=contract['c_entry'];need(nm(f)==entry and usr(f)=='c:@F@'+entry and c.text(c.mangle(f))==entry,'E_C_ID','exact authored caller symbol')
        nc=1+2*len(contract['byte_spans']);params=[c.arg(f,i)for i in range(c.nargs(f))]
        expected=['unsigned long']+['const unsigned char *','unsigned int']*len(contract['byte_spans'])
        ft=c.canonical(c.ctype(f))
        need(len(params)==nc and not VAR(ft)and CONV(ft)==1 and c.type_meta(c.result(f))['canonical']=='unsigned long'and [typ(p)for p in params]==expected,'E_C_TYPE','exact caller seed and const pointer/length ABI')
        pnames=[ident(nm(p))for p in params];pu=[usr(p)for p in params]
        need(len(set(pnames))==len(set(pu))==nc and all(pu),'E_C_ID','distinct actual declaration identities')
        nodes=children(f);need([k(p)for p in nodes]==['ParmDecl']*nc+['CompoundStmt'],'E_C_SCOPE','explicit caller declaration and compound body only')
        body=children(nodes[-1]);need(1<=len(body)<=16 and k(body[-1])=='ReturnStmt','E_C_SCOPE','bounded ordered crc chain and final return')
        seed={pu[0]:contract['seed']['bind_named_port']};spans={pu[p['pointer_position']]:(pu[p['length_position']],p['bind_named_port'])for p in contract['byte_spans']}
        params_bind={contract['seed']['bind_named_port']:'i64',**{p['bind_named_port']:{'list':'i64'}for p in contract['byte_spans']}}
        def exactref(q,want):
            while k(q)in ('UnexposedExpr','ParenExpr'):
                a=children(q);need(len(a)==1 and typ(q)==want and typ(a[0])==want,'E_C_TYPE','no implicit type-changing conversion');q=a[0]
            need(k(q)=='DeclRefExpr'and typ(q)==want and not c.null(c.ref(q))and typ(c.ref(q))==want,'E_C_SCOPE','exact direct scalar or paired pointer declaration reference only')
            return usr(c.ref(q))
        def lower_call(q):
            need(k(q)=='CallExpr'and typ(q)=='unsigned long'and c.nargs(q)==3,'E_C_SCOPE','only direct original crc32 call of exact arity')
            x=c.ref(q);need(not c.null(x)and usr(x)==ctx.actual['usr']and nm(x)=='crc32'and c.location(x)['path']==HEADER and typ(x)==API,'E_C_ID','only actual reviewed original zlib header symbol')
            a=children(q);need(len(a)==4,'E_C_SCOPE','direct call syntax and three exact arguments')
            a0=a[0]
            while k(a0)in ('UnexposedExpr','ParenExpr'):
                y=children(a0);need(len(y)==1,'E_C_SCOPE','direct callee expression');a0=y[0]
            need(k(a0)=='DeclRefExpr'and usr(c.ref(a0))==ctx.actual['usr'],'E_C_SCOPE','no indirect callback invocation')
            s=exactref(c.arg(q,0),'unsigned long');p=exactref(c.arg(q,1),'const unsigned char *');l=exactref(c.arg(q,2),'unsigned int')
            need(s in seed and p in spans and spans[p][0]==l,'E_C_SCOPE','actual seed and declared readonly pointer must use its own exact length parameter')
            return call(seed[s],spans[p][1])
        sts=[];locals=[]
        for q in body[:-1]:
            a=children(q);need(k(q)=='DeclStmt'and len(a)==1 and k(a[0])=='VarDecl','E_C_SCOPE','only ordered initialized crc result local')
            v=a[0];l=ident(nm(v));u=usr(v);y=children(v)
            need(ST(v)==1 and typ(v)=='unsigned long'and l not in names and l not in pnames and u and u not in seed and len(y)==1,'E_C_SCOPE','exact fresh automatic unsigned-long local')
            expr=lower_call(y[0]);sts.append({'op':'bind','target':l,'value':expr});seed[u]=l;names.add(l);locals.append(l)
        a=children(body[-1]);need(len(a)==1,'E_C_SCOPE','exact final return expression');sts.append({'op':'end','value':lower_call(a[0])})
        proto=('extern unsigned long '+entry+'('+', '.join(proto_type(n,s)for n,s in zip(pnames,expected))+');\n').encode()
    desc=ctx.descriptor(proto,contract['external_namespace']);need(set(desc['functions'])=={entry},'E_C_ID','exact actual physical declaration identity')
    pkg={'id':package,'version':version,'exports':[entry],'modules':{'app':{'defs':{entry:{'params':params_bind,'returns':'i64','body':sts}}}}}
    origin={'schema':ORIGIN,'contract':contract,'contract_canonical_sha256':h(can(contract)),'source_sha256':h(raw),'package_coordinate':package+'@'+version,'entry':entry,'physical_declaration':desc['functions'][entry],'locals':locals,'reviewed_source_pins':ctx.pins(),'original_package_sha256':h(can(pkg)),'scope':'ordinary legacy-named typed host-capability package; source-only, no standard pure/native/ProgramPin claim; caller memory assertions, not generated raw pointer or new grant','permission_granted':False,'foreign_execution':False,'business_accepted':False}
    ctx.verify();return pkg,origin

def reverse(ctx,pkg,origin):
    need(origin['schema']==ORIGIN and origin['reviewed_source_pins']==ctx.pins()and origin['permission_granted']is False and origin['foreign_execution']is False,'E_PIN','exact original reviewed source provenance')
    con=validate_contract(origin['contract'],ctx);need(h(can(con))==origin['contract_canonical_sha256'],'E_PIN','exact original caller contract')
    entry=origin['entry'];phys=origin['physical_declaration'];pnames=[ident(z['display_name'])for z in phys['ports']]
    types=['unsigned long']+['const unsigned char *','unsigned int']*len(con['byte_spans'])
    need(len(pnames)==len(types) and entry==con['c_entry']and phys['symbol']==entry,'E_C_ID','exact source caller declaration')
    package_id(pkg['id'],pkg['version'])
    need(set(pkg)=={'id','version','exports','modules'}and pkg['id']+'@'+pkg['version']==origin['package_coordinate']and pkg['exports']==[entry]and set(pkg['modules'])=={'app'}and set(pkg['modules']['app'])=={'defs'}and set(pkg['modules']['app']['defs'])=={entry},'E_SCOPE','exact original ordinary package/module/export')
    f=pkg['modules']['app']['defs'][entry];seed=con['seed']['bind_named_port'];spans={p['bind_named_port']:(pnames[p['pointer_position']],pnames[p['length_position']])for p in con['byte_spans']}
    need(set(f)=={'params','returns','body'}and f['params']=={seed:'i64',**{n:{'list':'i64'}for n in spans}}and f['returns']=='i64','E_TYPE','exact original named Bind input/result')
    locals=origin['locals'];need(isinstance(locals,list)and len(set(locals))==len(locals)and len(f['body'])==len(locals)+1,'E_SCOPE','exact original declared local sequence; no hidden extra operations')
    known={seed:pnames[0]}
    def expr(x):
        need(set(x)=={'op','target','args'}and x['op']=='call'and x['target']=={'package':'Bind.Zlib','version':'1.3.1','def':'crc32'}and len(x['args'])==2,'E_SCOPE','only exact existing reviewed crc32 graph calls')
        vals=x['args'];need([p['port']for p in vals]==['seed','bytes']and all(set(p)=={'port','value'}and set(p['value'])=={'op','id'}and p['value']['op']=='ref'for p in vals),'E_SCOPE','exact ordered named reference edges only')
        s=vals[0]['value']['id'];p=vals[1]['value']['id'];need(s in known and p in spans,'E_SCOPE','exact known scalar/declared span')
        return 'crc32('+', '.join((known[s],*spans[p]))+')'
    ls=['#include <zlib.h>','unsigned long '+entry+'('+', '.join(proto_type(n,t)for n,t in zip(pnames,types))+') {']
    for l,q in zip(locals,f['body'][:-1]):
        ident(l);need(set(q)=={'op','target','value'}and q['op']=='bind'and q['target']==l and l not in known and l not in pnames,'E_SCOPE','exact original local binding identity')
        ls.append('    unsigned long '+l+' = '+expr(q['value'])+';');known[l]=l
    q=f['body'][-1];need(set(q)=={'op','value'}and q['op']=='end','E_SCOPE','exact final return')
    ls+=['    return '+expr(q['value'])+';','}'];raw=('\n'.join(ls)+'\n').encode()
    actual,new=lower(ctx,raw,con,pkg['id'],pkg['version'])
    need(can(actual)==can(pkg)and new['physical_declaration']==phys and new['locals']==locals,'E_ROUNDTRIP','actual attributed C reimport differs from current graph or physical identities')
    return raw

def static_check(ctx,pkg,work):
    work=Path(work);work.mkdir();library=work/'library';library.mkdir()
    app=work/'app.package.json';app.write_bytes(can(pkg));q=library/'Bind.Zlib@1.3.1.json';q.write_bytes(ctx.libpath.read_bytes());need(fileh(q)==ctx.pins()['typed_package_sha256'],'E_PIN','exact original package copy')
    lock=work/'library.lock.json';common=['--package',app,'--package-entry',pkg['exports'][0],'--library-dir',library,'--core',ctx.root/CORE_REL,'--core-sha256',CORE_SHA]
    l=run(ctx.entry,['package-lock',*common,'--output',lock]);(work/'lock-receipt.json').write_bytes(can(l))
    r=run(ctx.entry,['check',*common,'--library-lock',lock]);(work/'check.json').write_bytes(can(r))
    ck=r['core'];need(ck['ok']and ck['checked_ir_serializable']and ck['independent_transport_verified']and ck['effect_mask']!=0 and ck['mode']=='interpreted'and ck['steps']==0,'E_SCOPE','actual existing host-capability static check; never pure/native or executed')
    ctx.verify();return ck
