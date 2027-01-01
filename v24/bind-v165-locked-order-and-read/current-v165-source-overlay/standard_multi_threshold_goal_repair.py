"""Infer exact threshold from independent multi-root branch goals, not old
numeric behavior. Only first actual activation of an exact load/const/compare
branch at frame start. Original Gate remains authoritative. No publication."""
from pathlib import Path
from types import SimpleNamespace
from experiments.object_view import need,sha,canon
import standard_multi_goal_workflow as multi
import branch_witness as smt
import call_flow_evidence as cf
from standard_goal_workflow import raw,save,read,prior
from goal_leaf_profile import selector,validate_common
MULTI='81ef32d34ea48bed1de16e8e3c1f7196f85888d684d25a4c25653d0a6ab6a026'
SCHEMA='bind.standard-multi-threshold-goal-repair-v1'
OPS={'ge':'>=','gt':'>','le':'<=','lt':'<'}
def register(subs):
 p=subs.add_parser('standard-multi-threshold-goal-repair',help='solve single explicit stable i64 threshold interval using independently approved multi-root branch targets; private draft only')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=4096);p.add_argument('--max-states',type=int,default=12000);p.add_argument('--solver-ms',type=int,default=250);p.add_argument('--loop-backedges',type=int,default=8)

def goal_views(cli,goals,p=None):
 out={};pins={};buckets={}
 for g in goals:
  need(type(g)is dict and set(g)=={'id','store','revision','approved_sha256','args'} and prior.valid_id(g['id'])and g['id']not in out and type(g['revision'])is int and g['revision']>0 and type(g['args'])is dict,'E_INPUT','exact explicit approved root input')
  s=Path(g['store']);need(s.is_file()and s.stat().st_size<=64*1024*1024,'E_INPUT','bounded independent GoalStore')
  h=raw(s);hd,rc=multi.command(p,'head-'+g['id'],[cli,'goal','view','--store',s,'--head']);a,ac=multi.command(p,'approved-'+g['id'],[cli,'goal','view','--store',s,'--approved','--revision',g['revision']])
  need(rc==ac==0 and hd and a and hd.get('ok')and a.get('ok'),'E_TARGET','actual independent goal read failed')
  v=a['value'];d=v['object'];need(v['pin']==hd['value']and v['pin']['approved_sha256']==g['approved_sha256']==sha(d)and raw(s)==h,'E_STALE','current independent approved target changed')
  validate_common(d);need(not d['edges']and all(selector(c)and selector(c)['kind']in ('branch_condition','return_value')and selector(c)['schema']==multi.LEAF for c in d['channels'])and all(e['kind']=='observed_order'for c in d['cases']for e in c['edges']),'E_SCOPE','only exact independent ordinary branch/root result goals')
  out[g['id']]=d;pins[g['id']]={'goal_pin':v['pin'],'raw_goal_store_sha256':h}
  b=buckets.setdefault((d['root_def_id'],str(s.resolve()),g['revision'],g['approved_sha256']),{'want':[c['input_sha256']for c in d['cases']],'have':[]});b['have'].append(sha(g['args']))
 need(all(sorted(b['want'])==sorted(b['have'])and len(set(b['have']))==len(b['have'])for b in buckets.values()),'E_SCOPE','complete explicit approved input set per independent GoalStore')
 need(len({k[0]for k in buckets})==len(buckets)==len({k[1]for k in buckets}),'E_SCOPE','one independent approval store per root')
 return out,pins

def shape(ds,reg,req,ts):
 n=reg['live'].get(req['node_id']);need(n and n['kind']=='expr','E_STALE','exact current stable threshold leaf')
 f=n['definition_id'];p=n['path'];need(p==['body',0,'cond','args',1],'E_SCOPE','exact first frame branch RHS literal only')
 body=ds[f]['body'];st=body[0];c=st['cond'];x=c['args'][1];port=c['args'][0].get('id')
 need(st['op']=='activate' and st['mode']=='once' and c.get('op')=='prim' and c.get('name')in OPS and len(c['args'])==2 and c['args'][0]=={'op':'ref','id':port} and port in ds[f]['ports']and ds[f]['ports'][port]['type']=='i64' and x.get('op')=='const'and type(x.get('value'))is int and sha(x)==req['old_node_sha'],'E_SCOPE','exact existing declared i64 input compared to selected literal')
 path=prior.path_text(f,['body',0]);lp=prior.path_text(f,p);abi=ds[f]['ports'][port]['abi_name'];rows={}
 for root,t in ts.items():
  ff=next((z for z in t['ir']['functions']if z['id']==f),None)
  if not ff:continue
  cc=ff['code'];pp=[z for z in ff['ports']if z['id']==abi and z['type']=='i64']
  need(len(pp)==1 and len(cc)>=4 and [i['op']for i in cc[:4]]==['load','const','prim','jump_false']and cc[0]['a']==pp[0]['slot']and cc[1]['path']==lp and cc[1]['literal']==x['value']and cc[2]['primitive']==c['name']and cc[2]['b']==2 and cc[3]['path']==path and len([i for i in cc if i['path']==lp])==1,'E_SCOPE','exact checked first load, literal, compare, branch shape in every linked root')
  rows[root]={'pc':3,'path':path,'slot':pp[0]['slot']}
 need(rows,'E_SCOPE','threshold owner must link to actual approved root')
 return {'node_id':req['node_id'],'owner':f,'port_id':port,'abi_name':abi,'old_value':x['value'],'comparison':c['name'],'literal_path':lp,'branch_path':path,'linked_roots':rows}

def observe(goals,views,ts,loc,p,a):
 p.mkdir();plans=[]
 for g in goals:
  f=views[g['id']]['root_def_id'];pred=multi.fixed_prediction(ts[f],g['args'],a)
  plans.append({'goal':g['id'],'root':f,'args':g['args'],'predict':pred})
 pp=save(p/'frozen-prediction.json',plans);ph=raw(pp)
 # Freeze all independent actual path predictions before new observation.
 return plans,pp,ph

def execute(goals,views,ts,loc,p,a,pred):
 plans,pp,ph=pred;rows={f:[]for f in ts};constraints=[]
 for g,q in zip(goals,plans):
  need(raw(pp)==ph,'E_PIN','frozen prediction changed');f=q['root'];doc=views[g['id']];t=ts[f];r=multi.actual(t,p/g['id'],q['args'],q['predict']['prediction'],a.trace_limit)
  if r['status']!='VERIFIED_COMPLETE':al={'status':'unknown','reason':'actual fixed/observer and predicted path proof incomplete'}
  else:al=multi.align(t,r,q['args'],doc)
  row={'goal_id':g['id'],'args_sha256':sha(g['args']),'actual_value':r.get('value'),'status':al['status'],'alignment':al,'prediction_raw_sha256':ph,'actual_verified_complete':r['status']=='VERIFIED_COMPLETE','constraint':None}
  if r['status']=='VERIFIED_COMPLETE' and f in loc['linked_roots']:
   cs=[x for x in doc['cases']if x['input_sha256']==sha(g['args'])];need(len(cs)==1,'E_PIN','exact approved input')
   sel=[c for c in doc['channels']if selector(c)['kind']=='branch_condition'and selector(c)['def_id']==loc['owner']and selector(c)['source_path']==loc['branch_path']]
   # One exact required first branch. Do not use later occurrences or a
   # selector from old behavior to constrain the mutation.
   if len(sel)==1 and len(cs[0]['observations'][sel[0]['id']])==1:
    want=cs[0]['observations'][sel[0]['id']][0]['value'];need(type(want)is bool,'E_SCOPE','independent branch Bool expected')
    e=r['events'];acts=[x for x in e if x['kind']=='activation'and x['definition']==loc['owner']];br=[x for x in e if x['kind']=='branch'and x['definition']==loc['owner']and x['pc']==3 and x['path']==loc['branch_path']]
    if len(acts)==len(br)==1 and acts[0]['context']==br[0]['context']:
     act=acts[0];b=br[0];v=cf.scalar(act['inputs'][loc['abi_name']]);actual=b['condition'];comp=loc['comparison'];computed={'ge':v>=loc['old_value'],'gt':v>loc['old_value'],'le':v<=loc['old_value'],'lt':v<loc['old_value']}[comp]
     need(type(v)is int and actual==computed,'E_EVIDENCE','actual verified first activation original predicate differs')
     c={'root':f,'goal_id':g['id'],'channel':sel[0]['id'],'explicit_expected_branch':want,'actual_branch':actual,'actual_input_value':v,'helper_port_id':loc['port_id'],'abi_name':loc['abi_name'],'activation_context':act['context'],'activation_seq':act['seq'],'actual_branch_seq':b['seq'],'actual_branch_pc':b['pc'],'actual_callsite':act.get('callsite'),'actual_checked_ir_sha256':t['h']}
     constraints.append(c);row['constraint']=c
  rows[f].append(row)
 def status(rs):return 'UNKNOWN'if not rs or any(x['status']=='unknown'for x in rs)else'CONFLICT'if any(x['status']=='conflict'for x in rs)else'MATCH'
 report={f:{'status':status(rs),'cases':rs}for f,rs in rows.items()};save(p/'observed.json',report);return report,constraints

def solve(family,loc,rows,ms):
 lo,hi=family['min'],family['max'];op=loc['comparison'];g=[smt.expr('<=',smt.integer(lo),'p0'),smt.expr('<=','p0',smt.integer(hi))]
 for r in rows:
  v,w=r['actual_input_value'],r['explicit_expected_branch'];x=smt.expr(OPS[op],smt.integer(v),'p0');g.append(x if w else smt.expr('not',x))
  if op=='ge':
   if w:hi=min(hi,v)
   else:lo=max(lo,v+1)
  elif op=='gt':
   if w:hi=min(hi,v-1)
   else:lo=max(lo,v)
  elif op=='le':
   if w:lo=max(lo,v)
   else:hi=min(hi,v-1)
  else:
   if w:lo=max(lo,v+1)
   else:hi=min(hi,v)
 out={'status':'UNKNOWN','necessary_interval':{'min':lo,'max':hi},'queries':[],'constraint_count':len(rows),'unique_value':None}
 if not rows:return {**out,'reason':'no actual exact approved first-branch constraints'}
 try:
  s=smt.Solver([('p0','Int')],ms);x=s.run(g,True);out['queries'].append(x)
  if x['status']=='unsat':
   need(lo>hi,'E_EVIDENCE','interval/SMT feasibility disagree');return {**out,'reason':'no value in explicit family satisfies necessary constraints'}
  if x['status']!='sat':return {**out,'reason':'SMT unknown'}
  t=x['model'].get('p0');need(type(t)is int and lo<=t<=hi,'E_EVIDENCE','model outside exact interval')
  y=s.run(g+[smt.expr('not',smt.expr('=','p0',smt.integer(t)))],True);out['queries'].append(y)
  if y['status']=='unsat':
   need(lo==hi==t,'E_EVIDENCE','interval/SMT uniqueness disagree');return {**out,'status':'UNIQUE_NECESSARY_FAMILY_VALUE','unique_value':t}
  if y['status']=='sat':
   v=y['model'].get('p0');need(type(v)is int and lo<=v<=hi and v!=t,'E_EVIDENCE','second necessary model differs');return {**out,'feasible_necessary_values':[t,v],'reason':'multiple necessary models; remaining behavior not proved'}
  return {**out,'reason':'SMT uniqueness unknown'}
 except OSError:return {**out,'reason':'solver unavailable'}

def invoke(a,Workspace,exact_config,read_json,cli):
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')==multi.PROFILE,'E_SCOPE','exact ordinary multi-root editor only')
 need(raw(multi.__file__)==MULTI and 1<=a.trace_limit<=16384 and 1<=a.max_states<=30000 and 1<=a.solver_ms<=1000 and 1<=a.loop_backedges<=16,'E_ENGINE','exact original observer and bounded solver/trace required')
 req=read_json(a.request);rh=raw(a.request);need(type(req)is dict and set(req)=={'schema','node_id','old_node_sha','family','goals'}and req['schema']==SCHEMA and rh==a.request_sha256 and type(req['goals'])is list and 1<=len(req['goals'])<=12,'E_INPUT','exact explicit request')
 family=req['family'];need(type(family)is dict and set(family)=={'kind','min','max'}and family['kind']=='i64_rhs_threshold'and type(family['min'])is type(family['max'])is int and smt.LO<=family['min']<=family['max']<=smt.HI,'E_SCOPE','explicit bounded i64 mutation family only')
 need(not a.output.exists(),'E_OUTPUT','new private evidence directory');out=a.output;out.mkdir();ws=Workspace(cfg,write=False)
 try:
  import standard_direct_large as direct
  pin=read_json(a.pin);snap=ws.read(pin);trace=multi.scope(ws,snap,cli);src=snap['source'];reg=snap['relation_report']['identity_registry'];ds=direct.canonical_defs(snap);pr=direct.wire_from_direct(src)[1]
  views,gpins=goal_views(cli,req['goals'],out);tt=multi.transports(ws,src,pin['revision'],snap['gate'],out/'accepted',trace)
  approved={(c['entry'],sha(c['args']))for c in ws.impl.policy.doc['cases']};need(all((views[g['id']]['root_def_id'],sha(g['args']))in approved for g in req['goals']),'E_SCOPE','independent exact supplied input is not original approved numeric Gate case')
  cats={f:multi.catalog(snap,pin,t)for f,t in tt.items()}
  for doc in views.values():
   cat=cats[doc['root_def_id']]
   need(all(len([x for x in cat['choices']if x['selector']==ch['runtime_leaf']])==1 for ch in doc['channels']),'E_STALE','exact current independent branch/root endpoint absent or ambiguous')

  loc=shape(ds,reg,req,tt);p=out/'baseline';res,rows=execute(req['goals'],views,tt,loc,p,a,observe(req['goals'],views,tt,loc,p,a))
  proof=solve(family,loc,rows,a.solver_ms);plan={'program':pin,'request_sha256':rh,'family':family,'family_cardinality_decimal':str(family['max']-family['min']+1),'checked_mutation_site':loc,'observed_necessary_constraints':rows,'proof':proof,'approved_goal_pins':gpins}
  pp=save(out/'frozen-repair-plan.json',plan);ph=raw(pp)
  result={'ok':True,'schema':'bind.standard-multi-threshold-goal-repair-report-v1','program':pin,'approved_policy_sha256':snap['approved_spec_sha'],'approved_goal_pins':gpins,'baseline':res,'proof':proof,'frozen_repair_plan_sha256':ph,'necessary_constraints':rows,'family_cardinality_decimal':plan['family_cardinality_decimal'],'mutation_site':loc,'status':'UNKNOWN','proposal':None,'publication':'NOT_PUBLISHED','approval_granted':False,'scope':'finite independently specified case obligations, explicit bounded single threshold family; no global behavior/approval/publish claim'}
  if proof['status']=='UNIQUE_NECESSARY_FAMILY_VALUE' and all(r['status']in ('MATCH','CONFLICT')for r in res.values())and any(r['status']=='CONFLICT'for r in res.values())and any(x['explicit_expected_branch']!=x['actual_branch']for x in rows):
   need(raw(pp)==ph,'E_PIN','frozen threshold inference changed');v=proof['unique_value'];ed={'op':'standard_replace_leaf_v1','node_id':req['node_id'],'old_node_sha':req['old_node_sha'],'value':{'op':'const','value':v}};p=out/'candidate';p.mkdir()
   try:
    b,prep,pv=ws.impl.profile.plan(snap,ed);ws.impl.profile.require_ready(pv,pv['preview_token']);need(sha(pv['identity_registry'])==sha(reg)and sha(direct.wire_from_direct(b)[1])==sha(pr),'E_GATE','original stable NodeID/ports changed')
    save(p/'preview.json',pv);lock={'program_sha':sha(b),'multi_entry':{'primary':prep['primary'],'entry_graph_sha256':prep['projection']['entry_graph_sha256'],'entries':{f:{'transport_source_sha256':x['source_sha256'],'checked_ir_sha256':x['check']['checked_ir_sha256']}for f,x in prep['entries'].items()}}}
    save(p/'prepared-transport-lock-not-gate.json',lock);ts=multi.transports(ws,b,pin['revision']+1,lock,p/'prepared',trace);ll=shape(direct.defs_raw(b),reg,{**req,'old_node_sha':sha(ed['value'])},ts)
    need({k:z for k,z in ll.items()if k!='old_value'}=={k:z for k,z in loc.items()if k!='old_value'},'E_DIFF','candidate changed exact threshold identity')
    ccats={f:multi.catalog(snap,None,t)for f,t in ts.items()}
    for doc in views.values():
     f=doc['root_def_id'];multi.same_choices(cats[f],ccats[f],doc)

    d=p/'actual';pred=observe(req['goals'],views,ts,ll,d,a)
    need(raw(pp)==ph,'E_PIN','frozen threshold changed before actual Gate')
    gt,_=ws.impl.profile.validate(snap,b,prep,pv);save(p/'actual-gate.json',gt)
    need(gt['status']=='tested'and gt['spec_sha']==snap['approved_spec_sha']and gt['program_sha']==sha(b)and len(gt['cases'])==len(snap['gate']['cases'])and set(gt['multi_entry']['entries'])==set(ts)and all(gt['multi_entry']['entries'][f]['checked_ir_sha256']==ts[f]['h']for f in ts),'E_GATE','complete actual original all-root Gate differs')
    rr,cc=execute(req['goals'],views,ts,ll,d,a,pred);result['candidate']={'edit':ed,'roots':rr,'candidate_source_sha256':sha(b),'original_gate_cases':len(gt['cases']),'actual_gate_status':gt['status']}
    # Necessary constraints are sufficient only after full real validation,
    # including all independent observed roots and actual branch predicates.
    if all(x['status']=='MATCH'for x in rr.values())and {(x['root'],x['goal_id'],x['channel'],x['actual_input_value'])for x in rows}=={(x['root'],x['goal_id'],x['channel'],x['actual_input_value'])for x in cc} and all(x['actual_branch']==x['explicit_expected_branch']for x in cc):
     result.update(status='VERIFIED_UNIQUE_MULTI_ROOT_THRESHOLD_DRAFT',proposal=result['candidate'])
   except Exception as e:
    if not hasattr(e,'code'):raise
    result['candidate']={'status':'UNKNOWN','code':e.code,'reason':str(e)}
  need(ws.read(pin)==snap and raw(a.request)==rh and goal_views(cli,req['goals'])[1]==gpins and multi.scope(ws,snap,cli)==trace and raw(multi.__file__)==MULTI,'E_STALE','original project/independent approved goals changed')
  save(out/'standard-multi-threshold-goal-repair.json',result);return result,0
 finally:ws.close()
