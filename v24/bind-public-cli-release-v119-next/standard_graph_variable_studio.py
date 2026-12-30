"""Human graph variable editor; no new language semantics or authority.
Conservative stable same-block declaration identity, actual checked Gate/CAS.
"""
from collections import Counter
import hashlib,re
from standard_definition_studio import literal

def source(w,p,f):
 d=w.q(p,'standard-definition',definition_id=f);x=d['source_object'];w.u.need(d['program']==p and d['definition_id']==f and hashlib.sha256(w.u.canonical(x)).hexdigest()==d['definition_sha256'],'精确原定义','E_PIN');return x

def names(x):
 if isinstance(x,list):
  for z in x:yield from names(z)
 elif isinstance(x,dict):
  if x.get('op')=='bind':yield x['target']
  if x.get('op')=='match':
   for a in x['cases'].values():
    if 'bind'in a:yield a['bind']
  for v in x.values():yield from names(v)

def new_name(w,p,f,n):
 x=source(w,p,f);w.u.need(type(n)is str and re.fullmatch('[A-Za-z_][A-Za-z0-9_]{0,127}',n) and n not in set(names(x['body']))|set(x['ports'])|{z['name']for z in x['ports'].values()}|{z['abi_name']for z in x['ports'].values()},'新局部变量须在此函数内唯一；现有变量请编辑其值','E_CONFLICT')

def port_values(x):
 return [{'id':i,'label':v['name']+' · '+i,'type':v['type'],'kind':'port'}for i in x['port_display_order']for v in [x['ports'][i]]]

def value(w,p,f,v,choices):
 u=w.u;u.need(type(v)is dict and v.get('kind')in ('i64','bool','text','unit','port','local'),'明确值类型/连接','E_INPUT')
 if v['kind']in ('port','local'):
  u.need(set(v)=={'kind','id'} and type(v['id'])is str,'精确选择连接身份','E_INPUT')
  cs=[x for x in choices if x['kind']==v['kind']and x['id']==v['id']]
  u.need(len(cs)==1,'连接不属于精确当前作用域或未知','E_SCOPE')
  return {'op':'ref','id':cs[0].get('name',cs[0]['id'])}
 return literal(u,v)

def block_choices(w,p,b):
 return port_values(source(w,p,b['definition_id']))

def at(x,path):
 for k in path:x=x[k]
 return x

def leaf_choices(w,p,n):
 f=n['definition_id'];x=source(w,p,f);u=w.u
 u.need(n['kind']=='expr'and n['value'].get('op')in ('const','ref'),'仅选真实现存字面值/引用叶','E_SCOPE')
 u.need(hashlib.sha256(u.canonical(at(x,n['path']))).hexdigest()==n['node_sha'],'选中叶指纹变化','E_STALE')
 cs=port_values(x);path=n['path'];j=None;bp=None
 # Innermost real ordered statement block. Only preceding unique declarations
 # in this block; exclude outer captures, branch join/loop-carried ambiguity.
 for i in range(len(path)):
  if type(path[i])is int and i>0 and path[i-1]in ('body','else'):
   bp=path[:i];j=path[i]
 if bp is not None:
  block=at(x,bp);count=Counter(names(x['body']));wanted={tuple(bp+[i]):z['target']for i,z in enumerate(block[:j])if z.get('op')=='bind' and count[z['target']]==1}
  if wanted:
   found={};cursor=0
   for _ in range(8):
    rows=w.q(p,'node-list',definition_id=f,cursor=cursor)
    for z in rows['nodes']:
     k=tuple(z['path'])
     if k in wanted and z['kind']=='stmt':found[k]=z
    cursor=rows['next_cursor']
    if len(found)==len(wanted)or cursor is None:break
   u.need(set(found)==set(wanted),'局部变量身份超出有限范围，未知','E_BUDGET')
   for k,name in wanted.items():
    z=found[k];u.need(hashlib.sha256(u.canonical(at(x,k))).hexdigest()==z['node_sha'],'前置局部身份指纹不符','E_PIN')
    cs.append({'id':z['node_id'],'name':name,'label':name+' · '+z['node_id'],'kind':'local'})
 return cs

def invoke(w,p,b):
 u,s=w.u,w.s;a=b['action']
 u.need(s.historical_pin is None and not s.navigation_only,'历史或只读导航不可检查修改候选','E_READONLY')
 cfg=u.read_json(s.args.workspace,16384);u.need(cfg.get('writable')is True and not cfg.get('frozen_head_sha256'),'冻结权威只读','E_READONLY')
 if a=='graph-leaf-choices':
  w.exact(b,('node_id',));n=w.q(p,'node',node_id=b['node_id'])['node'];return {'ok':True,'program':p,'node_id':n['node_id'],'node_sha':n['node_sha'],'choices':leaf_choices(w,p,n),'scope':'本函数正式端口及同一有序块唯一前置局部变量'}
 w.exact(b,('node_id','old_node_sha','value'));n=w.q(p,'node',node_id=b['node_id'])['node'];u.need(n['node_sha']==b['old_node_sha'],'原叶已变化','E_STALE')
 v=value(w,p,n['definition_id'],b['value'],leaf_choices(w,p,n));req={'op':'standard_replace_leaf_v1','node_id':n['node_id'],'old_node_sha':n['node_sha'],'value':v}
 direct=s.graph_commit.enabled()
 z=s.graph_commit.direct_preview(p,req) if direct else s.cli('preview',p,req,extra=['--standard','bind-0.1'])['preview'];u.need(z['program']==p and z['status']=='checked_candidate_execution_pending'and z['runtime_cases']=='not_run_in_preview'and z['change']['preserved_node_identity']is True,'真实稳定叶预览身份不符','E_PIN')
 out={'ok':True,'program':p,'status':z['status'],'candidate_source_sha256':z['candidate_source_sha256'],'candidate_revision':z['candidate_revision'],'change':z['change'],'runtime_cases':'not_run_in_preview','publication':'NOT_PUBLISHED','commit_available':False}
 return s.graph_commit.offer(p,req,z,out,direct=direct)
