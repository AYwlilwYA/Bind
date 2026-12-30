"""Exact isolated ordinary closed-capture signature authoring implementation."""
import copy
from pathlib import Path
import standard_local_closed_editor as editor
import standard_direct_large as direct
import standard_locked_project as locked
import closed_capture_signature as plan
from flat_profile import FlatProfile,need,sha,file_sha,pin

OLD_EDITOR='538dce828506d65d040d5f5f193f4150d91f30556da888f76ef441d00ded8aa1'
PLANNER='cbd3e7d9ecf2499f73cd48405e3a9e29cffe758af98fcc95ca95e3704dea891d'
NATIVE='55d5f3cf50831ddc2befcb0a902d834f7b23dff292e2273b68c57ce83ed502ff'
class Engine(editor.Engine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        need(self.pins['local_closed_data_editor']==OLD_EDITOR,'E_ENGINE','exact original scalar closed editor')
        files={'closed_capture_signature_editor':Path(__file__).resolve(),'closed_capture_signature_planner':Path(plan.__file__).resolve(),'closed_capture_signature_native_adapter':Path(__file__).with_name('closed_capture_signature_native.py')}
        need(file_sha(files['closed_capture_signature_planner'])==PLANNER and file_sha(files['closed_capture_signature_native_adapter'])==NATIVE,'E_ENGINE','exact closed signature planner/native boundary')
        self.components.update(files);self.pins.update({k:file_sha(v)for k,v in files.items()});self.verify_pins()
class Profile(editor.Profile):
    def __init__(self,policy,core=direct.bn.CORE,core_sha=direct.bn.CORE_SHA):
        self.policy=policy;self.engine=Engine(policy,core,core_sha);self.initial_lock_provenance=None
    def plan(self,s,req):
        if req.get('op')!=plan.OP:return super().plan(s,req)
        old=self.engine.prepare(s['source'],s['revision'])
        b,r,d,ch=plan.candidate(s,req)
        prepared=self.engine.prepare(b,s['revision']+1)
        need(plan.verify_actual(s,b,d,ch,prepared,old),'E_PIN','fresh independent closed signature proof')
        report={'schema':'bind-flat-preview-v1','editor_profile':direct.PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':ch,'approval_impact':prepared['impact'],'checked_receipt_sha256':sha(prepared['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,'library_lock_provenance':copy.deepcopy(s['relation_report']['library_lock_provenance']),'closed_capture_signature_candidate_proof_sha256':sha(prepared['proof'])}
        report['preview_token']=sha(report)
        return b,prepared,report
    def validate(self,old,b,prepared,report):
        if report.get('request',{}).get('op')!=plan.OP:return super().validate(old,b,prepared,report)
        need(report.get('closed_capture_signature_candidate_proof_sha256')==sha(prepared['proof']),'E_PIN','exact candidate closed signature proof')
        # Fresh actual proof at original publish boundary, not a user supplied proof.
        old_prepared=self.engine.prepare(old['source'],old['revision'])
        d=plan.draft(old,report['request']['design'])
        need(sha(d)==report['request']['draft_sha256'] and plan.verify_actual(old,b,d,report['change'],prepared,old_prepared),'E_PIN','same actual draft and independent closed proof')
        return FlatProfile.validate(self,old,b,prepared,report)
def query(s,req):
    if req.get('relation')!='standard-signature-draft':return editor.query(s,req)
    direct.bn.exact(req,('relation','design'),('max_bytes',));d=plan.draft(s,req['design'])
    out={'ok':True,'program':pin(s),'standard':'bind-0.1-candidate','draft':d,'draft_sha256':sha(d)}
    bound=req.get('max_bytes',65536);need(type(bound)is int and 512<=bound<=65536 and len(direct.canon(out))+1<=bound,'E_BUDGET','bounded signature draft')
    return out
