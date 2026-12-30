"""Exact versioned callable parameter add/retype/neutral-delete lifecycle.
Same canonical source, stable identities, old policy and runtime scope.
"""
from pathlib import Path
import copy
import standard_closed_lifecycle_runtime as prior
import standard_direct_lifecycle_wire as base
import callable_port_lifecycle_v60 as life
from flat_profile import need,sha,file_sha,pin
PROFILE='standard-0.1-workbench-direct-callable-result-port-lifecycle'
def history(s,rev):
 for i,(f,z) in base.ci.declared(s,encoded=True).items():
  need(all(v['retired_revision']<=rev for v in base.ci.retired(z).values()),'E_STORE','callable retirement history cannot be imported into earlier revision')
 need(all(v['retired_revision']<=rev for v in s['retired_ports'].values()),'E_STORE','static retirement history cannot be imported into earlier revision')
class Engine(prior.Engine):
 def __init__(self,policy,*a,**kw):
  super().__init__(policy,*a,**kw)
  for k,p in [('callable_port_lifecycle',Path(life.__file__).resolve()),('callable_port_lifecycle_project',Path(__file__).resolve())]:self.components[k]=p;self.pins[k]=file_sha(p)
  self.verify_pins()
 def prepare(self,s,rev):history(s,rev);return super().prepare(s,rev)
class Profile(prior.Profile):
 def __init__(self,policy,core=base.bn.CORE,core_sha=base.bn.CORE_SHA):self.policy=policy;self.engine=Engine(policy,core,core_sha)
 def initialize(self,s):
  g,r=super().initialize(s);return g,{**r,'editor_profile':PROFILE}
 def verify_snapshot(self,s):
  need(s['relation_report']['editor_profile']==PROFILE,'E_STORE','exact callable port lifecycle authority')
  super().verify_snapshot({**s,'relation_report':{**s['relation_report'],'editor_profile':prior.PROFILE}});history(s['source'],s['revision'])
 def plan(self,s,req):
  op=req.get('op')
  if op not in ('standard_callable_signature_add_v1','standard_callable_port_retype_v1','standard_callable_port_delete_v1'):
   b,p,r=super().plan(s,req);r={**r,'editor_profile':PROFILE};r.pop('preview_token');r['preview_token']=sha(r);return b,p,r
  if op=='standard_callable_signature_add_v1':b,r,change=life.apply(s,req)
  else:
   need(isinstance(req.get('design'),dict)and req['design'].get('operation')==('retype'if op=='standard_callable_port_retype_v1'else'delete'),'E_EDIT','explicit matching port lifecycle operation');b,r,change=life.change_apply(s,req)
  p=self.engine.prepare(b,s['revision']+1)
  report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':change,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r}
  report['preview_token']=sha(report);return b,p,report
def query(s,req):
 rel=req.get('relation')
 if rel in ('standard-callable-signature-draft','standard-callable-port-change-draft'):
  base.bn.exact(req,('relation','design'),('max_bytes',));d=life.draft(s,req['design'])if rel=='standard-callable-signature-draft'else life.change_draft(s,req['design'])
  out={'ok':True,'program':pin(s),'draft':d,'draft_sha256':sha(d)};need(len(base.canon(out))+1<=req.get('max_bytes',65536),'E_BUDGET','bounded exact callable lifecycle draft');return out
 return prior.query(s,req)
run_approved=prior.run_approved
