"""Ordinary human-readable derived flow; original guarded query producer.

The accepted program graph and original checked source/IR are sole authorities.
No execution, target approval, Store write, or claim of causal observation.
"""
from pathlib import Path
import copy
import hashlib
import importlib
import json
import os
import stat
import subprocess
import tempfile
from experiments.object_view import Error, need, canon, sha

CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
OBSERVER='993ae5dbf5b29b02e45b89eecdaad2ffcd17ade46d5be130f45d4ada5d316811'
PROFILE='standard-0.1-workbench-direct-graph-move'
CONFIG={'schema','kind','database','store_id','writable','policy','approved_spec_sha256','core','core_sha256','edit_profile'}
PINS={
 'project_policy_transition_review.py':'73a1db0f9c4f5db375a83d1acce3420d2095655d856f4d0d428639fe0ae9648a',
 'standard_ordinary_flow_query.py':'e05585b958830faa1058cb5a11661103db4839be6f389c95f9b6d6cab6e2a73b',
 'flow_view.py':'f329d14c82ccf56e3f7b4afd990ff0047f35257a5e3291c1007f6a845648de0d',
 'flow_diagram.py':'4b36382cbb34f2b1baf659732d54c4e24b1ffad4f19c0483295ef3aba5651fa5',
 'standard_ordinary_goal_diagnose.py':'f69dbb471569eea301c5dfb66ebde74c304029b0841a9cee4435c8c584f870f2',
 'standard_ordinary_goal_scope.py':'7bd3fd6a95f71eeef5f737cf5a98b46693ccbe29b32962a9e2d245c07f2bac97',
}
MB=1024**2
MAX_NODES=1024
MAX_EDGES=2048
MAX_PAGES=64
MAX_DIAGRAM=2*MB

def raw(b):return hashlib.sha256(b).hexdigest()
def path(p):
 p=Path(p).absolute();need(p.resolve()==p,'E_INPUT','canonical ordinary flow path required');return p
def idstat(s):return(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)
def capture(p,lim):
 p=path(p);fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<=a.st_size<=lim,'E_RESOURCE','bounded independent regular flow file')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(lim+1)
  z=os.fstat(fd);need(len(b)==a.st_size and len(b)<=lim and idstat(a)==idstat(z)==idstat(p.stat()) and p.resolve()==p,'E_STALE','flow input changed')
  return b,idstat(a)
 finally:os.close(fd)
def dirid(p):
 s=path(p).stat();need(stat.S_ISDIR(s.st_mode),'E_OUTPUT','exact new diagram parent directory required');return(s.st_dev,s.st_ino,s.st_mode)
def text_summary(overview):
 lines=['静态推导流程（可能路径；未执行或比较独立目标）']
 d=overview['scope']['definition_id']
 lines.append('定义 '+d if d is not None else '工程已检查调用概览')
 for row in overview.get('outline',{}).get('rows',[]):
  lines.append(row['block']+' · PC '+str(row['first_pc'])+'–'+str(row['last_pc'])+
               '：'+ '；'.join(row['operations']))
  for edge in row['normal_paths']:
   lines.append('  → '+str(edge['to'])+' '+edge['role']+'（'+edge['status']+'）')
  if row.get('omitted_labels',0):lines.append('  另有 '+str(row['omitted_labels'])+' 项操作标签未展开。')
 remaining=overview.get('outline',{}).get('omitted',0)
 if remaining:lines.append('另有 '+str(remaining)+' 个静态块未展开；请查局部或完整有界图。')
 if not d:lines.append('节点 '+str(overview['summary']['nodes'])+'，关系 '+str(overview['summary']['edges']))
 return '\n'.join(lines)
def invoke(a,result,*,Workspace,exact_config,publish_files,helper_sha):
 try:return _invoke(a,result,Workspace,exact_config,publish_files,helper_sha)
 except Exception as e:
  code=getattr(e,'code',None)
  if code in ('E_SCOPE','E_TARGET_UNSUPPORTED','E_RESOURCE','E_TIMEOUT'):
   return {'ok':False,'code':code,'status':'UNKNOWN_UNSUPPORTED_SCOPE' if code in ('E_SCOPE','E_TARGET_UNSUPPORTED') else 'UNKNOWN_RESOURCE_OR_TIMEOUT','error':str(e),
           'execution_performed':False,'approval_granted':False,'database_write':False},1
  raise
def _invoke(a,result,Workspace,exact_config,publish_files,helper_sha):
 need(Workspace is not None and exact_config is not None and publish_files is not None,
      'E_SCOPE','actual original Workspace and exclusive output callbacks required')
 root=path(result['root']);cli=path(result['current_cli']);here=cli.parent;cwd=path(Path.cwd())
 need(not cwd.is_relative_to(root),'E_SCOPE','ordinary project directory outside kit')
 need(a.pin is not None and (a.definition is None or type(a.definition)is str and 0<len(a.definition.encode())<=512),'E_INPUT','explicit current Pin and bounded optional DefID')
 dest=None;parent_id=None
 if a.output is not None:
  dest=path(a.output);need(dest.suffix in ('.dot','.svg') and not dest.is_relative_to(root)
                           and not os.path.lexists(dest),'E_OUTPUT','new .dot or .svg output outside installed kit')
  parent_id=dirid(dest.parent)
 rows={};limits={}
 def add(p,lim,expected=None,mode=None):
  p=path(p);z=capture(p,lim)
  need(p not in rows and all(z[1][:2]!=r[1][:2] for r in rows.values()),'E_INPUT','distinct captured flow inputs')
  if expected is not None:need(raw(z[0])==expected,'E_ENGINE','exact flow component differs: '+p.name)
  if mode is not None:need(stat.S_IMODE(z[1][2])==mode,'E_ENGINE','exact component mode differs')
  rows[p]=z;limits[p]=lim;return p
 helper=add(here/'ordinary_project_flow.py',MB,helper_sha,0o644);need(Path(__file__).absolute()==helper,'E_ENGINE','exact active flow facade')
 add(cli,MB,result['entry_sha256'],0o755);quick=add(here/'project_quickstart.py',MB,mode=0o644)
 mf=add(here/'PACK-MANIFEST.json',64*MB,mode=0o644)
 for n,h in PINS.items():add(here/n,MB,h,0o644)
 review=importlib.import_module('project_policy_transition_review')
 need(Path(review.__file__).absolute()==here/'project_policy_transition_review.py','E_ENGINE','exact bounded JSON parser')
 m=review.parse(rows[mf][0]);need(m['entry']==str(cli.relative_to(root)),'E_PIN','exact current manifest entry')
 def member(p):
  r=m['files'].get(str(p.relative_to(root)),{});z=rows[p]
  need(r.get('sha256')==raw(z[0]) and r.get('bytes')==len(z[0]) and r.get('mode')==oct(stat.S_IMODE(z[1][2])),'E_ENGINE','exact formal selected flow input differs: '+p.name)
 for q in [helper,cli,quick,*(here/n for n in PINS)]:member(q)
 cf=add(cwd/'workspace.json',MB);pf=add(a.pin,64*1024)
 need(not cf.is_relative_to(root) and not pf.is_relative_to(root),'E_INPUT','ordinary inputs external to kit')
 d=review.parse(rows[cf][0]);p=review.parse(rows[pf][0])
 need(type(d)is dict and set(d)==CONFIG and d['schema']=='bind-public-workspace-v1'
      and d['kind']=='flat' and d['edit_profile']==PROFILE and d['core_sha256']==CORE,
      'E_SCOPE','exact current ordinary default GraphMove only; no alternative locator/profile/core')
 def config_path(k):
  need(type(d[k])is str and bool(d[k]),'E_INPUT','exact local config reference')
  return path(cf.parent/d[k])
 pp=add(config_path('policy'),4*MB);core=add(config_path('core'),64*MB,CORE,0o755)
 need(core==root/'bind-v37-flow-fix/bind-core-flow-fix','E_SCOPE','exact installed standard core only');member(core)
 db=config_path('database');need(not db.is_relative_to(root) and not pp.is_relative_to(root),'E_SCOPE','external ordinary authority and policy')
 initial_db=capture(db,64*MB);need(initial_db[1][:2] not in {z[1][:2]for z in rows.values()},'E_INPUT','authority database aliases captured input')
 if dest is not None:need(dest not in rows and dest!=db and dest not in [Path(str(db)+s)for s in ('-wal','-shm','-journal')],'E_OUTPUT','diagram aliases original authority input')
 c=exact_config(cf)
 need(set(c)==CONFIG and c['database']==db and c['policy']==pp and c['core']==core
      and all(c[k]==d[k]for k in CONFIG-{'database','policy','core'}),'E_PIN','original exact config differs')
 policy=review.parse(rows[pp][0]);need(sha(policy)==c['approved_spec_sha256'],'E_PIN','exact original independent policy')
 def unchanged():
  need(exact_config(cf)==c and all(capture(q,limits[q])==z for q,z in rows.items())
       and idstat(db.stat())==initial_db[1],'E_STALE','ordinary flow captured input changed')
 unchanged()
 guard=importlib.import_module('standard_ordinary_goal_diagnose')
 flow=importlib.import_module('standard_ordinary_flow_query')
 renderer=importlib.import_module('flow_diagram')
 for q in (guard,flow,renderer):
  need(Path(q.__file__).absolute()==here/(q.__name__+'.py'),'E_ENGINE','exact active flow component')
 guard.pin_shape(p)
 need(p['store_id']==c['store_id'],'E_PIN','explicit exact StoreID')
 protected={z[1][:2]for z in rows.values()}|{initial_db[1][:2]}
 # Preserve the exact original synchronization guard before any parent
 # SQLite connection, not just the child guarded query. No recovery,
 # aliases, non-empty WAL or journal. Bounded ordinary read-only
 # synchronization sidecars may be present or created by SQLite.
 def check_sync():return flow.sidecar_state(db,protected)
 check_sync()
 ws=Workspace(c,write=False,local_query_current=True)
 payload=None;ans=None
 try:
  check_sync()
  conn=ws.impl.db;need(ws.impl.readonly is True and conn.execute('PRAGMA query_only').fetchone()==(1,),'E_SCOPE','actual read-only original Project')
  s,version=flow.read_current(ws,p,c['approved_spec_sha256']);check_sync()
  need(canon(ws.flat_pin(s))==canon(p) and canon(ws.impl.policy.doc)==canon(policy),'E_PIN','current graph or policy differs')
  def watch():
   unchanged();check_sync();need(conn.execute('PRAGMA data_version').fetchone()==version,'E_STALE','ordinary graph changed during flow reading')
   ws.impl.engine.verify_pins()
  watch()
  defn=a.definition
  expected_scope={'definition_id':defn,'detail':'full' if defn is not None else 'overview'}
  count=0;page_ledger=[];first=None;shape=None
  with tempfile.TemporaryDirectory(prefix='bind-project-flow-external-')as td:
   scratch=path(td)
   need(not scratch.is_relative_to(db.parent) and not scratch.is_relative_to(root) and
        not path(tempfile.gettempdir()).is_relative_to(db.parent),'E_SCOPE','private flow scratch must be external to original authority')
   def request(section,offset=0,limit=64,kind=None,role=None):
    nonlocal count,first,shape
    count+=1;need(count<=MAX_PAGES,'E_RESOURCE','bounded flow page count; select a smaller definition')
    q={'relation':'flow','detail':expected_scope['detail'],'section':section,'offset':offset,'limit':limit,'max_bytes':65536,'expected_source_sha256':p['source_sha256']}
    if defn is not None:q['select']=defn
    if first is not None:q['expected_graph_sha256']=first['graph_sha256']
    if kind is not None:q['kind']=kind
    if role is not None:q['role']=role
    watch()
    try:
     z=subprocess.run([str(cli),'query','--standard','bind-0.1','--workspace',str(cf),'--pin',str(pf),
                       '--request',canon(q).decode()],cwd=scratch,capture_output=True,timeout=120,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    except subprocess.TimeoutExpired as e:raise Error('E_TIMEOUT','bounded original flow query timed out; no successful observation')from e
    watch()
    need(len(z.stdout)<=65536,'E_RESOURCE','actual flow page exceeds original API bound')
    x=review.parse(z.stdout)
    need(type(x)is dict and type(x.get('ok'))is bool and (z.returncode==0)==x['ok'],'E_ENGINE','actual flow query response differs')
    if not x['ok']:raise Error(x.get('code','E_SCOPE'),x.get('error','original flow query refused'))
    checked=x['checked'];coverage=x['coverage'];r=x['read_admission']
    need(x['mode']=='derived_checked_flow_query'and x['section']==section and x['scope']==expected_scope
         and checked['program']==p and checked['compiler_sha256']==checked['checker_sha256']==CORE
         and checked['standard_source_sha256']==p['source_sha256']
         and checked['derived_transport_sha256']==s['gate']['transport_source_sha256']
         and checked['checked_ir_sha256']==checked['checked_ir_raw_sha256']==s['gate']['checked']['checked_ir_sha256']
         and checked['resolved_graph_sha256']==s['gate']['checked']['resolved_graph_sha256']
         and coverage['actual_runtime']=='not_run' and coverage['independent_business_requirement']=='unavailable_in_structural_query'
         and r['original_current_read_transaction'] is True and r['authoritative_input_identity_unchanged'] is True,
         'E_EVIDENCE','original exact checked static graph receipt differs')
    schema5=(checked.get('proof')=='original_fixed_check_translate_and_independent_check_ir' and checked.get('observer_not_used') is True)
    schema1=(checked.get('proof')=='original_fixed_and_variant_observer_checked' and checked.get('observer_core_sha256')==OBSERVER)
    need(schema1 != schema5,'E_SCOPE','exact existing original schema1/schema5 static observer only')
    if first is None:
     first=x;shape=5 if schema5 else 1
    else:
     need((5 if schema5 else 1)==shape and all(canon(x[k])==canon(first[k])for k in ('checked','summary','coverage','scope','graph_sha256')),
          'E_STALE','flow graph or exact checked provenance differs between pages')
    page_ledger.append({'section':section,'offset':offset,'rows':len(x.get('rows',[])),'raw_sha256':raw(z.stdout)})
    return x
   first_page=request('summary')
   anchors_page=request('edges',limit=24,kind='call',role='direct_call')
   anchors=[]
   for e in anchors_page['rows']:
    st=e.get('stable_callsite',{'status':'UNKNOWN','node_id':None,'port_ids':None})
    anchors.append({'from':e['from'],'to':e['to'],'site':e.get('site'),'stable_callsite':st})
   if dest is not None:
    totals=first_page['summary'];need(type(totals['nodes'])is int and type(totals['edges'])is int and 0<totals['nodes']<=MAX_NODES and 0<=totals['edges']<=MAX_EDGES,'E_RESOURCE','diagram graph exceeds bounded render; use summary or select smaller definition')
    def whole(sec,total):
     offset=0;out=[]
     while True:
      x=request(sec,offset,max(1,min(64,total-offset)))
      need(x['offset']==offset and x['total']==total and type(x['rows'])is list and len(x['rows'])<=total-offset,'E_EVIDENCE','exact complete unfiltered static graph page')
      out.extend(x['rows']);n=x['next_offset']
      if n is None:
       need(len(out)==total,'E_EVIDENCE','static graph page incomplete');return out
      need(type(n)is int and offset<n==len(out)<total,'E_EVIDENCE','static page cursor mismatch')
      offset=n
    graph={'schema':'bind.flow-evidence-v1','program':p,'checked':first_page['checked'],
           **({'checked_descriptor_schema':5}if shape==5 else {}),
           'scope':first_page['scope'],'nodes':whole('nodes',totals['nodes']),'edges':whole('edges',totals['edges']),
           'summary':totals,'coverage':first_page['coverage']}
    need(sha(graph)==first_page['graph_sha256'],'E_EVIDENCE','complete derived view graph digest differs')
    # Presentation only: include proven stable CALL anchors, never fabricate a
    # persistent ID for a branch/IR instruction. Do not alter the checked graph.
    shown=copy.deepcopy(graph)
    for n in shown['nodes']:
     a0=n.get('stable_callsite')
     if type(a0)is dict and a0.get('status')=='EXACT_STATIC_SOURCE_CALL_ORIGIN':
      n['label']+=' · '+a0['node_id']
      if a0.get('port_ids')is not None:n['label']+=' / '+','.join(a0['port_ids'])
    cache=scratch/'render-cache';cache.mkdir()
    prior=os.environ.get('XDG_CACHE_HOME');os.environ['XDG_CACHE_HOME']=str(cache)
    try:payload=renderer.diagram_bytes(shown,dest)
    finally:
     if prior is None:os.environ.pop('XDG_CACHE_HOME',None)
     else:os.environ['XDG_CACHE_HOME']=prior
    need(0<len(payload)<=MAX_DIAGRAM,'E_RESOURCE','bounded rendered flow diagram bytes')
   watch()
   after,version2=flow.read_current(ws,p,c['approved_spec_sha256'])
   need(canon(after)==canon(s) and version2==version,'E_STALE','exact original graph changed across flow pages')
   watch()
   ans={'ok':True,'schema':'bind.ordinary-project-flow-v1','program':p,'base_program':p,'head_program':p,'selected_program':p,
        'program_scope':'selected_current_at_verified_observation','graph_sha256':first_page['graph_sha256'],
        'checked':first_page['checked'],'scope':first_page['scope'],'summary':first_page['summary'],'coverage':first_page['coverage'],
        'outline':first_page.get('outline'),'display':text_summary(first_page),'checked_descriptor_schema':shape,
        'stable_call_anchors':{'total':anchors_page['total'],'rows':anchors,'omitted':anchors_page['total']-len(anchors)},
        'original_read_admission':first_page['read_admission'],'actual_query_pages':page_ledger,
        'static_only':True,'target_comparison':'NOT_REQUESTED_SEPARATE_INDEPENDENT_GOAL','execution_performed':False,
        'approval_granted':False,'database_write':False,'original_sqlite_sidecar_guard_checked':True}
 finally:ws.close()
 check_sync()
 need(capture(db,64*MB)==initial_db,'E_STALE','original authority main file changed during observation')
 unchanged()
 if dest is not None:
  need(payload is not None and dirid(dest.parent)==parent_id and not os.path.lexists(dest) and dest.resolve()==dest,'E_OUTPUT','new exact diagram destination changed')
  publish_files([(dest,payload)])
  need(dirid(dest.parent)==parent_id and capture(dest,MAX_DIAGRAM)[0]==payload,'E_OUTPUT','exact published diagram bytes or destination changed')
  ans['diagram']={'path':str(dest),'format':dest.suffix[1:],'sha256':raw(payload),'bytes':len(payload),
                  'graph_sha256':ans['graph_sha256'],'scope':'presentation of exact derived static CFG; stable direct-call labels only; no actual causal observation'}
 return ans,0
