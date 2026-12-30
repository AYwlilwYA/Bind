"""Bounded target-directed symbolic execution of actual checked schema5 IR.

Explicit fixed-shape records/lists/maps with symbolic i64 leaves. No blind
enumeration of integer ranges. Exact projected visitation constraints are
from request, not invented business approvals. SAT is only a candidate;
concrete static replay then independently checked actual bundle/IR execution
must agree on full dispatch, mixed control payload, result and steps.
"""
from pathlib import Path
from dataclasses import dataclass
import copy,json,math
from experiments.object_view import Error,need,sha,canon
import typed_case_witness as model
import typed_control_witness as cw
import typed_match_evidence as ev
import typed_pattern_workbench as tw
import branch_witness as smt
SMT='0161d9b83e5cbbc4de04e126e2a56ac4234d3827c715944e65f6b971e21ab4dd'
CW='13ead50a33a2c0d8e170f4381e0491d3bc0f6d5ede613853efe13a3c3c2817f0'
raw=tw.raw;read=tw.read;save=tw.save;command=tw.command
LO=-(1<<63);HI=(1<<63)-1
@dataclass(frozen=True)
class Sym:
 sort:str
 expr:str
def fail(msg):raise model.Unknown(msg)
def require(ok,msg):
 if not ok:fail(msg)
def symbolic(v):
 if isinstance(v,Sym):return True
 if isinstance(v,model.MapValue):return symbolic(v.entries)
 if isinstance(v,model.SumValue):return symbolic(v.payload)
 if isinstance(v,dict):return any(symbolic(x)for x in v.values())
 if isinstance(v,list):return any(symbolic(x)for x in v)
 return False
def sexpr(v,sort):
 if isinstance(v,Sym):require(v.sort==sort,'wrong symbolic scalar sort');return v.expr
 require(type(v)is (int if sort=='Int'else bool),'wrong concrete scalar sort')
 return smt.integer(v)if sort=='Int'else str(v).lower()
def value(v,t,external=False):
 if isinstance(v,Sym):
  require((t=='i64'and v.sort=='Int')or(t=='bool'and v.sort=='Bool'),'symbolic leaf type mismatch');return v
 if isinstance(t,str):return model.typed_value(v,t,external)
 require(type(t)is dict and len(t)==1,'unsupported checked type')
 if 'record'in t:
  require(type(v)is dict and set(v)==set(t['record']),'checked record shape differs');return {k:value(v[k],s,external)for k,s in t['record'].items()}
 if 'list'in t:
  require(type(v)is list and len(v)<=256,'bounded list shape');return [value(x,t['list'],external)for x in v]
 if 'map'in t:
  if isinstance(v,model.MapValue):require(v.type==t,'invariant map type differs');v=v.entries
  else:require(external,'map lacks checked witness')
  require(type(v)is dict and len(v)<=128 and all(type(k)is str for k in v),'bounded textual map keys')
  return model.MapValue(t,{k:value(x,t['map'],external)for k,x in v.items()})
 if 'sum'in t:
  require(isinstance(v,model.SumValue)and v.type==t and v.case in t['sum'],'exact typed exit witness required');return model.SumValue(t,v.case,value(v.payload,t['sum'][v.case]))
 fail('unsupported checked value type')
def field(v,p):
 for k in p:
  if isinstance(v,model.MapValue):v=v.entries
  require(type(k)is int and type(v)is list and 0<=k<len(v) or type(k)is str and type(v)is dict and k in v,'explicit path unavailable');v=v[k]
 return v
def put_leaf(x,path,v):
 parent=field(x,path[:-1]);parent[path[-1]]=v
def domain(req):
 require(type(req['baseline'])is dict and type(req['axes'])is list and 1<=len(req['axes'])<=16,'explicit fixed shape and 1..16 bounded i64 leaves')
 x=copy.deepcopy(req['baseline']);names={};decl=[];guards=[];card=1;paths=[]
 for n,a in enumerate(req['axes']):
  require(type(a)is dict and set(a)=={'path','min','max'}and type(a['path'])is list and 1<=len(a['path'])<=16,'explicit i64 range path')
  p=a['path'];lo=a['min'];hi=a['max'];v=field(x,p)
  require(not any(p[:len(q)]==q or q[:len(p)]==p for q in paths),'duplicate/overlapping range path')
  require(type(v)is type(lo)is type(hi)is int and LO<=lo<=v<=hi<=HI,'baseline not within exact i64 range')
  paths.append(p);k='p'+str(n);names[k]=a;decl.append((k,'Int'));guards.append(smt.expr('and',smt.expr('<=',smt.integer(lo),k),smt.expr('<=',k,smt.integer(hi))));put_leaf(x,p,Sym('Int',k));card*=hi-lo+1
 return x,names,decl,guards,card
def concrete_args(base,names,bindings):
 require(set(bindings)==set(names),'SMT candidate input keys differ');x=copy.deepcopy(base)
 for k,a in names.items():
  v=bindings[k];require(type(v)is int and a['min']<=v<=a['max'],'SMT candidate outside explicit domain');put_leaf(x,a['path'],v)
 return x
def truncdiv(a,b):
 require(b and not(a==LO and b==-1),'checked division trap');return (abs(a)//abs(b))*(-1 if (a<0)!=(b<0)else 1)
def register(subs):
 p=subs.add_parser('typed-symbolic-witness',help='bounded target-directed checked typed IR range search, actual source/bundle and IR witness')
 for k in ('source','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--max-states',type=int,default=10000);p.add_argument('--max-solver-queries',type=int,default=128);p.add_argument('--solver-ms',type=int,default=500);p.add_argument('--loop-backedges',type=int,default=8);p.add_argument('--trace-limit',type=int,default=4096)
def search(ir,args,guards,solver,req,sites,max_states,max_queries,backedges):
 fn={f['index']:f for f in ir['functions']};entry=fn[ir['entry']];selected={cw.key(t)for t in req['target']}
 require(ir['schema']==5 and not ir['imports']and not ir['constraints']and not ir['atomic_regions'],'unsupported checked typed scope')
 require(set(args)=={p['id']for p in entry['ports']},'exact root args required')
 require(all(not f['effect_mask']and not f['type_params']and not f['may_pause']and not f['requires_atomic']and ev.type_ok(f['returns'])and all(ev.type_ok(p['type'])for p in f['ports'])and (ev.typed(f)or f['exits']==['value'])for f in fn.values()),'unsupported typed activation')
 def frame(f,vals,external=False):
  require(set(vals)=={p['id']for p in f['ports']},'exact port coverage');return {'fn':f['index'],'pc':0,'loc':{p['slot']:value(vals[p['id']],p['type'],external)for p in f['ports']},'stack':[],'back':{}}
 states=[{'frames':[frame(entry,args,True)],'guards':guards[:],'dispatch':[],'branches':[],'matches':[],'next':0}];query_log=[];unknown=[];work=0;pruned=0;ids=0;last_status='unknown'
 def fresh(st,sort,e):
  nonlocal ids
  require(len(e)<=120000,'symbolic expression budget');ids+=1;k=('si'if sort=='Int'else'sb')+str(ids);st['guards'].append(smt.expr('=',k,e));return Sym(sort,k)
 def feas(st,want_model=False):
  nonlocal pruned,last_status
  if solver is None:return {'status':'sat','model':{}}
  if len(query_log)>=max_queries:unknown.append('solver query budget');return {'status':'unknown'}
  r=solver.run(st['guards'],want_model);query_log.append(r);last_status=r['status']
  if r['status']=='unknown':unknown.append('solver returned unknown')
  if r['status']=='unsat':pruned+=1
  return r
 def pop(fr,n):
  require(type(n)is int and 0<=n<=len(fr['stack']),'checked operand stack differs')
  if not n:return []
  a=fr['stack'][-n:];del fr['stack'][-n:];return a
 def expected(st,k,kind):
  if k not in selected:return None
  if st['next']>=len(req['target']):return 'REJECT'
  t=req['target'][st['next']]
  if cw.key(t)!=k or t['kind']!=kind:return 'REJECT'
  return t
 def visit(st,k,kind,v):
  nonlocal pruned
  t=expected(st,k,kind)
  if t=='REJECT'or(t is not None and t['value']!=v):pruned+=1;return False
  if t is not None:st['next']+=1
  return True
 def prim(st,n,x):
  if not symbolic(x):
   if n=='div':return truncdiv(*x)
   return model.primitive(n,x)
  if n in ('add','sub','mul','div'):
   require(len(x)==2,'numeric arity');a,b=(sexpr(z,'Int')for z in x)
   if n=='div':
    st['guards']+=[smt.expr('not',smt.expr('=',b,'0')),smt.expr('not',smt.expr('and',smt.expr('=',a,smt.integer(LO)),smt.expr('=',b,smt.integer(-1))))]
    aa=smt.expr('ite',smt.expr('<',a,'0'),smt.expr('-',a),a);bb=smt.expr('ite',smt.expr('<',b,'0'),smt.expr('-',b),b);q=smt.expr('div',aa,bb);e=smt.expr('ite',smt.expr('=',smt.expr('<',a,'0'),smt.expr('<',b,'0')),q,smt.expr('-',q))
   else:e=smt.expr({'add':'+','sub':'-','mul':'*'}[n],a,b)
   v=fresh(st,'Int',e);st['guards'].append(smt.bounded(v.expr));return v
  if n in ('lt','le','gt','ge'):return fresh(st,'Bool',smt.expr({'lt':'<','le':'<=','gt':'>','ge':'>='}[n],*(sexpr(z,'Int')for z in x)))
  if n in ('eq','ne'):
   require(len(x)==2 and all(isinstance(v,Sym)or type(v)in (int,bool)for v in x),'symbolic composite equality unsupported')
   sort=x[0].sort if isinstance(x[0],Sym)else 'Int'if type(x[0])is int else'Bool';e=smt.expr('=',*(sexpr(v,sort)for v in x));return fresh(st,'Bool',e if n=='eq'else smt.expr('not',e))
  if n in ('not','and','or'):return fresh(st,'Bool',smt.expr(n,*(sexpr(v,'Bool')for v in x)))
  if n=='select':
   require(len(x)==3,'select arity')
   if type(x[0])is bool:return x[1]if x[0]else x[2]
   require(all(isinstance(y,Sym)or type(y)in (int,bool)for y in x[1:]),'symbolic composite select unsupported')
   sort=x[1].sort if isinstance(x[1],Sym)else 'Int'if type(x[1])is int else'Bool'
   return fresh(st,sort,smt.expr('ite',sexpr(x[0],'Bool'),sexpr(x[1],sort),sexpr(x[2],sort)))
  if n=='len':
   a=x[0];require(isinstance(a,model.MapValue)or type(a)in (list,dict,str),'unsupported len');return len(a.entries if isinstance(a,model.MapValue)else a)
  if n in ('has','get'):
   a,k=x
   if isinstance(a,model.MapValue):a=a.entries
   if type(a)is dict:
    require(type(k)is str,'symbolic key unsupported')
    if n=='has':return k in a
    require(k in a,'missing key');return a[k]
   require(type(a)is list and n=='get' and type(k)is int and 0<=k<len(a),'symbolic/dynamic index unsupported');return a[k]
  if n=='append':
   require(type(x[0])is list and len(x[0])<256,'bounded list append');return [*x[0],x[1]]
  if n=='put':
   a,k,v=x;require(isinstance(a,model.MapValue)and type(k)is str and len(a.entries)<=128,'bounded concrete map key');return model.MapValue(a.type,{**a.entries,k:value(v,a.type['map'])})
  fail('unsupported symbolic primitive '+n)
 def filter_result(st,v):
  for q in req['result_constraints']:
   a=field(v,q['path']);b=q['value'];op=q['op'];require(type(b)is int and LO<=b<=HI,'exact i64 result constraint')
   if isinstance(a,Sym):
    require(a.sort=='Int','result constraint type');st['guards'].append(smt.expr({'eq':'=','le':'<=','ge':'>=','lt':'<','gt':'>'}[op],a.expr,smt.integer(b)))
   else:
    require(type(a)is int,'result constraint type')
    if not {'eq':a==b,'le':a<=b,'ge':a>=b,'lt':a<b,'gt':a>b}[op]:return False
  return True
 while states and work<max_states:
  st=states.pop();work+=1
  try:
   fr=st['frames'][-1];f=fn[fr['fn']];pc=fr['pc'];require(0<=pc<len(f['code']),'checked PC differs');i=f['code'][pc];op=i['op'];require(i['pc']==pc,'checked opcode index differs');fr['pc']=pc+1
   st['dispatch'].append([f['id'],pc,i['path'],len(fr['stack'])]);stack=fr['stack'];loc=fr['loc'];k=(f['id'],pc,i['path'])
   if op=='const':stack.append(i['literal'])
   elif op=='load':stack.append(loc[i['a']])
   elif op=='bind':loc[i['a']]=pop(fr,1)[0]
   elif op=='unbind':loc.pop(i['a'],None)
   elif op=='list':stack.append(pop(fr,i['a']))
   elif op=='record':stack.append(dict(zip(i['literal'],pop(fr,i['a']))))
   elif op=='dup':require(bool(stack),'empty duplicate');stack.append(stack[-1])
   elif op=='pop':pop(fr,1)
   elif op=='prim':require('literal'not in i,'unsupported attempt');stack.append(prim(st,i['primitive'],pop(fr,i['b'])))
   elif op=='jump':
    if i['a']<=pc:
     n=fr['back'].get(pc,0);require(n<backedges,'bounded loop backedge cutoff');fr['back'][pc]=n+1
    fr['pc']=i['a']
   elif op=='jump_false':
    c=pop(fr,1)[0];t=expected(st,k,'branch')
    if t=='REJECT':pruned+=1;continue
    choices=[c]if type(c)is bool else ([t['value']]if t is not None else [False,True])
    if isinstance(c,Sym):require(c.sort=='Bool','branch Bool required')
    else:require(type(c)is bool,'branch Bool required')
    for b in choices:
     nxt=copy.deepcopy(st)if len(choices)>1 else st
     if not visit(nxt,k,'branch',b):continue
     if isinstance(c,Sym):
      nxt['guards'].append(c.expr if b else smt.expr('not',c.expr));r=feas(nxt)
      if r['status']!='sat':continue
     successor=pc+1 if b else i['a'];nxt['frames'][-1]['pc']=successor;nxt['branches'].append([f['id'],pc,i['path'],b,successor]);states.append(nxt)
    continue
   elif op=='call':
    g=fn[i['a']];edges=i['edges'];require(len(st['frames'])<64 and g['index']not in [r['fn']for r in st['frames']]and len(edges)==i['b']==len(g['ports'])and sorted(edges)==list(range(len(edges))),'unsupported recursive/dynamic call')
    vals=pop(fr,i['b']);st['frames'].append(frame(g,{g['ports'][z]['id']:v for z,v in zip(edges,vals)}))
   elif op=='variant':
    t=i['type'];c=i['case'];require(type(t)is dict and set(t)=={'sum'} and c in t['sum'],'checked variant witness differs')
    stack.append(model.SumValue(t,c,value(pop(fr,1)[0],t['sum'][c])))
   elif op=='match':
    v=pop(fr,1)[0];require(isinstance(v,model.SumValue)and v.type==i['type'],'typed match witness differs');arm=next((a for a in i['arms']if a['case']==v.case),None);require(arm is not None,'missing typed case')
    if not visit(st,k,'match',v.case):continue
    if arm['bind_slot']>=0:loc[arm['bind_slot']]=v.payload
    fr['pc']=arm['target_pc'];st['matches'].append({'definition':f['id'],'pc':pc,'path':i['path'],'case':v.case,'payload':v.payload,'bind_slot':arm['bind_slot'],'successor_pc':fr['pc']})
   elif op=='end':
    v=pop(fr,1)[0];require(not stack and 0<=i['a']<len(f['exits']),'typed End stack')
    if ev.typed(f):
     c=f['exits'][i['a']];v=model.SumValue(f['returns'],c,value(v,f['returns']['sum'][c]))
    else:v=value(v,f['returns'])
    st['frames'].pop()
    if not st['frames']:
     if st['next']!=len(req['target'])or not filter_result(st,v):pruned+=1;continue
     r=feas(st,True)
     if r['status']=='sat':
      prediction=None
      if solver is None:prediction={'status':'predicted_normal','value':model.inspect(v),'steps':len(st['dispatch']),'dispatch_path':st['dispatch'],'branches':st['branches'],'matches':[{**m,'payload':model.inspect(m['payload'])}for m in st['matches']]}
      return {'candidate':r['model'],'prediction':prediction,'work':work,'pruned':pruned,'queries':query_log,'unknown':unknown,'solver_last_status':last_status,'symbolic_path_dispatches':len(st['dispatch']),'symbolic_dispatch_path':st['dispatch'],'symbolic_branches':st['branches'],'symbolic_match_labels':[{k:m[k]for k in ('definition','pc','path','case','bind_slot','successor_pc')}for m in st['matches']]}
     continue
    st['frames'][-1]['stack'].append(v)
   else:fail('unsupported typed opcode '+op)
   states.append(st)
  except (model.Unknown,KeyError,IndexError,TypeError)as e:unknown.append(str(e))
 if states:unknown.append('symbolic state budget cutoff')
 return {'candidate':None,'prediction':None,'work':work,'pruned':pruned,'queries':query_log,'unknown':unknown,'solver_last_status':last_status}
def run(cli,source,request,out,max_states=10000,max_queries=128,ms=500,backs=8,trace=4096):
 root=Path(cli).resolve().parents[1];core=root/'bind-v39-typed-match-flow/bind-core-typed-match-flow'
 need(raw(core)==ev.CORE and raw(smt.__file__)==SMT and raw(cw.__file__)==CW and raw(model.__file__)==tw.MODEL and raw(ev.__file__)==tw.EVIDENCE,'E_ENGINE','exact frozen checked path/solver/observer required')
 need(1<=max_states<=50000 and 1<=max_queries<=128 and 1<=ms<=1000 and 0<=backs<=16 and 1<=trace<=16384,'E_RESOURCE','bounded symbolic resources')
 need(not out.exists(),'E_INPUT','new output directory required');doc=read(source);req=read(request);sr,rr=raw(source),raw(request)
 need(type(req)is dict and set(req)=={'schema','baseline','axes','target','result_constraints'}and req['schema']=='bind.typed-symbolic-witness-v1','E_INPUT','explicit symbolic input/target request')
 need(type(req['result_constraints'])is list and len(req['result_constraints'])<=16 and all(type(q)is dict and set(q)=={'path','op','value'}and type(q['path'])is list and q['op']in ('eq','le','ge','lt','gt')and type(q['value'])is int for q in req['result_constraints']),'E_INPUT','explicit i64 search output constraints')
 try:args,names,decl,guards,card=domain(req)
 except model.Unknown as e:raise Error('E_INPUT',str(e))
 out.mkdir(parents=True);t,rc=command(out,'translate',[core,'translate',source,'--expect-source-sha',sha(doc)])
 need(rc==0 and t and t.get('ok')and t['independent_transport_verified'],'E_TARGET_UNSUPPORTED','actual checked typed bundle IR admission failed')
 ir=t['ir'];h=sha(ir);need(t['checked_ir_sha256']==h,'E_PIN','actual checked IR differs');ip=out/'checked-ir.json';save(ip,ir)
 c,rc=command(out,'check-ir',[core,'check-ir',ip,'--expect-ir-sha',h,'--revision',1]);need(rc==0 and c and c['checked_ir_sha256']==c['checked_ir_raw_sha256']==h,'E_PIN','independent IR differs')
 sites=cw.table(ir);cw.validate_target(req['target'],sites)
 try:solver=smt.Solver(decl,ms);r=search(ir,args,guards,solver,req,sites,max_states,max_queries,backs)
 except (model.Unknown,OSError,ValueError)as e:r={'candidate':None,'prediction':None,'work':0,'pruned':0,'queries':[],'unknown':[str(e)],'solver_last_status':'unknown'}
 selected=None;prediction=None;replay=None
 if r['candidate']is not None:
  try:
   selected=concrete_args(req['baseline'],names,r['candidate']);replay=search(ir,selected,[],None,req,sites,max_states,max_queries,backs);prediction=replay['prediction']
   if prediction and (r['symbolic_dispatch_path']!=prediction['dispatch_path'] or r['symbolic_branches']!=prediction['branches'] or r['symbolic_match_labels']!=[{k:m[k]for k in ('definition','pc','path','case','bind_slot','successor_pc')}for m in prediction['matches']]):prediction=None;r['unknown'].append('symbolic path and concrete replay differ')
  except model.Unknown as e:r['unknown'].append(str(e))
 plan={'schema':'bind.symbolic-typed-path-plan-v1','source_raw_sha256':sr,'request_raw_sha256':rr,'checked_ir_sha256':h,'explicit_domain_cardinality_decimal':str(card),'source_kind':t['source_kind'],'target':req['target'],'result_constraints':req['result_constraints'],'search':r,'selected_input':selected,'concrete_prediction':prediction,'concrete_replay':replay,'approval':'no business approval inferred; explicit search condition only'}
 pp=out/'prediction.json';save(pp,plan);ph=raw(pp)
 result={'ok':True,'schema':'bind.typed-symbolic-witness-v1','status':'UNKNOWN','business_approval':'not_requested','source_kind':t['source_kind'],'checked_definition_count':len(ir['functions']),'explicit_domain_cardinality_decimal':str(card),'enumerated_concrete_inputs':1 if selected is not None else 0,'symbolic_dispatch_states':r['work'],'solver_query_count':len(r['queries']),'pruned_states':r['pruned'],'solver_last_status':r['solver_last_status'],'unknown_reasons':r['unknown'],'selected_input':selected,'prediction_raw_sha256':ph,'actual_observation_pair_attempts':0}
 if prediction:
  need(raw(pp)==ph and raw(source)==sr,'E_PIN','frozen input/prediction changed')
  result['actual_observation_pair_attempts']=1
  opts=['--args',canon(selected).decode(),'--trace-limit',trace,'--revision','1','--typed-match-flow-trace']
  a,ar=command(out,'actual-source',[core,'run',source,'--expect-source-sha',sha(doc),*opts]);b,br=command(out,'actual-ir',[core,'run-ir',ip,'--expect-ir-sha',h,*opts])
  if ar==br==0 and a and b and a.get('ok')and b.get('ok'):
   need(a['value']==b['value']and a['steps']==b['steps']and a['trace']['events']==b['trace']['events'],'E_EVIDENCE','actual bundle and checked IR event paths differ')
   entry=next(f['id']for f in ir['functions']if f['index']==ir['entry']);aa=[]
   for k,p,d,x in [('source',source,sha(doc),a),('checked-ir',ip,h,b)]:
    j=ev.jmake({'core_sha256':ev.CORE,'kind':k,'canonical_sha256':d,'raw_sha256':raw(p),'revision':1},entry,selected,x,trace);save(out/(k+'-journal.json'),j);aa.append(model.actual_path(j,ir))
   need(aa[0]==aa[1],'E_EVIDENCE','actual source/IR independent journal paths differ')
   if model.verify_prediction(prediction,aa[0]):
    actual=cw.ordered(aa[0],sites);need(cw.project(actual,{cw.key(t)for t in req['target']})==req['target'],'E_EVIDENCE','actual exact projection differs')
    result.update(status='VERIFIED_SYMBOLIC_CONTROL_WITNESS',actual=aa[0],actual_projection=cw.project(actual,{cw.key(t)for t in req['target']}),actual_control_event_count=len(actual),actual_visited_definition_count=len({r[0]for r in aa[0]['dispatch_path']}),actual_visited_definitions=sorted({r[0]for r in aa[0]['dispatch_path']}))
   else:result['unknown_reasons'].append('actual path incomplete or differs from frozen concrete prediction')
  else:result['unknown_reasons'].append('actual candidate execution unsuccessful')
 need(raw(pp)==ph and raw(source)==sr and raw(request)==rr and raw(core)==ev.CORE,'E_PIN','frozen evidence/source changed')
 save(out/'witness.json',result);return result
def invoke(cli,a):
 v=run(cli,a.source,a.request,a.output,a.max_states,a.max_solver_queries,a.solver_ms,a.loop_backedges,a.trace_limit)
 r={k:x for k,x in v.items()if k!='actual'}
 if 'actual'in v:r.update(actual_value=v['actual']['value'],actual_steps=v['actual']['steps'])
 r['evidence']=str(a.output/'witness.json');return r,0
