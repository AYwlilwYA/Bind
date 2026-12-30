"""Detached typed structural proposal v2 on one exact accepted ordinary graph Pin.
No original authority mutation, approval, commit, cached Gate or new language rule.
"""
from pathlib import Path
import copy,os,re
from collections import Counter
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

# Narrow observer for a pre-existing, by-value signed integer parameter's
# activation-local assignment. This does NOT extend general graph relocation.
# Original direct wire maps stable PortID to ABI name, and VM frame arguments
# are values unless closure captures; actual IR below excludes capture/dynamic
# forms and checks the local bind slot against every exact source assignment.
# The only new candidate operation in this variant is entry guard insertion.
PURE_IR_OPS=frozenset(('load','bind','const_int','cast_int','call','const','end','int_binary','jump','jump_false','prim','bit_binary','shift','int_compare','list','record'))

def closed_signed(t):
    return int_type(t) and t['signed'] is True and t['bits'] in (32,64)

def exact_checked_signed(source_type,checked_type):
    # Original core semantic_int.hpp canonical representation of signed64 is
    # i64 in checked legacy transport. This is representation equality, not a
    # conversion or type inference. Other widths require raw equality.
    return closed_signed(source_type) and (canon(source_type)==canon(checked_type) or (canon(source_type)==canon({'kind':'int','bits':64,'signed':True}) and type(checked_type)is str and checked_type=='i64'))

def scalar_assignments(s,f):
    fn=direct.canonical_defs(s)[f];rows=s['relation_report']['identity_registry']['live'];assign={}
    for i,r in rows.items():
        if r['definition_id']!=f or r['kind']!='stmt':continue
        q=tuple(r['path']);v=at(fn,q)
        if v.get('op')!='bind' or v.get('target')not in fn['ports']:continue
        n=v['target'];assign[i]={'port_id':n,'path':list(q),'type':fn['ports'][n]['type'],'source_sha256':sha(v)}
    if not assign:return {}
    # The previous strict scope still applies to other functions. This
    # extension is deliberately smaller than general parameter mutation.
    need(not fn.get('type_params') and closed_signed(fn.get('returns')) and all(closed_signed(v['type'])and v['type']==fn['returns']for v in fn['ports'].values()),'E_SCOPE','closed signed scalar parameter/return representation only')
    need(all(len(r['path'])==2 and r['path'][0]=='body' and type(r['path'][1])is int for r in assign.values())and len({r['port_id']for r in assign.values()})==len(assign),'E_SCOPE','only one existing top-level value assignment per changed formal')
    return assign

def select_existing_scalar_scope(s,req):
    # Selection derives from the already accepted graph, not error text or
    # an arbitrary requested permission. Original request validation applies.
    need(type(req)is dict and 'program'in req and canon(req['program'])==canon(pin(s)),'E_STALE','exact canonical accepted Pin required')
    claims,affected=_claims(s,req)
    formal={f:scalar_assignments(s,f)for f in affected}
    if not any(formal.values()):return False
    need(all(c['kind']=='insert'for c in claims),'E_SCOPE','formal-writing structural variant admits entry guard insertions only')
    return True

def checked_scalar_bindings(s,source,reg,change,old_receipt,new_receipt):
    # Both full checked translations are actual original-engine outputs;
    # their hashes must be bound by the accepted Gate and fresh candidate.
    old_ir=old_receipt['ir'];new_ir=new_receipt['ir']
    need(sha(old_receipt)==s['gate']['projection']['actual_translate_receipt_sha256'] and sha(old_ir)==old_receipt['checked_ir_sha256']==s['gate']['checked']['checked_ir_sha256']and sha(new_ir)==new_receipt['checked_ir_sha256'],'E_PIN','actual original Gate full translate receipt and old/new IR identity')
    # Original checked mixed-scalar descriptor schema4 has no atomic or
    # constraint fields by its exact independent loader. Schema5 carries
    # explicit empty regions/constraints. Both transports are original, and
    # the variant does not switch descriptor schema between old and new.
    need(type(old_ir)is dict and type(new_ir)is dict and type(old_ir.get('schema'))is int and old_ir.get('schema')==new_ir.get('schema'),'E_SCOPE','same exact original checked schema')
    for ir in (old_ir,new_ir):
        need(type(ir)is dict and type(ir.get('schema'))is int and (ir['schema']==4 and set(ir)=={'entry','functions','imports','schema'} or ir['schema']==5 and set(ir)=={'atomic_regions','constraints','entry','functions','imports','schema','source_schema'} and type(ir['source_schema'])is int and ir['source_schema']==1 and ir['atomic_regions']==[] and ir['constraints']==[]) and type(ir['functions'])is list and ir['imports']==[],'E_SCOPE','exact closed direct pure checked schema4 or schema5 original source only')
        need(all(type(f)is dict and type(f['effect_mask'])is int and f['effect_mask']==0 and f['requires_atomic'] is False and f['may_pause'] is False and f['type_params']==[] and type(f['code'])is list and all(type(z)is dict and z['op']in PURE_IR_OPS for z in f['code'])for f in ir['functions']),'E_SCOPE','checked immutable direct-call scalar activation scope; no captures or host/dynamic transfers')
    cur=_detached(s,source,reg);proof=[]
    for f in change['affected_definitions']:
        writes=scalar_assignments(s,f)
        if not writes:continue
        after=scalar_assignments(cur,f)
        need(set(after)==set(writes) and all(after[i]['port_id']==v['port_id'] and after[i]['type']==v['type'] and after[i]['source_sha256']==v['source_sha256']for i,v in writes.items()),'E_DIFF','existing stable formal writes unchanged')
        fn=direct.canonical_defs(s)[f]
        of=next((z for z in old_ir['functions']if z['id']==f),None);nf=next((z for z in new_ir['functions']if z['id']==f),None)
        need(of is not None and nf is not None and canon(of['ports'])==canon(nf['ports']) and canon(of['returns'])==canon(nf['returns']) and exact_checked_signed(fn['returns'],of['returns']) and exact_checked_signed(fn['returns'],nf['returns']),'E_TYPE','original checked stable ABI exact')
        by={z['id']:z for z in of['ports']}
        need(len(of['ports'])==len(nf['ports'])==len(by)==len(fn['ports'])and set(by)=={v['abi_name']for v in fn['ports'].values()},'E_TYPE','exact stable port and checked ABI bijection')
        need(all(type(z)is dict and set(z)=={'id','slot','type'} for z in of['ports'])and len({z['slot']for z in of['ports']})==len(of['ports']),'E_TYPE','unique exact checked activation slots')
        for irf in (of,nf):
            need(type(irf['locals'])is list and all(exact_checked_signed(v['type'],by[v['abi_name']]['type']) and type(by[v['abi_name']]['slot'])is int and 0<=by[v['abi_name']]['slot']<len(irf['locals']) and irf['locals'][by[v['abi_name']]['slot']]==v['abi_name'] for v in fn['ports'].values()),'E_TYPE','both exact typed by-value activation slot tables')
        slots={z['slot']for z in of['ports']}
        observed=[];observed_reads=[]
        for snapshot,table,irf in ((s,writes,of),(cur,after,nf)):
            expected={(by[fn['ports'][v['port_id']]['abi_name']]['slot'],'$/defs/'+f+'/'+ '/'.join(map(str,v['path']))) for v in table.values()}
            need(all(type(z.get('a'))is int for z in irf['code']if z['op']in ('bind','load')),'E_TYPE','exact checked local slot operand')
            actual=[(z['a'],z['path'])for z in irf['code']if z['op']=='bind' and z['a']in slots]
            need(set(actual)==expected and len(actual)==len(expected),'E_DIFF','checked formal-slot writes exactly match preserved stable source statements')
            observed.append(sorted([list(z)for z in actual]))
            # Exact stable source reference sites also match every actual
            # parameter-slot read, including the new admitted entry guard.
            sf=direct.canonical_defs(snapshot)[f];refs=[]
            for i,r in snapshot['relation_report']['identity_registry']['live'].items():
                if r['definition_id']!=f or r['kind']!='expr':continue
                v=at(sf,r['path'])
                if v.get('op')=='ref' and v['id']in fn['ports']:
                    refs.append((by[fn['ports'][v['id']]['abi_name']]['slot'],'$/defs/'+f+'/'+ '/'.join(map(str,r['path']))))
            loads=[(z['a'],z['path'])for z in irf['code']if z['op']=='load' and z['a']in slots]
            need(Counter(loads)==Counter(refs),'E_DIFF','checked formal-slot reads exactly match all stable source references')
            observed_reads.append(sorted([list(z)for z in loads]))
        proof.append({'definition_id':f,'old_writes':writes,'new_writes':after,'checked_ports':of['ports'],'old_checked_formal_slot_writes':observed[0],'new_checked_formal_slot_writes':observed[1],'old_checked_formal_slot_reads':observed_reads[0],'new_checked_formal_slot_reads':observed_reads[1]})
    need(bool(proof),'E_SCOPE','actual existing scalar assignment proof required')
    return {'original_translate_receipt_sha256':sha(old_receipt),'candidate_translate_receipt_sha256':sha(new_receipt),'original_checked_ir_sha256':sha(old_ir),'candidate_checked_ir_sha256':sha(new_ir),'direct_closed_scalar_activation':True,'all_existing_formal_writes_exact':True,'all_original_and_candidate_formal_reads_exact':True,'witnesses':proof}

def scalar_lexical(s,f):
    formal=scalar_assignments(s,f)
    if not formal:return graph.lexical(s,f)
    fn=direct.canonical_defs(s)[f];r=s['relation_report']['identity_registry'];rows={tuple(z['path']):(i,z['kind'])for i,z in r['live'].items()if z['definition_id']==f};out={};seen=set()
    # Strict lexical subset. No shared unknown capture/escaping type or inferred
    # branch join binding. Parameters are direct identities; local declarations
    # and their writes/read uses are independently resolved to stable NodeIDs.
    declarations={}
    def mark(p,kind,detail):
        need(p in rows and rows[p][1]==kind,'E_STORE','exact stable lexical semantic node');i=rows[p][0];need(i not in out,'E_DIFF','duplicate lexical event');out[i]=detail
    def expr(p,env):
        for q,(i,k)in rows.items():
            if k!='expr'or not prefix(p,q):continue
            need(i not in seen,'E_DIFF','lexical expression visited twice');seen.add(i);x=at(fn,q)
            need(x['op']not in ('closure','invoke','attempt'),'E_SCOPE','unknown callable/early-exit expression cannot be moved under ordinary lexical proof')
            if x['op']=='ref':
                n=x['id'];need(n in env,'E_SCOPE','unproved lexical reference across source/destination control scope')
                mark(q,'expr',{'access':'read','binding':env[n]})
    def decl(n,q,kind,env):
        need(isinstance(n,str)and n not in fn['ports']and n not in {z['abi_name']for z in fn['ports'].values()}and n not in declarations,'E_SCOPE','ambiguous shadow/branch join local binding')
        i=rows[q][0];declarations[n]=i;env[n]={'kind':'local','node_id':i};mark(q,kind,{'access':'declare','binding':env[n]})
    def block(body,p,env,loops):
        env=dict(env)
        for j,x in enumerate(body):
            q=p+(j,);op=x['op']
            if op=='bind':
                expr(q+('value',),env);n=x['target']
                if n in env:
                    if env[n]['kind']!='local':
                        need(env[n]=={'kind':'port','port_id':n} and len(q)==2 and q[0]=='body' and rows[q][0] in formal and formal[rows[q][0]]['port_id']==n,'E_SCOPE','only a proved existing top-level signed scalar parameter write')
                    mark(q,'stmt',{'access':'write','binding':env[n]})
                else:decl(n,q,'stmt',env)
            elif op=='activate':
                need(x['mode']in ('once','keep'),'E_SCOPE','ordinary existing control only')
                expr(q+('cond',),env)
                block(x['body'],q+('body',),env,loops+([rows[q][0]]if x['mode']=='keep'else[]))
                if 'else'in x:block(x['else'],q+('else',),env,loops)
            elif op=='match':
                expr(q+('value',),env)
                for tag,arm in sorted(x['cases'].items()):
                    q2=q+('cases',tag);ae=dict(env)
                    if 'bind'in arm:
                        n=arm['bind'];need(n not in ae,'E_SCOPE','payload shadow scope not proven');decl(n,q2+('bind',),'binder',ae)
                    block(arm['body'],q2+('body',),ae,loops)
            elif op in ('break','continue'):
                need(loops,'E_SCOPE','exact enclosing loop target required');mark(q,'stmt',{'access':op,'target_loop_node_id':loops[-1]})
            elif op=='end':
                need('target'not in x,'E_SCOPE','unproved nonlocal exit target');expr(q+('value',),env);mark(q,'stmt',{'access':'end','definition_id':f,'reason':x.get('reason')})
            else:raise graph.base.Error('E_SCOPE','runtime/effect transfer outside ordinary lexical move scope')
    block(fn['body'],('body',),{i:{'kind':'port','port_id':i}for i in fn['ports']},[])
    need(seen=={i for i,k in rows.values()if k=='expr'},'E_DIFF','exact lexical expression coverage')
    return out

def compose(s,req):
    need(s['relation_report']['editor_profile']==PROFILE and s['source']['role_scope']==[] and s['source']['types']=={},'E_SCOPE','exact existing ordinary role-free graph relocation source only')
    need(select_existing_scalar_scope(s,req),'E_SCOPE','exact existing scalar assignment variant only');claims,affected=_claims(s,req);olddefs=direct.canonical_defs(s);oldreg=s['relation_report']['identity_registry'];oldlex={f:scalar_lexical(s,f)for f in affected}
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
    lex={f:scalar_lexical(current,f)for f in affected}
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
    oldtr=e.call(e.lower(s['source']),s['revision'],'translate')
    need(sha(tr)==p['projection']['actual_translate_receipt_sha256'],'E_PIN','actual candidate full translate equals independently prepared original projection')
    change['scalar_formal_assignment_proof']=checked_scalar_bindings(s,source,reg,change,oldtr,tr)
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
