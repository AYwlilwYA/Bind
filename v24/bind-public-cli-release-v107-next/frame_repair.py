"""Narrow structural repair proposal from actual same-pin frame violation.
Proof profile: pure ordered map of an open list of records, original local
record identity, one conditional update, unchanged fields/expressions.
No domain names, old fix, automatic commit, second interpreter or guessed
business rule. Unrecognized structure is an explicit pending diagnosis.
"""
from __future__ import annotations
import copy,hashlib
from pathlib import Path
from experiments.object_view import Error,need,canon,sha
import frame_condition,flow_evidence

REL=['body',2,'body',1,'body',0,'value']
MAX_DEFS=256
MAX_FIELDS=32
MAX_EXPR_NODES=1024

def eq(a,b):return canon(a)==canon(b)
def ref(i):return {'op':'ref','id':i}
def const(v):return {'op':'const','value':v}
def prim(n,*args):return {'op':'prim','name':n,'args':list(args)}
def bind(t,v):return {'op':'bind','target':t,'value':v}
def is_ref(x):return type(x)is dict and set(x)=={'op','id'}and x['op']=='ref'and type(x['id'])is str
def identity_read(x,row):
    if type(x)is not dict or set(x)!={'op','name','args'}or x['op']!='prim'or x['name']!='get' or type(x['args'])is not list or len(x['args'])!=2 or not eq(x['args'][0],ref(row)):return None
    key=x['args'][1]
    return key['value']if type(key)is dict and set(key)=={'op','value'}and key['op']=='const'and type(key['value'])is str else None

def fields_pure(expr,row,params,counter,depth=0):
    if depth>32 or counter[0]>=MAX_EXPR_NODES:return False
    counter[0]+=1
    if type(expr)is not dict:return False
    if is_ref(expr):return params.get(expr['id'])in ('i64','text','bool','unit')
    if set(expr)=={'op','value'} and expr['op']=='const':return type(expr['value'])in (int,bool,str,type(None))
    if identity_read(expr,row)is not None:return True
    if set(expr)!={'op','name','args'}or expr['op']!='prim'or not isinstance(expr['args'],list):return False
    # Only strict, non-mutating common expressions. No arbitrary call,
    # realloc/captured alias, effect, select, closure or dynamic dispatch.
    return expr['name'] in ('add','sub','mul','div','mod','eq','ne','lt','le','gt','ge')and len(expr['args'])==2 and all(fields_pure(a,row,params,counter,depth+1)for a in expr['args'])

def pattern(fn):
    """Recognize one total-shape source law, not arbitrary dataflow guesses.
    For each iteration, input[i] becomes row; guard may rebuild row once;
    append row to out, increment i. No competing rebind/effect/escape.
    """
    try:
        ps=fn['params'];b=fn['body']
        if fn['returns']!={'list':'any'}or fn.get('type_params')or fn.get('exits',['value'])!=['value']or len(b)!=4:return None
        i=b[0]['target'];out=b[1]['target'];loop=b[2]
        if not eq(b[0],bind(i,const(0)))or not eq(b[1],bind(out,{'op':'list','items':[]}))or not eq(b[3],{'op':'end','value':ref(out)}):return None
        if set(loop)!={'op','mode','cond','body'}or loop['op']!='activate'or loop['mode']!='keep'or len(loop['body'])!=4:return None
        read,guard,append,inc=loop['body'];row=read['target'];v=read['value'];port=v['args'][0]['id']
        if ps.get(port)!={'list':'any'}or len({i,out,row,port})!=4 or any(n in ps for n in (i,out,row)):return None
        if not eq(read,bind(row,prim('get',ref(port),ref(i))))or not eq(loop['cond'],prim('lt',ref(i),prim('len',ref(port))))or not eq(append,bind(out,prim('append',ref(out),ref(row))))or not eq(inc,bind(i,prim('add',ref(i),const(1)))):return None
        if set(guard)!={'op','mode','cond','body'}or guard['op']!='activate'or guard['mode']!='once'or len(guard['body'])!=1:return None
        update=guard['body'][0];record=update['value']
        if not eq(update,bind(row,record))or set(record)!={'op','fields'}or record['op']!='record'or type(record['fields'])is not dict or not 1<=len(record['fields'])<=MAX_FIELDS:return None
        cond=guard['cond']
        if type(cond)is not dict or set(cond)!={'op','name','args'}or cond['op']!='prim'or cond['name']!='eq'or len(cond['args'])!=2:return None
        equality=None
        for a,z in (cond['args'],reversed(cond['args'])):
            key=identity_read(a,row)
            if key is not None and (is_ref(z)and ps.get(z['id'])in ('i64','bool','text','unit') or type(z)is dict and set(z)=={'op','value'}and z['op']=='const'and type(z['value'])in (int,bool,str,type(None))):
                equality=(key,z);break
        if equality is None:return None
        counter=[0]
        if not all(fields_pure(x,row,ps,counter)for x in record['fields'].values()):return None
        return {'row':row,'input_port':port,'output':out,'index':i,'record':record,'equality':equality,'relative_path':REL}
    except (KeyError,IndexError,TypeError,ValueError):return None

def allowable_all_indices(allow,list_path,key):
    # For a proposed row update, every position in that list needs the
    # independently allowed field (or its ancestor), not one example index.
    want=[*list_path,{'each':'list'},key]
    for path in allow:
        if len(path)>len(want):continue
        ok=True
        for a,b in zip(path,want):
            if frame_condition.wildcard(b):ok&=frame_condition.wildcard(a)
            elif frame_condition.wildcard(a):ok&=type(b)is int
            else:ok&=type(a)is type(b)and a==b
        if ok:return True
    return False

def checked_pattern(f,defid,matched):
    """Match exact existing checked IR record fields and guard/loop sites.
    The source proof itself came from the exact ProgramPin; require the old
    field blocks execute in canonical order in that admitted projection.
    """
    prefix='$/defs/'+defid
    path=prefix+'/'+('/'.join(map(str,matched['relative_path'])))
    hits=[r for r in f['code']if r['path']==path and r['op']=='record']
    if len(hits)!=1:return None
    r=hits[0];fields=matched['record']['fields'];order=sorted(fields)
    if r.get('literal')!=order or r.get('a')!=len(order):return None
    if f.get('effect_mask')!=0 or f.get('requires_atomic')or f.get('type_params')or f.get('exits')!=['value']:return None
    try:slot=f['locals'].index(matched['row']);update=f['code'][r['pc']+1]
    except (ValueError,IndexError):return None
    if update['op']!='bind'or update['a']!=slot:return None
    instructions=[x for x in f['code']if x['path'].startswith(path+'/fields/')];heads=[]
    for x in instructions:
        # IR source paths are slash-delimited; first profile only unambiguous
        # actual field path segments for exact locator proof.
        key=x['path'][len(path+'/fields/'):].split('/')[0]
        if key not in fields:return None
        if not heads or heads[-1]!=key:heads.append(key)
        if x['op']not in ('load','const','prim'):return None
    if heads!=order or [x['pc']for x in instructions]!=list(range(r['pc']-len(instructions),r['pc'])):return None
    outer=[x for x in f['code']if x['op']=='jump_false'and x['path']==prefix+'/body/2']
    inner=[x for x in f['code']if x['op']=='jump_false'and x['path']==prefix+'/body/2/body/1']
    if len(outer)!=1 or len(inner)!=1 or inner[0]['pc']+1!=instructions[0]['pc'] or inner[0]['a']<=r['pc']:return None
    return {'record_pc':r['pc'],'record_path':path,'field_eval_order':order,
            'field_instruction_pcs':[x['pc']for x in instructions],'loop_branch':outer[0]['pc'],'guard_branch':inner[0]['pc'],'row_slot':slot}

def missing_groups(frame):
    violating=[c for c in frame['conditions']if c['status']=='conflict']
    if len(violating)!=1:return None
    c=violating[0];groups={}
    if c['omitted_violations']or not c['violations']:return None
    for v in c['violations']:
        p=v['path']
        if v['kind']!='preserved_subtree_missing'or not v.get('before_present')or v.get('after_present')or len(p)<2 or type(p[-2])is not int or type(p[-1])is not str:return None
        groups.setdefault(tuple(p[:-1]),{})[p[-1]]=v
    return c,groups

def actual_local_loss(defid,matched,checked,groups,events,alignment):
    """A complete local return lost named subtrees visibly present in that
    same recorded activation's input list row; only exact retained fields.
    Root vs local row correlation is not guessed by a display label. Require
    exact complete scalar/record leaf value agreement wherever retained;
    partially observed field presence is explicitly weaker, not invented.
    """
    activations=[e for e in events if e['kind']=='activation'and e['definition']==defid]
    by={}
    for e in events:by.setdefault(e['context'],[]).append(e)
    for a in activations:
        local=by[a['context']];returns=[e for e in local if e['kind']=='return'and e['definition']==defid]
        if len(returns)!=1:continue
        ret=returns[0];before=a.get('inputs',{}).get(matched['input_port'],{});after=ret.get('value',{})
        if before.get('kind')!='list'or after.get('kind')!='list'or before.get('length')!=after.get('length'):continue
        guards=[e for e in local if e['kind']=='branch'and e['pc']==checked['guard_branch'] and e['definition']==defid]
        if len(guards)!=before['length']:continue
        matched_groups=[]
        for rootrow,violations in groups.items():
            idx=rootrow[-1];keys=set(violations)
            if idx>=len(before.get('prefix',[]))or idx>=len(after.get('prefix',[]))or idx>=len(guards)or guards[idx]['condition']is not True:break
            x=before['prefix'][idx];y=after['prefix'][idx]
            if x.get('kind')!='record'or y.get('kind')!='record'or y.get('complete')is not True or y.get('field_count')!=len(y.get('fields',{}))or not keys<=set(x.get('fields',{})) or keys&set(y['fields']):break
            exact_keys=[];partial=[];contrad=False
            for key,v in violations.items():
                got=alignment.decoded_outline(x['fields'][key])
                if got is alignment.MISSING or 'before'not in v:partial.append(key)
                elif eq(got,v['before']):exact_keys.append(key)
                else:contrad=True;break
            if contrad or not exact_keys:break
            matched_groups.append({'root_row_path':list(rootrow),'local_input_port':matched['input_port'],'local_row_index':idx,
                                   'lost_fields':sorted(keys),'exact_before_value_agreement':sorted(exact_keys),'partial_before_field_presence_only':sorted(partial),
                                   'actual_guard_event_seq':guards[idx]['seq']})
        if len(matched_groups)==len(groups):
            return {'context':a['context'],'activation_seq':a['seq'],'return_seq':ret['seq'],'callsite':a.get('callsite'),
                    'groups':matched_groups,'scope':'same local activation input/return and guard observation; candidate localization, not proven root-to-local causal identity for incomplete outline'}
    return None

def suggest(source,program,target,tpin,graph,ir,journal,frame,relations,pure_atom):
    result={'schema':'bind.frame-repair-suggestion-v1','program':program,'approved_goal_pin':tpin,'approved_target_sha256':sha(target),
            'checked_ir_sha256':graph['checked']['checked_ir_sha256'],'journal_sha256':journal['journal_sha256'],'frame_status':frame['status'],
            'component_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'status':'pending','suggestion':None,
            'publication':'not_published','scope':'strict generic open record map pattern; normal existing field values/order preserved; resource cost/steps/trap order may differ; no global equivalence or authorization'}
    if frame['status']!='conflict':result['reason']='no actual frame conflict under selected goal';return result
    grouped=missing_groups(frame)
    if grouped is None:result['reason']='not a complete preserved-subtree loss pattern';return result
    c,groups=grouped
    trace=journal['result']['actual'].get('trace',{})
    if trace.get('omitted_events')!=0 or len(trace.get('events',[]))!=trace.get('total_events'):
        result['reason']='actual trace incomplete; no unique local loss localization';return result
    fns={f['id']:f for f in ir['functions']}
    if len(fns)>MAX_DEFS:result['reason']='candidate scan definition bound';return result
    rs=relations(source);out=[]
    for fid,f in fns.items():
        if fid not in rs['origins'] or rs['origins'][fid]['section']!='defs':continue
        fn=pure_atom(source,rs['origins'][fid]['path']);p=pattern(fn)
        if p is None:continue
        check=checked_pattern(f,fid,p)
        if check is None:continue
        observed=actual_local_loss(fid,p,check,groups,trace['events'],flow_evidence.components()[0])
        if observed is None:continue
        fields=p['record']['fields'];approved=[];unchanged=[];bad=False
        for k in check['field_eval_order']:
            e=fields[k]
            if all(allowable_all_indices(c['definition']['allow'],list(row[:-1]),k)for row in groups):approved.append(k)
            elif identity_read(e,p['row'])==k or p['equality'][0]==k and eq(p['equality'][1],e):unchanged.append(k)
            else:bad=True;break
        if bad:continue
        value=ref(p['row'])
        for k in check['field_eval_order']:value=prim('put',value,const(k),copy.deepcopy(fields[k]))
        delta={'op':'replace_expr','definition_id':fid,'relative_path':p['relative_path'],'old_node_sha':sha(p['record']),'value':value}
        out.append({'delta':delta,'checked_anchor':check,'actual_local_loss':observed,'original_record':{'local':p['row'],'input_port':p['input_port'],'index_local':p['index'],
                    'proof':'exact index-in-order map; one get of original record before guarded update; same local binding until record/put RHS finishes; same append and loop structure'},
                    'approved_update_fields':approved,'identity_fields_proved_unchanged':unchanged,'existing_field_eval_order':check['field_eval_order'],
                    'guard_identity':{'field':p['equality'][0],'equal_to':p['equality'][1]},
                    'proof_scope':'old original field expressions exactly copied; added pure put operations; independent goal still must be checked on actual candidate'})
    result['candidate_count']=len(out)
    if len(out)!=1:result['reason']='zero or multiple candidates satisfy strict proof and observed local loss; no guessed repair';return result
    result.update(status='unique_structural_suggestion_not_tested',suggestion=out[0],reason=None)
    return result

def diagnose(args,ws,program,source,read_json):
    need(ws.kind=='relationship' and ws.bundle_expr is not None,'E_PENDING','frame suggestion requires explicitly pinned existing bundle expression editor')
    need(args.observed_flow is not None and args.approved_target is not None,'E_PIN','exact observed flow and separately approved target are required')
    need(not (args.repair_roles or args.connection_gate or args.tested or args.prior_recovery_proof),'E_SCOPE','frame suggestion never accepts unrelated repair evidence')
    target,tp=flow_evidence.target_object(args,read_json)
    need(tp is not None and frame_condition.has_profile(target),'E_SCOPE','frame suggestion requires exact pinned independent approved frame view')
    fr=frame_condition.from_collection(args.observed_flow,args.observed_flow_sha256,{'object':target,'pin':tp},program,read_json)
    # Reuse the checked collection identity/loader, not a newly fabricated
    # input. The same manifest and member digests are checked on reread.
    from goal_alignment_view import pinned_file
    d=Path(args.observed_flow);manifest=pinned_file(d/'manifest.json',args.observed_flow_sha256,read_json);rows={r['file']:r for r in manifest['files']}
    def load(n):return pinned_file(d/n,rows[n]['sha256'],read_json)
    graph,journal,ir=load('flow.json'),load('journal.json'),load('run-input.json')
    need(journal['lock']['kind']=='checked-ir'and sha(ir)==fr['checked_ir_sha256'] and sha(source)==program['source_sha256'],'E_PIN','same checked historical source is required for frame diagnosis')
    from relations import relations,at
    report=suggest(source,program,target,tp,graph,ir,journal,fr,relations,at)
    if report['suggestion'] is not None:
        req=report['suggestion']['delta'];adapter=ws.bundle_expr
        adapter.validate_component(ws.c['editor_sha256'])
        candidate,_,impact=adapter.edit_plan(source,ws.impl.policy,req)
        need(sha(candidate)==impact['candidate_bundle_sha'],'E_STALE','candidate planner digest differs')
        current=ws.head_pin()==program
        if current:
            preview=ws.preview(program,req)
            need(preview['candidate_source_sha256']==sha(candidate),'E_STALE','current public preview differs')
            # No tested or publication token is produced by a frame suggestion.
            preview={k:v for k,v in preview.items()if k!='preview_token'}
        else:
            preview={'schema':'bind.historical-project-expression-preview-v1','program':program,'request':req,'candidate_source_sha256':sha(candidate),
                     'impact':impact,'status':'historical_unvalidated_proposal_not_committable','spec_sha256':ws.impl.policy.hash}
        report.update(candidate_source_sha256=sha(candidate),actual_project_preview=preview,approved_spec_sha256=ws.impl.policy.hash,current_head=current)
        if args.candidate_output:
            need(args.candidate_output.parent.is_dir(),'E_OUTPUT','candidate parent directory required')
            with args.candidate_output.open('xb')as f:f.write(canon(candidate))
            report['candidate_file']=str(args.candidate_output)
    ws.read(program,historical=args.historical)
    return report
