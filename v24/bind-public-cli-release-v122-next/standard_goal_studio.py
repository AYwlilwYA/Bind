"""Actual approved goal workflow forms over the canonical standard Project.
No browser-supplied goal paths, input args, hashes, publication or host grant.
"""
import copy,subprocess,tempfile,re
from pathlib import Path
PROFILE='standard-0.1-workbench-direct-large'
SCHEMA='bind.standard-goal-workflow-v1'
def path_text(f,p):return '$/defs/'+f+'/'+'/'.join(str(k).replace('~','~0').replace('/','~1')for k in p)
def at(x,p):
 for k in p:x=x[k]
 return x
class Workbench:
 def __init__(self,s,args,u):
  self.s=s;self.u=u;self.catalog=None;self.repair=None;self.stores={}
  need=u.need
  flags=(args.standard_goal_ui_catalog,args.standard_goal_ui_catalog_sha256,args.standard_goal_ui_repair_catalog,args.standard_goal_ui_repair_sha256,args.standard_goal_ui_evidence)
  if not args.allow_standard_goal_workflow:
   need(not any(flags),'明确本机启用标准目标工作台','E_READONLY');return
  need(s.workspace and s.workspace_kind=='flat'and s.workspace_edit_profile==PROFILE and not s.navigation_only and s.historical_pin is None and not s.allow_goal_edit and not s.goal_store,'标准目标仅当前直接PortID权威，不混用旧审批编辑/历史/只读导航','E_SCOPE')
  need(all(flags),'需要本机固定原批准输入/任务目录及证据目录','E_INPUT')
  self.catalog_path=Path(flags[0]).resolve();self.repair_path=Path(flags[2]).resolve();self.catalog_sha=flags[1];self.repair_sha=flags[3];self.directory=Path(flags[4]).resolve()
  need(self.directory.is_dir(),'明确本机已经存在证据目录','E_INPUT')
  self.catalog=self.load(self.catalog_path,self.catalog_sha,'coverage')
  self.repair=self.load(self.repair_path,self.repair_sha,'repair')
  need(len(self.catalog['goals'])<=8 and len(self.repair['goals'])<=8,'有限原批准案例','E_RESOURCE')
  for request in (self.catalog,self.repair):
   ids=set()
   for g in request['goals']:
    need(type(g)is dict and set(g)=={'id','store','revision','approved_sha256','args'}and type(g['id'])is str and g['id'] and g['id']not in ids and type(g['revision'])is int and g['revision']>0 and type(g['args'])is dict,'明确原独立案例输入','E_INPUT');ids.add(g['id'])
    p=Path(g['store']);need(p.is_absolute()and p.is_file()and p.stat().st_size<=64*1024*1024 and bool(re.fullmatch('[0-9a-f]{64}',g['approved_sha256'])),'明确本机原批准目标库','E_PIN')
    key=(str(p),g['revision'],g['approved_sha256']);v=self.stores.get(key)
    if v is None:
     h=u.rawsha(p);v={'raw_sha256':h,'target':self.view(g)}
     need(u.rawsha(p)==h,'原目标库读取期间变化','E_STALE');self.stores[key]=v
    need(sum(c['input_sha256']==u.digest(g['args'])for c in v['target']['cases'])==1,'原批准目标没有唯一明确输入，不能猜','E_SCOPE')
  self.validate_catalog()
 def enabled(self):return self.catalog is not None
 def load(self,path,h,action):
  u=self.u;u.need(type(h)is str and bool(re.fullmatch('[0-9a-f]{64}',h))and path.is_file()and path.stat().st_size<=1024*1024 and u.rawsha(path)==h,'本机原输入任务目录SHA不符','E_PIN')
  x=u.read_json(path,1024*1024);u.need(x.get('schema')==SCHEMA and x.get('action')==action and type(x.get('goals'))is list and 1<=len(x['goals'])<=8,'明确既有真实标准目标工作流任务','E_INPUT')
  if action=='coverage':u.need(set(x)=={'schema','action','goals','coverage_request'},'明确原覆盖任务','E_INPUT')
  else:u.need(set(x)=={'schema','action','goals','node_id','old_node_sha','allowed_values'},'明确既有修复任务，只读取原目标案例','E_INPUT')
  return x
 def cli(self,args,timeout=45,max_bytes=16*1024*1024):
  u=self.u;u.need(u.rawsha(u.cli)==u.cli_sha,'公开CLI精确版本变化','E_ENGINE')
  try:r=subprocess.run([str(u.cli),*map(str,args)],capture_output=True,timeout=timeout)
  except subprocess.TimeoutExpired:raise u.error('E_TIMEOUT','实际标准目标工作流超时')
  u.need(u.rawsha(u.cli)==u.cli_sha and len(r.stdout)<=max_bytes,'实际CLI回执或身份不符','E_ENGINE')
  x=u.parse_json(r.stdout);u.need(isinstance(x,dict)and type(x.get('ok'))is bool,'实际CLI回执不符','E_ENGINE')
  if r.returncode or not x['ok']:raise u.error(x.get('code','E_CLI'),x.get('error',x.get('message','实际标准CLI拒绝')))
  return x
 def view(self,g):
  base=['goal','view','--store',g['store']];h=self.cli([*base,'--head'])['value'];v=self.cli([*base,'--approved','--revision',g['revision']])['value']
  self.u.need(h==v['pin'] and h['approved_revision']==g['revision'] and h['approved_sha256']==g['approved_sha256']==self.u.digest(v['object']),'必须是当前独立批准原目标，不读取未批准草案','E_PIN')
  return v['object']
 def target(self,g):return self.stores[(g['store'],g['revision'],g['approved_sha256'])]['target']
 def validate_catalog(self):
  u=self.u;q=self.catalog['coverage_request'];gs=self.catalog['goals'];u.need(type(q)is dict and type(q.get('approved_inputs'))is list and type(q.get('objectives'))is list and 1<=len(q['objectives'])<=8,'原已批准输入目录和有限目标集','E_INPUT')
  u.need({u.digest(x['args'])for x in q['approved_inputs']}=={u.digest(g['args'])for g in gs}and len(q['approved_inputs'])==len(gs),'原目录与明确批准案例不一致','E_PIN')
  g=gs[0];u.need(all((v['store'],v['revision'],v['approved_sha256'])==(g['store'],g['revision'],g['approved_sha256'])for v in gs),'原覆盖目录只对应一个独立批准目标库','E_SCOPE')
  ids=[x['id']for x in q['objectives']];u.need(len(set(ids))==len(ids)and all(type(x)is str and x for x in ids),'明确原目标项ID','E_INPUT')
 def verify(self,pin):
  u=self.u;u.need(self.enabled(),'本机未授权标准目标工作流','E_READONLY');u.pin_exact(pin)
  u.need(u.rawsha(self.catalog_path)==self.catalog_sha and u.rawsha(self.repair_path)==self.repair_sha,'本机固定原目录变化','E_STALE')
  for (p,rev,h),v in self.stores.items():
   u.need(u.rawsha(p)==v['raw_sha256']and self.view({'store':p,'revision':rev,'approved_sha256':h})==v['target'],'原独立批准目标库改变','E_STALE')
  x=self.s.cli('check',pin);u.need(x['program']==pin,'当前程序身份不符','E_PIN');root=x['core']['entry']
  u.need(all(v['target']['root_def_id']==root for v in self.stores.values()),'当前程序入口与原独立目标不一致','E_SCOPE')
  return root
 def info(self,pin,root):
  u=self.u
  def show(g):
   t=self.target(g);return {'id':g['id'],'root_def_id':t['root_def_id'],'approved_revision':g['revision'],'approved_sha256':g['approved_sha256'],'input_sha256':u.digest(g['args']),'input_text':u.canonical(g['args']).decode()[:2048],'hash_verified':True}
  return {'ok':True,'program':pin,'root':root,'coverage_cases':[show(g)for g in self.catalog['goals']],'repair_cases':[show(g)for g in self.repair['goals']],'objectives':[{'id':v['id'],'steps':len(v['target']),'sites':[{'def_id':x['def_id'],'kind':x['kind'],'value':x['value']}for x in v['target'][:24]]}for v in self.catalog['coverage_request']['objectives']],'scope':'本机固定原独立目标、原输入与已接受程序；仅真实预测/证据/提案，不提交'}
 def query(self,pin,rel,**kw):return self.s.query(pin,{'relation':rel,'max_bytes':65536,**kw})
 def suggestions(self,f,path,key):
  want=path_text(f,path);found={key:{'value':key,'sources':['当前实际字段']}}
  for g in self.repair['goals']:
   t=self.target(g);channels={c['id']:c for c in t['channels']}
   for case in t['cases']:
    if case['input_sha256']!=self.u.digest(g['args']):continue
    obs={o['id']:cid for cid,rows in case['observations'].items()for o in rows}
    for e in case['edges']:
     if e['kind']not in ('typed_return_to_port','typed_match_to_port'):continue
     a=channels[obs[e['from']]].get('typed_match_leaf',{});b=channels[obs[e['to']]].get('typed_match_leaf',{})
     pref=b.get('source_path');vp=a.get('value_path')
     if b.get('caller_def_id')==f and type(pref)is str and want.startswith(pref+'/') and type(vp)is list and len(vp)==1 and type(vp[0])is str:
      v=found.setdefault(vp[0],{'value':vp[0],'sources':[]});s='独立目标 '+g['id']+' · '+e['kind']
      if s not in v['sources']:v['sources'].append(s)
  return list(found.values())[:12]
 def keys(self,pin,f):
  u=self.u;u.need(type(f)is str and 1<=len(f)<=512,'精确DefID')
  obj=self.query(pin,'standard-definition',definition_id=f)['source_object'];page=self.query(pin,'node-list',definition_id=f);ns=page['nodes'];keys=[]
  for n in ns:
   p=n['path']
   if n['kind']!='expr'or len(p)<2 or p[-2:]!=['args',1]:continue
   v=at(obj,p);parent=at(obj,p[:-2])
   if v.get('op')!='const'or type(v.get('value'))is not str or parent.get('op')!='prim'or parent.get('name')!='get':continue
   u.need(u.digest(v)==n['node_sha'],'实际稳定字段哈希不符','E_PIN')
   keys.append({'definition_id':f,'node_id':n['node_id'],'node_sha':n['node_sha'],'path':p,'current':v['value'],'candidates':self.suggestions(f,p,v['value'])})
  return {'ok':True,'program':pin,'keys':keys[:48],'omitted':max(0,len(keys)-48),'unscanned_nodes':max(0,page.get('total',len(ns))-len(ns)),'scope':'实际get字段键；候选来自独立目标关系/当前字段，不猜正确意图'}
 def actual_flow(self,pin,out,row,transport,node_cache):
  u=self.u;cid=row['case_id'];u.need(type(cid)is str and bool(re.fullmatch('[A-Za-z0-9._-]{1,96}',cid)),'有界真实案例ID','E_PIN')
  j=u.read_json(out/('standard-'+cid)/'source-journal.json',8*1024*1024);z=dict(j);h=z.pop('journal_sha256')
  a=j['actual'];tr=a['trace'];u.need(h==u.digest(z)==row['actual']['alignment']['journal_sha256']and j['actual_sha256']==u.digest(a)and a['checked_ir_sha256']==transport['actual_checked_ir_sha256']and a['revision']==pin['revision'],'实际源事件和绑定程序身份不一致','E_PIN')
  seqs=[]
  for e in tr['events']:
   if e.get('kind')not in ('branch','match'):continue
   f=e['definition']
   if f not in node_cache and len(node_cache)<12:
    try:
     page=self.query(pin,'node-list',definition_id=f);node_cache[f]={path_text(f,n['path']):n['node_id']for n in page['nodes']}
    except Exception as ex:
     if not hasattr(ex,'code')or ex.code not in ('E_REFERENCE','E_REF','E_SCOPE','E_BUDGET'):raise
     node_cache[f]={}
   nid=node_cache.get(f,{}).get(e['path'])
   seqs.append({'seq':e['seq'],'kind':e['kind'],'definition_id':f,'node_id':nid,'pc':e['pc'],'value':e['condition']if e['kind']=='branch'else e['case'],'identity_scope':'exact_current_stable_node'if nid else 'derived_or_unmapped_checked_site'})
  return {'ordered_actual_decisions':seqs[:64],'omitted_decisions':max(0,len(seqs)-64),'event_stream_complete':tr.get('event_stream_complete') is True,'journal_sha256':h,'actual_path_verified':row['accepted_revision_path_verified'],'scope':'实际事件顺序；派生帮助函数无用户稳定节点时标明未映射，不把预测冒充观察'}
 def run(self,pin,body):
  u=self.u;a=body['action']
  if a=='coverage':
   u.need(set(body)=={'pin','action','objective_ids','max_actual_inputs','trace_limit'},'明确覆盖任务字段')
   ids=body['objective_ids'];q=copy.deepcopy(self.catalog['coverage_request']);known={x['id']for x in q['objectives']}
   u.need(type(ids)is list and 1<=len(ids)<=8 and all(type(x)is str and x in known for x in ids)and len(set(ids))==len(ids),'只选择本机固定目标项','E_REF')
   q['objectives']=[x for x in q['objectives']if x['id']in ids];req={'schema':SCHEMA,'action':'coverage','goals':self.catalog['goals'],'coverage_request':q}
   budget=body['max_actual_inputs'];u.need(type(budget)is int and 1<=budget<=8,'有界实际输入数','E_RESOURCE')
   extra=['--max-actual-inputs',str(budget)]
  else:
   u.need(set(body)=={'pin','action','node_id','old_node_sha','allowed_fields','trace_limit'},'明确修复任务字段')
   node=self.query(pin,'node',node_id=body['node_id'])['node'];u.need(node['node_sha']==body['old_node_sha'],'明确实际旧字段哈希变化','E_STALE')
   ks=self.keys(pin,node['definition_id']);u.need(any(k['node_id']==node['node_id']for k in ks['keys']),'只允许实际字段get键','E_SCOPE')
   vs=body['allowed_fields'];u.need(type(vs)is list and 1<=len(vs)<=6 and all(type(x)is str and 1<=len(x.encode())<=256 for x in vs)and len(set(vs))==len(vs),'明确有限字段候选','E_RESOURCE')
   req={'schema':SCHEMA,'action':'repair','goals':self.repair['goals'],'node_id':node['node_id'],'old_node_sha':node['node_sha'],'allowed_values':vs};extra=[]
  limit=body['trace_limit'];u.need(type(limit)is int and 1<=limit<=4096,'有界实际跟踪预算','E_RESOURCE')
  d=Path(tempfile.mkdtemp(prefix='standard-goal-',dir=self.directory));p=d/'pin.json';p.write_bytes(u.canonical(pin));rp=d/'request.json';rp.write_bytes(u.canonical(req));out=d/'evidence'
  x=self.cli(['standard-goal-workflow',*self.s.loc,'--pin',p,'--request',rp,'--request-sha256',u.rawsha(rp),'--output',out,'--trace-limit',str(limit),*extra],timeout=180)
  u.need(x['program']==pin and x['publication']=='NOT_PUBLISHED'and x['schema']==SCHEMA,'实际目标工作流身份/无提交边界不同','E_PIN')
  self.verify(pin)
  res={'ok':True,'program':pin,'action':a,'actual_status':x['status'],'publication':'NOT_PUBLISHED','report_sha256':u.rawsha(out/'standard-goal-workflow.json'),'scope':'实际检查源/IR和原独立目标；只读提案，未小提交'}
  if a=='coverage':
   p=u.read_json(out/'coverage/prediction.json',4*1024*1024);w=x['coverage'];u.need(p['checked_ir_sha256']==x['accepted_transport']['actual_checked_ir_sha256'],'预测冻结实际IR不一致','E_PIN')
   node_cache={}
   res.update(prediction_sha256=u.rawsha(out/'coverage/prediction.json'),matrix=[{'id':v['case_id'],'covers':v.get('predicted_covers',[]),'status':v.get('status','predicted')}for v in p['rows']],selection=w['selection'],verified_min=w.get('verified_selected_cover_size_at_predicted_minimum'),actuals=[{'id':v['case_id'],'predicted_covers':v['predicted_covers'],'actual_status':v['actual']['status'],'path_verified':v['accepted_revision_path_verified'],'actual_steps':v['actual'].get('actual_steps'),'relations':v['actual'].get('alignment',{}).get('relations',[])[:24],'flow':self.actual_flow(pin,out,v,x['accepted_transport'],node_cache)}for v in x['accepted_revision_actuals']])
  else:
   res.update(baseline=[{'goal_id':v['goal_id'],'status':v['status'],'actual_steps':v.get('actual_steps'),'relations':v.get('alignment',{}).get('relations',[])[:24]}for v in x['baseline']],anchors=[{k:r[k]for k in ('goal_id','node_id','actual_field','approved_field','actual_get_path')}for r in x['actual_conflict_anchors']],candidates=[{'value':r['value'],'status':r['status'],'error_code':r.get('error_code'),'actuals':[{'goal_id':v['goal_id'],'status':v['status'],'actual_steps':v.get('actual_steps')}for v in r.get('actual_cases',[])]}for r in x['candidates']],proposal=None)
   if x['proposal']:
    r=x['proposal'];res['proposal']={'value':r['value'],'edit':r['edit'],'candidate_source_sha256':r['candidate_source_sha256'],'preview_token':r['preview']['preview_token'],'gate_status':r['actual_gate']['status'],'message':'原独立目标+实际Gate通过的有限提案；尚未提交'}
  u.need(len(u.canonical(res))<=192*1024,'真实摘要超出上限','E_RESOURCE')
  return res
 def invoke(self,pin,body):
  u=self.u;a=body.get('action');root=self.verify(pin)
  if a=='info':
   u.need(set(body)=={'pin','action'},'明确只读信息');return self.info(pin,root)
  if a=='definitions':
   u.need(set(body)=={'pin','action','offset'} and type(body['offset'])is int and body['offset']>=0,'明确目录页')
   return self.query(pin,'standard-workbench-navigation',offset=body['offset'],limit=48)
  if a=='keys':
   u.need(set(body)=={'pin','action','definition_id'},'明确字段节点查询');return self.keys(pin,body['definition_id'])
  u.need(a in ('coverage','repair'),'仅只读实际目标与提案操作','E_READONLY');return self.run(pin,body)
