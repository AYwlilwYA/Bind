"""Same ordinary locked Bind 0.1 Project, additional atomic leaf authoring.
Exact separate engine component; never a silent upgrade to an accepted Store.
"""
import copy
from pathlib import Path
from flat_profile import sha,pin,need,file_sha
import standard_locked_project as locked
import standard_direct_large as direct
import atomic_leaf_batch as batch
OLD='bfb2f9a0907f3fa77e043e1e068c33dfefd40c3952e6e456a039df54d394c14d'
PLANNER='afc6eca381dfbec08112c355009926f83d9c78458b3382029f9f47bfb1ad33fe'
FIELD='atomic_leaf_batch_sha256'
class Engine(locked.Engine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        modules={'atomic_leaf_batch_editor':Path(__file__).resolve(),'atomic_leaf_batch_planner':Path(batch.__file__).resolve()}
        need(self.pins['locked_direct_project']==OLD and file_sha(modules['atomic_leaf_batch_planner'])==PLANNER,'E_ENGINE','exact ordinary locked engine and atomic leaf planner')
        self.components.update(modules);self.pins.update({k:file_sha(p)for k,p in modules.items()});self.verify_pins()
class Profile(locked.LockedDirectProfile):
    def __init__(self,policy,core=direct.bn.CORE,core_sha=direct.bn.CORE_SHA):
        self.policy=policy;self.engine=Engine(policy,core,core_sha);self.initial_lock_provenance=None
    def initialize(self,s):
        need(s['types']=={} and s['role_scope']==[] and getattr(self.policy,'execution',None)is None,'E_SCOPE','exact pure ordinary role-free locked source only')
        return super().initialize(s)
    def plan(self,s,req):
        if req.get('op')!=batch.OP:return super().plan(s,req)
        self.verify_snapshot(s)
        b,r,changes=batch.candidate(s,req)
        p=self.engine.prepare(b,s['revision']+1)
        report={'schema':'bind-flat-preview-v1','editor_profile':direct.PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':{'operation':'replace_explicit_leaf_batch','selected_leaves':changes,'all_node_ids_preserved':True,'inverse_source_exact':True},'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,'library_lock_provenance':copy.deepcopy(s['relation_report']['library_lock_provenance'])}
        report['preview_token']=sha(report);return b,p,report
