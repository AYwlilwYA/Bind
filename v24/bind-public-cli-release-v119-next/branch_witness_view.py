"""Read-only exact ProgramPin bridge to the original V38 branch witness engine.

No alternate program/goal, no publication, no host permissions, no automatic
repair. Original V35 complete source/IR trace is independently verified again
for precise display. Observer uses revision 1 on private canonical copy; the
selected accepted ProgramPin remains authoritative.
"""
from pathlib import Path
import hashlib,json,tempfile
import query_object_view as view
from query_object_view import Error,need,canon,sha,locate,at
import branch_witness as bw
import call_flow_evidence as cf
BW_SHA='0161d9b83e5cbbc4de04e126e2a56ac4234d3827c715944e65f6b971e21ab4dd'
CF_SHA='14733febac403e748ebbed71499412bc2f2366e786f5fd74b2d40d319c150abf'
MAX_VIEW_BYTES=1024*1024
MAX_ROWS=128
MAX_EVENTS=128
LO=-(1<<63);HI=(1<<63)-1

def raw(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def register(subs):
    p=subs.add_parser('branch-witness-view',help='exact pinned read-only branch witness display using existing V38 observer')
    loc=p.add_mutually_exclusive_group(required=True);loc.add_argument('--source',type=Path);loc.add_argument('--workspace',type=Path)
    p.add_argument('--pin',type=Path,required=True);p.add_argument('--request',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--max-states',type=int,default=4000);p.add_argument('--solver-ms',type=int,default=500);p.add_argument('--trace-limit',type=int,default=2048);p.add_argument('--loop-backedges',type=int,default=0)

def preflight(source,req):
    need(isinstance(source,dict)and source.get('schema')==1 and isinstance(source.get('defs'),dict)and source.get('entry')in source['defs'] and not source.get('imports'),'E_SCOPE','only ordinary static schema1 source with explicit entry; no foreign/import/composed capability')
    root=source['entry'];params=source['defs'][root]['params']
    need(len(params)<=16 and all(t in ('i64','bool')for t in params.values()),'E_SCOPE','display supports ≤16 exact scalar i64/Bool root ports')
    need(isinstance(req,dict)and set(req)=={'domain','baseline'}and isinstance(req['domain'],dict)and isinstance(req['baseline'],dict)and set(req['domain'])==set(req['baseline'])==set(params),'E_INPUT','exact explicit domain and baseline for every root port required')
    for id,t in params.items():
        d=req['domain'][id];v=req['baseline'][id]
        if t=='i64':
            need(isinstance(d,dict)and set(d)=={'min','max'}and type(d['min'])is type(d['max'])is type(v)is int and LO<=d['min']<=v<=d['max']<=HI,'E_INPUT','i64 baseline inclusive bounds must be exact')
        else:
            need(isinstance(d,dict)and set(d)=={'values'}and isinstance(d['values'],list)and len(d['values'])in (1,2)and all(type(x)is bool for x in d['values'])and len(set(d['values']))==len(d['values'])and type(v)is bool and v in d['values'],'E_INPUT','explicit Bool domain and baseline required')
    known={}
    for id,n in source['defs'].items():
        k={}
        try:
            for p,kind,obj in view.semantic_nodes(n,strict=True):
                op=obj.get('op')if isinstance(obj,dict)else None
                need(op not in ('invoke','closure','spawn','join','emit','wait','atomic','foreign_call'),'E_SCOPE','dynamic, concurrent or external operations not admitted to this observer display')
                k[p]=kind
        except view.Error as e:
            if e.code=='E_SCOPE':raise
            raise Error('E_SCOPE','unsupported exact source grammar: '+str(e)[:400])
        known[id]=k
    return root,known

def anchor(source,known,defid,path):
    # Exact verified trace DefID and source route, never match name suffixes.
    if defid not in known or not isinstance(path,str):return None
    prefix='$/defs/'+defid+'/'
    if not path.startswith(prefix):return None
    n=source['defs'][defid];route=[]
    try:
        for x in path[len(prefix):].split('/'):
            k=int(x)if isinstance(n,list)and x.isascii()and x.isdigit()and str(int(x))==x else x
            n=n[k];route.append(k)
    except (KeyError,IndexError,TypeError,ValueError):return None
    if tuple(route)not in known[defid]:return None
    return {'definition_id':defid,'relative_path':route,'locator':['defs',defid,*route],'node_fingerprint':sha(n)}

def real_run(out,tag,r,source,known,source_hash,ir):
    need(r.get('status')=='verified_actual','E_ENGINE','cannot project an unverified run')
    j=[]
    for kind in ('source','checked-ir'):
        d=json.loads((out/(tag+'-'+kind+'-journal.json')).read_bytes())
        need(cf.Evidence(d,ir,bw.CORE).report()['status']=='verified_complete','E_ENGINE','actual journal no longer complete and independently verified')
        expected=source_hash if kind=='source'else sha(ir)
        need(d['lock']['kind']==kind and d['lock']['expected_canonical_sha256']==expected and d['lock']['core_sha256']==bw.CORE and d['lock']['revision']==1 and d['input']['args']==r['args'],'E_PIN','observer journal identity differs')
        j.append(d['result']['actual'])
    a,b=j;ea=a['trace']['events'];eb=b['trace']['events'];need(ea==eb and a['value']==b['value']==r['value']and a['steps']==b['steps']==r['steps'],'E_ENGINE','actual independent trace/return differs')
    activations={x['context']:x for x in ea if x['kind']=='activation'}
    branches=[x for x in ea if x['kind']=='branch'];path=[[x['definition'],x['pc'],x['path'],x['condition']]for x in branches]
    need(path==r['branch_path'],'E_ENGINE','actual branch path differs from verified result')
    if 'dispatch_path'in r:
        path2=[[x['definition'],x['pc'],x['path'],x['stack_before']]for x in ea if x['kind']=='call_flow_instruction'];need(path2==r['dispatch_path'],'E_ENGINE','actual dispatch path differs')
    def one(x):
        c=activations.get(x['context'],{});inputs=None
        if c.get('inputs_complete') is True:
            inputs={k:canon(v['value']).decode()for k,v in c['inputs'].items()if isinstance(v,dict)and 'value'in v}
        return {'definition_id':x['definition'],'pc':x['pc'],'trace_path':x['path'],'condition':x['condition'],'step':x['step'],'context':x['context'],'anchor':anchor(source,known,x['definition'],x['path']),'activation_inputs':inputs}
    return {'status':'verified_actual','args_json':canon(r['args']).decode(),'args_values':{k:canon(v).decode()for k,v in r['args'].items()},'value_json':canon(r['value']).decode(),'steps':r['steps'],'branches':[one(x)for x in branches[:MAX_EVENTS]],'branch_count':len(branches),'branches_omitted':max(0,len(branches)-MAX_EVENTS),'complete_observer_trace_verified':True,'observer_revision':1}

def project(out,source,known,pin,req,result,root):
    pred=out/'prediction.json';need(raw(pred)==result['prediction_raw_sha256'],'E_PIN','pre-execution witness plan digest differs')
    p=json.loads(pred.read_bytes());ir=json.loads((out/'checked-ir.json').read_bytes())
    need(p['source_sha256']==pin['source_sha256'] and p['checked_ir_sha256']==sha(ir) and p['core_sha256']==bw.CORE and len(p['rows'])==len(result['rows'])and result['source_unchanged'] is True,'E_PIN','witness view not bound to exact source/checked IR')
    base=p['baseline'];baseview=real_run(out,'baseline',base,source,known,pin['source_sha256'],ir)if base.get('status')=='verified_actual' else {'status':'UNKNOWN','reason':base.get('reason','baseline execution/trace not verified')}
    r={'ok':True,'program':pin,'root_definition_id':root,'root_ports':source['defs'][root]['params'],'prediction_sha256':raw(pred),'checked_ir_sha256':sha(ir),'core_sha256':bw.CORE,'scope':result['scope'],'observer_revision':1,'observer_identity':'private exact canonical source snapshot; not accepted workspace revision','business_approval':'not inferred; source/target not edited','baseline':baseview,'rows':[],'rows_omitted':0,'status_counts':{},'unknown_reasons':[str(x)[:400]for x in p['unknown_reasons'][:64]],'unknown_reasons_omitted':max(0,len(p['unknown_reasons'])-64),'symbolic_work':p['symbolic_work'],'solver_queries':p['solver_queries'],'loop_backedges_per_activation':p.get('loop_backedges_per_activation',0)}
    for row in result['rows']:
        status=row['status'];need(status in ('VERIFIED_WITNESS','PROVEN_UNREACHABLE_UNDER_DOMAIN','UNKNOWN'),'E_ENGINE','unsupported branch status')
        r['status_counts'][status]=r['status_counts'].get(status,0)+1
    for i,(x,y)in enumerate(zip(result['rows'],p['rows'])):
        need(x['edge']==y['edge'],'E_ENGINE','pre/post branch edge differs')
        fid,pc,path,condition=x['edge'];row={'edge':{'definition_id':fid,'pc':pc,'trace_path':path,'condition':condition,'anchor':anchor(source,known,fid,path)},'status':x['status']}
        if row['status']=='VERIFIED_WITNESS':
            need(y['status']=='PREDICTED_WITNESS' and x['actual']['args']==y['args'] and x['actual']['branch_path']==y['predicted_path'],'E_ENGINE','candidate differs from pre-execution prediction')
            row['actual']=real_run(out,'candidate-'+str(i),x['actual'],source,known,pin['source_sha256'],ir)
        elif row['status']=='PROVEN_UNREACHABLE_UNDER_DOMAIN':
            need(y['status']==row['status'] and not p['unknown_reasons']and all(z['status']=='unsat'for z in y['prefix_queries']),'E_ENGINE','unreachable result lacks complete bounded solver evidence')
            row['scope']='unreachable branch prefix only under explicit input domain; not all inputs or later behavior'
        else:row['reason']=x.get('actual',{}).get('reason','unverified/unsupported/bounded search did not prove this branch')
        if len(r['rows'])>=MAX_ROWS:break
        r['rows'].append(row)
        if len(canon(r))>MAX_VIEW_BYTES:
            r['rows'].pop();break
    r['rows_omitted']=len(result['rows'])-len(r['rows'])
    need(len(canon(r))<=MAX_VIEW_BYTES,'E_RESOURCE','branch witness display exceeds bounded receipt')
    return r

def invoke(args,Workspace,exact_config,read_json,pin_validate,file_pin,ROOT):
    need(1<=args.max_states<=4000 and 1<=args.solver_ms<=1000 and 1<=args.trace_limit<=8192 and 0<=args.loop_backedges<=8,'E_INPUT','bounded witness budgets required')
    need(raw(Path(bw.__file__))==BW_SHA and raw(Path(cf.__file__))==CF_SHA,'E_ENGINE','exact V38 witness or V35 trace verifier differs')
    core=ROOT/'bind-v35-call-flow/bind-core-call-flow-v35';need(raw(core)==bw.CORE,'E_ENGINE','exact V35 observer differs')
    pin=read_json(args.pin);req=read_json(args.request);ws=None
    try:
        if args.workspace:
            c=exact_config(args.workspace);need(c['kind']=='flat' and not c.get('source_profile'),'E_SCOPE','ordinary flat current workspace only')
            ws=Workspace(c);snap=ws.read(pin);source=snap['source']
            need(sha(source)==pin['source_sha256'],'E_PIN','exact workspace source identity differs')
        else:
            source=read_json(args.source);pin_validate(pin,file_pin(source))
        root,known=preflight(source,req)
        # Source/checked IR observer is the unchanged original V38 engine.
        # Private canonical source copy is exact, never a second writable project.
        with tempfile.TemporaryDirectory(prefix='branch-witness-read-')as td:
            f=Path(td)/'source.json';f.write_bytes(canon(source))
            try:result=bw.run(core,f,args.request,args.output,args.max_states,args.solver_ms,args.trace_limit,args.loop_backedges)
            except ValueError as e:raise Error('E_SCOPE','actual branch witness observer refused: '+str(e)[:512])
            viewdoc=project(args.output,source,known,pin,req,result,root)
            need(raw(Path(bw.__file__))==BW_SHA and raw(Path(cf.__file__))==CF_SHA and raw(core)==bw.CORE,'E_ENGINE','observer changed during run')
        # Do not attach newly generated evidence to a changed live head.
        if ws is not None:ws.read(pin)
        else:pin_validate(pin,file_pin(read_json(args.source)))
        (args.output/'studio-view.json').write_bytes(canon(viewdoc));return viewdoc,0
    finally:
        if ws is not None:ws.close()
