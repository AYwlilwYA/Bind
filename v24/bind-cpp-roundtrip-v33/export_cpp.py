#!/usr/bin/env python3
"""Exact-origin ordinary Bind -> finite C++ projection, verified by real GCC reimport."""
from __future__ import annotations
import argparse,hashlib,json,os,pathlib,re,sys,tempfile,subprocess
HERE=pathlib.Path(__file__).resolve().parent
MODULE_SHA='4d8b3dbeda7638e0427dd93cc23ded90075a82ab05e7399a84823ad4491bbbcf'
CORE_SHA='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
class Reject(Exception):
    def __init__(self,code,message):self.code=code;super().__init__(message)
def need(x,code,msg):
    if not x:raise Reject(code,msg)
def can(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    d={}
    for k,v in pairs:
        need(k not in d,'E_SCHEMA','duplicate JSON key');d[k]=v
    return d
def read(p,limit=4*1024*1024):
    need(p.is_file() and not p.is_symlink() and p.stat().st_size<=limit,'E_INPUT','bounded regular file required');b=p.read_bytes();need(len(b)<=limit,'E_RESOURCE','input too large')
    return json.loads(b,object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(Reject('E_SCHEMA','non-finite JSON'))),b
def fields(v,required,optional=()):
    need(isinstance(v,dict) and set(required)<=set(v)<=set(required)|set(optional),'E_UNSUPPORTED','unknown or missing ordinary graph/descriptor fields')
def ident(s):
    need(isinstance(s,str) and re.fullmatch('[A-Za-z_][A-Za-z_0-9]*',s) is not None,'E_IDENTITY','nonordinary C++ identifier');return s
def fqn(s):return [ident(x) for x in s.split('::')]
TYPES={'bool':('bool',''), 'int':('i32',''), 'long int':('i64','L'), 'long long int':('i64','LL')}
RANK={'bool':0,'int':1,'long int':2,'long long int':3}
def ctype(d):
    need(isinstance(d,dict) and d.get('kind')=='scalar' and d.get('cpp_type')in TYPES,'E_UNSUPPORTED','only prior signed concrete int/long/long long/bool C++ types')
    t=d['cpp_type'];p=TYPES[t][0]
    expected={'kind':'scalar','cpp_type':t,'bind_value_type':p}
    if p!='bool':expected.update(bits=int(p[1:]),signed=True)
    need(d==expected,'E_IDENTITY','prior scalar descriptor differs')
    return t
def btype(t):
    p=TYPES[t][0];return 'bool' if p=='bool' else {'kind':'int','bits':int(p[1:]),'signed':True}
def physical(t):
    if t=='bool':return 'bool'
    need(t in ({'kind':'int','bits':32,'signed':True},{'kind':'int','bits':64,'signed':True}),'E_UNSUPPORTED','fixed signed i32/i64 only')
    return 'i'+str(t['bits'])
def compat(a,b):return TYPES[a][0]==TYPES[b][0]
def literal_node(x):
    fields(x,('op','type','bits_hex'))
    p=physical(x['type']);need(p in ('i32','i64'),'E_TYPE','integer literal type');n=int(p[1:]);s=x['bits_hex']
    need(isinstance(s,str) and re.fullmatch('[0-9a-f]{'+str(n//4)+'}',s),'E_TYPE','exact integer bit literal required')
    i=int(s,16);return i-(1<<n)if i&(1<<(n-1))else i,p
def literal(v,t):
    p=TYPES[t][0];n=int(p[1:]);need(0<=v<(1<<(n-1)),'E_UNSUPPORTED','negative/minimum literal requires exact non-folding source spelling')
    return str(v)+TYPES[t][1]
def choose(p,preferred=None):
    if preferred and TYPES[preferred][0]==p:return preferred
    return {'bool':'bool','i32':'int','i64':'long int'}[p]
def same_width_cast(text,t,want):
    need(compat(t,want),'E_TYPE','C++ projection cannot invent numeric conversions')
    return text if t==want else '(('+want+')('+text+'))'
class Projector:
    def __init__(self,g,base,m):
        self.g=g;self.base=base;self.m=m;fields(g,('schema','entry','defs'));fields(base,('schema','entry','defs'))
        need(type(g['schema'])is int and g['schema']==base['schema']==1,'E_UNSUPPORTED','ordinary schema1 graph only')
        need(m.get('schema')=='bind-cpp-executable-v1' and m.get('program_source_sha256')==sha(can(base)) and m.get('checked_core_sha256')==CORE_SHA,'E_PIN','prior map does not identify exact base ordinary source/core')
        d=m['descriptor'];self.ns=d['namespace'];need(re.fullmatch('[A-Za-z0-9_.-]{1,128}',self.ns),'E_IDENTITY','stable original identity namespace')
        self.ds={**d['functions'],**d['template_instances']};self.prim=d['template_primaries']
        need(self.ds and set(self.ds)==set(g['defs'])==set(base['defs']) and g['entry'] in self.ds,'E_SCOPE','definition additions/removals or unknown entry require a new explicit identity mapping')
        need(set(m['checks'])==set(self.ds) and d['unmapped']==[],'E_PIN','incomplete concrete source mapping')
        self.sig={};self.templ={};self.primary_used={};self.edges={k:set()for k in self.ds};self.symbols={}
        for k,x in self.ds.items():
            need(x['DefID']==k and x['kind'] in ('overload','template_instance'),'E_IDENTITY','prior definition identity differs')
            q=x['qualified_name'];fqn(q);s=x['signature'];need(s['kind']=='cpp_free_function_signature' and s['calling_convention']=='cpp','E_IDENTITY','not free C++ signature')
            e=x['definition_evidence'];sym=e['compiler_mangled_symbol'];need(re.fullmatch('_Z[A-Za-z0-9_]+',sym) and sym not in self.symbols,'E_IDENTITY','invalid/duplicate actual compiler symbol')
            identity={'qualified_name':q,'signature':s}if x['kind']=='overload'else {'compiler_mangled_symbol':sym,'signature':s}
            need(k=='cpp::'+self.ns+'::'+x['kind']+'::'+sha(can(identity)),'E_IDENTITY','explicit semantic DefID does not match descriptor')
            need(x['TypeID']=='cpp-type:'+sha(can(s)) and x['returns']==s['returns'],'E_IDENTITY','prior function TypeID differs')
            types=list(map(ctype,s['parameters']));rt=ctype(s['returns']);need(len(x['ports'])==len(types)<=8,'E_UNSUPPORTED','bounded complete ports')
            params={}
            for i,p in enumerate(x['ports']):
                need(p['position']==i and p['PortID']==k+'/port/'+str(i) and p['type']==s['parameters'][i] and p['TypeID']=='cpp-type:'+sha(can(p['type'])),'E_IDENTITY','prior PortID/type differs')
                params[p['PortID']]=(f'p{i}',types[i])
            for graph in (g,base):
                y=graph['defs'][k];fields(y,('params','returns','body'))
                need(y['params']=={p:btype(t)for p,(_,t)in params.items()} and y['returns']==btype(rt),'E_SCOPE','signature edit requires explicit new C++ mapping')
            c=m['checks'][k];need(c.get('ok') and c.get('source_sha256')==m['program_source_sha256'] and c.get('independent_transport_verified'),'E_PIN','prior exact source check evidence missing')
            self.sig[k]=(params,rt);self.symbols[sym]=k
        for k,x in self.ds.items():
            if x['kind']=='template_instance':self.template(k,x)
        self.calls=[]
    def template(self,k,x):
        # The old declaration mapper explicitly does NOT establish a primary
        # link. A unique type shell is merely a candidate; actual GCC emitted
        # symbols and exact reimport must prove this concrete calling contract.
        options=[]
        cs=x['signature'];f=x['qualified_name']
        for p,pr in self.prim.items():
            if pr.get('qualified_name')!=f:continue
            ps=pr['signature'];n=len(pr['template_parameters']);bindings={}
            if len(ps['parameters'])!=len(cs['parameters']) or not 1<=n<=8:continue
            def unify(a,b):
                if a.get('kind')=='type_parameter':
                    i=a['position']
                    if type(i)is not int or not 0<=i<n:return False
                    if i in bindings:return bindings[i]==b
                    bindings[i]=b;return True
                return a==b
            if all(unify(a,b)for a,b in zip([*ps['parameters'],ps['returns']],[*cs['parameters'],cs['returns']])) and set(bindings)==set(range(n)):
                options.append((p,pr,[ctype(bindings[i])for i in range(n)]))
        need(len(options)==1,'E_IDENTITY','cannot generate unique concrete template calling shell')
        p,pr,args=options[0];self.templ[k]=args;self.primary_used[p]=pr
    def qname(self,k):
        q='::'+self.ds[k]['qualified_name']
        return q+('<'+', '.join(self.templ[k])+'>' if k in self.templ else '')
    def expr(self,k,x,want=None,depth=0):
        need(depth<=96 and isinstance(x,dict),'E_RESOURCE','bounded expression depth')
        op=x.get('op');ps,rt=self.sig[k]
        if op=='ref':
            fields(x,('op','id'));need(x['id']in ps,'E_REF','only current declared port reads')
            text,t=ps[x['id']]
        elif op=='const_int':
            v,p=literal_node(x);t=choose(p,want);text=literal(v,t)
        elif op=='const':
            fields(x,('op','value'));need(type(x['value'])is bool,'E_UNSUPPORTED','only exact Boolean legacy constant')
            t='bool';text='true'if x['value']else 'false'
        elif op=='call':
            fields(x,('op','target','args'));f=x['target'];need(f in self.ds,'E_REF','unknown C++ target identity')
            formal,t=self.sig[f]
            need(isinstance(x['args'],list) and [e.get('port')for e in x['args']]==list(formal),'E_ORDER','call port order does not match exact C++ positional order')
            args=[]
            for a,(p,(_,ct))in zip(x['args'],formal.items()):
                fields(a,('port','value'));z,zt=self.expr(k,a['value'],ct,depth+1);args.append(same_width_cast(z,zt,ct))
            text=self.qname(f)+'('+', '.join(args)+')';self.edges[k].add(f);self.calls.append({'caller_DefID':k,'callee_DefID':f,'callee_symbol':self.ds[f]['definition_evidence']['compiler_mangled_symbol'],'template_explicit':f in self.templ})
        elif op in ('int_binary','int_compare'):
            fields(x,('op','operator','args'),('overflow',)if op=='int_binary'else ())
            need(isinstance(x['args'],list) and len(x['args'])==2,'E_TYPE','binary arity')
            a,b=x['args'];name=x['operator'];ops={'add':'+','sub':'-','mul':'*','div':'/','mod':'%'}if op=='int_binary' else {'lt':'<','le':'<=','gt':'>','ge':'>=','eq':'==','ne':'!='}
            need(name in ops and (op!='int_binary' or x.get('overflow')=='checked'),'E_UNSUPPORTED','only checked signed arithmetic or exact comparisons')
            # GCC original semantic tree rewrites x - N as x + (-N).
            # Inverse spelling preserves the same checked arithmetic domain,
            # avoids fabricating a negative literal token that would be folded,
            # and is only accepted after exact GCC reimport.
            if op=='int_binary' and name=='add' and b.get('op')=='const_int':
                v,p=literal_node(b)
                if v<0:
                    az,at=self.expr(k,a,want,depth+1);need(TYPES[at][0]==p,'E_TYPE','binary width mismatch')
                    t=at;text='('+az+' - '+literal(-v,at)+')'
                    return (same_width_cast(text,t,want),want)if want else (text,t)
            az,at=self.expr(k,a,want if want!='bool'else None,depth+1);bz,bt=self.expr(k,b,at,depth+1)
            need(compat(at,bt) and TYPES[at][0] in ('i32','i64'),'E_TYPE','binary exact signed width')
            result=max((at,bt),key=RANK.__getitem__);t=result if op=='int_binary'else 'bool'
            text='('+az+' '+ops[name]+' '+bz+')'
        elif op=='prim':
            fields(x,('op','name','args'));name=x['name'];ar=x['args'];need(name in ('not','and','or')and isinstance(ar,list)and len(ar)==(1 if name=='not'else 2),'E_UNSUPPORTED','unsupported ordinary primitive')
            xs=[self.expr(k,v,'bool',depth+1)for v in ar];need(all(z[1]=='bool'for z in xs),'E_TYPE','exact Boolean expressions only')
            text='(!'+xs[0][0]+')'if name=='not'else '('+xs[0][0]+(' && 'if name=='and'else ' || ')+xs[1][0]+')';t='bool'
        else:raise Reject('E_UNSUPPORTED','unadmitted ordinary expression '+str(op))
        return (same_width_cast(text,t,want),want)if want else (text,t)
    def block(self,k,body,level=1):
        need(isinstance(body,list) and level<=96,'E_UNSUPPORTED','bounded statement block');out=[];ind='  '*level
        for s in body:
            op=s.get('op')
            if op=='end':
                fields(s,('op','value'));text,t=self.expr(k,s['value'],self.sig[k][1]);out.append(ind+'return '+text+';')
            elif op=='activate':
                fields(s,('op','mode','cond','body'),('else',));need(s['mode']=='once','E_UNSUPPORTED','only statement conditional')
                text,t=self.expr(k,s['cond'],'bool');out.append(ind+'if ('+text+') {');out.extend(self.block(k,s['body'],level+1));out.append(ind+'}')
                if 'else'in s:out[-1]+=' else {';out.extend(self.block(k,s['else'],level+1));out.append(ind+'}')
            else:raise Reject('E_UNSUPPORTED','unadmitted ordinary statement '+str(op))
        return out
    def shell(self,pr):
        s=pr['signature'];n=len(pr['template_parameters'])
        def typ(t):
            if t.get('kind')=='type_parameter':
                i=t['position'];need(type(i)is int and 0<=i<n,'E_IDENTITY','invalid template parameter');return 'T'+str(i)
            return ctype(t)
        q=fqn(pr['qualified_name'])
        return self.wrap(q,['template<'+', '.join('typename T'+str(i)for i in range(n))+'> '+typ(s['returns'])+' '+q[-1]+'('+', '.join(map(typ,s['parameters']))+');'])
    def wrap(self,q,lines):
        if len(q)==1:return lines+['']
        return ['namespace '+'::'.join(q[:-1])+' {',*lines,'}','']
    def gen(self):
        bodies={}
        for k,x in sorted(self.ds.items()):
            ps,rt=self.sig[k];q=fqn(x['qualified_name']);n=q[-1]
            if k in self.templ:n='template<> '+rt+' '+n+'<'+', '.join(self.templ[k])+'>'
            else:n=rt+' '+n
            bodies[k]=self.wrap(q,[n+'('+', '.join(t+' '+v for v,t in ps.values())+') {',*self.block(k,self.g['defs'][k]['body']),'}'])
        order=[];active=set();seen=set()
        def go(f):
            need(f not in active,'E_UNSUPPORTED','call cycle outside closed profile')
            if f in seen:return
            active.add(f)
            for t in sorted(self.edges[f]):go(t)
            active.remove(f);seen.add(f);order.append(f)
        for k in sorted(self.ds):go(k)
        lines=['// Derived from ordinary Bind authority: '+sha(can(self.g)),
               '// Concrete declared C++ contracts only. Compile with GCC UBSan checked-domain flags.',
               '// No generic template body or unsupported ABI reconstructed.','']
        for k,pr in sorted(self.primary_used.items()):lines+=self.shell(pr)
        for k in order:lines+=bodies[k]
        return ('\n'.join(lines)+'\n').encode()
def load_importer():
    for p in (HERE/'translate_cpp.py',HERE.parent/'bind-cpp-executable-v32/translate_cpp.py'):
        if p.is_file():
            need(sha(p.read_bytes())==MODULE_SHA,'E_PIN','frozen inbound translator SHA differs')
            sys.path.insert(0,str(p.parent));import translate_cpp as mod;return mod
    raise Reject('E_ENGINE','exact V32 inbound component missing')
def execute(source,base_source,mapfile,core,core_sha,expect=None):
    g,raw=read(source);base,br=read(base_source);m,mr=read(mapfile)
    need(expect is None or sha(can(g))==expect,'E_PIN','current Bind canonical source differs')
    need(core_sha==CORE_SHA and core.is_file() and sha(core.read_bytes())==CORE_SHA,'E_PIN','exact same checked core required')
    p=Projector(g,base,m);cpp=p.gen();mod=load_importer()
    with tempfile.TemporaryDirectory(prefix='bind-cpp-roundtrip-')as td:
        f=pathlib.Path(td)/'projected.cpp';f.write_bytes(cpp)
        entry=p.ds[g['entry']]['definition_evidence']['compiler_mangled_symbol']
        try:gg,mm,ir,dumps=mod.execute(f,p.ns,entry,core,core_sha)
        except mod.Refusal as e:raise Reject(e.code,'actual GCC reimport refused: '+str(e))from e
    need(can(gg)==can(g),'E_ROUNDTRIP','actual GCC reimport ordinary graph differs; no lossy projection published')
    got={x['DefID']:x['definition_evidence']['compiler_mangled_symbol']for x in [*mm['descriptor']['functions'].values(),*mm['descriptor']['template_instances'].values()]}
    prior={x:k for k,x in p.symbols.items()};need(got==prior,'E_IDENTITY','actual emitted GCC definition symbols differ')
    def edges(a):return sorted((x['caller_DefID'],x['callee_DefID'])for x in a)
    syms={s:f for s,f in p.symbols.items()}
    real=[{'caller_DefID':syms[c['caller_symbol']],'callee_DefID':c['callee_DefID']}for c in mm['actual_calls']]
    need(edges(real)==edges(p.calls),'E_IDENTITY','actual GCC reimport call targets differ from edited Bind edges')
    need(source.read_bytes()==raw and base_source.read_bytes()==br and mapfile.read_bytes()==mr and sha(core.read_bytes())==core_sha,'E_PIN','source/map/core changed during projection')
    # The C++ language itself has UB on checked overflow: publish the exact
    # required execution profile, not a claim that unchecked C++ traps.
    receipt={'schema':'bind-cpp-roundtrip-v1','publication':'derived_projection_not_second_authority','current_source_sha256':sha(can(g)),'base_source_sha256':sha(can(base)),'prior_map_sha256':sha(can(m)),
        'cpp_sha256':sha(cpp),'checked_core_sha256':core_sha,'actual_reimport_source_sha256':mm['program_source_sha256'],'actual_reimport_ir_sha256':ir['checked_ir_sha256'],'canonical_graph_byte_identical':True,
        'definition_symbol_map':got,'actual_call_edges':real,'semantic_edit_definitions':sorted(k for k in g['defs']if g['defs'][k]!=base['defs'][k]),
        'template_scope':'finite concrete explicit specializations with a synthetic declaration-only shell; no original generic body, primary relation or unobserved ABI reconstructed',
        'execution_contract':{'compiler':'G++ 14.2 x86_64-linux-gnu','required_flags':['-std=c++20','-O0','-fsanitize=undefined','-fno-sanitize-recover=all'],'defined_values':'equivalent admitted ordinary graph; exact reimport','undefined_domain':'checked source errors require the stipulated sanitizer execution profile; plain unchecked C++ is NOT equivalent to Bind failure semantics; no complete UB proof'}}
    return cpp,mm,ir,receipt,dumps
def main():
    a=argparse.ArgumentParser();a.add_argument('--source',required=True,type=pathlib.Path);a.add_argument('--base-source',type=pathlib.Path);a.add_argument('--identity-map',required=True,type=pathlib.Path);a.add_argument('--core',required=True,type=pathlib.Path);a.add_argument('--core-sha256',required=True);a.add_argument('--expect-source-sha256');a.add_argument('--output',required=True,type=pathlib.Path);p=a.parse_args()
    need(not os.path.lexists(p.output) and p.output.parent.is_dir(),'E_OUTPUT','new output directory only')
    cpp,m,ir,r,d=execute(p.source,p.base_source or p.source,p.identity_map,p.core,p.core_sha256,p.expect_source_sha256)
    p.output.mkdir()
    for n,b in [('program.cpp',cpp),('map.json',can(m)+b'\n'),('checked-ir.json',can(ir['ir'])),('receipt.json',can(r)+b'\n')]:
        (p.output/n).write_bytes(b)
    for n,b in d.items():(p.output/(n+'.txt')).write_bytes(b)
    print(json.dumps({'ok':True,'current_source_sha256':r['current_source_sha256'],'cpp_sha256':r['cpp_sha256'],'reimport_exact':True,'semantic_edit_definitions':r['semantic_edit_definitions'],'publication':r['publication']}))
if __name__=='__main__':
    try:main()
    except Reject as e:print(json.dumps({'ok':False,'code':e.code,'error':str(e)}));sys.exit(1)
    except (ValueError,OSError,KeyError,IndexError,TypeError,RecursionError,subprocess.TimeoutExpired) as e:print(json.dumps({'ok':False,'code':'E_INPUT','error':str(e)}));sys.exit(1)
