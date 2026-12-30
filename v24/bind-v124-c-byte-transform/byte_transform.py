"""Candidate only: strict C semantic-AST -> ordinary Bind immutable byte list.
Run only with existing pinned closed C frontend on module search path.
No native code, approval, or original C execution is done by this module.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import structured_switch as C

U8={'kind':'int','bits':8,'signed':False}
U64={'kind':'int','bits':64,'signed':False}
L={'list':U8}
SCHEMA='bind-c-byte-transform-contract-v1'
ORIGIN='bind-c-byte-transform-origin-v1'
def require(ok, msg, code='E_C_SCOPE'):
    C.need(ok,code,msg)
def trim(c):
    while C.k(c) in ('UnexposedExpr','ParenExpr'):
        a=C.children(c)
        require(len(a)==1 and C.exact(C.UNQUAL(C.canonical(C.ctype(c))))==C.exact(C.UNQUAL(C.canonical(C.ctype(a[0])))),
                'only value-preserving AST wrappers','E_C_TYPE')
        c=a[0]
    return c
def kind(c, name):return C.k(trim(c))==name
def t(c):return C.exact(C.UNQUAL(C.canonical(C.ctype(c))))
def ref(c, declaration):
    c=trim(c)
    return C.k(c)=='DeclRefExpr' and C.uid(C.ref(c))==C.uid(declaration)
def binary(c, op):
    c=trim(c); a=C.children(c)
    require(C.k(c)=='BinaryOperator' and C.text(C.BINT(C.BIN(c)))==op and len(a)==2,'expected actual binary '+op)
    return a
def literal(c, typ, value=None):
    c=trim(c); require(C.k(c)=='IntegerLiteral' and t(c)==typ,'exact typed C integer literal','E_C_TYPE')
    x=C.cv(c)
    require(value is None or x==value,'required counter value')
    return x
def byte_const(x):return {'op':'const_int','type':U8,'bits_hex':format(x,'02x')}
def word_const(x):return {'op':'const_int','type':U64,'bits_hex':format(x,'016x')}
def check_param(c, pointer=None):
    typ=C.canonical(C.ctype(c))
    require(not C.VOL(typ) and not C.CONST(typ),'unqualified parameter object','E_C_TYPE')
    if pointer is None:
        require(C.exact(typ)=='long' and C.SIZE(typ)==8,'LP64 length','E_C_TYPE');return
    require(C.text(C.KIND(typ.kind))=='Pointer' and C.SIZE(typ)==8,'actual LP64 pointer','E_C_TYPE')
    pointee=C.POINTER(typ)
    require(C.exact(C.UNQUAL(pointee))=='unsigned char' and C.SIZE(pointee)==1 and not C.VOL(pointee)
            and bool(C.CONST(pointee))==pointer,'exact const input/mutable byte output','E_C_TYPE')
def contract(path, contract_path):
    p=Path(path);w=Path(contract_path)
    require(p.is_file() and not p.is_symlink() and w.is_file() and not w.is_symlink(),'regular explicit source/contract','E_PIN')
    b=p.read_bytes(); raw=w.read_bytes()
    require(0<len(b)<=16384 and 0<len(raw)<=8192,'bounded source and contract','E_RESOURCE')
    def pairs(xs):
        d={}
        for k,v in xs:
            require(k not in d,'duplicate contract key','E_INPUT');d[k]=v
        return d
    a=json.loads(raw,object_pairs_hook=pairs)
    expect={'schema':SCHEMA,'source_sha256':C.h(b),'symbol':a.get('symbol'),'namespace':a.get('namespace'),
            'abi':'lp64-signed-char','dialect':'c11','input_extent_max':1024,
            'output_extent_at_least_input_extent':True,'nonempty_spans_disjoint':True,
            'caller_memory_valid_and_stable':True,'no_concurrent_observation':True,
            'argument_roles':['input','length','output'],'result_role':'initialized_prefix_length'}
    require(C.can(a)==C.can(expect),'exact explicit bounded output contract and source lock','E_INPUT')
    C.ident(a['symbol']);C.ident(a['namespace'])
    require(not any(z in b for z in (b'#',b'\\',b'%:',b'\x00',b'\r',b'??/')),'closed source, no preprocessing')
    b.decode('utf8');return b,raw,a

class Frontend:
    def __init__(self, c, witness):
        self.c=c;self.w=witness
        require(C.k(c)=='FunctionDecl' and C.DEF(c) and C.LINK(c)==4 and C.nm(c)==witness['symbol'],'one actual external function')
        ft=C.canonical(C.ctype(c))
        require(C.text(C.KIND(ft.kind))=='FunctionProto' and C.CONV(ft)==1 and not C.VAR(ft)
                and C.nargs(c)==3 and C.NARGS_T(ft)==3 and C.exact(C.canonical(C.result(c)))=='long'
                and C.SIZE(C.result(c))==8,'exact ordinary C LP64 prototype','E_C_ABI')
        self.inp,self.n,self.out=[C.arg(c,i) for i in range(3)]
        check_param(self.inp,True);check_param(self.n);check_param(self.out,False)
        a=C.children(c)
        require(len(a)==4 and [C.k(q) for q in a]==['ParmDecl']*3+['CompoundStmt'],'no attribute or extra AST child')
        st=C.children(a[-1]);require(len(st) in (3,4),'two scalar initializers, one scan loop and terminal return')
        ds=[]
        for x in st[:-2]:
            require(C.k(x)=='DeclStmt','counter declaration only');ds.extend(C.children(x))
        require(len(ds)==2,'exact two counter declarations')
        self.writer,self.index=ds
        for d in ds:self.local(d,'long',0)
        self.names=[C.nm(d) for d in [self.inp,self.n,self.out,*ds]]
        require(len(set(self.names))==5,'distinct C declaration spellings')
        for name in self.names:C.ident(name)
        self.us=C.uid(c);require(bool(self.us) and C.text(C.mangle(c))==witness['symbol'],'actual function USR and C symbol')
        self.loop=st[-2];self.ret=st[-1]
    def local(self,d,typ,zero=None):
        require(C.k(d)=='VarDecl' and C.STORAGE(d)==1 and C.TLS(d)==0 and C.exact(C.canonical(C.ctype(d)))==typ
                and C.uid(d),'ordinary uniquely identified typed automatic local')
        a=C.children(d);require(len(a)==1,'single explicit local initializer')
        if zero is not None:literal(a[0],typ,zero)
        return a[0]
    def subscript(self,c,base,index):
        c=trim(c);a=C.children(c)
        require(C.k(c)=='ArraySubscriptExpr' and t(c)=='unsigned char' and len(a)==2 and ref(a[0],base)
                and ref(a[1],index),'only exact admitted pointer/local-index subscript')
    def advance(self,c,d):
        a,b=binary(c,'=');i,one=binary(b,'+')
        require(ref(a,d) and ref(i,d),'same private counter update identity');literal(one,'long',1)
    def byte(self,c):
        c=trim(c)
        if ref(c,self.b):return {'op':'cast_int','mode':'checked','to':U8,'value':C.refv('byte')}
        require(C.k(c)=='CStyleCastExpr' and t(c)=='unsigned char','exact byte local or explicit unsigned-byte constant','E_C_TYPE')
        a=C.children(c);require(len(a)==1,'ordinary byte cast');x=literal(a[0],'long')
        require(0<=x<=255,'literal fits exact u8','E_C_TYPE');return byte_const(x)
    def predicate(self,c):
        c=trim(c);a=C.children(c)
        require(C.k(c)=='BinaryOperator' and len(a)==2 and t(c)=='int','actual byte comparison')
        op=C.text(C.BINT(C.BIN(c)));require(op in ('==','!=','<','<=','>','>='),'ordinary comparison')
        left=trim(a[0]);children=C.children(left)
        require(C.k(left)=='CStyleCastExpr' and t(left)=='long' and len(children)==1 and ref(children[0],self.b),
                'explicit value-preserving byte widening')
        x=literal(a[1],'long')
        require(0<=x<=255,'comparison bound within byte domain')
        return {'op':'int_compare','operator':{'==':'eq','!=':'ne','<':'lt','<=':'le','>':'gt','>=':'ge'}[op],
                'args':[C.refv('byte'),word_const(x)]}
    def arm(self,c,depth=0):
        require(depth<=12 and C.k(c)=='CompoundStmt','bounded compound control arm')
        a=C.children(c)
        if not a:return [],0
        if len(a)==2 and C.k(a[0])=='BinaryOperator':
            left,right=binary(a[0],'=');self.subscript(left,self.out,self.writer);self.advance(a[1],self.writer)
            return [C.bind('out',C.prim('append',C.refv('out'),self.byte(right)))],1
        require(len(a)==1 and C.k(a[0])=='IfStmt','one structured conditional or adjacent append pair')
        cc=C.children(a[0]);require(len(cc) in (2,3),'ordinary if/else')
        yes,ny=self.arm(cc[1],depth+1);no,nn=self.arm(cc[2],depth+1) if len(cc)==3 else ([],0)
        return [{'op':'activate','mode':'once','cond':self.predicate(cc[0]),'body':yes,'else':no}],max(ny,nn)
    def lower(self):
        require(C.k(self.loop)=='WhileStmt','one ordinary while scan')
        a=C.children(self.loop);require(len(a)==2 and C.k(a[1])=='CompoundStmt','loop condition and body')
        i,n=binary(a[0],'<');require(ref(i,self.index) and ref(n,self.n),'bounded scan condition by exact declarations')
        rows=C.children(a[1]);require(len(rows)==3 and C.k(rows[0])=='DeclStmt','byte load, if, counter increment')
        d=C.children(rows[0]);require(len(d)==1,'one immediate byte declaration');self.b=d[0]
        x=self.local(self.b,'unsigned char');self.subscript(x,self.inp,self.index)
        self.names.append(C.ident(C.nm(self.b)));require(len(set(self.names))==6,'distinct local names')
        cond=rows[1];q=C.children(cond);require(C.k(cond)=='IfStmt' and len(q) in (2,3),'one filter condition')
        yes,ny=self.arm(q[1]);no,nn=self.arm(q[2]) if len(q)==3 else ([],0)
        require(max(ny,nn)==1,'at least one output path')
        self.advance(rows[2],self.index)
        r=C.children(self.ret);require(C.k(self.ret)=='ReturnStmt' and len(r)==1 and ref(r[0],self.writer),'return initialized prefix length only')
        body=[C.bind('out',{'op':'list','items':[]}),C.bind('i',C.const(0)),C.bind('n',C.prim('len',C.refv('input'))),
              {'op':'activate','mode':'keep','cond':C.prim('lt',C.refv('i'),C.refv('n')),
               'body':[C.bind('byte',{'op':'cast_int','mode':'checked','to':U64,'value':C.prim('get',C.refv('input'),C.refv('i'))}),
                       {'op':'activate','mode':'once','cond':self.predicate(q[0]),'body':yes,'else':no},
                       C.bind('i',C.prim('add',C.refv('i'),C.const(1)))]}, C.end(C.refv('out'))]
        return body

def import_source(source, witness, package, version):
    b,raw,w=contract(source,witness)
    require(C.re.fullmatch('[A-Za-z][A-Za-z0-9_.-]{0,127}',package) and C.re.fullmatch('[0-9][A-Za-z0-9_.-]{0,63}',version),'explicit ordinary package version')
    with TemporaryDirectory(prefix='bind-c-byte-transform-') as td:
        p=Path(td)/'input.c';p.write_bytes(b)
        with C.Translation(p) as tr:
            require(not tr.include_lock(),'no imported headers')
            a=C.children(C.root(tr.tu));require(len(a)==1 and C.location(a[0])['path']==str(p.resolve()),'exact single owned C function')
            f=Frontend(a[0],w);body=f.lower()
            ident='c_byte_transform_'+C.dig({'namespace':w['namespace'],'usr':f.us,'role':'byte-input-to-byte-output'})
            identity={'schema':ORIGIN,'namespace':w['namespace'],'usr':f.us,'symbol':w['symbol'],'DefID':ident,
                      'names':f.names,'roles':w['argument_roles'],'scope':'one immutable builder, bounded nonaliased C output success domain',
                      'actual_libclang_sha256':C.LIB_SHA,'actual_libclang_version':C.text(C.version())}
    require(contract(source,witness)==(b,raw,w),'source and witness changed','E_PIN')
    wire={'schema':'bind-standard-bundle-v0.1','entry':{'package':package,'version':version,'def':ident},
          'packages':[{'id':package,'version':version,'exports':[ident],
                       'defs':{ident:{'params':{'input':L},'returns':L,'body':body}}}],
          'types':{},'role_scope':[]}
    return wire,identity

def emit_and_reimport(wire, identity):
    """Render current body, validate separately parsed AST and exact wire identity.
    Caller supplies previously pinned origin identity, never an original body.
    Standard preflight and current-file/pin verification belong to CLI wrapper.
    """
    d=identity
    require(isinstance(d,dict) and d.get('schema')==ORIGIN and d.get('actual_libclang_sha256')==C.LIB_SHA,'exact origin kind','E_PIN')
    names=d.get('names');require(isinstance(names,list) and len(names)==6 and len(set(names))==6,'exact ABI names')
    inp,n,out,writer,i,b=[C.ident(x) for x in names];symbol=C.ident(d['symbol'])
    require(d['roles']==['input','length','output'],'exact original ABI role order')
    q=wire['entry'];ident=d['DefID']
    require(q['def']==ident and len(wire['packages'])==1 and list(wire['packages'][0]['defs'])==[ident],'one unchanged root identity')
    fn=wire['packages'][0]['defs'][ident];body=fn['body']
    require(fn['params']=={'input':L} and fn['returns']==L and len(body)==5,'exact byte span signature')
    loop=body[3];rows=loop['body'];require(loop['op']=='activate' and loop['mode']=='keep' and len(rows)==3,'ordinary one scan loop')
    def const_byte(v,ty,width):
        require(isinstance(v,dict) and v.get('op')=='const_int' and v.get('type')==ty and
                isinstance(v.get('bits_hex'),str) and C.re.fullmatch('[0-9a-f]{'+str(width)+'}',v['bits_hex']),
                'exact typed byte-domain literal')
        x=int(v['bits_hex'],16);require(0<=x<=255,'literal in original defined byte domain');return x
    def pred(v):
        cast=C.refv('byte')
        require(isinstance(v,dict) and v.get('op')=='int_compare' and v.get('operator') in ('eq','ne','lt','le','gt','ge')
                and isinstance(v.get('args'),list) and len(v['args'])==2 and v['args'][0]==cast,'exact widened byte predicate')
        op={'eq':'==','ne':'!=','lt':'<','le':'<=','gt':'>','ge':'>='}[v['operator']]
        return '(long)'+b+' '+op+' '+str(const_byte(v['args'][1],U64,16))+'L'
    def statement(v,indent,depth=0):
        require(depth<=12,'bounded current conditional structure')
        if v.get('op')=='activate' and v.get('mode')=='once':
            x=indent+'if ('+pred(v['cond'])+') {\n'+arm(v['body'],indent+'    ',depth+1)+indent+'}'
            if v.get('else'):x+=' else {\n'+arm(v['else'],indent+'    ',depth+1)+indent+'}'
            return x+'\n'
        a=v.get('value',{})
        require(v.get('op')=='bind' and v.get('target')=='out' and a.get('op')=='prim' and a.get('name')=='append'
                and isinstance(a.get('args'),list) and len(a['args'])==2 and a['args'][0]==C.refv('out'),
                'exact original builder append')
        x=a['args'][1]
        value=b if x=={'op':'cast_int','mode':'checked','to':U8,'value':C.refv('byte')} else '(unsigned char)'+str(const_byte(x,U8,2))+'L'
        return indent+out+'['+writer+'] = '+value+';\n'+indent+writer+' = '+writer+' + 1L;\n'
    def arm(values,indent,depth=0):
        require(isinstance(values,list) and len(values)<=1,'one append or conditional per path')
        return ''.join(statement(v,indent,depth) for v in values)
    require(rows[1].get('op')=='activate' and rows[1].get('mode')=='once','one filter condition')
    result=('long '+symbol+'(const unsigned char *'+inp+', long '+n+', unsigned char *'+out+') {\n'
            +'    long '+writer+' = 0L;\n    long '+i+' = 0L;\n    while ('+i+' < '+n+') {\n'
            +'        unsigned char '+b+' = '+inp+'['+i+'];\n'+statement(rows[1],'        ')
            +'        '+i+' = '+i+' + 1L;\n    }\n    return '+writer+';\n}\n').encode()
    w={'schema':SCHEMA,'source_sha256':C.h(result),'symbol':symbol,'namespace':d['namespace'],
       'abi':'lp64-signed-char','dialect':'c11','input_extent_max':1024,'output_extent_at_least_input_extent':True,
       'nonempty_spans_disjoint':True,'caller_memory_valid_and_stable':True,'no_concurrent_observation':True,
       'argument_roles':['input','length','output'],'result_role':'initialized_prefix_length'}
    wr=C.can(w)
    with TemporaryDirectory(prefix='bind-c-byte-transform-inverse-') as tmp:
        p=Path(tmp)/'generated.c';p.write_bytes(result);m=Path(tmp)/'contract.json';m.write_bytes(wr)
        again,actual=import_source(p,m,q['package'],q['version'])
    require(C.can(again)==C.can(wire) and C.can(actual)==C.can(identity),
            'actual official C AST reimport is not identical to current ordinary authority','E_ROUNDTRIP')
    return result,wr
