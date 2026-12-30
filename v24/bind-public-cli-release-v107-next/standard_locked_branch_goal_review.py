"""Independent finite branch-decision goals for exact ordinary locked project.
Uses original fixed actual source/IR trace and verified lifecycle, distinguishes
complete event sequence from actual complete per-site counters. Not a solver."""
from pathlib import Path
import tempfile,collections
from experiments.object_view import need,sha,canon
import standard_locked_workflow_goal_review as review
from standard_locked_workflow_goal_review import raw,save,read,prior,locked
from goal_leaf_profile import selector,validate_common
PROFILE=review.PROFILE
SCHEMA='bind.standard-locked-branch-goal-review-v1'
REVIEW='56e6ab6274c0f81d364ad990bc9fafab52e1a556c87592cadbfcd4207c959e21'
def register(subs):
 p=subs.add_parser('standard-locked-branch-goal-review',help='independently approved exact finite branch observations on pure locked projects; distinguish ordered trace and per-site counts')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=16384);p.add_argument('--budget',type=int,default=4000000)

def goal_views(cli,goals,out=None):
 views={};pins={};sets={}
 for g in goals:
  need(type(g)is dict and set(g)=={'id','store','revision','approved_sha256','args'}and prior.valid_id(g['id'])and g['id']not in views and type(g['revision'])is int and g['revision']>0 and type(g['args'])is dict,'E_INPUT','exact independent goal case')
  p=Path(g['store']);need(p.is_file()and p.stat().st_size<=64*1024*1024,'E_RESOURCE','bounded GoalStore');h=raw(p)
  a,rc=prior.command(out,'goal-head-'+g['id'],[cli,'goal','view','--store',p,'--head']);b,br=prior.command(out,'goal-approved-'+g['id'],[cli,'goal','view','--store',p,'--approved','--revision',g['revision']])
  need(rc==br==0 and a and b and a.get('ok')and b.get('ok'),'E_TARGET','independent GoalStore read failed')
  v=b['value'];d=v['object'];need(v['pin']==a['value']and v['pin']['approved_sha256']==g['approved_sha256']==sha(d)and raw(p)==h,'E_STALE','exact current approved independent target changed')
  validate_common(d);need(d['interface']is None and not d['edges']and all(not c['edges']for c in d['cases'])and 1<=len(d['channels'])<=16,'E_SCOPE','exact finite individual branch sequence only; no cross-channel relation inference')
  for c in d['channels']:
   s=selector(c);need(s and s['schema']=='bind.runtime-leaf-selector-v1'and s['kind']=='branch_condition'and c['cardinality']=='sequence'and c['role_paths']==[]and all(all(type(w['value'])is bool for w in q['observations'][c['id']])for q in d['cases']),'E_SCOPE','explicit finite Bool branch channel only')
  views[g['id']]=d;pins[g['id']]={'goal_pin':v['pin'],'raw_goal_store_sha256':h}
  k=(str(p.resolve()),g['revision'],g['approved_sha256']);q=sets.setdefault(k,{'want':[c['input_sha256']for c in d['cases']],'have':[]});q['have'].append(sha(g['args']))
 need(all(sorted(z['want'])==sorted(z['have'])and len(set(z['have']))==len(z['have'])for z in sets.values()),'E_SCOPE','all approved concrete cases required')
 return views,pins

def status(xs):return 'UNKNOWN'if not xs or'UNKNOWN'in xs else'CONFLICT'if'CONFLICT'in xs else'MATCH'

def counts(ir,tr,steps):
 # Fixed VM carries exact whole-run per-site branch counts separate from
 # retained event stream. Verify all checked branch sites and actual successors.
 sites={(f['id'],i['pc'],i['path']):i for f in ir['functions']for i in f['code']if i['op']=='jump_false'}
 need(tr['program_identity_mismatches']==0,'E_EVIDENCE','actual branch coverage program identity mismatch')
 rows=tr['branches'];need(type(rows)is list and tr['branch_sites']==len(sites)and tr['branch_sites_omitted']==len(sites)-len(rows),'E_EVIDENCE','actual branch site count differs from checked IR')
 out={}
 for r in rows:
  k=(r['definition'],r['pc'],r['path']);i=sites.get(k)
  need(i and k not in out and r['true_successor_pc']==i['pc']+1 and r['false_successor_pc']==i['a']and all(type(r[z])is int and r[z]>=0 for z in ('true_count','false_count')),'E_EVIDENCE','invalid actual branch coverage row')
  out[k]=r
 need(sum(r['true_count']+r['false_count']for r in out.values())<=steps,'E_EVIDENCE','actual branch count exceeds logical execution steps')
 complete=tr['coverage_complete'] is True and tr['branch_sites_omitted']==0 and tr['coverage_dropped']==0 and len(out)==len(sites)
 return sites,out,complete

def observe(t,reg,g,doc,p,a):
 p.mkdir();args=save(p/'args.json',g['args']);need(doc['root_def_id']==t['root'],'E_SCOPE','exact approved root')
 c=[x for x in doc['cases']if x['input_sha256']==sha(g['args'])];need(len(c)==1,'E_PIN','exact approved input');case=c[0];xs=[]
 for name,file,key,d in [('source',t['sp'],'--expect-source-sha',t['s']),('ir',t['ip'],'--expect-ir-sha',t['h'])]:
  v,rc=prior.command(None,name,[t['core'],'run'if name=='source'else'run-ir',file,key,d,'--args-file',args,'--revision',t['rev'],'--budget',a.budget,'--trace-limit',a.trace_limit])
  if rc or not v or not v.get('ok')or v.get('status')!='returned':return {'goal_id':g['id'],'status':'UNKNOWN','count_status':'UNKNOWN','reason':'actual normal return absent','component':name,'code':v.get('code')if v else None}
  need(v['entry']==t['root']and v['revision']==t['rev']and v['checked_ir_sha256']==t['h']and v['input_raw_sha256']==raw(file)and (v['source_sha256']==t['s']if name=='source'else v['checked_ir_raw_sha256']==t['h'])and v['trace']['program'].get('source_sha256'if name=='source'else'checked_ir_sha256')==d,'E_PIN','actual exact source/IR transport differs')
  xs.append(v)
 x,y=xs;need(prior.outcome(x)==prior.outcome(y)and {k:v for k,v in x['trace'].items()if k!='program'}=={k:v for k,v in y['trace'].items()if k!='program'},'E_EVIDENCE','actual source/IR outcomes or retained evidence differ')
 proof=[review.lifecycle(t,v,a.trace_limit)for v in xs];complete=all(v is not None for v in proof);tr=x['trace']
 sites,stat,counts_complete=counts(t['ir'],tr,x['steps']);need(counts(t['ir'],y['trace'],y['steps'])==(sites,stat,counts_complete),'E_EVIDENCE','independent source/IR branch count differs')
 seen=collections.defaultdict(list)
 for e in tr['events']:
  if e['kind']!='branch':continue
  k=(e['definition'],e['pc'],e['path']);i=sites.get(k);need(i and type(e['condition'])is bool and e['successor_pc']==(i['pc']+1 if e['condition']else i['a'])and e['program_revision']==t['rev'],'E_EVIDENCE','retained branch event not checked exact site/successor')
  seen[k].append({'seq':e['seq'],'context':e['context'],'condition':e['condition'],'successor_pc':e['successor_pc']})
 for k,events in seen.items():
  r=stat.get(k)
  if r:
   for val,field in [(True,'true_count'),(False,'false_count')]:need(sum(q['condition']==val for q in events)<=r[field] and (not complete or sum(q['condition']==val for q in events)==r[field]),'E_EVIDENCE','observed branch counts inconsistent')
 ds=t['defs'];rows=[]
 for ch in doc['channels']:
  s=selector(ch);opts=[k for k in sites if k[0]==s['def_id']and k[2]==s['source_path']];want=[q['value']for q in case['observations'][ch['id']]]
  matched=[(i,r)for i,r in reg['live'].items()if r['kind']=='stmt'and r['definition_id']==s['def_id']and prior.path_text(r['definition_id'],r['path'])==s['source_path']]
  if len(opts)!=1 or len(matched)!=1 or review.at(ds[s['def_id']],matched[0][1]['path']).get('op')!='activate':
   rows.append({'channel':ch['id'],'selector':s,'status':'UNKNOWN','count_status':'UNKNOWN','reason':'exact checked branch and stable activation statement absent or ambiguous'});continue
  k=opts[0];cid,loc=matched[0];ev=seen[k];have=[v['condition']for v in ev];r=stat.get(k);expected_counts={'true':sum(want),'false':len(want)-sum(want)};actual_counts={'true':r['true_count'],'false':r['false_count']}if r else None
  if complete and counts_complete:need(len(have)==sum(actual_counts.values()),'E_EVIDENCE','complete retained branch sequence cardinality differs from counters')
  count_status='UNKNOWN'if not counts_complete or not r else'MATCH'if actual_counts==expected_counts else'CONFLICT'
  seq_status='UNKNOWN'if not complete else'MATCH'if have==want else'CONFLICT'
  rows.append({'channel':ch['id'],'selector':s,'stable_branch_node_id':cid,'branch_node_sha256':sha(review.at(ds[s['def_id']],loc['path'])),'checked_pc':k[1],'true_successor_pc':sites[k]['pc']+1,'false_successor_pc':sites[k]['a'],'expected':want,'actual_retained_events':ev,'status':seq_status,'count_status':count_status,'expected_counts':expected_counts,'actual_counts':actual_counts,'counter_scope':'whole actual run exact checked site'if counts_complete else'unknown omitted branch counter'})
 z={'goal_id':g['id'],'status':status([r['status']for r in rows]),'count_status':status([r['count_status']for r in rows]),'actual_source_ir_agreement':True,'complete_event_stream':complete,'complete_branch_counts':counts_complete,'retained_events':len(tr['events']),'total_events':tr['total_events'],'actual_source_trace_sha256':sha(x['trace']),'actual_ir_trace_sha256':sha(y['trace']),'actual_final_result_sha256':sha(x['value']),'checked_ir_sha256':t['h'],'actual_revision':t['rev'],'observations':rows,'scope':'complete selected branch event sequence when available; whole-run per-site count only when separately complete, never substitutes for order; not symbolic prediction or global reachability'}
 save(p/'branch-goal-observations.json',z);return z

def invoke(a,Workspace,exact_config,read_json,cli):
 need(raw(review.__file__)==REVIEW and raw(locked.__file__)==review.PIN,'E_ENGINE','exact existing locked workflow and typed result components')
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')==PROFILE,'E_SCOPE','exact pure locked ordinary project only')
 need(1<=a.trace_limit<=16384 and 1<=a.budget<=5000000,'E_RESOURCE','bounded actual proof')
 req=read_json(a.request);rh=raw(a.request);need(type(req)is dict and set(req)=={'schema','goals'}and req['schema']==SCHEMA and rh==a.request_sha256 and type(req['goals'])is list and 1<=len(req['goals'])<=8,'E_INPUT','exact finite independent branch target request')
 need(not a.output.exists(),'E_OUTPUT','new private evidence directory');out=a.output;out.mkdir();ws=Workspace(cfg,write=False)
 try:
  pin=read_json(a.pin);snap=ws.read(pin);sc=locked.scope(ws,snap);src=snap['source'];reg=snap['relation_report']['identity_registry'];g=snap['gate'];views,pins=goal_views(cli,req['goals'],out)
  approved={(x['entry'],sha(x['args']))for x in ws.impl.policy.doc['cases']};need(all((views[x['id']]['root_def_id'],sha(x['args']))in approved for x in req['goals']),'E_SCOPE','all independent inputs must be original Gate cases')
  pp=save(out/'explicit-branch-target-before-actual.json',{'program':pin,'request_sha256':rh,'approved_goal_pins':pins,'original_policy_sha256':g['spec_sha']});ph=raw(pp)
  with tempfile.TemporaryDirectory(prefix='bind-locked-branch-transport-',dir=out)as td:
   t=review.transport(ws,src,pin['revision'],{'standard_source_sha256':sha(src),'transport_source_sha256':g['transport_source_sha256'],'checked_ir_sha256':g['checked']['checked_ir_sha256']},Path(td)/'transport',reg)
   rows=[]
   for q in req['goals']:
    need(raw(pp)==ph,'E_PIN','frozen independent goals changed');rows.append(observe(t,reg,q,views[q['id']],out/q['id'],a))
   transport=t['receipt']
  need(ws.read(pin)==snap and locked.scope(ws,snap)==sc and goal_views(cli,req['goals'])[1]==pins and raw(a.request)==rh and raw(pp)==ph,'E_STALE','original authority or independent approval changed')
  r={'ok':True,'schema':'bind.standard-locked-branch-goal-review-report-v1','program':pin,'status':status([x['status']for x in rows]),'count_status':status([x['count_status']for x in rows]),'approved_goal_pins':pins,'original_transport':transport,'original_policy_sha256':sc['approved_policy_sha256'],'original_lock_provenance_sha256':sc['original_lock_provenance_sha256'],'cases':rows,'publication':'NOT_PUBLISHED','scope':'finite independent branch expectations compared to actual fixed source/checked IR; complete retained sequences separate from complete actual branch counts; no inferred new input or global reachability'}
  save(out/'standard-locked-branch-goal-review.json',r);return r,0
 finally:ws.close()
