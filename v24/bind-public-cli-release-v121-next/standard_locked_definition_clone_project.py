"""Composition of original fixed-lock authority and exact V116 definition clone.
Same Bind 0.1, no migration, dependency change or external grant.
"""
from __future__ import annotations
import copy
from pathlib import Path
from flat_profile import need,pin,sha,canon,file_sha
import standard_locked_project as locked
import standard_locked_import as locks
import standard_definition_clone_project as clone
import standard_definition_project as v
import standard_existing_definition_project as prev
import standard_direct_large as base

PROFILE=locked.PROFILE
OP=clone.OP
CLONE_SHA='ba4530668518443552b5c6a1bd6bdf0a4100e43774dd45be8456d350b8aaf878'

def app_guard(s,d):
    proof=s['relation_report']['library_lock_provenance']
    locks.validate(s['source'],proof,base)
    app=proof['app'];coord=app['id']+'@'+app['version']
    need(not s['source']['role_scope']and not s['source']['types'],'E_SCOPE','ordinary role-free locked clone only')
    need(isinstance(d,dict)and isinstance(d.get('source_definition_id'),str)and isinstance(d.get('package'),str)and isinstance(d.get('version'),str),'E_EDIT','explicit original and destination definition identities')
    need(d['source_definition_id'].split('::',1)[0]==coord and d['package']+'@'+d['version']==coord,'E_LIBRARY_LOCK','only the owned application can clone a private definition; locked dependencies cannot be copied or edited')
    need(isinstance(d.get('selected_calls'),list),'E_EDIT','explicit owned selected caller list')
    r=s['relation_report']['identity_registry']
    for a in d['selected_calls']:
        need(isinstance(a,dict)and isinstance(a.get('node_id'),str),'E_EDIT','exact selected stable call identity')
        z=base.tn.resolve(r,a['node_id'])
        need(z['definition_id'].split('::',1)[0]==coord,'E_LIBRARY_LOCK','locked dependency caller cannot be retargeted')
    return proof

def history(s):
    h=clone.history(s);m=v.metadata(s);p=prev.history(s);proof=s['relation_report']['library_lock_provenance'];a=proof['app'];coord=a['id']+'@'+a['version']
    need(set(h['clones'])==set(m['created']) and not m['retired'] and not p['retired'],'E_STORE','locked clone metadata records only actually created clones; no unsupported definition retirement')
    for f,z in h['clones'].items():
        need(f.split('::',1)[0]==z['source_definition_id'].split('::',1)[0]==coord and all(x['owner'].split('::',1)[0]==coord for x in z['retargeted_calls']),'E_STORE','exact app-owned clone provenance')
    return h

def query(s,req):
    rel=req.get('relation');history(s)
    if rel=='standard-definition-clone-draft':
        app_guard(s,req.get('design'));return clone.query(s,req)
    if rel=='standard-definition-clone-history':return clone.query(s,req)
    # Do not expose unrelated definition creation/retirement operations based
    # only on the shared clone planner's internal metadata.
    out=locked.query(s,req)
    if rel=='standard-project':out['definition_clone_count']=len(history(s)['clones'])
    n=req.get('max_bytes',65536);need(type(n)is int and len(canon(out))+1<=n,'E_BUDGET','bounded exact locked clone query');return out

class Engine(locked.Engine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);p=Path(__file__).resolve();q=Path(clone.__file__).resolve()
        need(file_sha(q)==CLONE_SHA,'E_ENGINE','exact original V116 clone authoring component required')
        self.components.update(locked_definition_clone_editor=p,definition_clone_editor=q)
        self.pins.update(locked_definition_clone_editor=file_sha(p),definition_clone_editor=CLONE_SHA)
        # These exact original helpers contribute lifecycle validation and
        # stable allocation to the reused V116 clone planner. Pin them too.
        components={'definition_lifecycle_editor':(v,'36953f3c615b35971af3a9a5e9c60b2ee1561d8710e8f51fcb21d033b46d5a88'),'existing_definition_migration_editor':(prev,'26be3628ef4d4e17d7311b7969b20c13dd8e6d4bb8b445e182cfeb4dbd9a5dcc'),'stable_statement_editor':(v.st,'91582ac7dba4257077942bce860122c33b7c15f4b56914a10ce7a1406d4778ba')}
        for k,(mod,h) in components.items():
            z=Path(mod.__file__).resolve();need(file_sha(z)==h,'E_ENGINE','exact original clone lifecycle helper differs');self.components[k]=z;self.pins[k]=h
        self.verify_pins()
class Profile(locked.LockedDirectProfile):
    def __init__(self,policy,core=base.bn.CORE,core_sha=base.bn.CORE_SHA):
        self.policy=policy;self.engine=Engine(policy,core,core_sha);self.initial_lock_provenance=None
    def initialize(self,s):
        need(not s['role_scope']and not s['types'],'E_SCOPE','fresh ordinary role-free fixed-lock clone authoring only')
        g,r=super().initialize(s)
        return g,{**r,'definition_lifecycle':{'schema':v.REG,'created':{},'retired':{},'display':{}},'original_definition_retirements':{'schema':prev.AUDIT,'retired':{}},'definition_clone_history':{'schema':clone.AUDIT,'clones':{}}}
    def verify_snapshot(self,s):
        super().verify_snapshot(s);history(s)
    def plan(self,s,req):
        h=history(s)
        if req.get('op')!=OP:
            b,p,r=super().plan(s,req)
            r={**r,'definition_clone_history':copy.deepcopy(h),'definition_lifecycle':copy.deepcopy(v.metadata(s)),'original_definition_retirements':copy.deepcopy(prev.history(s))}
            r.pop('preview_token');r['preview_token']=sha(r);return b,p,r
        proof=app_guard(s,req.get('design'));b,r,m,h,c=clone.apply(s,req)
        # Original fixed-lock authority must validate the complete candidate; no
        # dependency versions, direct objects, ordinals, root or grants changed.
        locks.validate(b,proof,base)
        p=self.engine.prepare(b,s['revision']+1);tr=self.engine.call(self.engine.lower(b),s['revision']+1,'translate')
        need(tr['checked_ir_sha256']==p['check']['checked_ir_sha256']==sha(tr['ir']),'E_PIN','actual independently checked locked clone transport')
        actual={z['id']for z in tr['ir']['functions']};need({c['source_definition_id'],c['new_definition_id']}<=actual,'E_PENDING','original and independent clone must both actually remain linked')
        report={'schema':'bind-flat-preview-v1','editor_profile':base.PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':c,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,'definition_lifecycle':m,'original_definition_retirements':copy.deepcopy(prev.history(s)),'definition_clone_history':h,'library_lock_provenance':copy.deepcopy(proof)}
        report['preview_token']=sha(report);return b,p,report
