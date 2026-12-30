"""Detached typed structural proposal v2 on one exact accepted ordinary graph Pin.
No original authority mutation, approval, commit, cached Gate or new language rule.
"""
from pathlib import Path
import copy,os,re
from flat_profile import canon,sha,at,pin,need,file_sha
from relations import Project
import standard_direct_large as direct
import standard_statement_project as stmt
import standard_graph_move as graph
PROFILE='standard-0.1-workbench-direct-graph-move'
SCHEMA='bind-typed-structural-batch-request-v2'
ARTIFACT='bind-typed-structural-draft-v2'
INSERT='standard_statement_insert_v1'
REPLACE='standard_replace_leaf_v1'
MAX_REQUEST=65536
MAX_EDITS=16
MAX_RETURN_EXPR_DEPTH=8
MAX_RETURN_EXPR_NODES=63
MAX_ARTIFACT=8*1024*1024
COMPONENTS={'direct_port_project':(direct,'2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08'),'stable_statement_editor':(stmt,'91582ac7dba4257077942bce860122c33b7c15f4b56914a10ce7a1406d4778ba'),'graph_relocation_editor':(graph,'78dee46c59695f84357e0f16b302e08522b10c11cd0fd780e2adc92da300c433')}

def exact(x,fields):need(type(x)is dict and set(x)==set(fields),'E_EDIT','exact detached structural request fields')
def prefix(a,b):return len(a)<=len(b)and a==b[:len(a)]
def int_type(t):return type(t)is dict and set(t)=={'kind','bits','signed'}and t['kind']=='int'and type(t['bits'])is int and t['bits']in (8,16,32,64)and type(t['signed'])is bool

def own_port(fn,x):
    exact(x,('op','id'));need(x['op']=='ref'and type(x['id'])is str and x['id']in fn['ports'],'E_SCOPE','only exact declared same-owner parameter reference')
    return x['id'],fn['ports'][x['id']]['type']

def exact_int_literal(z,witness=None):
    exact(z,('op','type','bits_hex'));t=z['type']
    need(z['op']=='const_int'and int_type(t)and(witness is None or t==witness)and type(z['bits_hex'])is str and len(z['bits_hex'])==t['bits']//4 and re.fullmatch('[0-9a-f]+',z['bits_hex']),'E_TYPE','exact integer literal width/sign/encoding')
    return t

def return_expr_type(fn,z,depth=1,count=None):
    # This is a restricted *admission* witness, not an arithmetic evaluator.
    # The original full source checker and independent IR remain authoritative
    # for operation semantics, overflow, traps and any allowed execution.
    if count is None:count=[0]
    count[0]+=1
    need(type(z)is dict and depth<=MAX_RETURN_EXPR_DEPTH and count[0]<=MAX_RETURN_EXPR_NODES,'E_BUDGET','bounded existing integer return expression')
    op=z.get('op')
    if op=='ref':
        _,t=own_port(fn,z);need(int_type(t),'E_TYPE','integer declared return reference only');return t
    if op=='const_int':return exact_int_literal(z)
    need(op=='int_binary','E_SCOPE','declared parameter, exact literal or existing pure integer binary expression only')
    exact(z,('op','operator','overflow','args'))
    need(z['operator']in ('add','sub','mul','div','mod') and z['overflow']in ('wrap','checked') and type(z['args'])is list and len(z['args'])==2,'E_SCOPE','explicit existing bounded integer operator/mode')
    a,b=z['args'];t=return_expr_type(fn,a,depth+1,count);u=return_expr_type(fn,b,depth+1,count)
    need(t==u,'E_TYPE','integer return expression operand width/sign disagree')
    if z['operator']in ('div','mod'):
        # Conservative editor subset: exact nonzero integer divisor witness.
        # This deliberately does not claim all possible overflow outcomes are
        # safe; actual checked/wrap arithmetic and Gate retain original rules.
        need(b.get('op')=='const_int' and int(b['bits_hex'],16)!=0,'E_SCOPE','explicit exact nonzero integer divisor in guard return')
    return t

def guard_statement(fn,z,depth=1):
    # Preserve original bounded entry guard control, only admit more
    # existing integer return expressions with independent exact witnesses.
    need(type(z)is dict and set(z)in ({'op','mode','cond','body'},{'op','mode','cond','body','else'})and z['op']=='activate'and z['mode']=='once'and depth<=2,'E_SCOPE','one or two bounded pure typed entry guards')
    c=z['cond'];exact(c,('op','operator','args'));need(c['op']=='int_compare'and c['operator']in ('eq','ne','lt','le','gt','ge')and type(c['args'])is list and len(c['args'])==2,'E_SCOPE','typed integer comparison guard')
    _,t=own_port(fn,c['args'][0]);need(int_type(t),'E_TYPE','integer guard parameter');exact_int_literal(c['args'][1],t)
    body=z['body'];need(type(body)is list and len(body)==1,'E_SCOPE','one explicit guard return')
    end=body[0];exact(end,('op','value'));need(end['op']=='end','E_SCOPE','guard ends only at its own function')
    ret=return_expr_type(fn,end['value']);need(int_type(ret)and ret==fn.get('returns'),'E_TYPE','exact declared integer return width/sign')
    other=z.get('else',[]);need(type(other)is list and len(other)<=1,'E_SCOPE','bounded optional second guard')
    if other:guard_statement(fn,other[0],depth+1)

def _claims(s,req):
    exact(req,('schema','program','edits'));need(req['schema']==SCHEMA and req['program']==pin(s),'E_STALE','exact original accepted ProgramPin on entire proposal')
    edits=req['edits'];need(type(edits)is list and 1<=len(edits)<=MAX_EDITS and len(canon(req))<=MAX_REQUEST,'E_BUDGET','explicit one to sixteen bounded typed structural operations')
    defs=direct.canonical_defs(s);reg=s['relation_report']['identity_registry'];seen_blocks=set();seen_refs=set();ref_phase=False;affected=set();claims=[]
    for q in edits:
        need(type(q)is dict,'E_EDIT','explicit structural operation')
        if q.get('op')==INSERT:
            exact(q,('op','block_id','old_block_sha','previous_statement_id','next_statement_id','statement'))
            need(not ref_phase,'E_EDIT','explicit ordered inserts precede reference changes; no implicit reordering')
            f,path,old,rows=stmt.block(s,q['block_id']);need(tuple(path)==('body',)and q['block_id']not in seen_blocks,'E_CONFLICT','one insertion per original entry block')
            need(sha(old)==q['old_block_sha']and bool(rows)and q['previous_statement_id']is None and q['next_statement_id']==rows[0]['statement_id'],'E_STALE','exact original block and first statement anchor')
            guard_statement(defs[f],q['statement']);seen_blocks.add(q['block_id']);affected.add(f);claims.append({'kind':'insert','owner':f,'node_id':q['block_id'],'old_path':list(path),'old_sha256':sha(old)})
        elif q.get('op')==REPLACE:
            exact(q,('op','node_id','old_node_sha','value'));ref_phase=True
            i=q['node_id'];loc=direct.tn.resolve(reg,i);f=loc['definition_id'];need(i not in seen_refs and loc['kind']=='expr','E_CONFLICT','distinct original expression leaf')
            old=direct.canon_node(s,i);need(sha(old)==q['old_node_sha'],'E_STALE','exact original expression fingerprint')
            a,t=own_port(defs[f],old);b,u=own_port(defs[f],q['value']);need(a!=b and int_type(t)and t==u,'E_TYPE','explicit distinct same-width/sign same-owner port replacement')
            seen_refs.add(i);affected.add(f);claims.append({'kind':'reference','owner':f,'node_id':i,'old_path':list(loc['path']),'old_sha256':sha(old),'old_port_id':a,'new_port_id':b})
        else:need(False,'E_EDIT','only original statement insertion and declared reference replacement')
    need(seen_blocks or seen_refs,'E_EDIT','at least one explicit guard insertion or same-type reference edit')
    return claims,affected

def _detached(s,source,registry):
    # Only for original pure planners, NOT a Project snapshot or accepted row.
    return {**s,'source':source,'relation_report':{**s['relation_report'],'identity_registry':registry}}

def compose(s,req):
    need(s['relation_report']['editor_profile']==PROFILE and s['source']['role_scope']==[] and s['source']['types']=={},'E_SCOPE','exact existing ordinary role-free graph relocation source only')
    claims,affected=_claims(s,req);olddefs=direct.canonical_defs(s);oldreg=s['relation_report']['identity_registry'];oldlex={f:graph.lexical(s,f)for f in affected}
    current=s;details=[];allocated=[]
    for q,c in zip(req['edits'],claims):
        if c['kind']=='insert':b,r,change=stmt.edit(current,q)
        else:b,r,change=direct.replace(current,q)
        # Original pure planners return the actual new registry and exact
        # inverse proof. No intermediate source check/Gate or publication.
        ids=change['allocated_node_ids'];need(not(set(ids)&set(allocated)),'E_DIFF','new identity reused');allocated+=ids
        details.append({'original_claim':c,'original_change':change,'source_sha256':sha(b),'identity_registry_sha256':sha(r)})
        current=_detached(s,b,r)
    source=current['source'];reg=current['relation_report']['identity_registry'];newdefs=direct.canonical_defs(current)
    need(set(olddefs)==set(newdefs)and set(reg['live'])==set(oldreg['live'])|set(allocated)and not(set(oldreg['live'])&set(allocated))and reg['retired']==oldreg['retired'] and reg['next_id']==oldreg['next_id']+len(allocated),'E_DIFF','all original stable IDs and allocator/tombstones preserved')
    oldwire,oldpr,_=direct.wire_from_direct(s['source']);newwire,newpr,_=direct.wire_from_direct(source);need(canon(oldpr)==canon(newpr),'E_DIFF','all original stable ports/order/type unchanged')
    need(all({k:v for k,v in olddefs[f].items()if k!='body'}=={k:v for k,v in newdefs[f].items()if k!='body'}and (f in affected or canon(olddefs[f])==canon(newdefs[f]))for f in olddefs),'E_DIFF','unrelated definition or interface changed')
    # Independently reverse just the explicit selected operations using old
    # stable positions in reverse order. Exact original source must return.
    reverse=copy.deepcopy(source);revdefs=direct.defs_raw(reverse)
    for q,c in reversed(list(zip(req['edits'],claims))):
        if c['kind']=='reference':
            path=reg['live'][c['node_id']]['path'];at(revdefs[c['owner']],path[:-1])[path[-1]]=copy.deepcopy(at(olddefs[c['owner']],c['old_path']))
        else:
            path=reg['live'][c['node_id']]['path'];x=at(revdefs[c['owner']],path);need(canon(x[0])==canon(q['statement']),'E_DIFF','inserted guard source differs');x.pop(0)
    need(canon(reverse)==canon(s['source']),'E_DIFF','complete inverse original canonical source differs')
    # All old stable nodes keep owner/kind and content other than explicit
    # changed leaf and its ancestors or the block containing inserted guard.
    changes={c['node_id']:c for c in claims if c['kind']=='reference'}
    for i,v in oldreg['live'].items():
        z=reg['live'][i];f=v['definition_id'];p=tuple(v['path']);np=tuple(z['path']);need(z['definition_id']==f and z['kind']==v['kind'],'E_DIFF','original node owner/kind changed')
        if f not in affected:need(np==p,'E_DIFF','unaffected node position changed');continue
        old=at(olddefs[f],p);new=at(newdefs[f],np)
        touched=any(c['owner']==f and prefix(p,tuple(c['old_path']))for c in claims)
        if not touched:need(canon(old)==canon(new),'E_DIFF','unselected original stable node value changed')
        if type(old)is dict and old.get('op')=='call':need(new.get('target')==old['target']and [v['port_id']for v in new['args']]==[v['port_id']for v in old['args']],'E_DIFF','original call target and evaluation edge ordering changed')
        if i in changes:need(new=={'op':'ref','id':changes[i]['new_port_id']},'E_DIFF','explicit original leaf binding differs')
    # Original lexical/control witness independently verifies each affected
    # definition; old facts change only selected explicit same-type references.
    lex={f:graph.lexical(current,f)for f in affected}
    for f,orig in oldlex.items():
        for i,v in orig.items():
            expected={'access':'read','binding':{'kind':'port','port_id':changes[i]['new_port_id']}}if i in changes else v
            need(lex[f].get(i)==expected,'E_DIFF','original lexical binding/control transfer unexpectedly changed')
        need(set(lex[f])-set(orig)<=set(allocated),'E_DIFF','new lexical fact must belong to new stable node')
    return source,reg,{'operations':details,'affected_definitions':sorted(affected),'original_definition_count':len(olddefs),'original_port_count':len(oldpr['live']),'original_nodes_preserved':len(oldreg['live']),'allocated_node_ids':allocated,'exact_complete_inverse_source':True,'exact_original_lexical_control_except_explicit_refs':True,'all_original_call_targets_and_ordered_edges_preserved':True,'original_lexical_sha256':sha(oldlex),'candidate_lexical_sha256':sha(lex),'original_port_registry_sha256':sha(oldpr),'candidate_port_registry_sha256':sha(newpr),'old_identity_registry_sha256':sha(oldreg),'candidate_identity_registry_sha256':sha(reg)}

def draft(w,program,req):
    need(w.kind=='flat' and w.c.get('edit_profile')==PROFILE and not w.c.get('frozen_head_sha256') and type(w.impl)is Project and w.impl.readonly and type(w.impl.profile)is graph.Profile and type(w.impl.engine)is graph.Engine,'E_SCOPE','exact original read-only ordinary graph relocation authority')
    s=w.read(program,False);e=w.impl.engine;e.verify_pins()
    need(e.pins==s['engine_pins']==s['gate']['pins']and s['approved_spec_sha']==e.policy.hash==w.c['approved_spec_sha256']and s['gate']['status']=='tested','E_PIN','same original accepted old authority')
    for key,(module,h)in COMPONENTS.items():need(e.pins.get(key)==h and Path(e.components[key]).resolve()==Path(module.__file__).resolve() and file_sha(Path(module.__file__))==h,'E_ENGINE','exact original pure structural planner component')
    source,reg,change=compose(s,req);p=e.prepare(source,s['revision']+1);tr=e.call(e.lower(source),s['revision']+1,'translate')
    ck=p['check'];ids={v['id']for v in tr['ir']['functions']};olddefs=set(direct.canonical_defs(s));need(ids==olddefs and len(ids)==s['gate']['checked']['functions']and ck['checked_ir_sha256']==tr['checked_ir_sha256']==sha(tr['ir'])and ck['independent_transport_verified']is True and ck['effect_mask']==0 and ck['requires_atomic']is False and ck['may_pause']is False and p['source_sha256']==sha(source),'E_PIN','actual independently checked pure fully linked structural candidate')
    need(w.read(program,False)==s,'E_STALE','original exact head changed while proposal checked');e.verify_pins()
    receipt={'schema':'bind-typed-structural-draft-receipt-v2','planner_source_sha256':file_sha(Path(__file__).resolve()),'source_program':program,'prospective_revision':s['revision']+1,'original_gate_sha256':sha(s['gate']),'old_approved_spec_sha256':e.policy.hash,'engine_pins':copy.deepcopy(e.pins),'request_sha256':sha(req),'candidate_source_sha256':sha(source),'candidate_identity_registry_sha256':sha(reg),'checked_ir_sha256':ck['checked_ir_sha256'],'checked_receipt_sha256':sha(ck),'change':change,'status':'checked_candidate_execution_pending','runtime_cases':'not_run_in_preview','approval_granted':False,'business_accepted':False,'committed':False,'scope':'detached exact old Pin structural draft; old policy unchanged, no approval/commit or new Store'}
    artifact={'schema':ARTIFACT,'source_program':program,'source_sha256':sha(source),'identity_registry_sha256':sha(reg),'source':source,'identity_registry':reg,'request':copy.deepcopy(req),'receipt':receipt}
    need(len(canon(artifact))+1<=MAX_ARTIFACT,'E_BUDGET','bounded detached structural artifact')
    return artifact

def publish(w,program,req,output,*,publish_files):
    output=Path(output).absolute()
    # Exact host core may be an equivalent external copy. Also protect the
    # original pinned graph component's real toolchain root.
    roots=(Path(w.c['core']).resolve().parents[1],Path(graph.__file__).resolve().parent.parent)
    need(not os.path.lexists(output)and output.parent.is_dir()and not any(output.resolve().is_relative_to(root)for root in roots),'E_OUTPUT','new detached artifact outside installed toolchain required')
    artifact=draft(w,program,req);raw=canon(artifact)+b'\n';from hashlib import sha256
    publish_files([(output,raw)])
    return {'ok':True,'schema':ARTIFACT,'output':str(output),'artifact_raw_sha256':sha256(raw).hexdigest(),'artifact_bytes':len(raw),'candidate_source_sha256':artifact['source_sha256'],'candidate_identity_registry_sha256':artifact['identity_registry_sha256'],'receipt':artifact['receipt']},0
