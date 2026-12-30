"""Exact ordinary expression replacement in an existing bundle Project.
This is an editor adapter, not a language, alternate engine or store.
Only explicit host profile may select it. Existing Project engine/gate/CAS
and original policy are unchanged; relation derivation uses the existing code.
"""
from __future__ import annotations
import copy,hashlib
from pathlib import Path
from contextlib import contextmanager
import relations as R
from relations import Error,need,canon,sha,at
ORIGINAL=R.edit_plan
PROFILE='bundle-expr-v1'

def adapter_sha():
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()

def validate_component(expected):
    need(isinstance(expected,str) and adapter_sha()==expected,'E_ENGINE','explicit bundle expression editor pin differs')

def edit_plan(base,policy,req):
    """A generic exact semantic expression delta. Do not replace arbitrary
    literal fields/ports/body lists through this operation, guess target
    identity or auto-approve changed business rules.
    """
    if req.get('op')!='replace_expr':return ORIGINAL(base,policy,req)
    need(isinstance(req,dict) and set(req)=={'op','definition_id','relative_path','old_node_sha','value'},'E_EDIT','exact ordinary expression delta required')
    q,rel=req['definition_id'],req['relative_path']
    need(isinstance(q,str)and isinstance(rel,list)and 0<len(rel)<=192 and all(type(k)in(str,int)and(type(k)is str or k>=0)for k in rel),'E_EDIT','invalid stable DefID or semantic route')
    need(isinstance(req['value'],dict)and isinstance(req['value'].get('op'),str),'E_EDIT','explicit new expression object required')
    old=R.relations(base);need(q in old['definitions'],'E_REFERENCE','unknown ordinary source definition')
    prefix=old['origins'][q]['path'];fn=at(base,prefix)
    matches=[n for path,k,n in R.semantic_nodes(fn)if k=='expr'and list(path)==rel]
    need(len(matches)==1 and sha(matches[0])==req['old_node_sha'],'E_STALE','exact original expression anchor differs or is not an expression')
    need(matches[0]!=req['value'],'E_EDIT','no-op expression replacement')
    b=copy.deepcopy(base);parent=at(b,prefix+rel[:-1]);parent[rel[-1]]=copy.deepcopy(req['value'])
    # The same original semantic relationship traversal independently
    # admits the new syntax/explicit call routes. The real compiler gate
    # checks exact types, effects, visibility and scopes before commit.
    new=R.relations(b)
    changed=sorted(k for k in set(old['definitions'])|set(new['definitions'])if old['definitions'].get(k)!=new['definitions'].get(k))
    need(changed==[q]and new['definitions'][q]['signature']==old['definitions'][q]['signature']and old['exports']==new['exports'],'E_EDIT','expression delta must alter exactly one owner body, not interfaces/exports')
    affected=sorted(R.reverse(old,changed)|R.reverse(new,changed));impact=policy.impact(old,new,changed)
    pending=[x for x in impact if x['status']=='needs_reapproval']
    report={'base_bundle_sha':sha(base),'candidate_bundle_sha':sha(b),'request':copy.deepcopy(req),
       'changed_definitions':changed,'reverse_dependency_closure':affected,'signature_changed':[],
       'direct_call_migrations':[],'constraints':impact,'pending_approval':pending,'unresolved':new['unresolved'],
       'workspace_only_release_review':[],'spec_sha':policy.hash,'relation_sha':sha(new),'state':'draft_requires_checks',
       'editor_profile':PROFILE,'editor_sha256':adapter_sha(),
       'semantic_edit':{'definition_id':q,'source_path':prefix+rel,'old_node_sha':sha(matches[0]),'new_node_sha':sha(req['value']),
                       'scope':'exact_expression_replacement_not_interface_migration'}}
    return b,new,report

@contextmanager
def dispatch(expected_adapter_sha,expected_candidate_sha):
    """Scope the already-existing Project planner entry in this isolated,
    synchronous public CLI invocation. The Project still calls its original
    Engine.verify and atomic _publish. No monkey patch to storage or compiler.
    """
    validate_component(expected_adapter_sha)
    need(R.edit_plan is ORIGINAL,'E_SCOPE','bundle expression dispatch must be isolated')
    def bound(base,policy,request):
        validate_component(expected_adapter_sha)
        need(request.get('op')=='replace_expr','E_SCOPE','only explicit expression operation in this dispatch')
        candidate,relations,report=edit_plan(base,policy,request)
        validate_component(expected_adapter_sha)
        need(sha(candidate)==expected_candidate_sha,'E_STALE','candidate differs from explicit checked preview')
        return candidate,relations,report
    R.edit_plan=bound
    try:yield
    finally:R.edit_plan=ORIGINAL
