"""Opt-in checked IR symbolic witness search. No guessed business constraints."""
import argparse,copy,ctypes,hashlib,json,re,subprocess,time
from pathlib import Path
from call_flow_evidence import Evidence,journal,canon,sha
LO=-(1<<63);HI=(1<<63)-1
CORE='ee11a4aa7f8cc9af3e2e43cac17787cad6869dd59e676e4dc09f7ed0f951c4aa'
def raw(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def expr(op,*xs):return '('+op+' '+' '.join(xs)+')'
def integer(n):return str(n) if n>=0 else expr('-',str(-n))
def bounded(v):return expr('and',expr('<=',integer(LO),v),expr('<=',v,integer(HI)))
def write(p,x):p.write_bytes(canon(x))
class Solver:
    def __init__(self,decl,max_ms):
        self.decl=decl;self.max_ms=max_ms;self.z=ctypes.CDLL('libz3.so.4');z=self.z
        self.error_handler=ctypes.CFUNCTYPE(None,ctypes.c_void_p,ctypes.c_int)(lambda ctx,code:None)
        z.Z3_set_error_handler.argtypes=[ctypes.c_void_p,type(self.error_handler)];z.Z3_set_error_handler.restype=None
        for n,args,out in [('Z3_mk_config',[],ctypes.c_void_p),('Z3_mk_context',[ctypes.c_void_p],ctypes.c_void_p),('Z3_del_config',[ctypes.c_void_p],None),('Z3_del_context',[ctypes.c_void_p],None),('Z3_eval_smtlib2_string',[ctypes.c_void_p,ctypes.c_char_p],ctypes.c_char_p)]:
            f=getattr(z,n);f.argtypes=args;f.restype=out
    def run(self,guards,model=False):
        # Separate first SAT test avoids asking Z3 for a nonexistent model.
        aux=sorted(set(re.findall(r'\bs[ib][0-9]+\b',' '.join(guards))))
        all_decl=self.decl+[(v,'Int'if v[1]=='i'else'Bool')for v in aux]
        script='(set-option :timeout %d)\n'%self.max_ms+'\n'.join('(declare-const %s %s)'%(v,t) for v,t in all_decl)+'\n'+''.join('(assert '+g+')\n' for g in guards)+'(check-sat)\n'
        def invoke(s):
            cfg=self.z.Z3_mk_config();ctx=self.z.Z3_mk_context(cfg);self.z.Z3_del_config(cfg);self.z.Z3_set_error_handler(ctx,self.error_handler)
            try:return self.z.Z3_eval_smtlib2_string(ctx,s.encode()).decode()
            finally:self.z.Z3_del_context(ctx)
        result=invoke(script).strip();out={'status':result if result in ('sat','unsat','unknown') else 'unknown','smtlib':script,'response':result}
        if result=='sat'and model:
            script+='(get-value ('+' '.join(v for v,t in self.decl)+'))\n'
            s=invoke(script)
            matches=re.findall(r'\((p\d+)\s+(true|false|\d+|\(-\s+\d+\))\)',s)
            if not s.startswith('sat\n') or len(matches)!=len(self.decl):out['status']='unknown'
            else:out['model']={v:(val=='true' if val in ('true','false') else -int(re.search(r'\d+',val)[0]) if val.startswith('(') else int(val)) for v,val in matches}
            out['model_smtlib']=script;out['model_response']=s
        return out
def predict(ir,domain,max_states,max_ms,loop_backedges=0):
    fun=ir['functions'];root=fun[ir['entry']]
    require(ir['schema']==1 and not ir['imports'],'unsupported checked IR schema/imports')
    require(set(domain)=={p['id'] for p in root['ports']},'explicit root domain required')
    decl=[];guards=[];locals_={};names={}
    for i,p in enumerate(root['ports']):
        v='p'+str(i);names[v]=p['id'];d=domain[p['id']]
        if p['type']=='i64':
            require(set(d)=={'min','max'} and type(d['min'])is type(d['max'])is int and LO<=d['min']<=d['max']<=HI,'invalid explicit i64 bounds')
            decl.append((v,'Int'));guards.append(expr('and',expr('<=',integer(d['min']),v),expr('<=',v,integer(d['max']))));locals_[p['slot']]=('Int',v)
        elif p['type']=='bool':
            require(set(d)=={'values'}and d['values'] and all(type(b)is bool for b in d['values'])and len(set(d['values']))==len(d['values']),'invalid Bool set')
            decl.append((v,'Bool'));locals_[p['slot']]=('Bool',v)
            if len(d['values'])==1:guards.append(v if d['values'][0] else expr('not',v))
        else:raise ValueError('unsupported root type')
    require(decl,'explicit input expected')
    # Prefixes record reaching each branch outcome, even if later execution traps.
    prefixes={};complete=[];unknown=[];states=[([{'f':ir['entry'],'pc':0,'locals':locals_,'stack':[],'backedges':{}}],guards,[],[])];work=0
    solver=Solver(decl,max_ms) if loop_backedges else None;proofs={};cutoffs=[];pruned=0;queries=0;symbols=0
    def feasible(g):
        nonlocal queries
        k=tuple(g)
        if k in proofs:return proofs[k]
        if queries>=128:return {'status':'unknown','reason':'loop symbolic query budget'}
        queries+=1;proofs[k]=solver.run(g);return proofs[k]
    while states:
        frames,g,path,dispatch=states.pop()
        if work>=max_states:unknown.append('symbolic state budget');break
        work+=1
        try:
            fr=frames[-1];f=fun[fr['f']];pc=fr['pc'];ins=f['code'][pc];op=ins['op'];fr['pc']+=1;st=fr['stack'];loc=fr['locals']
            if loop_backedges:dispatch=dispatch+[(f['id'],pc,ins['path'],len(st))]
            require(not f['effect_mask'] and not f['type_params'] and not f['may_pause'] and not f['requires_atomic'] and f['returns'] in ('i64','bool') and all(p['type'] in ('i64','bool') for p in f['ports']),'unsupported activation')
            if op=='const':
                x=ins['literal'];require(type(x)in (int,bool),'non-scalar literal');st.append(('Bool',str(x).lower())if type(x)is bool else ('Int',integer(x)))
            elif op=='load':st.append(loc[ins['a']])
            elif op=='bind':loc[ins['a']]=st.pop()
            elif op=='unbind':del loc[ins['a']]
            elif op=='jump':
                if ins['a']<=pc:
                    require(loop_backedges>0,'loop/backedge unsupported')
                    n=fr['backedges'].get(pc,0)
                    if n>=loop_backedges:
                        q=feasible(g);cutoffs.append({'definition':f['id'],'source_pc':pc,'target_pc':ins['a'],'allowed_backedges_per_activation':loop_backedges,'query':q,'prefix_dispatches':len(dispatch)})
                        if q['status']!='unsat':unknown.append('feasible or undecided loop cutoff '+f['id']+':'+str(pc))
                        continue
                    fr['backedges'][pc]=n+1
                fr['pc']=ins['a']
            elif op=='jump_false':
                t,x=st.pop();require(t=='Bool'and ins['a']>pc,'non-Bool or backedge unsupported')
                for b in (False,True):
                    key=(f['id'],pc,ins['path'],b);gg=g+[x if b else expr('not',x)]
                    prefixes.setdefault(key,[]).append(gg)
                    if loop_backedges and feasible(gg)['status']=='unsat':
                        pruned+=1;continue
                    ff=copy.deepcopy(frames);ff[-1]['pc']=pc+1 if b else ins['a'];states.append((ff,gg,path+[key],dispatch))
                continue
            elif op=='prim':
                b=ins['b'];xs=st[-b:];del st[-b:];ts=[t for t,v in xs];vs=[v for t,v in xs];p=ins['primitive']
                if p in ('add','sub','mul')and ts==['Int']*2:
                    v=expr({'add':'+','sub':'-','mul':'*'}[p],*vs);g=g+[bounded(v)];y=('Int',v)
                elif p=='div'and ts==['Int']*2:
                    a,z=vs;g=g+[expr('not',expr('=',z,'0')),expr('not',expr('and',expr('=',a,integer(LO)),expr('=',z,integer(-1))))]
                    aa=expr('ite',expr('<',a,'0'),expr('-',a),a);zz=expr('ite',expr('<',z,'0'),expr('-',z),z)
                    q=expr('div',aa,zz);q=expr('ite',expr('=',expr('<',a,'0'),expr('<',z,'0')),q,expr('-',q))
                    y=('Int',q)
                elif p in ('lt','le','gt','ge')and ts==['Int']*2:y=('Bool',expr({'lt':'<','le':'<=','gt':'>','ge':'>='}[p],*vs))
                elif p in ('eq','ne')and len(ts)==2 and ts[0]==ts[1]:
                    v=expr('=',*vs);y=('Bool',v if p=='eq'else expr('not',v))
                elif p in ('and','or','not')and ts==['Bool']*(1 if p=='not'else 2):y=('Bool',expr(p,*vs))
                elif p=='select'and len(ts)==3 and ts[0]=='Bool'and ts[1]==ts[2]:y=(ts[1],expr('ite',*vs))
                else:raise ValueError('unsupported primitive '+p)
                require(len(y[1])<=120000,'symbolic expression budget')
                if loop_backedges:
                    # SSA auxiliary values retain exact computation equality and avoid exponential substitution.
                    # They are existentially bound by the SMT formula, never returned as input witnesses.
                    symbols+=1;v=('si' if y[0]=='Int' else 'sb')+str(symbols)
                    g=g+[expr('=',v,y[1])];y=(y[0],v)
                st.append(y)
            elif op=='call':
                k=ins['a'];callee=fun[k];cnt=ins['b'];edges=ins['edges'];require(k not in [r['f']for r in frames] and cnt==len(edges)==len(callee['ports']) and sorted(edges)==list(range(cnt)),'recursive/dynamic call unsupported')
                xs=st[-cnt:]if cnt else []; 
                if cnt:del st[-cnt:]
                ll={callee['ports'][edge]['slot']:value for edge,value in zip(edges,xs)}
                frames.append({'f':k,'pc':0,'locals':ll,'stack':[],'backedges':{}})
            elif op=='end':
                require(len(st)==1,'unexpected return stack');y=st.pop();frames.pop()
                if not frames:complete.append((g,path,y,dispatch));continue
                frames[-1]['stack'].append(y)
            else:raise ValueError('unsupported opcode '+op)
            states.append((frames,g,path,dispatch))
        except (ValueError,IndexError,KeyError)as e:unknown.append(str(e))
    return decl,names,prefixes,complete,unknown,work,proofs,cutoffs,pruned,queries
def run(core,source,request,out,max_states,max_ms,trace_limit,loop_backedges=0):
    require(raw(core)==CORE,'wrong exact observer core')
    require(not out.exists(),'new output dir required');out.mkdir(parents=True)
    source_raw=raw(source);request_raw=raw(request);doc=json.loads(source.read_bytes());req=json.loads(request.read_bytes());require(set(req)=={'domain','baseline'},'explicit domain and baseline required')
    def command(tag,*args):
        r=subprocess.run([str(core),*map(str,args)],capture_output=True,timeout=30)
        (out/(tag+'.stdout')).write_bytes(r.stdout);(out/(tag+'.stderr')).write_bytes(r.stderr)
        return json.loads(r.stdout),r.returncode
    t,rc=command('translate','translate',source,'--expect-source-sha',sha(doc));require(rc==0 and t['independent_transport_verified'],'source admission failed')
    ir=t['ir'];h=sha(ir);ip=out/'checked-ir.json';write(ip,ir)
    c,rc=command('check-ir','check-ir',ip,'--expect-ir-sha',h,'--revision','1');require(rc==0 and c['checked_ir_sha256']==h==c['checked_ir_raw_sha256'],'independent IR admission failed')
    def actual(tag,args):
        common=['--args',canon(args).decode(),'--budget','100000','--trace-limit',trace_limit,'--revision','1','--call-flow-trace']
        a,ra=command(tag+'-source','run',source,'--expect-source-sha',sha(doc),*common)
        z,rz=command(tag+'-ir','run-ir',ip,'--expect-ir-sha',h,*common)
        if ra or rz or not a.get('ok')or not z.get('ok'):return {'status':'UNKNOWN','reason':'actual execution rejected or trapped'}
        if not (a['value']==z['value'] and a['steps']==z['steps'] and a['trace']['events']==z['trace']['events']):return {'status':'UNKNOWN','reason':'actual source/IR divergence'}
        for k,x,p,d in [('source',a,source,sha(doc)),('checked-ir',z,ip,h)]:
            lock={'core_sha256':CORE,'raw_program_sha256':raw(p),'kind':k,'expected_canonical_sha256':d,'revision':1,'authority':None}
            j=journal(lock,doc['entry'],tag,args,x,0,trace_limit);write(out/(tag+'-'+k+'-journal.json'),j)
            if Evidence(j,ir,CORE).report()['status']!='verified_complete':return {'status':'UNKNOWN','reason':'incomplete verified trace'}
        path=[(e['definition'],e['pc'],e['path'],e['condition'])for e in a['trace']['events']if e['kind']=='branch']
        result={'status':'verified_actual','branch_path':[list(x)for x in path],'value':a['value'],'steps':a['steps'],'args':args}
        if loop_backedges:result['dispatch_path']=[[e['definition'],e['pc'],e['path'],e['stack_before']]for e in a['trace']['events']if e['kind']=='call_flow_instruction']
        return result
    decl,names,prefixes,complete,unknown,work,proofs,cutoffs,pruned,loop_queries=predict(ir,req['domain'],max_states,max_ms,loop_backedges)
    def within(args):
        if set(args)!=set(req['domain']):return False
        return all((type(args[k])is int and d['min']<=args[k]<=d['max'])if 'min'in d else (type(args[k])is bool and args[k]in d['values'])for k,d in req['domain'].items())
    require(within(req['baseline']),'baseline outside explicit domain')
    baseline=actual('baseline',req['baseline']);write(out/'baseline.json',baseline)
    all_edges={(f['id'],i['pc'],i['path'],b)for f in ir['functions']for i in f['code']if i['op']=='jump_false'for b in (False,True)}
    observed={tuple(x)for x in baseline.get('branch_path',[])}
    solver=Solver(decl,max_ms);predictions=[];queries=0;limit=64
    def query(g,model=False):
        nonlocal queries
        if not model and tuple(g)in proofs:return proofs[tuple(g)]
        if queries>=limit:return {'status':'unknown','reason':'query budget'}
        queries+=1;return solver.run(g,model)
    for edge in sorted(all_edges-observed):
        row={'edge':list(edge),'status':'UNKNOWN','prefix_queries':[]}
        for g in prefixes.get(edge,[]):row['prefix_queries'].append(query(g))
        if not unknown and all(q['status']=='unsat'for q in row['prefix_queries']):
            row['status']='PROVEN_UNREACHABLE_UNDER_DOMAIN'
        else:
            for g,path,y,dispatch in complete:
                if edge not in path:continue
                q=query(g,True)
                row.setdefault('candidate_queries',[]).append(q)
                if q['status']=='sat' and 'model'in q:
                    args={names[v]:x for v,x in q['model'].items()}
                    if within(args):
                        row.update(status='PREDICTED_WITNESS',args=args,predicted_path=[list(x)for x in path])
                        if loop_backedges:row['predicted_dispatch_path']=[list(x)for x in dispatch]
                        break
        predictions.append(row)
    # Immutable pre-execution plan (exclusive creation and hash); no prediction from candidate observations.
    plan={'schema':'bind.branch-witness-plan-v1','source_sha256':sha(doc),'checked_ir_sha256':h,'core_sha256':CORE,'request_raw_sha256':request_raw,'source_raw_sha256':source_raw,'baseline':baseline,'symbolic_work':work,'unknown_reasons':unknown,'solver_queries':queries,'solver_library_raw_sha256':raw(Path('/usr/lib/x86_64-linux-gnu/libz3.so.4')) if Path('/usr/lib/x86_64-linux-gnu/libz3.so.4').is_file() else None,'rows':predictions,'scope':'root entry, explicit input domain, synchronous acyclic i64/Bool checked IR; unreachable concerns branch prefixes, not later return'}
    if loop_backedges:
        plan.update(schema='bind.branch-witness-loop-plan-v1',scope='root entry, explicit input domain, synchronous i64/Bool static checked IR; backedge bound per PC per activation; no unreachable claim after feasible cutoff',loop_backedges_per_activation=loop_backedges,loop_cutoff_queries=cutoffs,symbolic_pruned_infeasible_prefixes=pruned,symbolic_prefix_queries=loop_queries,symbolic_prefix_proofs=[{'guard_sha256':sha(list(k)),'query':v}for k,v in proofs.items()])
    pp=out/'prediction.json';write(pp,plan);ph=raw(pp)
    rows=[]
    for i,r in enumerate(predictions):
        v={'edge':r['edge'],'status':r['status']}
        if r['status']=='PREDICTED_WITNESS':
            a=actual('candidate-'+str(i),r['args']);v['actual']=a
            v['status']='VERIFIED_WITNESS' if a['status']=='verified_actual' and a['branch_path']==r['predicted_path'] and r['edge']in a['branch_path'] and (not loop_backedges or a['dispatch_path']==r['predicted_dispatch_path']) else 'UNKNOWN'
        rows.append(v)
    require(raw(pp)==ph and raw(source)==source_raw and raw(request)==request_raw and raw(core)==CORE,'source/request/core/prediction changed during execution')
    result={'schema':'bind.branch-witness-result-v1','prediction_raw_sha256':ph,'rows':rows,'source_unchanged':True,'scope':plan['scope'],'business_approval':'not inferred; no approved goal or source edited'}
    if loop_backedges:result.update(schema='bind.branch-witness-loop-result-v1',loop_backedges_per_activation=loop_backedges,domain_exploration_complete=not unknown)
    write(out/'result.json',result);return result
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--core',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--request',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--max-states',type=int,default=4000);p.add_argument('--solver-ms',type=int,default=500);p.add_argument('--trace-limit',type=int,default=2048);p.add_argument('--loop-backedges',type=int,default=0);a=p.parse_args()
    require(1<=a.max_states<=4000 and 1<=a.solver_ms<=1000 and 1<=a.trace_limit<=8192 and 0<=a.loop_backedges<=8,'bounded resource settings required')
    print(json.dumps(run(a.core,a.source,a.request,a.output,a.max_states,a.solver_ms,a.trace_limit,a.loop_backedges),ensure_ascii=False))
