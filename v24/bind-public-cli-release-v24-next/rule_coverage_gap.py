"""Read-only exact approved Project coverage-gap audit for changed threshold.

Uses actual typed-bundle Project plan/validation without publication.
Automatically admits only one checked numeric constant change immediately
following an i64 port load and preceding a comparison. Paired reachable
straight-line scalar symbolic execution finds an externally visible caller
counterexample. Actual full bundle source and independently checked IR
activation/return trace must agree with concrete static replay.
"""
from pathlib import Path
import hashlib,copy
from experiments.object_view import need,canon,sha,Error
import branch_witness as smt
import typed_symbolic_witness as sw
import typed_pattern_workbench as tw
CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
raw=sw.raw;read=sw.read;save=sw.save;command=sw.command;LO=sw.LO;HI=sw.HI
SW='cbd8504484c86051b20a6540a0172f66377fc75591ae3f307d8a6d6e524915f3'
def register(subs):
 p=subs.add_parser('rule-coverage-gap',help='read-only actual candidate gate and symbolic counterexample/test suggestion against exact approved project')
 p.add_argument('--workspace',type=Path,required=True);p.add_argument('--pin',type=Path,required=True);p.add_argument('--request',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
 p.add_argument('--max-steps',type=int,default=5000);p.add_argument('--solver-ms',type=int,default=1000);p.add_argument('--trace-limit',type=int,default=4096);p.add_argument('--observe-approved-cases',action='store_true')
def fail(s):raise sw.model.Unknown(s)
def req(ok,s):
 if not ok:fail(s)
def find_change(old,new):
 need(old['schema']==new['schema']==5,'E_SCOPE','exact checked schema5 bundle required')
 need({k:v for k,v in old.items()if k!='functions'}=={k:v for k,v in new.items()if k!='functions'},'E_SCOPE','unrelated checked IR structure changed')
 fs=old['functions'];gs=new['functions'];need(len(fs)==len(gs),'E_SCOPE','checked function count changed');diff=[]
 for f,g in zip(fs,gs):
  need({k:v for k,v in f.items()if k!='code'}=={k:v for k,v in g.items()if k!='code'}and len(f['code'])==len(g['code']),'E_SCOPE','checked definition identity or shape changed')
  for i,j in zip(f['code'],g['code']):
   if i!=j:diff.append((f,g,i,j))
 need(len(diff)==1,'E_SCOPE','exact single checked threshold change required')
 f,g,i,j=diff[0];need(i['op']==j['op']=='const'and type(i['literal'])is type(j['literal'])is int and {k:v for k,v in i.items()if k!='literal'}=={k:v for k,v in j.items()if k!='literal'},'E_SCOPE','only exact i64 constant replacement admitted')
 pc=i['pc'];need(1<=pc<len(f['code'])-1,'E_SCOPE','threshold comparison location absent')
 prev,cmp=f['code'][pc-1],f['code'][pc+1];need(prev['op']=='load'and cmp['op']=='prim'and cmp['b']==2 and cmp['primitive']in ('lt','le','gt','ge'),'E_SCOPE','threshold must be direct loaded port <op> exact i64 constant')
 ports=[p for p in f['ports']if p['slot']==prev['a']and p['type']=='i64'];need(len(ports)==1,'E_SCOPE','threshold operand must be exact i64 input port')
 return {'definition_id':f['id'],'port_id':ports[0]['id'],'literal_pc':pc,'literal_path':i['path'],'comparison_pc':cmp['pc'],'comparison_path':cmp['path'],'comparison':cmp['primitive'],'old_value':i['literal'],'candidate_value':j['literal']}
def evaluate(ir,entry,args,max_steps,guards=None,counter=None):
 """Reachable-only straight-line scalar interpreter, no other function
    executes through an unsupported opcode. Capture each call and return."""
 fn={f['id']:f for f in ir['functions']};idx={f['index']:f for f in ir['functions']};symbolic=guards is not None;events=[];steps=0;contexts=0;chain=[]
 guards=guards if guards is not None else [];counter=counter if counter is not None else [0]
 def fresh(sort,e):
  counter[0]+=1;name=('si'if sort=='Int'else'sb')+str(counter[0]);req(len(e)<=120000,'symbolic expression budget');guards.append(smt.expr('=',name,e));return sw.Sym(sort,name)
 def prim(n,x):
  if not sw.symbolic(x):
   if n=='div':return sw.truncdiv(*x)
   return sw.model.primitive(n,x)
  if n in ('add','sub','mul','div'):
   a,b=(sw.sexpr(v,'Int')for v in x)
   if n=='div':
    guards.extend([smt.expr('not',smt.expr('=',b,'0')),smt.expr('not',smt.expr('and',smt.expr('=',a,smt.integer(LO)),smt.expr('=',b,smt.integer(-1))))])
    aa=smt.expr('ite',smt.expr('<',a,'0'),smt.expr('-',a),a);bb=smt.expr('ite',smt.expr('<',b,'0'),smt.expr('-',b),b);q=smt.expr('div',aa,bb);e=smt.expr('ite',smt.expr('=',smt.expr('<',a,'0'),smt.expr('<',b,'0')),q,smt.expr('-',q))
   else:e=smt.expr({'add':'+','sub':'-','mul':'*'}[n],a,b)
   v=fresh('Int',e);guards.append(smt.bounded(v.expr));return v
  if n in ('lt','le','gt','ge'):return fresh('Bool',smt.expr({'lt':'<','le':'<=','gt':'>','ge':'>='}[n],*(sw.sexpr(v,'Int')for v in x)))
  if n in ('eq','ne'):
   sort=x[0].sort if isinstance(x[0],sw.Sym)else 'Bool'if type(x[0])is bool else 'Int';e=smt.expr('=',*(sw.sexpr(v,sort)for v in x));return fresh('Bool',e if n=='eq'else smt.expr('not',e))
  if n in ('and','or','not'):return fresh('Bool',smt.expr(n,*(sw.sexpr(v,'Bool')for v in x)))
  if n=='select':
   if type(x[0])is bool:return x[1]if x[0]else x[2]
   sort=x[1].sort if isinstance(x[1],sw.Sym)else 'Bool'if type(x[1])is bool else'Int';return fresh(sort,smt.expr('ite',sw.sexpr(x[0],'Bool'),sw.sexpr(x[1],sort),sw.sexpr(x[2],sort)))
  fail('unsupported scalar checked primitive '+n)
 def val(x,t):
  req(t in ('i64','bool')and (isinstance(x,sw.Sym)and x.sort==('Int'if t=='i64'else'Bool')or type(x)is (int if t=='i64'else bool)),'reachable scalar type mismatch')
  return x
 def go(f,vals,parent,site):
  nonlocal steps,contexts
  req(f['id']not in chain and len(chain)<64 and not f['effect_mask']and not f['type_params']and not f['may_pause']and not f['requires_atomic']and f['exits']==['value']and f['returns']in ('i64','bool')and all(p['type']in ('i64','bool')for p in f['ports']),'unsupported reachable scalar activation')
  req(set(vals)=={p['id']for p in f['ports']},'exact direct call port coverage')
  loc={p['slot']:val(vals[p['id']],p['type'])for p in f['ports']};st=[];contexts+=1;ctx=contexts;chain.append(f['id'])
  events.append({'kind':'activation','definition':f['id'],'context':ctx,'parent_context':parent,'callsite':site,'step':steps,'inputs':vals})
  def pop(n):
   req(type(n)is int and 0<=n<=len(st),'checked scalar stack underflow')
   if not n:return []
   x=st[-n:];del st[-n:];return x
  for pc,i in enumerate(f['code']):
   req(steps<max_steps,'reachable scalar dispatch budget cutoff');steps+=1;req(i['pc']==pc,'checked PC mismatch');op=i['op']
   if op=='const':req(type(i['literal'])in (int,bool),'unsupported scalar constant');st.append(i['literal'])
   elif op=='load':st.append(loc[i['a']])
   elif op=='bind':loc[i['a']]=pop(1)[0]
   elif op=='unbind':loc.pop(i['a'],None)
   elif op=='dup':req(bool(st),'empty duplicate');st.append(st[-1])
   elif op=='pop':pop(1)
   elif op=='prim':req('literal'not in i,'unsupported attempt');st.append(prim(i['primitive'],pop(i['b'])))
   elif op=='call':
    callee=idx[i['a']];edges=i['edges'];req(len(edges)==i['b']==len(callee['ports'])and sorted(edges)==list(range(len(edges))),'checked direct call port mismatch')
    vals2=pop(i['b']);ports={callee['ports'][e]['id']:v for e,v in zip(edges,vals2)}
    st.append(go(callee,ports,ctx,{'definition':f['id'],'kind':'call','path':i['path'],'pc':pc}))
   elif op=='end':
    v=val(pop(1)[0],f['returns']);req(not st and i['a']==0,'checked scalar return stack differs')
    events.append({'kind':'return','definition':f['id'],'context':ctx,'parent_context':parent,'step':steps,'pc':pc,'path':i['path'],'value':v,'exit':'value'});chain.pop();return v
   else:fail('unsupported reachable scalar op '+op)
  fail('no reachable scalar return')
 req(entry in fn,'exact selected root absent');v=go(fn[entry],args,None,None);return {'value':v,'steps':steps,'events':events,'visited_definitions':sorted({e['definition']for e in events})}
def activation_pair(e,change):
 a=[r for r in e['events']if r['kind']=='activation'and r['definition']==change['definition_id']]
 req(len(a)==1,'changed helper must have one exact actual call occurrence in selected root');x=a[0];r=[z for z in e['events']if z['kind']=='return'and z['context']==x['context']and z['definition']==x['definition']];req(len(r)==1,'changed helper return occurrence missing');return x,r[0]
def diff_solve(old,new,entry,domains,change,steps,ms):
 f=next((f for f in old['functions']if f['id']==entry),None);req(f and set(domains)=={p['id']for p in f['ports']}and all(p['type']=='i64'for p in f['ports']),'explicit scalar root domain required')
 decl=[];guards=[];args={};names={};card=1
 for i,p in enumerate(f['ports']):
  d=domains[p['id']];req(type(d)is dict and set(d)=={'min','max'}and type(d['min'])is type(d['max'])is int and LO<=d['min']<=d['max']<=HI,'invalid explicit i64 range')
  card*=d['max']-d['min']+1;n='p'+str(i);decl.append((n,'Int'));names[n]=p['id'];args[p['id']]=sw.Sym('Int',n);guards.append(smt.expr('and',smt.expr('<=',smt.integer(d['min']),n),smt.expr('<=',n,smt.integer(d['max']))))
 counter=[0];o=evaluate(old,entry,args,steps,guards,counter);n=evaluate(new,entry,args,steps,guards,counter)
 a,r=activation_pair(o,change);b,s=activation_pair(n,change);req(a['callsite']==b['callsite'],'changed helper symbolic callsite differs')
 key=change['port_id'];v=sw.sexpr(a['inputs'][key],'Int');w=sw.sexpr(b['inputs'][key],'Int');op={'lt':'<','le':'<=','gt':'>','ge':'>='}[change['comparison']]
 guards.extend([smt.expr('=',v,w),smt.expr('not',smt.expr('=',smt.expr(op,v,smt.integer(change['old_value'])),smt.expr(op,w,smt.integer(change['candidate_value'])))),smt.expr('not',smt.expr('=',sw.sexpr(o['value'],'Int'),sw.sexpr(n['value'],'Int')))])
 solver=smt.Solver(decl,ms);r=solver.run(guards,True);selected=None;opred=npred=None
 if r['status']=='sat':
  selected={names[k]:v for k,v in r['model'].items()};req(all(type(v)is int and domains[k]['min']<=v<=domains[k]['max']for k,v in selected.items()),'symbolic candidate outside explicit domain')
  opred=evaluate(old,entry,selected,steps);npred=evaluate(new,entry,selected,steps);a,x=activation_pair(opred,change);b,y=activation_pair(npred,change)
  req(a['inputs']==b['inputs']and a['callsite']==b['callsite']and x['value']!=y['value']and opred['value']!=npred['value'],'concrete replay does not show helper and root regression')
 return {'solver_status':r['status'],'solver':r,'explicit_domain_cardinality_decimal':str(card),'symbolic_dispatches':o['steps']+n['steps'],'selected_input':selected,'original_prediction':opred,'candidate_prediction':npred}
def exact_events(actual,pred,entry,revision):
 t=actual['trace'];need(t['schema']=='bind.actual-flow-trace-v1'and t['scope']=='interpreted_actual_dispatch'and t['program']['entry']==entry and t['program']['checked_ir_sha256']==actual['checked_ir_sha256']and t['program_revision']==revision,'E_EVIDENCE','wrong actual ordinary trace identity')
 if not t['event_stream_complete']or t['projection_failures'] or t['program_identity_mismatches']or t['omitted_events']:return False
 events=t['events'];need(len(events)==t['total_events']and [e['seq']for e in events]==list(range(1,len(events)+1)),'E_EVIDENCE','actual trace occurrences differ')
 need(len(events)==len(pred['events'])and actual['steps']==pred['steps']and actual['value']==pred['value'],'E_EVIDENCE','actual scalar replay length/value/step differs')
 for e,p in zip(events,pred['events']):
  need(all(e[k]==p[k]for k in ('kind','definition','context','parent_context','step')) and e['root_context']==1 and e['program_revision']==revision,'E_EVIDENCE','actual activation/return identity differs')
  if p['kind']=='activation':
   need(e.get('callsite')==p['callsite']and e.get('origin')==('root'if p['callsite']is None else'call_or_invoke') and e['inputs_complete']and e['input_port_count']==len(p['inputs']) and e['inputs']=={k:{'kind':'bool'if type(v)is bool else'i64','value':v}for k,v in p['inputs'].items()},'E_EVIDENCE','actual callsite/port values differ')
  else:need(e['pc']==p['pc']and e['path']==p['path']and e['exit']==p['exit']and e['value']=={'kind':'bool'if type(p['value'])is bool else'i64','value':p['value']},'E_EVIDENCE','actual return value/location differs')
 return True
def invoke(a,Workspace,exact_config,read_json,ROOT,cli):
 need(raw(sw.__file__)==SW and raw(smt.__file__)==sw.SMT,'E_ENGINE','exact frozen scalar solver dependency differs')
 need(1<=a.max_steps<=20000 and 1<=a.solver_ms<=1000 and 1<=a.trace_limit<=16384,'E_RESOURCE','bounded symbolic/trace budgets')
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile') in ('typed-bundle-edit-v1','typed-bundle-node-edit-v1')and cfg.get('core_sha256')==CORE,'E_SCOPE','exact typed-bundle authority required')
 pin=read_json(a.pin);request=read_json(a.request);need(type(request)is dict and set(request)==({'schema','edit','root_def_id','domain','stable_node_id'} if cfg.get('edit_profile')=='typed-bundle-node-edit-v1' else {'schema','edit','root_def_id','domain'})and request['schema']=='bind.rule-coverage-gap-v1'and type(request['root_def_id'])is str and type(request['domain'])is dict,'E_INPUT','explicit checked edit/root/ranges required')
 need(not a.output.exists(),'E_INPUT','new gap evidence directory required');a.output.mkdir(parents=True);out=a.output;wr=raw(a.request)
 ws=Workspace(cfg)
 try:
  old=ws.read(pin);policy=ws.impl.policy.doc;polsha=ws.impl.policy.hash;need(polsha==cfg['approved_spec_sha256']==old['approved_spec_sha']==sha(policy),'E_PIN','actual independent approved policy differs')
  core=ws.impl.engine.core;need(raw(core)==CORE,'E_ENGINE','actual fixed authority core differs')
  stable=None
  if cfg.get('edit_profile')=='typed-bundle-node-edit-v1':
   import typed_bundle_node_profile as nodes
   need(type(ws.impl.profile)is nodes.BundleNodeProfile,'E_SCOPE','exact stable bundle authority required')
   nid=request['stable_node_id'];q=nodes.query(old,{'relation':'node','node_id':nid,'max_bytes':4096});n=q['node'];e=request['edit']
   need(n['kind']=='expr'and n['definition_id']==e['definition_id']and n['path']==e['relative_path']and n['node_sha']==e['old_node_sha'],'E_STALE','stable NodeID disagrees with explicit scalar edit')
   stable={'node_id':nid,'node_sha':n['node_sha'],'identity_registry_sha256':q['identity_registry_sha256'],'port_registry_sha256':q['port_registry_sha256']}
  b,prepared,report=ws.impl.profile.plan(old,request['edit']);ws.impl.profile.require_ready(report,report['preview_token'])
  if stable:need(sha(report['identity_registry'])==stable['identity_registry_sha256']and sha(report['port_registry'])==stable['port_registry_sha256'],'E_GATE','actual preview registry changed')
  save(out/'actual-preview.json',report);save(out/'approved-policy.json',policy);sp=out/'original.bundle.json';cp=out/'candidate.bundle.json';save(sp,old['source']);save(cp,b)
  need(sha(b)==report['candidate_source_sha256'],'E_PIN','actual planned candidate differs')
  def checked(tag,p,rev):
   t,rc=command(out,tag+'-translate',[core,'translate',p,'--expect-source-sha',sha(read(p)),'--revision',rev]);need(rc==0 and t and t.get('ok')and t['independent_transport_verified'],'E_TARGET_UNSUPPORTED','actual full bundle checked admission failed')
   ir=t['ir'];h=sha(ir);ip=out/(tag+'-checked-ir.json');save(ip,ir);need(t['checked_ir_sha256']==h,'E_PIN','actual full checked IR digest differs')
   c,rc=command(out,tag+'-check-ir',[core,'check-ir',ip,'--expect-ir-sha',h,'--revision',rev]);need(rc==0 and c and c['checked_ir_sha256']==c['checked_ir_raw_sha256']==h,'E_PIN','independent checked IR differs');return ir,ip,h
  oi,op,oh=checked('original',sp,pin['revision']);ni,np,nh=checked('candidate',cp,pin['revision']+1)
  need(old['gate']['projection']['checked_ir_sha256']==oh and prepared['projection']['checked_ir_sha256']==nh,'E_PIN','actual authority original/candidate checked wire differs')
  change=find_change(oi,ni);need(change['definition_id']==request['edit']['definition_id'],'E_PIN','checked threshold differs from actual planned edit owner')
  try:r=diff_solve(oi,ni,request['root_def_id'],request['domain'],change,a.max_steps,a.solver_ms)
  except (sw.model.Unknown,OSError,ValueError,KeyError,TypeError)as e:r={'solver_status':'unknown','reason':str(e),'selected_input':None,'original_prediction':None,'candidate_prediction':None}
  plan={'schema':'bind.rule-gap-prediction-v1','program':pin,'approved_spec_sha256':polsha,'request_raw_sha256':wr,'candidate_source_sha256':sha(b),'original_checked_ir_sha256':oh,'candidate_checked_ir_sha256':nh,'change':change,'symbolic':r,'scope':'differential search condition only; old observed value is not an independent approval'}
  pp=out/'prediction.json';save(pp,plan);ph=raw(pp)
  gate_status=None
  try:
   g,gr=ws.impl.profile.validate(old,b,prepared,report);save(out/'candidate-gate.json',g);gate_status={'status':'all_existing_approved_cases_tested_pass','cases':len(g['cases'])}
  except Exception as e:
   if getattr(e,'code',None)!='E_VALIDATOR':raise
   save(out/'candidate-gate-rejected.json',e.evidence);gate_status={'status':'existing_independent_rule_conflict','evidence':{k:e.evidence[k]for k in ('case','expected','actual','candidate_source_sha256')}}
  result={'ok':True,'schema':'bind.rule-coverage-gap-v1','status':'UNKNOWN','program':pin,'approved_spec_sha256':polsha,'candidate_source_sha256':sha(b),'checked_full_definition_count':len(oi['functions']),'change':change,'candidate_gate':gate_status,'solver_status':r['solver_status'],'solver_query_count':1 if 'solver'in r else 0,'explicit_domain_cardinality_decimal':r.get('explicit_domain_cardinality_decimal'),'symbolic_dispatches':r.get('symbolic_dispatches'),'selected_input':r['selected_input'],'prediction_raw_sha256':ph,'actual_witness_pairs':0,'suggested_test':None,'root_suggested_test':None,'independent_rule_observations':[],'approved_case_coverage':[]}
  if stable:result['stable_node']=stable
  def actual(tag,p,ip,h,entry,args,rev):
   need(raw(pp)==ph,'E_PIN','frozen plan changed');opts=['--entry',entry,'--args',canon(args).decode(),'--trace-limit',a.trace_limit,'--revision',rev,'--budget','15000000']
   x,rc=command(out,tag+'-source',[core,'run',p,'--expect-source-sha',sha(read(p)),*opts]);y,rc2=command(out,tag+'-ir',[core,'run-ir',ip,'--expect-ir-sha',h,*opts])
   need(rc==rc2==0 and x and y and x.get('ok')and y.get('ok')and x['checked_ir_sha256']==y['checked_ir_sha256']==h and x['entry']==y['entry']==entry and x['source_sha256']==sha(read(p))and x['value']==y['value']and x['steps']==y['steps']and x['trace']['events']==y['trace']['events'],'E_EVIDENCE','actual full bundle source and independent IR run differs')
   return x
  if r['selected_input']is not None:
   args=r['selected_input'];entry=request['root_def_id'];x=actual('witness-original',sp,op,oh,entry,args,pin['revision']);y=actual('witness-candidate',cp,np,nh,entry,args,pin['revision']+1);result['actual_witness_pairs']=2
   if exact_events(x,r['original_prediction'],entry,pin['revision'])and exact_events(y,r['candidate_prediction'],entry,pin['revision']+1):
    ah,ar=activation_pair(r['original_prediction'],change);bh,br=activation_pair(r['candidate_prediction'],change);net=ah['inputs']
    result.update(status='REGRESSION_COVERAGE_GAP_UNAPPROVED',actual_root={'entry':entry,'args':args,'original':x['value'],'candidate':y['value'],'steps_original':x['steps'],'steps_candidate':y['steps'],'visited_definitions':len(r['original_prediction']['visited_definitions'])},actual_helper={'entry':change['definition_id'],'args':net,'original':ar['value'],'candidate':br['value'],'callsite':ah['callsite'],'original_context':ah['context'],'candidate_context':bh['context']})
    exact=[c for c in policy['cases']if (c['entry']==change['definition_id']and c['args']==net)or(c['entry']==entry and c['args']==args)]
    for c in exact:
     val=br['value']if c['entry']==change['definition_id']else y['value']
     result['independent_rule_observations'].append({'case_id':c['id'],'entry':c['entry'],'args':c['args'],'expected':c['expected'],'actual':val,'status':'observed_match'if canon(val)==canon(c['expected'])else'conflict'})
    if any(z['status']=='conflict'for z in result['independent_rule_observations']):result['status']='INDEPENDENT_APPROVED_RULE_CONFLICT'
    elif exact:result['status']='REGRESSION_WITNESS_EXISTING_EXACT_RULE_NOT_VIOLATED'
    result['suggested_test']={'entry':change['definition_id'],'args':net,'expected':None,'observed_original':ar['value'],'observed_candidate':br['value'],'approval':'requires independent expected-value decision; no automatic approval'}
    helper=[z for z in result['independent_rule_observations']if z['entry']==change['definition_id']]
    if len(helper)==1:result['suggested_test'].update(expected=helper[0]['expected'],approval='existing exact independent case; not new approval',case_id=helper[0]['case_id'])
    result['root_suggested_test']={'entry':entry,'args':args,'expected':None,'observed_original':x['value'],'observed_candidate':y['value'],'approval':'requires independent expected-value decision; no automatic approval'}
    root_rules=[z for z in result['independent_rule_observations']if z['entry']==entry]
    if len(root_rules)==1:result['root_suggested_test'].update(expected=root_rules[0]['expected'],approval='existing exact independent case; not new approval',case_id=root_rules[0]['case_id'])
    if a.observe_approved_cases:
     for z in policy['cases']:
      e=actual('coverage-'+str(len(result['approved_case_coverage'])),sp,op,oh,z['entry'],z['args'],pin['revision']);t=e['trace']
      need(t['schema']=='bind.actual-flow-trace-v1'and t['scope']=='interpreted_actual_dispatch'and t['program']['checked_ir_sha256']==oh and t['program']['entry']==z['entry']and t['program_revision']==pin['revision'],'E_EVIDENCE','approved case trace identity differs')
      seq=[ev['seq']for ev in t['events']];need(seq==sorted(set(seq))and t['total_events']-len(seq)==t['omitted_events'],'E_EVIDENCE','approved case occurrence evidence differs')
      seen=[];lost=not t['event_stream_complete']or t['projection_failures'] or t['program_identity_mismatches']
      if not lost:need(seq==list(range(1,t['total_events']+1)),'E_EVIDENCE','approved complete trace not contiguous')
      active={ev['context']:ev for ev in t['events']if ev['kind']=='activation'}
      for event in t['events']:
       if event['kind']!='activation'or event['definition']!=change['definition_id']:continue
       v=event['inputs'].get(change['port_id']);site=event.get('callsite')
       if site:
        parent=active.get(event['parent_context']);
        if parent is None:lost=True;continue
        need(parent['definition']==site['definition'],'E_EVIDENCE','approved case helper caller context differs')
        f=next((f for f in oi['functions']if f['id']==site['definition']),None)
        if not f or site['pc']>=len(f['code']):lost=True;continue
        i=f['code'][site['pc']];dest=next((f['id']for f in oi['functions']if f['index']==i['a']),None);need(i['op']=='call'and i['path']==site['path']and dest==change['definition_id'],'E_EVIDENCE','actual approved case call occurrence differs')
       if not event['inputs_complete']or type(v)is not dict or v.get('kind')!='i64' or type(v.get('value'))is not int:lost=True
       else:seen.append(v['value'])
      hit=net[change['port_id']]in seen
      result['approved_case_coverage'].append({'case_id':z['id'],'entry':z['entry'],'observed_helper_port_values':seen,'status':'observed_exact_input'if hit else'unknown'if lost else'not_observed_in_complete_trace'})
  need(raw(pp)==ph and raw(a.request)==wr and raw(core)==CORE and sha(ws.impl.policy.doc)==polsha,'E_PIN','frozen prediction/request/approval differs')
  ws.read(pin);save(out/'gap.json',result);return result
 finally:ws.close()
