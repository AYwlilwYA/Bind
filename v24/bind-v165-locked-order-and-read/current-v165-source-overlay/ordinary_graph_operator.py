"""Bounded ordinary installed comparator edits on existing locked and GraphMove Projects.
No new engine, profile identifier, policy grant, database writer or pin migration.
"""
import copy
from pathlib import Path
from flat_profile import need,pin,sha,canon,at,file_sha
import standard_locked_project as locked
import standard_direct_large as direct
import standard_graph_move as move
import source_local_graph_ops as graph

OP=graph.OP
RELATIONS=graph.RELATIONS
EXTRA_FIELDS=('source_profile','definition_clone_editor_sha256','typed_literal_editor_sha256','typed_signature_editor_sha256','multi_data_root_sha256','local_closed_data_engine_sha256','float_editor_sha256','atomic_leaf_batch_sha256')
def supports_config(c):
    return (c.get('kind')=='flat' and c.get('edit_profile') in (locked.PROFILE,move.PROFILE)
            and c.get('core_sha256')==direct.bn.CORE_SHA and c.get('writable') is True
            and not c.get('frozen_head_sha256') and not any(k in c for k in EXTRA_FIELDS))

def choose_profile(c,original):
    need(supports_config(c),'E_SCOPE','exact writable ordinary graph comparator edit; no alternate or stacked editor')
    if c['edit_profile']==locked.PROFILE:
        need(original is locked.LockedDirectProfile,'E_SCOPE','exact original locked profile')
        return Profile
    need(original is move.Profile,'E_SCOPE','exact original GraphMove profile')
    return UnlockedProfile

def require_unlocked(s):
    src=s['source'];report=s['relation_report']
    need(report.get('editor_profile')==move.PROFILE and 'library_lock_provenance' not in report,'E_SCOPE','exact original unlocked GraphMove snapshot; no library authority substitution')
    graph.old.require_scope(src)
    # Only the actual cold-start shape: one explicit package, exactly the
    # entry package/version. Multi-package unlocked ownership is ambiguous.
    need(type(src.get('packages')) is list and len(src['packages'])==1,'E_SCOPE','unlocked multi-package ownership is not admitted')
    p=src['packages'][0];e=src['entry'];owner=(p['id'],p['version'])
    need(owner==(e['package'],e['version']),'E_SCOPE','unlocked entry package does not own graph')
    cv,_=direct.compat(s);_,orig,defs,registry,_=direct.up.state(cv)
    need(set(defs)==set(direct.canonical_defs(s)) and all((row['package'],row['version'])==owner for row in orig.values()),'E_SCOPE','unlocked ownership must cover exact canonical definitions')
    return owner

def describe_unlocked(s,nid):
    owner=require_unlocked(s)
    loc=direct.tn.resolve(s['relation_report']['identity_registry'],nid)
    f=loc['definition_id'];fn=direct.canonical_defs(s)[f];x=direct.canon_node(s,nid)
    need(f.startswith(owner[0]+'@'+owner[1]+'::'),'E_SCOPE','unlocked definition ownership differs')
    value=(loc['kind']=='expr' and type(x) is dict and set(x)=={'op','name','args'}
           and x['op']=='prim' and type(x['name']) is str and x['name'] in graph.COMPARATORS
           and type(x['args']) is list and len(x['args'])==2
           and all(graph.i64_value(z,fn['ports']) for z in x['args']))
    return loc,x,None if value else graph.SCOPE+' required'

def query_unlocked(s,req):
    require_unlocked(s)
    rel=req.get('relation');budget=req.get('max_bytes',8192)
    need(type(budget) is int and 512<=budget<=65536,'E_BUDGET','max_bytes must be 512..65536')
    out={'ok':True,'program':pin(s),'relation':rel}
    if rel=='standard-definitions':
        direct.bn.exact(req,('relation',),('cursor','max_bytes'))
        ds=direct.canonical_defs(s);ids=sorted(ds);cur=req.get('cursor',0)
        need(type(cur) is int and 0<=cur<=len(ids),'E_QUERY','exact definitions cursor')
        e=s['source']['entry'];entry=e['package']+'@'+e['version']+'::'+e['def']
        out.update(definitions=[],total=len(ids),entry=entry,next_cursor=None)
        for j,f in enumerate(ids[cur:],cur):
            fn=ds[f]
            out['definitions'].append({'definition_id':f,'definition_sha256':sha(fn),'port_count':len(fn['ports']),'app_owned':True})
            out['next_cursor']=j+1 if j+1<len(ids) else None
            if len(canon(out))+1>budget:
                out['definitions'].pop();out['next_cursor']=j;break
        need(out['next_cursor']!=cur,'E_BUDGET','definition row does not fit; increase max_bytes')
    elif rel=='standard-edit-options':
        direct.bn.exact(req,('relation','node_id'),('max_bytes',))
        nid=req['node_id'];loc,x,reason=describe_unlocked(s,nid)
        out.update(node_id=nid,definition_id=loc['definition_id'],node_sha=sha(x),
                   operator_edit_supported=reason is None,reason=reason)
        if reason is None:
            out.update(current_operator=x['name'],allowed_operators=[n for n in graph.COMPARATORS if n!=x['name']],
                       request_template={'op':OP,'node_id':nid,'old_node_sha':sha(x),'new_operator':None},scope=graph.SCOPE)
    else:need(False,'E_QUERY','explicit graph discovery relation')
    need(len(canon(out))+1<=budget,'E_BUDGET','exact graph discovery budget');return out

def derive_unlocked(s,req):
    direct.bn.exact(req,('op','node_id','old_node_sha','new_operator'))
    need(req['op']==OP,'E_EDIT','explicit comparator edit operation required')
    loc,x,reason=describe_unlocked(s,req['node_id'])
    need(sha(x)==req['old_node_sha'],'E_STALE','exact current node fingerprint required')
    need(reason is None,'E_SCOPE',reason or 'unsupported operator edit')
    op=req['new_operator'];need(type(op) is str and op in graph.COMPARATORS and op!=x['name'],'E_EDIT','choose a different supported comparator')
    src=s['source'];b=copy.deepcopy(src);f=loc['definition_id'];path=loc['path']
    changed=at(direct.defs_raw(b)[f],path)
    need(canon(changed)==canon(x),'E_DIFF','exact selected expression changed')
    changed['name']=op
    inverse=copy.deepcopy(b);at(direct.defs_raw(inverse)[f],path)['name']=x['name']
    need(canon(inverse)==canon(src),'E_DIFF','operator-only structural inverse differs')
    cs={**s,'source':b};require_unlocked(cs)
    cv,_=direct.compat(cs);_,_,_,registry,_=direct.up.state(cv)
    need(canon(registry)==canon(s['relation_report']['identity_registry']),'E_DIFF','stable graph registry changed')
    return b,copy.deepcopy(registry),{
        'operation':'replace_operator','node_id':req['node_id'],'definition_id':f,
        'old_operator':x['name'],'new_operator':op,'old_node_sha':sha(x),
        'new_node_sha':sha(changed),'preserved_node_identity':True,
        'operand_order_unchanged':True,'allocated_node_ids':[],'retired_node_ids':[],
        'unrelated_source_unchanged':True,'scope':graph.SCOPE}

def require_locked(s):
    graph.old.require_scope(s['source'])
    graph.locks.validate(s['source'],s['relation_report']['library_lock_provenance'],direct)

def query(s,req):
    if s['relation_report'].get('editor_profile')==move.PROFILE:return query_unlocked(s,req)
    require_locked(s)
    return graph.query(s,req)

class ComparatorPlanner:
    def plan(self,s,req):
        if req.get('op')!=OP:return super().plan(s,req)
        self.verify_snapshot(s)
        need(s['engine_pins']==self.engine.pins,'E_ENGINE','original ordinary engine pins differ')
        unlocked=s['relation_report'].get('editor_profile')==move.PROFILE
        if unlocked:
            b,r,c=derive_unlocked(s,req)
            # Preserve every existing GraphMove history component byte for byte;
            # a comparator replacement is not a relocation/reorder event.
            meta={'definition_lifecycle':copy.deepcopy(move.v.metadata(s)),
                  'original_definition_retirements':copy.deepcopy(move.previous.history(s)),
                  'clipboard_pastes':copy.deepcopy(move.clip.history(s)),
                  'static_port_retirements':copy.deepcopy(move.prev.history(s)),
                  'graph_edits':copy.deepcopy(move.history(s))}
        else:
            require_locked(s)
            b,r,c=graph.derive(s,req)
            meta={'library_lock_provenance':copy.deepcopy(s['relation_report']['library_lock_provenance'])}
        rev=s['revision']+1
        prepared=self.engine.prepare(b,rev)
        tr=self.engine.call(self.engine.lower(b),rev,'translate')
        need(tr['checked_ir_sha256']==prepared['check']['checked_ir_sha256']==sha(tr['ir'])
             and c['definition_id'] in {f['id'] for f in tr['ir']['functions']},
             'E_PENDING','original actual independently checked edited definition required')
        report={'schema':'bind-flat-preview-v1','editor_profile':s['relation_report']['editor_profile'],
                'program':pin(s),'request':copy.deepcopy(req),
                'candidate_source_sha256':sha(b),'candidate_revision':rev,
                'change':c,'approval_impact':prepared['impact'],
                'checked_receipt_sha256':sha(prepared['check']),'engine_pins':self.engine.pins,
                'approved_spec_sha256':self.policy.hash,
                'status':'needs_reapproval' if prepared['impact']['pending_approval'] else 'checked_candidate_execution_pending',
                'affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,
                **meta,
                'graph_operator_editor_sha256':file_sha(Path(__file__).resolve()),
                'graph_operator_derivation_sha256':file_sha(Path(graph.__file__).resolve())}
        report['preview_token']=None if prepared['impact']['pending_approval'] else sha(report)
        return b,prepared,report

class Profile(ComparatorPlanner,locked.LockedDirectProfile):
    def plan(self,s,req):
        if req.get('op')=='standard_statement_move_v1':
            h=Path(__file__).resolve().with_name('ordinary_locked_call_swap.py')
            need(h.resolve()==h and file_sha(h)=='6c57e602d600f5cd80514f06aab683f6c8d455943aa83ee9efbe8bb32a9f1098','E_ENGINE','exact locked statement move adapter')
            import ordinary_locked_call_swap as swap
            need(Path(swap.__file__).resolve()==h and file_sha(h)=='6c57e602d600f5cd80514f06aab683f6c8d455943aa83ee9efbe8bb32a9f1098','E_ENGINE','exact imported locked statement move adapter')
            return swap.plan(self,s,req)
        return super().plan(s,req)

class UnlockedProfile(ComparatorPlanner,move.Profile):
    pass
