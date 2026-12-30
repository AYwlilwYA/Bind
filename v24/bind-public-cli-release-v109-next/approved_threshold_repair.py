"""Exact independently approved single-threshold repair family.

Never use old behavior as a requirement. Accept only actual checked
load(port), const(T), comparison, two distinct const values, select, end.
Direct approved helper cases constrain T. Solve bounded i64 interval and
independent SMT SAT/excluded-model UNSAT. Only a unique family value can
become a read-only repair draft, then actual existing Project Gate and
source + independent IR trace must pass. No approval/publication.
"""
from pathlib import Path
from types import SimpleNamespace
import copy
from experiments.object_view import need,sha,canon
import rule_coverage_gap as gap
import branch_witness as smt
import typed_symbolic_witness as sw
GAP='4eaffe2790db362dee0ad9736d5c19450c908e9687f63bafee4b134041b1b625'
raw=gap.raw;read=gap.read;save=gap.save;command=gap.command;LO=sw.LO;HI=sw.HI
def register(subs):
 p=subs.add_parser('approved-threshold-repair',help='derive unique constrained threshold repair from exact approved helper cases, never publish')
 p.add_argument('--workspace',type=Path,required=True);p.add_argument('--pin',type=Path,required=True);p.add_argument('--request',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
 p.add_argument('--max-steps',type=int,default=5000);p.add_argument('--solver-ms',type=int,default=1000);p.add_argument('--trace-limit',type=int,default=4096)
 p.add_argument('--audit-ambiguity',action='store_true',help='read-only actual Gate for at most two feasible threshold samples, never select an ambiguous repair')
def shape(ir,ch):
 f=next((f for f in ir['functions']if f['id']==ch['definition_id']),None)
 need(f is not None and f['exits']==['value']and f['returns']=='i64'and not f['effect_mask']and not f['type_params']and not f['may_pause']and not f['requires_atomic']and len(f['ports'])==1 and f['ports'][0]['id']==ch['port_id']and f['ports'][0]['type']=='i64','E_SCOPE','exact one loaded i64 helper port required')
 c=f['code'];need(len(c)==7 and [i['op']for i in c]==['load','const','prim','const','const','prim','end']and [i['pc']for i in c]==list(range(7)),'E_SCOPE','exact checked load/threshold/comparison/two constants/select/return mutation family required')
 need(c[0]['a']==f['ports'][0]['slot']and ch['literal_pc']==1 and ch['comparison_pc']==2 and type(c[1]['literal'])is int and c[1]['literal']==ch['candidate_value']and c[2]['primitive']==ch['comparison']and c[2]['b']==2 and ch['comparison']in ('ge','gt','le','lt')and all(type(c[i]['literal'])is int for i in (3,4))and c[3]['literal']!=c[4]['literal']and c[5]['primitive']=='select'and c[5]['b']==3 and c[6]['a']==0,'E_SCOPE','checked scalar threshold family does not match')
 return {'definition_id':f['id'],'port_id':ch['port_id'],'comparison':ch['comparison'],'threshold_pc':1,'true_value':c[3]['literal'],'false_value':c[4]['literal']}
def constraints(family,rules,lo,hi):
 x='p0';guards=[smt.expr('and',smt.expr('<=',smt.integer(lo),x),smt.expr('<=',x,smt.integer(hi)))];table=[];unsupported=[]
 op={'ge':'>=','gt':'>','le':'<=','lt':'<'}[family['comparison']]
 for r in rules:
  a=r['args'];v=a.get(family['port_id'])if type(a)is dict else None;y=r['expected']
  if type(a)is not dict or set(a)!={family['port_id']}or type(v)is not int or not LO<=v<=HI or type(y)is not int or y not in (family['true_value'],family['false_value']):
   unsupported.append(r['id']);continue
  flag=y==family['true_value'];expr=smt.expr(op,smt.integer(v),x);g=expr if flag else smt.expr('not',expr);guards.append(g)
  # Mathematical integer upper/lower bounds; no i64 wrap on +/-1 edge.
  if op=='>=':
   if flag:hi=min(hi,v);bound=['<=',v]
   else:lo=max(lo,v+1);bound=['>=',v+1]
  elif op=='>':
   if flag:hi=min(hi,v-1);bound=['<=',v-1]
   else:lo=max(lo,v);bound=['>=',v]
  elif op=='<=':
   if flag:lo=max(lo,v);bound=['>=',v]
   else:hi=min(hi,v-1);bound=['<=',v-1]
  else:
   if flag:lo=max(lo,v+1);bound=['>=',v+1]
   else:hi=min(hi,v);bound=['<=',v]
  table.append({'case_id':r['id'],'exact_input':a,'independent_expected':y,'required_comparison':flag,'threshold_bound':bound,'smt_guard':g})
 return guards,table,unsupported,lo,hi
def solve(family,rules,lo,hi,ms):
 g,t,u,l,h=constraints(family,rules,lo,hi);out={'constraints':t,'unsupported_exact_helper_cases':u,'computed_interval':{'min':l,'max':h}if t and not u else None,'queries':[],'status':'UNKNOWN','unique_value':None,'feasible_sample_values':[],'scope':'only explicit same checked loaded port/comparator/two branch constants, bounded i64 threshold; direct independently approved helper cases'}
 if not t:out['reason']='no independently approved direct helper rule supplies a threshold constraint';return out
 if u:out['reason']='some independently approved helper cases not expressible by exact checked family';return out
 try:s=smt.Solver([('p0','Int')],ms);p=s.run(g,True);out['queries'].append(p)
 except OSError as e:out['reason']='solver unavailable: '+str(e);return out
 if p['status']=='unsat':
  need(l>h,'E_EVIDENCE','SMT and exact threshold interval disagree');out['reason']='no threshold in explicit mutation family satisfies exact helper rules; no global repair claim';return out
 if p['status']!='sat':out['reason']='solver unknown';return out
 x=p['model'].get('p0');need(type(x)is int and l<=x<=h,'E_EVIDENCE','SMT threshold model outside exact interval')
 q=s.run(g+[smt.expr('not',smt.expr('=','p0',smt.integer(x)))],True);out['queries'].append(q)
 if q['status']=='unsat':
  need(l==h==x,'E_EVIDENCE','SMT uniqueness and interval disagree');out.update(status='UNIQUE_IN_EXPLICIT_FAMILY',unique_value=x,reason=None)
 elif q['status']=='sat':
  y=q['model'].get('p0');need(type(y)is int and l<=y<=h and y!=x and l<h,'E_EVIDENCE','second SMT threshold model differs')
  # Audit two feasible boundary neighbors (not selected repairs), with
  # actual gates if explicitly requested. Does not prefer old value.
  out.update(feasible_sample_values=[h,h-1],reason='multiple values satisfy direct approved helper constraints; no unique repair')
 else:out['reason']='uniqueness query unknown; no repair selected'
 return out
def invoke(a,Workspace,exact_config,read_json,ROOT,cli):
 need(raw(gap.__file__)==GAP and raw(sw.__file__)==gap.SW and raw(smt.__file__)==sw.SMT,'E_ENGINE','exact frozen V55/V51 solver required')
 need(1<=a.max_steps<=20000 and 1<=a.solver_ms<=1000 and 1<=a.trace_limit<=16384,'E_RESOURCE','bounded repair solver/trace requests')
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile') in ('typed-bundle-edit-v1','typed-bundle-node-edit-v1')and cfg.get('core_sha256')==gap.CORE,'E_SCOPE','exact accepted typed bundle authority')
 pin=read_json(a.pin);request=read_json(a.request);wr=raw(a.request)
 need(type(request)is dict and set(request)=={'schema','gap_request','mutation_family'}and request['schema']=='bind.approved-threshold-repair-v1','E_INPUT','explicit gap request and bounded threshold family')
 family=request['mutation_family'];need(type(family)is dict and set(family)=={'kind','min','max'}and family['kind']=='single_i64_comparison_threshold_v1'and type(family['min'])is type(family['max'])is int and LO<=family['min']<=family['max']<=HI,'E_INPUT','explicit i64 threshold mutation interval required')
 need(not a.output.exists(),'E_INPUT','new repair evidence directory required');out=a.output;out.mkdir();gp=out/'gap-request.json';save(gp,request['gap_request'])
 # Fresh actual V55 read-only candidate gate and old/new source/IR witness.
 g=gap.invoke(SimpleNamespace(workspace=a.workspace,pin=a.pin,request=gp,output=out/'gap',max_steps=a.max_steps,solver_ms=a.solver_ms,trace_limit=a.trace_limit,observe_approved_cases=False),Workspace,exact_config,read_json,ROOT,cli)
 ws=Workspace(cfg)
 try:
  old=ws.read(pin);pol=ws.impl.policy.doc;phash=ws.impl.policy.hash;need(g['approved_spec_sha256']==phash==sha(pol)==old['approved_spec_sha'],'E_PIN','exact independent approved policy differs')
  ch=g['change'];ir=read(out/'gap/candidate-checked-ir.json');need(sha(ir)==read(out/'gap/prediction.json')['candidate_checked_ir_sha256'],'E_PIN','actual bad candidate checked IR differs')
  sig=shape(ir,ch);rules=[r for r in pol['cases']if r['entry']==sig['definition_id']]
  result={'ok':True,'schema':'bind.approved-threshold-repair-v1','program':pin,'approved_spec_sha256':phash,'candidate_gap_status':g['status'],'gap_suggested_test':g['suggested_test'],'mutation_family':{**family,**sig},'family_cardinality_decimal':str(family['max']-family['min']+1),'status':'UNKNOWN','selected_repair':None,'actual_ambiguity_samples':[],'approval':'no new approval or publication'}
  if 'stable_node' in g:result['stable_node']=g['stable_node']
  # Incomplete actual V55 observations never authorize a repair. Old six
  # gap with no exact approved helper rules still records UNKNOWN.
  if g['status']!='INDEPENDENT_APPROVED_RULE_CONFLICT':
   proof={'status':'UNKNOWN','reason':'no independently approved direct helper rule; old behavior is not approval' if not rules else 'no fresh independently approved actual helper conflict; no repair selected','constraints':[],'queries':[],'unique_value':None,'feasible_sample_values':[]}
  else:proof=solve(sig,rules,family['min'],family['max'],a.solver_ms)
  plan={'schema':'bind.approved-threshold-repair-plan-v1','program':pin,'approved_spec_sha256':phash,'gap_prediction_sha256':g['prediction_raw_sha256'],'gap_candidate_source_sha256':g['candidate_source_sha256'],'request_raw_sha256':wr,'mutation_family':result['mutation_family'],'independent_helper_cases':rules,'proof':proof,'scope':'exact threshold family only; not global repair or approval'}
  pp=out/'repair-prediction.json';save(pp,plan);planh=raw(pp);result['repair_prediction_raw_sha256']=planh;result['proof']=proof
  core=ws.impl.engine.core;need(raw(core)==gap.CORE,'E_ENGINE','exact actual authority core differs')
  def audit(t,tag,root_trace=False):
   need(raw(pp)==planh,'E_PIN','frozen threshold solution changed')
   edit=copy.deepcopy(request['gap_request']['edit']);edit['new_value']=t;b,prepared,report=ws.impl.profile.plan(old,edit);ws.impl.profile.require_ready(report,report['preview_token'])
   if 'stable_node' in g:need(sha(report['identity_registry'])==g['stable_node']['identity_registry_sha256']and sha(report['port_registry'])==g['stable_node']['port_registry_sha256'],'E_GATE','actual repaired draft registry changed')
   p=out/tag;p.mkdir();save(p/'preview.json',report);sp=p/'draft.bundle.json';save(sp,b)
   # Independent checked graph of actual new draft, same exact literal family.
   xx,rc=command(p,'translate',[core,'translate',sp,'--expect-source-sha',sha(b),'--revision',pin['revision']+1]);need(rc==0 and xx and xx.get('ok')and xx['independent_transport_verified'],'E_TARGET_UNSUPPORTED','actual repair draft checked admission failed')
   z=xx['ir'];ih=sha(z);ip=p/'checked-ir.json';save(ip,z);need(ih==xx['checked_ir_sha256']==prepared['projection']['checked_ir_sha256'],'E_PIN','actual draft checked IR differs');zz,rc=command(p,'check-ir',[core,'check-ir',ip,'--expect-ir-sha',ih,'--revision',pin['revision']+1]);need(rc==0 and zz and zz['checked_ir_sha256']==zz['checked_ir_raw_sha256']==ih,'E_PIN','independent draft checked IR differs')
   if t!=ch['candidate_value']:
    d=gap.find_change(ir,z);need(d['definition_id']==sig['definition_id']and d['port_id']==sig['port_id']and d['literal_path']==ch['literal_path']and d['comparison']==sig['comparison']and d['old_value']==ch['candidate_value']and d['candidate_value']==t,'E_SCOPE','draft differs outside exact checked threshold family')
   else:need(z==ir,'E_PIN','identical threshold draft changed checked wire')
   correction={'threshold':t,'candidate_source_sha256':sha(b),'gate_status':'UNKNOWN','actual_rule_checks':[],'actual_root':None,'status':'UNKNOWN'}
   try:
    v,r=ws.impl.profile.validate(old,b,prepared,report);save(p/'gate.json',v);correction.update(gate_status='all_existing_approved_cases_tested_pass',gate_case_count=len(v['cases']))
   except Exception as e:
    if getattr(e,'code',None)!='E_VALIDATOR':raise
    save(p/'gate-rejected.json',e.evidence);correction['gate_status']='existing_independent_rule_conflict';correction['gate_conflict']={k:e.evidence[k]for k in ('case','expected','actual')};return correction
   if not root_trace:return correction
   def actual(label,entry,args):
    try:pred=gap.evaluate(z,entry,args,a.max_steps)
    except sw.model.Unknown:return None
    opts=['--entry',entry,'--args',canon(args).decode(),'--trace-limit',a.trace_limit,'--revision',pin['revision']+1,'--budget','15000000']
    x,rc=command(p,label+'-source',[core,'run',sp,'--expect-source-sha',sha(b),*opts]);y,rc2=command(p,label+'-ir',[core,'run-ir',ip,'--expect-ir-sha',ih,*opts])
    need(rc==rc2==0 and x and y and x.get('ok')and y.get('ok')and x['checked_ir_sha256']==y['checked_ir_sha256']==ih and x['source_sha256']==sha(b)and x['value']==y['value']and x['steps']==y['steps']and x['trace']['events']==y['trace']['events'],'E_EVIDENCE','actual repair draft source/IR differs')
    return x if gap.exact_events(x,pred,entry,pin['revision']+1)else None
   for i,r in enumerate(rules):
    x=actual('approved-helper-'+str(i),r['entry'],r['args'])
    correction['actual_rule_checks'].append({'case_id':r['id'],'entry':r['entry'],'args':r['args'],'expected':r['expected'],'actual':x['value']if x else None,'status':'observed_match'if x and x['value']==r['expected']else'conflict'if x else'unknown'})
   root=g['actual_root'];x=actual('repaired-root',root['entry'],root['args'])
   if x:
    helper=[e for e in x['trace']['events']if e['kind']=='activation'and e['definition']==sig['definition_id']];need(len(helper)==1 and helper[0]['callsite']==g['actual_helper']['callsite'],'E_EVIDENCE','actual repaired helper callsite differs')
    h=helper[0];v=[e for e in x['trace']['events']if e['kind']=='return'and e['context']==h['context']];need(len(v)==1 and h['inputs_complete'],'E_EVIDENCE','actual repaired helper return missing')
    root_args={k:o['value']for k,o in h['inputs'].items()};need(root_args==g['actual_helper']['args'],'E_EVIDENCE','actual repaired helper input differs')
    correction['actual_root']={'entry':root['entry'],'args':root['args'],'observed_bad_candidate':root['candidate'],'observed_original':root['original'],'actual_repair':x['value'],'actual_steps':x['steps'],'helper_args':root_args,'helper_actual':v[0]['value']['value'],'helper_callsite':h['callsite']}
   if x and correction['actual_rule_checks']and all(r['status']=='observed_match'for r in correction['actual_rule_checks']):correction['status']='VERIFIED_DRAFT_UNDER_EXISTING_RULES'
   return correction
  if proof['status']=='UNIQUE_IN_EXPLICIT_FAMILY':
   correction=audit(proof['unique_value'],'unique-draft',True);result['draft_validation']=correction
   if correction['status']=='VERIFIED_DRAFT_UNDER_EXISTING_RULES':result['status']='VERIFIED_UNIQUE_REPAIR_DRAFT';result['selected_repair']={'threshold':proof['unique_value'],'edit':{**request['gap_request']['edit'],'new_value':proof['unique_value']},'candidate_source_sha256':correction['candidate_source_sha256'],'replaces_unpublished_candidate_sha256':g['candidate_source_sha256'],'scope':'only explicit family; read-only validated draft from unchanged accepted base, not publication'}
  elif a.audit_ambiguity and proof.get('feasible_sample_values'):
   result['actual_ambiguity_samples']=[audit(v,'ambiguity-sample-'+str(i),True)for i,v in enumerate(proof['feasible_sample_values'])]
  need(raw(pp)==planh and raw(a.request)==wr and sha(ws.impl.policy.doc)==phash,'E_PIN','frozen repair plan or independent approved policy changed');ws.read(pin);save(out/'repair.json',result);return result
 finally:ws.close()
