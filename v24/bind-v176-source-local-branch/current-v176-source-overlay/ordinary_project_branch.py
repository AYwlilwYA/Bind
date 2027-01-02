"""Read-only ordinary schema1 branch observation and bounded witness.

Uses only the original current standard graph, fixed checked IR, original
branch model and original source/IR lifecycle verifier. No new approval.
"""
from pathlib import Path
import hashlib,importlib,os,stat
from experiments.object_view import Error,need,canon,sha

CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
PROFILE='standard-0.1-workbench-direct-graph-move'
CONFIG={'schema','kind','database','store_id','writable','policy','approved_spec_sha256','core','core_sha256','edit_profile'}
PINS={
 'project_policy_transition_review.py':'73a1db0f9c4f5db375a83d1acce3420d2095655d856f4d0d428639fe0ae9648a',
 'standard_ordinary_flow_query.py':'e05585b958830faa1058cb5a11661103db4839be6f389c95f9b6d6cab6e2a73b',
 'standard_ordinary_goal_diagnose.py':'7cf80885038bd8d7734a1b77a9b2fcb4d582f6901f1c2d21a2022b7367948965',
 'standard_ordinary_goal_scope.py':'7bd3fd6a95f71eeef5f737cf5a98b46693ccbe29b32962a9e2d245c07f2bac97',
 'standard_direct_context_observer.py':'c23834c23dfb2f6660315957b0b192a490d293aec2eb134761011976188584b5',
 'goal_direct_context.py':'e0091d8e3018e66575bdcc37e3e5843abb42d18d861efd899f2f354b451011be',
 'standard_local_closed_observed_flow.py':'c0b0947fa03d39b7f5bd4c906dffa8a6e2ffeae12960a5b7c5311e3f2a19a9bd',
 'observed_alignment.py':'2281e48a98bb41386515ca44c2decb76f11946c89b603242f33a7d08b8969661',
 'branch_witness.py':'0161d9b83e5cbbc4de04e126e2a56ac4234d3827c715944e65f6b971e21ab4dd',
 'call_flow_evidence.py':'14733febac403e748ebbed71499412bc2f2366e786f5fd74b2d40d319c150abf',
}
MB=1024**2
MAX_STEPS=50000
MAX_SITES=16
MAX_FUNCTIONS=8
MAX_CASES=8
MAX_QUERY=32
TYPE=('i64','bool')
PRIMS={'add','sub','mul','div','lt','le','gt','ge','eq','ne','and','or','not','select'}
OPS={'const','load','bind','unbind','jump','jump_false','prim','call','end'}
SCHEMA='bind.ordinary-branch-request-v1'
ANCHOR={'node_id','node_sha256','definition_id','checked_pc','source_path'}
AUTO_PATH={'mode':'unobserved_complete_branch_path'}
MAX_PATH_CLASSES=64

def raw(b):return hashlib.sha256(b).hexdigest()
def path(p):
 p=Path(p).absolute();need(p.resolve()==p,'E_INPUT','canonical ordinary branch path required');return p
def ident(s):return(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)
def capture(p,lim):
 p=path(p);fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<=a.st_size<=lim,'E_RESOURCE','bounded independent regular branch file')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(lim+1)
  z=os.fstat(fd);need(len(b)==a.st_size and len(b)<=lim and ident(a)==ident(z)==ident(p.stat()) and p.resolve()==p,'E_STALE','branch input changed')
  return b,ident(a)
 finally:os.close(fd)
def dirid(p):
 s=path(p).stat();need(stat.S_ISDIR(s.st_mode),'E_OUTPUT','exact external evidence directory');return(s.st_dev,s.st_ino,s.st_mode)
def scalar(t,v):
 return (type(v)is int and -(1<<63)<=v<1<<63)if t=='i64'else type(v)is bool if t=='bool'else False
def branch_key(a,b):return(a['definition_id'],a['checked_pc'],a['source_path'],b)
def prefix(f,p):return '$/defs/'+f+'/'+('/'.join(str(x).replace('~','~0').replace('/','~1')for x in p))
def at(x,p):
 for k in p:x=x[k]
 return x

def anchors(s,t):
 ir=t['ir'];fs=ir['functions'];need(ir['schema']==1 and ir['imports']==[] and 1<=len(fs)<=MAX_FUNCTIONS and sum(len(f['code'])for f in fs)<=2048,'E_SCOPE','bounded pure scalar checked schema1 only')
 defs={}
 for p in s['source']['packages']:
  for tab in [p.get('defs',{}),*[m.get('defs',{})for m in p.get('modules',{}).values()]]:
   for n,f in tab.items():
    k=p['id']+'@'+p['version']+'::'+n;need(k not in defs,'E_SCHEMA','unique original canonical definition');defs[k]=f
 idx={}
 for nid,r in s['relation_report']['identity_registry']['live'].items():
  if r['kind']=='stmt':idx.setdefault((r['definition_id'],prefix(r['definition_id'],r['path'])),[]).append((nid,r))
 aa={};memo={};vis=set()
 def cost(n):
  if n in memo:return memo[n]
  need(n not in vis,'E_SCOPE','recursive branch exploration unsupported');vis.add(n)
  f=fs[n];need(f['index']==n and f['id']in defs and f['returns']in TYPE and f['exits']==['value'] and not f['effect_mask'] and not f['may_pause'] and not f['requires_atomic'] and f['type_params']==[] and all(p['type']in TYPE for p in f['ports']),'E_SCOPE','pure direct scalar branch scope')
  total=len(f['code'])
  for i,x in enumerate(f['code']):
   op=x['op'];need(i==x['pc']and op in OPS and (op!='prim'or x['primitive']in PRIMS)and (op not in ('jump','jump_false')or i<x['a']<len(f['code'])),'E_SCOPE','acyclic original scalar branch model opcode only')
   if op=='const':need(type(x['literal'])in (int,bool),'E_SCOPE','non-scalar literal')
   if op=='call':
    need(type(x['a'])is int and 0<=x['a']<len(fs),'E_SCOPE','exact linked direct call');total+=cost(x['a'])
   if op=='jump_false':
    z=idx.get((f['id'],x['path']),[]);need(len(z)==1,'E_SCOPE','exact unique stable original branch statement required')
    nid,r=z[0];node=at(defs[f['id']],r['path'])
    need(node['op']=='activate'and node['mode']=='once' and nid not in aa,'E_SCOPE','one checked decision per stable once statement only')
    aa[nid]={'node_id':nid,'node_sha256':sha(node),'definition_id':f['id'],'checked_pc':i,'source_path':x['path']}
   need(total<=MAX_STEPS,'E_RESOURCE','conservative acyclic dispatch expansion cap')
  vis.remove(n);memo[n]=total;return total
 bound=cost(ir['entry'])
 need(len(memo)==len(fs)and 1<=len(aa)<=MAX_SITES,'E_SCOPE','bounded linked ordinary branch sites')
 return aa,bound

def normal(req,t,aa,cases):
 need(type(req)is dict and set(req)=={'schema','domain','references','target'}and req['schema']==SCHEMA,'E_INPUT','exact branch request schema')
 d=req['domain'];ports={p['id']:p['type']for p in t['ir']['functions'][t['ir']['entry']]['ports']}
 need(type(d)is dict and set(d)==set(ports) and 1<=len(ports)<=8,'E_INPUT','explicit domain for every checked root port')
 card=1
 for k,typ in ports.items():
  x=d[k];need(type(x)is dict,'E_INPUT','exact typed finite domain')
  if typ=='i64':
   need(set(x)=={'min','max'}and scalar(typ,x['min'])and scalar(typ,x['max'])and x['min']<=x['max'],'E_INPUT','exact inclusive i64 domain');card*=x['max']-x['min']+1
  else:
   need(set(x)=={'values'}and type(x['values'])is list and 1<=len(x['values'])<=2 and all(type(v)is bool for v in x['values'])and len(set(x['values']))==len(x['values']),'E_INPUT','explicit Bool domain');card*=len(x['values'])
 def within(args):
  return type(args)is dict and set(args)==set(ports)and all(scalar(v,args[k])and (d[k]['min']<=args[k]<=d[k]['max']if v=='i64'else args[k]in d[k]['values'])for k,v in ports.items())
 def selected(x):
  need(type(x)is dict and set(x)==ANCHOR and type(x['node_id'])is str and aa.get(x['node_id'])==x,'E_STALE','exact selected stable branch anchor differs');return x['node_id']
 need(all(within(c['args'])for c in cases),'E_INPUT','original case outside explicit observation domain')
 refs=req['references'];need(type(refs)is list and len(refs)<=MAX_CASES,'E_INPUT','bounded independent reference cases')
 by={}
 for r in refs:
  need(type(r)is dict and set(r)=={'args','expected_value','branches'}and within(r['args']) and (r['expected_value'] is None or scalar(t['check']['returns'],r['expected_value']))and type(r['branches'])is list and 1<=len(r['branches'])<=MAX_SITES,'E_INPUT','explicit independent branch sequence and optional scalar expected')
  h=sha(r['args']);need(h not in by,'E_INPUT','unique exact independent branch case');seen=set()
  for q in r['branches']:
   need(type(q)is dict and set(q)=={'anchor','expected'}and type(q['expected'])is list and len(q['expected'])<=MAX_STEPS and all(type(z)is bool for z in q['expected']),'E_INPUT','explicit finite boolean sequence')
   n=selected(q['anchor']);need(n not in seen,'E_INPUT','unique selected reference branch');seen.add(n)
  by[h]=r
 target=req['target']
 if target is not None and target!=AUTO_PATH:
  need(type(target)is dict and set(target)=={'anchor','condition'}and type(target['condition'])is bool,'E_INPUT','explicit one selected branch edge or automatic unobserved complete branch sequence');selected(target['anchor'])
 return within,by,card

def runtime(t,out,args,policy_case,gate_case,aa,life,outline,obs,limit):
 out.mkdir(mode=0o700);ap=obs.save(out/'args.json',args);entry=t['catalog']['root_def_id'];xs=[];trs=[]
 for kind,f,key,d in [('source',t['sp'],'--expect-source-sha',t['s']),('ir',t['ip'],'--expect-ir-sha',t['h'])]:
  x=obs.command(out,kind,[t['core'],'run'if kind=='source'else'run-ir',f,key,d,'--entry',entry,'--args-file',ap,'--revision',t['rev'],'--budget','15000000','--trace-limit',limit])
  if x is None:return {'status':'UNKNOWN','reason':'original actual '+kind+' refused; no observation'}
  expected={'ok':True,'status':'returned','reason':'value','mode':'interpreted','requested_mode':'interpreted','entry':entry,'revision':t['rev'],'revision_scope':'caller_runtime_label_not_store_authority','type_params':[],'exits':['value'],'ports':t['check']['ports'],'returns':t['check']['returns'],'effect_mask':0,'may_pause':False,'requires_atomic':False,'checked_ir_sha256':t['h'],'checked_ir_serializable':True,'independent_transport_verified':True,'identity_profile':'bind-canonical-json-v1','host_admission':obs.HOST}
  ids={'source_kind':'bundle_source','source_schema':'bind-bundle-v1','input_schema':'bind-bundle-v1','admission_profile':'source_checked_then_independently_verified_ir','input_raw_sha256':t['s'],'source_sha256':t['s'],'resolved_graph_sha256':t['resolved'],'checked_ir_raw_sha256':None}if kind=='source'else{'source_kind':'checked_ir_only','input_schema':1,'input_raw_sha256':t['h'],'checked_ir_raw_sha256':t['h'],'source_sha256':None,'source_schema':None,'resolved_graph_sha256':None}
  need(all(k in x and canon(x[k])==canon(v)for k,v in (expected|ids).items())and type(x['steps'])is int and 0<x['steps']<=MAX_STEPS and type(x['peak_frames'])is int and (kind=='source'or x.get('admission_profile')is None),'E_EVIDENCE','exact original actual runtime identity/resource')
  if policy_case is not None:
   need(canon(x['value'])==canon(policy_case['expected']) and x['steps']==gate_case['actual']['steps'] and x['peak_frames']==gate_case['actual']['peak_frames'],'E_EVIDENCE','original approved case actual result/ticks/frames differs')
   if kind=='source':need(canon({k:v for k,v in x.items()if k!='trace'})==canon(gate_case['actual']),'E_EVIDENCE','actual stored Gate source receipt differs')
  tr=x.get('trace')
  if type(tr)is not dict or type(tr.get('program'))is not dict:return {'status':'UNKNOWN','reason':'original actual trace unavailable'}
  keys=('identity_profile','source_kind','source_schema','source_sha256','resolved_graph_sha256','checked_ir_sha256','checked_ir_raw_sha256','revision','revision_scope','entry')
  need(tr['program']=={k:x[k]for k in keys if k in x},'E_PIN','exact original trace provenance')
  xs.append(x);trs.append(tr)
 diff={'admission_profile','checked_ir_raw_sha256','input_raw_sha256','input_schema','resolved_graph_sha256','source_kind','source_schema','source_sha256','trace'}
 need(canon({k:v for k,v in xs[0].items()if k not in diff})==canon({k:v for k,v in xs[1].items()if k not in diff})and canon({k:v for k,v in trs[0].items()if k!='program'})==canon({k:v for k,v in trs[1].items()if k!='program'}),'E_EVIDENCE','original actual source/checked IR execution or trace differs')
 inp={'fns':{f['id']:f for f in t['ir']['functions']}}
 a=life.lifecycle(inp,xs[0],limit,t['rev'],t['h'],entry);b=life.lifecycle(inp,xs[1],limit,t['rev'],t['h'],entry)
 if a is None or b is None:return {'status':'UNKNOWN','reason':'original complete actual lifecycle absent','actual_source_ir_agreement':True}
 need(a==b,'E_EVIDENCE','actual lifecycle diverges')
 roots=[z for z in a[0].values()if z['parent_context'] is None]
 if len(roots)!=1 or roots[0].get('inputs_complete') is not True or set(roots[0]['inputs'])!=set(args):return {'status':'UNKNOWN','reason':'exact complete root input projection absent'}
 vals={k:outline.decoded_outline(roots[0]['inputs'][k])for k in args}
 if any(z is outline.MISSING for z in vals.values()):return {'status':'UNKNOWN','reason':'input projection missing'}
 need(canon(vals)==canon(args),'E_EVIDENCE','actual root arguments differ')
 index={branch_key(q,v):q for q in aa.values()for v in (False,True)}
 rows=[]
 for e in trs[0]['events']:
  if e['kind']!='branch':continue
  k=(e['definition'],e['pc'],e['path'],e['condition']);need(k in index,'E_EVIDENCE','actual branch not selected exact checked stable statement')
  q=index[k];rows.append({'anchor':q,'condition':e['condition'],'seq':e['seq'],'context':e['context'],'successor_pc':e['successor_pc']})
 return {'status':'VERIFIED_COMPLETE','args':args,'actual_value':xs[0]['value'],'actual_steps':xs[0]['steps'],'actual_source_ir_agreement':True,'complete_validated_lifecycle':True,'branches':rows,
         'actual_trace_sha256':sha({k:v for k,v in trs[0].items()if k!='program'}),'original_gate_case_result_verified':policy_case is not None}

def reference(result,r):
 if r is None:return {'status':'UNKNOWN_MISSING_INDEPENDENT_REFERENCE','scope':'no expectation inferred'}
 if result['status']!='VERIFIED_COMPLETE':return {'status':'UNKNOWN_INCOMPLETE_ACTUAL','scope':'independent target unverified'}
 rows=[]
 for q in r['branches']:
  v=[x['condition']for x in result['branches']if x['anchor']==q['anchor']]
  rows.append({'anchor':q['anchor'],'expected':q['expected'],'actual':v,'status':'MATCH'if v==q['expected']else'CONFLICT'})
 v=r['expected_value'];st='NOT_SUPPLIED' if v is None else'MATCH'if type(v)==type(result['actual_value'])and v==result['actual_value']else'CONFLICT'
 return {'status':'CONFLICT'if st=='CONFLICT'or any(x['status']=='CONFLICT'for x in rows)else'MATCH','selected_branch_sequences':rows,
         'independent_expected_value_status':st,'authority':'explicit supplied independent reference not new approval'}

def sequence(path0):
 return tuple(tuple(x)for x in path0)
def branch_sequences(path0):
 by={}
 for f,pc,p,b in path0:by.setdefault((f,pc,p),[]).append(b)
 return by
def novelty(path0,original):
 # Compare sequences only at static sites shared by both actual paths;
 # absent sites are not counted as known different decisions.
 a=branch_sequences(path0);return min(sum(a[k]!=b[k]for k in set(a)&set(b))for b in map(branch_sequences,original))
def model_unobserved_path(t,req,aa,original,complete_baseline,branch,within,limit):
 plan={'status':'UNKNOWN','reason':None,'mode':AUTO_PATH['mode'],'queries':[],'model_path_classes':[],
       'scope':'complete normal-return branch-outcome sequences of existing bounded pure acyclic checked IR; no business or all-input proof'}
 if limit==0:return {**plan,'status':'NOT_RUN','reason':'no explicit search'},None
 if not complete_baseline or not original:return {**plan,'reason':'complete original actual branch sequences required'},None
 try:decl,names,prefixes,paths,unknown,work,proofs,cutoffs,pruned,queries=branch.predict(t['ir'],req['domain'],4000,250,0)
 except (ValueError,KeyError,TypeError,OSError)as e:return {**plan,'reason':str(e)},None
 plan.update(model_work=work,unknown_reasons=unknown,model_enumeration_complete=not bool(unknown or cutoffs))
 allowed={branch_key(z,b)for z in aa.values()for b in (False,True)};groups={}
 for guards,p,y,dispatch in paths:
  k=sequence(p);need(all(v in allowed for v in k),'E_EVIDENCE','model path includes non-current checked stable branch')
  groups.setdefault(k,[]).append(guards)
 if len(groups)>MAX_PATH_CLASSES:return {**plan,'reason':'bounded model branch-sequence class limit','model_class_count':len(groups)},None
 if not set(original)<=set(groups):return {**plan,'reason':'model does not reproduce all complete original actual branch sequences','model_class_count':len(groups)},None
 try:solver=branch.Solver(decl,250)
 except (ValueError,OSError)as e:return {**plan,'reason':str(e)},None
 log=plan['queries'];rows=plan['model_path_classes'];proposed=[]
 for k,formulas in sorted(groups.items(),key=lambda z:canon(z[0])):
  row={'branch_sequence':[list(v)for v in k],'formula_count':len(formulas),'query_indexes':[]}
  if k in original:
   row['status']='ORIGINAL_APPROVED_CASE_OBSERVED';rows.append(row);continue
  model=None;incomplete=False;unsat=0
  for i,g in enumerate(formulas):
   if len(log)>=MAX_QUERY:incomplete=True;row['reason']='solver query budget';break
   try:q=solver.run(g,True)
   except (ValueError,OSError)as e:incomplete=True;row['reason']=str(e);break
   if len(canon([*log,q]))>2*MB:incomplete=True;row['reason']='bounded solver evidence byte limit';break
   row['query_indexes'].append(len(log));log.append(q)
   if q['status']=='unsat':unsat+=1;continue
   if q['status']!='sat'or 'model'not in q:incomplete=True;continue
   candidate={names[v]:x for v,x in q['model'].items()};need(within(candidate),'E_EVIDENCE','model outside explicit typed domain')
   model=candidate;break
  if model is not None:
   score=novelty(k,original);row.update(status='PREDICTED_REACHABLE_NOT_EXECUTED',distinguishing_shared_branch_sequences=score)
   proposed.append((score,k,model,row))
  elif not incomplete and unsat==len(formulas) and plan['model_enumeration_complete']:
   row.update(status='MODEL_UNSAT_ENUMERATED_NORMAL_RETURN_FORMULAS',reason='all formulas for this enumerated complete branch sequence UNSAT in supplied domain; not a statement-prefix or global reachability proof')
  else:row.update(status='UNKNOWN',reason=row.get('reason')or'formula or model enumeration incomplete')
  rows.append(row)
 plan['model_class_count']=len(groups)
 if not proposed:return {**plan,'reason':'no complete unseen model witness found; unobserved is not unreachable'},None
 score,k,candidate,row=sorted(proposed,key=lambda z:(-z[0],canon(z[1])))[0]
 row['selected_for_actual_observation']=True
 plan.update(status='PREDICTED_NEW_COMPLETE_BRANCH_PATH',reason=None,args=candidate,predicted_branch_path=[list(v)for v in k],distinguishing_shared_branch_sequences=score)
 return plan,candidate
def model_candidate(t,req,aa,observed,branch,within,limit,*,observed_paths=(),complete_baseline=False):
 if req['target']==AUTO_PATH:return model_unobserved_path(t,req,aa,observed_paths,complete_baseline,branch,within,limit)
 if limit==0:return {'status':'NOT_RUN','reason':'no explicit search','queries':[]},None
 target=req['target'];need(target is not None,'E_INPUT','explicit missing target edge required for one search')
 k=branch_key(target['anchor'],target['condition'])
 if k in observed:return {'status':'NOT_RUN_TARGET_ALREADY_OBSERVED','queries':[]},None
 try:decl,names,prefixes,paths,unknown,work,proofs,cutoffs,pruned,queries=branch.predict(t['ir'],req['domain'],4000,250,0)
 except (ValueError,KeyError,TypeError,OSError)as e:return {'status':'UNKNOWN','reason':str(e),'queries':[]},None
 log=[]
 plan={'status':'UNKNOWN','reason':'no complete model witness found; unobserved not unreachable','target':target,'model_work':work,'unknown_reasons':unknown,'queries':log}
 try:solver=branch.Solver(decl,250)
 except (ValueError,OSError)as e:plan['reason']=str(e);return plan,None
 for guards,p,y,dispatch in paths:
  if k not in p:continue
  if len(log)>=MAX_QUERY:plan['reason']='solver query budget';break
  try:q=solver.run(guards,True)
  except (ValueError,OSError)as e:plan['reason']=str(e);break
  if len(canon([*log,q]))>2*MB:plan['reason']='bounded solver evidence byte limit';break
  log.append(q)
  if q['status']!='sat' or 'model'not in q:continue
  candidate={names[v]:x for v,x in q['model'].items()}
  need(within(candidate),'E_EVIDENCE','model outside explicit typed domain')
  plan.update(status='PREDICTED_WITNESS',reason=None,args=candidate,predicted_branch_path=[list(x)for x in p]);return plan,candidate
 return plan,None

def invoke(a,result,*,Workspace,exact_config,helper_sha):
 try:return _invoke(a,result,Workspace,exact_config,helper_sha)
 except Exception as e:
  code=getattr(e,'code',None)
  if code in ('E_SCOPE','E_RESOURCE','E_TIMEOUT','E_TARGET_UNSUPPORTED'):
   return {'ok':False,'code':code,'status':'UNKNOWN_UNSUPPORTED_OR_BOUNDED_SCOPE','error':str(e),'approval_granted':False,'database_write':False},1
  raise

def _invoke(a,result,Workspace,exact_config,helper_sha):
 need(Workspace is not None and exact_config is not None,'E_SCOPE','actual original Workspace callbacks required')
 need(type(a.searches)is int and 0<=a.searches<=1 and type(a.trace_limit)is int and 1<=a.trace_limit<=640,'E_INPUT','explicit 0 or 1 search and 1..640 trace bound')
 need(a.request_file is not None or a.searches==0,'E_INPUT','no search in static branch catalog')
 root=path(result['root']);cli=path(result['current_cli']);here=cli.parent;cwd=path(Path.cwd());out=path(a.output)
 need(not cwd.is_relative_to(root)and not out.is_relative_to(root)and not os.path.lexists(out),'E_OUTPUT','new external evidence directory only')
 parent_id=dirid(out.parent);rows={};limits={}
 def add(p,lim,expected=None,mode=None):
  p=path(p);z=capture(p,lim)
  need(p not in rows and all(z[1][:2]!=r[1][:2]for r in rows.values()),'E_INPUT','distinct captured branch inputs')
  if expected is not None:need(raw(z[0])==expected,'E_ENGINE','exact branch component differs: '+p.name)
  if mode is not None:need(stat.S_IMODE(z[1][2])==mode,'E_ENGINE','exact branch component mode differs')
  rows[p]=z;limits[p]=lim;return p
 helper=add(here/'ordinary_project_branch.py',MB,helper_sha,0o644);need(Path(__file__).absolute()==helper,'E_ENGINE','exact active branch facade')
 add(cli,MB,result['entry_sha256'],0o755);quick=add(here/'project_quickstart.py',MB,mode=0o644)
 mf=add(here/'PACK-MANIFEST.json',64*MB,mode=0o644)
 for n,h in PINS.items():add(here/n,MB,h,0o644)
 def load(n):
  f=here/(n+'.py');m=importlib.import_module(n)
  need(Path(m.__file__).absolute()==f and capture(f,MB)==rows[f],'E_ENGINE','exact active branch component')
  return m
 review=load('project_policy_transition_review');m=review.parse(rows[mf][0]);need(m['entry']==str(cli.relative_to(root)),'E_PIN','exact current formal manifest')
 def member(p):
  r=m['files'].get(str(p.relative_to(root)),{});z=rows[p]
  need(r.get('sha256')==raw(z[0]) and r.get('bytes')==len(z[0]) and r.get('mode')==oct(stat.S_IMODE(z[1][2])),'E_ENGINE','exact formal selected branch input differs: '+p.name)
 for q in [helper,cli,quick,*(here/n for n in PINS)]:member(q)
 cf=add(cwd/'workspace.json',MB);pf=add(a.pin,64*1024)
 need(not cf.is_relative_to(root)and not pf.is_relative_to(root),'E_INPUT','original external graph and Pin')
 d=review.parse(rows[cf][0]);p=review.parse(rows[pf][0])
 need(type(d)is dict and set(d)==CONFIG and d['schema']=='bind-public-workspace-v1'and d['kind']=='flat'and d['edit_profile']==PROFILE and d['core_sha256']==CORE,'E_SCOPE','exact ordinary default GraphMove only')
 def config_path(k):
  need(type(d[k])is str and bool(d[k]),'E_INPUT','exact configuration reference');return path(cf.parent/d[k])
 pp=add(config_path('policy'),4*MB);core=add(config_path('core'),64*MB,CORE,0o755)
 need(core==root/'bind-v37-flow-fix/bind-core-flow-fix','E_SCOPE','exact installed standard core only');member(core)
 rq=add(a.request_file,128*1024)if a.request_file is not None else None
 req=review.parse(rows[rq][0])if rq else None
 db=config_path('database');need(not db.is_relative_to(root)and not pp.is_relative_to(root)and (rq is None or not rq.is_relative_to(root))and not out.is_relative_to(db.parent),'E_SCOPE','evidence external to original authority directory and installed kit')
 initial=capture(db,64*MB);need(initial[1][:2]not in {z[1][:2]for z in rows.values()},'E_INPUT','original DB aliases captured input')
 c=exact_config(cf)
 need(set(c)==CONFIG and c['database']==db and c['policy']==pp and c['core']==core and all(c[k]==d[k]for k in CONFIG-{'database','policy','core'}),'E_PIN','exact original workspace config differs')
 policy=review.parse(rows[pp][0]);need(sha(policy)==c['approved_spec_sha256'],'E_PIN','exact original independent policy')
 guard=load('standard_ordinary_goal_diagnose');flow=load('standard_ordinary_flow_query');obs=load('standard_direct_context_observer');branch=load('branch_witness')
 ctx,life,outline=obs.components()
 for z in (ctx,life,outline):need(Path(z.__file__).absolute()==here/(z.__name__+'.py')and capture(z.__file__,MB)==rows[Path(z.__file__).absolute()],'E_ENGINE','exact existing context component')
 guard.pin_shape(p);need(p['store_id']==c['store_id'],'E_PIN','explicit exact StoreID')
 protected={z[1][:2]for z in rows.values()}|{initial[1][:2]}
 def unchanged():
  need(exact_config(cf)==c and all(capture(q,limits[q])==z for q,z in rows.items())and capture(db,64*MB)==initial,'E_STALE','captured branch authority changed');flow.sidecar_state(db,protected)
 unchanged();ws=Workspace(c,write=False,local_query_current=True)
 try:
  unchanged();conn=ws.impl.db;need(ws.impl.readonly is True and conn.execute('PRAGMA query_only').fetchone()==(1,),'E_SCOPE','actual original readonly database')
  s,version=flow.read_current(ws,p,c['approved_spec_sha256']);need(canon(ws.flat_pin(s))==canon(p)and canon(ws.impl.policy.doc)==canon(policy),'E_PIN','exact current accepted graph/policy')
  out_id=None
  def watch():
   if out_id is not None:need(dirid(out.parent)==parent_id and dirid(out)==out_id,'E_STALE','external evidence directory changed')
   unchanged();need(conn.execute('PRAGMA data_version').fetchone()==version,'E_STALE','original current DB changed');ws.impl.engine.verify_pins()
  watch();need(dirid(out.parent)==parent_id and not os.path.lexists(out),'E_OUTPUT','external new evidence path changed')
  out.mkdir(mode=0o700);out_id=dirid(out)
  t=obs.detached_catalog(ws,s['source'],s['gate'],p['revision'],s['relation_report']['identity_registry'],out/'checked',ctx)
  report=observe_catalog(t,s,p,policy,req,raw(rows[rq][0])if rq else None,a,out,watch,branch,life,outline,obs,{'fixed_core_sha256':CORE})
  watch();after,v2=flow.read_current(ws,p,c['approved_spec_sha256']);need(canon(after)==canon(s)and v2==version,'E_STALE','actual exact current graph changed');watch()
 finally:ws.close()
 unchanged();need(capture(db,64*MB)==initial and dirid(out.parent)==parent_id and dirid(out)==out_id,'E_STALE','original DB or external evidence identity changed')
 try:obs.save(out/'branch-report.json',report)
 except OSError as e:raise Error('E_OUTPUT','private branch evidence publication unconfirmed; original authority read-only; inspect retained evidence, no result accepted')from e
 return report,0

def observe_catalog(t,s,p,policy,req,request_raw_sha,a,out,watch,branch,life,outline,obs,core_scope):
 watch();aa,bound=anchors(s,t)
 catalog={'program':p,'checked_ir_sha256':t['h'],'branches':sorted(aa.values(),key=lambda x:(x['definition_id'],x['checked_pc'])),'scope':'exact static stable once statements and checked PC only'}
 obs.save(out/'branch-catalog.json',catalog)
 report={'ok':True,'schema':'bind.ordinary-project-branch-v1','program':p,'base_program':p,'head_program':p,
         'selected_program':p,'program_scope':'selected_current_at_verified_observation','checked_ir_sha256':t['h'],**core_scope,'catalog':catalog,'approval_granted':False,'database_write':False,'publication':'NOT_PUBLISHED',
         'independent_reference_authority':'explicit supplied independent reference not approved target; absent UNKNOWN',
         'scope':'bounded pure acyclic scalar multi-function branch outcomes, not complete paths or all-input business proof'}
 if req is None:
  report.update(status='STATIC_CATALOG_ONLY',execution_performed=False,prediction={'status':'NOT_RUN'},observed={'status':'NOT_RUN'})
 else:
  cases=policy['cases'];gate=s['gate']['cases'];need(type(cases)is list and 1<=len(cases)<=MAX_CASES and len(gate)==len(cases) and all(x['entry']==t['catalog']['root_def_id']for x in cases),'E_SCOPE','bounded complete original single-root approved case catalog')
  for x,y in zip(cases,gate):
   need(x['id']==y['id']and y['args_sha256']==sha(x['args'])and y['actual_sha256']==y['expected_sha256']==sha(x['expected']),'E_PIN','exact original Gate case identity')
  within,refs,card=normal(req,t,aa,cases);need(a.searches==0 or req['target']is not None,'E_INPUT','explicit target for one search')
  seen=set();seen_paths=set();actual=[]
  for i,(x,y)in enumerate(zip(cases,gate)):
   watch();r=runtime(t,out/('approved-'+str(i)),x['args'],x,y,aa,life,outline,obs,a.trace_limit);watch()
   if r['status']=='VERIFIED_COMPLETE':
    path0=tuple(branch_key(q['anchor'],q['condition'])for q in r['branches']);seen.update(path0);seen_paths.add(path0)
   r.update(case_id=x['id'],independent_reference=reference(r,refs.get(sha(x['args']))));actual.append(r)
  obs.save(out/'approved-observations.json',actual)
  pred,candidate=model_candidate(t,req,aa,seen,branch,within,a.searches,observed_paths=seen_paths,complete_baseline=all(z['status']=='VERIFIED_COMPLETE'for z in actual))
  # Freeze the actual original observations, model and exact selected
  # request before executing the explicitly authorized new candidate.
  frozen={'program':p,'request_raw_sha256':request_raw_sha,'checked_ir_sha256':t['h'],'prediction':pred,'original_observations_sha256':sha(actual)}
  fp=obs.save(out/'prediction-before-candidate.json',frozen);frozen_raw=capture(fp,8*MB);new=None;gained=set()
  if candidate is not None:
   watch();need(capture(fp,8*MB)==frozen_raw,'E_STALE','frozen branch prediction differs')
   z=runtime(t,out/'candidate',candidate,None,None,aa,life,outline,obs,a.trace_limit);watch()
   if z['status']=='VERIFIED_COMPLETE':
    path0=[list(branch_key(q['anchor'],q['condition']))for q in z['branches']]
    if path0==pred['predicted_branch_path']:
     gained={tuple(k)for k in path0}-seen
     if req['target']==AUTO_PATH:need(sequence(path0)not in seen_paths,'E_EVIDENCE','actual model witness lacks new complete branch sequence')
     else:need(branch_key(req['target']['anchor'],req['target']['condition'])in gained,'E_EVIDENCE','actual model witness lacks selected edge')
     new={**z,'model_actual_path_match':True,'expected':None,'approval':'REQUIRED_NOT_APPROVED','independent_reference':reference(z,refs.get(sha(candidate)))}
    else:new={'status':'UNKNOWN','reason':'actual complete path differs from frozen prediction','actual':z,'expected':None,'approval':'REQUIRED_NOT_APPROVED'}
   else:new={**z,'expected':None,'approval':'REQUIRED_NOT_APPROVED'}
  need(capture(fp,8*MB)==frozen_raw,'E_STALE','frozen branch prediction changed')
  all_edges={branch_key(x,b)for x in aa.values()for b in (False,True)}
  status=[{'anchor':x,'condition':b,'status':'ORIGINAL_APPROVED_CASE_OBSERVED'if branch_key(x,b)in seen else 'NEW_INPUT_OBSERVED_NOT_APPROVED'if branch_key(x,b)in gained else'UNKNOWN'}for x in catalog['branches']for b in (False,True)]
  report.update(status='FINITE_ACTUAL_OBSERVATION'if any(x['status']=='VERIFIED_COMPLETE'for x in actual)else'UNKNOWN',
               execution_performed=True,actual_cases=actual,prediction={**pred,'plan_raw_sha256':raw(frozen_raw[0]),'search_limit':a.searches,'domain_cardinality_decimal':str(card),'unobserved_not_unreachable':True},
               observed={'original':len(seen),'new_unapproved':len(gained),'unknown':len(all_edges-seen-gained),'total':len(all_edges),'outcomes':status},
               new_witness=new,source_approved_policy_sha256=sha(policy))
  if req['target']==AUTO_PATH:
   report['branch_sequence_coverage']={'original_complete_sequences':len(seen_paths),'new_unapproved_complete_sequences':int(new is not None and new.get('model_actual_path_match')is True),
     'model_classes':pred.get('model_class_count'),'model_inventory_is_not_actual_coverage':True,'other_inputs_and_paths':'UNKNOWN','all_inputs_proved':False}
 return report
