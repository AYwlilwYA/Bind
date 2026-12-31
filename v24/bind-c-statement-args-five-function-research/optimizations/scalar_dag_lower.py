"""Detached Bind 0.1 draft from the verified scalar typed-CFG subset.

No core, compiler execution, source authority, or claim of original admission.
Acyclic path expansion deliberately avoids mutable-slot phi coalescing.
Each incoming edge snapshots *all* phi RHS before writing any destination.
"""
import typed_cfg_contract as C
import gcc_typed_cfg as GCC
MAX_DEPTH=24
MAX_EXPANSIONS=128
MAX_STATEMENTS=1024
MAX_OUTPUT=128*1024

def const(x):return {'op':'const','value':x}
def ref(x):return {'op':'ref','id':x}
def binding(n,v):return {'op':'bind','target':n,'value':v}
def lower(raw,*,expected_raw_sha256,expected_origin):
    v=C.verify(raw,expected_raw_sha256=expected_raw_sha256,expected_origin=expected_origin)
    cfg=v['cfg'];blocks=v['blocks'];entry=v['entry'];edges=v['edges']
    # Finite acyclic only. Prove before emitting any code, including alternate branches.
    done=set();active=set()
    def dfs(k,depth):
        C.need(depth<=MAX_DEPTH,'E_RESOURCE','bounded acyclic nesting')
        C.need(k not in active,'E_SCOPE','cycles outside scalar path emitter')
        if k in done:return
        active.add(k)
        for n in sorted(edges[k]):dfs(n,depth+1)
        active.remove(k);done.add(k)
    dfs(entry,1)
    C.need(done==set(blocks),'E_REF','all verified blocks reached')
    names={x['name']:'p'+str(i) for i,x in enumerate(cfg['params'])}
    params={names[x['name']]:x['type'] for x in cfg['params']}
    ports=[{'ssa':p['name'],'port':names[p['name']],'type':p['type']}for p in cfg['params']]
    serial=0;expansions=0;statements=0;events=[];returns=0
    def fresh():
        nonlocal serial
        serial+=1
        C.need(serial<=MAX_STATEMENTS,'E_RESOURCE','bounded distinct path locals')
        return 'v'+str(serial)
    def add(out,stmt):
        nonlocal statements
        statements+=1
        C.need(statements<=MAX_STATEMENTS,'E_RESOURCE','bounded emitted statements')
        out.append(stmt)
    def resolve(env,n):
        C.need(n in env,'E_REF','missing actual predecessor-path definition')
        return ref(env[n])
    def emit(k,pred,env,depth):
        nonlocal expansions,returns
        expansions+=1
        C.need(expansions<=MAX_EXPANSIONS and depth<=MAX_DEPTH,'E_RESOURCE','bounded acyclic path expansion')
        env=dict(env);b=blocks[k];out=[];pending=[]
        event={'block':k,'predecessor':pred,'phi':[],'operations':[],'terminal':b['terminator']['op']}
        events.append(event)
        # No phi result is bound until every RHS has been read from predecessor env.
        for p in b['phi']:
            candidates=[r['src'] for r in p['incoming'] if r['pred']==pred]
            C.need(len(candidates)==1,'E_REF','exact selected predecessor phi source')
            z=candidates[0];scratch=fresh()
            rhs=resolve(env,z['ssa']) if 'ssa'in z else const(z['literal'])
            add(out,binding(scratch,rhs));pending.append((p['dst'],p['type'],scratch,z))
        for dst,typ,scratch,z in pending:
            C.need(dst not in env,'E_REF','phi definition repeated on acyclic path')
            n=fresh();add(out,binding(n,ref(scratch)));env[dst]=n
            event['phi'].append({'ssa':dst,'type':typ,'source':z,'scratch':scratch,'destination':n})
        for o in b['ops']:
            op=o['op'];dst=o['dst']
            C.need(dst not in env,'E_REF','SSA definition repeated on acyclic path')
            if op=='copy':x=resolve(env,o['src'])
            elif op=='const':x=const(o['value'])
            elif op=='eq_i64':x={'op':'prim','name':'eq','args':[resolve(env,o['lhs']),resolve(env,o['rhs'])]}
            else:raise C.Refusal('E_SCOPE','unsupported normalized operation')
            n=fresh();add(out,binding(n,x));env[dst]=n
            event['operations'].append({'ssa':dst,'type':o['type'],'local':n})
        t=b['terminator'];op=t['op']
        if op=='return':
            returns+=1
            # One original top-level End; every actual leaf overwrites result.
            add(out,binding('result',resolve(env,t['value'])))
            event['return_ssa']=t['value']
        elif op=='goto':
            out.extend(emit(t['target'],k,env,depth+1));event['target']=t['target']
        elif op=='branch':
            event['condition_ssa']=t['cond'];event['true']=t['true'];event['false']=t['false']
            yes=emit(t['true'],k,env,depth+1);no=emit(t['false'],k,env,depth+1)
            add(out,{'op':'activate','mode':'once','cond':resolve(env,t['cond']),'body':yes,'else':no})
        else:raise C.Refusal('E_SCOPE','unsupported terminal')
        return out
    # The initial typed value only declares the local; each leaf overwrites it.
    body=[binding('result',const(False if cfg['returns']=='bool' else 0))]
    statements=1
    body.extend(emit(entry,None,names,1));add(body,{'op':'end','value':ref('result')})
    C.need(returns>0,'E_REF','finite paths end in return')
    definition={'params':params,'returns':cfg['returns'],'body':body}
    proof={'schema':'bind-scalar-acyclic-draft-plan-v1','input_sha256':expected_raw_sha256,
           'origin_authentication':'not_performed_here','ports_in_c_order':ports,'paths_returning':returns,
           'expanded_blocks':expansions,'statements':statements,'path_events':events,
           'all_phi_rhs_before_any_destination':True,'no_coalescing':True,
           'original_check_performed':False,'execution_performed':False,'business_accepted':False}
    C.need(len(C.canon({'definition':definition,'proof':proof}))<=MAX_OUTPUT,'E_RESOURCE','bounded emitted graph and proof')
    return definition,proof

def capture_to_drafts(source,ssa_raw,ast_raw,receipt_raw,*,expected_receipt_sha256,selected_functions,package_id):
    """Explicit source-capture pairing; never reads old graph or hand codes function.
    The caller chooses functions; selected unadmitted metadata fails whole call."""
    C.need(type(selected_functions)is list and 0<len(selected_functions)<=8 and len(set(selected_functions))==len(selected_functions),'E_INPUT','unique explicit functions')
    C.need(type(package_id)is str and len(package_id)<=96 and all(C.NAME.fullmatch(x) for x in package_id.split('.')),'E_INPUT','bounded ordinary package name')
    data=GCC.derive(source,ssa_raw,ast_raw,receipt_raw,expected_receipt_sha256)
    defs={};proofs={};cfgs={}
    for name in selected_functions:
        C.ident(name);C.need(name in data,'E_REF','selected compiler definition missing')
        cfg=GCC.derive_function(name,*data[name]);raw=C.canon(cfg)
        definition,proof=lower(raw,expected_raw_sha256=C.digest(raw),expected_origin='compiler_capture')
        defs[name]=definition;proofs[name]=proof;cfgs[name]=cfg
    package={'id':package_id,'version':'1','exports':sorted(defs),'modules':{'main':{'defs':defs}}}
    # Direct original wire draft for each explicitly selected entry. The ordinary
    # package and wire both need the ORIGINAL checker/formation to establish admission.
    wires={name:{'schema':'bind-bundle-v1','entry':{'package':package_id,'version':'1','def':name},
                 'packages':[{'id':package_id,'version':'1','exports':sorted(defs),'defs':defs}]}for name in selected_functions}
    out={'package':package,'direct_wire_by_entry':wires,'proofs':proofs,'cfgs':cfgs}
    C.need(len(C.canon(out))<=MAX_OUTPUT,'E_RESOURCE','bounded aggregate detached draft')
    return out
