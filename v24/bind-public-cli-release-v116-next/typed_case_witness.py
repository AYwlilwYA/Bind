"""Finite typed checked-IR case prediction. Concrete static simulation over
an explicit finite input domain, NOT SMT, not a business-rule generator.
Only selected candidate inputs are executed in the actual VM after freezing
predictions. Exhaustive unreachable requires actual verification of all
finite inputs. Unsupported semantics and budget are UNKNOWN.
"""
from dataclasses import dataclass
from pathlib import Path
import copy,itertools,json,hashlib,subprocess
from experiments.object_view import Error,need,canon,sha
import typed_match_evidence as ev
import typed_match_observer as observer
CORE=ev.CORE
LO=-(1<<63);HI=(1<<63)-1
class Unknown(ValueError):pass
def require(b,s):
    if not b:raise Unknown(s)
def raw(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):p.write_bytes(canon(x))
def read(p):return json.loads(p.read_bytes())
@dataclass(frozen=True)
class MapValue:
    type:dict
    entries:dict
@dataclass(frozen=True)
class SumValue:
    type:dict
    case:str
    payload:object
def typed_value(x,t,external=False):
    if isinstance(t,str):
        require(t in ('i64','bool','text','unit') and type(x)is {'i64':int,'bool':bool,'text':str,'unit':type(None)}[t],'unsupported/wrong concrete scalar type')
        if t=='i64':require(LO<=x<=HI,'i64 overflow')
        return x
    require(isinstance(t,dict)and len(t)==1,'unsupported concrete type')
    if 'record'in t:
        require(type(x)is dict and set(x)==set(t['record']),'record shape differs')
        return {k:typed_value(x[k],s,external)for k,s in t['record'].items()}
    if 'list'in t:
        require(type(x)is list and len(x)<=256,'unsupported list shape/size')
        return [typed_value(v,t['list'],external)for v in x]
    if 'map'in t:
        if isinstance(x,MapValue):require(x.type==t,'invariant map witness differs');x=x.entries
        else:require(external,'static map value lacks exact witness')
        require(type(x)is dict and len(x)<=128 and all(type(k)is str for k in x),'map shape differs')
        return MapValue(t,{k:typed_value(v,t['map'],external)for k,v in x.items()})
    if 'sum'in t:
        require(isinstance(x,SumValue)and x.type==t and x.case in t['sum'],'sum witness differs; raw external Sum input not admitted in this model')
        return SumValue(t,x.case,typed_value(x.payload,t['sum'][x.case]))
    raise Unknown('unsupported concrete type')
def inspect(x):
    if isinstance(x,MapValue):return {'entries':{k:inspect(v)for k,v in x.entries.items()},'type':x.type}
    if isinstance(x,SumValue):return {'case':x.case,'value':inspect(x.payload)}
    if type(x)is dict:return {k:inspect(v)for k,v in x.items()}
    if type(x)is list:return [inspect(v)for v in x]
    return x
def eq(a,b):return type(a)is type(b)and sha(inspect(a))==sha(inspect(b))
def integer(x):require(type(x)is int and LO<=x<=HI,'checked i64 arithmetic');return x
def boolean(x):require(type(x)is bool,'Bool required');return x
def primitive(n,x):
    def ar(k):require(len(x)==k,'checked primitive arity differs')
    if n in ('add','sub','mul'):
        ar(2);a,b=map(integer,x);return integer(a+b if n=='add'else a-b if n=='sub'else a*b)
    if n in ('lt','le','gt','ge'):
        ar(2);a,b=map(integer,x);return {'lt':a<b,'le':a<=b,'gt':a>b,'ge':a>=b}[n]
    if n in ('eq','ne'):
        ar(2);v=eq(*x);return v if n=='eq'else not v
    if n=='not':ar(1);return not boolean(x[0])
    if n in ('and','or'):
        ar(2);a,b=map(boolean,x);return a and b if n=='and'else a or b
    if n=='select':ar(3);return x[1]if boolean(x[0])else x[2]
    if n=='len':
        ar(1);a=x[0];require(isinstance(a,MapValue)or type(a)in (list,dict,str),'unsupported len');return integer(len(a.entries if isinstance(a,MapValue)else a))
    if n in ('has','get'):
        ar(2);a,k=x
        if isinstance(a,MapValue):a=a.entries
        if type(a)is dict:
            require(type(k)is str,'map/record key must be text')
            if n=='has':return k in a
            require(k in a,'missing keyed value: path not complete');return a[k]
        if type(a)is list and n=='get':
            integer(k);require(0<=k<len(a),'list bounds: path not complete');return a[k]
        raise Unknown('unsupported has/get operand')
    if n=='append':
        ar(2);a,v=x;require(type(a)is list and len(a)<256,'unsupported append/list bound');return [*a,v]
    if n=='put':
        ar(3);a,k,v=x;require(isinstance(a,MapValue)and type(k)is str and len(a.entries)<=128,'unsupported put map operand')
        return MapValue(a.type,{**a.entries,k:typed_value(v,a.type['map'])})
    raise Unknown('unsupported primitive '+n)
OPS={'const','load','bind','unbind','list','record','prim','call','jump','jump_false','end','dup','pop','match'}
def predict(ir,args,max_steps):
    fn={f['index']:f for f in ir['functions']};entry=fn[ir['entry']]
    require(ir['schema']==5 and not ir['imports']and not ir['constraints']and not ir['atomic_regions'],'unsupported typed checked IR scope')
    require(set(args)=={p['id']for p in entry['ports']},'exact root args required')
    require(all(not f['effect_mask']and not f['may_pause']and not f['requires_atomic']and not f['type_params']and ev.type_ok(f['returns'])and all(ev.type_ok(p['type'])for p in f['ports']) and (ev.typed(f)or f['exits']==['value'])for f in fn.values()),'unsupported checked typed activation')
    def frame(f,ports,external=False):
        require(len(ports)==len(f['ports']),'checked call port coverage differs')
        return {'fn':f,'pc':0,'stack':[],'locals':{p['slot']:typed_value(ports[p['id']],p['type'],external)for p in f['ports']}}
    frames=[frame(entry,args,True)];dispatch=[];branches=[];matches=[];steps=0
    def pop(f,n):
        require(type(n)is int and 0<=n<=len(f['stack']),'checked abstract stack underflow')
        if not n:return []
        a=f['stack'][-n:];del f['stack'][-n:];return a
    while frames:
        require(steps<max_steps,'static dispatch budget exhausted');steps+=1
        f=frames[-1];d=f['fn'];pc=f['pc'];require(0<=pc<len(d['code']),'checked dispatch PC differs');i=d['code'][pc];op=i['op'];require(i['pc']==pc and op in OPS,'unsupported checked opcode '+op)
        dispatch.append([d['id'],pc,i['path'],len(f['stack'])]);f['pc']=pc+1;st=f['stack'];loc=f['locals']
        if op=='const':
            v=i['literal'];require(type(v)in (int,bool,str,type(None)),'unsupported non-scalar const')
            if type(v)is int:integer(v)
            st.append(v)
        elif op=='load':require(i['a']in loc,'unbound checked slot');st.append(loc[i['a']])
        elif op=='bind':loc[i['a']]=pop(f,1)[0]
        elif op=='unbind':loc.pop(i['a'],None)
        elif op=='list':st.append(pop(f,i['a']))
        elif op=='record':
            keys=i['literal'];require(len(keys)==i['a'] and len(set(keys))==len(keys),'checked record table differs');st.append(dict(zip(keys,pop(f,i['a']))))
        elif op=='dup':require(st,'empty duplicate');st.append(st[-1])
        elif op=='pop':pop(f,1)
        elif op=='prim':
            require('literal'not in i,'attempt primitive outside static model');st.append(primitive(i['primitive'],pop(f,i['b'])))
        elif op=='jump':f['pc']=i['a']
        elif op=='jump_false':
            cond=boolean(pop(f,1)[0]);f['pc']=pc+1 if cond else i['a'];branches.append([d['id'],pc,i['path'],cond,f['pc']])
        elif op=='call':
            callee=fn[i['a']];edges=i['edges'];require(len(frames)<64 and callee['index']not in [q['fn']['index']for q in frames]and len(edges)==i['b']==len(callee['ports'])and sorted(edges)==list(range(len(edges))),'unsupported recursion/call port scope')
            vals=pop(f,i['b']);frames.append(frame(callee,{callee['ports'][z]['id']:v for z,v in zip(edges,vals)}))
        elif op=='variant':
            t=i['type'];c=i['case'];require(type(t)is dict and set(t)=={'sum'} and c in t['sum'],'checked variant witness differs')
            st.append(SumValue(t,c,typed_value(pop(f,1)[0],t['sum'][c])))
        elif op=='match':
            v=pop(f,1)[0];require(isinstance(v,SumValue)and v.type==i['type'],'actual predicted sum witness differs')
            arms={r['case']:r for r in i['arms']};require(set(arms)==set(v.type['sum'])and v.case in arms,'checked exhaustive arm table differs');arm=arms[v.case]
            if arm['bind_slot']>=0:loc[arm['bind_slot']]=v.payload
            f['pc']=arm['target_pc'];matches.append({'definition':d['id'],'pc':pc,'path':i['path'],'case':v.case,'payload':inspect(v.payload),'bind_slot':arm['bind_slot'],'successor_pc':f['pc']})
        elif op=='end':
            v=pop(f,1)[0];require(not st and 0<=i['a']<len(d['exits']),'checked End differs')
            if ev.typed(d):
                c=d['exits'][i['a']];v=SumValue(d['returns'],c,typed_value(v,d['returns']['sum'][c]))
            else:v=typed_value(v,d['returns'])
            frames.pop()
            if not frames:return {'status':'predicted_normal','value':inspect(v),'steps':steps,'dispatch_path':dispatch,'branches':branches,'matches':matches}
            frames[-1]['stack'].append(v)
    raise Unknown('no normal return')
def field(v,p):
    for k in p:
        require(type(k)is int and type(v)is list and 0<=k<len(v)or type(k)is str and type(v)is dict and k in v,'explicit axis path not present')
        v=v[k]
    return v
def domain(req,max_inputs):
    require(set(req)=={'schema','baseline','axes'}and req['schema']=='bind.typed-case-domain-v1'and type(req['baseline'])is dict and type(req['axes'])is list and 1<=len(req['axes'])<=8,'explicit baseline and finite axes required')
    base=req['baseline'];axes=[];total=1
    for a in req['axes']:
        require(set(a)in ({'path','values'},{'path','range'},{'path','unbounded'}),'exact axis shape')
        p=a['path'];require(type(p)is list and 1<=len(p)<=16,'axis path required');b=field(base,p)
        require(not any(p[:len(q)]==q or q[:len(p)]==p for q,_ in axes),'overlapping axis paths')
        if 'unbounded'in a:
            require(a['unbounded']is True,'unbounded axis marker');return None,'explicit unbounded axis',None
        if 'values'in a:
            vals=a['values'];require(type(vals)is list and vals,'nonempty finite values');require(len({sha(x)for x in vals})==len(vals),'duplicate axis value');count=len(vals)
        else:
            r=a['range'];require(set(r)=={'min','max'}and type(r['min'])is type(r['max'])is int and LO<=r['min']<=r['max']<=HI,'inclusive exact integer range');count=r['max']-r['min']+1
            if total*count>max_inputs:return None,'finite Cartesian input budget (at least '+str(total*count)+')',None
            vals=list(range(r['min'],r['max']+1))
        require(any(sha(b)==sha(v)for v in vals),'baseline outside explicit axis')
        total*=count
        if total>max_inputs:return None,'finite Cartesian input budget (at least '+str(total)+')',None
        axes.append((p,vals))
    inputs=[]
    for vals in itertools.product(*(vals for _,vals in axes)):
        x=copy.deepcopy(base)
        for (p,_),v in zip(axes,vals):field(x,p[:-1])[p[-1]]=copy.deepcopy(v)
        inputs.append(x)
    return inputs,None,total
def actual_path(j,ir):
    g=ev.Evidence(j,ir).report()
    if g['status']!='verified_complete':return {'status':'UNKNOWN','reason':'incomplete actual typed trace'}
    a=j['actual'];fs={f['id']:f for f in ir['functions']};dis=[];branches=[];matches=[]
    for e in a['trace']['events']:
        if e['kind']=='typed_flow_instruction':dis.append([e['definition'],e['pc'],e['path'],e['stack_before']])
        elif e['kind']=='branch':branches.append([e['definition'],e['pc'],e['path'],e['condition'],e['successor_pc']])
        elif e['kind']=='match':
            t=fs[e['definition']]['code'][e['pc']]['type']['sum'][e['case']]
            matches.append({'definition':e['definition'],'pc':e['pc'],'path':e['path'],'case':e['case'],'payload':ev.value(e['payload'],t),'bind_slot':e['bind_slot'],'successor_pc':e['successor_pc']})
    return {'status':'actual_complete','value':a['value'],'steps':a['steps'],'dispatch_path':dis,'branches':branches,'matches':matches}
def verify_prediction(p,a):
    return p['status']=='predicted_normal'and a['status']=='actual_complete'and all(p[k]==a[k]for k in ('value','steps','dispatch_path','branches','matches'))
def key(m):return (m['definition'],m['pc'],m['path'],m['case'])
def run(core,source,request,out,max_inputs=64,max_static_steps=12000,trace_limit=2048,verify_all=False):
    need(1<=max_inputs<=128 and 1<=max_static_steps<=50000 and 1<=trace_limit<=16384,'E_RESOURCE','bounded finite case prediction settings required')
    need(raw(core)==CORE and raw(ev.__file__)=='efe46f33bb1e429c1f21d1aff7bcbf5ab34215695b874b8d3b9cabd3765ad286'and raw(observer.__file__)=='b9b09a4bdc2a0a1213ebadd7417b2d57440a8c482fd8d0c2e55d4af52c4d9be6','E_ENGINE','exact V39 typed actual observer required')
    need(not out.exists(),'E_INPUT','new typed case evidence directory required')
    sr=raw(source);rr=raw(request);doc=read(source);req=read(request);need(req.get('schema')=='bind.typed-case-domain-v1','E_INPUT','explicit typed case witness request required')
    # The domain generator is not a language parser or business oracle.
    try:inputs,domain_reason,count=domain(req,max_inputs)
    except Unknown as e:raise Error('E_INPUT',str(e))
    out.mkdir(parents=True)
    def cmd(tag,*args):
        q=subprocess.run([str(core),*map(str,args)],capture_output=True,timeout=30);(out/(tag+'.stdout')).write_bytes(q.stdout);(out/(tag+'.stderr')).write_bytes(q.stderr)
        x=json.loads(q.stdout);need(q.returncode==0 and x.get('ok'),'E_TARGET_UNSUPPORTED','source/IR actual admission: '+str(x.get('code'))+': '+str(x.get('message')));return x
    t=cmd('translate','translate',source,'--expect-source-sha',sha(doc));ir=t['ir'];h=sha(ir);ip=out/'checked-ir.json';save(ip,ir)
    need(t['independent_transport_verified']and t['checked_ir_sha256']==h,'E_PIN','checked IR pin differs')
    c=cmd('check-ir','check-ir',ip,'--expect-ir-sha',h,'--revision',1);need(c['checked_ir_sha256']==c['checked_ir_raw_sha256']==h,'E_PIN','independent checked IR pin differs')
    targets=sorted({(f['id'],i['pc'],i['path'],arm['case'])for f in ir['functions']for i in f['code']if i['op']=='match'for arm in i['arms']})
    need(targets and len(targets)<=128,'E_SCOPE','actual finite typed match arms required')
    def actual(tag,args):
        p=out/tag
        try:
            z=observer.run(core,source,args,p,trace_limit)
            need(read(p/'checked-ir.json')==ir,'E_PIN','actual candidate checked IR differs')
            a=actual_path(read(p/'source-journal.json'),ir);b=actual_path(read(p/'checked-ir-journal.json'),ir)
            need(a==b,'E_EVIDENCE','actual source/IR predicted path differences')
            return a
        except (ValueError,OSError,KeyError,TypeError)as e:
            return {'status':'UNKNOWN','reason':str(e)}
    baseline_args=req['baseline'];baseline=actual('baseline',baseline_args)
    seen={key(m)for m in baseline.get('matches',[])}if baseline['status']=='actual_complete'else set()
    base_key=sha(baseline_args)
    unseen=[k for k in targets if k not in seen];models=[];left=max_static_steps
    if inputs is not None:
        for x in inputs:
            budget=min(4096,left)
            if budget<=0:p={'status':'UNKNOWN','reason':'aggregate static dispatch budget'}
            else:
                try:p=predict(ir,x,budget);left-=p['steps']
                except (Unknown,KeyError,IndexError,TypeError)as e:
                    p={'status':'UNKNOWN','reason':str(e)};left-=budget
            models.append({'args':x,'args_sha256':sha(x),'prediction':p})
    base_model=next((m['prediction']for m in models if m['args_sha256']==base_key),None)
    calibrated=base_model is not None and verify_prediction(base_model,baseline)
    model_complete=inputs is not None and len(models)==count and all(m['prediction']['status']=='predicted_normal'for m in models)
    proposals=[]
    if calibrated:
        for k in unseen:
            found=next((m for m in models if m['prediction']['status']=='predicted_normal'and k in {key(z)for z in m['prediction']['matches']}),None)
            proposals.append({'target':list(k),'prediction_args_sha256':found['args_sha256']if found else None,'prediction_status':'PREDICTED_CASE'if found else'NO_PREDICTED_CASE'})
    else:proposals=[{'target':list(k),'prediction_args_sha256':None,'prediction_status':'UNKNOWN'}for k in unseen]
    plan={'schema':'bind.typed-case-prediction-v1','core_sha256':CORE,'source_raw_sha256':sr,'request_raw_sha256':rr,'source_sha256':sha(doc),'checked_ir_sha256':h,'domain_count':count,'domain_reason':domain_reason,'static_dispatch_budget':max_static_steps,'static_dispatch_budget_remaining':left,'baseline':baseline,'seen_actual_cases':[list(k)for k in sorted(seen)],'baseline_prediction_matches_actual':calibrated,'finite_model_complete':model_complete,'concrete_static_models':models,'uncovered_case_predictions':proposals,'verify_all_requested':verify_all,'scope':'transparent finite checked-IR concrete static prediction before candidate actual execution; not SMT, not guessed business intent'}
    pp=out/'prediction.json';save(pp,plan);ph=raw(pp)
    selected={x['prediction_args_sha256']for x in proposals if x['prediction_args_sha256']}
    exhaustive=verify_all and model_complete and calibrated and count<=32
    if exhaustive:selected.update(m['args_sha256']for m in models)
    validated={base_key:{'status':'VERIFIED'if calibrated else'UNKNOWN','actual':baseline}}
    executed=0
    for k in sorted(selected-{base_key}):
        m=next(m for m in models if m['args_sha256']==k);a=actual('candidate-'+str(executed),m['args']);executed+=1
        validated[k]={'status':'VERIFIED'if verify_prediction(m['prediction'],a)else'UNKNOWN','actual':a}
    domain_verified=bool(exhaustive and all(validated.get(m['args_sha256'],{}).get('status')=='VERIFIED'for m in models))
    rows=[]
    for p in proposals:
        k=tuple(p['target']);x=p['prediction_args_sha256'];v=validated.get(x,{});r={'case':p['target'],'status':'UNKNOWN'}
        if x and v.get('status')=='VERIFIED'and k in {key(q)for q in v['actual']['matches']}:
            r.update(status='VERIFIED_CASE_WITNESS',args_sha256=x,args=next(m['args']for m in models if m['args_sha256']==x),actual_matches=v['actual']['matches'],actual_value=v['actual']['value'],actual_steps=v['actual']['steps'])
        elif not x and domain_verified:r.update(status='PROVEN_UNREACHABLE_IN_VERIFIED_FINITE_DOMAIN',domain_count=count,reason='every explicit legal finite input statically predicted and separately actual source/IR verified')
        else:r['reason']='incomplete/unsupported domain, calibration, prediction, or actual witness; no proved absence'
        rows.append(r)
    need(raw(pp)==ph and raw(source)==sr and raw(request)==rr and raw(core)==CORE,'E_PIN','source/request/core/frozen prediction changed during actual execution')
    result={'ok':True,'schema':'bind.typed-case-witness-v1','prediction_raw_sha256':ph,'rows':rows,'domain_count':count,'finite_model_complete':model_complete,'all_finite_inputs_actual_verified':domain_verified,'actual_candidate_executions':executed,'actual_baseline_executions':1,'actual_validations':validated,'scope':plan['scope'],'business_approval':'not inferred; source and goals unchanged'}
    save(out/'result.json',result);return result
