"""Bounded local checked predicate witness for exact locked synchronous scope.
Existing SMT plus independently approved complete finite one-item operand catalog.
Never substitutes local SAT or final output coincidence for actual root witness."""
from pathlib import Path
import tempfile
from experiments.object_view import need,sha,canon
import standard_locked_workflow_goal_review as review
import standard_multi_threshold_goal_repair as prior_goal
import branch_witness as smt
from standard_locked_workflow_goal_review import raw,save,read,prior,locked
from goal_leaf_profile import selector
PROFILE=review.PROFILE
SCHEMA='bind.standard-locked-local-branch-witness-v1'
PINS={'review':'56e6ab6274c0f81d364ad990bc9fafab52e1a556c87592cadbfcd4207c959e21','prior_goal':'4c968ec30c295f9d615adab4dc739b06121b14812f3ac8af4309b920b1b4451a','smt':'0161d9b83e5cbbc4de04e126e2a56ac4234d3827c715944e65f6b971e21ab4dd'}
OPS={'gt':'>','ge':'>=','lt':'<','le':'<='}

def register(subs):
 p=subs.add_parser('standard-locked-local-branch-witness',help='SMT bounded checked local scalar predicate + actual independently approved finite root witness catalog; no global reachability')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=16384);p.add_argument('--budget',type=int,default=4000000);p.add_argument('--solver-ms',type=int,default=250)

def ref(n):return {'op':'ref','id':n}
def const(v):return {'op':'const','value':v}
def prim(n,*args):return {'op':'prim','name':n,'args':list(args)}
def bind(n,v):return {'op':'bind','target':n,'value':v}
def i64(v):return type(v)is int and smt.LO<=v<=smt.HI
def pred(op,d,k):return {'gt':d>k,'ge':d>=k,'lt':d<k,'le':d<=k}[op]

def successors(code,pc):
 x=code[pc];op=x['op']
 if op=='end':return []
 if op=='jump':return [x['a']]
 if op=='jump_false':return [pc+1,x['a']]
 if op=='match':return [a['target_pc']for a in x['arms']]
 return [pc+1]if pc+1<len(code)else[]

def reaches_without(code,target,blocked):
 seen=set();todo=[0]
 while todo:
  k=todo.pop()
  if k==blocked or k in seen:continue
  if k==target:return True
  need(0<=k<len(code),'E_EVIDENCE','checked CFG edge outside definition')
  seen.add(k);todo.extend(successors(code,k))
 return False

def shape(t,reg,req):
 r=reg['live'].get(req['node_id']);need(r and r['kind']=='stmt','E_STALE','exact stable branch statement')
 owner=r['definition_id'];p=r['path'];ds=t['defs'];f=ds[owner];st=review.at(f,p)
 need(sha(st)==req['node_sha'],'E_STALE','exact approved selected branch fingerprint differs')
 need(len(p)==4 and p[0]=='body'and type(p[1])is int and p[1]>0 and p[2:]==['body',0],'E_SCOPE','one branch at beginning of bounded keep body only')
 j=p[1];loop=f['body'][j];cond=st.get('cond',{});args=cond.get('args',[])
 need(st.get('op')=='activate'and st.get('mode')=='once'and st.get('else')==[]and loop.get('op')=='activate'and loop.get('mode')=='keep'and loop.get('else')==[]and len(loop['body'])==2 and cond.get('op')=='prim'and cond.get('name')in OPS and len(args)==2,'E_SCOPE','exact simple scalar branch in two-statement keep')
 l=args[0];k=args[1];need(l.get('op')=='prim'and l.get('name')=='get'and len(l.get('args',[]))==2 and all(q.get('op')=='ref'for q in l['args'])and k.get('op')=='const'and i64(k.get('value')),'E_SCOPE','exact list item compared to explicit i64 literal')
 ls,ix=[q['id']for q in l['args']];need(ls!=ix and loop['cond']==prim('lt',ref(ix),prim('len',ref(ls)))and f['body'][j-1]==bind(ix,const(0))and loop['body'][1]==bind(ix,prim('add',ref(ix),const(1))),'E_SCOPE','exact zero-to-length unit traversal only')
 need(len(st['body'])==1 and st['body'][0].get('op')=='bind','E_SCOPE','single local counter in selected true branch only')
 counter=st['body'][0]['target'];need(counter not in (ls,ix) and st['body'][0]==bind(counter,prim('add',ref(counter),const(1))),'E_SCOPE','one simple local counter update only')
 origins=[]
 for i,x in enumerate(f['body'][:j-1]):
  if x.get('op')!='bind'or x.get('target')!=ls:continue
  v=x['value'];ag=v.get('args',[])
  if v.get('op')=='prim'and v.get('name')=='get'and len(ag)==2 and ag[0].get('op')=='ref'and ag[1].get('op')=='const'and type(ag[1].get('value'))is str:origins.append((i,ag[0]['id'],ag[1]['value']))
 need(len(origins)==1,'E_SCOPE','unique explicit list carrier from formal record field required')
 bi,pid,field=origins[0];ports=f['ports'];need(pid in ports and type(ports[pid]['type'])is dict and set(ports[pid]['type'])=={'record'}and ports[pid]['type']['record'].get(field)=={'list':'i64'},'E_SCOPE','exact formal carrier declares field list<i64>')
 abi=ports[pid]['abi_name'];ff=next((x for x in t['ir']['functions']if x['id']==owner),None);need(ff and not ff['type_params']and ff['returns'] and not ff['effect_mask']and not ff['may_pause'],'E_SCOPE','exact pure checked owner must link')
 pp=[q for q in ff['ports']if q['id']==abi];need(len(pp)==1 and pp[0]['type']==ports[pid]['type'],'E_EVIDENCE','checked formal carrier type differs')
 cc=ff['code'];names=ff['locals'];need(all(names.count(n)==1 for n in (ls,ix,counter)),'E_SCOPE','unique checked local slots');lslot,islot,cslot=[names.index(n)for n in (ls,ix,counter)]
 def path(ps):return prior.path_text(owner,ps)
 def unique(pa,op):xs=[x for x in cc if x['path']==path(pa)and x['op']==op];need(len(xs)==1,'E_SCOPE','unique exact checked '+op+' path required');return xs[0]
 take=unique(['body',bi],'bind');bpc=take['pc'];need(bpc>=3 and take['a']==lslot and [x['op']for x in cc[bpc-3:bpc+1]]==['load','const','prim','bind']and cc[bpc-3]['a']==pp[0]['slot']and cc[bpc-2]['literal']==field and cc[bpc-1]['primitive']=='get'and cc[bpc-1]['b']==2,'E_EVIDENCE','exact independently checked list carrier load/get/bind')
 init=unique(['body',j-1],'bind');start=init['pc']-1;g=unique(['body',j],'jump_false');b=unique(p,'jump_false');pc=b['pc'];end=start+22
 need(start>=0 and end<len(cc)and bpc<start and not reaches_without(cc,start,bpc),'E_SCOPE','carrier binding does not dominate local loop')
 # Verify entire exact checked singleton-iteration skeleton, including
 # condition evaluation stack shape and both outgoing branch paths.
 seq=cc[start:end+1];need([x['op']for x in seq]==['const','bind','load','load','prim','prim','jump_false','load','load','prim','const','prim','jump_false','load','const','prim','bind','jump','load','const','prim','bind','jump'],'E_SCOPE','unsupported checked loop/branch carrier skeleton')
 need(seq[0]['literal']==0 and seq[1]['a']==islot and seq[2]['a']==islot and seq[3]['a']==lslot and seq[4]['primitive']=='len'and seq[4]['b']==1 and seq[5]['primitive']=='lt'and seq[5]['b']==2 and g==seq[6]and g['a']==end+1 and seq[7]['a']==lslot and seq[8]['a']==islot and seq[9]['primitive']=='get'and seq[9]['b']==2 and seq[10]['literal']==k['value']and seq[11]['primitive']==cond['name']and seq[11]['b']==2 and b==seq[12]and b['a']==seq[18]['pc']and seq[13]['a']==cslot and seq[14]['literal']==1 and seq[15]['primitive']=='add'and seq[15]['b']==2 and seq[16]['a']==cslot and seq[17]['a']==seq[18]['pc']and seq[18]['a']==islot and seq[19]['literal']==1 and seq[20]['primitive']=='add'and seq[20]['b']==2 and seq[21]['a']==islot and seq[22]['a']==seq[2]['pc'],'E_EVIDENCE','checked loop predicate or exact branch targets differ')
 need(not any(x['op']in ('bind','unbind')and x['a']==lslot for x in cc[bpc+1:end+1])and not any(x['op']in ('bind','unbind')and x['a']==pp[0]['slot']for x in cc[:bpc]),'E_SCOPE','carrier cannot be rebound before selected branch')
 for q in range(len(cc)):
  if not start<=q<=end:need(all(not start<v<=end for v in successors(cc,q)),'E_SCOPE','alternate entry to selected loop')
 def stable(pa,kind):
  ids=[i for i,x in reg['live'].items()if x['definition_id']==owner and x['path']==pa and x['kind']==kind];need(len(ids)==1,'E_STALE','unique stable selected expression/statement identity');return ids[0]
 return {'owner':owner,'branch_node_id':req['node_id'],'branch_node_sha256':req['node_sha'],'branch_path':path(p),'branch_pc':pc,'true_successor_pc':pc+1,'false_successor_pc':b['a'],'comparison':cond['name'],'literal':k['value'],'threshold_node_id':stable(p+['cond','args',1],'expr'),'condition_node_id':stable(p+['cond'],'expr'),'loop_node_id':stable(['body',j],'stmt'),'loop_guard_pc':g['pc'],'loop_guard_path':g['path'],'carrier_binding_node_id':stable(['body',bi],'stmt'),'formal_port_id':pid,'formal_port_abi_name':abi,'formal_field':field,'formal_port_type':pp[0]['type'],'checked_loop_slice_sha256':sha(seq),'scope':'exact checked list field from immutable formal record, zero-start one-step keep, exact local predicate; one element only actual witness'}

def catalog(goals,docs,loc,t,domain):
 out=[]
 fields={'case':['case'],'matched_count':['value','matched_count'],'p50_days':['value','p50_days'],'p95_days':['value','p95_days'],'late_count':['value','late_count']}
 for g in goals:
  doc=docs[g['id']];need(doc['root_def_id']==t['root']and doc['interface']is None and not doc['edges']and all(not c['edges']for c in doc['cases']),'E_SCOPE','exact root and finite leaf/branch goal only')
  ch={c['id']:c for c in doc['channels']};need(set(ch)==set(fields)|{'branch'},'E_SCOPE','exact single-item independent raw-delay boundary goal channels')
  for k,p in fields.items():
   s=selector(ch[k]);need(s['kind']=='return_value'and s['def_id']==t['root']and s['exit']=='value'and s['value_path']==p and ch[k]['cardinality']=='one','E_SCOPE','exact independent final result scalar selector')
  s=selector(ch['branch']);need(s['kind']=='branch_condition'and s['def_id']==loc['owner']and s['source_path']==loc['branch_path']and ch['branch']['cardinality']=='sequence','E_SCOPE','exact approved selected branch path')
  cs=[c for c in doc['cases']if c['input_sha256']==sha(g['args'])];need(len(cs)==1,'E_PIN','exact independently approved input');c=cs[0];need(all(len(v)==1 for v in c['observations'].values()),'E_SCOPE','explicit one expected scalar/branch occurrence')
  w={k:c['observations'][k][0]['value']for k in ch};d=w['p50_days'];need(w['case']=='Ok'and type(w['matched_count'])is int and w['matched_count']==1 and i64(d)and type(w['p95_days'])is int and w['p95_days']==d and type(w['late_count'])is int and w['late_count']in (0,1)and type(w['branch'])is bool,'E_SCOPE','explicit approved domain only one matched raw delay and one branch')
  out.append({'goal_id':g['id'],'args_sha256':sha(g['args']),'explicit_independent_delay':d,'approved_expected':w,'predicted_branch':pred(loc['comparison'],d,loc['literal'])})
 ds=[x['explicit_independent_delay']for x in out];want=list(range(domain['min'],domain['max']+1))
 return out,sorted(ds)==want and len(set(ds))==len(ds)

def solve(loc,domain,rows,ms):
 lo,hi=domain['min'],domain['max'];g=[smt.expr('<=',smt.integer(lo),'p0'),smt.expr('<=','p0',smt.integer(hi))];c=smt.expr(OPS[loc['comparison']],'p0',smt.integer(loc['literal']));res=[]
 try:
  s=smt.Solver([('p0','Int')],ms)
  for v in (False,True):
   x=s.run(g+[c if v else smt.expr('not',c)],True);want=[d for d in range(lo,hi+1)if pred(loc['comparison'],d,loc['literal'])==v]
   if x['status']=='sat':
    d=x['model'].get('p0');need(type(d)is int and d in want,'E_EVIDENCE','SMT local witness outside independent interval');chosen=[r['goal_id']for r in rows if r['explicit_independent_delay']==d];need(len(chosen)==1,'E_EVIDENCE','local witness lacks unique approved root input mapping')
   elif x['status']=='unsat':need(not want,'E_EVIDENCE','SMT exclusion differs from bounded predicate');d=None;chosen=[]
   else:d=None;chosen=[]
   res.append({'condition':v,'local_smt':x,'local_model_delay':d,'mapped_approved_goal_id':chosen[0]if chosen else None})
 except OSError:return []
 return res

def actual(t,loc,g,r,p,a):
 p.mkdir();args=save(p/'args.json',g['args']);xs=[]
 for name,file,key,d in [('source',t['sp'],'--expect-source-sha',t['s']),('ir',t['ip'],'--expect-ir-sha',t['h'])]:
  v,rc=prior.command(None,name,[t['core'],'run'if name=='source'else'run-ir',file,key,d,'--args-file',args,'--revision',t['rev'],'--budget',a.budget,'--trace-limit',a.trace_limit])
  if rc or not v or not v.get('ok')or v.get('status')!='returned':return {'goal_id':g['id'],'status':'UNKNOWN','reason':'actual normal return unavailable','component':name,'code':v.get('code')if v else None}
  need(v['entry']==t['root']and v['revision']==t['rev']and v['checked_ir_sha256']==t['h']and v['input_raw_sha256']==raw(file)and (v['source_sha256']==t['s']if name=='source'else v['checked_ir_raw_sha256']==t['h'])and v['trace']['program'].get('source_sha256'if name=='source'else'checked_ir_sha256')==d,'E_PIN','exact actual transport differs')
  xs.append(v)
 x,y=xs;need(prior.outcome(x)==prior.outcome(y)and {k:v for k,v in x['trace'].items()if k!='program'}=={k:v for k,v in y['trace'].items()if k!='program'},'E_EVIDENCE','actual source/IR values or trace differ')
 proofs=[review.lifecycle(t,v,a.trace_limit)for v in xs];tr=x['trace']
 if any(v is None for v in proofs):return {'goal_id':g['id'],'status':'UNKNOWN','reason':'complete actual synchronous event stream absent','total_events':tr['total_events'],'retained_events':len(tr['events'])}
 acts,returns=proofs[0];owners=[e for e in acts.values()if e['definition']==loc['owner']]
 if len(owners)!=1:return {'goal_id':g['id'],'status':'UNKNOWN','reason':'one exact actual owner activation required'}
 act=owners[0];ctx=act['context'];o=act['inputs'].get(loc['formal_port_abi_name']);field=o.get('fields',{}).get(loc['formal_field'])if type(o)is dict and o.get('kind')=='record'and not o.get('omitted')and not o.get('inspection_only')else None
 if type(field)is not dict or field.get('kind')!='list'or field.get('complete')is not True or field.get('length')!=1 or len(field.get('prefix',[]))!=1:return {'goal_id':g['id'],'status':'UNKNOWN','reason':'exact complete one-element actual carrier field not retained','actual_carrier_outline':field}
 el=field['prefix'][0]
 if type(el)is not dict or set(el)!={'kind','value'}or el['kind']!='i64'or not i64(el['value']):return {'goal_id':g['id'],'status':'UNKNOWN','reason':'exact actual scalar list item omitted'}
 d=el['value'];ev=tr['events'];bs=[e for e in ev if e['kind']=='branch'and e['definition']==loc['owner']and e['context']==ctx and e['pc']==loc['branch_pc']and e['path']==loc['branch_path']];guards=[e for e in ev if e['kind']=='branch'and e['definition']==loc['owner']and e['context']==ctx and e['pc']==loc['loop_guard_pc']and e['path']==loc['loop_guard_path']]
 if len(bs)!=1 or [e['condition']for e in guards]!=[True,False]or not(act['seq']<guards[0]['seq']<bs[0]['seq']<guards[1]['seq']<returns[ctx]['seq']):return {'goal_id':g['id'],'status':'UNKNOWN','reason':'actual singleton index traversal not fully proved'}
 b=bs[0];expected=r['approved_expected'];root=t['ir']['functions'][t['ir']['entry']];v=x['value'];need(locked.check_type(root['returns'])and locked.validate_value(root['returns'],v),'E_EVIDENCE','actual typed root result invalid')
 got={'case':v['case'],'branch':b['condition']}
 if v['case']=='Ok':
  for k in ('matched_count','p50_days','p95_days','late_count'):got[k]=v['value'].get(k)
 agrees=(d==r['explicit_independent_delay']and b['condition']==r['predicted_branch']==pred(loc['comparison'],d,loc['literal'])and got==expected)
 row={'goal_id':g['id'],'status':'MATCH'if agrees else'CONFLICT','actual_root_complete_result_sha256':sha(v),'actual_source_ir_agree':True,'actual_source_trace_sha256':sha(x['trace']),'actual_ir_trace_sha256':sha(y['trace']),'actual_approved_root_input_sha256':sha(g['args']),'actual_final_values':got,'actual_local_delay':d,'actual_carrier_outline':field,'actual_owner_context':ctx,'actual_owner_activation_seq':act['seq'],'actual_owner_callsite':act['callsite'],'actual_loop_guard_seqs':[e['seq']for e in guards],'actual_branch_seq':b['seq'],'actual_branch_condition':b['condition'],'actual_checked_ir_sha256':t['h'],'actual_revision':t['rev'],'actual_event_stream_complete':True}
 save(p/'actual-local-root-witness.json',row);return row

def invoke(a,Workspace,exact_config,read_json,cli):
 need(raw(review.__file__)==PINS['review']and raw(prior_goal.__file__)==PINS['prior_goal']and raw(smt.__file__)==PINS['smt']and raw(locked.__file__)==review.PIN,'E_ENGINE','exact original checked observer/GoalStore/SMT components')
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')==PROFILE,'E_SCOPE','exact ordinary locked pure synchronous project only')
 need(1<=a.trace_limit<=16384 and 1<=a.budget<=5000000 and 1<=a.solver_ms<=1000,'E_RESOURCE','bounded actual and solver evidence')
 req=read_json(a.request);rh=raw(a.request);need(type(req)is dict and set(req)=={'schema','node_id','node_sha','domain','goals'}and req['schema']==SCHEMA and rh==a.request_sha256 and type(req['goals'])is list and 1<=len(req['goals'])<=16,'E_INPUT','exact explicit local branch request')
 domain=req['domain'];need(type(domain)is dict and set(domain)=={'min','max'}and i64(domain['min'])and i64(domain['max'])and 0<=domain['min']<=domain['max']and domain['max']-domain['min']<16,'E_SCOPE','explicit small complete nonnegative scalar interval only')
 need(not a.output.exists(),'E_OUTPUT','new private evidence directory');out=a.output;out.mkdir();ws=Workspace(cfg,write=False)
 try:
  pin=read_json(a.pin);snap=ws.read(pin);sc=locked.scope(ws,snap);src=snap['source'];reg=snap['relation_report']['identity_registry'];g=snap['gate'];goals=req['goals'];views,pins=prior_goal.goal_views(cli,goals,out)
  approved={(x['entry'],sha(x['args']))for x in ws.impl.policy.doc['cases']};need(all((views[x['id']]['root_def_id'],sha(x['args']))in approved for x in goals),'E_SCOPE','explicit independently approved inputs must also be original Gate cases')
  with tempfile.TemporaryDirectory(prefix='bind-local-predicate-transport-',dir=out)as td:
   t=review.transport(ws,src,pin['revision'],{'standard_source_sha256':sha(src),'transport_source_sha256':g['transport_source_sha256'],'checked_ir_sha256':g['checked']['checked_ir_sha256']},Path(td)/'transport',reg)
   try:loc=shape(t,reg,req)
   except Exception as e:
    if getattr(e,'code',None)!='E_SCOPE':raise
    need(ws.read(pin)==snap and locked.scope(ws,snap)==sc and prior_goal.goal_views(cli,goals)[1]==pins and raw(a.request)==rh,'E_STALE','original authority or independent approval changed')
    r={'ok':True,'schema':'bind.standard-locked-local-branch-witness-report-v1','program':pin,'status':'UNKNOWN','reason':'unsupported checked local operand/loop shape: '+str(e),'complete_independent_catalog':False,'original_transport':t['receipt'],'original_policy_sha256':sc['approved_policy_sha256'],'approved_goal_pins':pins,'checked_local_predicate':None,'explicit_domain':domain,'solver_queries':[],'actual_cases':[],'publication':'NOT_PUBLISHED','scope':'no unsupported local branch or actual root reachability inferred'}
    save(out/'standard-locked-local-branch-witness.json',r);return r,0
   rows,covered=catalog(goals,views,loc,t,domain)
   queries=solve(loc,domain,rows,a.solver_ms)if covered else[]
   plan={'program':pin,'request_sha256':rh,'approved_goal_pins':pins,'checked_local_predicate':loc,'explicit_domain':domain,'complete_independent_catalog':covered,'per_case_prediction':rows,'solver_queries':queries,'scope':'local i64 predicate only; actual root singleton witness required'}
   pp=save(out/'prediction-before-actual.json',plan);ph=raw(pp);actuals=[]
   if covered and len(queries)==2 and all(q['local_smt']['status']in ('sat','unsat')for q in queries):
    for q,r in zip(goals,rows):
     need(raw(pp)==ph,'E_PIN','frozen prediction changed');actuals.append(actual(t,loc,q,r,out/q['id'],a))
   receipt=t['receipt']
  complete=covered and len(actuals)==len(goals)and all(r['status']=='MATCH'for r in actuals)
  results=[]
  for q in queries:
   status='UNKNOWN';w=None
   if complete:
    if q['local_smt']['status']=='unsat':status='UNREACHABLE_IN_EXPLICIT_LOCAL_DOMAIN'
    else:
     hit=next(r for r in actuals if r['goal_id']==q['mapped_approved_goal_id']);need(hit['actual_branch_condition']==q['condition']and hit['actual_local_delay']==q['local_model_delay'],'E_EVIDENCE','actual verified witness differs from frozen SMT model');w=hit;status='REACHABLE_IN_APPROVED_ROOT_CATALOG'
   results.append({**q,'status':status,'actual_root_witness':w})
  need(ws.read(pin)==snap and locked.scope(ws,snap)==sc and prior_goal.goal_views(cli,goals)[1]==pins and raw(a.request)==rh and raw(pp)==ph,'E_STALE','original authority or independent approval changed')
  r={'ok':True,'schema':'bind.standard-locked-local-branch-witness-report-v1','program':pin,'status':'VERIFIED_APPROVED_LOCAL_BRANCH_WITNESSES'if complete else'UNKNOWN','reason':None if complete else'approved finite domain incomplete or actual singleton witness unavailable/conflicting','prediction_sha256':ph,'complete_independent_catalog':covered,'original_transport':receipt,'original_policy_sha256':sc['approved_policy_sha256'],'approved_goal_pins':pins,'checked_local_predicate':loc,'explicit_domain':domain,'solver_queries':results,'actual_cases':actuals,'publication':'NOT_PUBLISHED','scope':'exact local comparison on one explicitly approved complete scalar domain/catalog with actual source/checked IR singleton list witness; no whole program or global reachability claim'}
  save(out/'standard-locked-local-branch-witness.json',r);return r,0
 finally:ws.close()
