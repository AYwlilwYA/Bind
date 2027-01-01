"""Repair one to four selected local pure scalar guards in an accepted but insufficiently
tested current program. No correct baseline, previous source, supplied wrong
draft, chosen edit identity/value, or publication is required or accepted."""
from pathlib import Path
from experiments.object_view import Error,need,sha,canon
from standard_goal_workflow import raw,save,prior
from goal_leaf_profile import selector
import standard_locked_dual_guard_repair as repair
import standard_locked_current_guard_repair as current
from standard_locked_current_guard_repair import evidence
import standard_locked_rule_coverage_gap as gap
import standard_locked_paired_connection_diagnosis as pair
import standard_locked_typed_goal_review as typed
import standard_locked_branch_goal_review as branch
import standard_locked_workflow_goal_review as flow
SCHEMA='bind.standard-locked-local-guard-repair-v1'
CURRENT='1d3f1b4c7c4fafbc25e79d3668fc2344beae5a92f73cd85010e28fc56e2acfa0'
REPAIR='73c5583699c7d0739e050fe9489aa906e935b51f04717db07591c36b419177a8'
def register(subs):
 p=subs.add_parser('standard-locked-local-guard-repair',help='from currently accepted source and independently approved exact branch goals infer one to four local guard repairs; no correct baseline or publication')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=16384);p.add_argument('--budget',type=int,default=4000000);p.add_argument('--solver-ms',type=int,default=250);p.add_argument('--max-queries',type=int,default=2)
def locate(snap,views):
 import standard_direct_large as direct
 src=snap['source'];reg=snap['relation_report']['identity_registry'];proof=snap['relation_report']['library_lock_provenance'];ds=direct.defs_raw(src);rows=list(reg['live'].items())
 q=[{(selector(c)['def_id'],selector(c)['source_path'])for c in doc['channels']}for doc in views.values()]
 if not q or not 1<=len(q[0])<=4 or any(len(d['channels'])!=len(q[0])for d in views.values())or any(x!=q[0]for x in q):return None,'independent goals must select the same one to four distinct branches'
 sites=[]
 for f,p in sorted(q[0]):
  if f.split('::')[0]!=proof['app']['id']+'@'+proof['app']['version'] or f not in ds:return None,'target is not a known owned definition'
  r=[(i,z)for i,z in rows if z['kind']=='stmt'and z['definition_id']==f and prior.path_text(f,z['path'])==p]
  if len(r)!=1:return None,'selected branch has no unique current stable identity'
  bid,z=r[0];path=z['path']
  try:
   stmt=flow.at(ds[f],path);cond=stmt['cond'];args=cond['args'];lp=path+['cond','args',1]
  except (KeyError,TypeError,IndexError):return None,'unsupported selected conditional shape'
  if stmt.get('op')!='activate'or stmt.get('mode')!='once'or cond.get('op')!='prim'or cond.get('name')not in repair.OPS or type(args)is not list or len(args)!=2 or not pair.ref(args[0])or not gap.integer_leaf(args[1]):return None,'not a simple local i64 comparison with second literal'
  ids=[i for i,t in rows if t['kind']=='expr'and t['definition_id']==f and t['path']==lp]
  cs=[i for i,t in rows if t['kind']=='expr'and t['definition_id']==f and t['path']==path+['cond']]
  if len(ids)!=1 or len(cs)!=1:return None,'ambiguous stable condition or literal identity'
  sites.append({'node_id':ids[0],'old_node_sha':sha(args[1]),'owner_definition':f,'leaf_path':lp,'old_literal':args[1],'comparison':cond['name'],'local_ref':args[0]['id'],'branch_node_id':bid,'condition_node_id':cs[0],'branch_path':p})
 if len({s['node_id']for s in sites})!=len(sites):return None,'distinct stable owned literal identities required'
 return sites,None
def solve(family,locs,rows,a):
 # Same existing SMT backend and exact scalar predicate for an explicit
 # bounded vector; only a witnessed complete coverage set can propose.
 smt=repair.smt
 need(1<=len(locs)<=4 and len({s['branch_node_id']for s in locs})==len(locs),'E_SCOPE','one to four distinct checked guards')
 decl=[('p'+str(i),'Int')for i in range(len(locs))]
 names={s['branch_node_id']:decl[i][0]for i,s in enumerate(locs)}
 by={s['branch_node_id']:s for s in locs};ix={s['branch_node_id']:i for i,s in enumerate(locs)}
 if {r['branch_node_id']for r in rows}!=set(names):return {'status':'UNKNOWN','reason':'independent exact operand evidence missing a selected guard'}
 guards=[]
 for n,_ in decl:guards.extend([smt.expr('<=',smt.integer(family['min']),n),smt.expr('<=',n,smt.integer(family['max']))])
 for r in rows:
  k=r['branch_node_id'];need(type(r['actual_i64_operand'])is int and type(r['independently_expected_condition'])is bool,'E_EVIDENCE','exact local i64/Bool necessary witness')
  e=smt.expr(repair.OPS[by[k]['comparison']],smt.integer(r['actual_i64_operand']),names[k]);guards.append(e if r['independently_expected_condition']else smt.expr('not',e))
 def verified(model):
  vals=[model[n]for n,_ in decl]
  need(all(type(v)is int and family['min']<=v<=family['max']for v in vals) and all(repair.predicate(by[r['branch_node_id']]['comparison'],r['actual_i64_operand'],vals[ix[r['branch_node_id']]])==r['independently_expected_condition']for r in rows),'E_EVIDENCE','SMT model violates exact local necessary constraints')
  return vals
 try:s=smt.Solver(decl,a.solver_ms);first=s.run(guards,True)
 except OSError:return {'status':'UNKNOWN','reason':'solver unavailable'}
 z={'status':'UNKNOWN','first':first}
 if first['status']!='sat':z['reason']='no or unknown local threshold model';return z
 vs=verified(first['model'])
 if a.max_queries<2:z['reason']='alternative local vector exclusion budget insufficient';return z
 alternatives=[smt.expr('distinct',n,smt.integer(v))for (n,_),v in zip(decl,vs)]
 alt=s.run(guards+[alternatives[0]if len(alternatives)==1 else smt.expr('or',*alternatives)],True);z['alternative']=alt
 if alt['status']=='sat':need(verified(alt['model'])!=vs,'E_EVIDENCE','alternate SAT model not distinct')
 if alt['status']!='unsat':z['reason']='multiple or undecided local threshold vectors';return z
 z.update(status='UNIQUE_LOCAL_THRESHOLD_VECTOR',values=vs);return z
def invoke(a,Workspace,exact_config,read_json,cli):
 need(raw(current.__file__)==CURRENT and raw(repair.__file__)==REPAIR and all(raw(m.__file__)==repair.PINS[k]for k,m in [('gap',gap),('pair',pair),('flow',flow),('typed',typed),('branch',branch),('smt',repair.smt)]),'E_ENGINE','exact existing checked scalar repair components')
 need(1<=a.trace_limit<=16384 and 1<=a.budget<=5000000 and 1<=a.solver_ms<=1000 and 1<=a.max_queries<=2,'E_RESOURCE','bounded original actual/solve')
 r=read_json(a.request);rh=raw(a.request);need(type(r)is dict and set(r)=={'schema','diagnostic_scope','original_policy_sha256','typed_goals','branch_goals','family'}and r['schema']==SCHEMA and r['diagnostic_scope']==gap.DIAGNOSTIC_SCOPE and rh==a.request_sha256,'E_SCOPE','explicit independent diagnostic request; no previous program, draft or edit sites')
 fam=r['family'];need(type(fam)is dict and set(fam)=={'min','max'}and type(fam['min'])is type(fam['max'])is int and repair.smt.LO<=fam['min']<=fam['max']<=repair.smt.HI,'E_INPUT','exact explicit i64 family')
 tg,bg=r['typed_goals'],r['branch_goals'];need(type(tg)is list and type(bg)is list and 1<=len(tg)==len(bg)<=4,'E_RESOURCE','bounded complete approved cases')
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')==typed.PROFILE,'E_SCOPE','exact current locked ordinary authority')
 need(not a.output.exists(),'E_OUTPUT','new private evidence');repair.disk_guard(a.output.parent);out=a.output;out.mkdir();ws=Workspace(cfg,write=False)
 try:
  import flat_profile
  pin=read_json(a.pin);snap=ws.read(pin);sc=typed.scope(ws,snap);g=snap['gate'];need(r['original_policy_sha256']==sc['approved_policy_sha256'] and g['status']=='tested' and len(g['cases'])>0,'E_STALE','original current tested policy pin')
  tv,tp=typed.previous.goal_views(cli,tg);bv,bp=branch.goal_views(cli,bg)
  tkeys={(tv[q['id']]['root_def_id'],sha(q['args']))for q in tg};bkeys={(bv[q['id']]['root_def_id'],sha(q['args']))for q in bg};existing={(q['entry'],sha(q['args']))for q in ws.impl.policy.doc['cases']}
  need(len(tkeys)==len(tg)==len(bkeys)and tkeys==bkeys and not(tkeys&existing),'E_SCOPE','complete separately approved finite omitted input catalogue only')
  pre=save(out/'independent-before-current-observation.json',{'program':pin,'request_sha256':rh,'typed_goal_pins':tp,'branch_goal_pins':bp,'family':fam});ph=raw(pre)
  sites,why=locate(snap,bv);ls=save(out/'automatic-current-source-locations.json',{'program':pin,'independent_pre_sha256':ph,'sites':sites,'reason':why,'actual_checked_ir_claimed':False});lh=raw(ls)
  loc=None;actual=None;tx=None;pred=None;predh=None;candidate=None;proposal=None
  reg=snap['relation_report']['identity_registry'];lock=snap['relation_report']['library_lock_provenance']
  if sites:
   try:
    loc,actual,tx=repair.evaluate(ws,snap,snap['source'],pin['revision'],{'standard_source_sha256':sha(snap['source']),'transport_source_sha256':g['transport_source_sha256'],'checked_ir_sha256':g['checked']['checked_ir_sha256']},reg,sites,[s['old_literal']['value']for s in sites],tg,tv,bg,bv,out/'current',a)
   except Error as e:
    if e.code!='E_SCOPE':raise
    why='current checked IR or observation outside narrow local scalar guard shape'
   if actual is not None:
    rows,conf,extra,reason=evidence(actual,loc)
    solver=solve(fam,loc,rows,a)if reason is None else{'status':'UNKNOWN','reason':reason}
    pred={'solver':solver,'current_independent_necessary_constraints':rows,'actual_conflict_branch_ids':conf,'unexpected_actual_occurrences':extra,'checked_sites':loc,'family_cardinality_decimal':str((fam['max']-fam['min']+1)**len(loc)),'prediction_scope':'current observed exact child-return operands and independently expected branch conditions; only local conditional model, not global uniqueness of arbitrary program repairs'}
    pf=save(out/'prediction-before-any-candidate.json',pred);predh=raw(pf)
    if solver['status']=='UNIQUE_LOCAL_THRESHOLD_VECTOR'and set(conf)=={s['branch_node_id']for s in sites} and any(x['typed_status']=='CONFLICT'for x in actual):
     vals=solver['values'];repair.disk_guard(out);need(raw(pre)==ph and raw(ls)==lh and raw(pf)==predh,'E_STALE','frozen independent evidence changed before candidate')
     # For each exact current mismatching predicate with a witnessed operand,
     # its constrained threshold necessarily differs from current literal.
     need(all(v!=s['old_literal']['value']for v,s in zip(vals,sites)),'E_EVIDENCE','unique candidate failed to change all mismatching current predicates')
     draft,changes=pair.compound(snap,sites,[{'op':'const','value':v}for v in vals],lock,{})
     prep=ws.impl.engine.prepare(draft,pin['revision']+1);flat_profile.approval.require_approved(prep['impact'])
     need(raw(pf)==predh,'E_PIN','prediction changed before actual candidate')
     try:
      cl,cc,ct=repair.evaluate(ws,snap,draft,pin['revision']+1,{'standard_source_sha256':sha(draft),'transport_source_sha256':prep['transport_source_sha256'],'checked_ir_sha256':prep['check']['checked_ir_sha256']},reg,sites,vals,tg,tv,bg,bv,out/'candidate',a)
     except Error as e:
      if e.code!='E_SCOPE':raise
      why='candidate checked scope insufficient';cc=None
     if cc is not None:
      repair.disk_guard(out);gate=gap.original_gate(ws,snap,draft,prep,sc,out/'candidate',ct);candidate={'source_sha256':sha(draft),'transport':ct,'actual':cc,'original_gate':gate,'individual_original_leaf_transforms':changes}
      if gate['status']=='TESTED'and all(x['typed_status']==x['branch_status']=='MATCH'for x in cc):
       proposal={'action':'REVIEW_ISOLATED_LOCAL_GUARD_VECTOR_REPAIR','node_ids':[s['node_id']for s in sites],'values':vals,'candidate_source_sha256':sha(draft),'preview_token':None,'publication':'NOT_PUBLISHED'}
  need(ws.read(pin)==snap and typed.scope(ws,snap)==sc and typed.previous.goal_views(cli,tg)[1]==tp and branch.goal_views(cli,bg)[1]==bp and raw(pre)==ph and raw(ls)==lh and raw(a.request)==rh and (predh is None or raw(pf)==predh),'E_STALE','current authority or approved goal changed')
  z={'ok':True,'schema':'bind.standard-locked-local-guard-repair-report-v1','program':pin,'status':'VERIFIED_UNIQUE_LOCAL_GUARD_VECTOR_REPAIR'if proposal else'UNKNOWN','accepted_current_gate':{'cases':len(g['cases']),'gate_sha256':sha(g),'status':g['status']},'original_policy_sha256':sc['approved_policy_sha256'],'typed_goal_pins':tp,'branch_goal_pins':bp,'automatic_current_sites':sites,'location_proof_sha256':lh,'current_transport':tx,'current_actual':actual,'prediction':pred,'prediction_sha256':predh,'actual_candidate':candidate,'proposal':proposal,'reason':why if why else None if proposal else'actual conflict/operand, local uniqueness or original Gate insufficient','approval_granted':False,'publication':'NOT_PUBLISHED','scope':'only current exact accepted Pin, independently approved finite target selectors and explicit i64 family; no prior source or correct baseline; local unique model on actual observed operands, candidate separately checked; no global repair completeness'}
  save(out/'standard-locked-local-guard-repair.json',z);return z,0
 finally:ws.close()
