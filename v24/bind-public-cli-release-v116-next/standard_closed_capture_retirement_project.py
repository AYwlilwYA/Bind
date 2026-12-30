"""Isolated exact ordinary closed-capture retirement authoring implementation."""
import copy
from pathlib import Path
import standard_closed_capture_signature_project as previous
import standard_direct_large as direct
import closed_capture_retirement as retirement
from flat_profile import FlatProfile,need,sha,file_sha,pin

OLD='346292b3d90a10238ea70562dcdaad0eab908eaa05101269034d349147f07b94'
PLANNER='11255316079629c04571c5f8d849cd1814301c600cab4bf6d50784ac24c2d63a'
NATIVE='3c29a2a8a574002e7071863093e45e8f93c0ff1775d8773e466fa3d38a6de737'
HISTORY='closed_capture_retirements'
SCHEMA='bind-closed-capture-retirement-history-v1'
class Engine(previous.Engine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        need(self.pins['closed_capture_signature_editor']==OLD,'E_ENGINE','exact original closed capture signature editor')
        files={'closed_capture_retirement_editor':Path(__file__).resolve(),'closed_capture_retirement_planner':Path(retirement.__file__).resolve(),'closed_capture_retirement_native_adapter':Path(__file__).with_name('closed_capture_retirement_native.py')}
        need(file_sha(files['closed_capture_retirement_planner'])==PLANNER and file_sha(files['closed_capture_retirement_native_adapter'])==NATIVE,'E_ENGINE','exact retirement planner/native boundary')
        self.components.update(files);self.pins.update({k:file_sha(v)for k,v in files.items()});self.verify_pins()

def history(s):
    h=s['relation_report'].get(HISTORY);direct.bn.exact(h,('schema','items'));need(h['schema']==SCHEMA and type(h['items'])is dict,'E_STORE','exact append-only retirement history')
    rr=s['relation_report']['identity_registry'];ret=s['source']['retired_ports'];need(set(h['items'])==set(ret),'E_STORE','every actual retirement independently recorded')
    for i,z in h['items'].items():
        direct.bn.exact(z,('operation','definition_id','port_id','retired_revision','old_definition_sha256','old_display_name','old_abi_name','old_type','old_display_index','sites','closure_sites','body_replacements','retired_node_ids','shifted_node_ids','surviving_eval_order_preserved','inverse_source_exact'))
        need(z['operation']=='retire_private_closed_capture_port' and i==z['port_id'] and ret[i]=={'definition_id':z['definition_id'],'name':z['old_abi_name'],'type':z['old_type'],'retired_revision':z['retired_revision']} and type(z['retired_revision'])is int and 2<=z['retired_revision']<=s['revision'] and z['surviving_eval_order_preserved']is True and z['inverse_source_exact']is True and set(z['retired_node_ids'])<=set(rr['retired']),'E_STORE','retired stable port and actual operand history exact')
    return h
class Profile(previous.Profile):
    def __init__(self,policy,core=direct.bn.CORE,core_sha=direct.bn.CORE_SHA):
        self.policy=policy;self.engine=Engine(policy,core,core_sha);self.initial_lock_provenance=None
    def initialize(self,s):
        need(s['retired_ports']=={},'E_STORE','fresh synthetic formation has no transferred retirement history')
        g,r=super().initialize(s);return g,{**r,HISTORY:{'schema':SCHEMA,'items':{}}}
    def verify_snapshot(self,s):
        super().verify_snapshot(s);history(s)
    def plan(self,s,req):
        h=copy.deepcopy(history(s))
        if req.get('op')!=retirement.OP:
            b,p,report=super().plan(s,req)
            report=dict(report);report.pop('preview_token',None);report[HISTORY]=h;report['preview_token']=sha(report)
            return b,p,report
        old=self.engine.prepare(s['source'],s['revision']);b,r,d,audit=retirement.edit(s,req)
        prepared=self.engine.prepare(b,s['revision']+1)
        need(retirement.verify_actual(s,b,r,d,audit,prepared,old),'E_PIN','fresh independently checked retirement proof')
        pid=audit['port_id'];need(pid not in h['items'],'E_ID_RETIRED','append-only port retirement');h['items'][pid]=copy.deepcopy(audit)
        report={'schema':'bind-flat-preview-v1','editor_profile':direct.PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':audit,'approval_impact':prepared['impact'],'checked_receipt_sha256':sha(prepared['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,'library_lock_provenance':copy.deepcopy(s['relation_report']['library_lock_provenance']),HISTORY:h,'closed_capture_retirement_candidate_proof_sha256':sha(prepared['proof'])}
        report['preview_token']=sha(report);return b,prepared,report
    def validate(self,old,b,prepared,report):
        if report.get('request',{}).get('op')!=retirement.OP:
            need(report[HISTORY]==history(old),'E_PIN','prior retirement history preserved')
            return super().validate(old,b,prepared,report)
        need(report.get('closed_capture_retirement_candidate_proof_sha256')==sha(prepared['proof']),'E_PIN','exact candidate retirement proof')
        old_prepared=self.engine.prepare(old['source'],old['revision'])
        d=retirement.draft(old,report['request']['design'])
        need(sha(d)==report['request']['draft_sha256'] and retirement.verify_actual(old,b,report['identity_registry'],d,report['change'],prepared,old_prepared),'E_PIN','same actual draft and fresh closed proof')
        h=copy.deepcopy(history(old));h['items'][report['change']['port_id']]=copy.deepcopy(report['change']);need(h==report[HISTORY],'E_PIN','append-only retirement proof')
        return FlatProfile.validate(self,old,b,prepared,report)
def query(s,req):
    rel=req.get('relation')
    if rel=='standard-signature-delete-draft':
        direct.bn.exact(req,('relation','design'),('max_bytes',));d=retirement.draft(s,req['design']);out={'ok':True,'program':pin(s),'standard':'bind-0.1-candidate','draft':d,'draft_sha256':sha(d)}
    elif rel=='standard-closed-capture-retirements':
        direct.bn.exact(req,('relation',),('max_bytes',));out={'ok':True,'program':pin(s),'history':copy.deepcopy(history(s))}
    else:return previous.query(s,req)
    bound=req.get('max_bytes',65536);need(type(bound)is int and 512<=bound<=65536 and len(direct.canon(out))+1<=bound,'E_BUDGET','bounded retirement draft/history')
    return out
