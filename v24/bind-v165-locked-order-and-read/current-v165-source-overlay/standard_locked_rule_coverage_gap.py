"""Separate explicitly approved PURE diagnostic inputs omitted by original
Gate. Observes exact existing duplicated integer guard edit and original Gate;
never changes the original policy, GoalStore, project or execution rights.
"""
from pathlib import Path
import copy,tempfile
from experiments.object_view import need,sha
import standard_locked_paired_connection_diagnosis as pair
import standard_locked_branch_goal_review as branch
import standard_locked_typed_goal_review as typed
import standard_locked_workflow_goal_review as flow
from standard_goal_workflow import raw,save,read,prior
from goal_leaf_profile import selector
SCHEMA='bind.standard-locked-rule-coverage-gap-v1'
DIAGNOSTIC_SCOPE='explicit-independent-pure-read-only-diagnostic-not-gate'
PINS={'paired':'d1df1317d6482e45f55d646b458ab9db83c482ce16056ba1cf4bf06bb03b43f2','branch':'4a3510d7cf4af3071df2fa6acea738a2ff201b3835d1ada9010617622e7e837a','typed':'02fd15bcc091e115b2888bdc410bcffa4d2cbd1a515744998b25ef801fe03213','flow':'c6590afa6c7583a3def512d275bfb0678347e1573c32109731365a76d8e42e12'}

def register(subs):
 p=subs.add_parser('standard-locked-rule-coverage-gap',help='separately approved pure read-only diagnostic inputs absent from original Gate; verify duplicate guard candidate and suggest, never approve, extra tests')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=16384);p.add_argument('--budget',type=int,default=4000000)

def integer_leaf(t):
 return type(t)is dict and set(t)=={'op','value'}and t['op']=='const'and type(t['value'])is int and -2**63<=t['value']<2**63

def inspect(snap,req,proof):
 import standard_direct_large as direct
 need(type(req)is list and len(req)==2 and all(type(z)is dict and set(z)=={'node_id','old_node_sha','value'}and integer_leaf(z['value'])for z in req)and req[0]['node_id']!=req[1]['node_id'],'E_INPUT','explicit two distinct ordinary literal edits required')
 src=snap['source'];reg=snap['relation_report']['identity_registry'];ds=direct.defs_raw(src);locs={(r['definition_id'],tuple(r['path']),r['kind']):i for i,r in reg['live'].items()};out=[]
 for z in req:
  n=z['node_id'];r=reg['live'].get(n);need(r and r['kind']=='expr','E_STALE','exact live selected literal')
  f=r['definition_id'];p=r['path'];need(f.split('::')[0]==proof['app']['id']+'@'+proof['app']['version'],'E_SCOPE','only owned ordinary app')
  old=direct.canon_node(snap,n);need(sha(old)==z['old_node_sha'],'E_STALE','exact selected original node digest')
  need(integer_leaf(old)and old!=z['value']and p[-3:]==['cond','args',1],'E_SCOPE','exact existing integer comparison guard literal')
  stmt=flow.at(ds[f],p[:-3]);c=stmt.get('cond',{});x=c.get('args',[]);bid=locs.get((f,tuple(p[:-3]),'stmt'));cid=locs.get((f,tuple(p[:-2]),'expr'))
  need(stmt.get('op')=='activate'and stmt.get('mode')=='once'and c.get('op')=='prim'and c.get('name')in ('eq','ne','gt','ge','lt','le')and len(x)==2 and pair.ref(x[0])and x[1]==old and bid and cid,'E_SCOPE','exact selected plain local integer comparison and branch identity')
  out.append({'node_id':n,'old_node_sha':z['old_node_sha'],'owner_definition':f,'leaf_path':p,'old_literal':old,'new_literal':z['value'],'comparison':c['name'],'local_ref':x[0]['id'],'branch_node_id':bid,'condition_node_id':cid,'branch_path':prior.path_text(f,p[:-3])})
 a,b=out
 need(a['owner_definition']!=b['owner_definition']and all(a[k]==b[k]for k in ('old_literal','new_literal','comparison')),'E_SCOPE','distinct owned definitions and one explicit duplicated comparison edit')
 return out

def exact_expected(d,args,typ):
 # Only a complete independently selected scalar Error-like product variant
 # is enough to suggest a whole original Gate case. Do not reconstruct a
 # missing payload field or case from implementation observations.
 q=[x for x in d['cases']if x['input_sha256']==sha(args)]
 need(len(q)==1 and type(typ)is dict and set(typ)=={'sum'},'E_SCOPE','exact independently approved typed case')
 c=q[0];vals={}
 for ch in d['channels']:
  sel=selector(ch);p=tuple(sel['value_path']);v=c['observations'][ch['id']]
  need(p not in vals and len(v)==1,'E_SCOPE','complete distinct independently approved scalar path required'); vals[p]=v[0]['value']
 k=vals.get(('case',));need(type(k)is str and k in typ['sum'],'E_SCOPE','independent approved exact case tag')
 t=typ['sum'][k];need(type(t)is dict and set(t)=={'record'}and all(type(z)is str and z in typed.SCALARS for z in t['record'].values()),'E_SCOPE','complete closed scalar variant payload required')
 need(set(vals)=={('case',)}|{('value',n)for n in t['record']},'E_SCOPE','not every exact independent result leaf approved; no complete Gate example may be constructed')
 v={'case':k,'value':{n:vals[('value',n)]for n in t['record']}}
 need(typed.validate_value(typ,v),'E_TYPE','complete independently specified result violates checked return type')
 return c['id'],v

def run_actual(ws,snap,src,rev,wire,registry,tgoals,tviews,bgoals,bviews,p,a,expected=None):
 p.mkdir()
 with tempfile.TemporaryDirectory(prefix='locked-pure-diagnostic-',dir=p)as td:
  t=flow.transport(ws,src,rev,wire,Path(td)/'transport',registry)
  f=t['ir']['functions'][t['ir']['entry']]
  need(t['ir']['schema']==5 and not f['type_params']and f['exits']==['value']and typed.check_type(f['returns'])and type(f['returns'])is dict and 'sum'in f['returns'],'E_SCOPE','exact closed pure typed root result only')
  t['type']=f['returns'];t['type_sha256']=sha(t['type']);t['reg']=registry
  # Before actual root execution, freeze the complete separately approved
  # values, checked type and exact root inputs. This is not original Gate.
  wanted={}
  for g in tgoals:
   d=tviews[g['id']];i,v=exact_expected(d,g['args'],t['type']);wanted[sha(g['args'])]={'case_id':i,'root':d['root_def_id'],'args':g['args'],'expected':v}
  if expected is not None:need(wanted==expected,'E_PIN','independently approved complete typed expected changed')
  w=save(p/'independent-complete-expected-before-actual.json',wanted);wh=raw(w);rows=[]
  bg={sha(g['args']):g for g in bgoals}
  for g in tgoals:
   k=sha(g['args']); b=bg[k];need(raw(w)==wh,'E_PIN','independent complete values changed')
   out=p/g['id'];out.mkdir();opt=copy.copy(a);opt.trace_limit=min(a.trace_limit,64)
   with tempfile.TemporaryDirectory(prefix='typed-actual-',dir=out)as dd:
    j=Path(dd)/'typed';final=typed.observe(t,g,tviews[g['id']],j,opt)
    if final['status']!='UNKNOWN':
     v=read(j/'source.stdout')['value'];i=read(j/'ir.stdout')['value'];need(v==i and sha(v)==final['actual_final_result_sha256'],'E_EVIDENCE','complete actual typed source/IR result differs')
    else:v=None
   save(out/'typed.json',final)
   br=branch.observe(t,registry,b,bviews[b['id']],out/'branch',a)
   if 'actual_final_result_sha256'in br and v is not None:need(sha(v)==br['actual_final_result_sha256'],'E_EVIDENCE','separate branch and typed actual result differ')
   row={'input_sha256':k,'original_gate_member':False,'independent_expected':wanted[k]['expected'],'actual_complete_result':v,'final':final,'branch':br,'actual_source_checked_ir_equal':v is not None and final.get('actual_source_ir_complete_typed_result_equal',False)and br.get('actual_source_ir_agreement',False)}
   save(out/'diagnostic-observation.json',row);rows.append(row)
  save(p/'transport-receipt.json',t['receipt'])
  return rows,t['receipt'],wanted

def original_gate(ws,snap,src,prep,scope,p,tx):
 import flat_profile
 # Original gate and its existing prepublication approval hook, on an
 # isolated diagnostic object. No official authoring preview/token, no CAS.
 report={'schema':'bind.private-locked-rule-diagnostic-v1','program':flat_profile.pin(snap),'candidate_source_sha256':sha(src),'approval_impact':prep['impact'],'publication':'NOT_PUBLISHED'}
 try:
  gate,_=ws.impl.profile.validate(snap,src,prep,report)
  need(gate['status']=='tested'and gate['program_sha']==sha(src)and gate['spec_sha']==scope['approved_policy_sha256']and gate['checked']['checked_ir_sha256']==tx['checked_ir_sha256']and len(gate['cases'])==len(snap['gate']['cases']),'E_GATE','exact original Gate proof differs')
  save(p/'actual-original-gate.json',gate);return {'status':'TESTED','cases':len(gate['cases']),'gate_sha256':sha(gate)}
 except Exception as e:
  if not hasattr(e,'code'):raise
  r={'status':'REJECTED'if e.code=='E_VALIDATOR'else'UNKNOWN','code':e.code,'reason':str(e)};ev=getattr(e,'evidence',None)
  if ev is not None:save(p/'actual-original-gate-rejection.json',ev);r['evidence_sha256']=sha(ev)
  return r

def invoke(a,Workspace,exact_config,read_json,cli):
 need(all(raw(m.__file__)==PINS[k]for k,m in [('paired',pair),('branch',branch),('typed',typed),('flow',flow)]),'E_ENGINE','exact previously verified diagnostic and observer components')
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')==typed.PROFILE,'E_SCOPE','exact pure locked ordinary authority only')
 need(1<=a.trace_limit<=16384 and 1<=a.budget<=5000000,'E_RESOURCE','bounded pure diagnostics')
 req=read_json(a.request);rh=raw(a.request)
 need(type(req)is dict and set(req)=={'schema','diagnostic_scope','original_policy_sha256','sites','typed_goals','branch_goals'}and req['schema']==SCHEMA and req['diagnostic_scope']==DIAGNOSTIC_SCOPE and rh==a.request_sha256,'E_SCOPE','explicit separate pure read-only diagnostic request, not original Gate admission')
 tg,bg=req['typed_goals'],req['branch_goals'];need(type(tg)is list and type(bg)is list and 1<=len(tg)==len(bg)<=4,'E_RESOURCE','bounded matched independent typed/branch diagnostic catalog')
 need(not a.output.exists(),'E_OUTPUT','new private evidence directory');out=a.output;out.mkdir();ws=Workspace(cfg,write=False)
 try:
  import flat_profile
  pin=read_json(a.pin);snap=ws.read(pin);sc=typed.scope(ws,snap);need(req['original_policy_sha256']==sc['approved_policy_sha256'],'E_STALE','exact immutable original Gate authority')
  g=snap['gate'];reg=snap['relation_report']['identity_registry'];proof=snap['relation_report']['library_lock_provenance'];sites=inspect(snap,req['sites'],proof)
  tv,tp=typed.previous.goal_views(cli,tg,out);bv,bp=branch.goal_views(cli,bg,out)
  # Explicit host-selected independently approved goal inputs only.
  # Deliberately not original Gate membership, and restricted to the actual
  # pure root + no user/environment/capability state via typed.scope.
  tkeys={(tv[z['id']]['root_def_id'],sha(z['args']))for z in tg};bkeys={(bv[z['id']]['root_def_id'],sha(z['args']))for z in bg}
  existing={(z['entry'],sha(z['args']))for z in ws.impl.policy.doc['cases']}
  need(len(tkeys)==len(tg)==len(bkeys)and tkeys==bkeys and not(tkeys&existing),'E_SCOPE','exact same independent omitted diagnostic catalog, never claim original Gate admission')
  locs={(z['owner_definition'],z['branch_path'])for z in sites}
  need(all({(selector(c)['def_id'],selector(c)['source_path'])for c in d['channels']}==locs for d in bv.values()),'E_SCOPE','both explicit independent branch channels must correspond to exact selected sites')
  pre=save(out/'separate-independent-diagnostic-before-candidate.json',{'request_sha256':rh,'program':pin,'original_policy_sha256':sc['approved_policy_sha256'],'original_gate_cases':len(g['cases']),'typed_goal_pins':tp,'branch_goal_pins':bp,'diagnostic_scope':DIAGNOSTIC_SCOPE,'sites':sites,'catalog_keys':sorted(tkeys)});ph=raw(pre)
  baseline,bt,wanted=run_actual(ws,snap,snap['source'],pin['revision'],{'standard_source_sha256':sha(snap['source']),'transport_source_sha256':g['transport_source_sha256'],'checked_ir_sha256':g['checked']['checked_ir_sha256']},reg,tg,tv,bg,bv,out/'accepted',a)
  need(raw(pre)==ph,'E_PIN','independent diagnostic scope changed before candidate')
  b,changes=pair.compound(snap,sites,[z['new_literal']for z in sites],proof,{})
  prep=ws.impl.engine.prepare(b,pin['revision']+1);flat_profile.approval.require_approved(prep['impact'])
  rows,tx,_=run_actual(ws,snap,b,pin['revision']+1,{'standard_source_sha256':sha(b),'transport_source_sha256':prep['transport_source_sha256'],'checked_ir_sha256':prep['check']['checked_ir_sha256']},reg,tg,tv,bg,bv,out/'candidate',a,wanted)
  gt=original_gate(ws,snap,b,prep,sc,out,tx)
  baseline_by={x['input_sha256']:x for x in baseline};suggestions=[];anchors=[]
  for r in rows:
   k=r['input_sha256'];v=baseline_by[k];expected=wanted[k]
   if v['actual_source_checked_ir_equal'] and r['actual_source_checked_ir_equal']and v['actual_complete_result']==expected['expected']and v['final']['status']=='MATCH'and r['final']['status']=='CONFLICT'and r['actual_complete_result']!=expected['expected']:
    # Complete value independently approved; not inferred from any output.
    suggestions.append({'candidate_gate_case':{'id':'diagnostic-'+expected['case_id'],'entry':expected['root'],'args':expected['args'],'expected':expected['expected']},'status':'INDEPENDENT_DIAGNOSTIC_SUGGESTION_NOT_ORIGINAL_GATE_APPROVAL','input_sha256':k,'original_gate_member':False,'actual_candidate_complete_result':r['actual_complete_result']})
   if v['branch']['status']=='MATCH' and r['branch']['status']=='CONFLICT'and v['branch'].get('complete_event_stream')and r['branch'].get('complete_event_stream'):
    old={x['stable_branch_node_id']:x for x in v['branch']['observations']}
    for x in r['branch']['observations']:
     i=x.get('stable_branch_node_id');z=old.get(i)
     if z and z['status']=='MATCH'and x['status']=='CONFLICT'and x['expected']==z['expected']and x['checked_pc']==z['checked_pc']and all(x[q]==z[q] for q in ('true_successor_pc','false_successor_pc','selector')):
      anchors.append({'input_sha256':k,'branch_node_id':i,'checked_pc':x['checked_pc'],'expected':x['expected'],'accepted_actual':z['actual_retained_events'],'candidate_actual':x['actual_retained_events']})
  final_gap=gt['status']=='TESTED' and len(suggestions)==len(tg)
  anchored={x['branch_node_id']for x in anchors}=={x['branch_node_id']for x in sites}
  # No locality proof from a truncated trace. A separately complete typed
  # conflict still supports an unapproved new-test suggestion.
  status='VERIFIED_ORIGINAL_GATE_PASSED_INDEPENDENT_RULE_GAP'if final_gap and anchored else'UNKNOWN'
  need(ws.read(pin)==snap and typed.scope(ws,snap)==sc and typed.previous.goal_views(cli,tg)[1]==tp and branch.goal_views(cli,bg)[1]==bp and raw(pre)==ph and raw(a.request)==rh,'E_STALE','original source, policy, lock or separate approval changed')
  rep={'ok':True,'schema':'bind.standard-locked-rule-coverage-gap-report-v1','program':pin,'status':status,'verified_complete_independent_final_gap':final_gap,'complete_two_branch_localization':anchored,'diagnostic_scope':DIAGNOSTIC_SCOPE,'original_gate_policy_sha256':sc['approved_policy_sha256'],'original_gate_cases':len(g['cases']),'original_gate_membership_of_diagnostic_inputs':False,'typed_goal_pins':tp,'branch_goal_pins':bp,'original_transport':bt,'sites':sites,'accepted':baseline,'candidate':{'candidate_source_sha256':sha(b),'transport':tx,'individual_original_leaf_transforms':changes,'identity_registry_and_lock_ports_preserved':True,'original_gate':gt,'actual':rows},'exact_branch_conflict_anchors':anchors,'unapproved_gate_case_suggestions':suggestions if final_gap else[],'publication':'NOT_PUBLISHED','approval_granted':False,'publishable_preview_token':None,'scope':'separately explicit pure diagnostic inputs, never original Gate admission; no actual new policy, arbitrary input generation or global branch reachability'}
  save(out/'standard-locked-rule-coverage-gap.json',rep);return rep,0
 finally:ws.close()
