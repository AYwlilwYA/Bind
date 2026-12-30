"""Exact shared Project adapter for explicitly approved closed local callable VM.
No new source schema, syntax, primitive, state or native capability.
"""
from pathlib import Path
import copy
import standard_direct_lifecycle_wire as base
import closed_lifecycle_execution as closed
from flat_profile import need,sha,file_sha
PROFILE='standard-0.1-workbench-direct-callable-result-lifecycle-runtime'
class Engine(base.Engine):
 def __init__(self,policy,*a,**kw):
  need(type(policy)is closed.Policy,'E_POLICY','explicit independently approved closed callable policy required')
  super().__init__(policy,*a,**kw)
  import closed_callable_execution as v57
  for k,p in [('closed_callable_runtime',Path(v57.__file__).resolve()),('closed_callable_policy',Path(closed.__file__).resolve()),('closed_callable_project',Path(__file__).resolve())]:self.components[k]=p;self.pins[k]=file_sha(p)
  self.verify_pins()
 def prepare(self,s,rev):return closed.prepare(self,s,rev)
 def verify(self,s,p):return closed.verify(self,s,p)
class Profile(base.DirectProfile):
 def __init__(self,policy,core=base.bn.CORE,core_sha=base.bn.CORE_SHA):self.policy=policy;self.engine=Engine(policy,core,core_sha)
 def initialize(self,s):
  g,r=super().initialize(s);return g,{**r,'editor_profile':PROFILE}
 def verify_snapshot(self,s):
  need(s['relation_report']['editor_profile']==PROFILE,'E_STORE','exact closed callable adapter')
  # Existing snapshot structure/source/NodeID/PortID/old actual transport
  # verification is reused; only dispatch metadata is projected, never written.
  super().verify_snapshot({**s,'relation_report':{**s['relation_report'],'editor_profile':base.PROFILE}})
  closed.verify_stored(self.engine,s)
 def plan(self,s,req):
  b,p,r=super().plan(s,req);r={**r,'editor_profile':PROFILE};r.pop('preview_token');r['preview_token']=sha(r);return b,p,r
def query(s,req):
 if req.get('relation')=='standard-closed-callable':
  base.bn.exact(req,('relation',),('max_bytes',));out={'ok':True,'program':base.pin(s),'proof':s['gate']['closed_callable_proof'],'scope_sha256':s['gate']['closed_callable_scope_sha256'],'actual_ir_sha256':s['gate']['checked']['checked_ir_sha256'],'execution':'explicit bounded interpreted VM only'}
  need(len(base.canon(out))+1<=req.get('max_bytes',65536),'E_BUDGET','bounded proof projection');return out
 return base.query(s,req)
def run_approved(engine,s,rev,args,entry,budget):
 need(type(budget)is int and budget==engine.policy.execution['max_steps'],'E_POLICY','exact approved closed callable instruction budget required')
 cases=[c for c in engine.policy.doc['cases']if c['entry']==entry and base.canon(c['args'])==base.canon(args)]
 need(len(cases)==1,'E_POLICY','exact independently approved closed callable root/input case required')
 p=engine.prepare(s,rev);return closed.observe(engine,s,p,cases[0])
