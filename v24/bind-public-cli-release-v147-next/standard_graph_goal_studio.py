"""Exact ordinary Graph read-only independent goal workflows.
Existing wizard and coverage commands own actual execution; optional bounded
candidate clone exercises the ORIGINAL Graph Gate, never publishes to source.
"""
from pathlib import Path
import base64,copy,json,hashlib,subprocess,tempfile,sqlite3,os,re,sys
PROFILE='standard-0.1-workbench-direct-graph-move'
class Workbench:
 def __init__(self,s,args,u):
  self.s=s;self.u=u;self.tasks=[];self.repair=bool(getattr(args,'allow_graph_goal_repair_preview',False))
  path=getattr(args,'graph_goal_manifest',None);h=getattr(args,'graph_goal_manifest_sha256',None)
  u.need(bool(path)==bool(h)and(not self.repair or path is not None),'明确本机独立目标目录和精确SHA','E_INPUT')
  if path is None:return
  u.need(s.workspace and s.workspace_kind=='flat'and s.workspace_edit_profile==PROFILE and not s.navigation_only and s.historical_pin is None and not args.allow_run and not args.allow_commit and not s.allow_goal_edit and not s.goal_store,'仅明确普通Graph当前目标观察；不混用旧审批/运行权限','E_SCOPE')
  self.path=Path(path).resolve();self.h=h;u.need(self.path.is_file()and self.path.stat().st_size<=262144 and u.rawsha(self.path)==h,'精确目标目录SHA','E_PIN')
  m=u.read_json(self.path,262144);u.need(set(m)=={'schema','targets'}and m['schema']=='bind.graph-goal-studio-v1'and type(m['targets'])is list and 1<=len(m['targets'])<=4,'明确最多4项独立目标','E_INPUT')
  if len(m['targets'])==1 and type(m['targets'][0])is dict and m['targets'][0].get('profile')=='direct-parent-context':
   u.need(Path(path)==self.path and self.path.stat(follow_symlinks=False).st_nlink==1,'新直接上下文目录必须为原绝对规范路径','E_INPUT')
   u.need(not self.repair and not any(getattr(args,k,None)for k in ('allow_graph_commit','allow_definition_move_commit','allow_locked_library_call_commit','allow_note_edit','graph_local_index','graph_local_pin','clipboard_source','graph_reproposal_request','graph_reproposal_cache','connection_goal_task','affected_goal_manifest','standard_goal_ui_catalog','standard_goal_ui_repair_catalog','standard_flow_report')),'直接上下文独立只读，不混其他写入/目标会话','E_SCOPE')
   h=Path(__file__).with_name('standard_structure_goal_studio.py');u.need(h.resolve()==h and u.rawsha(h)=='33d62fce76bce866c5d507a3aaf661c40c2ea24ba7a8e192ab1a929b9cccc23a','精确普通结构组件','E_ENGINE')
   import standard_structure_goal_studio as v
   u.need(Path(v.__file__).resolve()==h and u.rawsha(h)=='33d62fce76bce866c5d507a3aaf661c40c2ea24ba7a8e192ab1a929b9cccc23a','精确普通结构组件来源','E_ENGINE')
   self.context_binding=v.binding(u,self.path,self.h,m['targets'][0]);return
  self.cfgpath=Path(args.workspace).resolve();self.cfgsha=u.rawsha(self.cfgpath)
  cfg=u.read_json(self.cfgpath,16384);self.db=Path(cfg['database']).resolve();self.dbid=(self.db.stat().st_dev,self.db.stat().st_ino)
  for i,t in enumerate(m['targets']):
   u.need(set(t)=={'label','profile','store','revision','approved_sha256','origin_preview','origin_preview_sha256','inputs','coverage'}and type(t['label'])is str and 0<len(t['label'])<=128 and t['profile']in ('branch','typed-match')and type(t['revision'])is int and 1<=t['revision']and type(t['inputs'])is list and 1<=len(t['inputs'])<=8,'明确独立目标/案例','E_INPUT')
   st=Path(t['store']).resolve();origin=Path(t['origin_preview']).resolve();u.need(st.is_file()and st.stat().st_size<=64*1024*1024 and origin.is_file()and origin.stat().st_size<=262144 and u.rawsha(origin)==t['origin_preview_sha256'],'原独立目标及作者凭证','E_PIN')
   t=copy.deepcopy(t);t['store']=str(st);t['origin_preview']=str(origin);t['store_sha']=u.rawsha(st);t['id']=str(i)
   v=self.goal(t);d=v['payload'];approved={c['input_sha256']:c['id']for c in d['cases']};u.need(len(approved)==len(d['cases'])==len(t['inputs'])and len({u.digest(c['args'])for c in t['inputs']})==len(approved)and all(set(c)=={'id','args'}and approved.get(u.digest(c['args']))==c['id']for c in t['inputs']),'明确每个独立批准输入；不能猜hash','E_PIN')
   t['goal']=v;t['origin_program']=u.read_json(origin,262144)['program']
   if t['coverage']is not None:
    q=t['coverage'];u.need(set(q)=={'request','sha256'}and Path(q['request']).is_absolute()and Path(q['request']).is_file()and u.rawsha(Path(q['request']))==q['sha256'],'精确原有界推演域','E_PIN')
   self.tasks.append(t)
 def enabled(self):return bool(self.tasks)
 def cli(self,args,timeout=180):
  u=self.u;u.need(u.rawsha(u.cli)==u.cli_sha,'精确公开CLI已变化','E_ENGINE')
  z=subprocess.run([str(u.cli),*map(str,args)],capture_output=True,timeout=timeout,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
  u.need(len(z.stdout)<=16*1024*1024 and u.rawsha(u.cli)==u.cli_sha,'实际CLI回执或版本不符','E_ENGINE')
  x=u.parse_json(z.stdout)
  if z.returncode or not x.get('ok'):raise u.error(x.get('code','E_CLI'),x.get('error','原CLI拒绝'))
  return x
 def goal(self,t):
  head=self.cli(['goal','view','--store',t['store'],'--head'])['value'];v=self.cli(['goal','view','--store',t['store'],'--approved','--revision',t['revision']])['value']
  self.u.need(head==v['pin']and head['approved_sha256']==t['approved_sha256']==self.u.digest(v['object']),'明确当前独立批准目标','E_PIN');return v
 def verify(self,p,t):
  u=self.u;u.need(self.enabled()and u.rawsha(self.path)==self.h and u.rawsha(self.cfgpath)==self.cfgsha and self.dbid==(self.db.stat().st_dev,self.db.stat().st_ino),'本机原目标/工作区权威变化','E_STALE')
  u.need(u.rawsha(Path(t['store']))==t['store_sha']and u.rawsha(Path(t['origin_preview']))==t['origin_preview_sha256']and self.goal(t)==t['goal'],'原独立批准及作者凭证改变','E_STALE')
  z=self.s.cli('check',p);u.need(z['program']==p and z['core']['entry']==t['goal']['payload']['root_def_id']and t['origin_program']['store_id']==p['store_id'],'真实当前项目、根、原目标不一致','E_PIN');return z
 def meta(self,p):
  return [{'id':t['id'],'label':t['label'],'profile':t['profile'],'origin_revision':t['origin_program']['revision'],'approved_revision':t['revision'],'cases':[{'id':q['id'],'label':q['id']+' · '+self.u.canonical(q['args']).decode()[:180]}for q in t['inputs']],'coverage':t['coverage']is not None,'repair_preview':self.repair and t['profile']=='branch'}for t in self.tasks]
 def run_align(self,p,t,c,work,workspace=None):
  u=self.u;work.mkdir();q=work/'request.json';pin=work/'pin.json';pin.write_bytes(u.canonical(p));q.write_bytes(u.canonical({'revision':t['revision'],'approved_sha256':t['approved_sha256'],'args':c['args']}));out=work/'actual'
  try:x=self.cli(['standard-goal-wizard','align','--workspace',workspace or self.cfgpath,'--pin',pin,'--store',t['store'],'--profile',t['profile'],'--request',q,'--request-sha256',u.rawsha(q),'--origin-preview',t['origin_preview'],'--origin-preview-sha256',t['origin_preview_sha256'],'--output',out])
  except Exception as e:
   if getattr(e,'code',None)in ('E_STALE','E_SCOPE','E_TARGET_UNSUPPORTED','E_RESOURCE','E_TIMEOUT'):return {'status':'unknown','reason':'独立目标旧位置不再确定或实际观察不支持','code':e.code},None
   raise
  u.need(x['program']==p and x['approved_head']==t['goal']['pin']and not x['approval_granted'],'原独立观察回执身份不符','E_PIN')
  r=x['alignment']
  if t['profile']=='branch'and r.get('reason')=='actual source/IR not admitted':
   # Existing typed observer explicitly refused this wire; only admit the
   # separately verified, exact scalar V35 observer for schema1.
   ir=u.read_json(out/'checked/checked-ir.json',8*1024*1024);rejected=out/'actual/trace-actual-source.stdout'
   if ir.get('schema')==1 and rejected.is_file() and u.read_json(rejected,65536).get('code')=='E_TARGET_UNSUPPORTED':
    helper=Path(__file__).with_name('standard_graph_scalar_observer.py');u.need(u.rawsha(helper)=='454343ab3ce41662f99585865e63a1dc7776a592fc149142501e14857fc58b61','精确标量观察组件','E_ENGINE')
    cfg=u.read_json(Path(workspace or self.cfgpath),16384);sp=work/'scalar-request.json';sp.write_bytes(u.canonical({'program':p,'approved':t['goal'],'args':c['args'],'core':cfg['core']}));z=subprocess.run([sys.executable,'-B','-E','-s',str(helper),str(out),str(sp),str(work/'scalar')],capture_output=True,timeout=60)
    if z.returncode==0 and len(z.stdout)<=2*1024*1024:
     v=u.parse_json(z.stdout);u.need(v.get('ok')and v.get('observer_profile')=='EXPLICIT_V35_SCALAR_CALL_FLOW','实际标量回执不符','E_EVIDENCE');return v,work/'scalar'
  return r,out
 def projection(self,p,r,out,f):
  u=self.u;rows=[];svg=None
  if out is None or r.get('status')=='unknown':return {'events':rows,'svg_data':svg,'scope':'未知；不生成已验证实际路径'}
  a=out/'actual';scalar=r.get('observer_profile')=='EXPLICIT_V35_SCALAR_CALL_FLOW';suffix='call-flow'if scalar else'causal';g=u.read_json(a/('source-'+suffix+'.json'),8*1024*1024);h=u.read_json(a/('checked-ir-'+suffix+'.json'),8*1024*1024)
  if g.get('status')!='verified_complete'or h.get('status')!='verified_complete':return {'events':rows,'svg_data':None,'scope':'证据不完整'}
  j=u.read_json(a/'source-journal.json',8*1024*1024);k=u.read_json(a/'checked-ir-journal.json',8*1024*1024)
  j0=j['result']['actual']if scalar else j['actual'];k0=k['result']['actual']if scalar else k['actual'];es=j0['trace']['events'];u.need(es==k0['trace']['events'],'实际source/IR路径不一致','E_EVIDENCE')
  sel=[e for e in es if e.get('definition')==f and e.get('kind')in ('branch','match','return')]
  for e in sel[:48]:
   rows.append({'kind':e['kind'],'seq':e['seq'],'pc':e.get('pc'),'path':e.get('path'),'value':e.get('condition')if e['kind']=='branch'else e.get('case')if e['kind']=='match'else e.get('exit')})
  if rows:
   lines=['digraph actual {rankdir=TB;node [shape=box];labelloc=t;label='+json.dumps(f+' · 真实局部访问顺序（非因果推断）',ensure_ascii=False)+';']
   for i,z in enumerate(rows):
    lines.append('n'+str(i)+' [label='+json.dumps(str(z['kind'])+' '+str(z['value'])+' · PC '+str(z['pc'])+' · seq '+str(z['seq']),ensure_ascii=False)+'];')
    if i:lines.append('n'+str(i-1)+' -> n'+str(i)+';')
   lines.append('}');q=a/'studio-path.dot';q.write_text('\n'.join(lines));z=subprocess.run(['dot','-Tsvg',str(q)],capture_output=True,timeout=20);u.need(z.returncode==0 and len(z.stdout)<=131072,'实际路径图超限','E_RENDER');svg='data:image/svg+xml;base64,'+base64.b64encode(z.stdout).decode()
   if len(svg)>56000:svg=None
  return {'events':rows,'omitted':len(sel)-len(rows),'svg_data':svg,'scope':'真实局部控制/返回观察顺序，不等于因果证明；无观察不等于不可达'}
 def repair_preview(self,p,t,b,tmp):
  u=self.u;u.need(self.repair and t['profile']=='branch','此工具只支持明确普通分支整数叶修复预览','E_READONLY')
  u.need(type(b['values'])is list and 1<=len(b['values'])<=4 and all(type(v)is int and -(1<<53)<v<(1<<53)for v in b['values'])and len(set(b['values']))==len(b['values']),'明确1..4个不同整数候选','E_INPUT')
  baseline=[];conflict=[]
  for i,c in enumerate(t['inputs']):
   r,_=self.run_align(p,t,c,tmp/f'baseline-{i}');baseline.append({'id':c['id'],'status':r['status']})
   if r['status']=='conflict':
    ch={z['id']:z['runtime_leaf']for z in t['goal']['payload']['channels']}
    conflict.extend(ch[z['channel']]for z in r.get('observations',[])if z['status']=='conflict'and ch[z['channel']]['kind']=='branch_condition')
  if any(x['status']=='unknown'for x in baseline)or not conflict:return {'status':'UNKNOWN','baseline':baseline,'proposal':None,'candidates':[],'reason':'原独立目标没有完整明确分支冲突'}
  n=self.s.standard_workbench.q(p,'node',node_id=b['node_id'])['node'];u.need(n['node_sha']==b['old_node_sha']and n['kind']=='expr'and n['value'].get('op')=='const'and type(n['value'].get('value'))is int,'真实当前整数叶','E_STALE')
  path='$/defs/'+n['definition_id']+'/'+'/'.join(str(x).replace('~','~0').replace('/','~1')for x in n['path'])
  u.need(any(x['def_id']==n['definition_id']and path.startswith(x['source_path']+'/cond/')for x in conflict),'只允许实际冲突分支条件内当前常量叶','E_SCOPE')
  cfg=u.read_json(self.cfgpath,16384);u.need(self.db.stat().st_size<=64*1024*1024,'有界隔离候选复制','E_RESOURCE')
  rows=[];before=self.verify(p,t)
  for i,v in enumerate(b['values']):
   d=tmp/f'candidate-{i}';d.mkdir();db=d/'candidate.sqlite'
   with sqlite3.connect(self.db.as_uri()+'?mode=ro',uri=True)as a,sqlite3.connect(db)as c:a.backup(c)
   q={**cfg,'database':str(db),'writable':True};wp=d/'workspace.json';wp.write_bytes(u.canonical(q));pin=d/'pin.json';pin.write_bytes(u.canonical(p))
   edit={'op':'standard_replace_leaf_v1','node_id':n['node_id'],'old_node_sha':n['node_sha'],'value':{'op':'const','value':v}};ep=d/'edit.json';ep.write_bytes(u.canonical(edit));row={'value':v,'status':'UNKNOWN'}
   try:
    pre=self.cli(['preview','--standard','bind-0.1','--workspace',wp,'--pin',pin,'--request-file',ep])['preview']
    z=self.cli(['commit','--standard','bind-0.1','--workspace',wp,'--pin',pin,'--request-file',ep,'--preview-token',pre['preview_token']]);g=z['gate'];np=z['program'];u.need(np['revision']==p['revision']+1 and np['source_sha256']==pre['candidate_source_sha256']and g['status']=='tested'and g['spec_sha']==cfg['approved_spec_sha256'],'精确隔离原Gate回执不符','E_PIN')
    st=[]
    for j,c in enumerate(t['inputs']):
     a,_=self.run_align(np,t,c,d/f'case-{j}',wp);st.append(a['status'])
    row.update(status='all_match'if all(x=='observed_match'for x in st)else'conflict'if'conflict'in st and'unknown'not in st else'UNKNOWN',goal_statuses=st,original_gate_cases=len(g['cases']),candidate_source_sha256=np['source_sha256'],edit=edit)
   except Exception as e:
    if getattr(e,'code',None)in ('E_TYPE','E_REF','E_VALIDATOR','E_MATCH'):row.update(status='refused',code=e.code)
    elif getattr(e,'code',None)in ('E_STALE','E_SCOPE','E_TARGET_UNSUPPORTED','E_RESOURCE','E_TIMEOUT'):row.update(status='UNKNOWN',code=e.code)
    else:raise
   rows.append(row)
  self.verify(p,t);wins=[x for x in rows if x['status']=='all_match'];unique=len(wins)==1 and all(x['status']in ('all_match','conflict','refused')for x in rows)
  return {'status':'UNIQUE_REPAIR_DRAFT'if unique else'UNKNOWN','baseline':baseline,'candidates':rows,'proposal':wins[0]if unique else None,'publication':'NOT_PUBLISHED','approval_granted':False,'scope':'有限显式候选在隔离原Store复制上实际Gate和真实独立目标；未提交原工程、不自动重绑批准'}
 def invoke(self,p,b):
  u=self.u;a=b['action'];u.need(self.enabled(),'本机未启用独立目标观察','E_READONLY')
  if a=='graph-goal-info':u.need(set(b)=={'pin','action'},'明确目标选择');return {'ok':True,'program':p,'targets':self.meta(p)}
  keys={'graph-goal-align':{'target_id','case_id','definition_id'},'graph-goal-coverage':{'target_id'},'graph-goal-repair-preview':{'target_id','node_id','old_node_sha','values'}}
  u.need(a in keys and set(b)=={'pin','action'}|keys[a],'明确目标表单字段；不接收文件路径/批准','E_INPUT');ts=[t for t in self.tasks if t['id']==b['target_id']];u.need(len(ts)==1,'仅本机固定独立目标','E_SCOPE');t=ts[0];self.verify(p,t)
  with tempfile.TemporaryDirectory(prefix='bind-graph-goal-ui-')as q:
   q=Path(q)
   if a=='graph-goal-align':
    cs=[c for c in t['inputs']if c['id']==b['case_id']];u.need(len(cs)==1,'明确独立批准输入','E_SCOPE');self.s.standard_workbench.q(p,'standard-workbench-definition',definition_id=b['definition_id'])
    r,out=self.run_align(p,t,cs[0],q/'align');path=self.projection(p,r,out,b['definition_id']);v={'status':r['status'],'alignment':r,'flow':path,'case_id':cs[0]['id'],'definition_id':b['definition_id'],'origin_program':t['origin_program'],'approved_pin':t['goal']['pin']}
   elif a=='graph-goal-repair-preview':v=self.repair_preview(p,t,b,q)
   else:
    req=t['coverage'];u.need(req is not None and u.rawsha(Path(req['request']))==req['sha256'],'明确原有界输入域','E_PIN');pin=q/'pin.json';pin.write_bytes(u.canonical(p));out=q/'coverage'
    z=self.cli(['standard-branch-coverage','--workspace',self.cfgpath,'--pin',pin,'--request',req['request'],'--request-sha256',req['sha256'],'--output',out,'--max-searches',4,'--loop-backedges',16],timeout=240)
    report=u.read_json(out/'coverage.json',16*1024*1024);u.need(z['program']==p==report['program']and z['checked_ir_sha256']==report['checked_ir_sha256'],'有界实际覆盖身份不符','E_PIN');v={'status':z.get('status','OBSERVED'),'coverage':z,'witnesses':[{'input':x['input'],'target':x['target'],'actual_status':x['actual']['status'],'suggested_regression':x['actual'].get('suggested_regression')}for x in report['witnesses'][:8]],'scope':'实际有限输入预测/验证；新见证不自动成为独立目标，不宣称全域不可达'}
  self.verify(p,t);return {'ok':True,'program':p,**v,'approval_granted':False}
