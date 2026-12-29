#!/usr/bin/env python3
"""Closed C11 LP64 static callback values <-> ordinary managed Bind closures.
A C pointer is not a Bind closure ABI. Only known internal scalar callbacks
cross this source translation; no arbitrary pointers, host calls or signals.
"""
from __future__ import annotations
import argparse,hashlib,json,os,pathlib,re,sys,subprocess,tempfile
from pycparser import c_ast,CParser
HERE=pathlib.Path(__file__).resolve().parent
for p in (HERE/'declare.py',HERE.parent/'bind-c-function-types/declare.py'):
    if p.is_file():sys.path.insert(0,str(p.parent));break
import declare as decl
for p in (HERE/'inspect_cpp.py',HERE.parent/'bind-cpp-semantic-v27/inspect_cpp.py'):
    if p.is_file():sys.path.insert(0,str(p.parent));break
import inspect_cpp as gcc_helpers
from inspect_cpp import command,bounded as checked_input,Refusal as DumpError
CORE_SHA='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
GCC='/usr/bin/gcc';ABI='lp64-signed-char'
PROFILE='c-lp64-closed-callback-v1'
class Reject(Exception):
    def __init__(self,code,message):self.code=code;super().__init__(message)
def need(v,code,msg):
    if not v:raise Reject(code,msg)
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
LONG=decl.scalar(['long'],ABI);INT=decl.scalar(['int'],ABI)
BOOL={'kind':'condition'}
def name(v):
    need(isinstance(v,str)and re.fullmatch('[A-Za-z_][A-Za-z_0-9]*',v)and not v.startswith('__'),'E_IDENTITY','ordinary declared identifier required');return v
def callback(t):return isinstance(t,dict)and t.get('kind')=='foreign_function_ref'
def callback_sig(t):
    need(callback(t),'E_TYPE','known callback reference required');s=t['signature']
    need(s['kind']=='c_function_signature' and s['calling_convention']=='c' and s['prototype'] is True and s['returns']==LONG and len(s['parameters'])<=8 and all(v==LONG for v in s['parameters']),'E_UNSUPPORTED','only fixed signed-long callback arguments/return in closed profile')
    return s
def ty(t):
    if t==LONG:return 'i64'
    if callback(t):
        s=callback_sig(t);tid=decl.type_id(s)
        return {'closure':{'params':{tid+'/port/'+str(i):'i64'for i in range(len(s['parameters']))},'returns':'i64'}}
    raise Reject('E_TYPE','ordinary closed scalar or typed static callback only')
def ref(i):return {'op':'ref','id':i}
def const(v):
    need(type(v)is int and -(1<<63)<=v<(1<<63),'E_UB','signed long constant outside defined range')
    return {'op':'const','value':v}
def end(x):return {'op':'end','value':x}
def call(f,args):return {'op':'call','target':f,'args':args}
def output_type(d,t):return ty(t)
def read(p,cap=4*1024*1024):
    b=checked_input(p,cap);return json.loads(b,object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(Reject('E_SCHEMA','nonfinite JSON'))),b
def unique(pairs):
    d={}
    for k,v in pairs:need(k not in d,'E_SCHEMA','duplicate JSON key');d[k]=v
    return d
def compiler(raw):
    need(b'#'not in raw and b'\x00'not in raw and len(raw)<=128*1024,'E_UNSUPPORTED','closed C11 snippet only; no directives, external includes or embedded NUL')
    # Use actual GCC frontend as independent type/prototype check and its
    # preprocessor solely to remove comments; no host code execution.
    with tempfile.TemporaryDirectory(prefix='bind-c-callback-')as td:
        p=pathlib.Path(td);src=p/'unit.c';src.write_bytes(raw)
        rc,o,err=command([GCC,'--version'],p);version=o.decode('utf-8','replace').splitlines()[0]
        need(rc==0 and '14.2.0'in version,'E_ENGINE','exact GCC14.2 C profile required')
        rc,o,err=command([GCC,'-dumpmachine'],p);need(rc==0 and o.strip()==b'x86_64-linux-gnu','E_ENGINE','exact GCC x86_64-linux-gnu required')
        rc,o,err=command([GCC,'-dM','-E','-x','c','/dev/null'],p)
        for macro,v in [('__SIZEOF_LONG__','8'),('__SIZEOF_POINTER__','8'),('__SIZEOF_INT__','4'),('__CHAR_BIT__','8')]:
            need(rc==0 and re.search(rb'^#define '+macro.encode()+rb' '+v.encode()+rb'$',o,re.M),'E_ABI','actual compiler LP64 differs')
        rc,o,err=command([GCC,'-std=c11','-pedantic-errors','-Werror=incompatible-pointer-types','-Werror=int-conversion','-Werror=implicit-function-declaration','-Werror=return-type','-Werror=cast-function-type','-fsyntax-only','unit.c'],p)
        need(rc==0,'E_C_CHECK','actual GCC rejected: '+err.decode('utf-8','replace')[:1800])
        rc,o,err=command([GCC,'-std=c11','-E','-P','unit.c'],p);need(rc==0 and len(o)<=512*1024,'E_C_CHECK','GCC preprocessing failed')
    try:tree=CParser().parse(o.decode('utf-8'))
    except Exception as ex:raise Reject('E_C_AST','actual pycparser cannot represent closed C source: '+str(ex))from ex
    return tree,{'driver':version,'target':'x86_64-linux-gnu','abi':ABI,'driver_sha256':sha(pathlib.Path(GCC).read_bytes()),'preprocessed_sha256':sha(o),'syntax_check':'strict GCC C11 compatible prototype and pointer diagnostics'}
def signature(n,resolver):
    try:s=resolver.resolve(n)
    except decl.Reject as e:raise Reject(e.code,str(e))from e
    return s
def ctype_sig(s):
    need(s['kind']=='c_function_signature'and all(p==LONG or callback(p)for p in s['parameters'])and (s['returns']==LONG or callback(s['returns'])),'E_UNSUPPORTED','ordinary functions only signed long and closed callback reference types')
    for p in [*s['parameters'],s['returns']]:ty(p)
    need(len(s['parameters'])<=8,'E_RESOURCE','bounded function arity')
    return s
def params_ast(n,s):
    ps=n.type.args.params
    if not s['parameters']:
        need(len(ps)==1 and isinstance(ps[0],c_ast.Typename),'E_TYPE','empty parameter list must be explicit void');return []
    need(len(ps)==len(s['parameters'])and all(isinstance(x,c_ast.Decl)and x.name for x in ps),'E_TYPE','named complete parameter definition required')
    return [name(x.name)for x in ps]
class Importer:
    def __init__(self,tree,ns,entry):
        self.ns=ns;self.entry=entry;self.resolver=decl.Parser(ABI,ns);self.functions={};self.defs={};self.adapters={};self.edges={};self.events=[]
        declarations={}
        for n in tree.ext:
            if isinstance(n,c_ast.Typedef):
                nm=name(n.name);need(nm not in self.resolver.alias,'E_TYPE','duplicate typedef')
                t=signature(n.type,self.resolver);need(callback(t),'E_UNSUPPORTED','only callback-pointer typedef declarations')
                callback_sig(t);self.resolver.alias[nm]=t;continue
            node=n.decl if isinstance(n,c_ast.FuncDef)else n
            need(isinstance(node,c_ast.Decl)and isinstance(node.type,c_ast.FuncDecl)and node.init is None,'E_UNSUPPORTED','no global/static objects or arbitrary declarations')
            nm=name(node.name);need(set(node.storage)<= {'static','extern'} and not('static'in node.storage and 'extern'in node.storage)and not node.funcspec and not node.quals,'E_UNSUPPORTED','ordinary internal or single scalar entry linkage only')
            storage='static'if 'static'in node.storage else 'external'
            s=ctype_sig(signature(node.type,self.resolver))
            if nm in declarations:need(declarations[nm]==(s,storage),'E_TYPE','conflicting actual C declarations')
            declarations[nm]=(s,storage)
            if isinstance(n,c_ast.FuncDef):
                need(nm not in self.functions,'E_IDENTITY','duplicate C definition')
                names=params_ast(node,s);fid='c::'+ns+'::'+nm
                need(len(set(names))==len(names),'E_IDENTITY','duplicate parameter name')
                ports=[{'PortID':fid+'/port/'+str(i),'position':i,'display_name':pn,'type':t,'TypeID':decl.type_id(t)}for i,(pn,t)in enumerate(zip(names,s['parameters']))]
                self.functions[nm]={'DefID':fid,'symbol':nm,'storage':storage,'signature':s,'ports':ports,'TypeID':decl.type_id(s),'returns':s['returns'],'canonical_c_declaration':decl.declare_type(s,nm)+';','locals':[]}
                self.defs[nm]=n
        need(set(self.functions)==set(declarations) and entry in self.functions and len(self.functions)<=128,'E_UNSUPPORTED','closed complete C definitions required')
        for nm,f in self.functions.items():
            need(f['storage']==('external'if nm==entry else 'static'),'E_SCOPE','only scalar entry external; all callback/utility definitions must be internal static')
        e=self.functions[entry]['signature'];need(e['returns']==LONG and all(t==LONG for t in e['parameters']),'E_SCOPE','external entry may not expose callback pointers')
        self.edges={f['DefID']:set()for f in self.functions.values()}
    def adapter(self,nm,t):
        need(nm in self.functions and nm!=self.entry,'E_UNAUTHORIZED','unknown or externally exposed callback target')
        f=self.functions[nm];s=callback_sig(t)
        need(f['storage']=='static'and f['signature']==s,'E_TYPE','callback function signature is not exact')
        aid='c::'+self.ns+'::callback-adapter::'+sha(can({'DefID':f['DefID'],'signature':s}))
        if aid not in self.adapters:
            tid=decl.type_id(s);ports=[tid+'/port/'+str(i)for i in range(len(s['parameters']))]
            body=[end(call(f['DefID'],[{'port':p['PortID'],'value':ref(q)}for p,q in zip(f['ports'],ports)]))]
            self.adapters[aid]={'target_DefID':f['DefID'],'target_symbol':nm,'signature':s,'TypeID':tid,'closure_type':ty(t),'definition':{'params':{p:'i64'for p in ports},'returns':'i64','body':body}}
        self.edges[self.cur['DefID']].add(f['DefID'])
        self.events.append({'owner_DefID':self.cur['DefID'],'kind':'known_callback_value','target_DefID':f['DefID'],'adapter_DefID':aid,'callback_TypeID':decl.type_id(s)})
        return {'op':'closure','target':aid,'captures':[]},t,True
    def coerce(self,x,t,want):
        if t==want:return x,t
        # Decimal C int literal can be widened to long exactly. No other
        # implicit integer rank changes or pointer coercions.
        if t==INT and want==LONG and x.get('op')=='const':return x,LONG
        raise Reject('E_TYPE','C value or callback signature mismatch')
    def expr(self,n,want=None,depth=0):
        need(depth<=96,'E_RESOURCE','expression depth')
        if isinstance(n,c_ast.ID):
            if n.name in self.env:
                id,t=self.env[n.name];x=ref(id);trap=False
            elif n.name in self.functions and callback(want):
                return self.adapter(n.name,want)
            else:raise Reject('E_UNAUTHORIZED','unknown/nonvalue C identifier '+n.name)
        elif isinstance(n,c_ast.UnaryOp) and n.op=='&' and isinstance(n.expr,c_ast.ID):
            need(callback(want),'E_TYPE','function address requires explicit callback type')
            return self.adapter(n.expr.name,want)
        elif isinstance(n,c_ast.Constant):
            m=re.fullmatch(r'(0|[1-9][0-9]*)([lL]?)',n.value);need(m is not None,'E_UNSUPPORTED','only decimal int/long literals')
            v=int(m[1]);t=LONG if m[2]else INT
            need(v<=(1<<63)-1 if t==LONG else v<=(1<<31)-1,'E_UNSUPPORTED','literal requires unsupported C rank')
            x=const(v);trap=False
        elif isinstance(n,c_ast.UnaryOp)and n.op=='-'and isinstance(n.expr,c_ast.Constant):
            x,t,trap=self.expr(n.expr,None,depth+1);x=const(-x['value'])
        elif isinstance(n,c_ast.BinaryOp):
            op=n.op;need(op in ('+','-','*','==','!=','<','<=','>','>=','&&','||'),'E_UNSUPPORTED','unsupported C operator '+op)
            if op in ('&&','||'):
                a,at=self.cond(n.left,depth+1);b,bt=self.cond(n.right,depth+1);x={'op':'prim','name':'and'if op=='&&'else 'or','args':[a,b]};t=BOOL;trap=at or bt
            else:
                a,at,ap=self.expr(n.left,None,depth+1);b,bt,bp=self.expr(n.right,None,depth+1)
                need(not(ap and bp),'E_ORDER','C unsequenced operands contain multiple potentially abrupt evaluations')
                need(at in (LONG,INT) and bt in (LONG,INT) and LONG in (at,bt),'E_TYPE','only exact long arithmetic/comparison with permitted int literal widening')
                a,at=self.coerce(a,at,LONG);b,bt=self.coerce(b,bt,LONG)
                nameop={'+':'add','-':'sub','*':'mul','==':'eq','!=':'ne','<':'lt','<=':'le','>':'gt','>=':'ge'}[op]
                x={'op':'prim','name':nameop,'args':[a,b]};t=LONG if op in ('+','-','*')else BOOL;trap=ap or bp or t==LONG
        elif isinstance(n,c_ast.FuncCall):
            callee=n.name
            if isinstance(callee,c_ast.UnaryOp)and callee.op=='*':callee=callee.expr
            need(isinstance(callee,c_ast.ID),'E_UNSUPPORTED','callback call must be direct declared function or typed pointer binding')
            nm=callee.name
            if nm in self.env:
                id,t0=self.env[nm];s=callback_sig(t0);ps=[decl.type_id(s)+'/port/'+str(i)for i in range(len(s['parameters']))];target=ref(id);kind='invoke'
            else:
                need(nm in self.functions,'E_UNAUTHORIZED','external/undeclared call target '+nm)
                f=self.functions[nm];s=f['signature'];ps=[p['PortID']for p in f['ports']];target=f['DefID'];kind='call';self.edges[self.cur['DefID']].add(target)
            nr=[]if n.args is None else n.args.exprs
            need(len(nr)==len(ps),'E_TYPE','C arguments must match exact prototype')
            vals=[self.expr(a,t,depth+1)for a,t in zip(nr,s['parameters'])]
            need(sum(z[2]for z in vals)<=1,'E_ORDER','C unsequenced arguments contain multiple potentially abrupt evaluations; bind ordered locals')
            for z,w in zip(vals,s['parameters']):need(z[1]==w,'E_TYPE','exact call argument type differs')
            es=[{'port':p,'value':q[0]}for p,q in zip(ps,vals)]
            x={'op':'invoke','value':target,'args':es}if kind=='invoke'else call(target,es)
            t=s['returns'];trap=True
            self.events.append({'owner_DefID':self.cur['DefID'],'kind':kind,'callback_TypeID':decl.type_id(s)if kind=='invoke'else None,'target_binding':id if kind=='invoke'else None,'target_DefID':target if kind=='call'else None})
        else:raise Reject('E_UNSUPPORTED','unadmitted C AST expression '+type(n).__name__)
        if want is not None:x,t=self.coerce(x,t,want)
        return x,t,trap
    def cond(self,n,depth=0):
        if isinstance(n,c_ast.UnaryOp)and n.op=='!':
            x,trap=self.cond(n.expr,depth+1);return {'op':'prim','name':'not','args':[x]},trap
        x,t,trap=self.expr(n,None,depth+1)
        if t==BOOL:return x,trap
        x,t=self.coerce(x,t,LONG);return {'op':'prim','name':'ne','args':[x,const(0)]},trap
    def stmts(self,n,allow_decl=True,depth=0):
        need(depth<=96,'E_RESOURCE','statement depth')
        if isinstance(n,c_ast.Compound):
            out=[];closed=False
            for s in n.block_items or []:
                need(not closed,'E_UNSUPPORTED','unreachable statement after complete return')
                rows,closed=self.stmts(s,allow_decl,depth+1);out.extend(rows)
            return out,closed
        if isinstance(n,c_ast.Decl):
            need(allow_decl and not n.storage and not n.quals and n.init is not None,'E_UNSUPPORTED','only initialized top-level automatic local bindings')
            nm=name(n.name);need(nm not in self.env and nm not in self.functions,'E_IDENTITY','shadowed or repeated binding not admitted')
            t=signature(n.type,self.resolver);ty(t);x,k,_=self.expr(n.init,t);id=self.cur['DefID']+'/local/'+str(len(self.cur['locals']))
            self.cur['locals'].append({'LocalID':id,'position':len(self.cur['locals']),'display_name':nm,'type':t,'TypeID':decl.type_id(t)})
            self.env[nm]=(id,t);return [{'op':'bind','target':id,'value':x}],False
        if isinstance(n,c_ast.Assignment):
            need(n.op=='='and isinstance(n.lvalue,c_ast.ID)and n.lvalue.name in self.env,'E_UNSUPPORTED','only direct local/parameter assignment')
            id,t=self.env[n.lvalue.name];x,k,_=self.expr(n.rvalue,t);return [{'op':'bind','target':id,'value':x}],False
        if isinstance(n,c_ast.Return):
            need(n.expr is not None,'E_TYPE','exact value return required');x,k,_=self.expr(n.expr,self.cur['returns']);return [end(x)],True
        if isinstance(n,c_ast.If):
            x,_=self.cond(n.cond);a,at=self.stmts(n.iftrue,False,depth+1);b,bt=self.stmts(n.iffalse,False,depth+1)if n.iffalse else ([],False)
            r={'op':'activate','mode':'once','cond':x,'body':a}
            if n.iffalse:r['else']=b
            return [r],at and bt
        raise Reject('E_UNSUPPORTED','unadmitted C AST statement '+type(n).__name__)
    def lower(self):
        defs={}
        for nm,f in self.functions.items():
            self.cur=f;self.env={p['display_name']:(p['PortID'],p['type'])for p in f['ports']}
            # All declaration names must not shadow an actual function.
            need(not set(self.env)&set(self.functions),'E_IDENTITY','parameter shadows C function identity')
            body,closed=self.stmts(self.defs[nm].body)
            need(closed,'E_UNSUPPORTED','not all admitted paths return')
            defs[f['DefID']]={'params':{p['PortID']:ty(p['type'])for p in f['ports']},'returns':ty(f['returns']),'body':body}
        seen=set();active=set()
        def visit(f):
            need(f not in active,'E_UNSUPPORTED','closed callback/direct reference graph cycle')
            if f in seen:return
            active.add(f)
            for q in self.edges[f]:visit(q)
            active.remove(f);seen.add(f)
        for f in self.edges:visit(f)
        need(self.adapters and any(e['kind']=='invoke'for e in self.events),'E_UNSUPPORTED','explicit known callback values and invocations required')
        defs.update({k:v['definition']for k,v in self.adapters.items()})
        return {'schema':1,'entry':self.functions[self.entry]['DefID'],'defs':defs}
def execute(source,ns,entry,core,core_sha):
    need(sha(pathlib.Path(decl.__file__).read_bytes())=='856f3f78e4105bb062367e1a63021cf1e2476692be07ed3cbd9b222dd3d8a5cf' and sha(pathlib.Path(gcc_helpers.__file__).read_bytes())=='dfdc9af263fbe5e428d4c954eab994cfdc8b5ee8db735209994948c7a4e45043','E_ENGINE','exact existing declaration AST/compiler helper required')
    raw=checked_input(source,128*1024);tree,compiler_ev=compiler(raw)
    imp=Importer(tree,ns,entry);g=imp.lower()
    need(core_sha==CORE_SHA and sha(checked_input(core,64*1024*1024))==core_sha,'E_PIN','exact checked Bind core required')
    with tempfile.TemporaryDirectory(prefix='bind-callback-check-')as td:
        p=pathlib.Path(td)/'source.json';p.write_bytes(can(g));checks={}
        for f in sorted(g['defs']):
            r=subprocess.run([str(core),'check',str(p),'--entry',f,'--expect-source-sha',sha(can(g))],capture_output=True,timeout=60);x=json.loads(r.stdout)
            need(r.returncode==0 and x.get('ok')and x.get('independent_transport_verified')and x.get('checked_ir_serializable'),'E_CHECK','actual core independent source check refused: '+str(x)[:700]);checks[f]=x
        r=subprocess.run([str(core),'translate',str(p),'--expect-source-sha',sha(can(g))],capture_output=True,timeout=60);tr=json.loads(r.stdout)
        need(r.returncode==0 and tr.get('ok'),'E_CHECK','actual checked transport unavailable')
        ir=can(tr['ir']);need(sha(ir)==tr['checked_ir_sha256'],'E_CHECK','checked IR hash differs');p=pathlib.Path(td)/'checked.json';p.write_bytes(ir)
        for f in sorted(g['defs']):
            r=subprocess.run([str(core),'check-ir',str(p),'--entry',f,'--expect-ir-sha',sha(ir)],capture_output=True,timeout=60);j=json.loads(r.stdout)
            need(r.returncode==0 and j.get('ok')and j.get('independent_transport_verified'),'E_CHECK','actual serialized IR readback refused');checks[f]['independent_readback_sha256']=j['checked_ir_sha256']
    need(sha(checked_input(source,128*1024))==sha(raw)and sha(checked_input(core,64*1024*1024))==core_sha and sha(pathlib.Path(GCC).read_bytes())==compiler_ev['driver_sha256'],'E_PIN','source/compiler/core changed')
    m={'schema':'bind-c-closed-callback-v1','profile':PROFILE,'namespace':ns,'entry_symbol':entry,'source_raw_sha256':sha(raw),'program_source_sha256':sha(can(g)),'compiler':compiler_ev,'checked_core_sha256':core_sha,'functions':imp.functions,'adapters':imp.adapters,'actual_ast_sites':imp.events,'checks':checks,
       'callback_contract':'closed managed Bind closure of exact c_function_signature via generated stable no-capture adapters; no raw C function pointer ABI, no OS signal, no arbitrary external callback, scalar external entry only',
       'undefined_domain':'checked signed-long arithmetic add/sub/mul; known pointer targets only; native C execution requires GCC UBSan; no native resource/effect equivalence'}
    return g,m,tr
def main():
    a=argparse.ArgumentParser();a.add_argument('--source',required=True,type=pathlib.Path);a.add_argument('--namespace',required=True);a.add_argument('--entry',required=True);a.add_argument('--core',required=True,type=pathlib.Path);a.add_argument('--core-sha256',required=True);a.add_argument('--expect-input-sha256');a.add_argument('--output',required=True,type=pathlib.Path);p=a.parse_args()
    need(re.fullmatch('[A-Za-z0-9_.-]{1,128}',p.namespace)and name(p.entry),'E_INPUT','explicit namespace and scalar C entry')
    need(not os.path.lexists(p.output)and p.output.parent.is_dir(),'E_OUTPUT','new output directory only')
    need(p.expect_input_sha256 is None or p.expect_input_sha256==sha(checked_input(p.source,128*1024)),'E_PIN','requested raw input differs')
    g,m,tr=execute(p.source,p.namespace,p.entry,p.core,p.core_sha256)
    need(p.expect_input_sha256 is None or p.expect_input_sha256==m['source_raw_sha256'],'E_PIN','raw C source changed')
    p.output.mkdir()
    for n,x in [('source.json',g),('map.json',m),('translation-receipt.json',tr)]:(p.output/n).write_bytes(can(x)+b'\n')
    (p.output/'checked-ir.json').write_bytes(can(tr['ir']))
    print(json.dumps({'ok':True,'source_sha256':m['program_source_sha256'],'functions':len(m['functions']),'adapters':len(m['adapters']),'scope':m['callback_contract']}))
if __name__=='__main__':
    try:main()
    except (Reject,DumpError)as e:print(json.dumps({'ok':False,'code':e.code,'error':str(e)}));sys.exit(1)
    except (ValueError,OSError,KeyError,TypeError,IndexError,RecursionError,subprocess.TimeoutExpired)as e:print(json.dumps({'ok':False,'code':'E_INPUT','error':str(e)}));sys.exit(1)
