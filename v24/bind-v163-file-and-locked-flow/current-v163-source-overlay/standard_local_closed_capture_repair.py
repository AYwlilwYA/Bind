"""Read-only pre-publication repair of one explicit added scalar closure capture.
Finite candidates, independent original policy, fresh source/IR and Gate.
No inferred business expectation, no accepted candidate or approval transfer.
"""
import copy
from pathlib import Path
from experiments.object_view import need,sha,canon,Error
from standard_goal_workflow import raw,save,prior
import standard_local_closed_revision_flow as rev
import standard_local_closed_observed_flow as obs
import standard_local_closed_catalog_coverage as cov
SCHEMA='bind.standard-local-closed-capture-repair-v1'
COVERAGE='dcde5035c91d95b00cd10e122536a454af603cb26a68921db5a84ff24347bc18'

def register(subs):
 p=subs.add_parser('standard-local-closed-capture-repair',help='read-only finite repair of exact pending closed scalar signature capture against original independently approved cases')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=16384)
 p.add_argument('--max-witnesses',type=int,default=4);p.add_argument('--max-rows',type=int,default=32)

def exact(v,msg):need(v,'E_SCOPE',msg)
def without(x,*keys):return {k:v for k,v in x.items()if k not in keys}
def candidate_shape(t,q,p0,p1,sh,d,change,value):
 """Original planner already verified exact inverse source, old edges and ABI.
 Prove independently that the selected route model remains applicable."""
 owner=change['definition_id'];pid=change['field_or_port_identity'];nid=change['allocated_node_ids'][0]
 site=d['closure_sites'][0];root=sh['root'];first=sh['root_map_stages'][0]
 exact(site['owner']==root and site['closure_node_id']==first['static_closure']['node_id'] and owner==first['static_closure']['target'],'exact first checked output-list mapper only')
 a,b=t['fns'],q['fns'];exact(set(a)==set(b)and all(a[k]==b[k]for k in a if k not in (owner,root)),'all unchanged library/other mapper checked functions')
 r0,r1=a[root],b[root];c0,c1=r0['code'],r1['code']
 exact(without(r0,'code')==without(r1,'code') and len(c1)==len(c0)+1,'only root capture code addition')
 cp=prior.path_text(root,site['path']);i=[x['pc']for x in c0 if x['path']==cp and x['op']=='closure'];exact(len(i)==1,'unique original closure PC');i=i[0]
 reg=q['reg']['live'][nid];ep=prior.path_text(root,reg['path'])
 new=c1[i];cl=c1[i+1];old=c0[i]
 exact(new['op']=='const' and new['literal']==value and new['path']==ep and type(new['literal'])is int,'new exact scalar captured operand')
 exact(without(old,'pc','b','edges','refs')==without(cl,'pc','b','edges','refs')and cl['b']==old['b']+1 and cl['edges'][:-1]==old['edges'] and cl['refs']==old['refs']+[-1],'old constructor target, order, old captures and one literal appended')
 np=lambda z:[without(v,'pc')for v in z]
 exact(np(c0[:i])==np(c1[:i]) and np(c0[i+1:])==np(c1[i+2:]),'no other root code change')
 f0,f1=a[owner],b[owner];a0,a1=f0['code'],f1['code'];abi=q['ds'][owner]['ports'][pid]['abi_name']
 exact(without(f0,'code','ports','locals')==without(f1,'code','ports','locals')and f1['ports'][:-1]==f0['ports']and f1['locals']==f0['locals']+[abi]and f1['ports'][-1]=={'id':abi,'slot':len(f0['locals']),'type':'i64'}and cl['edges'][-1]==len(f0['ports']),'exact append-only checked formal slot')
 bp=prior.path_text(owner,d['body_leaf']['path']);j=[x['pc']for x in a0 if x['path']==bp];exact(len(j)==1,'exact replaced owner leaf');j=j[0]
 exact(a0[j]['op']=='const'and type(a0[j]['literal'])is int and a1[j]['op']=='load'and a1[j]['a']==len(f0['locals']) and a1[j]['path']==bp and a0[:j]==a1[:j] and a0[j+1:]==a1[j+1:],'only owner literal to newly declared formal read; linear original control unchanged')
 s=[x for x in q['static_captures']if x['closure_node_id']==site['closure_node_id']and x['target']==owner];exact(len(s)==1,'actual checked capture construction')
 ed=[e for e in s[0]['captures']if e['captured_target_port_id']==pid];exact(len(ed)==1 and ed[0]['capture_argument_node_id']==nid and ed[0]['capture_mode']=='VALUE','actual appended stable by-value capture')
 return {'owner':owner,'port_id':pid,'closure_node_id':site['closure_node_id'],'operand_node_id':nid,'body_node_id':d['body_leaf']['node_id'],'root_stage_node_id':first['call']['node_id'],'actual_checked_root_capture_pc':cl['pc'],'actual_operand_pc':new['pc'],'actual_owner_load_pc':j,'old_other_checked_functions_identical':True}

def retained(v):
 exact(v['status']=='RETAINED_VALUE_PROJECTION','retained complete typed scalar/record required');q=v['projection'];k=q['kind']
 if k in ('i64','text'):
  return q['value']
 exact(k=='record' and q.get('complete')is True and q['field_count']==len(q['fields']),'complete retained record only')
 return {k:retained({'status':'RETAINED_VALUE_PROJECTION','projection':x})for k,x in q['fields'].items()}

def local_capture_observations(o,c,sh,site,value):
 """Actual normal route already matched prediction. Row position is the
 proved append order, not keyed by sku/numeric coincidences."""
 flow=o['flow'];calls=flow['actual_calls_in_observed_order'];ev=flow['actual_lifecycle_events'];ctx={};rets={r['context']:r for r in ev if r['kind']=='return'};rows=[]
 for e in ev:
  if e['kind']!='activation':continue
  j=e['context'];par=e['parent_context']
  if par is None:ctx[j]=None;continue
  call=calls[e['call_index']];ctx[j]=ctx[par] if ctx[par] is not None else call['node_id']
  if call['actual_callee']!=site['owner']:continue
  exact(ctx[j]==site['root_stage_node_id']and call['call_kind']=='invoke' and len(call['ordered_supplied_edges'])==1,'actual first-stage single item invocation')
  x=[s for s in call['actual_nonargument_target_slots']if s['target_port_id']==site['port_id']]
  exact(len(x)==1,'actual nonargument target slot identity')
  cap=x[0]['activation_input'];actual_capture={'status':cap['status']}
  if cap['status']=='RETAINED_VALUE_PROJECTION':
   exact(retained(cap)==value,'retained capture differs from exact static literal');actual_capture['value']=value
  else:exact(cap['status']=='UNKNOWN_ALIAS_NOT_READ_FOR_TRACE','unrecognized capture evidence')
  # This actual runtime does not read captured slots for trace, even for
  # static by-value literals. Record UNKNOWN, not a fabricated value.
  item=retained(call['ordered_supplied_edges'][0]['activation_input']);ret=rets[j]
  exact(ret['seq']==call['return_seq'] and ret['definition']==site['owner']and ret['exit']=='value','actual same-context normal return')
  rv=retained(ret['value_projection']);i=len(rows);inputs=c['args'][sh['root_list_abi']];expected=c['expected'][sh['root_output_list_field']]
  exact(i<len(inputs)and item==inputs[i] and rv==o['actual_complete_typed_result'][sh['root_output_list_field']][i],'actual returned row equals same proved append-ordered root output and supplied item')
  rows.append({'row_index':i,'actual_context':j,'actual_invoke_seq':call['seq'],'actual_invoke_node_id':call['node_id'],'actual_return_seq':ret['seq'],'static_checked_capture_literal':value,'runtime_capture_projection':actual_capture,'actual_item':item,'actual_return':rv,'independent_expected_row':expected[i],'status':'MATCH'if canon(rv)==canon(expected[i])else'CONFLICT','closure_object_invocation_link':'UNKNOWN_NOT_RETAINED'})
 exact(len(rows)==len(c['args'][sh['root_list_abi']]),'one actual normal mapper activation per approved input row')
 return rows

def invoke(a,Workspace,exact_config,read_json,cli):
 need(raw(rev.__file__)=='4f689b1a7ad69f108e58f3ded2a02762176d337aaae9b8120e5f20530c078a0d'and raw(cov.__file__)==COVERAGE and raw(obs.__file__)==rev.OBSERVER,'E_ENGINE','exact existing observer/revision/coverage components')
 cfg=exact_config(a.workspace);need(cfg.get('edit_profile')==rev.PROFILE and cfg.get('local_closed_data_engine_sha256')in (rev.SIGNATURE_EDITOR,rev.RETIREMENT_EDITOR),'E_SCOPE','exact original explicit closed signature editor only')
 need(1<=a.trace_limit<=16384 and 0<=a.max_witnesses<=4 and 1<=a.max_rows<=32,'E_RESOURCE','bounded evidence settings')
 r=read_json(a.request);h=raw(a.request);need(h==a.request_sha256 and type(r)is dict and set(r)=={'schema','original_policy_sha256','entry','seed_case_id','catalog_case_ids','bad_request','allowed_capture_values'}and r['schema']==SCHEMA,'E_INPUT','exact selected independent request')
 ids=r['catalog_case_ids'];vs=r['allowed_capture_values'];need(type(ids)is list and 1<=len(ids)<=8 and all(type(i)is str for i in ids) and len(set(ids))==len(ids)and r['seed_case_id']in ids and type(vs)is list and 1<=len(vs)<=8 and all(type(v)is int and -2**63<=v<2**63 for v in vs)and len(set(vs))==len(vs),'E_INPUT','bounded explicit candidate and approved case catalog')
 out=a.output;need(not out.exists(),'E_OUTPUT','new private evidence dir');out.mkdir();rev.disk_guard(out);pin=read_json(a.pin);ws=Workspace(cfg,write=False)
 try:
  import standard_local_closed_editor as editor
  import closed_capture_signature as sig
  need(raw(editor.__file__)==rev.EDITOR and raw(editor.original.__file__)==obs.PINS['local']and raw(editor.original.proof.__file__)==obs.PINS['proof']and raw(editor.original.ci.__file__)==obs.PINS['ci'],'E_ENGINE','exact existing editor/local proof')
  scope=rev.resolve_editor(cfg,editor);snap=ws.read(pin);g=snap['gate'];need(g['spec_sha']==r['original_policy_sha256']==ws.impl.policy.hash,'E_PIN','exact original independent approved policy')
  p,t=rev.actual_prepare(ws,snap,editor,scope);need(p['proof']['root']==r['entry'],'E_SCOPE','exact original root')
  pcs={c['id']:c for c in ws.impl.policy.doc['cases']};need(len(pcs)==len(g['cases'])and all(i in pcs and pcs[i]['entry']==r['entry']for i in ids),'E_SCOPE','only original approved selected inputs')
  req=r['bad_request'];exact(type(req)is dict and req.get('op')==sig.OP,'only existing explicit signature addition')
  d=sig.draft(snap,req['design']);exact(d['sites']==[]and len(d['closure_sites'])==1 and len(req['closure_bindings'])==1 and req['bindings']==[],'single checked capture site and no direct callers')
  need(sha(d)==req['draft_sha256'],'E_STALE','exact current original signature draft')
  original=req['closure_bindings'][0]['value'];need(type(original)is dict and set(original)=={'op','value'}and original['op']=='const'and type(original['value'])is int and original['value']in vs,'E_INPUT','bad scalar literal included in explicit finite family')
  rep={'ok':True,'schema':'bind.standard-local-closed-capture-repair-report-v1','program':pin,'original_policy_sha256':g['spec_sha'],'original_gate_receipt_case_count':len(g['cases']),'status':'UNKNOWN','proposal':None,'candidates':[],'whole_original_gate_reexecuted':False,'approval_granted':False,'publication':'NOT_PUBLISHED','first_local_observed_conflict':None}
  try:
   sh=cov.app_shape(t);preds=[cov.forecast(pcs[i],sh,a.max_rows)for i in ids];by={z['case_id']:z for z in preds};plan=cov.choose(preds,by[r['seed_case_id']],a.max_witnesses)
   selected=[r['seed_case_id']]+plan['selected_case_ids'];predfile=save(out/'frozen-predictions.json',{'program':pin,'request_sha256':h,'predictions':preds,'plan':plan,'explicit_candidate_values':vs,'selected_case_ids':selected});ph=raw(predfile)
   rep.update(prediction_before_actual_sha256=ph,plan=plan,selected_case_ids=selected)
   baseline_source=None
   def check(value):
    nonlocal baseline_source
    rev.disk_guard(out);need(raw(predfile)==ph,'E_PIN','frozen pre-execution prediction changed')
    rq=copy.deepcopy(req);rq['closure_bindings'][0]['value']['value']=value
    b,n,pr=ws.impl.profile.plan(snap,rq);ch=pr['change']
    exact(not pr['approval_impact']['pending_approval']and ch['inverse_source_exact']and ch['old_evaluation_edges_preserved']and len(ch['allocated_node_ids'])==1,'existing original bounded plan without new approval')
    temp={'source':b,'relation_report':{'identity_registry':pr['identity_registry']}}
    q=obs.model(temp,n,editor.original);q['core']=t['core'];site=candidate_shape(t,q,p,n,sh,d,ch,value)
    if baseline_source is None:baseline_source=copy.deepcopy(b)
    else:
     # Actual family members must differ from the bad candidate only in the
     # newly allocated operand at the verified stable source location.
     expected=copy.deepcopy(baseline_source);loc=pr['identity_registry']['live'][site['operand_node_id']];target=editor.direct.defs_raw(expected)[loc['definition_id']]
     for k in loc['path'][:-1]:target=target[k]
     target[loc['path'][-1]]={'op':'const','value':value}
     exact(canon(expected)==canon(b),'exact one-source-literal intervention across finite family')
    z={'value':value,'exact_one_literal_family':True,'candidate_source_sha256':sha(b),'checked_IR_sha256':n['proof']['checked_ir_sha256'],'site':site,'cases':[],'status':'UNKNOWN'}
    for j,i in enumerate(selected):
     o=obs.observe(n,temp,pcs[i],out/f'candidate-{vs.index(value)}-case-{j}',a,q,editor.original);cmp=cov.compare(by[i],o,sh)
     v={'case_id':i,'status':cmp['status'],'actual_source_ir_agreement':o.get('actual_source_ir_agreement',False),'independent_final_status':o['final_status'],'actual_trace_sha256':[o.get('actual_source_trace_sha256'),o.get('actual_ir_trace_sha256')],'predicted_events':by[i]['predicted_events'],'actual_selected_events':cmp.get('actual_selected_events'),'first_route_divergence':cmp['first_divergence']}
     z['cases'].append(v)
     if cmp['status'] not in ('VERIFIED_ROUTE','CONFLICT_INDEPENDENT_FULL_RESULT'):return z,None
     v['actual_local_capture_rows']=local_capture_observations(o,pcs[i],sh,site,value)
     v['actual_full_result_sha256']=sha(o['actual_complete_typed_result']);v['independent_expected_sha256']=sha(o['independent_approved_full_result'])
    z['status']='MATCH'if all(x['status']=='VERIFIED_ROUTE'for x in z['cases'])else'CONFLICT'
    return z,(rq,b,n,pr)
   order=[original['value']]+[v for v in vs if v!=original['value']]
   bad,artifact=check(order[0]);rep['candidates'].append(bad)
   first=next((dict(x,case_id=c['case_id'],**bad['site'])for c in bad['cases']for x in c.get('actual_local_capture_rows',[])if x['status']=='CONFLICT'),None)
   rep['first_local_observed_conflict']=first
   if first is not None and bad['status']=='CONFLICT' and plan['status']!='UNKNOWN':
    survivors=[]
    for v in order[1:]:
     row,ar=check(v);rep['candidates'].append(row)
     if row['status']=='MATCH':survivors.append(ar)
    if len(survivors)==1 and len(rep['candidates'])==len(vs)and all(z['status']in ('MATCH','CONFLICT')for z in rep['candidates']):
     rq,b,n,pr=survivors[0]
     ws.impl.profile.require_ready(pr,pr['preview_token'])
     gate,_=ws.impl.profile.validate(snap,b,n,pr)
     need(gate['program_sha']==sha(b)and gate['spec_sha']==g['spec_sha']and len(gate['cases'])==len(g['cases'])and all(x['actual_sha256']==x['expected_sha256']for x in gate['cases']),'E_VALIDATOR','actual full original independent Gate')
     rep.update(status='VERIFIED_UNIQUE_FINITE_PROPOSAL',proposal={'request':rq,'request_sha256':sha(rq),'candidate_source_sha256':sha(b),'checked_IR_sha256':n['proof']['checked_ir_sha256'],'scope':'bounded actual counterfactual intervention, not runtime capture provenance; proposal only; normal fresh preview and Gate/CAS required to use'},whole_original_gate_reexecuted=True,actual_gate_receipts=[{'id':x['id'],'actual_sha256':x['actual_sha256'],'expected_sha256':x['expected_sha256']}for x in gate['cases']])
   if rep['proposal']is None:rep['reason']='insufficient observed conflict, incomplete evidence, nonunique family or bounded coverage'
  except Error as e:
   if e.code not in ('E_SCOPE','E_VALIDATOR'):raise
   rep['reason']=str(e)
  need(ws.read(pin)==snap and raw(a.request)==h,'E_STALE','authority or request changed')
  save(out/'standard-local-closed-capture-repair.json',rep);return rep,0
 finally:ws.close()
