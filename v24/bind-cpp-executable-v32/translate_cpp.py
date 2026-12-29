#!/usr/bin/env python3
"""Bounded GCC C++ semantic tree to ordinary executable Bind. No C++ grammar parser."""
from __future__ import annotations
import argparse,collections,hashlib,json,os,pathlib,re,subprocess,sys,tempfile
HERE=pathlib.Path(__file__).resolve().parent
# Reuse the established declaration mapper and its actual compiler/dump parser.
for candidate in (HERE/'inspect_cpp.py', HERE.parent/'bind-cpp-semantic-v27/inspect_cpp.py'):
    if candidate.is_file():
        sys.path.insert(0,str(candidate.parent));break
import inspect_cpp as cpp
from inspect_cpp import Tree,Refusal,need,canonical,sha,bounded,command,cgraph
need(sha(pathlib.Path(cpp.__file__).read_bytes())=='dfdc9af263fbe5e428d4c954eab994cfdc8b5ee8db735209994948c7a4e45043','E_PIN','frozen GCC declaration mapper SHA mismatch')
AR={'plus_expr':'add','minus_expr':'sub','mult_expr':'mul','trunc_div_expr':'div','trunc_mod_expr':'mod'}
CMP={'eq_expr':'eq','ne_expr':'ne','lt_expr':'lt','le_expr':'le','gt_expr':'gt','ge_expr':'ge'}
SCALARS={'i32','i64','bool'}
def scalar(d):
    k=d.get('bind_value_type');need(k in SCALARS,'E_UNSUPPORTED','only signed i32/i64 and bool admitted');return k
def bt(k):
    return 'bool' if k=='bool' else {'kind':'int','bits':int(k[1:]),'signed':True}
def const(k,v):
    if k=='bool':need(v in (0,1),'E_TYPE','nonboolean constant');return {'op':'const','value':bool(v)}
    n=int(k[1:]);need(-(1<<(n-1))<=v<(1<<(n-1)),'E_UB','out-of-range signed constant')
    return {'op':'const_int','type':bt(k),'bits_hex':format(v%(1<<n),f'0{n//4}x')}
def token_gate(raw):
    # A conservative lexical veto only, never a C++ parser: GCC owns all
    # grammar, overload selection and semantics. Arithmetic occurrence audit
    # refuses disappearance through constant folding/undefined-overflow inference.
    text=raw.decode('ascii');i=0;ops=0
    pat=re.compile(r'\s+|//[^\n]*|/\*.*?\*/|[A-Za-z_][A-Za-z_0-9]*|(?:0[xX][0-9A-Fa-f]+|[0-9]+)(?:[lL]{1,2})?|::|==|!=|<=|>=|&&|\|\||\+\+|--|\+=|-=|\*=|/=|%=|<<|>>|->|[{}();,:<>+\-*/%!?=&|^~.\[\]]',re.S)
    forbidden={'asm','__asm','__asm__','static','thread_local','volatile','extern','new','delete','throw','try','catch','goto','for','while','do','switch','operator','struct','class','union','enum','typedef','using','decltype','sizeof','alignof','reinterpret_cast','const_cast','dynamic_cast','static_cast','consteval','constexpr','co_await','co_yield','co_return','and','or','not','bitand','bitor','xor','compl','and_eq','or_eq','xor_eq','not_eq','++','--','+=','-=','*=','/=','%=','<<','>>','->','=', '&','|','^','~','.','[',']','?'}
    # "class T" in a type-template parameter is harmless, but support only
    # typename here so the closed subset admits no class definitions.
    while i<len(text):
        m=pat.match(text,i);need(m is not None,'E_UNSUPPORTED','unadmitted source token at byte '+str(i))
        t=m.group();i=m.end()
        if t.isspace() or t.startswith('//') or t.startswith('/*'):continue
        need(t not in forbidden and not t.startswith('__'),'E_UNSUPPORTED','unadmitted source token '+t)
        if t in ('+','-','*','/','%'):ops+=1
    return ops

def sections(raw):
    parts=re.split(r'^;; Function (.*?) \(null\)\s*$',raw,flags=re.M)
    need(len(set(parts[1::2]))==len(parts[1::2]),'E_DUMP','duplicate compiler body header')
    return {parts[j]:Tree(parts[j+1]) for j in range(1,len(parts),2)}
def indexed(t,i):
    a=re.findall(r'(?<!\S)(\d+)\s*:\s*@(\d+)(?!\d)',t.node(i)[1])
    need([int(k)for k,_ in a]==list(range(len(a))),'E_DUMP','noncontiguous compiler ordered operands')
    return [int(v) for _,v in a]
def owner(t):
    roots={t.ref(i,'scpe')for i,(k,_) in t.nodes.items()if k=='result_decl' and t.ref(i,'scpe',True) is not None and t.node(t.ref(i,'scpe'))[0]=='function_decl'}
    need(len(roots)==1,'E_UNSUPPORTED','body must have a unique returning free-function owner');return next(iter(roots))
class Lower:
    def __init__(self,descs,cg,desc,t):
        self.d=desc;self.t=t;self.caller=desc['definition_evidence']['compiler_mangled_symbol'];self.descs=descs;self.cg=cg;self.calls=[];self.arith=0;self.root=owner(t)
        need(t.signature(self.root)==desc['signature'] and t.fqn(self.root)==desc['qualified_name'] and t.source_line(self.root)==desc['definition_evidence']['source_line'],'E_IDENTITY','compiler body owner disagrees with declaration evidence')
        p=list(t.chain(t.ref(self.root,'args',True),'chain'))
        ports=desc['ports'];need(len(ports)<=8,'E_RESOURCE','bounded parameter count')
        # Original-tree dump can omit parm_decl.chain links. Ordinary
        # position/name evidence comes from the complete language-tree chain,
        # independently verified by execute(). Each used parameter in this
        # original body joins through its exact current owner and name.
        names={x['display_name']:x for x in ports}
        need(len(names)==len(ports) and (desc['kind']!='template_instance' or len(p)==len(ports)),'E_UNSUPPORTED','uncertain template or parameter declaration chain')
        self.args={}
        for j,(tag,_)in t.nodes.items():
            if tag!='parm_decl' or t.ref(j,'scpe',True)!=self.root:continue
            nm=t.decl_name(j);need(nm in names,'E_IDENTITY','parameter declaration absent from exact ordered signature')
            x=names[nm];self.args[j]=(x['PortID'],scalar(x['type']))
        need(len(set(v[0]for v in self.args.values()))==len(self.args),'E_IDENTITY','duplicate body parameter names')
        self.ret=scalar(desc['returns'])
        for i,(_,k) in self.args.items():need(t.node(i)[0]=='parm_decl' and self.kind(i)==k,'E_TYPE','exact parameter type')
    def kind(self,i):return scalar(self.t.typ(self.t.ref(i,'type')))
    def operand(self,i,k):return self.t.ref(i,'op '+str(k))
    def expr(self,i,depth=0):
        need(depth<=96,'E_RESOURCE','body expression depth')
        t=self.t;k=t.node(i)[0];kind=self.kind(i)
        if k=='integer_cst':
            return const(kind,int(t.word(i,'int'))),kind,False
        if k=='parm_decl':
            need(i in self.args and self.args[i][1]==kind,'E_UNSUPPORTED','only current function parameter reads')
            return {'op':'ref','id':self.args[i][0]},kind,False
        if k=='nop_expr':
            x,a,trap=self.expr(self.operand(i,0),depth+1);need(a==kind,'E_UNSUPPORTED','implicit conversions not admitted');return x,a,trap
        if k in AR or k in CMP:
            a,ak,at=self.expr(self.operand(i,0),depth+1);b,bk,btp=self.expr(self.operand(i,1),depth+1)
            need(ak==bk and ak in ('i32','i64') and not(at and btp),'E_ORDER','binary expression has nonmatching or multiple potentially trapping operands')
            if k in CMP:
                need(kind=='bool','E_TYPE','comparison result not exact bool');return {'op':'int_compare','operator':CMP[k],'args':[a,b]},kind,at or btp
            need(kind==ak,'E_TYPE','arithmetic result type differs');self.arith+=1
            if k in ('trunc_div_expr','trunc_mod_expr'):
                need(not(b['op']=='const_int' and int(b['bits_hex'],16)==0),'E_UB','constant zero divisor')
                if k=='trunc_mod_expr':
                    # Bind checked modulo defines MIN % -1 as zero, while
                    # C++ does not. Only a proven positive constant divisor
                    # avoids this mismatch; never silently translate variable %.
                    need(b['op']=='const_int' and 0<int(b['bits_hex'],16)<(1<<(int(kind[1:])-1)),'E_UB','C++ modulo requires proven positive constant divisor in this profile')
            return {'op':'int_binary','operator':AR[k],'overflow':'checked','args':[a,b]},kind,True
        if k=='negate_expr':
            a,ak,_=self.expr(self.operand(i,0),depth+1);need(ak==kind and kind in ('i32','i64'),'E_TYPE','negate signed int');self.arith+=1
            return {'op':'int_binary','operator':'sub','overflow':'checked','args':[const(kind,0),a]},kind,True
        if k=='truth_not_expr':
            a,ak,at=self.expr(self.operand(i,0),depth+1);need(ak==kind=='bool','E_TYPE','Boolean not');return {'op':'prim','name':'not','args':[a]},kind,at
        if k in ('truth_andif_expr','truth_orif_expr'):
            a,ak,at=self.expr(self.operand(i,0),depth+1);b,bk,btp=self.expr(self.operand(i,1),depth+1)
            need(ak==bk==kind=='bool','E_TYPE','short circuit only bool');return {'op':'prim','name':'and' if k=='truth_andif_expr' else 'or','args':[a,b]},kind,at or btp
        if k=='call_expr':
            a=t.ref(i,'fn');need(t.node(a)[0]=='addr_expr','E_UNSUPPORTED','not static direct call')
            f=self.operand(a,0);need(t.node(f)[0]=='function_decl','E_UNSUPPORTED','not direct function declaration')
            m=t.ref(f,'mngl',True);s=t.signature(f);line=t.source_line(f)
            need(line is not None and s['returns']['bind_value_type']==kind,'E_UNSUPPORTED','external/unknown call')
            if m is not None:
                sym=t.ident(m);need(sym in self.descs and sym in self.cg.get(self.caller,[]),'E_IDENTITY','compiler call symbol absent from exact closed body/cgraph')
                d=self.descs[sym];mode='exact_call_tree_mangled_symbol'
            else:
                # GCC concrete call tree can omit mngl. Same-source
                # declaration anchor + concrete typed signature + actual caller
                # cgraph edge must uniquely identify a genuine observed concrete body.
                choices=[(sym,d)for sym,d in self.descs.items() if sym in self.cg.get(self.caller,[]) and d['signature']==s and d['qualified_name']==t.fqn(f) and d['definition_evidence']['source_line']==line]
                need(len(choices)==1,'E_IDENTITY','call cannot be uniquely joined to actual compiler symbol')
                sym,d=choices[0];mode='unique_body_anchor_signature_exact_cgraph_symbol'
            need(d['signature']==s and d['qualified_name']==t.fqn(f) and d['definition_evidence']['source_line']==line,'E_IDENTITY','compiler call declaration differs')
            aa=[self.expr(j,depth+1)for j in indexed(t,i)]
            need(len(aa)==len(d['ports']) and sum(z[2]for z in aa)<=1,'E_ORDER','C++ argument evaluation order not established for multiple potentially trapping operands')
            need(all(z[1]==scalar(p['type'])for z,p in zip(aa,d['ports'])),'E_TYPE','call argument width mismatch')
            self.calls.append({'caller_symbol':self.caller,'callee_symbol':sym,'callee_DefID':d['DefID'],'compiler_tree_call_node':i,'callee_source_line':line,'selection_evidence':mode,'argument_order_scope':'only pure operands and at most one potentially trapping operand'})
            return {'op':'call','target':d['DefID'],'args':[{'port':p['PortID'],'value':z[0]}for z,p in zip(aa,d['ports'])]},kind,True
        raise Refusal('E_UNSUPPORTED','unadmitted compiler expression '+k)
    def synthetic_unreachable(self,i):
        t=self.t
        if t.node(i)[0]!='call_expr':return False
        a=t.ref(i,'fn');f=self.operand(a,0)
        return t.node(a)[0]=='addr_expr' and t.node(f)[0]=='function_decl' and t.source_line(f) is None and t.decl_name(f)=='__builtin_unreachable trap' and indexed(t,i)==[]
    def stmts(self,i,depth=0):
        need(depth<=96,'E_RESOURCE','body statement depth')
        t=self.t;k=t.node(i)[0]
        if k=='cleanup_point_expr':return self.stmts(self.operand(i,0),depth+1)
        if k=='statement_list':
            result=[];ended=False
            for a in indexed(t,i):
                if ended:
                    need(self.synthetic_unreachable(a),'E_UNSUPPORTED','unexpected statement after complete return');continue
                b,ended=self.stmts(a,depth+1);result.extend(b)
            return result,ended
        if k=='return_expr':
            e=t.ref(i,'expr');need(t.node(e)[0]=='init_expr','E_UNSUPPORTED','return not exact result initialization')
            dst=self.operand(e,0);need(t.node(dst)[0]=='result_decl' and t.ref(dst,'scpe')==self.root,'E_IDENTITY','return destination not current function result')
            x,kind,_=self.expr(self.operand(e,1));need(kind==self.ret,'E_TYPE','return width mismatch');return [{'op':'end','value':x}],True
        if k=='cond_expr':
            need(t.node(t.ref(i,'type'))[0]=='void_type','E_UNSUPPORTED','only statement condition')
            x,kind,_=self.expr(self.operand(i,0));need(kind=='bool','E_TYPE','branch must have exact Boolean type')
            a,at=self.stmts(self.operand(i,1),depth+1);b,btt=self.stmts(self.operand(i,2),depth+1)
            row={'op':'activate','mode':'once','cond':x,'body':a}
            if b:row['else']=b
            return [row],at and btt
        if k=='nop_expr' and t.node(t.ref(i,'type'))[0]=='void_type':
            a=self.operand(i,0);need(t.node(a)[0]=='integer_cst' and t.word(a,'int')=='0','E_UNSUPPORTED','nonempty discarded expression')
            return [],False
        raise Refusal('E_UNSUPPORTED','unadmitted compiler statement '+k)
    def lower(self):
        body,closed=self.stmts(1);need(closed,'E_UNSUPPORTED','not every admitted branch returns')
        need(collections.Counter(c['callee_symbol']for c in self.calls)==collections.Counter(self.cg.get(self.caller,[])),'E_IDENTITY','body calls disagree with actual initial GCC cgraph')
        return {'params':{p:k for p,k in ((v[0],bt(v[1]))for v in self.args.values())},'returns':bt(self.ret),'body':body},self.calls,self.arith
def bodies(d,raw,cg,lexical,entry):
    # Descriptor identity generated by the exact frozen declaration mapper.
    ds=[*d['functions'].values(),*d['template_instances'].values()]
    need(ds and all(x.get('definition_evidence') for x in ds) and not d['unmapped'],'E_UNSUPPORTED','complete closed admitted concrete functions required (no unresolved declaration/unsupported syntax)')
    bysym={x['definition_evidence']['compiler_mangled_symbol']:x for x in ds};need(len(bysym)==len(ds) and entry in bysym,'E_IDENTITY','explicit entry compiler symbol missing or duplicate')
    trees=sections(raw);_,edges=cgraph(cg)
    need(set(trees)=={x['definition_evidence']['compiler_pretty_signature']for x in ds},'E_UNSUPPORTED','unexpected/unmapped compiler body')
    out={};calls=[];counts={}
    for sym,x in bysym.items():
        e=x['definition_evidence'];l=Lower(bysym,edges,x,trees[e['compiler_pretty_signature']])
        obj,rows,n=l.lower();out[x['DefID']]=obj;calls.extend(rows)
        key=(e['source_line'],x['qualified_name'])
        if key in counts:
            old,kind=counts[key]
            need(old==n and kind==x['kind']=='template_instance','E_UB','ambiguous source anchor or inconsistent instance arithmetic counts')
        counts[key]=(n,x['kind'])
    need(sum(x[0]for x in counts.values())==lexical,'E_UB','arithmetic tokens disappeared or changed multiplicity in GCC body; no UB-sensitive fold accepted')
    graph={'schema':1,'entry':bysym[entry]['DefID'],'defs':out}
    adj={f:set() for f in out};sym2id={s:x['DefID']for s,x in bysym.items()}
    for c in calls:adj[sym2id[c['caller_symbol']]].add(c['callee_DefID'])
    seen=set();active=set()
    def visit(f):
        need(f not in active,'E_UNSUPPORTED','recursive call graph not admitted')
        if f in seen:return
        active.add(f)
        for q in adj[f]:visit(q)
        active.remove(f);seen.add(f)
    for f in out:visit(f)
    return graph,calls
def other_dump(raw):
    with tempfile.TemporaryDirectory(prefix='bind-cpp-wrap-')as td:
        w=pathlib.Path(td);(w/'unit.ii').write_bytes(raw)
        rc,_,err=command([str(cpp.GPP),'-std=c++20','-O0','-fwrapv','-fno-strict-overflow','-Werror=return-type','-S','-fdump-tree-original-raw','-fdump-ipa-cgraph','-x','c++-cpp-output','unit.ii','-o','out.s'],w)
        need(rc==0,'E_CPP_CHECK','second GCC overflow-sensitive control rejected: '+err.decode('utf-8','replace')[:1200])
        result={}
        for k,suffix in [('original','.005t.original'),('cgraph','.000i.cgraph')]:
            f=list(w.glob('*'+suffix));need(len(f)==1,'E_DUMP','control dump missing');result[k]=bounded(f[0],cpp.MAX_DUMP)
        return result
def execute(source,namespace,entry,core,core_sha):
    raw=bounded(source,cpp.MAX_SOURCE);lexical=token_gate(raw)
    d,dumps=cpp.inspect(source,namespace)
    need(d['source_sha256']==sha(raw),'E_PIN','source changed during inspection')
    lang=Tree(dumps['lang'].decode())
    need(not any(k=='var_decl' and lang.source_line(i) is not None for i,(k,_)in lang.nodes.items()),'E_UNSUPPORTED','source variables/global state not admitted')
    for x in d['functions'].values():
        i=x['compiler_tree_node'];ordered=lang.arg_names(i,len(x['ports']))
        need(all(n is not None and n==p['display_name'] for n,p in zip(ordered,x['ports'])) and len(list(lang.chain(lang.ref(i,'args',True),'chain')))==len(ordered),'E_IDENTITY','ordinary ordered language-tree parameter evidence incomplete')
    g,calls=bodies(d,dumps['original'].decode(),dumps['cgraph'].decode(),lexical,entry)
    wrap=other_dump(raw);need(sha(cpp.GPP.read_bytes())==d['gcc_driver_sha256'],'E_PIN','GCC changed during control compilation');alt,_=bodies(d,wrap['original'].decode(),wrap['cgraph'].decode(),lexical,entry)
    need(canonical(g)==canonical(alt),'E_UB','signed-wrap control differs from actual default compiler semantic graph')
    need(core_sha=='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73' and sha(bounded(core,64*1024*1024))==core_sha,'E_PIN','exact supported Bind core SHA required')
    with tempfile.TemporaryDirectory(prefix='bind-cpp-exec-check-')as td:
        p=pathlib.Path(td)/'source.json';p.write_bytes(canonical(g))
        results={}
        for f in sorted(g['defs']):
            r=subprocess.run([str(core),'check',str(p),'--entry',f,'--expect-source-sha',sha(canonical(g))],capture_output=True,timeout=60)
            x=json.loads(r.stdout);need(r.returncode==0 and x.get('ok') and x.get('independent_transport_verified') and x.get('checked_ir_serializable') and x.get('effect_mask')==0,'E_CHECK','actual Bind independent checker refused: '+str(x)[:600]);results[f]=x
        r=subprocess.run([str(core),'translate',str(p),'--expect-source-sha',sha(canonical(g))],capture_output=True,timeout=60)
        translated=json.loads(r.stdout);need(r.returncode==0 and translated.get('ok'),'E_CHECK','actual checked transport refused')
        ir=canonical(translated['ir']);need(sha(ir)==translated['checked_ir_sha256'],'E_CHECK','checked IR identity differs')
        ip=pathlib.Path(td)/'ir.json';ip.write_bytes(ir)
        for f in sorted(g['defs']):
            q=subprocess.run([str(core),'check-ir',str(ip),'--entry',f,'--expect-ir-sha',sha(ir)],capture_output=True,timeout=60)
            j=json.loads(q.stdout);need(q.returncode==0 and j.get('ok') and j.get('independent_transport_verified'),'E_CHECK','independent serialized IR verification refused')
            results[f]['independent_readback_sha256']=j['checked_ir_sha256']
    need(sha(bounded(source,cpp.MAX_SOURCE))==sha(raw) and sha(bounded(core,64*1024*1024))==core_sha,'E_PIN','source/core changed during conversion')
    return g,{'schema':'bind-cpp-executable-v1','descriptor':d,'source_sha256':sha(raw),'program_source_sha256':sha(canonical(g)),'entry_symbol':entry,'actual_calls':calls,'checked_core_sha256':core_sha,'checks':results,'arithmetic_token_occurrences':lexical,'wrap_control_identical_graph':True,'coverage':'pure closed concrete i32/i64/bool returning functions; verified ordinary Bind graph; not general C++ or proof of all source-domain behavior','undefined_domain':'represented signed arithmetic checked at runtime; lexical veto/count and wrap-control reject detected folded arithmetic, not complete UB proof; no equivalence claimed on undefined native execution'},translated,{**dumps,**{'wrap_'+k:v for k,v in wrap.items()}}
def main():
    a=argparse.ArgumentParser();a.add_argument('--source',required=True,type=pathlib.Path);a.add_argument('--namespace',required=True);a.add_argument('--entry-symbol',required=True);a.add_argument('--core',required=True,type=pathlib.Path);a.add_argument('--core-sha256',required=True);a.add_argument('--output',required=True,type=pathlib.Path);a.add_argument('--expect-input-sha256');p=a.parse_args()
    need(re.fullmatch(r'[A-Za-z0-9_.-]{1,128}',p.namespace) and re.fullmatch(r'_Z[A-Za-z0-9_]+',p.entry_symbol),'E_INPUT','explicit namespace and GCC mangled entry required')
    need(not os.path.lexists(p.output) and p.output.parent.is_dir(),'E_OUTPUT','new output directory required')
    need(re.fullmatch('[0-9a-f]{64}',p.core_sha256),'E_PIN','exact core SHA required')
    need(p.expect_input_sha256 is None or p.expect_input_sha256==sha(bounded(p.source,cpp.MAX_SOURCE)),'E_PIN','requested source digest differs')
    g,m,ir,dumps=execute(p.source,p.namespace,p.entry_symbol,p.core,p.core_sha256)
    need(p.expect_input_sha256 is None or p.expect_input_sha256==m['source_sha256'],'E_PIN','source changed before output')
    p.output.mkdir()
    for name,obj in [('source.json',g),('mapping.json',m),('translation-receipt.json',ir)]:
        (p.output/name).write_bytes(canonical(obj)+b'\n')
    (p.output/'checked-ir.json').write_bytes(canonical(ir['ir']))
    for name,b in dumps.items():(p.output/(name+'.txt')).write_bytes(b)
    print(json.dumps({'ok':True,'source_sha256':m['program_source_sha256'],'functions':len(g['defs']),'calls':len(m['actual_calls']),'entry':g['entry'],'scope':m['coverage']}))
if __name__=='__main__':
    try:main()
    except Refusal as e:print(json.dumps({'ok':False,'code':e.code,'error':str(e)}));sys.exit(1)
    except (ValueError,OSError,KeyError,TypeError,IndexError,RecursionError,subprocess.TimeoutExpired) as e:print(json.dumps({'ok':False,'code':'E_DUMP','error':str(e)}));sys.exit(1)
