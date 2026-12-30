"""Adapter for ordinary actual execution evidence via existing Bind components."""
from occurrence_graph import Graph,need,sha,reach_ids
from observation_io import get,ref,jfile,rawsha
def load(request,alignment,causal,role_refinement):
 mpath,msha=ref(request['manifest']);m=jfile(mpath,msha);d=mpath.parent
 members={x['file']:x['sha256']for x in m['files']}
 def member(name):
  need(name in members,'missing exact ordinary evidence member: '+name);return jfile(d/name,members[name])
 flow=member('flow.json');program=m['program'];need(flow['program']==program,'flow ProgramPin differs')
 checked=flow['checked']['checked_ir_sha256'];ir=get(request['ir']);need(sha(ir)==checked and request['ir']['sha256']==flow['checked']['checked_ir_raw_sha256'],'checked IR mismatch')
 journal=member('journal.json');lock=journal['lock']
 if program.get('store_id') is not None:
  need((lock.get('authority')or{}).get('program_pin')==program and lock['kind']=='checked-ir' and lock['expected_canonical_sha256']==checked and lock['raw_program_sha256']==request['ir']['sha256'],'actual journal workspace authority mismatch')
 else:need(lock['kind']=='source' and lock['expected_canonical_sha256']==program['source_sha256'],'actual journal file-source authority mismatch')
 target=get(request['target']);need(sha(target)==request['target_sha256'] and target['root_def_id']==journal['entry'],'independent ordinary target differs')
 case=next((x for x in target['cases']if x['id']==request['case_id']and x['input_sha256']==journal['args_sha256']),None);need(case is not None,'actual input not independently specified')
 ev=causal.Evidence(journal,members['journal.json'],journal['lock']['core_sha256']);prior=ev.report()
 need(prior==member('causal.json'),'stored causal graph differs from exact rederived actual trace')
 actual=journal['result']['actual'];trace=actual['trace'];doc={'args':journal['input']['args'],'result':actual['value']}
 provenance={'program':program,'checked_ir_sha256':checked,'journal_sha256':journal['journal_sha256'],'actual_core_sha256':journal['lock']['core_sha256'],'entry':journal['entry'],'input_sha256':journal['args_sha256'],'result_sha256':sha(actual['value'])}
 recorded=member('target-role-refinement.json')
 need(recorded['trace_binding']==provenance,'actual role refinement binding differs')
 refinement=role_refinement.align(alignment,causal,target,case['id'],doc,flow,ir,trace,approved_target_sha256=request['target_sha256'],program=program,
  checked_sha256=checked,trace_binding=provenance,input_channel=request['input_channel'],output_channel=request['output_channel'],causal_graph=prior)
 # Current public role component adds an explicit descriptive identity grade
 # to old exact mapping rows. All previously recorded semantic/witness fields
 # must still be byte-equivalent; no other differences accepted.
 import copy
 if refinement!=recorded:
  historical=copy.deepcopy(refinement)
  need(all('occurrence_identity_grade' not in m for m in recorded.get('matches',[])),'newer recorded identity grades differ')
  for match in historical.get('matches',[]):match.pop('occurrence_identity_grade',None)
  need(historical==recorded,'exact rederived ordinary role mapping differs beyond known additive identity grade')
 # Same original occurrence IDs and existing justified causal edges, no new
 # edges inferred from raw adjacent trace rows or static flow.
 graph=Graph('ordinary-actual-vm-trace',journal['journal_sha256'],program,checked)
 for n in prior['occurrences']:
  graph.imported({**n,'stream':'actual_vm_trace','identity':{'seq':n['seq']},'label':(n.get('definition')or n['kind'])+' · '+n['kind']})
 for e in prior['edges']:graph.link(e['from'],e['to'],e['kind'],**e['evidence'])
 for x in prior['unknown_links']:graph.note(None,'existing ordinary causal derivation unknown',detail=x)
 g=graph.report(event_stream_complete=prior['trace_event_stream_complete'],trace_omitted_events=prior['omitted_events'],observation_manifest_sha256=msha,actual_core_sha256=journal['lock']['core_sha256'],ordinary_existing_scope=prior['scope'])
 nodes={x['seq']:x['id']for x in g['occurrences']};mapping={}
 for x in refinement['matches']:
  z=x['implementation'];a=nodes[z['activation_seq']];b=nodes[z['return_seq']]
  mapping[x['target_input_occurrence']]=a;mapping[x['target_output_occurrence']]=b
  # Existing ordinary reach and generic stable occurrence path must agree.
  old=causal.reach(prior,z['activation_seq'],z['return_seq']);new=reach_ids(g,a,b);need(old['status']==new['status'],'generic path differs from existing ordinary causal result')
 aligned=alignment.align_case(target,case['id'],doc,approved_target_sha256=request['target_sha256'],provenance=provenance,complete_channels={x['id']for x in target['channels']})
 summary=m['summary']['target'];need(aligned['counts']==summary['counts']and refinement['status']==summary['role_refinement']['status'],'ordinary independent observed roles differ')
 branch=None
 if 'static-actual-branch-alignment.json'in members:
  analysis=member('branch-analysis.json')
  branch=alignment.overlay_branch_prediction(flow,analysis,program=program,checked_sha256=checked,actual_args=doc['args'],entry=journal['entry'],trace=trace,trace_binding=provenance)
  need(branch==member('static-actual-branch-alignment.json'),'actual branch overlay differs from frozen analysis and trace')
 facts={};facts['ordinary_role_refinement']={'status':refinement['status'],'mapped_occurrences':refinement['mapped_occurrences'],'unknown_occurrences':refinement['unknown_occurrences'],'scope':refinement['scope']}
 if branch:facts['static_actual_branch_overlay']={'status':branch['status'],'scope':branch['scope'],'observed':branch['actual_observations_aligned'],'prediction_conflicts':branch['prediction_conflicts'],'analysis_sha256':branch['analysis_sha256'],'scope_limit':'previously frozen static analysis and actual overlay; not derived prediction from observed path'}
 for item in aligned['items']:
  if item.get('occurrence')and item['occurrence']not in mapping:facts[item['channel']]={'kind':'exact root value observation','actual_mapping':'no unique internal occurrence for this role'}
 return g,{'target':target,'goal_pin':{'kind':'externally pinned prior independent policy projection','approved_sha256':sha(target),'authority':target['authority']},'case':case,
 'alignment':aligned,'mappings':mapping,'observed_facts':facts,'actual_projection':doc,'role_refinement':facts['ordinary_role_refinement'],'branch_overlay':branch,
 'existing_public_status':summary['status'],'scope':'ordinary project, exact existing actual role/branch/causal components; not universal proof'}
