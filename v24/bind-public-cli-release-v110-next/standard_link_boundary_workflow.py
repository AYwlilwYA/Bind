"""Read-only finite product-carrier repair; exact checked epilogue, no new semantic rules."""
from pathlib import Path
import standard_goal_workflow as old
from typed_node_goal_repair import raw,save,read,command,outcome,FIXED
from experiments.object_view import sha,need
ROOT='Bind.Compiler@1::compile'; PROD='Bind.Compiler.Linker@1::link'; CONS='Bind.Compiler.Front@1::check'
MODES=('omit','always','conditional')

def register(subs):
 p=subs.add_parser('standard-link-boundary',help='read-only actual cross-module product boundary diagnosis')
 for k in ('workspace','pin','oracle','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--oracle-sha256',required=True);p.add_argument('--trace-limit',type=int,default=16384)
def fn(ir,name):return next(f for f in ir['functions'] if f['id']==name)
def require(b,msg):need(b,'E_EVIDENCE',msg)
def run(p,co,wire,ir,h,entry,args,rev,lim):
 p.mkdir();ap=save(p/'args.json',args);rs=[]
 for mode,fp,flag,pin in [('run',wire,'--expect-source-sha',raw(wire)),('run-ir',ir,'--expect-ir-sha',h)]:
  x,rc=command(p,mode,[co,mode,fp,flag,pin,'--entry',entry,'--args-file',ap,'--revision',rev,'--budget',15000000,'--trace-limit',lim])
  require(rc==0 and x and x['ok'] and x['entry']==entry,'actual run incomplete')
  rs.append(x)
 require(outcome(rs[0])==outcome(rs[1]) and {k:v for k,v in rs[0]['trace'].items() if k!='program'}=={k:v for k,v in rs[1]['trace'].items() if k!='program'} and rs[0]['checked_ir_sha256']==rs[1]['checked_ir_sha256'],'source/IR actual mismatch')
 return rs[0]
def transport(p,ws,src,lock):
 p.mkdir();w=save(p/'source.json',ws.impl.engine.lower(src))
 r,rc=command(p,'translate',[ws.impl.engine.core,'translate',w,'--expect-source-sha',raw(w)])
 require(rc==0 and r['ok'] and r['checked_ir_sha256']==sha(r['ir'])==lock['checked_ir_sha256'] and raw(w)==lock['transport_source_sha256'],'actual authority transport mismatch')
 i=save(p/'ir.json',r['ir']);return w,i,r['ir'],raw(i)
def unique(xs):
 require(len(xs)==1,'nonunique actual causal anchor');return xs[0]
def boundary(ir,x):
 es=x['trace']['events']
 a=unique([e for e in es if e['kind']=='activation' and e['definition']==PROD and e.get('callsite',{}).get('definition')==ROOT])
 b=unique([e for e in es if e['kind']=='return' and e['context']==a['context']])
 c=unique([e for e in es if e['kind']=='activation' and e['definition']==CONS and e.get('callsite',{}).get('definition')==ROOT])
 s=a['callsite']['pc'];t=c['callsite']['pc'];cc=fn(ir,ROOT)['code']
 require(b['parent_context']==c.get('parent_context')==a.get('parent_context') and b['seq']<c['seq'],'actual caller context differs')
 q=cc[s:t+1];ops=[u['op'] for u in q]
 require(ops==['call','bind','load','const','prim','jump_false','load','end','jump','load','bind','jump','jump','jump','load','call'],'unsupported caller dependency slice')
 require(q[0]['a']==fn(ir,PROD)['index'] and q[-1]['a']==fn(ir,CONS)['index'] and q[0]['b']==q[-1]['b']==1 and q[1]['a']==q[2]['a']==q[9]['a'] and q[10]['a']==q[14]['a'] and q[3]['literal']=='ok' and q[4]['primitive']=='has' and q[5]['a']==q[9]['pc'] and q[11]['a']==q[12]['pc'] and q[12]['a']==q[13]['pc'] and q[13]['a']==q[14]['pc'],'caller dependence not proved')
 e=unique([u for u in es if u['kind']=='branch' and u['definition']==ROOT and u['context']==b['parent_context'] and u['pc']==q[5]['pc'] and b['seq']<u['seq']<c['seq']])
 require(e['condition'] is False and e['successor_pc']==q[9]['pc'],'actual return path not witnessed')
 require(b['value']==c['inputs']['source'],'actual carrier projection differs')
 return {'producer_return':b,'consumer_activation':c,'caller_slice':q,'actual_branch':e,'whole_trace_complete':x['trace']['event_stream_complete']}
def epilogue(ir):
 f=fn(ir,PROD);c=f['code'];q=c[-20:]
 require([u['op'] for u in q]==['load','load','const','prim','const','record','bind','load','prim','const','prim','jump_false','load','const','load','prim','bind','jump','load','end'],'unsupported producer epilogue')
 require(q[2]['literal']=='name' and q[3]['primitive']=='get' and q[4]['literal']==1 and q[5]['literal']==['defs','entry','schema'] and q[5].get('type')=={'map':'any'} and q[6]['a']==q[12]['a']==q[16]['a']==q[18]['a'] and q[7]['a']==q[14]['a'] and q[8]['primitive']=='len' and q[9]['literal']==0 and q[10]['primitive']=='gt' and q[11]['a']==q[17]['a']==q[18]['pc'] and q[13]['literal']=='imports' and q[15]['primitive']=='put','producer epilogue fields/slots not proved')
 return q
def make(f,q,mode):
 names=f['locals'];ref=lambda i:{'op':'ref','id':names[i]};const=lambda v:{'op':'const','value':v};prim=lambda n,*a:{'op':'prim','name':n,'args':list(a)}
 r={'op':'record','fields':{'defs':ref(q[0]['a']),'entry':prim('get',ref(q[1]['a']),const('name')),'schema':const(1)}}
 r2={'op':'record','fields':{**r['fields'],'imports':ref(q[7]['a'])}}
 return r if mode=='omit' else r2 if mode=='always' else prim('select',prim('gt',prim('len',ref(q[7]['a'])),const(0)),r2,r)
def prediction(ir,other,observed,q):
 f=fn(ir,PROD);g=fn(other,PROD);start=q[18]['pc']
 require(f['code'][:start]==g['code'][:start] and all(fn(other,h['id'])==h for h in ir['functions'] if h['id']!=PROD),'candidate outside exact return tail')
 require(observed['trace']['event_stream_complete'],'complete original producer evidence required')
 v=observed['value'];require(v.get('type')=={'map':'any'} and set(v)=={'entries','type'},'actual map carrier required');d=v['entries']
 require(set(d) in ({'defs','entry','schema'},{'defs','entry','schema','imports'}) and d['schema']==1,'unexpected actual product')
 e=unique([e for e in observed['trace']['events'] if e['kind']=='branch' and e['definition']==PROD and e['pc']==q[11]['pc']])
 require(e['condition']==('imports'in d),'actual optional branch mismatch')
 # Project only checked read-only slots; root is intentionally partial and only get(name) admitted.
 env={q[0]['a']:d['defs'],q[1]['a']:{'name':d['entry']},q[7]['a']:d.get('imports',{})};stack=[]
 for ins in g['code'][start:]:
  op=ins['op']
  if op=='load':stack.append(env[ins['a']])
  elif op=='const':stack.append(ins['literal'])
  elif op in ('prim','record'):
   n=ins['b'] if op=='prim' else ins['a'];require(n>0 and len(stack)>=n,'unsupported tail stack');a=stack[-n:];del stack[-n:]
   if op=='record':
    require('type' not in ins and len(ins['literal'])==n,'ordinary record construction only');v=dict(zip(ins['literal'],a))
   else:
    k=ins['primitive']
    if k=='get':require(a[0]==env[q[1]['a']] and a[1]=='name','partial slot only admits exact get name');v=a[0][a[1]]
    elif k=='len':v=len(a[0])
    elif k=='gt':v=a[0]>a[1]
    elif k=='select':v=a[1] if a[0] else a[2]
    else:require(False,'unsupported tail primitive')
   stack.append(v)
  elif op=='end':require(len(stack)==1,'tail return stack');return {'kind':'record','hash':sha(stack[0])}
  else:require(False,'unsupported tail opcode')
 require(False,'missing end')
def invoke(a,Workspace,exact_config,read_json):
 req=read(a.oracle);rh=raw(a.oracle);need(rh==a.oracle_sha256 and req.get('schema')=='bind-link-boundary-oracle-v1' and req.get('modes')==list(MODES),'E_INPUT','exact independently supplied finite oracle')
 need(2<=len(req['cases'])<=6 and 1<=a.trace_limit<=16384,'E_RESOURCE','bounded oracle and trace');need(not a.output.exists(),'E_OUTPUT','new evidence directory')
 p=a.output;p.mkdir();cfg=exact_config(a.workspace);need(cfg.get('edit_profile')=='standard-0.1-workbench-direct-large','E_SCOPE','canonical direct pure standard only')
 ws=Workspace(cfg,write=False);pin=read_json(a.pin);snap=ws.read(pin);policy=ws.impl.policy.hash
 import standard_direct_large as direct, standard_large_project as base
 r={'status':'UNKNOWN','publication':'NOT_PUBLISHED','program':pin,'oracle_sha256':rh,'approved_policy_sha256':policy,'proposal':None}
 try:
  require(raw(direct.__file__)==old.DIRECT_ADAPTER and raw(base.__file__)==old.DIRECT_BASE_ADAPTER and raw(ws.impl.engine.core)==FIXED and getattr(ws.impl.policy,'execution',None)is None and policy==snap['approved_spec_sha'],'authority mismatch')
  v,_=direct.compat(snap);_,_,_,reg,pr=base.state(v)
  core=ws.impl.engine.core;rev=pin['revision'];w,i,ir,h=transport(p/'baseline',ws,snap['source'],old.expected_wire(snap));q=epilogue(ir);f=fn(ir,PROD)
  path=[int(k) if k.isdigit() else k for k in q[18]['path'].split('/')[3:]]
  node=unique([direct.query(snap,{'relation':'node','node_id':n,'max_bytes':8192})['node'] for n,z in reg['live'].items() if z.get('definition_id')==PROD and z.get('path')==path])
  obs={};r['anchor']=node;r['baseline']=[]
  for j,c in enumerate(req['cases']):
   cp=p/('case-'+str(j));cp.mkdir();ip=save(cp/'input.json',c['source']);ref,rc=command(cp,'independent-reference',[core,'check',ip,'--expect-source-sha',raw(ip)])
   require(rc==0 and ref['ok'] and ref['resolved_graph_sha256']==c['expected_graph_sha256'],'independent reference contract differs')
   x=run(cp/'original-link',core,w,i,h,PROD,{'source':c['source']},rev,a.trace_limit);require(sha(x['value']['entries'])==c['expected_graph_sha256'],'original payload not independent reference')
   obs[j]=x
   if c.get('compile'):
    z=run(cp/'original-root',core,w,i,h,ROOT,{'source':c['source'],'profile':'sync'},rev,a.trace_limit);r['baseline'].append({'case':j,'actual':z['value'],'causal':boundary(ir,z)})
  prepared=[];pred=[]
  for mode in MODES:
   cp=p/mode;cp.mkdir();edit={'op':'standard_replace_node_v1','node_id':node['node_id'],'old_node_sha':node['node_sha'],'value':make(f,q,mode)}
   b,prep,report=ws.impl.profile.plan(snap,edit);ws.impl.profile.require_ready(report,report['preview_token']);save(cp/'preview.json',report)
   nw,ni,nir,nh=transport(cp/'transport',ws,b,old.candidate_wire(prep))
   row={'mode':mode,'edit':edit,'predictions':[prediction(ir,nir,obs[j],q) for j in obs]};pred.append(row);prepared.append((cp,b,prep,report,nw,ni,nir,nh))
  lock=save(p/'prediction.json',pred);r['prediction_sha256']=raw(lock);r['candidates']=[]
  for row,(cp,b,prep,report,nw,ni,nir,nh) in zip(pred,prepared):
   tests=[]
   for j,c in enumerate(req['cases']):
    z=run(cp/('link-'+str(j)),core,nw,ni,nh,PROD,{'source':c['source']},rev+1,a.trace_limit)
    rt=unique([e for e in z['trace']['events'] if e['kind']=='return' and e['definition']==PROD and e.get('parent_context') is None])
    actual={'kind':rt['value']['kind'],'hash':sha(z['value'])};require(z['trace']['event_stream_complete'] and row['predictions'][j]==actual,'actual producer prediction mismatch')
    tests.append({'case':j,'actual':actual,'match':actual=={'kind':'record','hash':c['expected_graph_sha256']}})
   gt,_=ws.impl.profile.validate(snap,b,prep,report);save(cp/'gate.json',gt);require(gt['status']=='tested' and gt['spec_sha']==policy and gt['program_sha']==sha(b),'original independent policy gate failed')
   r['candidates'].append({**row,'tests':tests,'gate_status':gt['status'],'candidate_source_sha256':sha(b)})
  winners=[j for j,x in enumerate(r['candidates']) if all(t['match'] for t in x['tests'])]
  if len(winners)==1 and all(x['actual'].get('code')=='E_SCHEMA' for x in r['baseline']):
   k=winners[0];cp,b,prep,report,nw,ni,nir,nh=prepared[k];roots=[]
   for j,c in enumerate(req['cases']):
    if c.get('compile'):
     z=run(cp/('root-'+str(j)),core,nw,ni,nh,ROOT,{'source':c['source'],'profile':'sync'},rev+1,a.trace_limit)
     require(z['value'].get('ok') is True and z['value'].get('kind')=='cpp','actual full compiler result failed')
     roots.append({'case':j,'actual_result_sha256':sha(z['value']),'steps':z['steps'],'causal':boundary(nir,z)})
   r.update(status='VERIFIED_FINITE_LINK_BOUNDARY_DRAFT',proposal={**r['candidates'][k],'preview_token':report['preview_token'],'root_actuals':roots})
 except Exception as e:
  if not hasattr(e,'code'):raise
  r.update(status='UNKNOWN',reason=str(e),error_code=e.code,proposal=None)
 require(ws.read(pin)==snap and raw(a.oracle)==rh,'accepted source or oracle changed')
 save(p/'report.json',r);return r,0
