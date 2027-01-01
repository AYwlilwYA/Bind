"""Bounded independent goal authoring preflight and guided local form.
No evaluator, source edit, host key, target approval, or second authority.
Existing GoalStore draft/CAS and actual checked typed observer remain owners."""
from pathlib import Path
import argparse,copy,hashlib,importlib.util,json,os,stat,subprocess,sys,tempfile
from experiments.object_view import Error,need,sha,canon
import standard_goal_workflow as flow
import standard_ordinary_goal_scope as ordinary
from standard_goal_workflow import prior,ev,raw,save,read
import goal_operations as go
from typed_goal_profile import PROFILE as TYPED,install as typed_install,validate_common as typed_validate
from goal_leaf_profile import PROFILE as LEAF,install as leaf_install,validate_common as leaf_validate
FLOW='07c365c179799afc969834e2c8f370245214ba9f5afd5cbd7f4cb8fd95cfb087'
CONTROL='2b19ae194a1acba0bdc0da963832dd9e3a95c2fd89babba6c2d441f800f5e07e'
FORM='bind.standard-goal-wizard-form-v1'
MAX_FORM=128*1024
MAX_CHOICES=256
MODES=('typed-match','branch','direct-parent-context')
CONTEXT_OBSERVER_SHA='c23834c23dfb2f6660315957b0b192a490d293aec2eb134761011976188584b5'
def exact(x,keys):need(type(x)is dict and set(x)==set(keys),'E_INPUT','exact wizard fields required')
def at(x,p):
 for k in p:x=x[k]
 return x
def ident(s):return type(s)is str and 0<len(s.encode())<=96 and '\0'not in s and all(ch.isalnum()or ch in '-_.' for ch in s)
def register(subs):
 p=subs.add_parser('standard-goal-wizard',help='author independent goal draft with explicit values, branch cases and causal edges; no approval')
 p.add_argument('action',choices=('catalog','preview','draft','align','serve'))
 for k in ('workspace','pin','store'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--profile',choices=MODES,required=True)
 p.add_argument('--request',type=Path);p.add_argument('--request-sha256');p.add_argument('--output',type=Path)
 p.add_argument('--preview-sha256');p.add_argument('--allow-draft-save',action='store_true');p.add_argument('--origin-preview',type=Path);p.add_argument('--origin-preview-sha256')
 p.add_argument('--port',type=int,default=0);p.add_argument('--trace-limit',type=int,default=4096)
def form_file(a):
 need(a.request and a.request.is_file() and a.request.stat().st_size<=MAX_FORM and raw(a.request)==a.request_sha256,'E_PIN','exact bounded human-authored form file required')
 return read(a.request)
def bounded_type(t,depth=0):
 if depth>8:return False
 if type(t)is str:return t in ('i64','bool','text','unit')
 if not isinstance(t,dict)or len(t)!=1:return False
 k,v=next(iter(t.items()))
 if k in ('list','map'):return bounded_type(v,depth+1)
 return k in ('record','sum')and type(v)is dict and len(v)<=16 and (k!='sum'or bool(v)) and all(bounded_type(x,depth+1)for x in v.values())
def typed_value(v,t,d=0):
 if d>8:return False
 if type(t)is str:
  return (type(v)is int and -(1<<63)<=v<1<<63 if t=='i64'else type(v)is bool if t=='bool'else type(v)is str and len(v.encode())<=4096 if t=='text'else v is None if t=='unit'else False)
 k,x=next(iter(t.items()))
 if k=='list':return type(v)is list and len(v)<=64 and all(typed_value(z,x,d+1)for z in v)
 if k=='map':return type(v)is dict and len(v)<=64 and all(type(i)is str and typed_value(z,x,d+1)for i,z in v.items())
 if k=='record':return type(v)is dict and set(v)==set(x)and all(typed_value(v[i],x[i],d+1)for i in x)
 if k=='sum':return type(v)is dict and set(v)=={'case','value'}and type(v['case'])is str and v['case']in x and typed_value(v['value'],x[v['case']],d+1)
 return False
def fields_of(t,p=()):
 if type(t)is str and bounded_type(t):yield list(p),t
 elif isinstance(t,dict)and set(t)=={'record'}:
  if bounded_type(t):yield list(p),t
  for k,v in sorted(t['record'].items()):
   yield from fields_of(v,p+(k,))
def authority_validator(mode,doc):
 need(raw(go.AUTH)==go.AUTH_SHA,'E_ENGINE','exact independent GoalStore required')
 spec=importlib.util.spec_from_file_location('_bind_goal_wizard_validate_only',go.AUTH);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
 (typed_install if mode=='typed-match'else leaf_install)(m.validate)(doc)
def goal_call(cli,args):
 r=subprocess.run([str(cli),'goal',*map(str,args)],capture_output=True,timeout=30,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
 need(len(r.stdout)<=4*1024*1024,'E_RESOURCE','bounded goal receipt')
 try:x=json.loads(r.stdout)
 except ValueError:raise Error('E_ENGINE','invalid exact GoalStore response')
 need(r.returncode==0 and x.get('ok'),x.get('code','E_GOAL'),x.get('error','actual GoalStore refused'));return x['value']
def catalog(ws,pin,snap,mode,out,cli):
 import standard_control_clipboard_project as control
 import standard_direct_large as direct
 need(raw(flow.__file__)==FLOW,'E_ENGINE','exact existing standard goal transport helper');prior.components()
 scope=ordinary.verify(ws,snap);save(out/'ordinary-goal-authority.json',scope)
 trace=Path(cli).resolve().parents[1]/'bind-v60-variant-observer/bind-core-typed-match-flow'
 need(raw(trace)==ev.CORE_VARIANT,'E_ENGINE','exact checked typed observer')
 t=flow.transport(ws,snap['source'],pin['revision'],flow.expected_wire(snap),out/'checked',trace)
 need(t is not None,'E_SCOPE','accepted exact checked IR unavailable')
 ir=t['ir'];root=next(f for f in ir['functions']if f['index']==ir['entry'])
 need(not root['type_params']and all(bounded_type(p['type'])for p in root['ports'])and bounded_type(root['returns']),'E_SCOPE','wizard initial closed portable typed root only')
 ds=direct.canonical_defs(snap);reg=snap['relation_report']['identity_registry'];paths={(z['definition_id'],prior.path_text(z['definition_id'],z['path'])):i for i,z in reg['live'].items()}
 choices=[]
 def add(kind,sel,endpoint,ty,label,**extra):
  if extra.get('node_id') is not None:label+=' · '+extra['node_id']+' / PC '+str(extra.get('pc'))
  if 'source_path' in sel:label+=' · '+sel['source_path']
  q={'kind':kind,'selector':sel,'endpoint':endpoint,'expected_type':ty,'label':label,**extra};q['choice_id']=sha(q);choices.append(q)
 if mode=='typed-match':
  sel={'schema':TYPED,'kind':'result','def_id':root['id'],'value_path':[]}
  add('result',sel,None,root['returns'],'程序结果 '+root['id'])
  for fn in ir['functions']:
   if ev.typed(fn):
    for case,ty in sorted(fn['returns']['sum'].items()):
     for p,leaf in fields_of(ty):
      sel={'schema':TYPED,'kind':'return_payload','def_id':fn['id'],'case':case,'value_path':p}
      add('typed_return',sel,{'def_id':fn['id'],'kind':'return','exit':case},leaf,'返回 '+fn['id']+' / '+case+(' / '+'.'.join(p)if p else ''))
   for ins in fn['code']:
    if ins['op']=='match':
     for case,ty in sorted(ins['type']['sum'].items()):
      for p,leaf in fields_of(ty):
       sel={'schema':TYPED,'kind':'match_payload','def_id':fn['id'],'case':case,'source_path':ins['path'],'value_path':p}
       add('typed_match',sel,None,leaf,'匹配条件 '+fn['id']+' / '+case+(' / '+'.'.join(p)if p else ''),node_id=paths.get((fn['id'],ins['path'])),pc=ins['pc'])
    elif ins['op']=='call':
     target=ir['functions'][ins['a']]
     for port in target['ports']:
      if not bounded_type(port['type']):continue
      sel={'schema':TYPED,'kind':'activation_input','def_id':target['id'],'caller_def_id':fn['id'],'source_path':ins['path'],'port_id':port['id'],'value_path':[]}
      canonical=next((i for i,v in ds[target['id']]['ports'].items()if v['abi_name']==port['id']),None)
      if canonical is None:continue
      add('consumer_port',sel,{'def_id':target['id'],'kind':'input_port','port_id':port['id']},port['type'],'消费端口 '+target['id']+' / '+port['id'],node_id=paths.get((fn['id'],ins['path'])),canonical_port_id=canonical,pc=ins['pc'])
 else:
  need(root['exits']==['value'],'E_SCOPE','branch wizard single ordinary root return only')
  leaves=[(p,t)for p,t in fields_of(root['returns'])if type(t)is str]
  need(bool(leaves),'E_SCOPE','branch wizard requires checked scalar root or record scalar leaf')
  for p,ty in leaves:
   sel={'schema':LEAF,'kind':'return_value','def_id':root['id'],'exit':'value','value_path':p}
   add('result',sel,{'def_id':root['id'],'kind':'return','exit':'value'},ty,'程序返回 '+root['id']+(' / '+'.'.join(p)if p else ''))
  for fn in ir['functions']:
   for ins in fn['code']:
    if ins['op']=='jump_false':
     sel={'schema':LEAF,'kind':'branch_condition','def_id':fn['id'],'source_path':ins['path'],'value_path':[]}
     add('branch_condition',sel,None,'bool','布尔条件 '+fn['id']+' / '+ins['path'],node_id=paths.get((fn['id'],ins['path'])),pc=ins['pc'])
 need(1<=len(choices)<=MAX_CHOICES,'E_RESOURCE','bounded checked endpoint choice catalog; choose smaller project scope')
 cat={'schema':'bind.standard-goal-wizard-catalog-v1','profile':mode,'program':pin,'checked_ir_sha256':t['h'],'root_def_id':root['id'],'inputs':[{'name':p['id'],'type':p['type']}for p in root['ports']],'choices':choices,'scope':'checked static endpoint choices only; no actual observations, expectations or approval inferred'}
 return cat,t
def cycle(edges,occ):
 graph={i:[]for i in occ}
 for a,b in edges:graph[a].append(b)
 trend={}
 def visit(v):
  need(trend.get(v,0)!=1,'E_SCHEMA','contradictory strict goal relation cycle')
  if trend.get(v)==2:return
  trend[v]=1
  for w in graph[v]:visit(w)
  trend[v]=2
 for i in graph:visit(i)
def compose(cat,form,head):
 exact(form,('schema','catalog_sha256','channels','cases','draft_pin'))
 need(form['schema']==FORM and form['catalog_sha256']==sha(cat),'E_STALE','exact checked static catalog differs; refresh before editing')
 mode=cat['profile'];chs=form['channels'];cs=form['cases']
 need(type(chs)is list and 1<=len(chs)<=16 and type(cs)is list and 1<=len(cs)<=8,'E_RESOURCE','bounded explicit channel and input cases')
 choices={q['choice_id']:q for q in cat['choices']};channels=[];nodes=[];selected={}
 for q in chs:
  exact(q,('id','choice_id','cardinality'));i=q['id'];need(ident(i)and i not in selected and q['choice_id']in choices and q['cardinality']in ('one','sequence'),'E_INPUT','explicit unique channel/checked selector/cardinality')
  choice=choices[q['choice_id']];selected[i]={**choice,'cardinality':q['cardinality']}
  if choice['kind']=='result':need(q['cardinality']=='one','E_INPUT','single result expected')
  ch={'id':i,'path':['runtime',i],'role':i,'role_paths':[],'cardinality':q['cardinality'],'endpoint':choice['endpoint'],'typed_match_leaf'if mode=='typed-match'else'runtime_leaf':choice['selector']}
  channels.append(ch);nodes.append({'id':'role-'+i,'channel':i,'kind':'output','role':i,'role_signature':[]})
 out=[];seen=set();inputs=set();args_spec={p['name']:p['type']for p in cat['inputs']}
 allowed={'typed_return_to_match','typed_return_to_port','typed_match_to_port'}if mode=='typed-match'else{'observed_order'}
 for q in cs:
  exact(q,('id','args','expected','relations'));i=q['id'];need(ident(i)and i not in seen and type(q['args'])is dict and set(q['args'])==set(args_spec)and all(typed_value(q['args'][k],v)for k,v in args_spec.items()),'E_TYPE','explicit independent case input must match checked root ports/types')
  seen.add(i);ih=sha(q['args']);need(ih not in inputs,'E_INPUT','same input must have a unique independent expectation');inputs.add(ih)
  expected=q['expected'];need(type(expected)is dict and set(expected)==set(selected),'E_INPUT','explicit human expectation required for every channel')
  obs={};occ={}
  for cid,rr in expected.items():
   ch=selected[cid];need(type(rr)is list and len(rr)<=32 and (len(rr)==1 if ch['cardinality']=='one'else True) and all(typed_value(v,ch['expected_type'])for v in rr),'E_TYPE','explicit expected occurrence sequence type/cardinality differs')
   obs[cid]=[]
   for k,v in enumerate(rr):
    oi=f'{cid}:{k}';occ[oi]=(cid,k);obs[cid].append({'id':oi,'role_id':'role-'+cid,'value':v,'value_sha256':sha(v)})
  rel=q['relations'];need(type(rel)is list and len(rel)<=64,'E_RESOURCE','bounded explicit relations');edges=[];pairs=set()
  for z in rel:
   exact(z,('from_channel','from_index','to_channel','to_index','kind'));need(type(z['from_index'])is int and type(z['to_index'])is int,'E_INPUT','explicit occurrence index')
   a=f"{z['from_channel']}:{z['from_index']}";b=f"{z['to_channel']}:{z['to_index']}";k=z['kind']
   need(a in occ and b in occ and a!=b and k in allowed and (a,b,k)not in pairs,'E_SCHEMA','explicit valid distinct goal occurrence relation')
   if mode=='typed-match':
    ca,ia=occ[a];cb,ib=occ[b]
    need(canon(expected[ca][ia])==canon(expected[cb][ib]) and selected[ca]['expected_type']==selected[cb]['expected_type'],'E_SCHEMA','typed provenance relation must expect same exact selected payload value/type')
   pairs.add((a,b,k));edges.append({'from':a,'to':b,'kind':k})
  cycle([(z['from'],z['to'])for z in edges]+[(f'{cid}:{i}',f'{cid}:{i+1}')for cid,rr in expected.items()for i in range(len(rr)-1)],occ)
  out.append({'id':i,'input_sha256':ih,'observations':obs,'edges':edges})
 doc={'schema':'bind.target-flow-draft-v1','id':head['target_id'],'root_def_id':cat['root_def_id'],'interface':None,'channels':channels,'nodes':nodes,'edges':[],'cases':out}
 authority_validator(mode,doc);return doc
def delta(old,new):
 need(all(old[k]==new[k]for k in ('schema','id','root_def_id','interface')),'E_SCOPE','existing draft root/interface cannot silently change')
 changes=[]
 for sec in ('channels','nodes','edges','cases'):
  a={z['id']:z for z in old[sec]};b={z['id']:z for z in new[sec]}
  for k in sorted(set(a)|set(b)):
   if a.get(k)!=b.get(k):changes.append({'section':sec,'id':k,'value':b.get(k)})
 need(0<len(changes)<=64,'E_EDIT','explicit nonempty bounded stable draft delta required')
 return changes
def same_profile(mode,doc):
 fields=('typed_match_leaf','runtime_leaf')if mode=='typed-match'else('runtime_leaf','typed_match_leaf')
 need(bool(doc.get('channels'))and all(fields[0]in c and fields[1]not in c for c in doc['channels']),'E_SCOPE','existing independent target profile cannot be implicitly converted')
 authority_validator(mode,doc)
def preview(cat,form,store,cli):
 head=goal_call(cli,['view','--store',store,'--head']);doc=compose(cat,form,head);dp=form['draft_pin'];changes=None
 if head['approved_revision']:
  approved=goal_call(cli,['view','--store',store,'--approved','--revision',head['approved_revision']]);need(approved['pin']==head,'E_STALE','approved goal head changed');same_profile(cat['profile'],approved['payload'])
 if dp is not None:
  need(type(dp)is dict and type(dp.get('draft_id'))is str,'E_INPUT','exact existing draft pin required')
  old=goal_call(cli,['view','--store',store,'--draft',dp['draft_id']]);need(old['pin']==dp and old['status']=='draft'and dp['store_id']==head['store_id']and dp['base_approved_revision']==head['approved_revision']and dp['base_approved_sha256']==head['approved_sha256'],'E_STALE','existing goal draft pin or approved base changed')
  same_profile(cat['profile'],old['payload']);changes=delta(old['payload'],doc)
 v={'schema':'bind.standard-goal-wizard-preview-v1','program':cat['program'],'goal_head':head,'profile':cat['profile'],'document':doc,'document_sha256':sha(doc),'form_sha256':sha(form),'draft_pin':dp,'delta':changes,'status':'VALIDATED_UNAPPROVED_TARGET','execution_performed':False,'approval_granted':False}
 v['preview_sha256']=sha(v);return v
def draft_save(cat,form,store,cli,expected,out):
 v=preview(cat,form,store,cli);need(v['preview_sha256']==expected,'E_STALE','exact independently reviewed wizard preview changed')
 flag='--typed-match-profile'if cat['profile']=='typed-match'else'--leaf-profile'
 if v['draft_pin']is None:
  p=save(out/'document.json',v['document']);pin=goal_call(cli,['draft','--store',store,'--document',p,flag])
 else:
  pp=save(out/'old-draft-pin.json',v['draft_pin']);dp=save(out/'delta.json',v['delta']);pin=goal_call(cli,['bind','--store',store,'--pin',pp,'--delta',dp,flag])
 head=goal_call(cli,['view','--store',store,'--head']);actual=goal_call(cli,['view','--store',store,'--draft',pin['draft_id']]);need(head==v['goal_head']and actual['pin']==pin and actual['payload']==v['document']and actual['status']=='draft','E_STALE','independent draft or approved head differs from exact preview')
 return {'ok':True,'program':cat['program'],'draft_pin':pin,'approved_head':head,'document_sha256':v['document_sha256'],'approval_granted':False,'status':'DRAFT_SAVED'}

def render_target(out,doc):
 # Target-only graph: no actual evidence or approved state is claimed.
 import subprocess,tempfile
 lines=['digraph Goal {','rankdir=LR;','node [shape=box style=rounded];','labelloc=t; label="未批准的独立目标 / 未执行";']
 def q(s):return json.dumps(str(s),ensure_ascii=False)
 for k,case in enumerate(doc['cases']):
  lines.append('subgraph cluster_'+str(k)+' {label='+q(case['id'])+';')
  occurrences={}
  for cid,rr in case['observations'].items():
   for j,v in enumerate(rr):
    n=f'n{k}_{len(occurrences)}';occurrences[v['id']]=n
    lines.append(n+' [label='+q(cid+' · '+json.dumps(v['value'],ensure_ascii=False))+'; color="#64748b"];')
  for z in case['edges']:lines.append(occurrences[z['from']]+' -> '+occurrences[z['to']]+' [label='+q(z['kind'])+'; color="#64748b"];')
  lines.append('}')
 lines.append('}')
 dp=out/'target-draft.dot';sp=out/'target-draft.svg';dp.write_text('\n'.join(lines)+'\n',encoding='utf8')
 with tempfile.TemporaryDirectory(prefix='goal-wizard-font-')as cache:
  a=subprocess.run(['dot','-Tsvg',str(dp),'-o',str(sp)],capture_output=True,timeout=20,env={**os.environ,'XDG_CACHE_HOME':cache})
 need(a.returncode==0 and sp.is_file(),'E_RENDER','target-only SVG unavailable');return {'target_draft_svg':str(sp),'target_draft_svg_sha256':raw(sp)}
def branch_actual(t,path,args,target,limit):
 path.mkdir();sp,ip,ir,h,core,trace,rev=(t[k]for k in ('sp','ip','ir','h','core','trace','rev'))
 root=next(f['id']for f in ir['functions']if f['index']==ir['entry']);base=['--args',canon(args).decode(),'--revision',rev,'--budget',1000000];res=[]
 for tag,co,flag in [('fixed',core,[]),('trace',trace,['--typed-match-flow-trace','--trace-limit',limit])]:
  for kind,f,key,d in [('source',sp,'--expect-source-sha',sha(t['doc'])),('ir',ip,'--expect-ir-sha',h)]:
   v,rc=prior.command(path,tag+'-actual-'+kind,[co,'run'if kind=='source'else'run-ir',f,key,d,*base,*flag])
   if rc or not v or not v.get('ok'):return {'status':'unknown','reason':'actual source/IR not admitted'}
   need(v['checked_ir_sha256']==h and v['entry']==root and v['revision']==rev,'E_PIN','actual branch evidence differs')
   res.append(v)
 need(all(prior.outcome(x)==prior.outcome(res[0])for x in res)and res[2]['trace']['events']==res[3]['trace']['events'],'E_EVIDENCE','actual four executions differ')
 journals=[];reports=[]
 for k,f,d,v in [('source',sp,sha(t['doc']),res[2]),('checked-ir',ip,h,res[3])]:
  j=ev.jmake({'core_sha256':raw(trace),'kind':k,'canonical_sha256':d,'raw_sha256':raw(f),'revision':rev},root,args,v,limit)
  g=ev.Evidence(j,ir).report();save(path/(k+'-journal.json'),j);save(path/(k+'-causal.json'),g);journals.append(j);reports.append(g)
 if any(g['status']!='verified_complete'for g in reports):return {'status':'unknown','reason':'bounded selected branch evidence incomplete'}
 cases=[c for c in target['cases']if c['input_sha256']==sha(args)]
 if len(cases)!=1:return {'status':'unknown','reason':'no unique independently approved exact input'}
 case=cases[0];events=res[2]['trace']['events'];fn={z['id']:z for z in ir['functions']};rows=[];mapped={};status=[]
 from goal_leaf_profile import selector
 for ch in target['channels']:
  s=selector(ch);k=s['kind'];a=[];f=fn[s['def_id']]
  if k=='branch_condition':
   matches=[i for i in f['code']if i['op']=='jump_false'and i['path']==s['source_path']];need(len(matches)==1,'E_SCOPE','approved branch target no longer exact')
   i=matches[0]
   for z in events:
    if z['kind']=='branch'and z['definition']==s['def_id']and z['path']==s['source_path']and z['pc']==i['pc']:
     need(type(z['condition'])is bool and z['successor_pc']==(i['pc']+1 if z['condition']else i['a']),'E_EVIDENCE','actual checked branch successor differs')
     a.append({'seq':z['seq'],'context':z['context'],'value':z['condition'],'pc':z['pc'],'kind':'branch'})
  elif k=='return_value':
   need(s['def_id']==root and s['exit']=='value'and f['exits']==['value'],'E_SCOPE','branch wizard exact ordinary root return only')
   selected={tuple(p):ty for p,ty in fields_of(f['returns'])if type(ty)is str}
   need(tuple(s['value_path'])in selected,'E_SCOPE','exact approved scalar root/record leaf no longer present')
   for z in events:
    if z['kind']=='return'and z['definition']==root and z['context']==z['root_context']and z['exit']=='value':
     try:
      outline=z['value'];ty=f['returns']
      for field in s['value_path']:
       # Only a checked record field is selected; unrelated list/map outline
       # completeness is never substituted for the exact selected scalar.
       if set(ty)!={'record'}or field not in ty['record']or set(outline)!={'kind','complete','field_count','fields'}or outline['kind']!='record'or type(outline['complete']) is not bool or outline['field_count']!=len(ty['record'])or set(outline['fields'])!=set(ty['record']):raise ValueError('selected record outline incomplete')
       outline=outline['fields'][field];ty=ty['record'][field]
      leaf=ev.value(outline,ty)
     except (ValueError,TypeError,KeyError):return {'status':'unknown','reason':'root selected value omitted'}
     need(typed_value(leaf,selected[tuple(s['value_path'])])and leaf==at(res[0]['value'],s['value_path']),'E_EVIDENCE','root observed selected return differs from checked actual value')
     a.append({'seq':z['seq'],'context':z['context'],'value':leaf,'pc':z['pc'],'kind':'return'})
  else:raise Error('E_SCOPE','branch wizard does not mix typed payload and runtime selector profiles')
  exp=case['observations'][ch['id']]
  if len(a)!=len(exp):st='conflict'
  else:
   st='observed_match'if all(z['value']==w['value']for z,w in zip(a,exp))else'conflict'
   for z,w in zip(a,exp):
    if z['value']==w['value']:mapped[w['id']]=z
  status.append(st);rows.append({'channel':ch['id'],'status':st,'expected':exp,'actual':a})
 relations=[]
 for z in case['edges']:
  need(z['kind']=='observed_order','E_SCOPE','branch wizard observed order only; no causal claim')
  a,b=mapped.get(z['from']),mapped.get(z['to'])
  if not a or not b or a['context']!=b['context']:st='unknown'
  else:st='observed_match'if a['seq']<b['seq']else'conflict'
  status.append(st);relations.append({**z,'status':st,'scope':'same actual activation observed order, not causal lineage'})
 result={'schema':'bind.standard-branch-goal-observation-v1','status':'conflict'if'conflict'in status else'observed_match'if all(s=='observed_match'for s in status)else'unknown','case_id':case['id'],'root':root,'actual_value':res[0]['value'],'actual_steps':res[0]['steps'],'observations':rows,'relations':relations,'actual_source_ir_agreement':True,'scope':'actual exact branch conditions and scalar root/record leaf, observed order only'}
 save(path/'branch-goal-alignment.json',result);return result
def verify_origin(ws,cat,approved,receipt,receipt_sha,cli,out):
 # The independent GoalStore approval remains the business authority.
 # Explicit preview evidence binds its unchanged payload to the authoring
 # program. For a newer graph revision, verify every selected endpoint
 # against its original accepted historical catalog and current exact
 # stable identity; never rewrite a positional selector silently.
 need(receipt is not None and raw(receipt)==receipt_sha,'E_PIN','explicit exact graph goal authoring preview receipt required')
 x=read(receipt);need(x.get('schema')=='bind.standard-goal-wizard-preview-v1'and x.get('status')=='VALIDATED_UNAPPROVED_TARGET'and x.get('execution_performed') is False and x.get('approval_granted') is False,'E_SCOPE','exact independent authoring preview receipt')
 need(x['preview_sha256']==sha({k:v for k,v in x.items()if k!='preview_sha256'})and x['document_sha256']==sha(x['document'])==sha(approved['payload'])and x['document']==approved['payload']and x['profile']==cat['profile']and x['goal_head']['store_id']==approved['pin']['store_id'],'E_PIN','authoring receipt does not bind independently approved payload/profile/Store')
 origin=x['program'];current=cat['program'];need(origin['store_id']==current['store_id']and origin['revision']<=current['revision'],'E_STALE','authoring receipt does not bind this graph project/history')
 if origin==current:old=cat
 else:
  op=out/'origin-catalog';op.mkdir()
  hist=ws.read(origin,True);old,_=catalog(ws,origin,hist,cat['profile'],op,cli);save(op/'catalog.json',old)
 field='typed_match_leaf'if cat['profile']=='typed-match'else'runtime_leaf'
 rows=[]
 for ch in approved['payload']['channels']:
  sel=ch[field]
  former=[c for c in old['choices']if c['selector']==sel];new=[c for c in cat['choices']if c['selector']==sel]
  need(len(former)==len(new)==1 and former[0]==new[0],'E_STALE','approved selected graph endpoint identity/location changed; independently rebind goal, do not silently reinterpret')
  rows.append({'channel_id':ch['id'],'choice_id':new[0]['choice_id'],'node_id':new[0].get('node_id'),'canonical_port_id':new[0].get('canonical_port_id'),'pc':new[0].get('pc')})
 v={'origin_program':origin,'current_program':current,'preview_raw_sha256':receipt_sha,'approved_target_sha256':approved['pin']['approved_sha256'],'selected_endpoints':rows,'scope':'read-only comparison of original/current actual checked endpoint choices; no implicit goal migration or approval'}
 save(out/'graph-goal-origin-binding.json',v);return v

def align_existing(cat,t,form,store,cli,out,limit,ws=None,receipt=None,receipt_sha=None):
 exact(form,('revision','approved_sha256','args'));need(1<=limit<=16384,'E_RESOURCE','bounded actual trace')
 head=goal_call(cli,['view','--store',store,'--head']);x=goal_call(cli,['view','--store',store,'--approved','--revision',form['revision']])
 need(x['pin']==head and head['approved_sha256']==form['approved_sha256']==sha(x['object']),'E_STALE','exact current independent approved goal pin required')
 doc=x['object'];same_profile(cat['profile'],x['payload']);need(doc['root_def_id']==cat['root_def_id'],'E_SCOPE','approved goal root differs')
 before=raw(store)
 if ws is not None and ordinary.allowed(ws.c)==ordinary.GRAPH:verify_origin(ws,cat,x,receipt,receipt_sha,cli,out)
 if cat['profile']=='typed-match':
  row,_=flow.actual(t,out/'actual',form['args'],doc,limit)
 else:row=branch_actual(t,out/'actual',form['args'],doc,limit)
 need(raw(store)==before,'E_STALE','approved goal changed during read-only alignment')
 return {'ok':True,'program':cat['program'],'approved_head':head,'alignment':row,'approval_granted':False}
def invoke(a,Workspace,exact_config,read_json,cli):
 if a.profile=='direct-parent-context':
  f=Path(__file__).resolve().parent/'standard_direct_context_observer.py'
  need(raw(f)==CONTEXT_OBSERVER_SHA,'E_ENGINE','exact ordinary context observer adapter')
  import standard_direct_context_observer as context
  need(Path(context.__file__).resolve()==f and raw(f)==CONTEXT_OBSERVER_SHA,'E_ENGINE','exact imported context observer')
  return context.wizard_invoke(a,Workspace,exact_config,read_json,cli)
 cfg=exact_config(a.workspace);scope=ordinary.allowed(cfg)
 need((a.origin_preview is None)==(a.origin_preview_sha256 is None)and (a.origin_preview is None or a.action=='align'),'E_INPUT','explicit paired origin preview receipt only for alignment')
 if scope==ordinary.GRAPH and a.action=='align':need(a.origin_preview is not None,'E_PIN','graph alignment requires exact original authoring preview receipt')
 pin=read_json(a.pin);store=a.store.resolve();need(store.is_file()and store.stat().st_size<=64*1024*1024,'E_INPUT','explicit existing local independent GoalStore only')
 if a.action=='serve':
  from standard_goal_wizard_server import serve
  return serve(a,Workspace,exact_config,read_json,cli)
 need(a.output and not a.output.exists(),'E_OUTPUT','new explicit evidence directory');a.output.mkdir()
 ws=Workspace(cfg,write=False)
 try:
  snap=ws.read(pin);cat,t=catalog(ws,pin,snap,a.profile,a.output,cli);save(a.output/'catalog.json',cat)
  if a.action=='catalog':v={'ok':True,'catalog':cat,'catalog_sha256':sha(cat),'goal_head':goal_call(cli,['view','--store',store,'--head']),'execution_performed':False,'approval_granted':False}
  elif a.action=='preview':
   x=preview(cat,form_file(a),store,cli);save(a.output/'preview.json',x);v={'ok':True,**x,**render_target(a.output,x['document'])}
  elif a.action=='draft':
   need(a.allow_draft_save,'E_READONLY','explicit local draft-save permission required');v=draft_save(cat,form_file(a),store,cli,a.preview_sha256,a.output)
  else:v=align_existing(cat,t,form_file(a),store,cli,a.output,a.trace_limit,ws,a.origin_preview,a.origin_preview_sha256)
  need(ws.read(pin)==snap,'E_STALE','accepted program changed during wizard')
  save(a.output/'receipt.json',v);return v,0
 finally:ws.close()
