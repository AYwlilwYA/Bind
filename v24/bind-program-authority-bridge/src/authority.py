"""The existing BundleStore/Project snapshot -> one common ProgramPin.
No new authority, DB schema or syntax. Frozen revision read-only adapter and
optional host write delegation to the already implemented Project.commit.
Derived artifact envelopes are outside the hashed authoritative snapshot.
"""
from __future__ import annotations
import copy,json,sqlite3,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1];ROOT=HERE.parent
REL=ROOT/'bind-relation-constraint-probe';sys.path.insert(0,str(REL/'src'))
from relations import Error,need,canon,sha,file_sha,pkg_lock,relations,Policies,Engine,Project,scoped,forward
DB=REL/'evidence/inventory.workspace.sqlite';POLICY=REL/'evidence/approved-policy.json';STORE_ID='0c3ec771db474ef1aca1f07d14b2a458';HEAD_SHA='428f1663401c0c81058e7f475e8529a91428b8bb1eabe9d823dd4c6d6b5d0fca';APPROVED_SHA='0b31a27095b32ef38b9ad0fabbf07cef725c388c528ba324ee4850dab8ff8006'
PIN_KEYS={'store_id','revision','snapshot_sha256','source_sha256','source_schema'}
def program_pin(s):
 return {'store_id':s['store_id'],'revision':s['revision'],'snapshot_sha256':sha(s),'source_sha256':sha(s['bundle']),'source_schema':s['bundle']['schema']}
def same_pin(expected,actual):
 need(isinstance(expected,dict)and set(expected)==PIN_KEYS and type(expected['revision'])is int and expected['revision']>0,'E_PIN','invalid exact ProgramPin')
 need(expected==actual,'E_STALE','derived evidence or request belongs to another ProgramPin')
def endpoint_revision(pin):return 'workspace:'+pin['store_id']+':'+str(pin['revision'])
def check_envelope_pin(pin,envelope):
 """Common minimal pin precondition ONLY; not semantic/ABI/effect admission."""
 need(isinstance(envelope,dict)and 'program'in envelope,'E_PIN','derived envelope missing program pin');same_pin(pin,envelope['program']);return True
def fixed_write(path,x):
 """Never overwrite a derived artifact in the candidate proof folder."""
 with path.open('xb')as f:f.write(canon(x))
 return {'file':path.name,'canonical_sha256':sha(x),'raw_sha256':file_sha(path)}
class ProgramAuthority:
 """Only actual existing Project authority. Frozen inspection uses immutable
 SQLite read-only URI (requires no WAL sidecar); live read uses read transaction
 mode=ro, never opens a new or cloned authority. Trust expected id/spec externally.
 """
 def __init__(self,path,policy,*,expected_store_id,expected_approved_sha256,expected_frozen_head_sha256=None,allow_write=False):
  self.path=Path(path).resolve();need(self.path.is_file(),'E_STORE','existing program authority required');self.policy=policy;self.expected_id=expected_store_id;self.engine=Engine(policy);self.frozen=expected_frozen_head_sha256 is not None;self.allow_write=allow_write
  self.policy.verify();need(policy.hash==expected_approved_sha256,'E_POLICY','host approved spec pin differs');need(not(self.frozen and allow_write),'E_READONLY','frozen evidence cannot be writable')
  if self.frozen:need(not any(Path(str(self.path)+s).exists() for s in ('-wal','-shm','-journal')),'E_STORE','frozen read requires checkpointed SQLite DB (no sidecars)')
  uri=self.path.as_uri()+'?mode=ro'+('&immutable=1'if self.frozen else '')
  self.reader=sqlite3.connect(uri,uri=True,isolation_level=None,timeout=30);self.reader.execute('PRAGMA query_only=ON')
  self.expected_frozen_head_sha256=expected_frozen_head_sha256
  if self.frozen:need(self.head_pin()['snapshot_sha256']==expected_frozen_head_sha256,'E_STORE','frozen host head digest differs')
 def close(self):self.reader.close()
 def _read(self,revision=None):
  self.policy.verify();self.engine.gate.verify_pins();self.reader.execute('BEGIN')
  try:
   ap=self.reader.execute('SELECT digest,data FROM approved WHERE single=1').fetchone();need(ap is not None and ap[0]==self.policy.hash==sha(json.loads(ap[1])),'E_POLICY','authoritative approved policy pin differs')
   row=self.reader.execute('SELECT id,rev,digest,snapshot FROM head WHERE single=1').fetchone();need(row is not None and row[0]==self.expected_id,'E_STORE','host program authority identity differs')
   if revision is not None and revision!=row[1]:
    old=self.reader.execute('SELECT rev,digest,snapshot FROM history WHERE rev=?',(revision,)).fetchone();need(old is not None,'E_NOT_FOUND','immutable revision not retained');row=(self.expected_id,*old)
   s=json.loads(row[3]);need(row[:3]==(s['store_id'],s['revision'],sha(s)) and s['store_id']==self.expected_id and s['schema']=='bind-workspace-relationship-revision-v1','E_STORE','snapshot identity/integrity differs')
   need(s['bundle']['schema']=='bind-bundle-v1' and s['approved_spec_sha']==self.policy.hash and s['engine_pins']==self.engine.pins and s['gate']['pins']==self.engine.pins and s['gate']['spec_sha']==self.policy.hash and s['gate']['program_sha']==sha(s['bundle']) and s['gate']['status']=='tested' and pkg_lock(s['bundle'])==s['package_locks'],'E_STORE','stored source or actual gate/policy pin mismatch')
   self.reader.execute('COMMIT');return s
  except BaseException:self.reader.execute('ROLLBACK');raise
 def head_pin(self):return program_pin(self._read())
 def historical_pin(self,revision):return program_pin(self._read(revision))
 def read(self,pin,*,require_head=True):
  need(isinstance(pin,dict)and set(pin)==PIN_KEYS,'E_PIN','exact ProgramPin required');s=self._read(None if require_head else pin['revision']);same_pin(pin,program_pin(s));return s
 def query_input(self,pin,*,historical=False):
  """Input to same existing object_view.query, no second query/schema. Return
  detached source and exact workspace identity. Stored gate not revalidated."""
  s=self.read(pin,require_head=not historical)
  return {'program':copy.deepcopy(pin),'source':copy.deepcopy(s['bundle']),'authority':{**pin,'status':s['status'],'validation':'stored_gate_not_revalidated'},'approved_spec':{'id':self.policy.doc['id'],'revision':self.policy.doc['revision'],'sha256':self.policy.hash}}
 def relation_view(self,pin,*,historical=False):
  s=self.read(pin,require_head=not historical);r=relations(s['bundle']);stored=s['relation_report'];edges=self.policy.binding_edges(r)
  need(stored['relation_sha']==sha(r) and stored['constraint_edges']==edges,'E_STORE','derived relation projection differs from stored gate evidence')
  return {'schema':'bind.relationship-evidence-v1','program':pin,'relationship_sha256':sha(r),'approved_spec_sha256':self.policy.hash,'constraint_edges':edges,'relations':r,'last_impact':stored,'grade':'stored_gate_verified_integrity_not_rerun'}
 def materialize_checked(self,pin,root,out,*,historical=False):
  """Re-run actual existing linker/lower/independent loader for a previously
  admitted scope; require actual source+IR hashes match the immutable gate.
  Never take unchecked/external-supplied descriptor as source or authority.
  """
  s=self.read(pin,require_head=not historical);b=s['bundle'];r=relations(b);record=next((x for x in s['gate']['compilations']if x['root']==root),None);need(record is not None and root in r['definitions'],'E_SCOPE','scope was not an actually admitted root')
  g,lr=self.engine.gate.link(scoped(b,r['origins'][root]));graph=g['graph'];need(sha(graph)==record['source_sha']and set(graph['defs'])|set(graph.get('imports',{}))==forward(r,[root])and sorted(record['reached'])==sorted(forward(r,[root])),'E_ORIGIN','derived actual root graph/coverage differs from stored gate')
  compiler=self.engine.gate.run(self.engine.gate.compiler,{'source':graph},budget=150_000_000);ir=compiler['value'];need(sha(ir)==record['ir_sha'],'E_COMPILE','actual checked IR differs from stored approval');out=Path(out);out.mkdir(parents=True,exist_ok=True)
  files={};files['ir']=fixed_write(out/'checked-ir.json',ir);files['linker_receipt']=fixed_write(out/'actual-linker-receipt.json',lr);files['compiler_receipt']=fixed_write(out/'actual-compiler-receipt.json',compiler)
  v=subprocess.run([str(self.engine.gate.runner),'check-ir',str(out/'checked-ir.json')],capture_output=True,timeout=30);checked=json.loads(v.stdout);need(v.returncode==0 and checked.get('ok')is True,'E_COMPILE','actual independent IR loader refused');files['checker_receipt']=fixed_write(out/'actual-checker-receipt.json',checked)
  self.engine.gate.verify_pins();checked_pin={'program':pin,'resolved_graph_sha256':record['source_sha'],'checked_ir_sha256':record['ir_sha'],'checked_ir_raw_sha256':files['ir']['raw_sha256'],'compiler_sha256':self.engine.pins['compiler_ir'],'checker_sha256':self.engine.pins['runner'],'origin_receipt_sha256':files['linker_receipt']['canonical_sha256'],'admission_profile':'bind-schema1-checked-ir-v1'}
  envelope={'schema':'bind.checked-program-evidence-v1','program':pin,'scope_root_def_id':root,'checked':checked_pin,'files':files,'approved_spec_sha256':self.policy.hash,'stored_compilation_sha256':sha(record),'grade':'actual_link_compile_independent_checked_loader','semantic_rules_scope':'legacy compiler IR and checker binary pinned; no separate canonical unified rules artifact'};fixed_write(out/'checked-program-evidence.json',envelope);return envelope
 def verify_checked(self,pin,envelope,out,*,historical=False):
  """Exact pin/hash and independent IR admission. The compiler materializer
  above was actual; this method checks against source revision's stored gate.
  Not an authorization for unknown business constraints or native code."""
  s=self.read(pin,require_head=not historical);check_envelope_pin(pin,envelope);need(envelope.get('schema')=='bind.checked-program-evidence-v1' and envelope['approved_spec_sha256']==self.policy.hash,'E_PIN','wrong checked evidence schema/policy');c=envelope['checked'];same_pin(pin,c['program'])
  root=envelope['scope_root_def_id'];rec=next((x for x in s['gate']['compilations']if x['root']==root),None);need(rec is not None and envelope['stored_compilation_sha256']==sha(rec),'E_PIN','checked evidence root scope mismatch');need(c['resolved_graph_sha256']==rec['source_sha'] and c['checked_ir_sha256']==rec['ir_sha'] and c['compiler_sha256']==self.engine.pins['compiler_ir'] and c['checker_sha256']==self.engine.pins['runner'],'E_PIN','checked scope/artifact/engine mismatch')
  paths={};data={};out=Path(out).resolve()
  for k,expected_name in [('ir','checked-ir.json'),('linker_receipt','actual-linker-receipt.json'),('compiler_receipt','actual-compiler-receipt.json'),('checker_receipt','actual-checker-receipt.json')]:
   f=envelope['files'][k];need(f['file']==expected_name,'E_PIN','unexpected artifact path');p=out/expected_name;need(p.is_file()and not p.is_symlink()and file_sha(p)==f['raw_sha256'],'E_PIN','derived artifact bytes differ');x=json.loads(p.read_bytes());need(sha(x)==f['canonical_sha256'],'E_PIN','derived canonical object differs');paths[k]=p;data[k]=x
  need(c['checked_ir_raw_sha256']==file_sha(paths['ir']) and sha(data['ir'])==rec['ir_sha'] and data['compiler_receipt']['ok'] is True and data['compiler_receipt']['value']==data['ir'] and data['linker_receipt']['ok'] is True and sha(data['linker_receipt']['value']['graph'])==rec['source_sha'] and sha(data['linker_receipt'])==c['origin_receipt_sha256'] and data['checker_receipt']['ok']is True,'E_PIN','actual derived receipt binding differs')
  v=subprocess.run([str(self.engine.gate.runner),'check-ir',str(paths['ir'])],capture_output=True,timeout=30);need(v.returncode==0 and json.loads(v.stdout).get('ok')is True,'E_COMPILE','independent checked IR admission failed');self.engine.gate.verify_pins();return paths['ir']
 def publish(self,pin,request,*,mode='workspace-snapshot'):
  """Write service may opt in on the SAME live DB. No new DB/authority or
  storage implementation. Current frozen candidate purposely disables writes.
  Project.commit validates spec/relations/type/business gate then exact CAS.
  """
  self.read(pin,require_head=True);need(self.allow_write and not self.frozen,'E_READONLY','program is a read-only pinned projection');project=Project(self.path,self.policy)
  try:new=project.commit(pin['store_id'],pin['revision'],pin['snapshot_sha256'],request,mode=mode)
  finally:project.close()
  return program_pin(new)
def current_frozen():return ProgramAuthority(DB,Policies(json.loads(POLICY.read_bytes())),expected_store_id=STORE_ID,expected_approved_sha256=APPROVED_SHA,expected_frozen_head_sha256=HEAD_SHA)
