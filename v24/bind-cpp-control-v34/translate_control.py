#!/usr/bin/env python3
"""GCC 14 exact scalar C++ control profile: Bool ABI, initialized local bindings and loops."""
from __future__ import annotations
import argparse,collections,json,os,pathlib,re,subprocess,sys,tempfile
HERE=pathlib.Path(__file__).resolve().parent
BASE_SHA='4d8b3dbeda7638e0427dd93cc23ded90075a82ab05e7399a84823ad4491bbbcf'
CORE_SHA='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
for p in (HERE/'translate_cpp.py',HERE.parent/'bind-cpp-executable-v32/translate_cpp.py'):
    if p.is_file():
        sys.path.insert(0,str(p.parent));break
import translate_cpp as base
from translate_cpp import cpp,Tree,Refusal,need,canonical,sha,bounded,command,cgraph,scalar,bt,AR,CMP,indexed,sections,owner
need(sha(pathlib.Path(base.__file__).read_bytes())==BASE_SHA,'E_PIN','exact V32 base component required')
PROFILE='cpp-gcc14-control-v2'
def source_audit(raw):
    # V32 lexical guard extended only for closed initialized local statements,
    # statement-position increments/compound assignment, and while/for.
    text=raw.decode('ascii');i=0;counts=[0,0,0]
    pat=re.compile(r'\s+|//[^\n]*|/\*.*?\*/|[A-Za-z_][A-Za-z_0-9]*|(?:0[xX][0-9A-Fa-f]+|[0-9]+)(?:[lL]{1,2})?|::|==|!=|<=|>=|&&|\|\||\+\+|--|\+=|-=|\*=|/=|%=|<<|>>|->|[{}();,:<>+\-*/%!?=&|^~.\[\]]',re.S)
    forbidden={'asm','__asm','__asm__','static','thread_local','volatile','extern','new','delete','throw','try','catch','goto','do','switch','break','continue','operator','struct','class','union','enum','typedef','using','decltype','sizeof','alignof','reinterpret_cast','const_cast','dynamic_cast','static_cast','consteval','constexpr','co_await','co_yield','co_return','and','or','not','bitand','bitor','xor','compl','and_eq','or_eq','xor_eq','not_eq','<<','>>','->','&','|','^','~','.','[',']','?'}
    while i<len(text):
        m=pat.match(text,i);need(m is not None,'E_UNSUPPORTED','unadmitted source token at byte '+str(i));t=m.group();i=m.end()
        if t.isspace()or t.startswith('//')or t.startswith('/*'):continue
        need(t not in forbidden and not t.startswith('__'),'E_UNSUPPORTED','unadmitted source token '+t)
        if t in ('+','-','*','/','%','++','--','+=','-=','*=','/=','%='):counts[0]+=1
        if t in ('=','++','--','+=','-=','*=','/=','%='):counts[1]+=1
        if t in ('while','for'):counts[2]+=1
    return tuple(counts)
def ld_type(t,i):
    return t.typ(t.ref(i,'type'))
def argt(t,i):
    return scalar(t.typ(t.ref(i,'argt')))
def language_meta(d,lang,trees):
    """GCC language-tree parameter and binder declaration chains (not guessed from body order)."""
    t=Tree(lang);ordinary=d['functions'];allvars=set();metas={}
    for k,x in {**ordinary,**d['template_instances']}.items():
        sig=x['signature'];ports=x['ports'];ev=x['definition_evidence']
        if k in ordinary:
            i=x['compiler_tree_node'];args=list(t.chain(t.ref(i,'args',True),'chain'))
            need(len(args)==len(ports)and all(t.decl_name(a)==p['display_name']and ld_type(t,a)==p['type']for a,p in zip(args,ports)),'E_IDENTITY','missing ordered GCC parameter declarations')
            abi=[argt(t,a)for a in args]
            rawvars={q for q,(tag,_)in t.nodes.items()if tag=='var_decl'and t.source_line(q)is not None and t.ref(q,'scpe',True)==i}
            scopes={};seen=set();names=set()
            for q,(tag,_)in t.nodes.items():
                if tag!='bind_expr':continue
                b=t.ref(q,'vars',True)
                if b not in rawvars:continue
                chain=list(t.chain(b,'chain'));need(chain and all(a in rawvars and a not in seen for a in chain),'E_UNSUPPORTED','ambiguous compiler local binder chain')
                local=[]
                for a in chain:
                    nm=t.decl_name(a);need(nm not in names and nm not in [p['display_name']for p in ports],'E_UNSUPPORTED','local shadowing not admitted')
                    typ=ld_type(t,a);scalar(typ);need(t.ref(a,'init',True)is not None,'E_UNSUPPORTED','only initialized scalar locals')
                    need(t.word(a,'link',True)is None and 'note: artificial' not in t.node(a)[1],'E_UNSUPPORTED','nonautomatic or compiler artificial local storage')
                    local.append({'name':nm,'type':typ,'line':t.source_line(a)});seen.add(a);names.add(nm)
                scopes[local[0]['name']]=local
            need(seen==rawvars,'E_UNSUPPORTED','local declaration has no exact compiler binder chain')
            allvars|=rawvars
        else:
            tr=trees[ev['compiler_pretty_signature']];i=owner(tr)
            args=list(tr.chain(tr.ref(i,'args',True),'chain'));need(len(args)==len(ports),'E_UNSUPPORTED','template ABI parameter declarations not complete')
            abi=[argt(tr,a)for a in args];scopes={}
        for port,a in zip(ports,abi):
            p=scalar(port['type']);need(a==p or (p=='bool'and a=='i32'),'E_UNSUPPORTED','unsupported compiler ABI argument promotion')
        metas[k]={'abi':abi,'scopes':scopes}
    actual={i for i,(k,_)in t.nodes.items()if k=='var_decl'and t.source_line(i)is not None}
    need(actual==allvars,'E_UNSUPPORTED','global, unobserved template or nonautomatic source variable')
    return metas
class ControlLower(base.Lower):
    def __init__(self,descs,cg,d,t,meta):
        super().__init__(descs,cg,d,t);self.meta=meta;self.scopes=meta[d['DefID']]['scopes'];self.seen_scopes=set();self.frames=[];self.active=set();self.local_ids={};self.locals=[];self.assigned=0;self.loops=0
        self.rawlocals={}
        for i,(tag,_)in t.nodes.items():
            if tag=='var_decl'and t.source_line(i)is not None and t.ref(i,'scpe',True)==self.root:
                nm=t.decl_name(i);need(nm not in self.rawlocals,'E_UNSUPPORTED','ambiguous original local identity');self.rawlocals[nm]=i
        expected={z['name']for v in self.scopes.values()for z in v}
        need(set(self.rawlocals)==expected,'E_UNSUPPORTED','original tree omitted/added local declaration; no guessing')
        for scope in self.scopes.values():
            for z in scope:
                a=self.rawlocals[z['name']];need(ld_type(t,a)==z['type'] and t.source_line(a)==z['line']and t.ref(a,'init',True)is not None,'E_IDENTITY','original local declaration differs from language-tree binder')
    def lref(self,i):
        if i in self.args:return self.args[i]
        need(i in self.local_ids and i in self.active,'E_UNSUPPORTED','local read before initialization or outside actual scope')
        return self.local_ids[i]
    def expr(self,i,depth=0):
        t=self.t;tag=t.node(i)[0]
        if tag=='integer_cst' and self.kind(i)=='bool':
            v=int(t.word(i,'int'));need(v in (-1,0,1),'E_TYPE','noncanonical GCC Boolean constant')
            # GCC true in Boolean integer_cst can use signed one-bit -1.
            return {'op':'const','value':v!=0},'bool',False
        if tag=='var_decl':
            id,k=self.lref(i);return {'op':'ref','id':id},k,False
        if tag in ('eq_expr','ne_expr'):
            a=self.operand(i,0);b=self.operand(i,1)
            if self.kind(a)==self.kind(b)=='bool':
                x,k,at=self.expr(a,depth+1);y,q,btp=self.expr(b,depth+1)
                need(k==q==self.kind(i)=='bool'and not(at and btp),'E_ORDER','multiple potentially trapping Boolean equality operands')
                return {'op':'prim','name':CMP[tag],'args':[x,y]},'bool',at or btp
        if tag=='call_expr':return self.call(i,depth)
        return super().expr(i,depth)
    def call(self,i,depth):
        t=self.t;kind=self.kind(i);a=t.ref(i,'fn');need(t.node(a)[0]=='addr_expr','E_UNSUPPORTED','not static direct call')
        f=self.operand(a,0);need(t.node(f)[0]=='function_decl','E_UNSUPPORTED','not direct function declaration')
        m=t.ref(f,'mngl',True);s=t.signature(f);line=t.source_line(f);need(line is not None and s['returns']['bind_value_type']==kind,'E_UNSUPPORTED','external/unknown call')
        if m is not None:
            sym=t.ident(m);need(sym in self.descs and sym in self.cg.get(self.caller,[]),'E_IDENTITY','compiler call absent from exact cgraph');d=self.descs[sym];mode='exact_call_tree_mangled_symbol'
        else:
            choices=[(sym,d)for sym,d in self.descs.items()if sym in self.cg.get(self.caller,[])and d['signature']==s and d['qualified_name']==t.fqn(f)and d['definition_evidence']['source_line']==line]
            need(len(choices)==1,'E_IDENTITY','call cannot join exact compiler body');sym,d=choices[0];mode='unique_body_anchor_signature_exact_cgraph_symbol'
        need(d['signature']==s and d['qualified_name']==t.fqn(f)and d['definition_evidence']['source_line']==line,'E_IDENTITY','compiler call declaration differs')
        args=indexed(t,i);abi=self.meta[d['DefID']]['abi'];need(len(args)==len(d['ports'])==len(abi),'E_TYPE','call arity/ABI')
        aa=[];prom=[]
        for n,(a,p,q)in enumerate(zip(args,d['ports'],abi)):
            ex=scalar(p['type']);tag=t.node(a)[0]
            if ex=='bool'and q=='i32'and self.kind(a)=='i32':
                # Only remove GCC's verified ABI widening at this formal bool
                # port; never remove a normal integer conversion elsewhere.
                if tag=='convert_expr':
                    z=self.operand(a,0);need(self.kind(z)=='bool','E_UNSUPPORTED','not verified bool ABI promotion');v=self.expr(z,depth+1)
                elif tag=='integer_cst':
                    w=int(t.word(a,'int'));need(w in (0,1),'E_UNSUPPORTED','noncanonical widened Boolean constant');v=({'op':'const','value':bool(w)},'bool',False)
                else:raise Refusal('E_UNSUPPORTED','unrecognized compiler Boolean ABI argument')
                prom.append(n)
            else:v=self.expr(a,depth+1)
            need(v[1]==ex,'E_TYPE','exact C++ formal type mismatch');aa.append(v)
        need(sum(z[2]for z in aa)<=1,'E_ORDER','multiple potentially trapping C++ call arguments')
        self.calls.append({'caller_symbol':self.caller,'callee_symbol':sym,'callee_DefID':d['DefID'],'compiler_tree_call_node':i,'callee_source_line':line,'selection_evidence':mode,'argument_order_scope':'pure at most one potentially trapping operand','verified_bool_abi_promotion_ports':prom})
        return {'op':'call','target':d['DefID'],'args':[{'port':p['PortID'],'value':v[0]}for v,p in zip(aa,d['ports'])]},kind,True
    def label(self,i,kind,field):
        t=self.t;need(t.node(i)[0]==kind,'E_UNSUPPORTED','not canonical compiler loop control node')
        a=t.ref(i,field);need(t.node(a)[0]=='label_decl'and t.ref(a,'scpe')==self.root and 'note: artificial' in t.node(a)[1],'E_UNSUPPORTED','not compiler artificial loop label');return a
    def loop(self,rows,depth):
        t=self.t;need(len(rows)>=5,'E_UNSUPPORTED','incomplete canonical pre-test loop')
        begin=self.label(rows[0],'goto_expr','labl');body=self.label(rows[1],'label_expr','name')
        condition_label=self.label(rows[-3],'label_expr','name');end=self.label(rows[-1],'label_expr','name')
        need(begin==condition_label and len({begin,body,end})==3 and t.node(rows[-2])[0]=='cond_expr','E_UNSUPPORTED','not canonical pre-test loop')
        test=rows[-2];a=self.label(self.operand(test,1),'goto_expr','labl');b=self.label(self.operand(test,2),'goto_expr','labl')
        need(a==body and b==end,'E_UNSUPPORTED','unexpected loop condition targets')
        jumps=collections.Counter(t.ref(j,'labl')for j,(tag,_)in t.nodes.items()if tag=='goto_expr')
        need(all(jumps[a]==1 for a in (begin,body,end)),'E_UNSUPPORTED','loop has extra/noncanonical jumps')
        cond,k,_=self.expr(self.operand(test,0));need(k=='bool','E_TYPE','loop condition must be Boolean')
        out=[]
        for s in rows[2:-3]:
            block,terminated=self.stmts(s,depth+1);need(not terminated,'E_UNSUPPORTED','loop body must not return')
            def noend(v):return all(z['op']!='end' and all(noend(z.get(k,[]))for k in ('body','else'))for z in v)
            need(noend(block),'E_UNSUPPORTED','loop early returns not admitted');out.extend(block)
        self.loops+=1;return [{'op':'activate','mode':'keep','cond':cond,'body':out}],False
    def stmts(self,i,depth=0):
        t=self.t;tag=t.node(i)[0];need(depth<=96,'E_RESOURCE','statement depth')
        if tag=='bind_expr':
            p=t.ref(i,'vars',True)
            if p is None:return self.stmts(t.ref(i,'body'),depth+1)
            nm=t.decl_name(p);need(nm in self.scopes and nm not in self.seen_scopes,'E_IDENTITY','current binder does not match compiler declaration chain')
            frame={'pending':[self.rawlocals[x['name']]for x in self.scopes[nm]],'bound':[]};need(frame['pending'][0]==p,'E_IDENTITY','binder first declaration differs')
            self.frames.append(frame);self.seen_scopes.add(nm);result,closed=self.stmts(t.ref(i,'body'),depth+1)
            need(not frame['pending'],'E_UNSUPPORTED','compiler declaration placeholders incomplete')
            self.frames.pop();self.active.difference_update(frame['bound']);return result,closed
        if tag=='decl_expr':
            need(self.frames and self.frames[-1]['pending'],'E_UNSUPPORTED','unmatched compiler declaration placeholder')
            f=self.frames[-1];a=f['pending'].pop(0);init=t.ref(a,'init');v,k,_=self.expr(init);need(k==self.kind(a),'E_TYPE','initializer type differs')
            id=self.d['DefID']+'/local/'+str(len(self.locals));self.local_ids[a]=(id,k);self.active.add(a);f['bound'].append(a)
            self.locals.append({'LocalID':id,'position':len(self.locals),'display_name':t.decl_name(a),'type':ld_type(t,a)})
            self.assigned+=1;return [{'op':'bind','target':id,'value':v}],False
        if tag=='statement_list':
            rows=indexed(t,i)
            if rows and t.node(rows[0])[0]=='goto_expr':return self.loop(rows,depth)
        if tag=='expr_stmt':return self.stmts(t.ref(i,'expr'),depth+1)
        if tag=='convert_expr' and t.node(t.ref(i,'type'))[0]=='void_type':return self.stmts(self.operand(i,0),depth+1)
        if tag=='modify_expr':
            a=self.operand(i,0);id,k=self.lref(a);v,vk,_=self.expr(self.operand(i,1));need(vk==k==self.kind(i),'E_TYPE','assignment type differs')
            self.assigned+=1;return [{'op':'bind','target':id,'value':v}],False
        if tag in ('preincrement_expr','postincrement_expr','predecrement_expr','postdecrement_expr'):
            a=self.operand(i,0);id,k=self.lref(a);v,q,_=self.expr(self.operand(i,1));need(k==q==self.kind(i)and k in ('i32','i64')and v['op']=='const_int'and int(v['bits_hex'],16)==1,'E_UNSUPPORTED','only statement direct scalar increment/decrement')
            # GCC decrement original may use explicit sub. Canonicalize to
            # checked add(-1) so re-export x-1 reimports exactly.
            if 'decrement' in tag:v=base.const(k,-1)
            self.arith+=1;self.assigned+=1
            return [{'op':'bind','target':id,'value':{'op':'int_binary','operator':'add','overflow':'checked','args':[{'op':'ref','id':id},v]}}],False
        return super().stmts(i,depth)
    def lower(self):
        obj,calls,arith=super().lower();need(self.seen_scopes==set(self.scopes)and not self.frames,'E_UNSUPPORTED','not all actual local binder scopes consumed')
        return obj,calls,(arith,self.assigned,self.loops),self.locals
def bodies(d,dumps,audit,entry):
    ds=[*d['functions'].values(),*d['template_instances'].values()];need(ds and len(ds)<=128 and all(x.get('definition_evidence')for x in ds)and not d['unmapped'],'E_UNSUPPORTED','complete bounded closed concrete functions required')
    bysym={x['definition_evidence']['compiler_mangled_symbol']:x for x in ds};need(len(bysym)==len(ds)and entry in bysym,'E_IDENTITY','explicit actual entry symbol missing')
    trees=sections(dumps['original'].decode());_,cg=cgraph(dumps['cgraph'].decode())
    need(set(trees)=={x['definition_evidence']['compiler_pretty_signature']for x in ds},'E_UNSUPPORTED','unexpected/unmapped compiler body')
    meta=language_meta(d,dumps['lang'].decode(),trees)
    out={};calls=[];counts={};locals={}
    for sym,x in bysym.items():
        e=x['definition_evidence'];l=ControlLower(bysym,cg,x,trees[e['compiler_pretty_signature']],meta);obj,rows,n,ls=l.lower();out[x['DefID']]=obj;calls.extend(rows);locals[x['DefID']]=ls
        key=(e['source_line'],x['qualified_name'])
        if key in counts:
            old,kind=counts[key];need(old==n and kind==x['kind']=='template_instance','E_UB','ambiguous source anchor/operation counts')
        counts[key]=(n,x['kind'])
    got=tuple(sum(v[0][i]for v in counts.values())for i in range(3))
    need(got==audit,'E_UB','arithmetic/assignment/loop tokens disappeared or changed multiplicity in GCC tree: '+str((got,audit)))
    graph={'schema':1,'entry':bysym[entry]['DefID'],'defs':out}
    adj={f:set()for f in out};sym2id={s:x['DefID']for s,x in bysym.items()}
    for c in calls:adj[sym2id[c['caller_symbol']]].add(c['callee_DefID'])
    seen=set();active=set()
    def visit(f):
        need(f not in active,'E_UNSUPPORTED','recursive call graph'); 
        if f in seen:return
        active.add(f)
        for q in adj[f]:visit(q)
        active.remove(f);seen.add(f)
    for f in out:visit(f)
    return graph,calls,locals,{k:v['abi']for k,v in meta.items()}
def wrap_dumps(raw,ns):
    with tempfile.TemporaryDirectory(prefix='bind-control-wrap-')as td:
        p=pathlib.Path(td);(p/'unit.ii').write_bytes(raw)
        rc,_,err=command([str(cpp.GPP),'-std=c++20','-O0','-fwrapv','-fno-strict-overflow','-Werror=return-type','-S','-fdump-lang-raw','-fdump-tree-original-raw','-fdump-ipa-cgraph','-x','c++-cpp-output','unit.ii','-o','out.s'],p)
        need(rc==0,'E_CPP_CHECK','GCC overflow control rejected: '+err.decode('utf-8','replace')[:1000])
        dumps={}
        for k,suffix in [('lang','.003l.raw'),('original','.005t.original'),('cgraph','.000i.cgraph')]:
            fs=list(p.glob('*'+suffix));need(len(fs)==1,'E_DUMP','control dump missing');dumps[k]=bounded(fs[0],cpp.MAX_DUMP)
        d=cpp.map_dumps(dumps['lang'].decode(),dumps['original'].decode(),dumps['cgraph'].decode(),ns)
        return d,dumps
def execute(source,namespace,entry,core,core_sha):
    raw=bounded(source,cpp.MAX_SOURCE);audit=source_audit(raw);d,dumps=cpp.inspect(source,namespace);need(d['source_sha256']==sha(raw),'E_PIN','input changed')
    g,calls,locals,abi=bodies(d,dumps,audit,entry)
    dw,wrap=wrap_dumps(raw,namespace);gg,_,ll,aa=bodies(dw,wrap,audit,entry)
    need(canonical(g)==canonical(gg)and locals==ll and abi==aa,'E_UB','signed wrap control differs from default compiler graph or local identity')
    need(core_sha==CORE_SHA and sha(bounded(core,64*1024*1024))==core_sha,'E_PIN','exact core required')
    with tempfile.TemporaryDirectory(prefix='bind-control-check-')as td:
        p=pathlib.Path(td)/'source.json';p.write_bytes(canonical(g));checks={}
        for f in sorted(g['defs']):
            r=subprocess.run([str(core),'check',str(p),'--entry',f,'--expect-source-sha',sha(canonical(g))],capture_output=True,timeout=60);x=json.loads(r.stdout)
            need(r.returncode==0 and x.get('ok')and x.get('independent_transport_verified')and x.get('effect_mask')==0,'E_CHECK','actual core source rejected: '+str(x)[:600]);checks[f]=x
        r=subprocess.run([str(core),'translate',str(p),'--expect-source-sha',sha(canonical(g))],capture_output=True,timeout=60);tr=json.loads(r.stdout)
        need(r.returncode==0 and tr.get('ok'),'E_CHECK','actual checked translation refused');ir=canonical(tr['ir']);need(sha(ir)==tr['checked_ir_sha256'],'E_CHECK','checked IR digest differs')
        q=pathlib.Path(td)/'ir.json';q.write_bytes(ir)
        for f in sorted(g['defs']):
            z=subprocess.run([str(core),'check-ir',str(q),'--entry',f,'--expect-ir-sha',sha(ir)],capture_output=True,timeout=60);j=json.loads(z.stdout)
            need(z.returncode==0 and j.get('ok')and j.get('independent_transport_verified'),'E_CHECK','independent checked IR refused');checks[f]['independent_readback_sha256']=j['checked_ir_sha256']
    need(sha(bounded(source,cpp.MAX_SOURCE))==sha(raw)and sha(cpp.GPP.read_bytes())==d['gcc_driver_sha256']and sha(bounded(core,64*1024*1024))==core_sha,'E_PIN','source/engine changed')
    return g,{'schema':'bind-cpp-executable-v1','admission_profile':PROFILE,'descriptor':d,'source_sha256':sha(raw),'program_source_sha256':sha(canonical(g)),'entry_symbol':entry,'actual_calls':calls,'local_bindings':locals,'compiler_abi_argument_types':abi,'checked_core_sha256':core_sha,'checks':checks,'source_token_counts':{'arithmetic':audit[0],'assignment_or_initialization':audit[1],'pretest_loop':audit[2]},'wrap_control_identical_graph':True,'coverage':'closed concrete signed scalar/Bool functions, initialized automatic scalar locals, assignments, ordered pre-test while/for loops without early exits; exact checked ordinary Bind','undefined_domain':'checked signed arithmetic on represented operations; detected compiler folds refused; no complete C++ UB proof; no equivalence on undefined execution'},tr,{**dumps,**{'wrap_'+k:v for k,v in wrap.items()}}
def main():
    a=argparse.ArgumentParser();a.add_argument('--source',required=True,type=pathlib.Path);a.add_argument('--namespace',required=True);a.add_argument('--entry-symbol',required=True);a.add_argument('--core',required=True,type=pathlib.Path);a.add_argument('--core-sha256',required=True);a.add_argument('--output',required=True,type=pathlib.Path);a.add_argument('--expect-input-sha256');p=a.parse_args()
    need(re.fullmatch('[A-Za-z0-9_.-]{1,128}',p.namespace)and re.fullmatch('_Z[A-Za-z0-9_]+',p.entry_symbol),'E_INPUT','explicit namespace and exact GCC entry')
    need(not os.path.lexists(p.output)and p.output.parent.is_dir(),'E_OUTPUT','new output directory required')
    need(p.expect_input_sha256 is None or p.expect_input_sha256==sha(bounded(p.source,cpp.MAX_SOURCE)),'E_PIN','raw input differs')
    g,m,tr,d=execute(p.source,p.namespace,p.entry_symbol,p.core,p.core_sha256)
    need(p.expect_input_sha256 is None or p.expect_input_sha256==m['source_sha256'],'E_PIN','source differs')
    p.output.mkdir()
    for n,x in [('source.json',g),('mapping.json',m),('translation-receipt.json',tr)]:(p.output/n).write_bytes(canonical(x)+b'\n')
    (p.output/'checked-ir.json').write_bytes(canonical(tr['ir']))
    for n,b in d.items():(p.output/(n+'.txt')).write_bytes(b)
    print(json.dumps({'ok':True,'source_sha256':m['program_source_sha256'],'functions':len(g['defs']),'calls':len(m['actual_calls']),'local_bindings':sum(map(len,m['local_bindings'].values())),'source_token_counts':m['source_token_counts'],'scope':m['coverage']}))
if __name__=='__main__':
    try:main()
    except Refusal as e:print(json.dumps({'ok':False,'code':e.code,'error':str(e)}));sys.exit(1)
    except (ValueError,OSError,KeyError,TypeError,IndexError,RecursionError,subprocess.TimeoutExpired)as e:print(json.dumps({'ok':False,'code':'E_DUMP','error':str(e)}));sys.exit(1)
