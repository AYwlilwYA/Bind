"""Read-only per-root goal selector migration review. Never alters approvals."""
import copy,json,subprocess,tempfile,os
from pathlib import Path
import standard_multi_goal_workflow as multi
import standard_goal_wizard as wizard
from experiments.object_view import need,sha,canon
raw,save,read,command=multi.raw,multi.save,multi.read,multi.command

def register(subs):
 p=subs.add_parser('standard-goal-revision-review',help='review explicit old independent root goals against a newer accepted program; no approval migration')
 for k in ('workspace','old-pin','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True)
 p.add_argument('--trace-limit',type=int,default=16384)
 p.add_argument('--loop-backedges',type=int,default=32)

def endpoint_value(snap,choice):
 import standard_direct_large as direct
 if choice['kind']=='result':return None
 n=choice['node_id'];r=snap['relation_report']['identity_registry']['live'][n]
 return wizard.at(direct.canonical_defs(snap)[r['definition_id']],r['path'])

def map_doc(old,new,oc,nc,doc):
 rows=[];mapped=copy.deepcopy(doc)
 if oc['inputs']!=nc['inputs']:return mapped,[],False
 for ch in mapped['channels']:
  oldc=[a for a in oc['choices']if a['selector']==ch['runtime_leaf']]
  need(len(oldc)==1,'E_STALE','old approved selector not unique')
  a=oldc[0];b=[q for q in nc['choices']if q['kind']==a['kind'] and q['selector']['def_id']==a['selector']['def_id'] and q['expected_type']==a['expected_type'] and (q.get('node_id')==a.get('node_id') if a['kind']=='branch_condition' else q['selector']==a['selector'])]
  row={'channel':ch['id'],'old':a,'new':None,'mapping':'UNKNOWN'}
  if len(b)==1:
   b=b[0];row.update(new=b,mapping='SAME_STABLE_NODE'if a['kind']=='branch_condition'else'SAME_ROOT_RETURN',path_changed=a['selector']!=b['selector'],pc_changed=a.get('pc')!=b.get('pc'),selected_subtree_changed=endpoint_value(old,a)!=endpoint_value(new,b),condition_expression_changed=(endpoint_value(old,a).get('cond')!=endpoint_value(new,b).get('cond'))if a['kind']=='branch_condition'else None)
   ch['runtime_leaf']=copy.deepcopy(b['selector']);ch['endpoint']=copy.deepcopy(b['endpoint'])
  rows.append(row)
 return mapped,rows,all(r['mapping']!='UNKNOWN'for r in rows)

def draw(out,report):
 # Independent target mapping diagram, not runtime causation or approval.
 q=lambda s:json.dumps(str(s),ensure_ascii=False)
 lines=['digraph GoalRevision {','rankdir=LR;','node [shape=box style=rounded];','labelloc=t; label="旧独立目标 → 新程序映射审查（未批准）";']
 for j,(f,r) in enumerate(report.items()):
  lines.append('subgraph cluster_'+str(j)+' {label='+q(f+' · '+r.get('observation_status','UNKNOWN'))+';')
  for k,row in enumerate(r['mapping']):
   a,b=row['old'],row['new'];x=f'o{j}_{k}';y=f'n{j}_{k}'
   def describe(z):
    if z is None:return '未知'
    return row['channel']+' · '+str(z.get('node_id','root return'))+'\n'+str(z['selector'].get('source_path',z['selector']['def_id']))+' · PC '+str(z.get('pc','–'))
   lines.append(x+' [label='+q(describe(a))+'];')
   lines.append(y+' [label='+q(describe(b))+'];')
   color='#be123c'if b is None or row.get('condition_expression_changed') else '#b45309'if row.get('path_changed')or row.get('pc_changed')else'#475569'
   lines.append(x+' -> '+y+' [label='+q(row['mapping'])+';color="'+color+'"];')
  lines.append('}')
 lines.append('}');dp=out/'revision-map.dot';sp=out/'revision-map.svg';dp.write_text('\n'.join(lines)+'\n')
 with tempfile.TemporaryDirectory(prefix='goal-revision-font-')as cache:
  z=subprocess.run(['dot','-Tsvg',str(dp),'-o',str(sp)],capture_output=True,timeout=20,env={**os.environ,'XDG_CACHE_HOME':cache})
 need(z.returncode==0 and sp.is_file(),'E_RENDER','actual revision mapping diagram unavailable')
 return {'svg_sha256':raw(sp),'dot_sha256':raw(dp),'scope':'identity mapping proposal; not causation and not approval'}

def invoke(a,Workspace,exact_config,read_json,cli):
 need(not a.output.exists()and raw(a.request)==a.request_sha256 and 1<=a.trace_limit<=16384 and 1<=a.loop_backedges<=32,'E_INPUT','new output exact request and bounded trace')
 req=read(a.request);need(set(req)=={'schema','contexts','candidates'}and req['schema']=='bind.standard-multi-goal-workflow-v1'and req['candidates']==[],'E_INPUT','explicit prior contexts only; no edits')
 oldpin,newpin=read_json(a.old_pin),read_json(a.pin)
 need(oldpin['store_id']==newpin['store_id'] and oldpin['revision']<newpin['revision'],'E_PIN','same Store strictly newer accepted revision required')
 ws=Workspace(exact_config(a.workspace),write=False);out=a.output;out.mkdir()
 try:
  old,new=ws.read(oldpin,historical=True),ws.read(newpin);tr=multi.scope(ws,old,cli);need(multi.scope(ws,new,cli)==tr,'E_PIN','exact same observer authority')
  need(old['approved_spec_sha']==new['approved_spec_sha'],'E_PIN','original Gate unchanged')
  ot=multi.transports(ws,old['source'],oldpin['revision'],old['gate'],out/'old',tr)
  nt=multi.transports(ws,new['source'],newpin['revision'],new['gate'],out/'new',tr)
  ctx={c['entry']:c for c in req['contexts']};need(len(ctx)==len(req['contexts'])and set(ctx)==set(ot)==set(nt)and 2<=len(ctx)<=8,'E_SCOPE','all roots explicitly provided')
  hashes=[];reports={};plans=[];docs={};total=0
  for j,(f,c) in enumerate(ctx.items()):
   need(set(c)=={'entry','domain','visit_window','store','revision','approved_sha256','origin_preview','origin_preview_sha256','inputs'},'E_INPUT','exact prior root context')
   gp,op=Path(c['store']),Path(c['origin_preview']);need(gp.is_file()and gp.stat().st_size<=64*1024*1024 and raw(op)==c['origin_preview_sha256'] and gp.resolve() not in [x[0].resolve()for x in hashes],'E_PIN','distinct exact independent Store/receipt')
   hashes.extend([(gp,raw(gp)),(op,raw(op))])
   g=wizard.goal_call(cli,['view','--store',gp,'--approved','--revision',c['revision']]);head=wizard.goal_call(cli,['view','--store',gp,'--head'])
   need(head==g['pin']and g['pin']['approved_sha256']==c['approved_sha256']==sha(g['object']),'E_PIN','exact current original approval')
   oc,nc=multi.catalog(old,oldpin,ot[f]),multi.catalog(new,newpin,nt[f]);multi.origin(oc,g,c,oldpin);wizard.same_profile('branch',g['payload'])
   approved={z['input_sha256']:z['id']for z in g['payload']['cases']};need(len(approved)==len(g['payload']['cases'])==len(c['inputs']) and 1<=len(approved)<=16 and len({sha(v['args'])for v in c['inputs']})==len(approved)and all(set(v)=={'case_id','args'} and approved.get(sha(v['args']))==v['case_id']for v in c['inputs']),'E_APPROVAL','exact every prior independently approved input')
   total+=len(approved);need(total<=48,'E_RESOURCE','bounded input catalog')
   doc,rows,ok=map_doc(old,new,oc,nc,g['payload']);reports[f]={'original_goal_pin':g['pin'],'mapping':rows,'status':'MAPPED_REVIEW_REQUIRED'if ok else'UNKNOWN_MAPPING','old_ir_sha256':ot[f]['h'],'new_ir_sha256':nt[f]['h'],'approved_for_new_pin':False}
   if not ok:continue
   wizard.authority_validator('branch',doc);docs[f]=doc
   reports[f]['candidate_document_sha256']=sha(doc);save(out/f'root-{j}-candidate-document.json',doc)
   a.max_states=12000;a.solver_ms=150
   plans.append({'root':f,'cases':[dict(v,prediction=multi.fixed_prediction(nt[f],v['args'],a))for v in c['inputs']]})
  pp=out/'prediction.json';save(pp,plans);ph=raw(pp)
  for j,p in enumerate(plans):
   f=p['root'];rows=[]
   for k,v in enumerate(p['cases']):
    need(raw(pp)==ph,'E_PIN','frozen plan changed')
    r=multi.actual(nt[f],out/f'root-{j}-case-{k}',v['args'],v['prediction']['prediction'],a.trace_limit)
    al=multi.align(nt[f],r,v['args'],docs[f]);rows.append({'case_id':v['case_id'],'alignment_if_explicitly_remapped':al,'actual_status':r['status']})
   reports[f]['review_cases']=rows;reports[f]['observation_status']='CONFLICT'if any(x['alignment_if_explicitly_remapped']['status']=='conflict'for x in rows)else'MATCH_ON_REVIEWED_INPUTS'if all(x['alignment_if_explicitly_remapped']['status']=='observed_match'for x in rows)else'UNKNOWN'
  need(ws.read(oldpin,historical=True)==old and ws.read(newpin)==new and raw(a.request)==a.request_sha256 and all(raw(p)==h for p,h in hashes),'E_STALE','source or independent approval changed during review')
  result={'ok':True,'old_program':oldpin,'new_program':newpin,'original_gate_case_count':len(new['gate']['cases']),'roots':reports,'scope':'read-only mapping proposal, historical approval remains bound to old program; new candidate document NOT approved and not written to GoalStore','approval_granted':False,'publication':'NOT_PUBLISHED','revision_map':draw(out,reports)}
  save(out/'revision-review.json',result);return result,0
 finally:ws.close()
