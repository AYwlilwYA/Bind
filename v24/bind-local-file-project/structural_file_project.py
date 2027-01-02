"""Additive local file graph structural editor on original Project/CAS.
New local authority only; original single/pair profiles and compiler unchanged.
"""
import copy
from pathlib import Path
import local_file_project as single
PROFILE='bind-0.1-local-source-file-structural-project-v2'
COMPARE=('eq','ne','lt','le','gt','ge')
ARITH=('add','sub','mul','div','mod')
LOGIC=('and','or')
original=single.original
run_live=single.run_live
def make_adapter(cli,receipt,core_sha,receipt_sha):
 BasePolicy,BaseProfile,Project,pin,fs,lib=single.make_adapter(cli,receipt,core_sha,receipt_sha)
 from flat_profile import need,sha,canon,file_sha,at
 import standard_file_project as old
 tn=fs.direct.tn;up=fs.direct.up;bn=fs.bn
 def owned(s,f):
  a=s['relation_report']['library_lock_provenance']['app']
  return f.split('::',1)[0]==a['id']+'@'+a['version']
 def actual_node(s,nid):
  loc=tn.resolve(s['relation_report']['identity_registry'],nid);f,path=tn.loc(loc);return loc,f,path,at(fs.all_raw(s['source'])[f],path)
 def witness(x,ports,depth=0):
  # Only existing declared scalar port types and literal/builtin rules;
  # no second compiler, local slot guessing, calls, effects or Any.
  if depth>16 or type(x)is not dict:return None
  if set(x)=={'op','value'}and x['op']=='const':
   v=x['value'];return 'bool'if type(v)is bool else 'i64'if type(v)is int and -(1<<63)<=v<(1<<63)else None
  if set(x)=={'op','id'}and x['op']=='ref'and x['id']in ports and ports[x['id']]['type']in ('i64','bool'):return ports[x['id']]['type']
  if set(x)!={'op','name','args'}or x['op']!='prim'or type(x['args'])is not list:return None
  p=x['name'];t=[witness(y,ports,depth+1)for y in x['args']]
  if p in COMPARE and t==['i64','i64']:return 'bool'
  if p in ARITH and t==['i64','i64']:return 'i64'
  if p in LOGIC and t==['bool','bool']:return 'bool'
  if p=='not' and t==['bool']:return 'bool'
  return None
 def options(s,nid):
  loc,f,path,x=actual_node(s,nid);p=fs.all_raw(s['source'])[f]['ports'];t=witness(x,p)
  ok=owned(s,f)and loc['kind']=='expr'and t is not None
  op=ok and x.get('op')=='prim'and x.get('name')in COMPARE and all(witness(y,p)=='i64'for y in x['args'])
  return {'node_id':nid,'definition_id':f,'node_sha':sha(x),'value':x,'type_witness':t,'expression_edit_supported':ok,'operator_edit_supported':bool(op),'allowed_operators':[k for k in COMPARE if k!=x.get('name')]if op else [],'scope':'only app-owned declared scalar formal/literal/known pure arithmetic or comparison/logic expression'}
 class Profile(BaseProfile):
  def __init__(self,policy,proof=None):
   super().__init__(policy,proof);m=Path(__file__).resolve();self.engine.components['local_file_structural_editor']=m;self.engine.pins['local_file_structural_editor']=file_sha(m);self.engine.verify_pins()
  def initialize(self,s):
   g,r=super().initialize(s);return g,{**r,'editor_profile':PROFILE}
  def verify_snapshot(self,s):
   need(set(s)=={'schema','store_id','revision','parent','status','source','approved_spec_sha','engine_pins','relation_report','gate'}and s['schema']=='bind-workspace-flat-revision-v1'and s['approved_spec_sha']==self.policy.hash and s['relation_report']['editor_profile']==PROFILE and s['status']=='unpublished_workspace'and s['engine_pins']==self.engine.pins,'E_STORE','only exact new structural local file authority')
   fs.validate(s['source'],s['relation_report']['library_lock_provenance'],initial=s['revision']==1);fs.verify_nodes(s['source'],s['relation_report']['identity_registry']);g=s['gate']
   need(g['mode']=='local_source_file_dual_checked_ir'and g['status']=='tested'and g['program_sha']==sha(s['source'])and g['transport_source_sha256']==sha(fs.lower(s['source']))==g['checked']['source_sha256']and g['checked']['revision']==s['revision']and g['spec_sha']==self.policy.hash and g['pins']==self.engine.pins and g['file_execution_scope_sha256']==sha(self.policy.execution),'E_PIN','stored local file Gate/source/version binding')
   dig=g['checked']['checked_ir_sha256'];proj=g['projection'];ev=g['file_gate_evidence'];need(proj['checked_ir_sha256']==dig and proj['source_sha256']==sha(s['source'])and proj['transport_source_sha256']==g['transport_source_sha256']and ev['checked_ir']['checked_ir_sha256']==dig and ev['checked_ir']['independent_transport_verified']is True and ev['native_admitted']is False and ev['formal_installation']is False and len(g['cases'])==len(self.policy.doc['cases']),'E_PIN','stored independent IR evidence')
   for c,z in zip(self.policy.doc['cases'],g['cases']):
    row=self.policy.execution['cases'][c['id']];inp=old.bytes_field(row['input_hex']);out=old.bytes_field(row['output_hex'])
    need(z['id']==c['id']and z['entry']==c['entry']and z['args_sha256']==sha(c['args'])and z['expected_sha256']==z['actual_sha256']==sha(c['expected'])and z['input_sha256']==old.h(inp)and z['output_sha256']==(None if out is None else old.h(out)),'E_PIN','stored finite rule identity differs')
    rows=[z['actual'],z['independent_ir']]
    need(rows[1]['source_kind']=='checked_ir_only'and all(x['checked_ir_sha256']==dig and x['revision']==s['revision']and x['value']==c['expected']and x['steps']==rows[0]['steps']and x['independent_transport_verified']is True and x['mode']=='interpreted'and x['atomic_output']==rows[0]['atomic_output']for x in rows),'E_PIN','stored actual source/IR receipts differ')
  def nodes(self,s,definition):
   # Local selected app-owned expression scope; no full graph dump.
   rows=[]
   for i,loc in s['relation_report']['identity_registry']['live'].items():
    if loc['definition_id']==definition and loc['kind']=='expr':
     q=options(s,i)
     if q['expression_edit_supported']:rows.append(q)
   need(len(canon(rows))<=65536,'E_BUDGET','bounded local expression view');return rows
  def node_options(self,s,nid):return options(s,nid)
  def affected(self,s,definition):
   w,pr,oo,defs=fs.definitions(s['source']);r=s['relation_report']['identity_registry'];need(definition in defs and owned(s,definition),'E_SCOPE','app-owned definition required')
   todo=[definition];seen={definition};edges=[];direct_refs=[];external_dynamic=set();external_closures=set()
   while todo:
    f=todo.pop(0);q=up.refs(w,oo,defs,r,pr,f)
    need(not any(owned(s,z['owner'])for z in q['closures']+q['dynamic']),'E_SCOPE','exact app-owned static call relationships required')
    external_dynamic.update((z['owner'],z['node_id'])for z in q['dynamic']);external_closures.update((z['owner'],z['node_id'])for z in q['closures'])
    for z in q['calls']:
     edge={'callee':f,'caller':z['owner'],'call_node_id':z['call_node_id'],'evaluation_edges':z['evaluation_edges']}
     edges.append(edge)
     if f==definition:direct_refs.append(edge)
     if z['owner']not in seen:
      seen.add(z['owner']);todo.append(z['owner'])
    need(len(seen)<=256 and len(edges)<=1024,'E_BUDGET','bounded affected call graph')
   return {'target_definition':definition,'direct_call_edges':direct_refs,'affected_definitions':sorted(seen),'all_reverse_edges':edges,'other_package_dynamic_sites_not_followed':len(external_dynamic),'other_package_closure_sites_not_followed':len(external_closures),'scope':'known static source call navigation only; other-package dynamic sites not analyzed; original checked file admission and full Gate remain required'}
  def plan(self,s,req):
   op=req.get('op')
   if op not in ('standard_replace_operator_v1','standard_replace_expression_v1'):
    b,p,r=super().plan(s,req);r['editor_profile']=PROFILE;r.pop('preview_token');r['preview_token']=sha(r);return b,p,r
   fields={'op','node_id','old_node_sha','new_operator'}if op=='standard_replace_operator_v1'else {'op','node_id','old_node_sha','value'}
   need(set(req)==fields,'E_EDIT','exact structural edit request')
   nid=req['node_id'];loc,f,path,x=actual_node(s,nid);opt=options(s,nid)
   need(sha(x)==req['old_node_sha'],'E_STALE','exact current node fingerprint')
   proof=s['relation_report']['library_lock_provenance'];reg=s['relation_report']['identity_registry'];fs.validate(s['source'],proof);fs.verify_nodes(s['source'],reg)
   need(opt['expression_edit_supported'],'E_SCOPE','app-owned declared scalar expression only')
   if op=='standard_replace_operator_v1':
    need(opt['operator_edit_supported']and req['new_operator']in opt['allowed_operators'],'E_SCOPE','original scalar binary comparator replacement only')
    value={**copy.deepcopy(x),'name':req['new_operator']}
   else:
    value=req['value'];need(type(value)is dict and len(canon(value))<=8192 and canon(value)!=canon(x),'E_EDIT','bounded changed canonical expression')
    need(witness(value,fs.all_raw(s['source'])[f]['ports'])==opt['type_witness'],'E_SCOPE','exact same closed scalar expression type witness required')
   b=copy.deepcopy(s['source']);at(fs.all_raw(b)[f],path[:-1])[path[-1]]=copy.deepcopy(value)
   inverse=copy.deepcopy(b);at(fs.all_raw(inverse)[f],path[:-1])[path[-1]]=copy.deepcopy(x);need(canon(inverse)==canon(s['source']),'E_DIFF','only selected expression may change')
   fs.validate(b,proof);r=copy.deepcopy(reg);retired=[];allocated=[]
   if op=='standard_replace_expression_v1':
    root=tuple(path)
    for i,z in list(r['live'].items()):
     q=tuple(z['path'])
     if z['definition_id']==f and len(q)>len(root)and q[:len(root)]==root:
      del r['live'][i];r['retired'].append(i);retired.append(i)
    w,pr,oo,defs=fs.definitions(b);actual=up.locs(w,oo,defs);live={tn.loc(z):z['kind']for z in r['live'].values()}
    need(all(k in actual and actual[k]==kind for k,kind in live.items()),'E_DIFF','unrelated registry location changed')
    for (fid,q),kind in sorted(actual.items(),key=lambda z:tn.order_key(z[0])):
     if (fid,q)in live:continue
     need(fid==f and len(q)>len(root)and tuple(q)[:len(root)]==root,'E_DIFF','only descendants of selected expression may allocate')
     i=bn.allocate(r,fid,q,kind);allocated.append(i)
    # Allocator returns stable ID in original implementation; never reused.
    fresh=set(r['live'])-set(reg['live']);need(len(fresh)==len(allocated),'E_DIFF','actual descendant allocation count differs')
    allocated=sorted(fresh,key=tn.serial)
   fs.verify_nodes(b,r)
   need(r['live'][nid]==loc and not set(allocated)&(set(reg['live'])|set(reg['retired'])) and all(r['live'].get(i)==z for i,z in reg['live'].items()if i not in retired),'E_DIFF','selected root/unrelated identities preserved')
   if op=='standard_replace_operator_v1':need(canon(r)==canon(reg)and value['args']==x['args'],'E_DIFF','original comparator operand order/registry preserved')
   p=self.engine.prepare(b,s['revision']+1);need(f in {z['id']for z in p['ir']['functions']},'E_SCOPE','actual checked edited definition required')
   change={'operation':op,'node_id':nid,'definition_id':f,'old_node_sha':sha(x),'new_node_sha':sha(value),'preserved_node_identity':True,'retired_node_ids':sorted(retired,key=tn.serial),'allocated_node_ids':allocated,'unrelated_source_unchanged':True,'call_impact':self.affected(s,f)}
   report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':change,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,'library_lock_provenance':copy.deepcopy(proof)}
   report['preview_token']=sha(report);return b,p,report
 return BasePolicy,Profile,Project,pin,fs,lib
