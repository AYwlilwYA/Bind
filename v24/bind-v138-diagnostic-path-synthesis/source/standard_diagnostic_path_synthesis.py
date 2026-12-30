"""Bounded diagnostic path completion. Original GraphMove planner, Gate and
source/independent IR only. The finite grammar is derived from the actual checked
lexical producer chain, never from expected path text. No publication/approval.
Only a narrow direct synchronous return chain and one top-level indexed loop.
Complete branch/call/return traces are required for diagnostic seed cases;
local values and arbitrary runtime provenance are NOT observed.
"""
from pathlib import Path
from types import SimpleNamespace
import re
from experiments.object_view import Error,need,sha,canon
import standard_structured_root_goal_repair as sr
from standard_goal_workflow import raw,save,read,prior
SCHEMA='bind.standard-diagnostic-path-synthesis-v1'
FAMILY='direct-indexed-record-error-path-v1'
PINS={'structured':'5a6adc4d821e2b0dea56c053801288ce782dd5abf05eab1facd6c4268af3fd45','ordinary':'7bd3fd6a95f71eeef5f737cf5a98b46693ccbe29b32962a9e2d245c07f2bac97','leaf':'54cdc51fe7298b7c6d03a4934b6d892e2535e802809c74271839cb6184ae6e08'}
class Unsupported(Exception):pass
def require(x,m):
 if not x:raise Unsupported(m)
def at(x,p):
 for y in p:x=x[y]
 return x
def walk(x,p=()):
 yield p,x
 if type(x)is dict:
  for k,v in x.items():yield from walk(v,p+(k,))
 elif type(x)is list:
  for k,v in enumerate(x):yield from walk(v,p+(k,))
def ref(x):return {'op':'ref','id':x}
def const(x):return {'op':'const','value':x}
def prim(n,*x):return {'op':'prim','name':n,'args':list(x)}
def pathtext(f,p):return prior.path_text(f,list(p))
def only(xs,m):require(len(xs)==1,m);return xs[0]
def by_path(code,path,op):return only([x for x in code if x['path']==path and x['op']==op],'exact unique checked instruction at source path required')
def node(reg,f,p,kind):
 i,r=only([(i,r)for i,r in reg['live'].items()if r['definition_id']==f and r['path']==list(p)and r['kind']==kind],'unique stable source registry anchor required')
 return {'node_id':i,'definition_id':f,'path':list(p),'kind':kind}
def bind_shape(x,n,args):return type(x)is dict and x.get('op')=='bind'and x.get('value')==prim(n,*args)
def closed_direct_trace(a,b):
 ta,tb=a['trace'],b['trace'];require(ta['events']==tb['events']and all(x.get('event_stream_complete')is True and x.get('omitted_events')==0 and x.get('projection_failures')==0 and x.get('program_identity_mismatches')==0 and x.get('total_events')==len(x['events'])for x in (ta,tb)),'complete identical source/IR event streams required')
 require(all(ta.get(k)==tb.get(k)for k in set(ta)|set(tb)if k!='program'),'actual trace projection differs')
 e=ta['events'];require(e and [x['seq']for x in e]==list(range(1,len(e)+1))and all(x.get('kind')in ('activation','branch','return')for x in e),'unsupported non-synchronous event stream')
 stack=[];seen=set()
 for x in e:
  k=x['kind'];c=x['context']
  if k=='activation':
   require(c not in seen and x.get('parent_context')==(stack[-1][0]if stack else None),'ambiguous activation context');seen.add(c);stack.append((c,x['definition']))
  else:
   require(bool(stack)and stack[-1]==(c,x['definition']),'non-LIFO synchronous event')
   if k=='return':stack.pop()
 require(not stack and e[-1]['kind']=='return'and e[-1].get('parent_context')is None,'incomplete root return chain')
 return e

def locate_return(ir,events):
 """Walk exact checked bind-call→guard→same-slot End passthrough, with actual
 adjacent child return, parent branch, parent return events. No same-value search."""
 funcs={x['id']:x for x in ir['functions']};acts={x['context']:x for x in events if x['kind']=='activation'};pos=len(events)-1;links=[]
 for _ in range(8):
  end=events[pos];f=funcs[end['definition']];code=f['code'];pc=end['pc'];require(type(pc)is int and 1<=pc<len(code)and code[pc]['op']=='end'and code[pc]['path']==end['path']and end.get('exit')=='value','exact normal return PC required')
  val=code[pc-1]
  if val['op']=='record':return f,end,acts[end['context']],links
  require(val['op']=='load'and pos>=2,'unsupported final forwarding form');child,br=events[pos-2:pos];ac=acts.get(child['context']);require(child['kind']=='return'and child.get('parent_context')==end['context']and br['kind']=='branch'and br['context']==end['context']and br['definition']==end['definition']and br['condition']is True and br['pc']==pc-2 and br['successor_pc']==pc-1 and ac is not None,'actual direct child-return forwarding required')
  site=ac.get('callsite',{});cp=site.get('pc');require(site.get('definition')==end['definition']and site.get('kind')=='call'and type(cp)is int and 0<=cp<pc-2 and code[cp]['op']=='call'and code[cp]['path']==site.get('path')and ir['functions'][code[cp]['a']]['id']==child['definition'],'exact actual static call edge required')
  middle=code[cp+1:pc-2];require(middle and middle[0]['op']=='bind'and middle[0]['a']==val['a']and all(x['op']in ('load','const','prim')for x in middle[1:])and code[pc-2]['op']=='jump_false'and code[pc-2]['path']==br['path'],'checked unmoved direct slot forwarding only')
  links.append({'caller':end['definition'],'caller_context':end['context'],'callee':child['definition'],'callee_context':child['context'],'call_pc':cp,'return_pc':pc,'guard_pc':br['pc'],'child_return_seq':child['seq'],'parent_return_seq':end['seq'],'slot':val['a']});pos-=2
 raise Unsupported('direct forwarding depth bound')

def derive(snap,ir,events,field):
 """No goal document or expected value is an input to this function."""
 import standard_direct_large as direct
 f,end,ac,links=locate_return(ir,events);owner=f['id'];d=direct.canonical_defs(snap)[owner];reg=snap['relation_report']['identity_registry'];code=f['code'];loc=f['locals'];pc=end['pc'];p0=only([r['path']for r in reg['live'].values()if r['definition_id']==owner and r['kind']=='stmt'and pathtext(owner,r['path'])==end['path']],'exact stable returned End site required')
 require(len(p0)==6 and p0[0]=='body'and type(p0[1])is int and p0[2]=='body'and type(p0[3])is int and p0[4:] == ['body',0],'single nested once in top-level keep loop only')
 li,gi=p0[1],p0[3];loop=d['body'][li];guard=loop['body'][gi];st=at(d,p0);r=st.get('value');require(loop.get('op')=='activate'and loop.get('mode')=='keep'and guard.get('op')=='activate'and guard.get('mode')=='once'and len(guard.get('body',[]))==1 and st.get('op')=='end'and type(r)is dict and r.get('op')=='record'and type(r.get('fields'))is dict,'exact conditional diagnostic record')
 fields=r['fields'];require(set(fields)=={'ok','code','error',field}and fields['ok']==const(False)and all(x.get('op')=='const'and type(x.get('value'))is str for x in (fields['code'],fields['error'])),'closed scalar error record only');v=fields[field];base=v.get('id');require(v==ref(base)and base in d['ports']and d['ports'][base]['type']=='text','diagnostic path must be declared text input ref');bp=only([x for x in f['ports']if x['id']==d['ports'][base]['abi_name']and x['type']=='text'],'exact checked path port')
 rc=code[pc-1];ordered=rc.get('literal');require(rc['op']=='record'and type(ordered)is list and set(ordered)==set(fields)and rc['a']==len(fields)and len(ordered)==len(fields),'exact checked record build order');
 for i,k in enumerate(ordered):
  z=code[pc-1-len(ordered)+i];expected=pathtext(owner,p0+['value','fields',k]);require(z['path']==expected and (z['op']=='load'and z['a']==bp['slot']if k==field else z['op']=='const'and z.get('literal')==fields[k]['value']),'exact scalar field instruction')
 leaf=node(reg,owner,p0+['value','fields',field],'expr');guard_anchor=node(reg,owner,p0[:-2],'stmt');
 # Unique guard-used item producer is a direct get(collection,index) bound earlier within this loop.
 uses={x['id']for _,x in walk(guard['cond'])if type(x)is dict and x.get('op')=='ref'and type(x.get('id'))is str};items=[]
 for i,x in enumerate(loop['body'][:gi]):
  if type(x)is not dict or x.get('op')!='bind'or x.get('target')not in uses:continue
  y=x.get('value',{});args=y.get('args',[])
  if y.get('op')=='prim'and y.get('name')=='get'and len(args)==2 and all(type(z)is dict and set(z)=={'op','id'}and z['op']=='ref'for z in args):items.append((i,x['target'],args[0]['id'],args[1]['id']))
 item_i,item,collection,index=only(items,'one unique guard-used indexed item producer required');require(len({item,collection,index,base})==4,'aliases not supported')
 colrows=[]
 for i,x in enumerate(d['body'][:li]):
  if x.get('op')=='bind'and x.get('target')==collection:colrows.append((i,x.get('value',{})))
 ci,cv=only(colrows,'exact unique dominating collection source');ca=cv.get('args',[]);require(cv.get('op')=='prim'and cv.get('name')=='get'and len(ca)==2 and ca[0].get('op')=='ref'and ca[0].get('id')in d['ports']and ca[1].get('op')=='const'and type(ca[1].get('value'))is str and re.fullmatch(r'[A-Za-z0-9_.-]{1,64}',ca[1]['value']) is not None,'safe literal field of declared input only');srcport=ca[0]['id'];key=ca[1]['value'];require(srcport!=base,'data and path ports distinct');sp=only([x for x in f['ports']if x['id']==d['ports'][srcport]['abi_name']],'checked collection input port required')
 require(li>=1 and d['body'][li-1]=={'op':'bind','target':index,'value':const(0)}and loop['body'][-1]=={'op':'bind','target':index,'value':prim('add',ref(index),const(1))}and loop.get('cond')==prim('lt',ref(index),prim('len',ref(collection))),'exact counted forward index loop only')
 require({q for q,x in walk(loop)if type(x)is dict and x.get('op')=='bind'and x.get('target') in (item,collection,index,base,srcport)}=={('body',item_i),('body',len(loop['body'])-1)},'no other lexical writes or aliases in selected loop')
 require(sum(1 for x in d['body'][ci+1:li] if any(type(z)is dict and z.get('op')=='bind'and z.get('target') in (collection,base,srcport)for _,z in walk(x)))==0,'no reassignment after collection declaration')
 require(not any(type(x)is dict and x.get('op')in ('break','continue','invoke','closure','attempt','wait')for _,x in walk(loop)),'unsupported dynamic loop behavior')
 require(ci+1<li and d['body'][ci+1].get('op')=='activate'and d['body'][ci+1].get('mode')=='once'and d['body'][ci+1].get('cond')==prim('not',prim('is_list',ref(collection))),'exact prior list shape guard required')
 require(not any(type(x)is dict and x.get('op')=='bind'and x.get('target')in (base,srcport)for _,x in walk(d['body'][:li])),'formal path/data inputs may not be reassigned')
 use_paths=[q for q,x in walk(guard['cond'])if type(x)is dict and x.get('op')=='prim'and x.get('name')=='has'and len(x.get('args',[]))==2 and x['args'][1]==ref(item)]
 require(use_paths,'guard must directly test membership keyed by exact item binding')
 slots={k:only([i for i,x in enumerate(loc)if x==k],'unique checked local slot')for k in (item,collection,index)}
 # Reconstruct exact instruction group for each producer from checked paths.
 def group(path,ops,checks):
  z=[by_path(code,pathtext(owner,path+tail),op)for tail,op in ops];require([x['pc']for x in z]==list(range(z[0]['pc'],z[0]['pc']+len(z))) and all(test(x)for test,x in zip(checks,z)),'checked producer instruction shape differs');return z
 V=lambda a:lambda z:z['a']==a
 L=lambda value:lambda z:z.get('literal')==value
 P=lambda n,b:lambda z:z.get('primitive')==n and z['b']==b
 cp=group(['body',ci],[( ['value','args',0],'load'),(['value','args',1],'const'),(['value'],'prim'),([], 'bind')],[V(sp['slot']),L(key),P('get',2),V(slots[collection])])
 cg=group(['body',ci+1],[(['cond','args',0,'args',0],'load'),(['cond','args',0],'prim'),(['cond'],'prim'),([], 'jump_false')],[V(slots[collection]),P('is_list',1),P('not',1),lambda z:True])
 require(any(x['context']==end['context']and x['kind']=='branch'and x['pc']==cg[-1]['pc']and x['condition'] is False for x in events),'actual list admission guard not observed')
 for q in use_paths:
  path=['body',li,'body',gi,'cond',*q]; z=by_path(code,pathtext(owner,path),'prim');r=by_path(code,pathtext(owner,path+['args',1]),'load');require(z.get('primitive')=='has'and z['b']==2 and r['a']==slots[item]and r['pc']<z['pc'],'checked guard item membership edge differs')
 ip=group(['body',li-1], [(['value'],'const'),([],'bind')],[L(0),V(slots[index])])
 lp=group(['body',li], [(['cond','args',0],'load'),(['cond','args',1,'args',0],'load'),(['cond','args',1],'prim'),(['cond'],'prim'),([],'jump_false')],[V(slots[index]),V(slots[collection]),P('len',1),P('lt',2),lambda z:True])
 it=group(['body',li,'body',item_i], [(['value','args',0],'load'),(['value','args',1],'load'),(['value'],'prim'),([],'bind')],[V(slots[collection]),V(slots[index]),P('get',2),V(slots[item])])
 inc=group(['body',li,'body',len(loop['body'])-1], [(['value','args',0],'load'),(['value','args',1],'const'),(['value'],'prim'),([],'bind')],[V(slots[index]),L(1),P('add',2),V(slots[index])])
 back=code[inc[-1]['pc']+1];require(back['op']=='jump'and back['a']==lp[0]['pc']and back['path']==pathtext(owner,['body',li])and len([x for x in code if x['op']=='jump'and x['a']==lp[0]['pc']])==1,'one exact checked loop backedge')
 gb=by_path(code,pathtext(owner,p0[:-2]),'jump_false');require(gb['pc']<pc and gb['a']==pc+2 and lp[-1]['pc']+1==it[0]['pc'],'exact branch to contiguous selected item/return required')
 require(not any(x['op']=='bind'and x['a']in (bp['slot'],sp['slot'],*slots.values()) and x['pc'] not in (it[-1]['pc'],inc[-1]['pc'])for x in code[lp[0]['pc']:back['pc']+1]),'checked loop writes differ')
 # The actual selected activation enters the same checked loop and exits through
 # the one exact branch/return site; visit count is a *derived* index not a value event.
 e=[x for x in events if x['context']==end['context']and x['kind']=='branch'];ls=[x for x in e if x['pc']==lp[-1]['pc']];gs=[x for x in e if x['pc']==gb['pc']];require(ls and len(ls)==len(gs)and all(x['condition']is True and x['successor_pc']==it[0]['pc']for x in ls)and all(x['condition']is False and x['successor_pc']==gb['a']for x in gs[:-1])and gs[-1]['condition']is True and gs[-1]['successor_pc']==gb['pc']+1,'complete actual counted path not verified');require(all(l['seq']<z['seq'] for l,z in zip(ls,gs))and all(gs[i]['seq']<ls[i+1]['seq']for i in range(len(gs)-1)),'actual loop/guard order differs')
 identity={'owner':owner,'path_leaf':leaf,'old_node_sha':sha(v),'base_port_id':base,'collection_source_port_id':srcport,'field_key_from_source':key,'index_binding':index,'item_binding':item,'collection_binding':collection,'producer_anchors':[node(reg,owner,['body',ci],'stmt'),node(reg,owner,['body',li-1],'stmt'),node(reg,owner,['body',li,'body',item_i],'stmt'),node(reg,owner,['body',li,'body',len(loop['body'])-1],'stmt'),guard_anchor], 'checked_return_pc':pc,'checked_loop_pc':lp[-1]['pc'],'checked_guard_pc':gb['pc']}
 proof={'identity':identity,'actual_return_context':end['context'],'actual_activation_seq':ac['seq'],'actual_return_seq':end['seq'],'actual_direct_forwarding':links,'actual_loop_entries':len(ls),'derived_index':len(ls)-1,'runtime_local_index_value_observed':False,'dynamic_full_provenance':'UNKNOWN_NO_LOCAL_SLOT_EVENTS','checked_producer_pcs':[x['pc']for x in cp+cg+ip+lp+it+inc]+[back['pc']]}
 return identity,proof

def grammar(site):
 # Fixed grammar only, checked source key/port/index; no target document argument.
 a=ref(site['base_port_id']);k=site['field_key_from_source'];i=prim('i64_text',ref(site['index_binding']));prefix=lambda x,s:prim('concat',x,const(s));return [('base',None),('field',prefix(a,'/'+k)),('index',prim('concat',prefix(a,'/'),i)),('field-index',prim('concat',prefix(a,'/'+k+'/'),i))]

def admit(req,policy):
 need(type(req)is dict and set(req)=={'schema','original_policy_sha256','field','family','goals','diagnostic_goal_ids'} and req['schema']==SCHEMA and req['family']==FAMILY and req['field']=='path' and req['original_policy_sha256']==policy,'E_SCOPE','exact bounded ordinary diagnostic path research request only')
 gs=req['goals']; ids=req['diagnostic_goal_ids'];need(type(gs)is list and 1<=len(gs)<=6 and all(type(g)is dict and set(g)=={'id','store','revision','approved_sha256','args'}and prior.valid_id(g['id'])and type(g['store'])is str and type(g['revision'])is int and g['revision']>0 and type(g['args'])is dict and type(g['approved_sha256'])is str for g in gs)and len({g['id']for g in gs})==len(gs),'E_INPUT','bounded explicit approved goal references only')
 need(type(ids)is list and 1<=len(ids)<=3 and all(type(i)is str and i in {g['id']for g in gs}for i in ids)and len(set(ids))==len(ids),'E_INPUT','explicit bounded diagnostic input selection only')
 return gs

def collect(t,g,p,trace):
 p.mkdir();args=save(p/'args.json',g['args']);out=[]
 for name,file,key,d in [('source',t['sp'],'--expect-source-sha',t['s']),('ir',t['ip'],'--expect-ir-sha',t['h'])]:
  v,rc=prior.command(p,name,[t['core'],'run'if name=='source'else'run-ir',file,key,d,'--args-file',args,'--revision',t['rev'],'--budget',2000000,'--trace-limit',trace]);require(rc==0 and v and v.get('ok')and v.get('status')=='returned','actual normal source/IR return unavailable')
  need(v['entry']==t['root']and v['revision']==t['rev']and v['checked_ir_sha256']==t['h']and v['input_raw_sha256']==raw(file)and (v['source_sha256']==t['s']if name=='source'else v['checked_ir_raw_sha256']==t['h']),'E_PIN','actual independent source/IR identity differs');out.append(v)
 need(prior.outcome(out[0])==prior.outcome(out[1])and canon(out[0]['value'])==canon(out[1]['value']),'E_EVIDENCE','actual independent normal result differs');return out

def score(pair,g,doc):
 # Invoked only after the generated grammar is immutably recorded.
 v=pair[0]['value'];require(type(v)is dict,'ordinary structured final result required');case=only([x for x in doc['cases']if x['input_sha256']==sha(g['args'])],'unique independent approved input required');rows=[]
 for c in doc['channels']:
  from goal_leaf_profile import selector
  path=selector(c)['value_path'];kind,x=sr.path_leaf(v,path);want=case['observations'][c['id']][0]['value'];st='UNKNOWN'if kind=='unknown'else'MATCH'if kind=='value'and type(x)is type(want)and canon(x)==canon(want)else'CONFLICT';rows.append({'channel':c['id'],'value_path':path,'actual':x,'expected':want,'status':st})
 status='UNKNOWN'if any(x['status']=='UNKNOWN'for x in rows)else'CONFLICT'if any(x['status']=='CONFLICT'for x in rows)else'MATCH'
 return {'goal_id':g['id'],'status':status,'observations':rows,'actual_source_ir_complete_final_result_equal':True,'actual_steps':pair[0]['steps'],'final_value_sha256':sha(v),'trace_complete':all(x['trace']['event_stream_complete']for x in pair)}

def check_gate(gt,snap,ws,b,t):
 need(gt['status']=='tested'and gt['spec_sha']==snap['approved_spec_sha']and gt['program_sha']==sha(b)and gt['checked']['checked_ir_sha256']==t['h']and gt['pins']==snap['gate']['pins']==ws.impl.engine.pins and len(gt['cases'])==len(snap['gate']['cases'])==len(ws.impl.policy.doc['cases']),'E_GATE','exact full original Gate receipt required')
 for old,row in zip(ws.impl.policy.doc['cases'],gt['cases']):
  need(row['id']==old['id'] and row['entry']==old['entry']and row['args_sha256']==sha(old['args'])and row['expected_sha256']==row['actual_sha256']==sha(old['expected']),'E_GATE','ordered actual independent original case differs')

def invoke(ws,snap,pin,req,out,trace,max_candidates,cli,guard):
 """Called only from original exact current ordinary facade. guard() immediately
 rechecks all checkpointed independent GoalStore identities and captured inputs."""
 from goal_leaf_profile import __file__ as leaf
 import standard_direct_large as direct
 need(raw(sr.__file__)==PINS['structured']and raw(sr.ordinary.__file__)==PINS['ordinary']and raw(leaf)==PINS['leaf'],'E_ENGINE','exact original structured observer/ordinary/goal schema')
 gs=admit(req,snap['approved_spec_sha']);need(type(trace)is int and 1<=trace<=4096 and type(max_candidates)is int and 1<=max_candidates<=4,'E_RESOURCE','bounded diagnostic event/candidate budget')
 out.mkdir(mode=0o700);result={'schema':'bind.standard-diagnostic-path-synthesis-report-v1','ok':True,'program':pin,'original_policy_sha256':snap['approved_spec_sha'],'status':'UNKNOWN','proposal':None,'publication':'NOT_PUBLISHED','approval_granted':False,'scope':'finite path expression grammar from exact source/checked return linkage; no global causality or repair uniqueness; no runtime local index observation','whole_original_gate_reexecuted':False,'candidates':[]}
 if max_candidates<4:
  result['reason']='candidate budget insufficient to exclude entire explicit grammar';guard();need(ws.read(pin)==snap,'E_STALE','current original authority changed');save(out/'diagnostic-path-repair.json',result);return result
 try:
  guard();views,gpins=sr.goal_views(cli,gs,out);guard();result['approved_goal_pins']=gpins;root=snap['gate']['checked']['entry'];need(all(v['root_def_id']==root for v in views.values()),'E_SCOPE','exact current approved root')
  selected=set(req['diagnostic_goal_ids']);
  for g in gs:
   if g['id'] in selected:
    from goal_leaf_profile import selector
    need({tuple(selector(c)['value_path'])for c in views[g['id']]['channels']}=={('ok',),('code',),('error',),('path',)},'E_SCOPE','diagnostic goals must independently specify all four fields')
  lock={'standard_source_sha256':pin['source_sha256'],'transport_source_sha256':snap['gate']['transport_source_sha256'],'checked_ir_sha256':snap['gate']['checked']['checked_ir_sha256']};t=sr.transport(ws,snap['source'],pin['revision'],lock,out/'accepted');ir=read(t['ip']);need(sha(ir)==t['h'],'E_PIN','checked IR capture differs')
  base=out/'baseline';base.mkdir();pairs={};proofs=[];sites=[]
  for g in gs:
   if g['id'] not in selected:continue
   guard();pair=collect(t,g,base/g['id'],trace);guard();events=closed_direct_trace(*pair);require(type(pair[0]['value'])is dict and pair[0]['value'].get('ok')is False,'selected case not actual error record');site,proof=derive(snap,ir,events,req['field']);pairs[g['id']]=pair;sites.append(site);proofs.append({'goal_id':g['id'],**proof})
  require(sites and all(x==sites[0]for x in sites),'diagnostic seeds reach different exact source path owners')
  site=sites[0];edits=[{'id':n,'edit':None if expr is None else {'op':'standard_replace_node_v1','node_id':site['path_leaf']['node_id'],'old_node_sha':site['old_node_sha'],'value':expr}}for n,expr in grammar(site)];require(len(edits)==4 and len({sha(x)for x in edits})==4,'exact distinct finite grammar')
  plan=save(out/'frozen-source-derived-family.json',{'program':pin,'checked_ir_sha256':t['h'],'site':site,'proofs':proofs,'family':edits,'expected_values_used_in_generation':False});ph=raw(plan);result['generated_family_sha256']=ph;result['generated_family']=edits;result['site']=site
  for g in gs:
   if g['id'] not in pairs:guard();pairs[g['id']]=collect(t,g,base/g['id'],16);guard()
  need(raw(plan)==ph,'E_STALE','frozen generated family changed');baseline=[score(pairs[g['id']],g,views[g['id']])for g in gs];save(base/'observations.json',baseline);result['baseline']=baseline;result['candidates'].append({'id':'base','status':'MATCH'if all(x['status']=='MATCH'for x in baseline)else'CONFLICT'if all(x['status']in ('MATCH','CONFLICT')for x in baseline)else'UNKNOWN','edit':None,'observations':baseline,'original_gate':'previous_accepted_receipt_not_reexecuted'})
  require(all(x['status']=='MATCH'for x in baseline if x['goal_id']not in selected)and any(x['status']=='CONFLICT'for x in baseline if x['goal_id']in selected)and all(all(y['status']=='MATCH'for y in x['observations']if y['value_path']!=['path'])for x in baseline if x['goal_id']in selected),'independent conflict not only exact diagnostic field or nonselected regression')
  reg=snap['relation_report']['identity_registry'];pr=direct.wire_from_direct(snap['source'])[1]
  for e in edits[1:]:
   need(raw(plan)==ph,'E_STALE','frozen generated family changed');guard();p=out/('candidate-'+e['id']);p.mkdir();row={'id':e['id'],'edit':e['edit'],'status':'UNKNOWN','observations':[]}
   try:
    b,prep,pv=ws.impl.profile.plan(snap,e['edit']);ws.impl.profile.require_ready(pv,pv['preview_token']);nr=pv['identity_registry'];need(all(nr['live'].get(k)==r for k,r in reg['live'].items())and nr['retired']==reg['retired']and sha(direct.wire_from_direct(b)[1])==sha(pr),'E_GATE','all prior stable identities and ports must remain exact');save(p/'preview.json',pv)
    lock={'standard_source_sha256':sha(b),'transport_source_sha256':prep['transport_source_sha256'],'checked_ir_sha256':prep['check']['checked_ir_sha256']};ct=sr.transport(ws,b,pin['revision']+1,lock,p/'prepared');cir=read(ct['ip']);need(sha(cir)==ct['h'],'E_PIN','candidate IR capture differs');gt,_=ws.impl.profile.validate(snap,b,prep,pv);gf=save(p/'actual-gate.json',gt);check_gate(gt,snap,ws,b,ct);row['actual_gate_sha256']=raw(gf);result['whole_original_gate_reexecuted']=True
    ad=p/'actual';ad.mkdir()
    for g in gs:
     guard();pair=collect(ct,g,ad/g['id'],trace if g['id']in selected else 16);guard();
     if g['id']in selected:
      ev=closed_direct_trace(*pair);ff,ret,_,_=locate_return(cir,ev);require(ff['id']==site['owner']and ret['path']==pathtext(site['owner'],site['path_leaf']['path'][:-3]),'candidate selected error return identity differs')
     row['observations'].append(score(pair,g,views[g['id']]))
    row.update(status='MATCH'if all(x['status']=='MATCH'for x in row['observations'])else'CONFLICT'if all(x['status']in ('MATCH','CONFLICT')for x in row['observations'])else'UNKNOWN',candidate_source_sha256=sha(b),original_gate_cases=len(gt['cases']),original_gate_status='tested',preview_token=pv['preview_token'])
   except Unsupported as ex:row['reason']=str(ex)
   except Exception as ex:
    if not hasattr(ex,'code'):raise
    row.update(status='REFUSED'if ex.code in ('E_TYPE','E_REF','E_MATCH','E_VALIDATOR')else'UNKNOWN',code=ex.code,reason=str(ex))
   result['candidates'].append(row);save(p/'result.json',row)
  wins=[r for r in result['candidates']if r['status']=='MATCH'];need(raw(plan)==ph,'E_STALE','generated family changed');
  if len(wins)==1 and wins[0]['edit'] is not None and all(r['status']in ('MATCH','CONFLICT','REFUSED')for r in result['candidates']):result.update(status='VERIFIED_UNIQUE_FINITE_DIAGNOSTIC_PATH_DRAFT',proposal=wins[0])
  else:result['reason']='finite grammar has no unique completely verified candidate'
 except Unsupported as ex:result['reason']=str(ex)
 guard();need(ws.read(pin)==snap,'E_STALE','original current authority changed');
 if 'approved_goal_pins'in result:guard();need(sr.goal_views(cli,gs)[1]==result['approved_goal_pins'],'E_STALE','approved independent target changed');guard()
 save(out/'diagnostic-path-repair.json',result);return result
