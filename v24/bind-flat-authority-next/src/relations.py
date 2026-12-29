"""Thin relationship/constraint layer for actual Bind authoritative bundles.
Does not add language grammar, interpreter, type checker or executable rule DSL.
Uses frozen Bind linker/origin, Bind-authored compiler and independent checked VM.
"""
from __future__ import annotations
import copy,json,sqlite3,subprocess,sys,tempfile,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parents[1];ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'bind-bundle-authority-probe'))
from bundle_store import Error,need,canon,sha,file_sha,at,pkg_lock,locate,semantic_nodes,target_q,Gates
SCHEMA='bind-approved-obligations-v1'
def scoped(b,origin):
 x=copy.deepcopy(b);x['entry']={'package':origin['package'],'version':origin['version'],'def':origin['definition']};return x
def sig(fn):return {'params':copy.deepcopy(fn['params']),'returns':copy.deepcopy(fn['returns']),'type_params':copy.deepcopy(fn.get('type_params',[]))}
def relations(bundle):
 """All source objects, not only currently reached from one chosen entry.
 References are forensic runtime-independent source projections. Real linker
 verifies visibility/origin for every exported/approved root before publishing.
 """
 origins=locate(bundle);defs={q:at(bundle,v['path'])for q,v in origins.items()if v['section']=='defs'};imports={q:at(bundle,v['path'])for q,v in origins.items()if v['section']=='imports'}
 exports={p['id']+'@'+p['version']+'::'+d for p in bundle['packages']for d in p['exports']};calls=[];unknown=[];unresolved=[];edges=[]
 # IDs are existing stable package-qualified DefIDs / owner-scoped PortIDs.
 # Paths are structural proof locations within the pinned immutable candidate,
 # not invented stable IDs. No separate source is synthesized from the index.
 for q,origin in sorted(origins.items()):
  module=[origin['package'],origin['version'],origin['module']];edges.append({'kind':'contains','from':module,'to':q})
  if q in exports:edges.append({'kind':'export','from':[origin['package'],origin['version']],'to':q})
  for p,t in at(bundle,origin['path']).get('params',{}).items():edges.append({'kind':'contains_port','from':q,'to':[q,p],'declared_type':t})
 for q,node in sorted(defs.items()):
  o=origins[q]
  for rel,kind,n in semantic_nodes(node):
   op=n.get('op');is_target=(kind=='closure_type' and 'target'in n) or (kind=='expr' and op in ('call','closure')) or (kind=='stmt' and op=='spawn')
   if kind=='expr' and op=='invoke':unknown.append({'owner':q,'path':o['path']+list(rel),'reason':'dynamic invoke target unresolved'});continue
   if not is_target:continue
   target=target_q(o,n['target']);row={'kind':op if kind!='closure_type'else 'closure_type','from':q,'to':target,'source_path':o['path']+list(rel),'relative_path':list(rel),'node_sha':sha(n)}
   edges.append({**row})
   if target not in defs and target not in imports:unresolved.append({**row,'reason':'missing stable target'});continue
   if op!='call' or kind!='expr':unknown.append({**row,'reason':'closure/spawn/type reference not automatically migrated'});continue
   p=(defs.get(target) or imports[target])['params'];args=n.get('args',[]);bound=[e['port']for e in args];row['eval_order']=bound;row['bindings']=[]
   for index,e in enumerate(args):
    edge={'kind':'port_bind','from':[q,o['path']+list(rel),'args',index],'to':[target,e['port']],'evaluation_index':index,'expression_sha':sha(e['value']),'expected_type':p.get(e['port'])};row['bindings'].append(edge);edges.append(edge)
   if len(bound)!=len(set(bound)) or set(bound)!=set(p):unresolved.append({**row,'reason':'missing/extra/duplicate stable-port bindings','missing':sorted(set(p)-set(bound)),'extra':sorted(set(bound)-set(p))})
   calls.append(row)
 return {'origins':origins,'definitions':{q:{'signature':sig(v),'content_sha':sha(v)}for q,v in defs.items()},'exports':sorted(exports),'calls':calls,'edges':edges,'unknown':unknown,'unresolved':unresolved}
def forward(r,roots):
 adj={q:set()for q in r['origins']}
 for e in r['edges']:
  if e['kind']in ('call','spawn','closure','closure_type') and e['from']in adj:adj[e['from']].add(e['to'])
 seen=set(roots);todo=list(roots)
 while todo:
  for x in adj.get(todo.pop(),()):
   if x not in seen:seen.add(x);todo.append(x)
 return seen
def reverse(r,changed):
 adj={}
 for e in r['edges']:
  if e['kind']in ('call','spawn','closure','closure_type'):adj.setdefault(e['to'],set()).add(e['from'])
 seen=set(changed);todo=list(changed)
 while todo:
  for x in adj.get(todo.pop(),()):
   if x not in seen:seen.add(x);todo.append(x)
 return seen
class Policies:
 """Independent approved test-policy fixture: host supplies and pins exact bytes.
 Source/candidate are incapable of installing/updating obligations. Production
 approval workflow is outside this prototype; no user approval is invented.
 """
 def __init__(self,doc):
  self.doc=copy.deepcopy(doc);self.hash=sha(self.doc);need(self.doc.get('schema')==SCHEMA and self.doc.get('revision')==1,'E_POLICY','expected approved policy v1')
  self.objects=self.doc['constraints'];need(bool(self.objects) and len({x['id']for x in self.objects})==len(self.objects),'E_POLICY','unique constraint IDs required')
  for c in self.objects:
   need(set(c)=={'id','name','root','interface','effect_ceiling','cases','provenance'} and c['effect_ceiling']==0 and c['cases'],'E_POLICY','invalid independent obligation object')
   need(all(set(case)=={'id','args','expected'} and set(case['args'])==set(c['interface']['params'])for case in c['cases']),'E_POLICY','independent exact inputs must bind declared ports')
 def verify(self):need(sha(self.doc)==self.hash,'E_POLICY','approved spec changed')
 def impact(self,old,new,changed):
  self.verify();out=[]
  for c in self.objects:
   root=c['root'];olddeps=forward(old,[root]);newdeps=forward(new,[root]);dep=sorted(olddeps|newdeps)
   if root not in new['definitions'] or new['definitions'][root]['signature']!=c['interface']:status='needs_reapproval';reason='approved observation boundary removed or signature changed (no automatic spec update)'
   elif set(dep)&set(changed):status='retest_same_spec';reason='implementation dependency changed; rerun unchanged independent obligations'
   else:status='unchanged_dependency';reason='no known direct/transitive implementation dependency changed; full gate still runs all'
   out.append({'constraint_id':c['id'],'spec_revision':self.doc['revision'],'spec_sha':self.hash,'root':root,'status':status,'reason':reason,'dependencies':dep,'touched_dependencies':sorted(set(dep)&set(changed))})
  return out
 def binding_edges(self,r):
  return [{'kind':'observes','from':c['id'],'to':c['root'],'spec_sha':self.hash,'interface':c['interface'],'depends_on':sorted(forward(r,[c['root']]))}for c in self.objects]
class Engine:
 def __init__(self,policy):
  self.policy=policy;self.gate=Gates([{'constraint_id':c['id'],'root':c['root'],'cases':c['cases']}for c in policy.objects]);self.pins={**self.gate.pins,'approved_spec':policy.hash}
 def verify(self,b,r):
  """Actual whole root compile/load to independently checked IR for every
  exported and independently observed root. Multiple roots cover unlinked
  module definitions; no validation on just the current entrypoint.
  """
  self.policy.verify();self.gate.verify_pins();need(not r['unresolved'],'E_REFERENCE',str(r['unresolved'])[:600]);need(not r['unknown'],'E_UNKNOWN','dynamic/closure dependencies unsupported in this prototype')
  roots=sorted(set(r['exports'])|{c['root']for c in self.policy.objects});covered=set();compilations=[];observed=[]
  for root in roots:
   need(root in r['definitions'],'E_REFERENCE','missing declared root')
   bscope=scoped(b,r['origins'][root]);linked,lr=self.gate.link(bscope);graph=linked['graph'];expected=forward(r,[root]);need(set(graph['defs'])|set(graph.get('imports',{}))==expected,'E_ORIGIN','actual linker coverage differs from source relation closure');covered|=expected
   # Source origin rows are checked by reused actual origin-linker execution.
   # Crosscheck each direct call source target and original ordered ports against
   # the actually linked graph, proving relation projection follows real linker.
   for call in r['calls']:
    if call['from']not in graph['defs']:continue
    n=at(graph,['defs',call['from'],*call['relative_path']]);need(n.get('op')=='call' and n.get('target')==call['to'] and [e['port']for e in n['args']]==call['eval_order'],'E_ORIGIN','linked call/port relation mismatch')
   compiler=self.gate.run(self.gate.compiler,{'source':graph},budget=150_000_000);ir=compiler['value'];need(isinstance(ir,dict) and 'functions'in ir and 'entry'in ir and 'ok'not in ir,'E_COMPILE',str(ir)[:700]);
   with tempfile.TemporaryDirectory(dir=HERE)as d:
    p=Path(d)/'checked.json';p.write_bytes(canon(ir));v=subprocess.run([str(self.gate.runner),'check-ir',str(p)],capture_output=True,timeout=30);need(v.returncode==0 and json.loads(v.stdout).get('ok')is True,'E_COMPILE','independent checked IR loader rejected');
    entry=next(x for x in ir['functions']if x['id']==root);compilations.append({'root':root,'source_sha':sha(graph),'ir_sha':sha(ir),'link_steps':lr['steps'],'compile_steps':compiler['steps'],'reached':sorted(expected),'effect_mask':entry['effect_mask']})
    for c in self.policy.objects:
     if c['root']!=root:continue
     need(c['interface']==r['definitions'][root]['signature'],'E_RECONFIRM','approved observation root interface changed');need(entry['effect_mask'] & ~c['effect_ceiling']==0,'E_VALIDATOR','approved effect ceiling changed')
     for case in c['cases']:
      a=self.gate.run(p,case['args'],root,budget=15_000_000);row={'constraint_id':c['id'],'case':case['id'],'actual_sha':sha(a['value']),'expected_sha':sha(case['expected']),'actual_steps':a['steps'],'passed':a['value']==case['expected']}
      if not row['passed']:
       # Exact expected value never changed; include first differing result/row
       # as bounded actionable evidence, not rewrite the approval from candidate.
       mismatch={'actual':a['value'],'expected':case['expected']};err=Error('E_VALIDATOR',f"independent constraint {c['id']} case {case['id']} failed");err.evidence={'compiled':compilations,'failed_case':row,'mismatch':mismatch,'spec_sha':self.policy.hash};raise err
      observed.append(row)
   self.gate.verify_pins()
  need(set(r['origins'])<=covered,'E_UNCOVERED','some source definitions/imports absent from all tested roots');need(len(observed)==sum(len(c['cases'])for c in self.policy.objects),'E_POLICY','missing actual obligations')
  return {'mode':'verified_ir_vm','program_sha':sha(b),'spec_sha':self.policy.hash,'pins':self.pins,'compilations':compilations,'observed':observed,'status':'tested','covered':sorted(covered)}
def edit_plan(base,policy,req):
 """Private additive candidate only. Existing stable IDs, explicit default or
 exact node preconditions. No automatic business-spec changes. No silent
 effectful argument deletion or dynamic target migration.
 """
 old=relations(base);b=copy.deepcopy(base);q=req.get('definition_id');need(q in old['definitions'],'E_REFERENCE','unknown source definition');p=old['origins'][q]['path'];fn=at(b,p);op=req.get('op');changes=[];direct=[]
 schemas={'add_port':{'op','definition_id','port','type','default_literal'},'remove_port':{'op','definition_id','port'},'retype_port':{'op','definition_id','port','type'},'replace_primitive':{'op','definition_id','relative_path','old_node_sha','new_name'},'extract_comparison':{'op','definition_id','relative_path','old_node_sha','new_def','ports','returns'},'remove_definition':{'op','definition_id'}}
 need(op in schemas and set(req)==schemas[op],'E_EDIT','unsupported operation or extra field; policy is not editable by source transaction')
 if op in ('add_port','remove_port','retype_port'):
  port=req['port'];need(isinstance(port,str)and bool(port),'E_EDIT','invalid stable PortID');need(not old['unknown'],'E_UNKNOWN','cannot safely migrate unknown dynamic/closure references');callers=[c for c in old['calls']if c['to']==q]
  if op=='add_port':
   need(port not in fn['params'],'E_EDIT','port exists');fn['params'][port]=copy.deepcopy(req['type'])
   for c in callers:
    n=at(b,c['source_path']);need(sha(n)==c['node_sha'],'E_STALE','actual call object differs');n['args'].append({'port':port,'value':{'op':'const','value':copy.deepcopy(req['default_literal'])}});direct.append({'from':c['from'],'to':q,'path':c['source_path'],'before':c['eval_order'],'after':c['eval_order']+[port],'action':'append_explicit_literal','node_sha':c['node_sha'],'new_node_sha':sha(n)})
  elif op=='remove_port':
   need(port in fn['params'],'E_EDIT','missing port');need(not any(k=='expr'and n.get('op')=='ref'and n.get('id')==port for _,k,n in semantic_nodes(fn)),'E_PORT_IN_USE','body references the stable port; explicit body migration required')
   for c in callers:
    n=at(b,c['source_path']);need(sha(n)==c['node_sha'],'E_STALE','actual call object differs');es=[e for e in n['args']if e['port']==port];need(len(es)==1 and es[0]['value'].get('op')=='const','E_EFFECT','refuse dropping a nonliteral argument/effect');n['args']=[e for e in n['args']if e['port']!=port];direct.append({'from':c['from'],'to':q,'path':c['source_path'],'before':c['eval_order'],'after':[x for x in c['eval_order']if x!=port],'action':'remove_unused_literal','node_sha':c['node_sha'],'new_node_sha':sha(n)})
   del fn['params'][port]
  else:
   need(port in fn['params'],'E_EDIT','missing port');fn['params'][port]=copy.deepcopy(req['type'])
   for c in callers:direct.append({'from':c['from'],'to':q,'path':c['source_path'],'port':port,'action':'recheck_type_no_guessed_conversion','old_expected_type':old['definitions'][q]['signature']['params'][port],'new_expected_type':req['type']})
 elif op=='replace_primitive':
  n=at(fn,req['relative_path']);need(n.get('op')=='prim'and sha(n)==req['old_node_sha'],'E_STALE','exact primitive precondition differs');need(isinstance(req['new_name'],str),'E_EDIT','bad primitive');n['name']=req['new_name']
 elif op=='extract_comparison':
  # One structural composition transaction: new ordinary definition, same
  # strict comparator, actual prior argument expressions connected in the
  # same evaluation order. Do not extract short-circuit boolean/host effects.
  n=at(fn,req['relative_path']);need(n.get('op')=='prim'and n.get('name')in ('lt','le','gt','ge','eq','ne')and sha(n)==req['old_node_sha'],'E_STALE','exact strict comparison precondition differs');new_name=req['new_def'];ports=req['ports'];need(isinstance(new_name,str)and bool(new_name)and isinstance(ports,list)and len(ports)==len(n['args'])==2 and all(set(x)=={'id','type'} and isinstance(x['id'],str)and bool(x['id'])for x in ports)and len({x['id']for x in ports})==2 and req['returns']=='bool','E_EDIT','exact two declared ordered ports required')
  o=old['origins'][q];qualified=o['package']+'@'+o['version']+'::'+new_name;need(qualified not in old['origins'],'E_EDIT','definition ID already allocated');owner=at(b,p[:-1]);owner[new_name]={'params':{x['id']:copy.deepcopy(x['type'])for x in ports},'returns':'bool','body':[{'op':'end','value':{'op':'prim','name':n['name'],'args':[{'op':'ref','id':x['id']}for x in ports]}}]}
  supplied=copy.deepcopy(n['args']);before=sha(n);n.clear();n.update({'op':'call','target':new_name,'args':[{'port':x['id'],'value':v}for x,v in zip(ports,supplied)]});direct.append({'from':q,'to':qualified,'path':p+req['relative_path'],'action':'new_definition_connected_ordered_prior_exprs','node_sha':before,'new_node_sha':sha(n),'eval_order':[x['id']for x in ports],'expression_sha':[sha(v)for v in supplied]})
 else:
  o=old['origins'][q];del at(b,p[:-1])[p[-1]]
  pkg=at(b,p[:2]);pkg['exports']=[d for d in pkg['exports']if d!=o['definition']]
 new=relations(b);changed=sorted(k for k in set(old['definitions'])|set(new['definitions'])if old['definitions'].get(k)!=new['definitions'].get(k));closure=sorted(reverse(old,changed)|reverse(new,changed));impact=policy.impact(old,new,changed)
 sigchanges=sorted(k for k in changed if old['definitions'].get(k,{}).get('signature')!=new['definitions'].get(k,{}).get('signature'));pending=[x for x in impact if x['status']=='needs_reapproval'];release_boundary=[q for q in sigchanges if q in old['exports']or q in new['exports']]
 return b,new,{'base_bundle_sha':sha(base),'candidate_bundle_sha':sha(b),'request':copy.deepcopy(req),'changed_definitions':changed,'reverse_dependency_closure':closure,'signature_changed':sigchanges,'direct_call_migrations':direct,'constraints':impact,'pending_approval':pending,'unresolved':new['unresolved'],'workspace_only_release_review':release_boundary,'spec_sha':policy.hash,'relation_sha':sha(new),'state':'draft_requires_checks'}
class Project:
 """One authority plus immutable approved policy, shared publication CAS.
 Optional source-profile adapter changes source admission and snapshot fields,
 never the head/history/approved storage or publication implementation.
 Legacy bundle profile preserves its existing serialized snapshots.
 """
 def __init__(self,path,policy,profile=None,*,readonly=False,create=True):
  self.policy=policy;self.profile=profile;self.engine=Engine(policy) if profile is None else profile.engine;self.readonly=readonly
  if readonly or not create:
   self.db=sqlite3.connect(Path(path).resolve().as_uri()+('?mode=ro' if readonly else '?mode=rw'),uri=True,timeout=30,isolation_level=None)
   if readonly:self.db.execute('PRAGMA query_only=ON')
  else:
   self.db=sqlite3.connect(path,timeout=30,isolation_level=None);self.db.execute('PRAGMA journal_mode=WAL');self.db.execute('PRAGMA synchronous=FULL');self.db.execute('CREATE TABLE IF NOT EXISTS approved(single INTEGER PRIMARY KEY CHECK(single=1),digest TEXT,data BLOB)');self.db.execute('CREATE TABLE IF NOT EXISTS head(single INTEGER PRIMARY KEY CHECK(single=1),id TEXT,rev INTEGER,digest TEXT,snapshot BLOB)');self.db.execute('CREATE TABLE IF NOT EXISTS history(rev INTEGER PRIMARY KEY,digest TEXT,snapshot BLOB)')
  if not readonly:self.db.execute('PRAGMA synchronous=FULL')
 def close(self):self.db.close()
 def require_policy(self):
  self.policy.verify();row=self.db.execute('SELECT digest,data FROM approved WHERE single=1').fetchone();need(row is not None and row[0]==self.policy.hash and sha(json.loads(row[1]))==self.policy.hash,'E_POLICY','host approved specification pin missing or differs')
 def source(self,s):return s['bundle'] if self.profile is None else self.profile.source(s)
 def snapshot(self,b,rev,id,parent,release,receipt,relation_report):
  if self.profile is not None:return self.profile.snapshot(b,rev,id,parent,receipt,relation_report)
  return {'schema':'bind-workspace-relationship-revision-v1','store_id':id,'revision':rev,'parent':parent,'status':'unpublished_workspace','bundle':b,'package_locks':pkg_lock(b),'original_release_locks':release,'approved_spec_sha':self.policy.hash,'engine_pins':self.engine.pins,'relation_report':relation_report,'gate':receipt}
 def _insert_initial(self,s):
  need(not self.readonly,'E_READONLY','authority is read-only');self.db.execute('BEGIN IMMEDIATE')
  try:
   need(not self.db.execute('SELECT 1 FROM head').fetchone(),'E_STALE','already initialized')
   self.policy.verify()
   self.db.execute('INSERT INTO approved VALUES(1,?,?)',(self.policy.hash,canon(self.policy.doc)))
   self.db.execute('INSERT INTO head VALUES(1,?,?,?,?)',(s['store_id'],s['revision'],sha(s),canon(s)))
   self.db.execute('COMMIT')
  except BaseException:self.db.execute('ROLLBACK');raise
  return s
 def init(self,b):
  need(not self.readonly,'E_READONLY','authority is read-only')
  need(not self.db.execute('SELECT 1 FROM head').fetchone(),'E_STALE','already initialized')
  if self.profile is not None:
   receipt,report=self.profile.initialize(b);s=self.snapshot(b,1,uuid.uuid4().hex,None,None,receipt,report)
  else:
   r=relations(b);imp=self.policy.impact(r,r,[]);need(not any(x['status']=='needs_reapproval'for x in imp),'E_RECONFIRM','initial approved boundary mismatch');v=self.engine.verify(b,r)
   s=self.snapshot(b,1,uuid.uuid4().hex,None,pkg_lock(b),v,{'relation_sha':sha(r),'constraint_edges':self.policy.binding_edges(r)})
  return self._insert_initial(s)
 def _verify_snapshot(self,s,id,rev,digest):
  need(s['revision']==rev and sha(s)==digest and s['store_id']==id and s['approved_spec_sha']==self.policy.hash and s['engine_pins']==self.engine.pins,'E_STORE','identity or exact pin mismatch')
  if self.profile is not None:self.profile.verify_snapshot(s)
  else:need(s.get('schema')=='bind-workspace-relationship-revision-v1' and pkg_lock(s['bundle'])==s['package_locks'],'E_STORE','wrong source profile or package pin')
  return s
 def _verify_engine(self):
  if self.profile is None:self.engine.gate.verify_pins()
  else:self.engine.verify_pins()
 def head(self,id):
  self.require_policy();self._verify_engine();row=self.db.execute('SELECT id,rev,digest,snapshot FROM head WHERE single=1').fetchone();need(row is not None and row[0]==id,'E_STORE','no matching authority head');return self._verify_snapshot(json.loads(row[3]),id,row[1],row[2])
 def historical(self,id,rev,digest):
  h=self.head(id)
  if h['revision']==rev:need(sha(h)==digest,'E_STALE','historical digest differs');return h
  row=self.db.execute('SELECT digest,snapshot FROM history WHERE rev=?',(rev,)).fetchone();need(row is not None and row[0]==digest,'E_STALE','historical revision/digest not found');return self._verify_snapshot(json.loads(row[1]),id,rev,digest)
 def preview(self,id,rev,digest,req):
  old=self.head(id);need((old['revision'],sha(old))==(rev,digest),'E_STALE','candidate base changed')
  if self.profile is not None:return self.profile.plan(old,req)[2]
  return edit_plan(old['bundle'],self.policy,req)[2]
 def _publish(self,old,s):
  need(not self.readonly,'E_READONLY','authority is read-only');id=old['store_id'];rev=old['revision'];digest=sha(old)
  need(s['store_id']==id and s['revision']==rev+1 and s['parent']==digest,'E_STORE','candidate ancestry differs')
  self._verify_snapshot(s,id,rev+1,sha(s));self.db.execute('BEGIN IMMEDIATE')
  try:
   self.require_policy();self._verify_engine();row=self.db.execute('SELECT id,rev,digest,snapshot FROM head WHERE single=1').fetchone()
   need(row is not None and row[:3]==(id,rev,digest) and sha(json.loads(row[3]))==digest,'E_STALE','changed while actual gates ran')
   self.db.execute('INSERT INTO history VALUES(?,?,?)',(rev,digest,row[3]));v=self.db.execute('UPDATE head SET rev=?,digest=?,snapshot=? WHERE single=1 AND id=? AND rev=? AND digest=?',(rev+1,sha(s),canon(s),id,rev,digest));need(v.rowcount==1,'E_STALE','CAS lost');self.db.execute('COMMIT')
  except BaseException:self.db.execute('ROLLBACK');raise
  return s
 def commit(self,id,rev,digest,req,*,mode='workspace-snapshot',preview_token=None):
  need(not self.readonly,'E_READONLY','authority is read-only');need(mode=='workspace-snapshot','E_VERSION','published revisions immutable; explicit workspace only')
  old=self.head(id);need((old['revision'],sha(old))==(rev,digest),'E_STALE','candidate base changed')
  if self.profile is not None:
   b,prepared,report=self.profile.plan(old,req);self.profile.require_ready(report,preview_token)
   receipt,report=self.profile.validate(old,b,prepared,report);s=self.snapshot(b,rev+1,id,digest,None,receipt,report)
  else:
   b,r,report=edit_plan(old['bundle'],self.policy,req)
   if report['pending_approval']:
    e=Error('E_RECONFIRM','approved observation interface requires explicit independent approval');e.evidence=report;raise e
   if report['unresolved']:
    e=Error('E_REFERENCE','candidate has unresolved reference/port bindings');e.evidence=report;raise e
   receipt=self.engine.verify(b,r);report['state']='all_configured_gates_tested';report['constraint_edges']=self.policy.binding_edges(r);s=self.snapshot(b,rev+1,id,digest,old['original_release_locks'],receipt,report)
  return self._publish(old,s)
