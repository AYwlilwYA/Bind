"""Explicit local UI program repair: exact existing all-root evaluator/transaction.
Independent GoalStore approval remains host-only; never acquire or receive key.
"""
import copy,json,sqlite3,secrets
from pathlib import Path
from contextlib import ExitStack
from experiments.object_view import need,sha,canon,Error
from standard_goal_workflow import raw,read
class Repair:
 def __init__(self,a,snap,contexts,workspace,pin,run,current_analysis,root_names):
  self.a=a;self.snap=snap;self.contexts=contexts;self.workspace=workspace;self.pin=pin;self.run=run;self.current=current_analysis;self.names=root_names;self.pending=None;self.counter=0;self.committed=None
  self.cfg_hash=raw(self.workspace);self.authority_paths=[Path(read(self.workspace)['database']),*(Path(c['store'])for c in self.contexts.values())];self.authority_identity=[(x.stat().st_dev,x.stat().st_ino)for x in self.authority_paths]
 def enabled(self):return self.a.allow_repair_preview and not self.committed
 def check(self):
  need(raw(self.workspace)==self.cfg_hash and self.authority_identity==[(x.stat().st_dev,x.stat().st_ino)for x in self.authority_paths],'E_STALE','host workspace or original authority identity changed; restart explicitly')
  need(self.enabled()and self.current(),'E_READONLY','explicit host repair preview with actual original approved analysis required')
  for c in self.contexts.values():need(raw(c['origin_preview'])==c['origin_preview_sha256'],'E_PIN','independent origin receipt changed')
 def sites(self,analysis):
  import standard_direct_large as direct
  self.check();r=self.snap['relation_report']['identity_registry']['live'];defs=direct.canonical_defs(self.snap);out={}
  for f,z in analysis['baseline'].items():
   for row in z['rows']:
    if row['goal']['status']!='conflict':continue
    ctx=self.contexts[f];ap=self.run(['goal','view','--store',ctx['store'],'--approved','--revision',ctx['revision']])['value'];ch={x['id']:x['runtime_leaf']for x in ap['payload']['channels']}
    for ob in row['goal']['observations']:
     if ob['status']!='conflict':continue
     s=ch[ob['channel']]
     if s['kind']!='branch_condition':continue
     # Only real stable descendants of selected checked branch condition;
     # candidates are authored by the operator, never guessed from values.
     from standard_goal_workflow import prior
     v=[x for x in r.values()if x['definition_id']==s['def_id']and x['kind']=='stmt'and prior.path_text(x['definition_id'],x['path'])==s['source_path']]
     if len(v)!=1:continue
     prefix=v[0]['path']+['cond']
     for n,x in r.items():
      if x['definition_id']!=s['def_id']or x['kind']!='expr'or x['path'][:len(prefix)]!=prefix:continue
      obj=direct.canon_node(self.snap,n)
      if obj.get('op')!='const' or type(obj.get('value'))is not int:continue
      out.setdefault(n,{'node_id':n,'old_node_sha':sha(obj),'current_value':obj['value'],'definition':x['definition_id'],'path':x['path'],'conflict_roots':[]})
      if f not in out[n]['conflict_roots']:out[n]['conflict_roots'].append(f)
  need(len(out)<=64,'E_RESOURCE','bounded conflicting branch leaf choices')
  return list(out.values())
 def preview(self,body,analysis,req):
  self.check();need(type(body)is dict and set(body)=={'node_id','old_node_sha','values'}and type(body['values'])is list and 1<=len(body['values'])<=4 and all(type(v)is int and -(1<<53)<v<(1<<53)for v in body['values'])and len(set(body['values']))==len(body['values']),'E_INPUT','choose 1..4 explicit distinct safe integer candidates')
  choices={x['node_id']:x for x in self.sites(analysis)};need(body['node_id']in choices and choices[body['node_id']]['old_node_sha']==body['old_node_sha'],'E_STALE','exact reviewed current conflict leaf required')
  self.pending=None;self.counter+=1;need(self.counter<=8,'E_RESOURCE','bounded explicit repair attempts; restart workbench')
  d=self.a.analysis_output.parent/(self.a.analysis_output.name+'-repair-'+str(self.counter));need(not d.exists(),'E_OUTPUT','fresh unique repair evidence directory');d.mkdir()
  req=copy.deepcopy(req);req['candidates']=[{'id':'candidate-'+str(i),'edit':{'op':'standard_replace_leaf_v1','node_id':body['node_id'],'old_node_sha':body['old_node_sha'],'value':{'op':'const','value':v}}}for i,v in enumerate(body['values'])]
  rp=d/'request.json';rp.write_bytes(canon(req));r=self.run(['standard-multi-goal-workflow','analyze','--workspace',self.workspace,'--pin',self.pin,'--request',rp,'--request-sha256',raw(rp),'--output',d/'actual','--loop-backedges',self.a.loop_backedges,'--trace-limit',self.a.trace_limit,'--max-witnesses',0],timeout=300);self.check()
  report=d/'actual/multi-goal-workflow.json';actual=read(report);need(actual['program']==read(self.pin)and actual['publication']=='NOT_PUBLISHED'and set(actual['all_approved_roots'])==set(self.names),'E_PIN','actual all-root repair proof differs')
  proof={'status':actual['status'],'proposal':actual['proposal'],'candidates':actual['candidates'],'original_gate_case_count':actual['original_gate_case_count'],'independent_approval_case_count':actual['approval_count'],'approval_granted':False,'publication':'NOT_PUBLISHED','commit_enabled':False,'report_sha256':raw(report)}
  if actual['status']=='VERIFIED_UNIQUE_ALL_ROOT_REPAIR_DRAFT':
   need(actual['proposal']in actual['candidates']and actual['proposal']['status']=='all_match'and sum(x['status']=='all_match'for x in actual['candidates'])==1,'E_EVIDENCE','exact unique candidate proof required')
   p=actual['proposal'];challenge=secrets.token_hex(4).upper();proof.update(commit_enabled=self.a.allow_repair_commit,confirmation='COMMIT '+challenge if self.a.allow_repair_commit else None)
   self.pending={'proof':proof,'report':report,'request':rp,'request_sha':raw(rp),'proposal':p,'confirmation':proof['confirmation']}
  return {'ok':True,**proof}
 def commit(self,body):
  need(self.a.allow_repair_commit and self.pending and self.enabled(),'E_READONLY','explicit host commit and unique candidate required');p=self.pending;proof=p['proof']
  need(type(body)is dict and set(body)=={'report_sha256','confirmation'}and body['report_sha256']==proof['report_sha256']and body['confirmation']==p['confirmation'],'E_PIN','manual exact program commit confirmation required')
  need(raw(p['report'])==proof['report_sha256']and raw(p['request'])==p['request_sha'],'E_PIN','repair proof/request changed')
  # Serialize all independent approval writers during original program CAS;
  # no SQL writes at all to GoalStores and no host signing key access.
  try:
   with ExitStack()as stack:
    for c in sorted(self.contexts.values(),key=lambda q:str(Path(q['store']).resolve())):
     st=Path(c['store']).resolve();db=sqlite3.connect(st,timeout=1,isolation_level=None);stack.callback(db.close);db.execute('BEGIN IMMEDIATE');stack.callback(db.rollback)
    self.check();r=p['proposal'];rq=p['request'].parent/'commit-edit.json';rq.write_bytes(canon(r['edit']))
    result=self.run(['commit','--workspace',self.workspace,'--pin',self.pin,'--request-file',rq,'--preview-token',r['preview_token']],timeout=180)
    g=result['gate'];need(result['program']['store_id']==read(self.pin)['store_id']and result['program']['revision']==read(self.pin)['revision']+1 and result['program']['source_sha256']==r['source_sha256']and g['status']=='tested'and g['spec_sha']==self.snap['approved_spec_sha']and g['program_sha']==r['source_sha256']and len(g['cases'])==proof['original_gate_case_count'],'E_PIN','actual original CAS/Gate receipt differs; inspect accepted head')
    (p['request'].parent/'commit-receipt.json').write_bytes(canon(result))
    self.committed=result['program'];self.pending=None
    return {'ok':True,'status':'PROGRAM_COMMITTED','program':self.committed,'approval_granted':False,'requires_goal_revision_review':True,'scope':'old independent goal remains bound to old ProgramPin; restart and use revision review; no automatic approval migration'}
  except sqlite3.Error as e:raise Error('E_STALE','independent approval authority lock unavailable; no commit attempted')from e
