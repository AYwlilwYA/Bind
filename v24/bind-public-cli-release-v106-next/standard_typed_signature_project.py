"""Existing stable signature operation with explicit declared collection/role types.
No new operation, type semantics, call order, or checker; historical base is intact.
"""
from __future__ import annotations
import copy
from pathlib import Path
from flat_profile import need,pin,sha,canon,at,file_sha
import standard_direct_large as base
up=base.up;bn=base.bn;tn=base.tn;tp=base.tp
OP='standard_signature_add_v1';PROFILE=base.PROFILE
BASE_SHA='2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08'
def admits(source):
    # Initial implementation scope: ordinary direct source with actual distinct
    # ordinary and nominal-role declarations; role-only and other editor scopes
    # retain their exact prior class. This is not a language/profile selection.
    role=source.get('role_scope')
    return isinstance(role,list)and bool(role)and isinstance(source.get('types'),dict)and bool(source['types'])and set(role)<set(base.defs_raw(source))

def exact_current(profile,config):
    h=file_sha(Path(__file__).resolve())
    return type(profile)is Profile and type(profile.engine)is base.Engine and config.get('edit_profile')==PROFILE and config.get('typed_signature_editor_sha256')==h and profile.engine.pins.get('typed_signature_editor')==h and profile.engine.pins.get('direct_port_project')==BASE_SHA

def expanded(d):return isinstance(d,dict)and not(isinstance(d.get('type'),str)and d['type'] in up.SCALARS)

def signature_design(s,d):
    if not expanded(d):return base.signature_design(s,d)
    bn.exact(d,('definition_id','expected_definition_sha','new_port','type','display_index'),('body_leaf_id','old_body_leaf_sha'))
    v,labels=base.compat(s);src,orig,defs,r,pr=up.state(v);f=d['definition_id'];ds=base.canonical_defs(s)
    need(f in defs and sha(ds[f])==d['expected_definition_sha'],'E_STALE','exact canonical definition fingerprint')
    n=d['new_port'];t=d['type'];need(up.cr.label(n)and n not in defs[f]['params'] and all(z['name']!=n for z in ds[f]['ports'].values()),'E_EDIT','unique explicit new display and ABI port')
    # Reuse exact existing declared type checker. No Any, guessed name, layout
    # alias, undeclared type variable, or new generic parameter is introduced.
    tv=defs[f].get('type_params',[]);up.cr.valid_type(t,src['types'],tv)
    need(not list(up.cr.role_edges(t)) or f in src['role_scope'],'E_ROLE','nominal port belongs to explicit role subgraph; ordinary bridge is scalar only')
    need(not any(z['definition_id']==f and z['name']==n for z in pr['retired'].values()),'E_ID_RETIRED','retired port name')
    need(type(d['display_index'])is int and 0<=d['display_index']<=len(pr['display'][f]),'E_EDIT','explicit display position')
    for z in r['live'].values():
        if z['definition_id']!=f:continue
        x=bn.node(defs,z)
        if z['kind']=='binder':need(x!=n,'E_EDIT','binder collision')
        if z['kind']=='stmt':need(x.get('target')!=n,'E_EDIT','local binding collision')
    rel=up.refs(src,orig,defs,r,pr,f);need(not rel['closures']and not rel['type_refs'],'E_DYNAMIC','signature closure dependencies need explicit migration')
    oldset=set(defs[f]['params']);newset=oldset|{n};exclude=[]
    for x in rel['dynamic']:
        need(set(x['argument_ports'])-oldset and set(x['argument_ports'])-newset,'E_DYNAMIC','dynamic named port scope may target old/new signature');exclude.append(x['node_id'])
    body=None;wire=copy.deepcopy(d);wire['expected_definition_sha']=sha(defs[f])
    if 'body_leaf_id'in d or 'old_body_leaf_sha'in d:
        need('body_leaf_id'in d and 'old_body_leaf_sha'in d,'E_EDIT','complete exact leaf change')
        loc=tn.resolve(r,d['body_leaf_id']);x=bn.node(defs,loc)
        need(loc['definition_id']==f and loc['kind']=='expr' and x['op'] in ('const','ref') and sha(base.canon_node(s,d['body_leaf_id']))==d['old_body_leaf_sha'],'E_STALE','exact canonical signature leaf')
        need(not any(z['owner']==f and tn.prefix(tuple(z['path']),tuple(loc['path']))for z in rel['calls']),'E_EDIT','cannot overwrite old argument')
        wire['old_body_leaf_sha']=sha(x);body={'node_id':d['body_leaf_id'],'path':loc['path']}
    w={'schema':'bind-project-signature-draft-v1','program':pin(v),'design':wire,'sites':rel['calls'],'dynamic_exclusions':exclude,'body_leaf':body}
    out=copy.deepcopy(w);out['program']=pin(s);out['design']=copy.deepcopy(d)
    for z in out['sites']:z['old_node_sha']=sha(base.canon_node(s,z['call_node_id']))
    return out,w

def candidate(s,d,req):
    pub,w=signature_design(s,d);need(sha(pub)==req['draft_sha256'],'E_STALE','exact canonical signature draft')
    v,labels=base.compat(s);pr=v['relation_report']['port_registry'];scope=set(base.defs_raw(v['source']));sites={q['call_node_id']:q for q in w['sites']};p_sites={q['call_node_id']:q for q in pub['sites']};converted=[]
    for q in req['bindings']:
        bn.exact(q,('call_node_id','old_node_sha','value'));i=q['call_node_id'];need(i in sites and q['old_node_sha']==p_sites[i]['old_node_sha'],'E_STALE','exact canonical call edge')
        # Explicit existing reference/port only for complex typed additions.
        # Do not duplicate arbitrary evaluation; actual core infers type.
        x=q['value'];need(isinstance(x,dict)and x.get('op')=='ref'and set(x)=={'op','id'},'E_SCOPE','explicit existing typed value reference only')
        z=base.visit(x,sites[i]['owner'],pr,False,scope);converted.append({'call_node_id':i,'old_node_sha':sites[i]['old_node_sha'],'value':z})
    wire,r,pr,c=up.signature(v,w,{'bindings':converted})
    b=base.direct_from_wire(wire,pr,labels,s['source']['retired_fields']);base.wire_from_direct(b)
    c={**c,'explicit_new_type':copy.deepcopy(d['type'])}
    return b,r,c

def query(s,req):
    if req.get('relation')!='standard-signature-draft'or not expanded(req.get('design')):return base.query(s,req)
    bn.exact(req,('relation','design'),('max_bytes',));d,_=signature_design(s,req['design']);out={'ok':True,'program':pin(s),'standard':'bind-0.1-candidate','draft':d,'draft_sha256':sha(d)}
    budget=req.get('max_bytes',65536);need(type(budget)is int and 512<=budget<=65536 and len(canon(out))+1<=budget,'E_BUDGET','bounded exact signature draft')
    return out

class Profile(base.DirectProfile):
    def __init__(self,policy,core=bn.CORE,core_sha=bn.CORE_SHA):
        super().__init__(policy,core,core_sha);p=Path(__file__).resolve();need(file_sha(Path(base.__file__).resolve())==BASE_SHA,'E_ENGINE','exact original direct signature editor')
        self.engine.components['typed_signature_editor']=p;self.engine.pins['typed_signature_editor']=file_sha(p);self.engine.verify_pins()
    def initialize(self,s):
        need(admits(s),'E_SCOPE','exact fresh mixed nominal-role and ordinary source scope')
        return super().initialize(s)
    def plan(self,s,req):
        if req.get('op')!=OP or not expanded(req.get('design')):return super().plan(s,req)
        bn.exact(req,('op','design','draft_sha256','bindings'));b,r,c=candidate(s,req['design'],req)
        p=self.engine.prepare(b,s['revision']+1)
        report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':c,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r}
        report['preview_token']=sha(report);return b,p,report
