"""Exact ordinary GraphMove facade. Existing wizard/repair own all semantics.
No auto-authoring, approval, edit, or execution of a printed next command.
"""
from pathlib import Path
from types import SimpleNamespace
import os,stat,json,hashlib,math
from experiments.object_view import Error,need,sha,canon
from standard_goal_workflow import raw,save
import standard_ordinary_goal_scope as scope
import standard_goal_wizard as wizard
import standard_graph_order_goal_repair as order
import standard_multi_data_workflow_goal_alignment as align
PINS={'scope':'7bd3fd6a95f71eeef5f737cf5a98b46693ccbe29b32962a9e2d245c07f2bac97',
      'wizard':'d7de9d0ae15b8f9aa48fe530fdc3d1752cdb8ca67d65b66acac3ac93bdfb5be7',
      'order':'7a7e46f1c0a8c764ef7798f3fd40028021846b9fc7fc10e675fc7e406ebb4420',
      'align':'ef6e913fb54311ab9cb2f428083082a486fb758474f0d93cbd0e13bbbde79e04'}
SCHEMA='bind.ordinary-goal-binding-v1'
BRANCH_SHA='83ce93d960444efdfddd0d6814804ced6af21c3b9a6cdb2c2586d5530fc1698a'
def fail_pairs(xs):
 d={}
 for k,v in xs:
  need(k not in d,'E_INPUT','duplicate JSON key');d[k]=v
 return d
def bad_number(_):raise Error('E_INPUT','nonfinite JSON')
def finite_float(x):
 v=float(x);need(math.isfinite(v),'E_INPUT','nonfinite JSON');return v
def shape(x,names):need(type(x)is dict and set(x)==set(names),'E_INPUT','exact ordinary goal binding/request fields')
def pin_shape(x):
 need(type(x)is dict and set(x)=={'store_id','revision','snapshot_sha256','source_sha256','source_schema'},'E_PIN','exact ordinary ProgramPin fields required')
 need(type(x['store_id'])is str and 0<len(x['store_id'])<=128 and type(x['revision'])is int and x['revision']>0 and x['source_schema']=='bind-standard-bundle-v0.1' and all(type(x[k])is str and len(x[k])==64 and all(c in '0123456789abcdef' for c in x[k])for k in ('snapshot_sha256','source_sha256')),'E_PIN','exact typed ordinary ProgramPin')
def identity(s):return (s.st_dev,s.st_ino,s.st_size,s.st_mode,s.st_mtime_ns,s.st_ctime_ns)
def capture(path,cap=128*1024,parse=True):
 p=Path(path);need(p.is_absolute()and p.resolve()==p,'E_INPUT','explicit canonical regular local file path')
 try:
  fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
  with os.fdopen(fd,'rb')as f:
   s=os.fstat(f.fileno());need(stat.S_ISREG(s.st_mode)and s.st_size<=cap,'E_RESOURCE','bounded regular input')
   b=f.read(cap+1);s2=os.fstat(f.fileno())
  need(len(b)==s.st_size and identity(s)==identity(s2)==identity(p.stat(follow_symlinks=False)),'E_STALE','captured local input changed')
 except OSError as e:raise Error('E_INPUT','cannot capture explicit local file')from e
 digest=hashlib.sha256(b).hexdigest()
 try:v=json.loads(b,object_pairs_hook=fail_pairs,parse_constant=bad_number,parse_float=finite_float)if parse else None
 except (ValueError,UnicodeError,RecursionError)as e:raise Error('E_INPUT','invalid bounded JSON')from e
 return {'path':p,'identity':identity(s),'sha':digest,'doc':v,'cap':cap,'parse':parse}
def output_identity(path):
 p=Path(path).absolute();s=p.stat(follow_symlinks=False)
 need(p.resolve()==p and stat.S_ISDIR(s.st_mode),'E_STALE','canonical private output directory changed')
 return (s.st_dev,s.st_ino,s.st_mode)
def new_output(path):
 p=Path(path).absolute();need(p.parent.resolve()==p.parent and p.parent.is_dir()and not os.path.lexists(p),'E_OUTPUT','new canonical private output only');p.mkdir(mode=0o700)
 return output_identity(p)
def sqlite_stamp(path):
 p=Path(path);need(p.is_absolute()and p.resolve()==p,'E_INPUT','canonical SQLite identity path')
 def stamp(q,required=False):
  try:s=q.stat(follow_symlinks=False)
  except FileNotFoundError:
   need(not required,'E_STALE','SQLite main file vanished');return None
  need(stat.S_ISREG(s.st_mode),'E_STALE','SQLite authority is not a regular file')
  return identity(s)
 # SHM is synchronization metadata and may change during read-only reads;
 # main/WAL/journal are authoritative file identity indicators.
 return (stamp(p,True),stamp(Path(str(p)+'-wal')),stamp(Path(str(p)+'-journal')))
def capture_store(path):
 before=sqlite_stamp(path);need(before[1:] == (None,None),'E_STALE','independent GoalStore WAL/journal exists; refuse legacy logical read without recovery or checkpoint')
 x=capture(path,64*1024*1024,False)
 need(sqlite_stamp(path)==before,'E_STALE','SQLite authority changed during capture')
 x['sqlite_stamp']=before;return x
def same(x):
 y=capture_store(x['path'])if 'sqlite_stamp'in x else capture(x['path'],x['cap'],x['parse'])
 need(y==x,'E_STALE','explicit local evidence changed')
def capture_input(p,*a,**kw):return capture(Path(p).absolute(),*a,**kw)
def bind_goal(a,pcs,entry,cli):
 b=capture_input(a.goal_binding);x=b['doc'];shape(x,('schema','profile','store','approved_receipt','origin_preview'))
 need(x['schema']==SCHEMA and x['profile'] in ('typed-match','branch')and all(type(x[k])is str for k in ('store','approved_receipt','origin_preview')),'E_INPUT','existing wizard target only')
 ap=capture(x['approved_receipt']);origin=capture(x['origin_preview']);store=capture_store(x['store'])
 q=ap['doc'];need(type(q)is dict and q.get('ok')is True and q.get('goal_operation')=='approve'and type(q.get('value'))is dict,'E_TARGET','explicit existing actual approval receipt required')
 ref=q['value'];need(type(ref.get('approved_revision'))is int and ref['approved_revision']>0 and type(ref.get('approved_sha256'))is str,'E_TARGET','existing approved target pin')
 same(store);head=wizard.goal_call(cli,['view','--store',store['path'],'--head']);same(store)
 v=wizard.goal_call(cli,['view','--store',store['path'],'--approved','--revision',ref['approved_revision']]);same(store)
 need(head==v['pin']==ref and ref['approved_sha256']==sha(v['object']),'E_PIN','actual current independent target differs from explicit receipt')
 doc=v['object'];wizard.same_profile(x['profile'],v['payload']);need(doc['root_def_id']==entry,'E_SCOPE','independent root differs')
 o=origin['doc'];need(type(o)is dict and type(o.get('goal_head'))is dict and o.get('schema')=='bind.standard-goal-wizard-preview-v1'and o.get('status')=='VALIDATED_UNAPPROVED_TARGET'and o.get('execution_performed')is False and o.get('approval_granted')is False and o.get('preview_sha256')==sha({k:v for k,v in o.items()if k!='preview_sha256'})and o.get('document_sha256')==sha(v['payload']) and o.get('document')==v['payload']and o.get('profile')==x['profile']and o.get('goal_head',{}).get('store_id')==head['store_id'],'E_PIN','explicit origin receipt must bind exactly approved payload and Store')
 pin_shape(o.get('program'))
 matched={i:[q['id']for q in doc['cases']if q['input_sha256']==sha(c['args'])]for i,c in pcs.items()}
 refs=(b,ap,origin,store)
 for y in refs:same(y)
 return x,ref,v,matched,refs
def unknown(reason):return {'status':'UNKNOWN','reason':reason}
def evidence_tree(path):
 # Capture raw evidence without persisting another copy. Post-run receipt
 # bound, not a promise about legacy tool's transient peak disk usage.
 p=Path(path).absolute();need(p.resolve()==p and p.is_dir(),'E_EVIDENCE','canonical delegated evidence directory')
 entries=sorted(p.rglob('*'));need(len(entries)<=1024,'E_RESOURCE','bounded coverage evidence inventory')
 allocated=p.stat().st_blocks*512;files=[]
 for q in entries:
  st=q.stat(follow_symlinks=False);need(stat.S_ISREG(st.st_mode)or stat.S_ISDIR(st.st_mode),'E_EVIDENCE','regular coverage evidence only')
  allocated+=st.st_blocks*512
  need(allocated<=5*1024*1024,'E_RESOURCE','coverage evidence exceeds bounded receipt size')
  if stat.S_ISREG(st.st_mode):files.append(capture(q,4*1024*1024,False))
 return files
def coverage_result(a,out,pcs,pin,g,ref,rs,d,limit,matched,goal):
 # Original branch tool is sole model/observer. This is a projection and
 # exact binding check of saved receipts, not a second evaluator.
 records={}
 for n in ('coverage.json','catalog-prediction.json','approved-actual.json','gap-prediction.json','graph-goal-origin-binding.json'):
  records[n]=capture((out/n).absolute(),4*1024*1024)
 r=records['coverage.json']['doc'];cat=records['catalog-prediction.json']['doc'];obs=records['approved-actual.json']['doc'];gap=records['gap-prediction.json']['doc'];origin=records['graph-goal-origin-binding.json']['doc']
 need(type(r)is dict and r.get('ok')is True and r.get('program')==pin and r.get('approved_policy_sha256')==g['spec_sha']and r.get('checked_ir_sha256')==g['checked']['checked_ir_sha256']and r.get('approved_cases_count')==len(pcs)and r.get('explicit_repair') is None,'E_EVIDENCE','exact current original coverage result')
 need(type(cat)is dict and cat.get('program')==pin and cat.get('approved_policy_sha256')==g['spec_sha']and cat.get('checked_ir_sha256')==r['checked_ir_sha256']and cat.get('independent_goal_sha256')==ref['approved_sha256']and cat.get('independent_goal_store_raw_sha256')==rs[3]['sha'],'E_EVIDENCE','exact original catalog prediction')
 need(type(gap)is dict and gap.get('program')==pin and gap.get('catalog_prediction_sha256')==records['catalog-prediction.json']['sha']and gap.get('request_sha256')==d['sha']and gap.get('approved_policy_sha256')==g['spec_sha']and gap.get('independent_goal_sha256')==ref['approved_sha256']and gap.get('independent_goal_store_raw_sha256')==rs[3]['sha']and gap.get('domain_cardinality_decimal')==r.get('domain_cardinality_decimal'),'E_EVIDENCE','exact original gap prediction/domain')
 need(type(origin)is dict and origin.get('current_program')==pin and origin.get('approved_target_sha256')==ref['approved_sha256']and origin.get('preview_raw_sha256')==rs[2]['sha']and type(origin.get('selected_endpoints'))is list,'E_EVIDENCE','exact stable independent goal origin')
 rows=cat.get('rows');need(type(rows)is list and type(obs)is list and len(rows)==len(obs)==len(pcs),'E_EVIDENCE','exact full original case order')
 goal_status=[];actual_cases=[]
 for i,x,y in zip(pcs,rows,obs):
  c=pcs[i]
  need(type(x)is dict and type(y)is dict and x.get('id')==y.get('id')==i and 'prediction'in x and canon(x.get('args'))==canon(c['args'])and canon(x.get('expected'))==canon(c['expected']),'E_EVIDENCE','original case input or expected differs')
  pred=x['prediction'] is not None;st=y.get('status');need(st in ('VERIFIED_COMPLETE','UNKNOWN'),'E_EVIDENCE','original exact actual status')
  if st=='VERIFIED_COMPLETE':need(pred and 'actual_value'in y and canon(y['actual_value'])==canon(c['expected']),'E_EVIDENCE','original actual case result')
  ig=y.get('independent_goal');need(type(ig)is dict and ig.get('status')in ('observed_match','conflict','unknown'),'E_EVIDENCE','original independent goal status')
  gs=ig['status'];need(st=='VERIFIED_COMPLETE' or gs=='unknown','E_EVIDENCE','unverified case cannot assert target truth')
  if gs!='unknown':need(len(matched.get(i,[]))==1 and ig.get('case_id')==matched[i][0]and ig.get('target_sha256')==ref['approved_sha256']and ig.get('checked_ir_sha256')==r['checked_ir_sha256'],'E_EVIDENCE','exact independently approved input and goal scope')
  goal_status.append(gs);actual_cases.append({'id':i,'prediction':'MODEL_PREDICTED'if pred else'UNKNOWN','actual':st,'independent_target':gs,'actual_steps':y.get('actual_steps')})
 counts={x:sum(y['actual']==x for y in actual_cases)for x in ('VERIFIED_COMPLETE','UNKNOWN')}
 need(counts['VERIFIED_COMPLETE']==r.get('approved_actual_verified')and r.get('status')==('VERIFIED_ANALYSIS'if counts['VERIFIED_COMPLETE']else'UNKNOWN'),'E_EVIDENCE','actual case count/status')
 objectives=cat.get('derived_objectives');covered=r.get('coverage')
 need(type(objectives)is list and type(covered)is list and len(objectives)==len(covered)<=2048 and all(type(x)is dict and type(x.get('id'))is str for x in objectives+covered)and len({x['id']for x in objectives})==len(objectives)and len({x['id']for x in covered})==len(covered),'E_EVIDENCE','bounded unique objective identities')
 by={x['id']:x for x in objectives}
 need(all(x['id']in by and {k:v for k,v in x.items()if k!='status'}==by[x['id']] and x.get('status')in ('APPROVED_CATALOG_OBSERVED','NEW_INPUT_VERIFIED_UNAPPROVED','UNKNOWN')for x in covered),'E_EVIDENCE','frozen exact objective identity')
 cov={x:sum(y['status']==x for y in covered)for x in ('APPROVED_CATALOG_OBSERVED','NEW_INPUT_VERIFIED_UNAPPROVED','UNKNOWN')}
 need((cov['APPROVED_CATALOG_OBSERVED'],cov['NEW_INPUT_VERIFIED_UNAPPROVED'],cov['UNKNOWN'])==(r.get('catalog_covered'),r.get('newly_observed'),r.get('unknown')),'E_EVIDENCE','original coverage counts')
 searches=gap.get('searches');witnesses=r.get('witnesses')
 need(type(searches)is list and type(witnesses)is list and 0<=len(witnesses)<=len(searches)<=limit and len(searches)==r.get('searches'),'E_EVIDENCE','explicit bounded actual witness family')
 ws=[]
 for x in witnesses:
  need(type(x)is dict and type(x.get('actual'))is dict and type(x.get('target'))is dict and any(type(z)is dict and z.get('prediction') is not None and canon(z.get('args'))==canon(x.get('input'))and z.get('objective')==x['target']for z in searches),'E_EVIDENCE','witness must belong to original frozen predicted search')
  q=x['actual'];ig=x.get('independent_goal')
  need(q.get('status')in ('VERIFIED_COMPLETE','UNKNOWN') and type(ig)is dict and ig.get('status')in ('observed_match','conflict','unknown'),'E_EVIDENCE','original observed witness and independent target status')
  if q['status']=='VERIFIED_COMPLETE':
   z=q.get('suggested_regression');need(type(z)is dict and 'expected'in z and z['expected'] is None and z.get('approval')=='REQUIRED; observed is not desired'and canon(z.get('args'))==canon(x.get('input'))and 'actual_value'in q and canon(z.get('observed_value'))==canon(q['actual_value']),'E_EVIDENCE','observed witness cannot substitute for independent expected value')
  else:need(ig['status']=='unknown','E_EVIDENCE','unverified witness cannot assert target truth')
  if ig['status']!='unknown':
   ids=[z['id']for z in goal['cases']if z['input_sha256']==sha(x['input'])]
   need(len(ids)==1 and ig.get('case_id')==ids[0]and ig.get('target_sha256')==ref['approved_sha256']and ig.get('checked_ir_sha256')==r['checked_ir_sha256'],'E_EVIDENCE','exact existing independently approved witness input only')
  goal_status.append(ig['status'])
  ws.append({'input':x['input']if len(canon(x['input']))<=2048 else None,'input_sha256':sha(x['input']),'target':x['target'],'actual_status':q['status'],'actual_steps':q.get('actual_steps'),'observed_value_sha256':sha(q['actual_value'])if q['status']=='VERIFIED_COMPLETE'else None,'expected':None,'approval':'REQUIRED_NOT_APPROVED','independent_target':ig['status']})
 need({k:goal_status.count(k)for k in sorted(set(goal_status))}==r.get('independent_goal_status_counts'),'E_EVIDENCE','actual independent goal counts')
 return records,r,{'prediction':{'status':'FINITE_MODEL_ONLY'if any(x['prediction']=='MODEL_PREDICTED'for x in actual_cases)else'UNKNOWN','original_inputs_predicted':sum(x['prediction']=='MODEL_PREDICTED'for x in actual_cases),'original_inputs_unknown':sum(x['prediction']=='UNKNOWN'for x in actual_cases),'domain_cardinality_decimal':r['domain_cardinality_decimal'],'search_limit':limit,'searches_performed':len(searches),'unobserved_not_unreachable':True},'observed':{'status':'FINITE_ACTUAL_COVERAGE'if counts['VERIFIED_COMPLETE']or cov['NEW_INPUT_VERIFIED_UNAPPROVED']else'UNKNOWN','actual_cases':counts['VERIFIED_COMPLETE'],'original_cases_unknown':counts['UNKNOWN'],'case_rows':actual_cases,'observed_original_objectives':cov['APPROVED_CATALOG_OBSERVED'],'new_observed_unapproved_objectives':cov['NEW_INPUT_VERIFIED_UNAPPROVED'],'unknown_objectives':cov['UNKNOWN'],'objective_count':len(covered),'unknown_objectives_page':[x for x in covered if x['status']=='UNKNOWN'][:a.limit],'new_witnesses':ws},'independent_target':{'status':'FINITE_SELECTED_OBSERVATION_ONLY','approved_goal':ref,'status_counts':r['independent_goal_status_counts'],'origin_endpoints':origin['selected_endpoints']}}

def invoke(a,Workspace,exact_config,read_json,cli,state_page):
 need(all(raw(m.__file__)==PINS[k]for k,m in [('scope',scope),('wizard',wizard),('order',order),('align',align)]),'E_ENGINE','exact existing ordinary goal tools')
 need(a.independent_goal_catalog is None and a.seed is None,'E_INPUT','ordinary goal binding is distinct from old locked/closed catalog')
 need(1<=a.trace_limit<=16384 and 1<=a.max_witnesses<=4 and (a.action in ('analyze','repair'))==(a.output is not None),'E_INPUT','explicit bounded ordinary action/output')
 need((a.repair_request is None or a.action=='repair')and (a.action!='repair' or (not a.case and a.goal_binding is None and a.branch_domain is None)),'E_INPUT','explicit repair request separate from goal binding')
 need(a.action!='analyze' or a.offset==0,'E_INPUT','analyze independent of catalogue page')
 execute=a.execute_coverage;limit=0 if a.coverage_searches is None else a.coverage_searches
 need(type(execute)is bool and (a.coverage_searches is None or execute)and type(limit)is int and 0<=limit<=1,'E_INPUT','explicit finite coverage searches 0 or 1 only')
 if execute:need(a.action=='analyze'and a.goal_binding is not None and a.branch_domain is not None and not a.case and a.repair_request is None and a.trace_limit<=640,'E_INPUT','explicit coverage of original catalogue only: no case/repair and trace limit at most 640')
 w=capture_input(a.workspace);p=capture_input(a.pin);pin_shape(p['doc']);cfg=exact_config(w['path']);pin=read_json(p['path']);pin_shape(pin)
 need(cfg.get('edit_profile')==scope.GRAPH and p['doc']==pin,'E_SCOPE','exact ordinary current GraphMove only')
 policy=capture(cfg['policy'],64*1024*1024);db0=sqlite_stamp(cfg['database']);same(w);same(p);same(policy)
 ws=Workspace(cfg,write=False)
 try:
  db=ws.impl.db
  def version():return db.execute('PRAGMA data_version').fetchone()[0]
  dbstamp=sqlite_stamp(cfg['database']);need(dbstamp[0]==db0[0],'E_STALE','program DB changed during open');dv=version()
  s=ws.read(pin);authority=scope.verify(ws,s);g=s['gate'];pcs={c['id']:c for c in ws.impl.policy.doc['cases']}
  need(sha(policy['doc'])==ws.impl.policy.hash and exact_config(w['path'])==cfg and sqlite_stamp(cfg['database'])==dbstamp and version()==dv,'E_STALE','exact current program/policy changed during admission')
  need(len(pcs)==len(g['cases'])==len(ws.impl.policy.doc['cases'])and g['spec_sha']==s['approved_spec_sha']==ws.impl.policy.hash,'E_PIN','exact original independent approved policy catalogue')
  entries={c['entry']for c in pcs.values()};need(len(entries)==1,'E_SCOPE','ordinary single-root goal workflow only');entry=next(iter(entries))
  base={'ok':True,'schema':'bind.standard-goal-diagnose-v1','route':'ORDINARY_GRAPH_GOAL','program':pin,'original_policy_sha256':g['spec_sha'],'original_gate_receipt_case_count':len(pcs),'whole_gate_reexecuted':False,'publication':'NOT_PUBLISHED','approval_granted':False,'goal_store_read_scope':'checkpointed quiescent trusted local; legacy logical view is not SQLite read-only; no recovery/checkpoint by facade, hot WAL/journal refused; delegated calls checked before/after, not a cross-DB transaction','structural':{'status':'CHECKED_ACCEPTED_GRAPH','root':entry,'checked_ir_sha256':g['checked']['checked_ir_sha256'],'authority':authority},'prediction':{'status':'NOT_REQUESTED'},'observed':{'status':'NOT_REQUESTED','actual_cases':0},'independent_target':unknown('no explicitly selected approved independent target'),'repair':{'status':'NOT_REQUESTED','proposal':None},'next_commands':[]}
  refs=[];check_goal=None;coverage_files=None
  def finish():
   # GoalStore recheck may launch subprocesses. Do it BEFORE final
   # ProgramPin/config/policy and SQLite identity checks, not afterwards.
   if check_goal:check_goal()
   for y in [w,p,policy,*refs]:same(y)
   need(exact_config(w['path'])==cfg and sqlite_stamp(cfg['database'])==dbstamp and version()==dv,'E_STALE','exact program DB/config changed')
   need(ws.read(pin)==s and ws.impl.policy.hash==sha(policy['doc']),'E_STALE','current exact accepted program/policy changed')
   same(w);same(p);same(policy)
   for y in refs:same(y)
   if coverage_files is not None:need(evidence_tree(a.output/'actual')==coverage_files,'E_STALE','delegated coverage raw evidence changed')
   need(exact_config(w['path'])==cfg and sqlite_stamp(cfg['database'])==dbstamp and version()==dv,'E_STALE','program DB or policy changed before report')
   if a.output is not None:
    need(output_identity(a.output)==out_id,'E_STALE','private output directory changed')
    try:
     with (a.output/'diagnostic.json').open('xb')as f:f.write(canon(base))
    except FileExistsError as e:raise Error('E_OUTPUT','diagnostic output exists; do not overwrite')from e
   return base,0
  if a.action=='repair':
   need(a.offset==0 and a.repair_request is not None,'E_INPUT','explicit finite order repair request required')
   rr=capture_input(a.repair_request);req=rr['doc']
   if type(req)is dict and req.get('schema')=='bind.standard-diagnostic-path-synthesis-v1':
    import standard_diagnostic_path_synthesis as diagnostic_path
    need(raw(diagnostic_path.__file__)=='12aef2fc1862ef0b3d98215dc6a79c3d39f9d6d9e2862ea8687245be9048ecd0','E_ENGINE','exact bounded diagnostic synthesis adapter')
    gs=diagnostic_path.admit(req,g['spec_sha']);refs=[rr]+[capture_store(x)for x in sorted({z['store']for z in gs})]
    def guard():
     for y in refs:same(y)
     need(exact_config(w['path'])==cfg and sqlite_stamp(cfg['database'])==dbstamp and version()==dv,'E_STALE','current original diagnostic authority changed')
    out_id=new_output(a.output);guard();report=diagnostic_path.invoke(ws,s,pin,req,a.output/'actual',a.trace_limit,a.max_witnesses,cli,guard);guard()
    rp=capture((a.output/'actual'/'diagnostic-path-repair.json').absolute(),4*1024*1024);need(rp['doc']==report and report['program']==pin and report['original_policy_sha256']==g['spec_sha']and report['publication']=='NOT_PUBLISHED'and report['approval_granted'] is False,'E_EVIDENCE','exact diagnostic synthesis result without publication')
    # Separate bounded post-run inventory for actual compiler-sized receipts;
    # ordinary coverage retains its original 5MiB guard unchanged. No peak guarantee.
    entries=sorted((a.output/'actual').absolute().rglob('*'));need(len(entries)<=1024,'E_RESOURCE','bounded diagnostic evidence inventory');allocated=0;files=[]
    for z in entries:
     st=z.stat(follow_symlinks=False);need(stat.S_ISREG(st.st_mode)or stat.S_ISDIR(st.st_mode),'E_EVIDENCE','regular diagnostic evidence only');allocated+=st.st_blocks*512;need(allocated<=96*1024*1024,'E_RESOURCE','bounded diagnostic evidence size')
     if stat.S_ISREG(st.st_mode):files.append(capture(z,16*1024*1024,False))
    proposal=report.get('proposal')
    if proposal is not None:
     need(report['status']=='VERIFIED_UNIQUE_FINITE_DIAGNOSTIC_PATH_DRAFT'and proposal['id'] in ('field','index','field-index')and report['whole_original_gate_reexecuted'] is True,'E_EVIDENCE','unique verified finite diagnostic proposal only')
     gp=capture((a.output/'actual'/('candidate-'+proposal['id'])/'actual-gate.json').absolute(),8*1024*1024);gt=gp['doc'];need(gp['sha']==proposal['actual_gate_sha256']and gt['status']=='tested'and gt['spec_sha']==g['spec_sha']and gt['program_sha']==proposal['candidate_source_sha256']and gt['pins']==g['pins']==ws.impl.engine.pins and len(gt['cases'])==len(pcs),'E_EVIDENCE','exact full original diagnostic candidate Gate receipt')
     for i,row in zip(pcs,gt['cases']):
      c=pcs[i];need(row['id']==i and row['entry']==c['entry'] and row['args_sha256']==sha(c['args'])and row['actual_sha256']==row['expected_sha256']==sha(c['expected']),'E_EVIDENCE','ordered actual original Gate independent case differs')
     refs.append(gp)
    # Final same-process DB/Pin, independent stores and exact evidence are
    # rechecked by finish; no cross-DB atomicity claim.
    refs.extend([rp,*files])
    if 'approved_goal_pins'in report:
     def check_goal():
      for y in refs:
       if 'sqlite_stamp'in y:same(y)
      q=diagnostic_path.sr.goal_views(cli,gs)[1]
      for y in refs:
       if 'sqlite_stamp'in y:same(y)
      need(q==report['approved_goal_pins'],'E_STALE','diagnostic approved goals changed')
    base.update(route='ORDINARY_DIAGNOSTIC_PATH_REPAIR',status=report['status'],whole_gate_reexecuted=report['whole_original_gate_reexecuted'],repair={'status':report['status'],'proposal':proposal,'candidate_count':len(report['candidates']),'reason':report.get('reason'),'whole_original_gate_reexecuted':report['whole_original_gate_reexecuted']},independent_target={'status':'SEE_EXACT_CANDIDATE_OBSERVATIONS','approved_goals':report.get('approved_goal_pins',{})},observed={'status':'SEE_EXACT_CANDIDATE_OBSERVATIONS','dynamic_local_provenance':'UNKNOWN_NO_LOCAL_SLOT_EVENTS'},actual_report={'path':str(rp['path'].relative_to(a.output.absolute())),'sha256':rp['sha']})
    return finish()
   shape(req,('schema','original_policy_sha256','goal_refs','case_ids','candidate_family'))
   need(req['schema']==order.SCHEMA and req['candidate_family']=='retain-or-swap-unique-adjacent-required-bind-calls-v1'and req['original_policy_sha256']==g['spec_sha'],'E_SCOPE','only existing exact finite order repair family')
   need(type(req['goal_refs'])is list and 1<=len(req['goal_refs'])<=3 and type(req['case_ids'])is list and 1<=len(req['case_ids'])<=4 and all(type(i)is str and i in pcs for i in req['case_ids'])and len(set(req['case_ids']))==len(req['case_ids']),'E_INPUT','bounded original approved cases')
   for x in req['goal_refs']:
    shape(x,('store','revision','approved_sha256'));need(type(x['store'])is str and type(x['revision'])is int and x['revision']>0 and type(x['approved_sha256'])is str,'E_INPUT','explicit approved repair reference')
   refs=[rr]+[capture_store(x['store'])for x in req['goal_refs']]
   gv=align.goal_views(req['goal_refs'],cli)
   need(len(gv)==len(req['goal_refs']) and all(x['doc']['root_def_id']==entry and y['sha']==x['raw_goal_store_sha256']for x,y in zip(gv,refs[1:])),'E_SCOPE','independent repair root/store differs')
   for y in refs:same(y)
   def guard_repair_stores():
    for y in refs:
     if 'sqlite_stamp'in y:same(y)
   def check_goal():
    guard_repair_stores();v=align.goal_views(req['goal_refs'],cli);guard_repair_stores()
    need(v==gv,'E_STALE','approved repair goal changed')
   out_id=new_output(a.output)
   opts=SimpleNamespace(workspace=w['path'],pin=p['path'],request=rr['path'],request_sha256=rr['sha'],output=a.output/'actual',trace_limit=a.trace_limit,max_candidates=2 if a.max_witnesses>=2 else a.max_witnesses)
   guard_repair_stores();report,rc=order.invoke(opts,Workspace,exact_config,read_json,cli);guard_repair_stores()
   rp=capture((opts.output/'repair.json').absolute(),4*1024*1024);need(rc==0 and rp['doc']==report and report.get('approval_granted') is False and report.get('publication')=='NOT_PUBLISHED','E_EVIDENCE','exact no-publication delegated repair')
   proposal=report.get('proposal');checked=report.get('whole_original_gate_reexecuted') is True
   if proposal is not None:
    need(report['status']=='UNIQUE_VERIFIED_FINITE_ORDER_CORRECTION'and checked and proposal['base_program']==pin and report['gate']['case_count']==len(pcs),'E_EVIDENCE','original verified finite correction only')
    gate_receipt=capture((opts.output/'full-original-gate.json').absolute(),4*1024*1024)
    gt=gate_receipt['doc'];need(type(gt)is dict and gate_receipt['sha']==report['gate']['sha256']and gt.get('status')=='tested'and gt.get('spec_sha')==g['spec_sha']and gt.get('program_sha')==proposal['candidate_source_sha256']and gt.get('pins')==ws.impl.engine.pins==g['pins']and type(gt.get('cases'))is list and len(gt['cases'])==len(pcs),'E_EVIDENCE','actual saved original full Gate scope differs')
    for i,row in zip(pcs,gt['cases']):
     c=pcs[i];need(type(row)is dict and row.get('id')==i and row.get('entry')==c['entry'] and row.get('args_sha256')==sha(c['args']) and row.get('actual_sha256')==row.get('expected_sha256')==sha(c['expected']),'E_EVIDENCE','actual saved full Gate cases differ from ordered original independent policy')
    refs.append(gate_receipt)
   refs.append(rp)
   base.update(status=report['status'],whole_gate_reexecuted=checked,repair={'status':report['status'],'proposal':proposal,'whole_original_gate_reexecuted':checked,'candidate_count':len(report['candidates']),'reason':report.get('reason')},independent_target={'status':'SEE_EXACT_CANDIDATE_OBSERVATIONS','approved_goals':[v['goal_pin']for v in gv]},observed={'status':'SEE_EXACT_CANDIDATE_OBSERVATIONS','case_report_rows':sum(len(x['cases'])for x in report['candidates']),'actual_source_ir_agreement_rows':sum(y.get('actual_source_ir_agreement')is True for x in report['candidates']for y in x['cases']),'candidate_count':len(report['candidates'])},actual_report={'path':str(rp['path'].relative_to(a.output.absolute())),'sha256':rp['sha']})
   return finish()
  refs=[];matched={};binding=None
  if a.goal_binding is not None:
   binding,ref,v,matched,rs=bind_goal(a,pcs,entry,cli);refs=list(rs)
   def check_goal():
    b,r,x,m,rr=bind_goal(a,pcs,entry,cli);need((b,r,x,m,rr)==(binding,ref,v,matched,rs),'E_STALE','independent target or input changed')
   need(rs[2]['doc']['program']['store_id']==pin['store_id']and rs[2]['doc']['program']['revision']<=pin['revision'],'E_PIN','origin not from selected project/history')
   base['independent_target']={'status':'APPROVED_REFERENCE_VERIFIED_ORIGIN_CURRENT_MAPPING_NOT_YET_CHECKED','approved_goal':ref,'matched_original_case_count':sum(len(x)==1 for x in matched.values())}
  else:need(a.branch_domain is None,'E_INPUT','explicit reviewed target binding required before domain guidance')
  rows=[{'id':i,'entry':c['entry'],'input_sha256':sha(c['args']),'independent_expected_full_result_sha256':sha(c['expected']),'independent_target_status':'EXPLICIT_UNIQUE_INPUT_MATCH'if len(matched.get(i,[]))==1 else 'UNKNOWN_MISSING_OR_AMBIGUOUS'}for i,c in pcs.items()]
  base['cases']=state_page(rows,a)
  if a.branch_domain is not None:
   need(binding['profile']=='typed-match','E_SCOPE','original branch coverage requires typed-match origin scope')
   d=capture_input(a.branch_domain);refs.append(d);shape(d['doc'],('schema','baseline','axes','visit_window'));need(d['doc']['schema']=='bind.standard-branch-coverage-v1','E_INPUT','explicit original finite domain request')
   base['prediction']={'status':'NOT_RUN_EXPLICIT_EXISTING_DOMAIN','scope':'bounded existing tool; no model or outcome computed by facade'}
   base['next_commands'].append({'action':'explicit bounded prediction and real witness verification','argv':[str(cli),'standard-branch-coverage','--workspace',str(w['path']),'--pin',str(p['path']),'--request',str(d['path']),'--request-sha256',d['sha'],'--goal-store',str(rs[3]['path']),'--goal-revision',str(ref['approved_revision']),'--goal-sha256',ref['approved_sha256'],'--origin-preview',str(rs[2]['path']),'--origin-preview-sha256',rs[2]['sha'],'--trace-limit',str(a.trace_limit),'--max-searches','3','--output','<NEW_PRIVATE_OUTPUT>'],'executed':False})
  if a.action=='catalog':
   need(not a.case,'E_INPUT','catalog pagination does not execute cases')
   base['status']='CATALOG_READY'
   if binding is None:base['next_commands'].append({'action':'learn independent target authoring (no approval)','argv':[str(cli),'standard-goal-wizard','--help'],'executed':False})
   return finish()
  if execute:
   need(len(pcs)<=8 and binding['profile']=='typed-match','E_SCOPE','bounded original typed-match catalogue up to eight cases only')
   import standard_branch_coverage as branch
   need(raw(branch.__file__)==BRANCH_SHA,'E_ENGINE','exact existing branch coverage component')
   out_id=new_output(a.output)
   opts=SimpleNamespace(workspace=w['path'],pin=p['path'],request=d['path'],request_sha256=d['sha'],goal_store=rs[3]['path'],goal_revision=ref['approved_revision'],goal_sha256=ref['approved_sha256'],origin_preview=rs[2]['path'],origin_preview_sha256=rs[2]['sha'],repair_request=None,repair_request_sha256=None,output=a.output/'actual',max_searches=limit,max_states=30000,max_queries=64,solver_ms=250,loop_backedges=8,trace_limit=a.trace_limit)
   same(rs[3]);same(d);report,rc=branch.invoke(opts,Workspace,exact_config,read_json,cli);same(rs[3]);same(d)
   coverage_files=evidence_tree(opts.output)
   records,full,projection=coverage_result(a,opts.output,pcs,pin,g,ref,rs,d,limit,matched,v['object'])
   need(rc==0 and report=={k:v for k,v in full.items()if k not in ('coverage','witnesses')},'E_EVIDENCE','exact original compact/full coverage report')
   raw_by={x['path']:x for x in coverage_files}
   need(all(x['path']in raw_by and x['sha']==raw_by[x['path']]['sha']and x['identity']==raw_by[x['path']]['identity']for x in records.values()),'E_EVIDENCE','coverage raw evidence receipts differ')
   refs.extend(records.values())
   manifest=[{'relative_path':str(x['path'].relative_to(a.output.absolute())),'sha256':x['sha'],'bytes':x['identity'][2],'mode':stat.S_IMODE(x['identity'][3])}for x in coverage_files]
   mp=a.output/'coverage-evidence-manifest.json'
   try:
    with mp.open('xb')as f:f.write(canon(manifest))
   except FileExistsError as e:raise Error('E_OUTPUT','coverage evidence manifest exists; do not overwrite')from e
   mc=capture(mp.absolute(),4*1024*1024);need(mc['doc']==manifest,'E_EVIDENCE','exact coverage evidence manifest');refs.append(mc)
   base.update(status=full['status'],**projection,next_commands=[],coverage_execution={'explicit_opt_in':True,'max_searches':limit,'max_states':30000,'max_queries':64,'solver_ms':250,'loop_backedges':8,'trace_limit':a.trace_limit,'whole_original_gate_reexecuted':False,'scope':'original finite model + actual source/IR only, not independent full Gate/CAS; a suggested regression is not approved even if an existing independent goal matches its input'},actual_report={'path':str(records['coverage.json']['path'].relative_to(a.output.absolute())),'sha256':records['coverage.json']['sha'],'raw_evidence_members':len(coverage_files),'raw_evidence_manifest':{'path':str(mc['path'].relative_to(a.output.absolute())),'sha256':mc['sha']},'catalog_prediction_sha256':records['catalog-prediction.json']['sha'],'gap_prediction_sha256':records['gap-prediction.json']['sha']})
   return finish()
  need(len(a.case)==1 and a.case[0]in pcs,'E_INPUT','explicit ONE original approved case ID')
  out_id=new_output(a.output);i=a.case[0]
  if len(matched.get(i,[]))!=1:
   base.update(status='UNKNOWN',observed={'status':'NOT_EXECUTED','actual_cases':0},independent_target=unknown('missing or ambiguous explicit independent target for selected original case'))
   return finish()
  form=save(a.output/'exact-existing-case.json',{'revision':ref['approved_revision'],'approved_sha256':ref['approved_sha256'],'args':pcs[i]['args']})
  refs.append(capture(form.absolute()));opts=SimpleNamespace(action='align',workspace=w['path'],pin=p['path'],store=rs[3]['path'],profile=binding['profile'],request=form,request_sha256=raw(form),origin_preview=rs[2]['path'],origin_preview_sha256=rs[2]['sha'],output=a.output/'actual',trace_limit=a.trace_limit)
  same(rs[3]);report,rc=wizard.invoke(opts,Workspace,exact_config,read_json,cli);same(rs[3]);rp=capture((opts.output/'receipt.json').absolute(),4*1024*1024)
  need(rc==0 and report==rp['doc'] and report['program']==pin and report['approved_head']==ref and report['approval_granted'] is False,'E_EVIDENCE','exact existing independently approved alignment result')
  anchor=capture((opts.output/'graph-goal-origin-binding.json').absolute(),4*1024*1024);av=anchor['doc'];need(av['current_program']==pin and av['approved_target_sha256']==ref['approved_sha256']and av['preview_raw_sha256']==rs[2]['sha'],'E_EVIDENCE','exact current stable origin endpoints')
  refs.extend((rp,anchor));result=report['alignment'];status=result.get('status','unknown')
  base.update(status=status,observed={'status':'ACTUAL_SOURCE_IR_AGREEMENT'if result.get('actual_source_ir_agreement') is True or result.get('actual_core_wire_agreement') is True else 'UNKNOWN','actual_cases':1 if result.get('actual_source_ir_agreement') is True or result.get('actual_core_wire_agreement') is True else 0,'complete_control_path':'UNKNOWN_NOT_PROVEN_BY_SUMMARY'},independent_target={'status':status,'approved_goal':ref,'case_id':i,'origin_endpoints':av['selected_endpoints']},actual_report={'path':str(rp['path'].relative_to(a.output.absolute())),'sha256':rp['sha']})
  return finish()
 finally:ws.close()
