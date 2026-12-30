"""Versioned *editor* profile on the existing FlatProfile/Project CAS.
Old flat snapshots never silently migrate: new engine pins differ. The real
compiler, verifier, original approved rules, source format, CAS and history
remain the original ones. No duplicate data store.
"""
from pathlib import Path
import copy
from flat_profile import FlatProfile, CORE,CORE_SHA,pin,sha,file_sha,need,Error
import semantic_edit
PROFILE_ID='semantic-edit-v1'
class SemanticFlatProfile(FlatProfile):
    def __init__(self,policy,core=CORE,core_sha=CORE_SHA):
        super().__init__(policy,core,core_sha)
        extra={'semantic_edit_profile':Path(__file__).resolve(),'semantic_edit_planner':Path(semantic_edit.__file__).resolve()}
        self.engine.components.update(extra);self.engine.pins.update({k:file_sha(v)for k,v in extra.items()});self.engine.verify_pins()
    def initialize(self,source):
        gate,report=super().initialize(source)
        return gate,{**report,'editor_profile':PROFILE_ID,'identity_registry':semantic_edit.ensure_registry(source,None)}
    def verify_snapshot(self,s):
        super().verify_snapshot(s);r=s['relation_report'];need(r.get('editor_profile')==PROFILE_ID,'E_STORE','semantic edit profile identity differs');semantic_edit.ensure_registry(s['source'],r['identity_registry'])
    def plan(self,old,req):
        b,change=semantic_edit.apply(old['source'],req,old['relation_report']['identity_registry'])
        for case in self.policy.doc['cases']:
            f=b['defs'].get(case['entry'])
            if f is None or set(f.get('params',{}))!=set(case['args']):
                e=Error('E_RECONFIRM','independently approved case entry/interface changed; no generated replacement inputs');e.evidence={'case_id':case['id'],'entry':case['entry'],'approved_ports':sorted(case['args']),'candidate_ports':sorted(f['params'])if f else None,'publication':'not_published'};raise e
        prepared=self.engine.prepare(b,old['revision']+1);p=prepared['projection'];status='needs_reapproval' if prepared['impact']['pending_approval']else 'checked_candidate_execution_pending';changed=set(change['changed_definitions'])
        # Same actual FlatEngine and original approval/candidate gate; this
        # receipt only describes the broader source edit scope and tombstones.
        report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE_ID,'program':pin(old),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':old['revision']+1,
            'change':change,'approval_impact':prepared['impact'],'checked_receipt_sha256':sha(prepared['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':status,
            'affected_constraints':[{'constraint_id':k,'predicate_dependencies':r['predicate_dependencies'],'target_dependencies':r['observed_implementation_dependencies']}for k,r in sorted(p['rows'].items())if changed&{d['def_id']for d in r['predicate_dependencies']+r['observed_implementation_dependencies']}],
            'runtime_cases':'not_run_in_preview','identity_registry':change['identity_registry']}
        report['preview_token']=None if prepared['impact']['pending_approval']else sha(report)
        return b,prepared,report
