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
def invoke(a,Workspace,exact_config,read_json,cli,state_page):
 need(all(raw(m.__file__)==PINS[k]for k,m in [('scope',scope),('wizard',wizard),('order',order),('align',align)]),'E_ENGINE','exact existing ordinary goal tools')
 need(a.independent_goal_catalog is None and a.seed is None,'E_INPUT','ordinary goal binding is distinct from old locked/closed catalog')
 need(1<=a.trace_limit<=16384 and 1<=a.max_witnesses<=4 and (a.action in ('analyze','repair'))==(a.output is not None),'E_INPUT','explicit bounded ordinary action/output')
 need((a.repair_request is None or a.action=='repair')and (a.action!='repair' or (not a.case and a.goal_binding is None and a.branch_domain is None)),'E_INPUT','explicit repair request separate from goal binding')
 need(a.action!='analyze' or a.offset==0,'E_INPUT','analyze independent of catalogue page')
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
  refs=[];check_goal=None
  def finish():
   # GoalStore recheck may launch subprocesses. Do it BEFORE final
   # ProgramPin/config/policy and SQLite identity checks, not afterwards.
   if check_goal:check_goal()
   for y in [w,p,policy,*refs]:same(y)
   need(exact_config(w['path'])==cfg and sqlite_stamp(cfg['database'])==dbstamp and version()==dv,'E_STALE','exact program DB/config changed')
   need(ws.read(pin)==s and ws.impl.policy.hash==sha(policy['doc']),'E_STALE','current exact accepted program/policy changed')
   same(w);same(p);same(policy)
   for y in refs:same(y)
   need(exact_config(w['path'])==cfg and sqlite_stamp(cfg['database'])==dbstamp and version()==dv,'E_STALE','program DB or policy changed before report')
   if a.output is not None:
    need(output_identity(a.output)==out_id,'E_STALE','private output directory changed')
    try:
     with (a.output/'diagnostic.json').open('xb')as f:f.write(canon(base))
    except FileExistsError as e:raise Error('E_OUTPUT','diagnostic output exists; do not overwrite')from e
   return base,0
  if a.action=='repair':
   need(a.offset==0 and a.repair_request is not None,'E_INPUT','explicit finite order repair request required')
   rr=capture_input(a.repair_request);req=rr['doc'];shape(req,('schema','original_policy_sha256','goal_refs','case_ids','candidate_family'))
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
