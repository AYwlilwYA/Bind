"""Complete ordinary final structured outcome, distinct from internal flow.
Original fixed source/independent IR, independent approved GoalStore leaves,
finite explicit original graph planner candidates, original Gate. Read-only."""
from pathlib import Path
from experiments.object_view import need,sha,canon
import standard_ordinary_goal_scope as ordinary
from standard_goal_workflow import raw,save,read,prior
from goal_leaf_profile import selector,validate_common
SCOPE='7bd3fd6a95f71eeef5f737cf5a98b46693ccbe29b32962a9e2d245c07f2bac97'
LEAF='54cdc51fe7298b7c6d03a4934b6d892e2535e802809c74271839cb6184ae6e08'
SCHEMA='bind.standard-structured-root-goal-repair-v1'
def register(subs):
 p=subs.add_parser('standard-structured-root-goal-repair',help='independent complete final ordinary root record leaf observations, optional finite stable graph candidate review; never publishes')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=64);p.add_argument('--budget',type=int,default=2000000)
def goal_views(cli,goals,out=None):
 views={};pins={};sets={}
 for g in goals:
  need(type(g)is dict and set(g)=={'id','store','revision','approved_sha256','args'}and prior.valid_id(g['id'])and g['id']not in views and type(g['args'])is dict and type(g['revision'])is int and g['revision']>0,'E_INPUT','exact explicit independent goal args')
  p=Path(g['store']);need(p.is_file()and p.stat().st_size<=64*1024*1024,'E_RESOURCE','bounded independent GoalStore');h=raw(p)
  a,rc=prior.command(out,'goal-head-'+g['id'],[cli,'goal','view','--store',p,'--head']);b,br=prior.command(out,'goal-approved-'+g['id'],[cli,'goal','view','--store',p,'--approved','--revision',g['revision']])
  need(rc==br==0 and a and b and a.get('ok')and b.get('ok'),'E_TARGET','actual independent goal read failed')
  v=b['value'];d=v['object'];need(v['pin']==a['value']and v['pin']['approved_sha256']==g['approved_sha256']==sha(d)and raw(p)==h,'E_STALE','exact current approved goal changed')
  validate_common(d);need(not d['edges']and 1<=len(d['channels'])<=16 and all(not c['edges']for c in d['cases']),'E_SCOPE','final leaf only, no internal or causal relations')
  for c in d['channels']:
   s=selector(c);need(s and s['schema']=='bind.runtime-leaf-selector-v1'and s['kind']=='return_value'and s['def_id']==d['root_def_id']and s['exit']=='value'and s['value_path'] and c['cardinality']=='one','E_SCOPE','explicit exact final ordinary root field/index leaf only')
   need(all(len(q['observations'][c['id']])==1 and type(q['observations'][c['id']][0]['value'])in (str,int,bool,type(None))for q in d['cases']),'E_SCOPE','closed scalar expected leaf only')
  views[g['id']]=d;pins[g['id']]={'goal_pin':v['pin'],'raw_goal_store_sha256':h}
  k=(str(p.resolve()),g['revision'],g['approved_sha256']);z=sets.setdefault(k,{'want':[c['input_sha256']for c in d['cases']],'have':[]});z['have'].append(sha(g['args']))
 need(all(sorted(z['want'])==sorted(z['have'])and len(set(z['have']))==len(z['have'])for z in sets.values()),'E_SCOPE','every independent approved concrete case required')
 return views,pins
def transport(ws,src,rev,lock,p):
 p.mkdir();core=ws.impl.engine.core;b=ws.impl.engine.lower(src);s=sha(b);h=lock['checked_ir_sha256']
 need(lock['standard_source_sha256']==sha(src)and lock['transport_source_sha256']==s and raw(core)==prior.FIXED,'E_PIN','exact original authority source transport/core')
 sp=save(p/'source.json',b);x,rc=prior.command(p,'translate',[core,'translate',sp,'--expect-source-sha',s,'--revision',rev])
 need(rc==0 and x and x.get('ok')and x['independent_transport_verified']and x['checked_ir_sha256']==h==sha(x['ir']),'E_PIN','exact actual independently checked transport')
 ir=x['ir'];f=ir['functions'][ir['entry']];need(ir['schema']in (1,5)and not ir['imports']and not ir.get('atomic_regions')and not ir.get('constraints')and all(not fn['effect_mask']and not fn['may_pause']and not fn['requires_atomic']for fn in ir['functions'])and f['exits']==['value'],'E_SCOPE','pure ordinary root normal value exit only')
 ip=save(p/'checked-ir.json',ir);y,yr=prior.command(p,'check-ir',[core,'check-ir',ip,'--expect-ir-sha',h,'--revision',rev]);need(yr==0 and y and y.get('ok')and y['checked_ir_sha256']==y['checked_ir_raw_sha256']==h and y['entry']==f['id'] and y['revision']==rev,'E_PIN','independent actual root IR verification')
 rec={**lock,'actual_revision':rev,'entry':f['id'],'core_sha256':raw(core),'checked_functions':len(ir['functions']),'checked_instructions':sum(len(z['code'])for z in ir['functions'])}
 save(p/'transport-receipt.json',rec)
 return {'sp':sp,'ip':ip,'core':core,'h':h,'s':s,'rev':rev,'root':f['id'],'receipt':rec}
def path_leaf(v,path):
 # Final ordinary JSON product/list transport only. Typed Map/Sum/integer
 # inspection wrappers are not silently coerced into ordinary records.
 for k in path:
  if type(v)is dict and (set(v)=={'type','entries'}or set(v)=={'case','value'}or set(v)=={'type','case','value'}or set(v)=={'type','case','payload'}or set(v)=={'type','bits_hex'}):return 'unknown',None
  if type(v)is dict and type(k)is str:
   if k not in v:return 'absent',None
   v=v[k]
  elif type(v)is list and type(k)is int:
   if k>=len(v):return 'absent',None
   v=v[k]
  else:return 'absent',None
 return ('value',v)if type(v)in (str,int,bool,type(None)) else('unknown',None)
def observe(t,g,doc,p,a):
 p.mkdir();args=save(p/'args.json',g['args']);need(doc['root_def_id']==t['root'],'E_SCOPE','exact current approved root')
 cs=[c for c in doc['cases']if c['input_sha256']==sha(g['args'])];need(len(cs)==1,'E_PIN','exact independent input case');case=cs[0]
 x=[]
 for name,file,key,d in [('source',t['sp'],'--expect-source-sha',t['s']),('ir',t['ip'],'--expect-ir-sha',t['h'])]:
  v,rc=prior.command(p,name,[t['core'],'run'if name=='source'else'run-ir',file,key,d,'--args-file',args,'--revision',t['rev'],'--budget',a.budget,'--trace-limit',a.trace_limit])
  if rc or not v or not v.get('ok')or v.get('status')!='returned':return {'goal_id':g['id'],'status':'UNKNOWN','reason':'actual normal return incomplete/refused; no final field inferred','component':name,'code':v.get('code')if v else None}
  need(v['entry']==t['root']and v['revision']==t['rev']and v['checked_ir_sha256']==t['h']and v['input_raw_sha256']==raw(file)and (v['source_sha256']==t['s']if name=='source'else v['checked_ir_raw_sha256']==t['h']),'E_PIN','actual final source/IR identity differs')
  x.append(v)
 need(prior.outcome(x[0])==prior.outcome(x[1])and canon(x[0]['value'])==canon(x[1]['value']),'E_EVIDENCE','actual independent complete source/IR final result differs')
 if type(x[0]['value'])is not dict:return {'goal_id':g['id'],'status':'UNKNOWN','reason':'ordinary root structured result required'}
 rows=[]
 for ch in doc['channels']:
  path=selector(ch)['value_path'];kind,v=path_leaf(x[0]['value'],path);expected=case['observations'][ch['id']][0]['value']
  rows.append({'channel':ch['id'],'value_path':path,'expected':expected,'actual':v,'presence':kind,'status':'UNKNOWN'if kind=='unknown'else'MATCH'if kind=='value'and type(v)is type(expected)and canon(v)==canon(expected)else'CONFLICT'})
 state='UNKNOWN'if any(z['status']=='UNKNOWN'for z in rows)else'CONFLICT'if any(z['status']=='CONFLICT'for z in rows)else'MATCH'
 tr=[{'event_stream_complete':v['trace']['event_stream_complete'],'total_events':v['trace']['total_events'],'retained_events':len(v['trace']['events']),'omitted_events':v['trace']['omitted_events']}for v in x]
 row={'goal_id':g['id'],'status':state,'root':t['root'],'input_sha256':sha(g['args']),'checked_ir_sha256':t['h'],'actual_revision':t['rev'],'actual_source_ir_complete_final_result_equal':True,'actual_final_result_sha256':sha(x[0]['value']),'actual_steps':x[0]['steps'],'internal_trace':tr,'scope':'complete final structured ordinary result only; no internal event or causal alignment claimed','observations':rows}
 save(p/'final-leaves.json',row);return row
def family(req):
 z=req['candidates'];need(type(z)is list and len(z)<=4 and all(type(x)is dict and set(x)=={'id','edit'}and prior.valid_id(x['id'])and type(x['edit'])is dict for x in z),'E_INPUT','bounded exact explicit candidate family')
 need(len({x['id']for x in z})==len(z)and len({sha(x['edit'])for x in z})==len(z),'E_INPUT','distinct explicit candidate family')
 anchors=[]
 for c in z:
  need(set(c)=={'id','edit'} and prior.valid_id(c['id'])and type(c['edit'])is dict,'E_INPUT','explicit finite candidate')
  e=c['edit'];op=e.get('op')
  if op=='standard_statement_insert_v1':
   need(set(e)=={'op','block_id','old_block_sha','previous_statement_id','next_statement_id','statement'},'E_INPUT','exact stable insertion anchor')
   anchors.append((op,e['block_id'],e['old_block_sha'],e['previous_statement_id'],e['next_statement_id']))
  elif op=='standard_replace_leaf_v1':
   need(set(e)=={'op','node_id','old_node_sha','value'},'E_INPUT','exact stable leaf fingerprint')
   anchors.append((op,e['node_id'],e['old_node_sha']))
  else:need(False,'E_SCOPE','initial explicit stable statement insertion or leaf replacement only')
 need(len(set(anchors))<=1,'E_SCOPE','one exact stable candidate edit site only')
 return z
def invoke(a,Workspace,exact_config,read_json,cli):
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')==ordinary.GRAPH,'E_SCOPE','exact current ordinary GraphMove only')
 from goal_leaf_profile import __file__ as lf
 need(raw(ordinary.__file__)==SCOPE and raw(lf)==LEAF,'E_ENGINE','exact original authority/goal schema')
 need(1<=a.trace_limit<=16384 and 1<=a.budget<=4000000,'E_RESOURCE','bounded trace/run budget')
 req=read_json(a.request);rh=raw(a.request);need(type(req)is dict and set(req)=={'schema','goals','candidates'}and req['schema']==SCHEMA and rh==a.request_sha256 and type(req['goals'])is list and 1<=len(req['goals'])<=8,'E_INPUT','exact explicit independent outcome request')
 choices=family(req);need((len(choices)+1)*len(req['goals'])<=24,'E_RESOURCE','bounded actual complete outcome cases')
 need(not a.output.exists(),'E_OUTPUT','new private evidence directory');out=a.output;out.mkdir();ws=Workspace(cfg,write=False)
 try:
  import standard_direct_large as direct
  pin=read_json(a.pin);snap=ws.read(pin);sc=ordinary.verify(ws,snap);src=snap['source'];g=snap['gate'];reg=snap['relation_report']['identity_registry'];pr=direct.wire_from_direct(src)[1]
  views,gpins=goal_views(cli,req['goals'],out);policy=snap['approved_spec_sha']
  lock={'standard_source_sha256':sha(src),'transport_source_sha256':g['transport_source_sha256'],'checked_ir_sha256':g['checked']['checked_ir_sha256']}
  t=transport(ws,src,pin['revision'],lock,out/'accepted',)
  need(all(d['root_def_id']==t['root']for d in views.values()),'E_SCOPE','independent target root differs')
  # Independently approved concrete inputs/expected final fields may extend
  # original numeric Gate; they NEVER replace it or get applied as new policy.
  plan=save(out/'explicit-approved-family-before-observation.json',{'program':pin,'request_sha256':rh,'approved_goal_pins':gpins,'choices':choices,'goal_inputs':[{'id':z['id'],'args_sha256':sha(z['args'])}for z in req['goals']]});ph=raw(plan)
  bdir=out/'baseline';bdir.mkdir();baseline=[]
  for q in req['goals']:
   need(raw(plan)==ph,'E_PIN','explicit candidate/independent goal family changed')
   baseline.append(observe(t,q,views[q['id']],bdir/q['id'],a))
  rows=[]
  if any(x['status']=='CONFLICT'for x in baseline)and all(x['status']in ('MATCH','CONFLICT')for x in baseline):
   for c in choices:
    z={'id':c['id'],'edit':c['edit'],'status':'UNKNOWN','observations':[]};p=out/('candidate-'+c['id']);p.mkdir()
    try:
     need(raw(plan)==ph,'E_PIN','explicit frozen family changed')
     b,prep,pv=ws.impl.profile.plan(snap,c['edit']);ws.impl.profile.require_ready(pv,pv['preview_token'])
     need(set(reg['live'])<=set(pv['identity_registry']['live'])and sha(direct.wire_from_direct(b)[1])==sha(pr),'E_GATE','existing stable identities/ports must be retained')
     save(p/'preview.json',pv);lock={'standard_source_sha256':sha(b),'transport_source_sha256':prep['transport_source_sha256'],'checked_ir_sha256':prep['check']['checked_ir_sha256']};tr=transport(ws,b,pin['revision']+1,lock,p/'prepared')
     need(tr['root']==t['root'],'E_SCOPE','candidate root changed');gt,_=ws.impl.profile.validate(snap,b,prep,pv);save(p/'actual-gate.json',gt)
     need(gt['status']=='tested'and gt['spec_sha']==policy and gt['program_sha']==sha(b)and gt['checked']['checked_ir_sha256']==tr['h']and len(gt['cases'])==len(g['cases']),'E_GATE','exact entire original independent Gate differs')
     ad=p/'actual';ad.mkdir()
     for q in req['goals']:z['observations'].append(observe(tr,q,views[q['id']],ad/q['id'],a))
     ss=[q['status']for q in z['observations']];z.update(status='UNKNOWN'if'UNKNOWN'in ss else'CONFLICT'if'CONFLICT'in ss else'MATCH',candidate_source_sha256=sha(b),original_gate_cases=len(gt['cases']),original_gate_status=gt['status'],allocated_node_ids=pv['change'].get('allocated_node_ids',[]),preserved_original_node_count=len(reg['live']))
    except Exception as e:
     if not hasattr(e,'code'):raise
     z.update(status='REFUSED'if e.code in ('E_TYPE','E_REF','E_MATCH','E_VALIDATOR')else'UNKNOWN',code=e.code,reason=str(e))
    rows.append(z)
  w=[z for z in rows if z['status']=='MATCH'];st='CONFLICT'if any(z['status']=='CONFLICT'for z in baseline)and all(z['status']in ('MATCH','CONFLICT')for z in baseline)else'MATCH'if all(z['status']=='MATCH'for z in baseline)else'UNKNOWN'
  result={'ok':True,'schema':'bind.standard-structured-root-goal-repair-report-v1','program':pin,'approved_goal_pins':gpins,'approved_policy_sha256':policy,'original_transport':t['receipt'],'baseline_status':st,'baseline':baseline,'candidates':rows,'status':'VERIFIED_STRUCTURED_ROOT_OUTCOME'if st=='MATCH'else'VERIFIED_STRUCTURED_ROOT_CONFLICT'if st=='CONFLICT'and not choices else'UNKNOWN','proposal':None,'publication':'NOT_PUBLISHED','approval_granted':False,'scope':'actual normal final structured root outputs only; independent finite approved case set; no full internal flow or global behavior claim'}
  if st=='CONFLICT'and len(w)==1 and len(rows)==len(choices)and all(z['status']in ('MATCH','CONFLICT','REFUSED')for z in rows):result.update(status='VERIFIED_UNIQUE_STRUCTURED_ROOT_REPAIR_DRAFT',proposal=w[0])
  need(ws.read(pin)==snap and ordinary.verify(ws,snap)==sc and goal_views(cli,req['goals'])[1]==gpins and raw(a.request)==rh and raw(plan)==ph,'E_STALE','original authority or independent approval changed')
  save(out/'standard-structured-root-goal-repair.json',result);return result,0
 finally:ws.close()
