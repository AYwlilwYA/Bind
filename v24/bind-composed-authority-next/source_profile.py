"""One composable existing Project authority: optional aliases, roles, ordinary data/defs, guards, stable semantic edits.
No new DB, checker, runtime, automatic approval or duplicate writable derived graph.
"""
from __future__ import annotations
import copy,json,sys,os
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parent
sys.path.insert(0,str(ROOT/'bind-object-model-unify'))
# Explicit independent candidate component; existing constraint_approval import
# consumes this exact module. No mutation of the old published component.
sys.path.insert(0,str(ROOT/'bind-role-authority-next'))
import constraint_view
assert Path(constraint_view.__file__).resolve()==ROOT/'bind-role-authority-next/constraint_view.py'
sys.path.insert(0,str(ROOT/'bind-flat-authority-next/src'))
from flat_profile import FlatPolicy,FlatEngine,Project,pin,approval,Error,need,canon,sha,file_sha,new_project as old_new_project
sys.path.insert(0,str(H))
import source_projection as roles
import semantic_edit
assert Path(semantic_edit.__file__).resolve()==H/'semantic_edit.py'
CORE=ROOT/'bind-canonical-identity-next/build/bind-core'
CORE_SHA='5bf436a30dba7030f49116061d775e0e3edec4dd0260f3be8a4f5743ffd81a48'
PROFILE='bind-workspace-composed-revision-v1'
POLICY='bind-approved-composed-workspace-v1'
def source_profile(s):
 need(type(s)is dict and type(s.get('schema'))is int and s['schema']==1 and
      set(s)<= {'schema','entry','defs','constraints','type_defs'} and {'schema','entry','defs'}<=set(s),
      'E_PENDING','composed schema1 ordinary source; optional type_defs and constraints; no unmerged layout/import/state/foreign authority')
 need(type(s['defs'])is dict and s['entry'] in s['defs'] and type(s.get('constraints',{}))is dict,
      'E_SCHEMA','source requires exact defs and optional ordinary constraints')
 need(all(type(c)is dict and c.get('boundary') in ('enter','return') for c in s.get('constraints',{}).values()),
      'E_PENDING','role profile admits pure ordinary activation constraints only')
def type_refs(t):
 # Only actual type positions, never a record field's name (e.g. "alias").
 if not isinstance(t,dict):return set()
 if set(t)=={'alias'}:return {t['alias']}
 if len(t)!=1:return set() # fixed-width scalar has no alias children
 k,v=next(iter(t.items()))
 if k in ('role','list','cell'):return type_refs(v)
 if k in ('record','sum'):return set().union(*(type_refs(x) for x in v.values()))
 if k=='closure':return type_refs(v['returns'])|set().union(*(type_refs(x) for x in v['params'].values()))
 return set()
def project(source):
 source_profile(source)
 try:p,r=roles.project(source)
 except roles.Error as e:raise Error(e.code,f'{e.path}: {e}') from e
 # Source type_def declarations were all bounded/validated by the same actual
 # projection above. Follow only stable explicit type alias edges; no inference.
 ds=source.get('type_defs',{});manifest={}
 for rid,witness in sorted(r['role_witnesses'].items()):
  seen=set();todo=[rid]
  while todo:
   t=todo.pop()
   if t in seen:continue
   need(t in ds,'E_PIN','validated role type closure missing declaration')
   seen.add(t);todo.extend(type_refs(ds[t])-seen)
  manifest[rid]={'role_id':rid,'declaration_sha256':sha(ds[rid]),'witness_sha256':sha(witness),
      'type_dependencies':[{'type_id':k,'declaration_sha256':sha(ds[k])} for k in sorted(seen)]}
 return p,r,manifest
class ComposedPolicy:
 def __init__(self,doc,expected_sha):
  self.doc=copy.deepcopy(doc);self.hash=sha(doc)
  need(self.hash==expected_sha,'E_POLICY','external independently approved role policy digest differs')
  need(type(doc)is dict and set(doc)=={'schema','revision','provenance','role_registry','ordinary'} and doc['schema']==POLICY and type(doc['revision'])is int and doc['revision']>0,'E_POLICY','invalid role policy')
  need(isinstance(doc['provenance'],str) and bool(doc['provenance']),'E_POLICY','independent role provenance required')
  table=doc['role_registry'];need(type(table)is dict,'E_POLICY','explicit approved role registry (possibly empty) required')
  for k,v in table.items():
   need(type(v)is dict and set(v)=={'role_id','declaration_sha256','witness_sha256','type_dependencies'} and k==v['role_id'],'E_POLICY','invalid stable role pin')
   need(all(isinstance(v[f],str) and len(v[f])==64 for f in ('declaration_sha256','witness_sha256')),'E_POLICY','invalid role pin digest')
   need(isinstance(v['type_dependencies'],list) and v['type_dependencies'],'E_POLICY','role dependency closure must be pinned')
  self.ordinary=FlatPolicy(doc['ordinary'],sha(doc['ordinary']))
 def verify(self):
  need(sha(self.doc)==self.hash,'E_POLICY','independent policy changed')
  self.ordinary.verify()
  need(sha(self.doc['ordinary'])==self.ordinary.hash,'E_POLICY','nested ordinary approved pin differs')
 def impact(self,manifest):
  self.verify();old=self.doc['role_registry'];rows=[]
  for k in sorted(set(old)|set(manifest)):
   a,b=old.get(k),manifest.get(k)
   if a is None:reasons=['new_role_requires_independent_registration']
   elif b is None:reasons=['approved_role_missing']
   else:reasons=[f for f in ('declaration_sha256','witness_sha256','type_dependencies') if a[f]!=b[f]]
   rows.append({'role_id':k,'status':'needs_reapproval' if reasons else 'unchanged_role','reasons':reasons,
        'approved_role_sha256':None if a is None else sha(a),'candidate_role_sha256':None if b is None else sha(b)})
  return {'schema':'bind-role-approval-impact-v1','approved_policy_sha256':self.hash,'rows':rows,
    'pending_approval':any(r['status']=='needs_reapproval' for r in rows),
    'scope':'exact registry identity/declaration/alias closure; does not prove business intent'}
def require_role_approved(impact):
 if impact['pending_approval']:
  e=Error('E_RECONFIRM','independent role declaration or alias dependency changed');e.evidence=impact;raise e
class ComposedEngine:
 def __init__(self,policy,core=CORE,core_sha=CORE_SHA):
  self.policy=policy;self.inner=FlatEngine(policy.ordinary,core,core_sha)
  self.core=self.inner.core;self.core_sha=self.inner.core_sha
  self.components={'composed_profile_adapter':Path(__file__).resolve(),'source_projection':Path(roles.__file__).resolve(),
    'semantic_edit_planner':Path(semantic_edit.__file__).resolve(),
    'object_view_projection':ROOT/'bind-object-model-unify/experiments/object_view.py'}
  self.pins={**self.inner.pins,**{k:file_sha(v) for k,v in self.components.items()}}
  self.verify_pins()
 def verify_pins(self):
  self.policy.verify();self.inner.verify_pins()
  need(all(file_sha(p)==self.pins[k]for k,p in self.components.items()),'E_ENGINE','role projection component changed; explicit migration required')
 def prepare(self,source,revision):
  self.verify_pins();derived,projection,manifest=project(source)
  need(not source.get('constraints') or self.policy.ordinary.doc['ordinary_rule_pins'] is not None,'E_RECONFIRM','ordinary constraint requires independent approved rule manifest')
  role_impact=self.policy.impact(manifest)
  inner=self.inner.prepare(derived,revision)
  self.verify_pins()
  return {'source_sha256':sha(source),'revision':revision,'projection':projection,'role_manifest':manifest,
      'role_impact':role_impact,'ordinary':inner}
 def verify(self,source,prepared):
  self.verify_pins();derived,projection,manifest=project(source)
  need(prepared['source_sha256']==sha(source) and prepared['projection']==projection and prepared['role_manifest']==manifest,'E_PIN','candidate source/projection/role manifest changed')
  impact=self.policy.impact(manifest);need(impact==prepared['role_impact'],'E_PIN','role approval comparison changed')
  require_role_approved(impact)
  inner=self.inner.verify(derived,prepared['ordinary']) # actual ordinary constraints + independently selected cases
  need(inner['program_sha']==projection['projected_source_sha256'],'E_PIN','actual activation evidence not bound to projection')
  self.verify_pins()
  return {'schema':'bind-composed-gate-v1','status':'tested','program_sha':sha(source),'spec_sha':self.policy.hash,
      'pins':self.pins,'projection':projection,'role_manifest':manifest,'role_impact':impact,
      'actual_derived_gate':inner,'scope':'authority source and exact derived checked execution, no second writable source'}
 def call(self,source,revision,command,*,entry=None,args=None,require_ok=True):
  self.verify_pins();derived,projection,manifest=project(source);require_role_approved(self.policy.impact(manifest))
  # Runtime receipt keeps its **derived** source_sha256, never altered to
  # pretend it checked raw alias source. Separate source/projection envelope.
  x=self.inner.call(derived,revision,command,entry=entry,args=args,require_ok=require_ok)
  return {'source_sha256':sha(source),'projection':projection,'actual_core':x}
def edit(source,req):
 need(type(req)is dict,'E_EDIT','explicit exact role-source edit required')
 op=req.get('op')
 b=copy.deepcopy(source)
 if op in ('replace_type_def','add_type_def'):
  expected={'op','type_id','value'}|({'old_type_sha256'} if op=='replace_type_def' else set())
  need(set(req)==expected and isinstance(req['type_id'],str),'E_EDIT','exact type declaration edit required')
  k=req['type_id'];table=b.setdefault('type_defs',{})
  if op=='replace_type_def':need(k in table and sha(table[k])==req['old_type_sha256'],'E_STALE','type definition fingerprint differs')
  else:need(k not in table,'E_EDIT','stable TypeID already defined; cannot duplicate or overwrite')
  table[k]=copy.deepcopy(req['value'])
  return b,{'type_id':k,'operation':op,'old_type_sha256':req.get('old_type_sha256'),'new_type_sha256':sha(req['value'])}
 need(op=='replace_expr' and set(req)=={'op','definition_id','relative_path','old_node_sha','value'},'E_EDIT','unsupported role-source edit')
 k=req['definition_id'];route=req['relative_path']
 need(isinstance(k,str) and k in b['defs'] and type(route)is list and 0<len(route)<=128,'E_EDIT','invalid stable DefID/relative route')
 # Follow exactly the existing semantic route vocabulary plus the already
 # implemented Sum/Variant/Match overlay from role_projector.
 x=b['defs'][k];kind='definition';parent=None;last=None
 for a in route:
  if kind in ('block','expr_list','edges'):
   need(type(x)is list and type(a)is int and 0<=a<len(x),'E_EDIT','invalid ordered semantic route')
   nxt={'block':'stmt','expr_list':'expr','edges':'edge'}[kind]
  elif kind in ('expr_map','case_map'):
   need(type(x)is dict and isinstance(a,str) and a in x,'E_EDIT','invalid semantic map route')
   nxt='expr' if kind=='expr_map' else 'case'
  else:
   need(kind in ('definition','expr','stmt','edge','case')and type(x)is dict and isinstance(a,str) and a in x,'E_EDIT','not an expression route')
   if kind in ('expr','stmt'):
    table=roles.EX if kind=='expr'else roles.ST;rule=table.get(x.get('op'),{})
   else:rule=roles.RU[kind]
   need(a in rule,'E_EDIT','route into literal or nonsemantic metadata blocked')
   nxt=rule[a]
  parent=x;last=a;x=x[a];kind=nxt
 need(kind=='expr' and type(x)is dict and sha(x)==req['old_node_sha'],'E_STALE','exact expression fingerprint/position differs')
 need(type(req['value'])is dict and isinstance(req['value'].get('op'),str),'E_EDIT','ordinary expression required')
 parent[last]=copy.deepcopy(req['value'])
 return b,{'definition_id':k,'relative_path':route,'old_node_sha':req['old_node_sha'],'new_node_sha':sha(req['value'])}
def semantic_nodes(node,path=(),kind='definition'):
 if kind in ('block','expr_list','edges'):
  need(type(node)is list,'E_SCHEMA','ordered source positions required')
  t={'block':'stmt','expr_list':'expr','edges':'edge'}[kind]
  for i,v in enumerate(node):yield from semantic_nodes(v,path+(i,),t)
  return
 if kind in ('expr_map','type_map','case_map'):
  need(type(node)is dict,'E_SCHEMA','semantic map required')
  t={'expr_map':'expr','type_map':'type','case_map':'case'}[kind]
  for k,v in sorted(node.items()):yield from semantic_nodes(v,path+(k,),t)
  return
 if type(node)is not dict:
  need(kind=='type' and type(node)is str,'E_SCHEMA','semantic descriptor required');return
 yield path,kind,node
 if kind in ('expr','stmt'):
  table=roles.EX if kind=='expr'else roles.ST;op=node.get('op')
  need(op in table,'E_SCOPE','unknown semantic source operation');rule=table[op]
 elif kind=='type':rule={**roles.RU['type'],'sum':'type_map'}
 else:rule=roles.RU[kind]
 for k,t in rule.items():
  if k in node and not (kind=='stmt' and node.get('op')=='bind' and k=='value' and node[k] is None):
   yield from semantic_nodes(node[k],path+(k,),t)
class EditorContext:
 semantic_nodes=staticmethod(semantic_nodes)
 source_profile=staticmethod(source_profile)
 replace_expr=staticmethod(edit)
 edit_type=staticmethod(edit)
EDITOR=EditorContext()
class ComposedProfile:
 def __init__(self,policy,core=CORE,core_sha=CORE_SHA):
  self.policy=policy;self.engine=ComposedEngine(policy,core,core_sha)
 def source(self,s):return s['source']
 def snapshot(self,source,rev,id,parent,receipt,report):
  return {'schema':PROFILE,'store_id':id,'revision':rev,'parent':parent,'status':'unpublished_workspace',
      'source':source,'approved_spec_sha':self.policy.hash,'engine_pins':self.engine.pins,'relation_report':report,'gate':receipt}
 def verify_snapshot(self,s):
  need(set(s)=={'schema','store_id','revision','parent','status','source','approved_spec_sha','engine_pins','relation_report','gate'} and s['schema']==PROFILE and s['status']=='unpublished_workspace','E_STORE','invalid role source profile')
  source=s['source'];d,p,m=project(source);g=s['gate'];a=g['actual_derived_gate']
  need(g['status']=='tested' and g['program_sha']==sha(source) and g['spec_sha']==self.policy.hash and g['pins']==self.engine.pins and g['projection']==p and g['role_manifest']==m and g['role_impact']==self.policy.impact(m),'E_PIN','role snapshot source or projection differs')
  require_role_approved(g['role_impact'])
  rr=s['relation_report'];need(rr.get('editor_profile')=='composed-semantic-edit-v1' and 'identity_registry'in rr,'E_STORE','actual semantic editor identity registry missing');semantic_edit.ensure_registry(source,rr['identity_registry'])
  need(a['status']=='tested' and a['program_sha']==sha(d) and a['spec_sha']==self.policy.ordinary.hash and a['pins']==self.engine.inner.pins and a['checked']['revision']==s['revision'] and a['checked']['source_sha256']==sha(d) and set(a['observed_guards'])==set(source.get('constraints',{})),'E_PIN','actual derived guarded evidence differs')
 def initialize(self,source):
  prepared=self.engine.prepare(source,1)
  gate=self.engine.verify(source,prepared)
  return gate,{'state':'all_configured_gates_tested','editor_profile':'composed-semantic-edit-v1','identity_registry':semantic_edit.ensure_registry(source,None),'role_impact':prepared['role_impact'],'ordinary_approval_impact':prepared['ordinary']['impact']}
 def plan(self,old,req):
  b,change=semantic_edit.apply(old['source'],req,old['relation_report']['identity_registry'],context=EDITOR)
  for case in self.policy.ordinary.doc['cases']:
   f=b['defs'].get(case['entry'])
   need(f is not None and set(f['params'])==set(case['args']),'E_RECONFIRM','independently approved case interface changed')
  a=self.engine.prepare(b,old['revision']+1);pending=a['role_impact']['pending_approval']or a['ordinary']['impact']['pending_approval']
  report={'schema':'bind-composed-preview-v1','editor_profile':'composed-semantic-edit-v1','identity_registry':change['identity_registry'],'program':pin(old),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),
    'candidate_projected_source_sha256':a['projection']['projected_source_sha256'],'candidate_revision':old['revision']+1,
    'change':change,'role_impact':a['role_impact'],'ordinary_approval_impact':a['ordinary']['impact'],
    'checked_receipt_sha256':sha(a['ordinary']['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,
    'status':'needs_reapproval' if pending else 'checked_candidate_execution_pending','runtime_cases':'not_run_in_preview'}
  report['preview_token']=None if pending else sha(report)
  return b,a,report
 def require_ready(self,report,token):
  require_role_approved(report['role_impact']);approval.require_approved(report['ordinary_approval_impact'])
  need(isinstance(token,str) and token==report['preview_token'],'E_STALE','candidate preview token differs')
 def validate(self,old,b,prepared,report):
  g=self.engine.verify(b,prepared);d,p,m=project(b)
  # Reuse exact ordinary prepublication hook on its actual checked derived
  # source; base ProgramPin continues to identify the original authority.
  seal=approval.before_publish_approved_constraints(base_pin=pin(old),candidate_source=d,candidate_bindings=d.get('constraints',{}),
          gate=g['actual_derived_gate'],approved_document=self.policy.ordinary.doc,external_approved_sha256=self.policy.ordinary.hash)
  return g,{**report,'state':'all_configured_gates_tested','prepublication':{
      'schema':'bind-composed-prepublication-v1','base_program':pin(old),'candidate_source_sha256':sha(b),
      'candidate_projected_source_sha256':p['projected_source_sha256'],'role_registry_sha256':sha(m),
      'independent_approved_policy_sha256':self.policy.hash,'actual_derived_ordinary_prepublication':seal}}
def new_project(path,policy,profile,source):
 return old_new_project(path,policy,profile,source)
