"""Locate a narrowly supported dual guard edit from approved selectors and a
supplied exact draft. Existing repair verifier is the only execution/solver.
No new authority, source writes, guessed business or publication."""
from pathlib import Path
from types import SimpleNamespace
import stat
from experiments.object_view import Error,need,sha,canon
from standard_goal_workflow import raw,save,prior
from goal_leaf_profile import selector
import standard_locked_dual_guard_repair as repair
import standard_locked_rule_coverage_gap as gap
import standard_locked_paired_connection_diagnosis as pair
import standard_locked_typed_goal_review as typed
import standard_locked_branch_goal_review as branch
import standard_locked_workflow_goal_review as flow
SCHEMA='bind.standard-locked-auto-dual-guard-v1'
REPAIR='7ec854679568907c294033d8cff1f51a2e7791db59116bfaa0e8104463c2bf76'
def register(subs):
 p=subs.add_parser('standard-locked-auto-dual-guard',help='locate a narrow dual threshold draft from approved branch selectors/current IDs; verify original solver and Gate without publishing')
 for k in ('workspace','pin','request','draft','output'):p.add_argument('--'+k,type=Path,required=True)
 for k in ('request-sha256','draft-sha256'):p.add_argument('--'+k,required=True)
 p.add_argument('--trace-limit',type=int,default=16384);p.add_argument('--budget',type=int,default=4000000);p.add_argument('--solver-ms',type=int,default=250);p.add_argument('--max-queries',type=int,default=2)
def discover(snap,draft,views):
 """No execution claim here. Authorization selects branch identity; the
 actual full source difference chooses candidate literal. Existing verifier
 later checks exact independent IR and observed scalar branch operands."""
 import standard_direct_large as direct
 src=snap['source'];reg=snap['relation_report']['identity_registry'];proof=snap['relation_report']['library_lock_provenance']
 ds=direct.defs_raw(src);rows=list(reg['live'].items())
 try:dd=direct.defs_raw(draft)
 except (KeyError,TypeError,AttributeError,Error):return None,'supplied draft has no unambiguous definition structure'
 sets=[{(selector(c)['def_id'],selector(c)['source_path'])for c in doc['channels']}for doc in views.values()]
 if not sets or any(len(d['channels'])!=2 for d in views.values()) or len(sets[0])!=2 or any(x!=sets[0]for x in sets):return None,'approved branch selectors do not identify exactly two shared sites'
 sites=[];anchors=[]
 for f,p in sorted(sets[0]):
  matches=[(i,r)for i,r in rows if r['kind']=='stmt'and r['definition_id']==f and prior.path_text(f,r['path'])==p]
  if len(matches)!=1 or f not in ds or f not in dd:return None,'approved branch has no unique current stable statement identity'
  bid,r=matches[0];path=r['path']
  try:
   stmt=flow.at(ds[f],path);cond=stmt['cond'];lp=path+['cond','args',1];old=flow.at(ds[f],lp);new=flow.at(dd[f],lp)
  except (KeyError,IndexError,TypeError):return None,'approved site is structurally absent in supplied draft'
  if stmt.get('op')!='activate'or stmt.get('mode')!='once'or cond.get('op')!='prim'or cond.get('name')not in repair.OPS or len(cond.get('args',[]))!=2 or not pair.ref(cond['args'][0])or not gap.integer_leaf(old)or not gap.integer_leaf(new)or new==old:return None,'nonlocal, unchanged, dynamic, or unsupported source comparison'
  leaves=[(i,v)for i,v in rows if v['kind']=='expr'and v['definition_id']==f and v['path']==lp]
  if len(leaves)!=1:return None,'literal has no unique current stable identity'
  nid,_=leaves[0]
  sites.append({'node_id':nid,'old_node_sha':sha(old),'value':new})
  anchors.append({'approved_selector':{'def_id':f,'source_path':p},'branch_node_id':bid,'literal_node_id':nid,'old_literal_sha256':sha(old),'draft_literal_sha256':sha(new)})
 if sites[0]['value']!=sites[1]['value'] or sites[0]['old_node_sha']!=sites[1]['old_node_sha']:return None,'not one duplicated threshold edit'
 try:
  resolved=gap.inspect(snap,sites,proof)
  import copy
  expected=copy.deepcopy(src);defs=direct.defs_raw(expected)
  for q in resolved:flow.at(defs[q['owner_definition']],q['leaf_path'][:-1])[q['leaf_path'][-1]]=q['new_literal']
  if canon(expected)!=canon(draft):return None,'supplied whole draft has additional or different source changes'
  derived,changes=pair.compound(snap,resolved,[x['value']for x in sites],proof,{})
 except Error as e:
  if str(getattr(e,'code','')) in ('E_SCOPE','E_DIFF'):return None,'existing exact duplicate guarded leaf transform cannot prove this draft'
  raise
 if canon(derived)!=canon(draft):return None,'supplied whole draft has additional or different source changes'
 return {'sites':sites,'anchors':anchors,'exact_whole_draft_sha256':sha(derived),'checked_by':'original stable leaf transforms; checked IR and actual conflict not yet verified'},None
def invoke(a,Workspace,exact_config,read_json,cli):
 need(raw(repair.__file__)==REPAIR and all(raw(m.__file__)==repair.PINS[k]for k,m in [('gap',gap),('pair',pair),('flow',flow),('typed',typed),('branch',branch)]),'E_ENGINE','exact existing repair and approved-selector components')
 need(1<=a.trace_limit<=16384 and 1<=a.budget<=5000000 and 1<=a.solver_ms<=1000 and 1<=a.max_queries<=2,'E_RESOURCE','bounded original repair')
 r=read_json(a.request);rh=raw(a.request);need(type(r)is dict and set(r)=={'schema','diagnostic_scope','original_policy_sha256','typed_goals','branch_goals','family'}and r['schema']==SCHEMA and r['diagnostic_scope']==gap.DIAGNOSTIC_SCOPE and rh==a.request_sha256,'E_SCOPE','explicit independent diagnostic request without chosen edit sites')
 fam=r['family'];need(type(fam)is dict and set(fam)=={'min','max'}and type(fam['min'])is type(fam['max'])is int and repair.smt.LO<=fam['min']<=fam['max']<=repair.smt.HI,'E_INPUT','exact explicit i64 family')
 tg,bg=r['typed_goals'],r['branch_goals'];need(type(tg)is list and type(bg)is list and 1<=len(tg)==len(bg)<=4,'E_RESOURCE','bounded whole independent goals')
 need(a.draft.is_file() and stat.S_ISREG(a.draft.stat().st_mode) and a.draft.stat().st_size<=2*1024*1024,'E_RESOURCE','bounded regular complete draft source')
 repair.disk_guard(a.output.parent);draft=read_json(a.draft);dh=raw(a.draft);need(dh==a.draft_sha256,'E_PIN','exact caller-supplied draft bytes')
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')==typed.PROFILE,'E_SCOPE','original exact locked ordinary authority')
 need(not a.output.exists(),'E_OUTPUT','new private evidence');out=a.output;out.mkdir();ws=Workspace(cfg,write=False)
 try:
  pin=read_json(a.pin);snap=ws.read(pin);sc=typed.scope(ws,snap);need(r['original_policy_sha256']==sc['approved_policy_sha256'],'E_STALE','original policy pin')
  tv,tp=typed.previous.goal_views(cli,tg);bv,bp=branch.goal_views(cli,bg)
  tkeys={(tv[q['id']]['root_def_id'],sha(q['args']))for q in tg};bkeys={(bv[q['id']]['root_def_id'],sha(q['args']))for q in bg};existing={(q['entry'],sha(q['args']))for q in ws.impl.policy.doc['cases']}
  need(len(tkeys)==len(tg)==len(bkeys)and tkeys==bkeys and not(tkeys&existing),'E_SCOPE','exact independent complete omitted input directory')
  pre=save(out/'independent-before-discovery.json',{'program':pin,'request_sha256':rh,'supplied_draft_raw_sha256':dh,'typed_goal_pins':tp,'branch_goal_pins':bp,'explicit_family':fam});ph=raw(pre)
  found,why=discover(snap,draft,bv)
  p=save(out/'automatic-source-locations-before-execution.json',{'program':pin,'independent_proof_sha256':ph,'draft_raw_sha256':dh,'locations':found,'reason':why,'actual_checked_ir_or_run_claimed':False});lh=raw(p)
  report=None
  if found:
   nested=save(out/'derived-existing-repair-request.json',dict(r,schema=repair.SCHEMA,sites=found['sites']))
   expected=raw(nested);args=SimpleNamespace(**vars(a));args.request=nested;args.request_sha256=expected;args.output=out/'actual-repair'
   # Existing actual full workflow rechecks exact GoalStore, checked IR,
   # source/IR traces, actual conflicts, SMT, and original Gate.
   try:report,rc=repair.invoke(args,Workspace,exact_config,read_json,cli);need(rc==0,'E_EVIDENCE','existing actual repair did not complete')
   except Error as e:
    if getattr(e,'code',None)!='E_SCOPE':raise
    why='existing checked IR or actual evidence outside supported narrow guard shape';report=None
   need(raw(nested)==expected,'E_STALE','derived exact request changed')
   if report:
    need(report['bad_draft_transport']['standard_source_sha256']==found['exact_whole_draft_sha256']==sha(draft)and report['typed_goal_pins']==tp and report['branch_goal_pins']==bp and report['program']==pin,'E_PIN','actual repair checked different draft, goal, or pin')
  need(ws.read(pin)==snap and typed.scope(ws,snap)==sc and typed.previous.goal_views(cli,tg)[1]==tp and branch.goal_views(cli,bg)[1]==bp and raw(pre)==ph and raw(p)==lh and raw(a.request)==rh and raw(a.draft)==dh,'E_STALE','original authority or approved inputs changed')
  proposal=report['proposal']if report else None
  z={'ok':True,'schema':'bind.standard-locked-auto-dual-guard-report-v1','program':pin,'status':'VERIFIED_UNIQUE_AUTOMATIC_DUAL_GUARD_REPAIR'if proposal else'UNKNOWN','automatic_locations':found,'location_proof_sha256':lh,'supplied_draft_raw_sha256':dh,'actual_existing_repair':report,'proposal':proposal,'reason':why if why else None if proposal else'existing actual conflict/operand evidence or unique solver/Gate insufficient','approval_granted':False,'publication':'NOT_PUBLISHED','scope':'approved branch selectors, exact supplied full draft, two simple guard literal changes only; candidate after existing actual checked dataflow/conflict/solver and Gate; no general root-only causation'}
  save(out/'standard-locked-auto-dual-guard.json',z);return z,0
 finally:ws.close()
