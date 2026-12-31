"""Retained role-lowered schema5 decisions on actual all-root Gate authority.
No typed-exit causal observer substitution. Existing retained branch/match
verifier, fixed+observer source/IR and explicit independent branch targets.
"""
from pathlib import Path
import copy,collections
from experiments.object_view import need,sha,canon,Error
import standard_goal_wizard as wizard
import standard_goal_workflow as flow
import flow_view,flow_trace,typed_symbolic_witness as sw,typed_control_witness as cw,typed_match_evidence as ev
raw,save,read,command=flow.raw,flow.save,flow.read,flow.command
PROFILE='standard-0.1-workbench-direct-multi-entry-edit'
PINS={'standard_multi_edit': '0fd1df51c9e329c959f3fdbb0d44be3ca4681a2f6cb53c46f37176c2937344d3', 'standard_multi_entry_exported': 'bf0034a08b561b0d14522809fc9302a9d9f13f9f9967081a6bf3ce74428f302e', 'standard_direct_large': '2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08', 'standard_goal_wizard': '681d9dd61efe434d8f274b74e9a5be5b95161abc1865755dac5f7349841a2e47', 'standard_goal_workflow': '07c365c179799afc969834e2c8f370245214ba9f5afd5cbd7f4cb8fd95cfb087', 'flow_view': 'f329d14c82ccf56e3f7b4afd990ff0047f35257a5e3291c1007f6a845648de0d', 'flow_trace': '8652b5d6ffe37c49e04e4d0175abfd2e6701819361e21a5cd6cf57f9cf40c84b', 'schema5_trace_view': 'c6e307275f0fc076e2fb0848013347f976a8c051ccde264b6f6fae3b9bdf1ff7', 'typed_symbolic_witness': 'cbd8504484c86051b20a6540a0172f66377fc75591ae3f307d8a6d6e524915f3', 'typed_control_witness': '13ead50a33a2c0d8e170f4381e0491d3bc0f6d5ede613853efe13a3c3c2817f0', 'typed_match_evidence': 'efe46f33bb1e429c1f21d1aff7bcbf5ab34215695b874b8d3b9cabd3765ad286', 'typed_case_witness': '56add74964003554977a33a7961b039a8aa8366c7ba2aa25656f25fcf0ae4d88', 'goal_leaf_profile': '54cdc51fe7298b7c6d03a4934b6d892e2535e802809c74271839cb6184ae6e08', 'goal_operations': '17bf7098b3504f611f754d6961a6db9c2f36f1469486f8929b80fefaf16c9225'}
def register(subs):
 p=subs.add_parser('standard-role-goal-workflow',help='exact role lowered retained decisions, independent branch goal and finite all-root Gate repair draft')
 p.add_argument('action',choices=('catalog','preview','draft','analyze'))
 for k in ('workspace','pin','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--entry');p.add_argument('--store',type=Path);p.add_argument('--request',type=Path);p.add_argument('--request-sha256');p.add_argument('--preview-sha256');p.add_argument('--allow-draft-save',action='store_true')
 p.add_argument('--trace-limit',type=int,default=16384);p.add_argument('--max-states',type=int,default=20000);p.add_argument('--max-queries',type=int,default=64);p.add_argument('--solver-ms',type=int,default=250)

def scope(ws,snap,cli):
 import importlib,standard_multi_edit as me
 need(ws.c['kind']=='flat'and ws.c.get('edit_profile')==PROFILE and type(ws.impl.profile)is me.Profile and type(ws.impl.engine)is me.Engine,'E_SCOPE','exact existing role multi-entry editor authority')
 need(all(raw(importlib.import_module(k).__file__)==v for k,v in PINS.items()),'E_ENGINE','exact role observer/authority modules required')
 eng=ws.impl.engine;eng.verify_pins();ws.impl.profile.verify_snapshot(snap)
 need(snap['source']['role_scope']and snap['source']['types']and getattr(ws.impl.policy,'execution',None)is None and raw(eng.core)==eng.core_sha==flow.prior.FIXED and snap['gate']['pins']==eng.pins and snap['approved_spec_sha']==ws.impl.policy.hash,'E_SCOPE','exact pure role source/all-root original Gate only')
 trace=Path(cli).resolve().parents[1]/'bind-v60-variant-observer/bind-core-typed-match-flow';need(raw(trace)==ev.CORE_VARIANT,'E_ENGINE','exact observer core bytes')
 return trace

def transports(ws,src,rev,gate,out,trace):
 import standard_multi_entry_exported as me
 out.mkdir();_,primary,common,tt=me.transports(src,ws.impl.policy);g=gate['multi_entry'];need(2<=len(tt)<=16 and set(tt)==set(g['entries'])and primary==g['primary']and common==g['entry_graph_sha256']and gate['program_sha']==sha(src),'E_PIN','exact original approved root transport index')
 fixed=ws.impl.engine.core;ret={}
 for j,(root,b)in enumerate(tt.items()):
  p=out/f'root-{j}';p.mkdir();sp=save(p/'source.json',b);h=g['entries'][root]['checked_ir_sha256'];s=sha(b);need(s==g['entries'][root]['transport_source_sha256'],'E_PIN','exact root transport')
  ir=None
  for tag,co in [('fixed',fixed),('observer',trace)]:
   x,rc=command(p,tag+'-translate',[co,'translate',sp,'--expect-source-sha',s]);need(rc==0 and x and x.get('ok')and x['entry']==root and x['independent_transport_verified']and x['checked_ir_sha256']==h==sha(x['ir']),'E_PIN','actual independent root IR differs')
   if ir is None:ir=x['ir']
   else:need(ir==x['ir'],'E_EVIDENCE','fixed/observer root IR differs')
  need(ir['schema']==5 and not ir['imports']and not ir.get('constraints')and not ir.get('atomic_regions')and all(not f['effect_mask']and not f['type_params']and not f['may_pause']and not f['requires_atomic'] for f in ir['functions']),'E_SCOPE','pure concrete role-lowered schema5 only')
  f=ir['functions'][ir['entry']];need(f['id']==root and f['returns']in ('i64','bool')and all(q['type']in ('i64','bool')for q in f['ports']),'E_SCOPE','scalar root boundary only')
  ip=save(p/'checked-ir.json',ir)
  for tag,co in [('fixed',fixed),('observer',trace)]:
   x,rc=command(p,tag+'-check-ir',[co,'check-ir',ip,'--expect-ir-sha',h,'--revision',rev]);need(rc==0 and x and x.get('ok')and x['entry']==root and x['checked_ir_sha256']==x['checked_ir_raw_sha256']==h and x['revision']==rev,'E_PIN','actual root independent IR/revision differs')
  fp={'store_id':None,'revision':'sha256:'+s,'snapshot_sha256':None,'source_sha256':s,'source_schema':b['schema']}
  checked={'program':fp,'checked_ir_sha256':h,'checked_ir_raw_sha256':h,'source_sha256':s}
  graph=flow_view.derive(b,ir,fp,checked,detail='overview')
  ret[root]={'root':root,'sp':sp,'ip':ip,'doc':b,'h':h,'ir':ir,'rev':rev,'core':fixed,'trace':trace,'derived_pin':fp,'graph':graph}
  save(p/'receipt.json',{'root':root,'source_sha256':sha(src),'derived_source_sha256':s,'checked_ir_sha256':h,'actual_revision':rev,'entry_graph_sha256':common,'scope':'derived nonauthoritative role transport from exact accepted/candidate all-root source'})
 return ret

def catalog(snap,pin,t):
 ir=t['ir'];f=t['root'];root=ir['functions'][ir['entry']];reg=snap['relation_report']['identity_registry'];paths={(r['definition_id'],flow.prior.path_text(r['definition_id'],r['path'])):n for n,r in reg['live'].items()if r['kind']=='stmt'}
 choices=[];sites=[]
 def add(k,sel,ep,ty,label,**extra):
  q={'kind':k,'selector':sel,'endpoint':ep,'expected_type':ty,'label':label,**extra};q['choice_id']=sha(q);choices.append(q)
 add('result',{'schema':wizard.LEAF,'kind':'return_value','def_id':f,'exit':'value','value_path':[]},{'def_id':f,'kind':'return','exit':'value'},root['returns'],'scalar root '+f)
 for fn in ir['functions']:
  for i in fn['code']:
   if i['op'] not in ('jump_false','match'):continue
   n=paths.get((fn['id'],i['path']));sites.append({'definition':fn['id'],'pc':i['pc'],'source_path':i['path'],'kind':i['op'],'node_id':n,'cases':[a['case']for a in i['arms']]if i['op']=='match'else[False,True],'scope':'exact retained checked site; generated transport is not canonical source node'if n is None else 'canonical stable statement'})
   if i['op']=='jump_false'and n is not None:
    add('branch_condition',{'schema':wizard.LEAF,'kind':'branch_condition','def_id':fn['id'],'source_path':i['path'],'value_path':[]},None,'bool',fn['id']+' / '+i['path'],node_id=n,pc=i['pc'])
 return {'schema':'bind.standard-goal-wizard-catalog-v1','profile':'branch','program':pin,'checked_ir_sha256':t['h'],'root_def_id':f,'inputs':[{'name':q['id'],'type':q['type']}for q in root['ports']],'choices':choices,'retained_sites':sites,'scope':'selected scalar root; stable canonical branch authoring only; retained role match cases observed, no producer/payload causal claims'}

def actual(t,p,args,limit):
 p.mkdir();s=sha(t['doc']);h=t['h'];rev=t['rev'];root=t['root'];res=[]
 for tag,co in [('fixed',t['core']),('observer',t['trace'])]:
  for kind,f,key,d in [('source',t['sp'],'--expect-source-sha',s),('ir',t['ip'],'--expect-ir-sha',h)]:
   x,rc=command(p,tag+'-'+kind,[co,'run'if kind=='source'else'run-ir',f,key,d,'--args',canon(args).decode(),'--revision',rev,'--trace-limit',limit,'--budget',1000000])
   if rc or not x or not x.get('ok'):return {'status':'UNKNOWN','reason':'actual root execution rejected','component':tag+'-'+kind,'code':x.get('code')if x else None}
   need(x['entry']==root and x['revision']==rev and x['checked_ir_sha256']==h and x['input_raw_sha256']==raw(f),'E_PIN','actual root source/IR/revision differs')
   need((kind=='source'and x['source_sha256']==s)or(kind=='ir'and x['checked_ir_raw_sha256']==h),'E_PIN','actual transport identity differs');res.append(x)
 need(all(flow.prior.outcome(x)==flow.prior.outcome(res[0])for x in res),'E_EVIDENCE','actual four root outcomes differ')
 def projection(x):return {k:v for k,v in x['trace'].items()if k!='program'}
 need(all(projection(x)==projection(res[0])for x in res),'E_EVIDENCE','actual four retained streams differ')
 r=res[0];tr=r['trace']
 # Existing actual trace overlay verifies every checked branch summary and
 # retained match case/activation. Source receipt uses immutable DERIVED file
 # pin, never a fabricated source hash on independently run IR.
 ov=flow_trace.overlay(t['graph'],t['ir'],{'program_pin':t['derived_pin'],'actual':r,'args_sha256':sha(args)})
 keep={k:v for k,v in ov.items()if k!='edge_annotations'};save(p/'retained-verification.json',keep)
 if not(ov['coverage_complete']and ov['event_stream_complete']and ov['typed_decision_coverage_complete']and not ov['projection_failures']):return {'status':'UNKNOWN','reason':'retained stream/decision coverage incomplete','actual_value':r['value']}
 f=t['ir']['functions'][t['ir']['entry']];events=tr['events'];returns=[z for z in events if z['kind']=='return'and z['definition']==root and z['root_context']==z['context']]
 need(len(returns)==1,'E_EVIDENCE','root retained return not unique');z=returns[0];i=f['code'][z['pc']];need(i['op']=='end'and i['path']==z['path']and z['exit']=='value'and ev.value(z['value'],f['returns'])==r['value'],'E_EVIDENCE','retained actual scalar root return differs')
 return {'status':'VERIFIED_RETAINED_DECISIONS','actual_value':r['value'],'steps':r['steps'],'events':events,'proof_scope':'retained branch/case decisions; no full instruction or producer identity proof'}

def align(t,r,args,doc):
 if r['status']!='VERIFIED_RETAINED_DECISIONS':return {'status':'unknown','reason':'actual retained decision evidence incomplete'}
 c=[x for x in doc['cases']if x['input_sha256']==sha(args)]
 if len(c)!=1:return {'status':'unknown','reason':'no unique independently approved input hash'}
 case=c[0];rows=[];states=[];mp={}
 for ch in doc['channels']:
  from goal_leaf_profile import selector
  sel=selector(ch);kind=sel['kind'];vals=[]
  if kind=='branch_condition':
   for z in r['events']:
    if z['kind']=='branch'and z['definition']==sel['def_id']and z['path']==sel['source_path']:vals.append({'seq':z['seq'],'context':z['context'],'value':z['condition'],'pc':z['pc']})
  else:
   need(kind=='return_value'and sel['def_id']==t['root']and sel['exit']=='value'and sel['value_path']==[],'E_SCOPE','exact scalar root result selector')
   for z in r['events']:
    if z['kind']=='return'and z['definition']==t['root']and z['context']==z['root_context']:vals.append({'seq':z['seq'],'context':z['context'],'value':r['actual_value'],'pc':z['pc']})
  ex=case['observations'][ch['id']];st='observed_match'if [z['value']for z in vals]==[z['value']for z in ex]else'conflict';states.append(st)
  for a,b in zip(vals,ex):
   if a['value']==b['value']:mp[b['id']]=a
  rows.append({'channel':ch['id'],'status':st,'expected':ex,'actual':vals})
 rel=[]
 for e in case['edges']:
  need(e['kind']=='observed_order','E_SCOPE','same activation observed order only')
  a,b=mp.get(e['from']),mp.get(e['to']);st='unknown'if not a or not b or a['context']!=b['context']else'observed_match'if a['seq']<b['seq']else'conflict';states.append(st);rel.append({**e,'status':st})
 return {'status':'conflict'if'conflict'in states else'observed_match'if states and all(x=='observed_match'for x in states)else'unknown','case_id':case['id'],'root':t['root'],'observations':rows,'relations':rel,'value':r['actual_value']}

def decision_projection(p,sites):
 return [{k:z[k]for k in ('def_id','pc','source_path','kind','value')}for z in cw.ordered(p,sites)]
def actual_projection(r):
 return [{'def_id':z['definition'],'pc':z['pc'],'source_path':z['path'],'kind':z['kind'],'value':z['condition']if z['kind']=='branch'else z['case']}for z in r['events']if z['kind']in ('branch','match')]

def propose_witness(t,req,a,out):
 out.mkdir();sites=cw.table(t['ir']);need(set(req)=={'baseline','axes','target','result_constraints'},'E_INPUT','explicit bounded witness domain/branch search')
 cw.validate_target(req['target'],sites);need(len(req['target'])<=16 and type(req['result_constraints'])is list and len(req['result_constraints'])<=8 and all(set(q)=={'path','op','value'}and q['path']==[]and q['op']in ('eq','le','ge','lt','gt')and type(q['value'])is int for q in req['result_constraints']),'E_INPUT','bounded scalar result search conditions')
 try:
  args,names,decl,guards,card=sw.domain(req);solver=sw.smt.Solver(decl,a.solver_ms);r=sw.search(t['ir'],args,guards,solver,req,sites,a.max_states,a.max_queries,8)
  selected=sw.concrete_args(req['baseline'],names,r['candidate'])if r['candidate']is not None else None;pred=None
  if selected is not None:
   rr=sw.search(t['ir'],selected,[],None,req,sites,a.max_states,a.max_queries,8);pred=rr['prediction']
   if pred and (r['symbolic_dispatch_path']!=pred['dispatch_path']or r['symbolic_branches']!=pred['branches']or r['symbolic_match_labels']!=[{k:m[k]for k in ('definition','pc','path','case','bind_slot','successor_pc')}for m in pred['matches']]):pred=None
  plan={'domain_cardinality_decimal':str(card),'search':r,'candidate':selected,'prediction':pred,'scope':'explicit search conditions only; original independent business approval not inferred'}
 except (sw.model.Unknown,OSError,ValueError,KeyError,TypeError)as e:plan={'candidate':None,'prediction':None,'reason':str(e)}
 pq=out/'prediction.json';save(pq,plan);h=raw(pq);result={'status':'UNKNOWN','prediction_sha256':h,'candidate':plan.get('candidate')}
 if plan['prediction']:
  need(raw(pq)==h,'E_PIN','frozen role search changed');r=actual(t,out/'actual',plan['candidate'],a.trace_limit)
  if r['status']=='VERIFIED_RETAINED_DECISIONS'and actual_projection(r)==decision_projection(plan['prediction'],sites)and r['actual_value']==plan['prediction']['value']:
   result.update(status='VERIFIED_RETAINED_WITNESS',actual=r,regression_suggestion={'args':plan['candidate'],'expected':None,'observed_value':r['actual_value']},scope='all retained branch/match decisions and scalar result verified; not full dispatch or producer provenance')
 save(out/'witness.json',result);return result

def invoke(a,Workspace,exact_config,read_json,cli):
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')==PROFILE,'E_SCOPE','exact role multi-entry scope')
 need(not a.output.exists(),'E_OUTPUT','new evidence location');need(1<=a.trace_limit<=16384 and 1<=a.max_states<=50000 and 1<=a.max_queries<=128 and 1<=a.solver_ms<=1000,'E_RESOURCE','bounded actual/search resources')
 out=a.output;out.mkdir();pin=read_json(a.pin);ws=Workspace(cfg,write=False)
 try:
  snap=ws.read(pin);trace=scope(ws,snap,cli);tt=transports(ws,snap['source'],pin['revision'],snap['gate'],out/'accepted',trace);cats={f:catalog(snap,pin,t)for f,t in tt.items()}
  need(a.entry in cats,'E_SCOPE','explicit approved exported root required');cat=cats[a.entry];save(out/'catalog.json',cat)
  if a.action=='catalog':return {'ok':True,'catalog':cat,'catalog_sha256':sha(cat),'available_roots':list(cats),'approval_granted':False},0
  need(a.store is not None and a.request is not None and raw(a.request)==a.request_sha256,'E_INPUT','explicit target goal store and request hash')
  req=read(a.request)
  if a.action=='preview':
   x=wizard.preview(cat,req,a.store,cli);save(out/'preview.json',x);return {'ok':True,**x,**wizard.render_target(out,x['document'])},0
  if a.action=='draft':
   need(a.allow_draft_save,'E_READONLY','explicit host draft permission required');return wizard.draft_save(cat,req,a.store,cli,a.preview_sha256,out),0
  need(set(req)=={'schema','revision','approved_sha256','origin_preview','origin_preview_sha256','inputs','witness','candidates'}and req['schema']=='bind.standard-role-goal-workflow-v1','E_INPUT','explicit selected-root goal, bounded witness and candidate family')
  store=a.store.resolve();gr=raw(store);v,rc=command(out,'goal-view',[cli,'goal','view','--store',store,'--approved','--revision',req['revision']]);need(rc==0 and v and v.get('ok')and v['value']['pin']['approved_sha256']==req['approved_sha256']==sha(v['value']['object']),'E_PIN','exact approved root goal')
  ap=v['value'];hv,rc=command(out,'goal-head',[cli,'goal','view','--store',store,'--head']);need(rc==0 and hv and hv.get('ok')and hv['value']==ap['pin'],'E_STALE','current independent approval head required')
  wizard.same_profile('branch',ap['payload']);need(ap['payload']['root_def_id']==a.entry,'E_SCOPE','independent goal belongs to another root')
  origin=Path(req['origin_preview']);oh=raw(origin);x=read(origin);need(oh==req['origin_preview_sha256']and x['preview_sha256']==sha({k:v for k,v in x.items()if k!='preview_sha256'})and x['document_sha256']==sha(x['document'])==sha(ap['payload'])and x['document']==ap['payload']and x['program']==pin and x['profile']=='branch'and x['approval_granted'] is False and x['goal_head']['store_id']==ap['pin']['store_id'],'E_PIN','exact authoring receipt/program/approved payload differs')
  old=cat
  def selected_equal(new):
   for ch in ap['payload']['channels']:
    a=[q for q in old['choices']if q['selector']==ch['runtime_leaf']];b=[q for q in new['choices']if q['selector']==ch['runtime_leaf']]
    need(len(a)==len(b)==1 and a[0]==b[0],'E_STALE','selected stable branch endpoint changed; no implicit goal reinterpretation')
  selected_equal(cat);cases=ws.impl.policy.doc['cases'];need(1<=len(cases)<=160,'E_RESOURCE','bounded original all-root Gate')
  approved={c['input_sha256']:c['id']for c in ap['payload']['cases']};inputs=req['inputs'];need(type(inputs)is list and 1<=len(inputs)<=16 and len(approved)==len(inputs)==len(ap['payload']['cases'])and len({sha(c['args'])for c in inputs})==len(inputs)and all(set(c)=={'case_id','args'}and approved.get(sha(c['args']))==c['case_id']for c in inputs),'E_APPROVAL','exact concrete input for every independent selected-root goal case')
  candidates=req['candidates'];need(type(candidates)is list and len(candidates)<=4 and all(set(c)=={'id','edit'}and c['edit'].get('op')=='standard_replace_leaf_v1'for c in candidates)and len({c['id']for c in candidates})==len(candidates)and len({sha(c['edit'])for c in candidates})==len(candidates),'E_INPUT','bounded explicit distinct leaf candidate family')
  need(not candidates or len({(c['edit']['node_id'],c['edit']['old_node_sha'])for c in candidates})==1,'E_SCOPE','one exact stable leaf family only')
  def pins():need(ws.read(pin)==snap and raw(store)==gr and raw(origin)==oh and raw(a.request)==a.request_sha256,'E_STALE','original authority/independent goal/request changed')
  pins();bdir=out/'baseline';bdir.mkdir();root_reports={f:{'case_count':0,'verified':0,'events':collections.Counter(),'sites':cats[f]['retained_sites']}for f in tt};rr=[]
  # Each old approved Gate input is actually re-executed through four exact
  # transport/trace paths. These are observations, not symbolic predictions.
  for i,c in enumerate(cases):
   t=tt[c['entry']];r=actual(t,bdir/f'gate-{i}',c['args'],a.trace_limit);z=root_reports[c['entry']];z['case_count']+=1
   if r['status']=='VERIFIED_RETAINED_DECISIONS':
    need(r['actual_value']==c['expected'],'E_EVIDENCE','actual original approved case result differs');z['verified']+=1
    z['events'].update((q['definition'],q['pc'],q['path'],q['kind'],q['case']if q['kind']=='match'else q['condition'])for q in r['events']if q['kind']in ('branch','match'))
   rr.append({'id':c['id'],'entry':c['entry'],'status':r['status'],'expected':c['expected'],'actual_value':r.get('actual_value')})
  # Exact closed observed branch/match decision coverage; unobserved remains UNKNOWN.
  root_reports={f:{'case_count':z['case_count'],'verified':z['verified'],'coverage':[{**q,'outcomes':[{'value':v,'count':z['events'][(q['definition'],q['pc'],q['source_path'],'branch'if q['kind']=='jump_false'else'match',v)],'status':'OBSERVED'if z['events'][(q['definition'],q['pc'],q['source_path'],'branch'if q['kind']=='jump_false'else'match',v)]else'UNKNOWN'}for v in q['cases']]}for q in z['sites']]}for f,z in root_reports.items()}
  save(bdir/'all-root-retained.json',{'cases':rr,'roots':root_reports})
  def goals(t,folder):
   folder.mkdir();rows=[]
   for i,c in enumerate(inputs):
    r=actual(t,folder/f'goal-{i}',c['args'],a.trace_limit);al=align(t,r,c['args'],ap['object']);rows.append({'id':c['case_id'],'args':c['args'],'actual':r,'alignment':al})
   save(folder/'goal-alignment.json',rows);return rows
  base=goals(tt[a.entry],bdir/'independent-goals');pins()
  witness=propose_witness(tt[a.entry],req['witness'],a,out/'symbolic')if req['witness'] is not None else None
  bst=[x['alignment']['status']for x in base];complete=sum(z['verified']for z in root_reports.values())==len(cases)and 'unknown'not in bst;rows=[]
  if complete and 'conflict'in bst:
   for j,c in enumerate(candidates):
    pins();p=out/f'candidate-{j}';p.mkdir();row={'id':c['id'],'edit':c['edit'],'status':'UNKNOWN'}
    try:
     src,prep,preview=ws.impl.profile.plan(snap,c['edit']);ws.impl.profile.require_ready(preview,preview['preview_token']);save(p/'preview.json',preview);save(p/'candidate-source.json',src)
     g,_=ws.impl.profile.validate(snap,src,prep,preview);save(p/'all-root-gate.json',g);need(g['status']=='tested'and g['spec_sha']==snap['approved_spec_sha']and len(g['cases'])==len(cases)and set(g['multi_entry']['entries'])==set(tt),'E_GATE','original all-root Gate fully supports candidate required')
     tr=transports(ws,src,pin['revision']+1,g,p/'candidate-transport',trace);ss={**snap,'source':src,'relation_report':{**snap['relation_report'],'identity_registry':preview['identity_registry']}};selected_equal(catalog(ss,pin,tr[a.entry]))
     al=goals(tr[a.entry],p/'independent-goals');sts=[q['alignment']['status']for q in al]
     row.update(status='all_match'if all(s=='observed_match'for s in sts)else 'conflict'if'conflict'in sts and'unknown'not in sts else'UNKNOWN',all_root_gate_cases=len(g['cases']),source_sha256=sha(src),goal_statuses=sts,preview_token=preview['preview_token'])
    except Exception as e:
     if not hasattr(e,'code'):raise
     row.update(status='refused'if e.code in ('E_TYPE','E_REF','E_MATCH','E_VALIDATOR')else'UNKNOWN',error_code=e.code,reason=str(e))
    rows.append(row)
  wins=[x for x in rows if x['status']=='all_match'];unique=complete and'conflict'in bst and len(wins)==1 and len(rows)==len(candidates)and all(x['status']in ('all_match','conflict','refused')for x in rows)
  pins();result={'ok':True,'program':pin,'selected_independent_goal_root':a.entry,'original_gate_root_count':len(tt),'original_gate_case_count':len(cases),'actual_retained_verified':sum(z['verified']for z in root_reports.values()),'selected_goal_case_count':len(inputs),'selected_goal_statuses':bst,'status':'VERIFIED_ROLE_SELECTED_GOAL_ALL_ROOT_GATE_DRAFT'if unique else'UNKNOWN_REPAIR'if candidates else'OBSERVED_ONLY','proposal':wins[0]if unique else None,'candidates':rows,'symbolic_witness':None if witness is None else{k:v for k,v in witness.items()if k!='actual'},'publication':'NOT_PUBLISHED','scope':'all original Gate roots checked; independent selected root branch goals only; retained decisions, no producer/payload causality or full dispatch claims'}
  save(out/'role-goal-workflow.json',result);return result,0
 finally:ws.close()
