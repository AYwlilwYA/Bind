"""Small graph-first source-local discovery and comparator edit adapter.
No direct database access, new engine, or new public profile. Original Project
owns accepted snapshots and CAS; actual core/independent IR/Gate remain authoritative.
"""
import copy
from pathlib import Path
from flat_profile import need,pin,sha,canon,at
import source_local_locked as old
import standard_direct_large as direct
import standard_locked_import as locks

OP='standard_replace_operator_v1'
RELATIONS=('standard-definitions','standard-edit-options')
COMPARATORS=('eq','ne','lt','le','gt','ge')
SCOPE='app-owned binary i64 comparison with unchanged operands and stable NodeID'
def app_owner(s,f):
    a=s['relation_report']['library_lock_provenance']['app']
    return f.split('::',1)[0]==a['id']+'@'+a['version']
def i64_value(z,ports):
    if type(z) is not dict:return False
    if set(z)=={'op','value'} and z['op']=='const':
        return type(z['value']) is int and -(1<<63)<=z['value']<(1<<63)
    return (set(z)=={'op','id'} and z['op']=='ref' and type(z['id']) is str
            and z['id'] in ports and ports[z['id']]['type']=='i64')
def describe(s,nid):
    loc=direct.tn.resolve(s['relation_report']['identity_registry'],nid)
    f=loc['definition_id'];fn=direct.canonical_defs(s)[f]
    x=direct.canon_node(s,nid)
    value=(loc['kind']=='expr' and type(x) is dict and set(x)=={'op','name','args'}
           and x['op']=='prim' and type(x['name']) is str and x['name'] in COMPARATORS
           and type(x['args']) is list and len(x['args'])==2
           and all(i64_value(z,fn['ports']) for z in x['args']))
    supported=app_owner(s,f) and value
    reason=None if supported else 'locked dependency is read-only' if not app_owner(s,f) else SCOPE+' required'
    return loc,x,reason
def query(s,req):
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
            out['definitions'].append({'definition_id':f,'definition_sha256':sha(fn),
                                        'port_count':len(fn['ports']),'app_owned':app_owner(s,f)})
            out['next_cursor']=j+1 if j+1<len(ids) else None
            if len(canon(out))+1>budget:
                out['definitions'].pop();out['next_cursor']=j;break
        need(out['next_cursor']!=cur,'E_BUDGET','definition row does not fit; increase max_bytes')
    elif rel=='standard-edit-options':
        direct.bn.exact(req,('relation','node_id'),('max_bytes',))
        nid=req['node_id'];loc,x,reason=describe(s,nid)
        out.update(node_id=nid,definition_id=loc['definition_id'],node_sha=sha(x),
                   operator_edit_supported=reason is None,reason=reason)
        if reason is None:
            out.update(current_operator=x['name'],allowed_operators=[n for n in COMPARATORS if n!=x['name']],
                       request_template={'op':OP,'node_id':nid,'old_node_sha':sha(x),
                                         'new_operator':None},scope=SCOPE)
    else:need(False,'E_QUERY','explicit graph discovery relation')
    need(len(canon(out))+1<=budget,'E_BUDGET','exact graph discovery budget');return out

def derive(s,req):
    direct.bn.exact(req,('op','node_id','old_node_sha','new_operator'))
    need(req['op']==OP,'E_EDIT','explicit comparator edit operation required')
    loc,x,reason=describe(s,req['node_id'])
    need(sha(x)==req['old_node_sha'],'E_STALE','exact current node fingerprint required')
    need(reason is None,'E_SCOPE',reason or 'unsupported operator edit')
    op=req['new_operator'];need(type(op) is str and op in COMPARATORS and op!=x['name'],'E_EDIT','choose a different supported comparator')
    src=s['source'];proof=s['relation_report']['library_lock_provenance']
    locks.validate(src,proof,direct)
    b=copy.deepcopy(src);f=loc['definition_id'];path=loc['path']
    changed=at(direct.defs_raw(b)[f],path)
    need(canon(changed)==canon(x),'E_DIFF','exact selected expression changed')
    changed['name']=op
    # Prove exact inverse: the only structural change is this comparator name.
    inverse=copy.deepcopy(b);at(direct.defs_raw(inverse)[f],path)['name']=x['name']
    need(canon(inverse)==canon(src),'E_DIFF','operator-only structural inverse differs')
    locks.validate(b,proof,direct);old.require_scope(b)
    # Original canonical direct-wire and exact identity validator; no
    # allocation, retirement, reindexing or ID matching by content.
    cs={**s,'source':b}
    cv,_=direct.compat(cs)
    _,_,_,registry,_=direct.up.state(cv)
    need(canon(registry)==canon(s['relation_report']['identity_registry']),'E_DIFF','stable graph registry changed')
    return b,copy.deepcopy(registry),{
        'operation':'replace_operator','node_id':req['node_id'],'definition_id':f,
        'old_operator':x['name'],'new_operator':op,'old_node_sha':sha(x),
        'new_node_sha':sha(changed),'preserved_node_identity':True,
        'operand_order_unchanged':True,'allocated_node_ids':[],'retired_node_ids':[],
        'unrelated_source_unchanged':True,'scope':SCOPE}

class OperatorPlanner(old.LocalProfile):
    """Internal dispatch for one explicitly addressed operation only."""
    def __init__(self,policy,attestation,expected,component_sha):
        super().__init__(policy,attestation,expected);self.component_sha=component_sha
    def plan(self,s,req):
        if req.get('op')!=OP:return super().plan(s,req)
        need(s['engine_pins']==self.engine.pins,'E_ENGINE','original engine pins differ')
        b,r,c=derive(s,req)
        prepared=self.engine.prepare(b,s['revision']+1)
        tr=self.engine.call(self.engine.lower(b),s['revision']+1,'translate')
        need(tr['checked_ir_sha256']==prepared['check']['checked_ir_sha256']==sha(tr['ir'])
             and c['definition_id'] in {f['id'] for f in tr['ir']['functions']},
             'E_PENDING','original actual independently checked edited definition required')
        report={'schema':'bind-flat-preview-v1','editor_profile':direct.PROFILE,
                'program':pin(s),'request':copy.deepcopy(req),
                'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,
                'change':c,'approval_impact':prepared['impact'],
                'checked_receipt_sha256':sha(prepared['check']),'engine_pins':self.engine.pins,
                'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending',
                'affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,
                'library_lock_provenance':copy.deepcopy(s['relation_report']['library_lock_provenance']),
                'graph_operator_editor_sha256':self.component_sha}
        report['preview_token']=sha(report)
        return b,prepared,report
