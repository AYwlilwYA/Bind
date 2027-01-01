"""Read-only ordinary multi-entry goal evidence and bounded all-root repair draft.
No new execution semantics. Every root retains its own independent checked IR,
GoalStore, explicit input hashes, actual observer and original all-root Gate.
"""
from pathlib import Path
import copy,itertools
from experiments.object_view import need,sha,canon,Error
import standard_goal_wizard as wizard
import standard_goal_workflow as flow
import branch_witness as bw
import call_flow_evidence as cf
raw,save,read,command=flow.raw,flow.save,flow.read,flow.command
PROFILE='standard-0.1-workbench-direct-multi-entry-edit'
LEAF=wizard.LEAF
PINS={'standard_multi_edit': '0fd1df51c9e329c959f3fdbb0d44be3ca4681a2f6cb53c46f37176c2937344d3', 'standard_multi_entry_exported': 'bf0034a08b561b0d14522809fc9302a9d9f13f9f9967081a6bf3ce74428f302e', 'standard_multi_entry': '654fa8bd6ccfda298c3fb021bbd5ed28dee09bc07d75fc26f976cf6f25b740ae', 'standard_direct_large': '2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08', 'standard_large_project': '8313dd3fe0b03535e23ed60cfecf8d9e7e023bb624f6d8be8a1fe4fd667644ae', 'standard_goal_wizard': 'bdff05a66e15c495831b91d6e46896979a81affb7a1d03a19b84e5776c09033d', 'standard_goal_workflow': '07c365c179799afc969834e2c8f370245214ba9f5afd5cbd7f4cb8fd95cfb087', 'branch_witness': '0161d9b83e5cbbc4de04e126e2a56ac4234d3827c715944e65f6b971e21ab4dd', 'call_flow_evidence': '14733febac403e748ebbed71499412bc2f2366e786f5fd74b2d40d319c150abf', 'goal_leaf_profile': '54cdc51fe7298b7c6d03a4934b6d892e2535e802809c74271839cb6184ae6e08', 'goal_operations': '17bf7098b3504f611f754d6961a6db9c2f36f1469486f8929b80fefaf16c9225'}

def register(subs):
 p=subs.add_parser('standard-multi-goal-workflow',help='per-entry independent goals, actual coverage and explicitly finite all-root repair draft')
 p.add_argument('action',choices=('catalog','preview','draft','analyze'))
 for k in ('workspace','pin','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--entry');p.add_argument('--store',type=Path);p.add_argument('--request',type=Path);p.add_argument('--request-sha256')
 p.add_argument('--preview-sha256');p.add_argument('--allow-draft-save',action='store_true')
 p.add_argument('--max-states',type=int,default=12000);p.add_argument('--solver-ms',type=int,default=150);p.add_argument('--loop-backedges',type=int,default=8);p.add_argument('--trace-limit',type=int,default=16384)
 p.add_argument('--max-witnesses',type=int,default=4)

def scope(ws,snap,cli):
 import importlib
 import standard_multi_edit as me
 need(ws.c['kind']=='flat'and ws.c.get('edit_profile')==PROFILE and type(ws.impl.profile)is me.Profile and type(ws.impl.engine)is me.Engine,'E_SCOPE','exact ordinary multi-entry editor scope required')
 need(all(raw(importlib.import_module(k).__file__)==v for k,v in PINS.items()),'E_ENGINE','exact multi-entry/observer/goal components required')
 eng=ws.impl.engine;eng.verify_pins();ws.impl.profile.verify_snapshot(snap)
 need(snap['source']['role_scope']==[]and snap['source']['types']=={}and getattr(ws.impl.policy,'execution',None)is None and raw(eng.core)==eng.core_sha==flow.prior.FIXED,'E_SCOPE','pure role-free fixed scalar multi-entry only')
 need(snap['gate']['pins']==eng.pins and snap['approved_spec_sha']==ws.impl.policy.hash,'E_PIN','exact original all-root Gate/approval required')
 core=Path(cli).resolve().parents[1]/'bind-v35-call-flow/bind-core-call-flow-v35';need(raw(core)==bw.CORE,'E_ENGINE','exact V35 observer')
 return core

def transports(ws,src,rev,gate,out,trace):
 import standard_multi_entry_exported as me
 out.mkdir();w,primary,common,tt=me.transports(src,ws.impl.policy);g=gate['multi_entry'];need(g['primary']==primary and g['entry_graph_sha256']==common and set(tt)==set(g['entries'])and gate['program_sha']==sha(src),'E_PIN','exact all-root transport index')
 fixed=ws.impl.engine.core;ans={}
 for j,(f,b)in enumerate(tt.items()):
  p=out/f'root-{j}';p.mkdir();sp=save(p/'source.json',b);h=g['entries'][f]['checked_ir_sha256'];sh=sha(b)
  need(g['entries'][f]['transport_source_sha256']==sh,'E_PIN','exact root source receipt')
  ir=None
  for tag,co in [('fixed',fixed),('observer',trace)]:
   x,rc=command(p,tag+'-translate',[co,'translate',sp,'--expect-source-sha',sh]);need(rc==0 and x and x.get('ok')and x['entry']==f and x['independent_transport_verified']and x['checked_ir_sha256']==h==sha(x['ir']),'E_PIN','actual fixed/observer root IR differs')
   if ir is None:ir=x['ir']
   else:need(ir==x['ir'],'E_EVIDENCE','actual root IR bytes differ')
  need(ir['schema']==1 and not ir['imports']and not ir.get('constraints')and not ir.get('atomic_regions')and all(not fn['effect_mask']and not fn['may_pause']and not fn['requires_atomic']and not fn['type_params']and fn['returns']in ('i64','bool')and all(q['type']in ('i64','bool')for q in fn['ports'])for fn in ir['functions']),'E_SCOPE','exact ordinary checked scalar schema1 only')
  ip=save(p/'checked-ir.json',ir)
  for tag,co in [('fixed',fixed),('observer',trace)]:
   x,rc=command(p,tag+'-check-ir',[co,'check-ir',ip,'--expect-ir-sha',h,'--revision',rev]);need(rc==0 and x and x.get('ok')and x['entry']==f and x['checked_ir_sha256']==x['checked_ir_raw_sha256']==h and x['revision']==rev,'E_PIN','actual independent root revision/IR differs')
  receipt={'root':f,'program_sha256':sha(src),'common_entry_graph_sha256':common,'transport_sha256':sh,'checked_ir_sha256':h,'revision':rev,'observer_sha256':raw(trace)}
  save(p/'receipt.json',receipt);ans[f]={'sp':sp,'ip':ip,'ir':ir,'h':h,'doc':b,'core':fixed,'trace':trace,'rev':rev,'root':f,'receipt':receipt}
 return ans

def catalog(snap,pin,t):
 ir=t['ir'];root=ir['functions'][ir['entry']];f=t['root'];need(root['id']==f,'E_PIN','root index differs')
 reg=snap['relation_report']['identity_registry'];paths={(r['definition_id'],flow.prior.path_text(r['definition_id'],r['path'])):n for n,r in reg['live'].items()}
 cs=[]
 def add(k,sel,ep,ty,label,**extra):
  q={'kind':k,'selector':sel,'endpoint':ep,'expected_type':ty,'label':label,**extra};q['choice_id']=sha(q);cs.append(q)
 add('result',{'schema':LEAF,'kind':'return_value','def_id':f,'exit':'value','value_path':[]},{'def_id':f,'kind':'return','exit':'value'},root['returns'],'result '+f)
 for fn in ir['functions']:
  for i in fn['code']:
   if i['op']=='jump_false':
    n=paths.get((fn['id'],i['path']));need(n is not None,'E_SCOPE','exact stable node for checked branch required')
    add('branch_condition',{'schema':LEAF,'kind':'branch_condition','def_id':fn['id'],'source_path':i['path'],'value_path':[]},None,'bool',fn['id']+' / '+i['path'],node_id=n,pc=i['pc'])
 need(len(cs)<=256,'E_RESOURCE','bounded root choices')
 return {'schema':'bind.standard-goal-wizard-catalog-v1','profile':'branch','program':pin,'checked_ir_sha256':t['h'],'root_def_id':f,'inputs':[{'name':x['id'],'type':x['type']}for x in root['ports']],'choices':cs,'scope':'static checked exact selected exported entry; not all roots and no expectations inferred'}

def origin(cat,ap,ctx,pin):
 q=Path(ctx['origin_preview']);need(raw(q)==ctx['origin_preview_sha256'],'E_PIN','exact explicit per-root authoring receipt hash')
 x=read(q);need(x['schema']=='bind.standard-goal-wizard-preview-v1'and x['preview_sha256']==sha({k:v for k,v in x.items()if k!='preview_sha256'})and x['document_sha256']==sha(x['document'])==sha(ap['payload'])and x['document']==ap['payload']and x['program']==pin and x['profile']=='branch'and x['goal_head']['store_id']==ap['pin']['store_id']and x['approval_granted']is False,'E_PIN','exact root authoring receipt/approved payload/origin pin differs')
 need(ap['payload']['root_def_id']==cat['root_def_id'],'E_SCOPE','approved goal belongs to different exported root')
 for ch in ap['payload']['channels']:
  need(len([a for a in cat['choices']if a['selector']==ch['runtime_leaf']])==1,'E_STALE','approved root selector unavailable')

def same_choices(old,new,doc):
 for ch in doc['channels']:
  a=[q for q in old['choices']if q['selector']==ch['runtime_leaf']];b=[q for q in new['choices']if q['selector']==ch['runtime_leaf']]
  need(len(a)==len(b)==1 and a[0]==b[0],'E_STALE','candidate selected root endpoint changed; no implicit goal migration')

def fixed_domain(args):
 return {k:({'min':v,'max':v}if type(v)is int else {'values':[v]})for k,v in args.items()}
def predict(t,domain,a):
 try:
  r=bw.predict(t['ir'],domain,a.max_states,a.solver_ms,a.loop_backedges)
  return r,None
 except (ValueError,KeyError,TypeError,OSError)as e:return None,str(e)
def fixed_prediction(t,args,a):
 r,why=predict(t,fixed_domain(args),a)
 if r is None:return {'prediction':None,'unknown':[why]}
 decl,names,prefix,complete,unknown,work,proofs,cutoffs,pruned,queries=r
 solver=bw.Solver(decl,a.solver_ms);valid=[];checks=[]
 for g,path,value,dispatch in complete:
  z=solver.run(g,True);checks.append(z)
  if z['status']=='sat'and {names[k]:v for k,v in z['model'].items()}==args:valid.append({'branch_path':[list(i)for i in path],'dispatch_path':[list(i)for i in dispatch]})
  elif z['status']=='unknown':unknown.append('fixed path solver unknown')
 pred=valid[0]if len(valid)==1 and not unknown else None
 return {'prediction':pred,'unknown':unknown,'work':work,'queries':checks}
def actual(t,p,args,pred,limit):
 p.mkdir();root=t['root'];h=t['h'];rev=t['rev'];sp=t['sp'];ip=t['ip'];ir=t['ir'];base=['--args',canon(args).decode(),'--revision',rev,'--budget',1000000];res=[]
 for tag,co,flag in [('fixed',t['core'],[]),('observer',t['trace'],['--call-flow-trace','--trace-limit',limit])]:
  for kind,f,key,d in [('source',sp,'--expect-source-sha',sha(t['doc'])),('ir',ip,'--expect-ir-sha',h)]:
   x,rc=command(p,tag+'-'+kind,[co,'run'if kind=='source'else'run-ir',f,key,d,*base,*flag])
   if rc or not x or not x.get('ok'):return {'status':'UNKNOWN','reason':'actual execution rejected/trapped','component':tag+'-'+kind}
   need(x['entry']==root and x['revision']==rev and x['checked_ir_sha256']==h,'E_PIN','actual root/revision/IR changed');res.append(x)
 need(all(flow.prior.outcome(x)==flow.prior.outcome(res[0])for x in res)and res[2]['trace']['events']==res[3]['trace']['events'],'E_EVIDENCE','four actual root runs differ')
 for k,f,d,x in [('source',sp,sha(t['doc']),res[2]),('checked-ir',ip,h,res[3])]:
  lock={'core_sha256':bw.CORE,'raw_program_sha256':raw(f),'kind':k,'expected_canonical_sha256':d,'revision':rev,'authority':None}
  j=cf.journal(lock,root,p.name,args,x,0,limit,1000000);save(p/(k+'-journal.json'),j)
  try:g=cf.Evidence(j,ir,bw.CORE).report()
  except (ValueError,KeyError,TypeError)as e:return {'status':'UNKNOWN','reason':str(e)}
  save(p/(k+'-call-flow.json'),g)
  if g['status']!='verified_complete':return {'status':'UNKNOWN','reason':'incomplete checked root trace'}
 ev=res[2]['trace']['events'];path=[[x['definition'],x['pc'],x['path'],x['condition']]for x in ev if x['kind']=='branch'];dispatch=[[x['definition'],x['pc'],x['path'],x['stack_before']]for x in ev if x['kind']=='call_flow_instruction']
 if pred is None or pred['branch_path']!=path or pred['dispatch_path']!=dispatch:return {'status':'UNKNOWN','reason':'actual path differs from/incomplete frozen prediction'}
 return {'status':'VERIFIED_COMPLETE','value':res[0]['value'],'steps':res[0]['steps'],'branch_path':path,'dispatch_path':dispatch,'events':ev}

def align(t,r,args,doc):
 if r['status']!='VERIFIED_COMPLETE':return {'status':'unknown','reason':'root prediction/actual evidence incomplete'}
 c=[x for x in doc['cases']if x['input_sha256']==sha(args)]
 if len(c)!=1:return {'status':'unknown','reason':'no unique independent input approval'}
 case=c[0];rows=[];mapping={};states=[];fn={f['id']:f for f in t['ir']['functions']}
 for ch in doc['channels']:
  from goal_leaf_profile import selector
  s=selector(ch);vals=[];k=s['kind'];f=fn[s['def_id']]
  if k=='branch_condition':
   i=[i for i in f['code']if i['op']=='jump_false'and i['path']==s['source_path']];need(len(i)==1,'E_STALE','exact branch selector differs')
   for z in r['events']:
    if z['kind']=='branch'and z['definition']==f['id']and z['path']==i[0]['path']and z['pc']==i[0]['pc']:
     need(type(z['condition'])is bool and z['successor_pc']==(i[0]['pc']+1 if z['condition']else i[0]['a']),'E_EVIDENCE','branch successor differs')
     vals.append({'seq':z['seq'],'context':z['context'],'value':z['condition'],'pc':z['pc']})
  elif k=='return_value':
   need(f['id']==t['root']and s['exit']=='value'and s['value_path']==[],'E_SCOPE','exact root scalar return')
   for z in r['events']:
    if z['kind']=='return'and z['definition']==t['root']and z['context']==z['root_context']and z['exit']=='value':
     v=cf.scalar(z['value']);need(v==r['value'],'E_EVIDENCE','actual root result differs');vals.append({'seq':z['seq'],'context':z['context'],'value':v,'pc':z['pc']})
  else:raise Error('E_SCOPE','branch/root result only')
  exp=case['observations'][ch['id']];st='observed_match'if [x['value']for x in vals]==[x['value']for x in exp]else'conflict';states.append(st)
  for x,y in zip(vals,exp):
   if x['value']==y['value']:mapping[y['id']]=x
  rows.append({'channel':ch['id'],'status':st,'expected':exp,'actual':vals})
 edges=[]
 for x in case['edges']:
  need(x['kind']=='observed_order','E_SCOPE','same-context observed order only')
  a,b=mapping.get(x['from']),mapping.get(x['to']);st='unknown'if not a or not b or a['context']!=b['context']else'observed_match'if a['seq']<b['seq']else'conflict';states.append(st);edges.append({**x,'status':st})
 return {'status':'conflict'if'conflict'in states else'observed_match'if states and all(x=='observed_match'for x in states)else'unknown','case_id':case['id'],'root':t['root'],'observations':rows,'relations':edges,'value':r['value']}

def patterns(t,window):
 out=[]
 for f in t['ir']['functions']:
  for i in f['code']:
   if i['op']=='jump_false':
    for n in range(1,window+1):
     for v in itertools.product((False,True),repeat=n):
      out.append({'definition':f['id'],'pc':i['pc'],'path':i['path'],'visits':list(v),'id':sha([t['root'],f['id'],i['pc'],i['path'],v])})
 return out
def has(path,q):
 v=[x[3]for x in path if x[:3]==[q['definition'],q['pc'],q['path']]];n=len(q['visits'])
 return any(v[i:i+n]==q['visits']for i in range(len(v)-n+1))

def run_contexts(tt,contexts,goals,gatecases,a,out):
 out.mkdir();plans=[]
 for f,t in tt.items():
  ctx=contexts[f];g=goals[f];rows={}
  for c in gatecases:
   if c['entry']==f:rows[sha(c['args'])]={'args':c['args'],'gate_case':c['id'],'expected':c['expected'],'goal_case':None}
  for c in ctx['inputs']:
   k=sha(c['args']);rows.setdefault(k,{'args':c['args'],'gate_case':None,'expected':None,'goal_case':None})['goal_case']=c['case_id']
  for k,c in rows.items():c.update(predict=fixed_prediction(t,c['args'],a))
  plans.append({'root':f,'rows':list(rows.values())})
 pp=out/'prediction.json';save(pp,plans);ph=raw(pp);reports={};all_rows=[]
 for j,p in enumerate(plans):
  f=p['root'];t=tt[f];ctx=contexts[f];doc=goals[f]['object'];d=out/f'root-{j}';d.mkdir()
  qs=patterns(t,ctx['visit_window']);covered=set();seen=set();res=[]
  for n,c in enumerate(p['rows']):
   need(raw(pp)==ph,'E_PIN','frozen actual root plan changed');r=actual(t,d/f'case-{n}',c['args'],c['predict']['prediction'],a.trace_limit);al=align(t,r,c['args'],doc)
   if r['status']=='VERIFIED_COMPLETE':
    if c['gate_case'] is not None:need(r['value']==c['expected'],'E_EVIDENCE','original approved all-root Gate actual result differs');covered.update(q['id']for q in qs if has(r['branch_path'],q))
    seen.update(q['id']for q in qs if has(r['branch_path'],q))
   res.append({**c,'actual':r,'goal':al})
  # Explicit bounded search, only normal complete symbolic paths; any missing witness remains UNKNOWN.
  extra=[];domain,why=predict(t,ctx['domain'],a)if a.max_witnesses else(None,None)
  if domain is not None and a.max_witnesses:
   decl,names,_,whole,unknown,work,proofs,cutoff,pruned,queries=domain;solver=bw.Solver(decl,a.solver_ms);picked=set();count=0
   for q in qs:
    if q['id']in seen:continue
    for guards,path,v,dispatch in whole:
     if count>=64 or len(extra)>=a.max_witnesses:break
     path=[list(x)for x in path]
     if not has(path,q):continue
     count+=1;z=solver.run(guards,True)
     if z['status']!='sat':continue
     ar={names[k]:v for k,v in z['model'].items()}
     if sha(ar)in picked or any(h['args']==ar for h in p['rows']):continue
     fp=fixed_prediction(t,ar,a)
     if fp['prediction'] and fp['prediction']['branch_path']==path and fp['prediction']['dispatch_path']==[list(x)for x in dispatch]:
      extra.append({'target':q,'args':ar,'symbolic_model':z,'predict':fp});picked.add(sha(ar));break
  xp=d/'extra-prediction.json';save(xp,extra);xh=raw(xp);witness=[]
  for n,c in enumerate(extra):
   need(raw(xp)==xh,'E_PIN','frozen symbolic witness changed');r=actual(t,d/f'witness-{n}',c['args'],c['predict']['prediction'],a.trace_limit)
   if r['status']=='VERIFIED_COMPLETE':seen.update(q['id']for q in qs if has(r['branch_path'],q));r['regression_suggestion']={'args':c['args'],'expected':None,'observed_value':r['value']}
   witness.append({**c,'actual':r})
  report={'root':f,'gate_cases':sum(c['gate_case']is not None for c in res),'gate_verified':sum(c['gate_case']is not None and c['actual']['status']=='VERIFIED_COMPLETE'for c in res),'goal_cases':sum(c['goal_case']is not None for c in res),'goal_statuses':[c['goal']['status']for c in res if c['goal_case']is not None],'rows':res,'coverage':[dict(q,status='APPROVED_CATALOG_OBSERVED'if q['id']in covered else 'NEW_INPUT_OBSERVED'if q['id']in seen else'UNKNOWN')for q in qs],'witnesses':witness,'scope':'this root only; exact bounded search, no global unreachability'}
  reports[f]=report;all_rows+=res
 save(out/'report.json',reports);return reports

def invoke(a,Workspace,exact_config,read_json,cli):
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')==PROFILE,'E_SCOPE','exact ordinary multi-entry editor required')
 need(not a.output.exists(),'E_OUTPUT','new evidence directory required');need(1<=a.max_states<=30000 and 1<=a.solver_ms<=1000 and 1<=a.loop_backedges<=32 and 1<=a.trace_limit<=16384 and 0<=a.max_witnesses<=8,'E_RESOURCE','bounded actual/search budgets')
 out=a.output;out.mkdir();pin=read_json(a.pin);ws=Workspace(cfg,write=False)
 try:
  snap=ws.read(pin);trace=scope(ws,snap,cli);tt=transports(ws,snap['source'],pin['revision'],snap['gate'],out/'accepted',trace);cats={f:catalog(snap,pin,t)for f,t in tt.items()}
  if a.action!='analyze':
   need(a.entry in cats,'E_SCOPE','explicit selected actual approved root required');cat=cats[a.entry];save(out/'catalog.json',cat)
   if a.action=='catalog':return {'ok':True,'catalog':cat,'catalog_sha256':sha(cat),'available_roots':list(cats),'execution_performed':False,'approval_granted':False},0
   need(a.store is not None and a.request is not None and raw(a.request)==a.request_sha256,'E_INPUT','explicit root GoalStore and request SHA')
   form=read(a.request)
   if a.action=='preview':
    x=wizard.preview(cat,form,a.store,cli);save(out/'preview.json',x);v={'ok':True,**x,**wizard.render_target(out,x['document'])}
   else:
    need(a.allow_draft_save,'E_READONLY','explicit host draft-only permission required')
    v=wizard.draft_save(cat,form,a.store,cli,a.preview_sha256,out)
   need(ws.read(pin)==snap,'E_STALE','accepted all-root source changed');return v,0
  need(a.entry is None and a.store is None and a.request is not None and raw(a.request)==a.request_sha256,'E_INPUT','explicit all-root contexts/repair request SHA only')
  req=read(a.request);need(set(req)=={'schema','contexts','candidates'}and req['schema']=='bind.standard-multi-goal-workflow-v1','E_INPUT','exact all-root goal workflow request')
  need(type(req['contexts'])is list and 2<=len(req['contexts'])<=8,'E_RESOURCE','explicit 2..8 observed roots; larger scope unsupported')
  ctx={c['entry']:c for c in req['contexts']};need(len(ctx)==len(req['contexts'])and set(ctx)==set(cats),'E_SCOPE','exact independent context for EVERY approved exported root')
  goals={};gp={};total=0
  for f,c in ctx.items():
   need(set(c)=={'entry','domain','visit_window','store','revision','approved_sha256','origin_preview','origin_preview_sha256','inputs'}and type(c['visit_window'])is int and 1<=c['visit_window']<=3 and type(c['inputs'])is list and 1<=len(c['inputs'])<=16,'E_INPUT','exact per-root domain/approval/inputs')
   store=Path(c['store']);need(store.is_file()and store.stat().st_size<=64*1024*1024,'E_INPUT','explicit bounded GoalStore')
   gp[f]=(store,raw(store),Path(c['origin_preview']),c['origin_preview_sha256']);need(len({str(z[0].resolve())for z in gp.values()})==len(gp),'E_SCOPE','independent distinct GoalStore required per root')
   x,rc=command(out,'goal-'+str(len(goals)),[cli,'goal','view','--store',store,'--approved','--revision',c['revision']]);need(rc==0 and x and x.get('ok')and x['value']['pin']['approved_sha256']==c['approved_sha256']==sha(x['value']['object']),'E_PIN','exact approved root goal differs')
   g=x['value'];head,hr=command(out,'goal-head-'+str(len(goals)),[cli,'goal','view','--store',store,'--head']);need(hr==0 and head and head.get('ok')and head['value']==g['pin'],'E_STALE','exact current independent approved root head required');wizard.same_profile('branch',g['payload']);origin(cats[f],g,c,pin)
   approved={z['input_sha256']:z['id']for z in g['payload']['cases']};need(len(approved)==len(g['payload']['cases'])==len(c['inputs'])and all(set(v)=={'case_id','args'}and approved.get(sha(v['args']))==v['case_id']for v in c['inputs'])and len({sha(v['args'])for v in c['inputs']})==len(approved),'E_APPROVAL','explicit concrete input for every independently approved root case')
   need(set(c['domain'])=={q['name']for q in cats[f]['inputs']},'E_INPUT','exact root domain')
   # Existing solver checks type/bounds; unsupported domains fail closed.
   for q in cats[f]['inputs']:
    d=c['domain'][q['name']]
    need((q['type']=='i64'and set(d)=={'min','max'}and type(d['min'])is type(d['max'])is int and bw.LO<=d['min']<=d['max']<=bw.HI)or(q['type']=='bool'and set(d)=={'values'}and type(d['values'])is list and 1<=len(d['values'])<=2 and all(type(v)is bool for v in d['values'])and len(set(d['values']))==len(d['values'])),'E_INPUT','explicit typed domain bounds')
   total+=len(c['inputs']);goals[f]=g
  cases=ws.impl.policy.doc['cases'];need(total<=48 and len(cases)<=48,'E_RESOURCE','bounded original Gate and independent goal catalog')
  candidates=req['candidates'];need(type(candidates)is list and len(candidates)<=4 and all(type(c)is dict and set(c)=={'id','edit'}and c['edit'].get('op')=='standard_replace_leaf_v1'for c in candidates)and len({c['id']for c in candidates})==len(candidates)and len({sha(c['edit'])for c in candidates})==len(candidates),'E_INPUT','explicit finite leaf replacement family only')
  need(not candidates or len({(c['edit']['node_id'],c['edit']['old_node_sha'])for c in candidates})==1,'E_SCOPE','one exact stable leaf candidate family')
  def pins():
   need(ws.read(pin)==snap and raw(a.request)==a.request_sha256 and all(raw(s)==h and raw(o)==oh for s,h,o,oh in gp.values()),'E_STALE','accepted program, request or independent approval/receipt changed')
  pins();base=run_contexts(tt,ctx,goals,cases,a,out/'baseline');pins();rows=[]
  bstates=[v for r in base.values()for v in r['goal_statuses']];basecomplete=all(r['gate_verified']==r['gate_cases']for r in base.values())and sum(len(r['goal_statuses'])for r in base.values())==total and 'unknown'not in bstates
  if basecomplete and 'conflict'in bstates:
   for j,c in enumerate(candidates):
    pins();p=out/f'candidate-{j}';p.mkdir();row={'id':c['id'],'edit':c['edit'],'status':'UNKNOWN'}
    try:
     src,prep,preview=ws.impl.profile.plan(snap,c['edit']);ws.impl.profile.require_ready(preview,preview['preview_token']);save(p/'preview.json',preview);save(p/'candidate-source.json',src)
     g,_=ws.impl.profile.validate(snap,src,prep,preview);save(p/'all-root-gate.json',g)
     need(g['status']=='tested'and g['spec_sha']==snap['approved_spec_sha']and len(g['cases'])==len(cases)and set(g['multi_entry']['entries'])==set(tt),'E_GATE','all original root Gate cases required')
     tr=transports(ws,src,pin['revision']+1,g,p/'candidate-transport',trace)
     ss={**snap,'source':src,'relation_report':{**snap['relation_report'],'identity_registry':preview['identity_registry']}}
     for f,t in tr.items():same_choices(cats[f],catalog(ss,pin,t),goals[f]['payload'])
     # Candidate reruns original all-root Gate and all supplied goals; avoid redundant new-domain search.
     ca=copy.copy(a);ca.max_witnesses=0
     v=run_contexts(tr,ctx,goals,cases,ca,p/'actual');st=[x for r in v.values()for x in r['goal_statuses']]
     complete=all(r['gate_verified']==r['gate_cases']for r in v.values())and len(st)==total and 'unknown'not in st
     row.update(status='all_match'if complete and all(x=='observed_match'for x in st)else'conflict'if complete and'conflict'in st else'UNKNOWN',source_sha256=sha(src),all_root_gate_cases=len(g['cases']),goal_statuses={f:r['goal_statuses']for f,r in v.items()},preview_token=preview['preview_token'])
    except Exception as e:
     if not hasattr(e,'code'):raise
     row.update(status='refused'if e.code in ('E_TYPE','E_REF','E_VALIDATOR','E_MATCH')else'UNKNOWN',error_code=e.code,reason=str(e))
    rows.append(row)
  wins=[r for r in rows if r['status']=='all_match']
  unique=basecomplete and 'conflict'in bstates and len(wins)==1 and len(rows)==len(candidates)and all(r['status']in ('all_match','conflict','refused')for r in rows)
  pins()
  result={'ok':True,'program':pin,'all_approved_roots':list(tt),'original_gate_case_count':len(cases),'root_results':{f:{k:r[k]for k in ('gate_cases','gate_verified','goal_cases','goal_statuses','coverage')}for f,r in base.items()},'approval_count':total,'status':'VERIFIED_UNIQUE_ALL_ROOT_REPAIR_DRAFT'if unique else'UNKNOWN_REPAIR'if candidates else'OBSERVED_ONLY','proposal':wins[0]if unique else None,'candidates':rows,'publication':'NOT_PUBLISHED','scope':'each explicitly approved entry observed separately, bounded domain, only finite explicit stable leaf repair family; no automatic approval'}
  save(out/'multi-goal-workflow.json',result);return {**result,'root_results':{f:{k:v for k,v in r.items()if k!='coverage'}for f,r in result['root_results'].items()}},0
 finally:ws.close()
