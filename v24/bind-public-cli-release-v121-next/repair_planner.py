"""Evidence-directed structural correction over actual Bind ProgramPin/project.
No second source authority, no interpreter, no language-specific business guess.
A repair is a private explicit delta proposal; existing Project.commit rebuilds
and fully gates that exact candidate before publishing.
"""
from __future__ import annotations
import copy,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1];ROOT=HERE.parent
from relations import Error,need,canon,sha,file_sha,at,relations,Project,Policies,scoped,semantic_nodes
from repair_relation_adapter import edit_plan
from experiments.object_view import Error as ViewError
PIN_KEYS={'store_id','revision','snapshot_sha256','source_sha256','source_schema'}
def program_pin(s):return {'store_id':s['store_id'],'revision':s['revision'],'snapshot_sha256':sha(s),'source_sha256':sha(s['bundle']),'source_schema':s['bundle']['schema']}
def check_pin(pin,s):need(isinstance(pin,dict)and set(pin)==PIN_KEYS and canon(pin)==canon(program_pin(s)),'E_STALE','repair base ProgramPin differs')
class ExplicitRoles:
 """Host/editor intent declaration, not inferred from spelling or source.
 This is a repair choice witness, not an independent business approval.
 """
 def __init__(self,doc,expected):
  self.doc=copy.deepcopy(doc);self.hash=sha(self.doc);need(self.hash==expected and self.doc.get('schema')=='bind-repair-role-declarations-v1','E_POLICY','trusted repair role declaration differs')
  need(isinstance(self.doc.get('endpoints'),list) and len(self.doc['endpoints'])<=1024,'E_RESOURCE','repair role declaration bound')
  self.rows={}
  for x in self.doc['endpoints']:
   need(set(x)=={'def_id','port_id','role_id'} and all(isinstance(k,str)and k for k in x.values()),'E_POLICY','bad role declaration');key=(x['def_id'],x['port_id']);need(key not in self.rows,'E_POLICY','duplicate role binding');self.rows[key]=x['role_id']
 def verify(self):need(sha(self.doc)==self.hash,'E_POLICY','roles changed')
 def role(self,definition,port):return self.rows.get((definition,port))

def scalar_literal_type(value):
 if type(value)is bool:return 'bool'
 if type(value)is str:return 'text'
 if type(value)is int and -(1<<63)<=value<(1<<63):return 'i64'
 if value is None:return 'unit'
 return None # no guessed list/record/generic/default conversion

def declared_comparison(gate,draft_hash,base_pin,caller,producer_port,actual,target,new_port,formal):
 """Actual existing semantic.connect. Grade declared ports; downstream checker
 still verifies the concrete ref expression. A declared-type proof is not a
 role witness or permission grant; caller's role independently explicit.
 """
 rev='draft:'+base_pin['store_id']+':'+str(base_pin['revision'])+':'+draft_hash
 request={'program_hash':draft_hash,'actual':actual,'formal':formal,'actual_endpoint':{'def_id':caller,'port_id':producer_port,'revision':rev},'formal_endpoint':{'def_id':target,'port_id':new_port,'revision':rev},'context':{}}
 try:result=gate(request)
 except ViewError as e:raise Error(e.code,str(e))from e
 proof=result['semantic_connection'];return {'request':request,'semantic_connection':proof,'semantic_connection_sha256':sha(proof),'engine':result['engine'],'grade':'declared_ports_draft_only','authority':'comparison_not_permission_or_business_approval'}

def missing_draft(base,intent):
 """Represent actual imperfect AI/user delta: changed signature, forgot edges.
 No full program replacement from agent, no unrelated source/body rewrite.
 """
 keys={'op','definition_id','port','type','choice'};need(isinstance(intent,dict)and intent.get('op')=='add_port','E_EDIT','only additive signature missing-binding repair')
 choice=intent['choice'];allowed=keys|({'default_literal'}if choice=='declared_default'else {'role_id'}if choice=='unique_role'else set());need(set(intent)==allowed and choice in ('declared_default','unique_role','no_evidence'),'E_EDIT','ambiguous repair intent')
 b=copy.deepcopy(base);old=relations(base);q=intent['definition_id'];need(q in old['definitions']and not old['unknown']and not old['unresolved'],'E_REFERENCE','base missing known direct scope');n=at(b,old['origins'][q]['path']);p=intent['port'];need(isinstance(p,str)and bool(p)and p not in n['params'],'E_EDIT','new stable port required');n['params'][p]=copy.deepcopy(intent['type']);r=relations(b)
 # Actual source relation projection identifies missing site(s), even when
 # caller body not reachable from the currently chosen root.
 missing=r['unresolved'];need(len(missing)<=256,'E_RESOURCE','repair candidate exceeds 256 direct sites');need(all(x['to']==q and x.get('missing')==[p] and x.get('extra')==[]for x in missing),'E_REFERENCE','draft includes unrelated/unverified relation errors');need(len(missing)>0,'E_EDIT','no missing edges to repair')
 return b,old,r,missing

def role_options(gate,draft_hash,parent_pin,caller,params,target,new_port,formal,role,roles,mutated=()):
 """Actual declared connection comparisons for a precise private draft. A
 detached exploratory draft may use this read-only diagnostic with explicit
 parent pin; only choose_repairs on exact authority base is publishable."""
 eligible=[];unknown=[];considered=[]
 for p,t in params.items():
  if roles.role(caller,p)!=role:continue
  if p in mutated:
   row={'producer_port':p,'declared_role_id':role,'declared_type':t,'status':'unknown','reason':'caller stable parameter may be rebound before the call; no proven original producer'};considered.append(row);unknown.append(row);continue
  w=declared_comparison(gate,draft_hash,parent_pin,caller,p,t,target,new_port,formal);proof=w['semantic_connection'];row={'producer_port':p,'declared_role_id':role,'declared_type':t,'connection':w};considered.append(row)
  if proof['type_relation']=='proven'and proof['status']=='proven'and not proof.get('obligations')and t==formal:eligible.append(row)
  elif proof.get('type_relation')=='unknown'or proof.get('status')=='unknown'or proof.get('obligations'):unknown.append(row)
 return eligible,unknown,considered

def choose_repairs(base_pin,base_policy,base,intent,roles,gate):
 """Pure proposal over server-owned exact base. Ambiguity/unknown returns
 pending, not a patch. Actual check/commit remain existing gates.
 """
 need(set(base_pin)==PIN_KEYS and base_pin['source_sha256']==sha(base),'E_STALE','repair base source does not match ProgramPin');draft,previous,broken,missing=missing_draft(base,intent);dh=sha(draft);target=intent['definition_id'];port=intent['port'];formal=intent['type'];choice=intent['choice'];roles.verify();site_actions=[];decisions=[];pending=[]
 for site in missing:
  caller=site['from'];value=None;why=None;eligible=[];unknown=[];considered=[]
  if choice=='declared_default':
   literal=intent['default_literal'];t=scalar_literal_type(literal)
   if t is not None and t==formal:value={'op':'const','value':copy.deepcopy(literal)};why={'kind':'explicit_default','literal':literal,'declared_type':formal,'type_relation':'matching_primitive_literal_type_actual_compiler_still_required'}
   else:pending.append({'caller':caller,'reason':'explicit default not known exact scalar type','actual_literal_type':t,'expected_type':formal})
  elif choice=='unique_role':
   role=intent['role_id'];need(isinstance(role,str)and bool(role),'E_POLICY','missing explicit role id')
   if roles.role(target,port)!=role:pending.append({'caller':caller,'reason':'formal endpoint lacks trusted explicit role declaration'})
   else:
    caller_fn=at(base,previous['origins'][caller]['path'])
    # A stable formal name is not the original value when a local can
    # rebind it. Conservative whole-body check, including loops/branches.
    mutated={n.get('target') for _,k,n in semantic_nodes(caller_fn) if k=='stmt' and n.get('op') in ('bind','wait','join') and isinstance(n.get('target'),str)}
    eligible,unknown,considered=role_options(gate,dh,base_pin,caller,previous['definitions'][caller]['signature']['params'],target,port,formal,role,roles,mutated)
    if len(eligible)==1 and not unknown:
     selected=eligible[0];value={'op':'ref','id':selected['producer_port']};why={'kind':'unique_explicit_role_and_actual_type_comparison','role_id':role,'producer_endpoint':[caller,selected['producer_port']],'connection':selected['connection'],'note':'pure stable ref; actual whole checked candidate still required'}
    else:pending.append({'caller':caller,'reason':'multiple compatible producers' if len(eligible)>1 else 'unresolved dynamic/type obligations' if unknown else 'no unique trusted role producer','eligible':[x['producer_port']for x in eligible],'unknown':[x['producer_port']for x in unknown]})
  else:pending.append({'caller':caller,'reason':'no explicit default or trusted role evidence; refusing guess'})
  decisions.append({'caller':caller,'target':target,'port':port,'source_path':site['source_path'],'old_node_sha':site['node_sha'],'considered':considered,'selected':why})
  if value is not None:site_actions.append({'source_path':site['source_path'],'old_node_sha':site['node_sha'],'value':value,'caller':caller,'reason':why})
 report={'schema':'bind-structural-repair-v1','base_program':base_pin,'intent':copy.deepcopy(intent),'draft_source_sha256':dh,'approved_spec_sha256':base_policy.hash,'repair_role_policy_sha256':roles.hash,'actual_missing_sites':missing,'decisions':decisions,'pending':pending,'repair_actions':site_actions,'status':'pending_ambiguity_or_unknown'if pending else 'candidate_ready_for_actual_gates'}
 if pending:return draft,None,None,report
 fixed=copy.deepcopy(draft)
 for row in site_actions:
  n=at(fixed,row['source_path']);need(sha(n)==row['old_node_sha'],'E_STALE','draft edge changed while repair planned');n['args'].append({'port':port,'value':copy.deepcopy(row['value'])})
 need(not relations(fixed)['unresolved'],'E_REFERENCE','correction left unresolved edges')
 req={'op':'add_port','definition_id':target,'port':port,'type':formal,'default_literal':intent['default_literal']} if choice=='declared_default'else {'op':'add_port_bound','definition_id':target,'port':port,'type':formal,'site_bindings':[{k:x[k]for k in ('source_path','old_node_sha','value')}for x in site_actions]}
 # Real edit planner reconstructs the same source from exact base; never
 # publish raw generated candidate supplied by AI or blindly overwrite hidden.
 expected,_,impact=edit_plan(base,base_policy,req);need(expected==fixed,'E_STALE','repair differs from exact stable edit planner')
 report.update(candidate_source_sha256=sha(fixed),delta=req,impact=impact)
 if impact['pending_approval']:
  report['status']='pending_independent_approval';report['pending']=impact['pending_approval'];return draft,None,None,report
 report['repair_token']=sha({k:report[k]for k in ('base_program','intent','draft_source_sha256','approved_spec_sha256','repair_role_policy_sha256','repair_actions','candidate_source_sha256','delta')})
 return draft,fixed,req,report

