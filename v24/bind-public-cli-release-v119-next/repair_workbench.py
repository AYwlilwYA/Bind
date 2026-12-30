"""Read-only Studio adapter; every repair operation reexecutes public CLI at exact pin."""
from pathlib import Path
import json,subprocess,tempfile,re

class Workbench:
 def __init__(self,s,args,u):
  self.s=s;self.u=u;self.kind=s.workspace_edit_profile
  u.need(s.workspace and self.kind in ('typed-node-edit-v1','typed-bundle-node-edit-v1') and not s.historical_pin and not s.navigation_only,'修复台仅接明确稳定节点的当前权威','E_SCOPE')
  u.need(not args.allow_commit and not args.allow_goal_edit and not s.allow_note_edit and not s.notes_enabled and not args.goal_store and not s.symbolic_bundle_mode and not s.approved_catalog_mode,'修复台禁止发布/批准/其他工作台授权','E_SCOPE')
  u.need(not any(getattr(args,k,None) for k in ('guided_domain','guided_pin','guided_use_approved_goal','frame_observation','exploration_observation','repair_evidence','frame_repair_preview','compare_pins','checked_evidence','branch_evidence','trace_evidence','target_report')),'修复台不混用外部或历史证据','E_SCOPE')
  gp=getattr(args,'repair_goals',None);u.need(bool(gp)==(self.kind=='typed-node-edit-v1'),'结构修复需要明确本机批准目标输入目录；阈值只用工作区原Policy','E_SCOPE')
  self.goals=None;self.goal_file=None;self.goal_file_sha=None;self.goal_pins=[]
  if gp:
   self.goal_file=gp.resolve();self.goal_file_sha=u.rawsha(self.goal_file);self.goals=u.read_json(self.goal_file,65536)
   u.need(type(self.goals)is list and 1<=len(self.goals)<=4,'有界本机独立目标输入目录','E_SCOPE')
   for g in self.goals:
    u.need(type(g)is dict and set(g)=={'id','store','revision','approved_sha256','args'} and type(g['store']) is str,'明确本机目标与具体输入','E_INPUT')
    p=Path(g['store']);u.need(p.is_absolute() and p.is_file(),'明确本机目标路径','E_INPUT')
    self.goal_pins.append((p,u.rawsha(p)))
 def enabled(self):return self.s.allow_run
 def exact(self):
  u=self.u;u.need(u.rawsha(u.cli)==u.cli_sha,'冻结公开CLI已变化','E_ENGINE')
  if self.goal_file:
   u.need(u.rawsha(self.goal_file)==self.goal_file_sha and all(u.rawsha(p)==h for p,h in self.goal_pins),'本机独立批准目录已变化','E_STALE')
 def definition(self,pin,fid):
  u=self.u;u.need(type(fid)is str and 0<len(fid)<=512,'准确DefID')
  q=self.s.cli('read',pin,extra=['--id',fid,'--max-bytes','65536'])
  rows=q['query']['rows'];u.need(len(rows)==1 and rows[0]['id']==fid and rows[0].get('kind')=='definition' and 'source_object' in rows[0],'当前定义不可完整读取','E_SCOPE')
  return rows[0]['source_object']
 def node(self,pin,nid):
  self.u.need(type(nid)is str and re.fullmatch(r'N[1-9][0-9]{0,5}',nid),'明确稳定NodeID')
  q=self.s.query(pin,{'relation':'node','node_id':nid,'max_bytes':16384})
  self.u.need(q['program']==pin and q['node']['node_id']==nid,'节点pin不符','E_STALE');return q['node']
 def info(self,pin,fid):
  u=self.u;fn=self.definition(pin,fid);q=self.s.query(pin,{'relation':'node-list','definition_id':fid,'max_bytes':65536})
  u.need(q['program']==pin and q['next_cursor'] is None,'定义超过有界节点列表','E_RESOURCE')
  nodes=[]
  for n in q['nodes']:
   x=fn
   for k in n['path']:x=x[k]
   u.need(u.digest(x)==n['node_sha'],'真实节点摘要不符','E_PIN')
   role=None;label=''
   p=n['path']
   if self.kind=='typed-bundle-node-edit-v1':
    if n['kind']=='expr' and x.get('op')=='const' and type(x.get('value')) is int:
     role='threshold';label='整数常量 '+str(x['value'])
   else:
    if n['kind']=='expr' and len(p)==3 and p[0]=='body' and p[2]=='value' and x.get('op')=='ref' and fn['body'][p[1]]['op']=='match':role='match_input';label='match 输入 '+x['id']
    if n['kind']=='stmt' and len(p)==2 and p[0]=='body' and x.get('op')=='bind':role='donor';label='绑定 '+x['target']
   if role:nodes.append({'node_id':n['node_id'],'node_sha':n['node_sha'],'role':role,'label':label,'path':p,'value_text':str(x['value']) if role=='threshold' else None})
  return {'ok':True,'program':pin,'mode':'threshold'if self.kind=='typed-bundle-node-edit-v1'else'structural','definition_id':fid,'nodes':nodes,'ports':fn['params'],'goal_pins':[{'id':g['id'],'revision':g['revision'],'approved_sha256':g['approved_sha256']}for g in self.goals or []],'identity_registry_sha256':q['identity_registry_sha256'],'approval':'仅现有独立规则；无发布权限'}
 def integer(self,v):
  u=self.u;u.need(type(v)is str and re.fullmatch(r'0|-?[1-9][0-9]{0,18}',v),'十进制i64文本必须精确','E_INPUT');x=int(v)
  u.need(-(1<<63)<=x<(1<<63),'i64范围','E_INPUT');return x
 def run(self,pin,b):
  u=self.u;mode='threshold' if self.kind=='typed-bundle-node-edit-v1'else 'structural'
  common={'pin','node_id','old_node_sha','trace_limit'}
  u.need(set(b)==common|({'action','new_value','root_def_id','domain','threshold_min','threshold_max','max_steps','solver_ms'}if mode=='threshold'else{'allowed_binding_node_ids'}),'修复请求不能注入源/目标/路径/审批/提交','E_INPUT')
  n=self.node(pin,b['node_id']);u.need(n['node_sha']==b['old_node_sha'],'节点已变化','E_STALE')
  u.need(type(b['trace_limit'])is int and 1<=b['trace_limit']<=16384,'实际轨迹预算','E_RESOURCE')
  with tempfile.TemporaryDirectory(prefix='studio-real-repair-')as td:
   d=Path(td);pp=d/'pin.json';pp.write_bytes(u.canonical(pin));rp=d/'request.json';out=d/'actual'
   if mode=='threshold':
    u.need(b['action']in ('gap','repair') and n['kind']=='expr' and n['value'].get('op')=='const' and type(n['value'].get('value'))is int,'明确整数阈值节点','E_SCOPE')
    root=self.definition(pin,b['root_def_id']);ports=root['params'];u.need(type(b['domain'])is dict and set(b['domain'])==set(ports) and all(t=='i64'for t in ports.values()),'仅明确i64根输入范围','E_SCOPE')
    domain={}
    for k,v in b['domain'].items():
     u.need(type(v)is dict and set(v)=={'min','max'},'明确范围')
     lo,hi=self.integer(v['min']),self.integer(v['max']);u.need(lo<=hi,'范围顺序');domain[k]={'min':lo,'max':hi}
    gap={'schema':'bind.rule-coverage-gap-v1','stable_node_id':n['node_id'],'edit':{'op':'replace_bundle_i64_const_v1','definition_id':n['definition_id'],'relative_path':n['path'],'old_node_sha':n['node_sha'],'new_value':self.integer(b['new_value'])},'root_def_id':b['root_def_id'],'domain':domain}
    if b['action']=='gap':req=gap;cmd='rule-coverage-gap'
    else:
     lo,hi=self.integer(b['threshold_min']),self.integer(b['threshold_max']);u.need(lo<=hi,'修复范围顺序')
     req={'schema':'bind.approved-threshold-repair-v1','gap_request':gap,'mutation_family':{'kind':'single_i64_comparison_threshold_v1','min':lo,'max':hi}};cmd='approved-threshold-repair'
    for k,high in [('max_steps',20000),('solver_ms',1000)]:u.need(type(b[k])is int and 1<=b[k]<=high,'求解预算','E_RESOURCE')
    extra=['--request',str(rp),'--output',str(out),'--max-steps',str(b['max_steps']),'--solver-ms',str(b['solver_ms']),'--trace-limit',str(b['trace_limit'])]
    if cmd=='approved-threshold-repair':extra+=['--audit-ambiguity']
   else:
    donors=b['allowed_binding_node_ids'];u.need(type(donors)is list and 1<=len(donors)<=6 and all(type(x)is str and re.fullmatch(r'N[1-9][0-9]{0,5}',x)for x in donors) and len(set(donors))==len(donors),'明确有限许可来源节点','E_INPUT')
    req={'schema':'bind.structural-goal-repair-v1','match_input_node_id':n['node_id'],'old_node_sha':n['node_sha'],'allowed_binding_node_ids':donors,'goals':self.goals,'trace_limit':b['trace_limit']};cmd='structural-goal-repair';extra=['--request-file',str(rp),'--evidence-dir',str(out)]
   rp.write_bytes(u.canonical(req))
   if mode=='structural':extra+=['--request-sha256',u.rawsha(rp)]
   try:p=subprocess.run([str(u.cli),cmd,*self.s.loc,'--pin',str(pp),*extra],capture_output=True,timeout=180)
   except subprocess.TimeoutExpired as e:raise u.error('E_TIMEOUT','修复台超时，无法判断')from e
   u.need(len(p.stdout)<=2*1024*1024,'实际回执超预算','E_RESOURCE')
   x=u.parse_json(p.stdout);self.exact()
   if mode=='structural' and x.get('code')=='E_PENDING' and x.get('result',{}).get('status')=='UNKNOWN':pass
   elif p.returncode or not x.get('ok'):raise u.error(x.get('code','E_CLI'),x.get('error','真实修复操作拒绝'),x)
   if mode=='structural':r=x['result'];gap_result=None;repair=r
   elif cmd=='rule-coverage-gap':r=x;gap_result=r;repair=None
   else:r=x;gap_result=u.read_json(out/'gap/gap.json',2*1024*1024);repair=r
   u.need(r['program']==pin and (mode=='structural' or r['stable_node']['node_id']==n['node_id'] and r['stable_node']['node_sha']==n['node_sha']),'真实结果身份不符','E_PIN')
   u.need(self.node(pin,n['node_id'])==n,'权威节点变化','E_STALE')
   presentation={}
   if gap_result:
    for k in ('actual_root','actual_helper','suggested_test','root_suggested_test','candidate_gate','independent_rule_observations'):
     presentation[k]=u.canonical(gap_result.get(k)).decode()
   if repair:
    for k in ('proof','selected_repair','draft_validation','actual_ambiguity_samples','proposal','base_conflict_anchors','candidate_states'):
     presentation[k]=u.canonical(repair.get(k)).decode()
   return {'ok':True,'program':pin,'mode':mode,'gap':gap_result,'repair':repair,'presentation':presentation,'publication':'NOT_PUBLISHED','target_approval':'UNCHANGED','node_id':n['node_id']}
 def invoke(self,pin,b,action):
  self.u.need(self.enabled(),'本机未授权实际修复台','E_READONLY');self.exact()
  if action=='info':
   self.u.need(set(b)=={'pin','definition_id'},'修复台只读节点查询')
   return self.info(pin,b['definition_id'])
  return self.run(pin,b)
