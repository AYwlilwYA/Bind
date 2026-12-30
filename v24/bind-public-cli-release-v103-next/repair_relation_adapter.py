"""One small repair extension over the unchanged actual Project planner/CAS.

The old relation planner is still the authority for ordinary operations. An
add_port_bound intent extends that very private source candidate with explicit,
complete, fingerprinted pure binding expressions. No second persistent store.
Only the isolated synchronous repair commit invocation scopes this extension
into the original Project's module-level planner. Existing Project.commit,
Engine.verify, approved policy, and _publish execute unchanged.
"""
from __future__ import annotations
import copy
from contextlib import contextmanager
from pathlib import Path
import relations as R
from relations import Error, need, canon, sha, file_sha, at
ORIGINAL=R.edit_plan
ROOT=Path(__file__).resolve().parent

def components():
    return {'project_cas_sha256':file_sha(Path(R.__file__).resolve()),
      'relation_adapter_sha256':file_sha(Path(__file__).resolve()),
      'repair_planner_sha256':file_sha(ROOT/'repair_planner.py'),
      'repair_operations_sha256':file_sha(ROOT/'repair_operations.py')}

def edit_plan(base,policy,request):
    if request.get('op')!='add_port_bound':return ORIGINAL(base,policy,request)
    need(set(request)=={'op','definition_id','port','type','site_bindings'},'E_EDIT','exact explicit per-site port delta required')
    old=R.relations(base);target=request['definition_id'];port=request['port'];callers=[c for c in old['calls']if c['to']==target]
    rows=request['site_bindings']
    need(isinstance(rows,list) and len(rows)==len(callers) and len(callers)<=256,
         'E_EDIT','complete explicit per-site bindings required')
    by_path={}
    for row in rows:
        need(isinstance(row,dict) and set(row)=={'source_path','old_node_sha','value'} and isinstance(row['source_path'],list),'E_EDIT','explicit binding shape')
        key=canon(row['source_path']);need(key not in by_path,'E_EDIT','duplicate call route');by_path[key]=row
    need(set(by_path)=={canon(c['source_path']) for c in callers},'E_REFERENCE','per-site delta must cover every actual direct caller')
    # Delegate signature, actual reverse call sites, evaluation order and
    # policy-impact derivation to ORIGINAL. Its temporary literal is never
    # checked/executed/published and is replaced before the candidate escapes.
    skeleton={k:copy.deepcopy(v) for k,v in request.items() if k!='site_bindings'}
    skeleton.update(op='add_port',default_literal=None)
    candidate,_,report=ORIGINAL(base,policy,skeleton)
    for c in callers:
        row=by_path[canon(c['source_path'])];n=at(candidate,c['source_path'])
        need(row['old_node_sha']==c['node_sha'] and sha(at(base,c['source_path']))==c['node_sha'],'E_STALE','actual stable call fingerprint differs')
        need([x['port']for x in n['args']]==c['eval_order']+[port] and n['args'][-1]=={'port':port,'value':{'op':'const','value':None}},'E_STALE','existing planner append differs')
        v=copy.deepcopy(row['value'])
        need(isinstance(v,dict) and (v.get('op')=='const' and set(v)=={'op','value'} or v.get('op')=='ref' and set(v)=={'op','id'} and isinstance(v['id'],str)),
             'E_EDIT','only explicit literal or stable ref, no inferred expression/effect')
        n['args'][-1]={'port':port,'value':v}
    new=R.relations(candidate);changed=sorted(k for k in set(old['definitions'])|set(new['definitions'])if old['definitions'].get(k)!=new['definitions'].get(k))
    closure=sorted(R.reverse(old,changed)|R.reverse(new,changed));impact=policy.impact(old,new,changed)
    signatures=sorted(k for k in changed if old['definitions'].get(k,{}).get('signature')!=new['definitions'].get(k,{}).get('signature'))
    direct=[]
    for c in callers:
        n=at(candidate,c['source_path']);direct.append({'from':c['from'],'to':target,'path':c['source_path'],'before':c['eval_order'],
            'after':[a['port']for a in n['args']],'action':'append_explicit_bound_value','node_sha':c['node_sha'],'new_node_sha':sha(n)})
    need(changed==report['changed_definitions'] and closure==report['reverse_dependency_closure'] and signatures==report['signature_changed'],
         'E_GATE','pure per-site values unexpectedly alter definition/dependency migration')
    report.update(candidate_bundle_sha=sha(candidate),request=copy.deepcopy(request),changed_definitions=changed,
                  reverse_dependency_closure=closure,signature_changed=signatures,direct_call_migrations=direct,
                  constraints=impact,pending_approval=[x for x in impact if x['status']=='needs_reapproval'],
                  unresolved=new['unresolved'],workspace_only_release_review=[q for q in signatures if q in old['exports']or q in new['exports']],
                  relation_sha=sha(new))
    return candidate,new,report

@contextmanager
def publication_scope(project,candidate_sha,component_lock):
    """Single-threaded public process scope only. No mutation of source files,
    old project_cas pins or authoritative storage. Require actual candidate
    digest before the real gate and exact returned gate receipt before the
    original Project can perform its existing atomic CAS.
    """
    need(project.__class__ is R.Project and project.profile is None and R.edit_plan is ORIGINAL,
         'E_SCOPE','requires unchanged relationship Project and isolated repair dispatch')
    need(components()==component_lock,'E_ENGINE','repair planner/component pin differs')
    verify=project.engine.verify
    def checked(candidate,relations):
        need(components()==component_lock and sha(candidate)==candidate_sha,
             'E_STALE','actual candidate/repair component differs before real gate')
        result=verify(candidate,relations)
        need(components()==component_lock and result.get('program_sha')==candidate_sha,
             'E_GATE','actual validated candidate differs before publication')
        return result
    R.edit_plan=edit_plan;project.engine.verify=checked
    try:yield
    finally:
        R.edit_plan=ORIGINAL;project.engine.verify=verify
