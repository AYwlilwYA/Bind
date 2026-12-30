"""A disposable, bounded navigation view; all identities come from Bind query."""
from __future__ import annotations
import argparse,json,os,subprocess,tempfile,selectors,time,hashlib,sys,stat
from pathlib import Path

def wire(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def fail(code,msg):return {'ok':False,'code':code,'error':msg},1
def register(subs):
 p=subs.add_parser('inspect',help='Bounded current project navigation (read-only; no code bodies)')
 g=p.add_mutually_exclusive_group(required=True)
 for s in ('source','workspace','package','index-cache'):g.add_argument('--'+s,type=Path)
 p.add_argument('--capabilities',action='store_true',help='Same exact standard capability card; workspace and ProgramPin only')
 p.add_argument('--historical',action='store_true',help='Only with --capabilities: exact historical accepted pin')
 p.add_argument('--index-relation',choices=('self','incoming','outgoing','context','compact-context','node','role-record','role-field','callable-interface','closed-callable-target','atomic-constraint','atomic-guard-refs','callable-signature-impact','port-history','lock-package','lock-revision','lock-port-history','statement-block','statement-node-history','definition-history','copy-target-origin','copy-source-history','copy-audit-history','cross-copy-target-origin','cross-copy-source-history','cross-copy-audit-history','static-port-retirement','static-port-addition','graph-edit-event','graph-node-move-history','graph-port-display-history'),help='One exact derived local index relation, no source graph read')
 p.add_argument('--role-id',help='Exact original RoleID in existing role index')
 p.add_argument('--field-id',help='Exact original FieldID in existing role index')
 p.add_argument('--owner-port-id',help='Exact owning PortID of a declared callable interface')
 p.add_argument('--owner-return-def-id',help='Exact declaring DefID of the returned callable interface')
 p.add_argument('--package-coordinate',help='Exact locked package coordinate in current/accepted lineage')
 p.add_argument('--lock-revision',help='Exact accepted lock-upgrade revision number (not arbitrary version)')
 p.add_argument('--port-id',help='Exact static or callable interface PortID for one accepted live/retired declaration')
 p.add_argument('--block-id',help='Exact original BlockID in statement editor profile')
 p.add_argument('--node-id',help='Exact original NodeID for local detail or NodeID/BlockID for history')
 p.add_argument('--node-sha256',help='Required with node detail: exact fingerprint from same-pin compact-context row')
 p.add_argument('--graph-edit-revision',help='Exact accepted original graph edit revision')
 p.add_argument('--cross-source-coordinate',help='Exact foreign StoreID:snapshot SHA:NodeID from accepted cross audit')
 p.add_argument('--copy-audit-sha',help='Exact original clipboard audit digest')
 p.add_argument('--constraint-id',help='Exact canonical atomic commit ConstraintID')
 p.add_argument('--index-context-sha256',help='Previously returned exact relation/definition context digest; required for continuation')
 for s in ('pin','library-lock','library-dir'):p.add_argument('--'+s,type=Path)
 p.add_argument('--package-entry')
 p.add_argument('--definition',action='append',default=[],help='Exact definition ID; repeat at most four times')
 p.add_argument('--offset',type=int,default=0)
 p.add_argument('--max-bytes',type=int,default=8192)
 p.add_argument('--limit',type=int,default=4)
 p.add_argument('--references',action='store_true',help='Include explicit edge pages; existing source query may scan all definitions')
 p.add_argument('--nodes',action='store_true',help='Include authoritative stable node identity pages for selected workspace definitions')

def register_compare(subs):
 p=subs.add_parser('compare-impact',help='Read-only authenticated exact history impact, not a re-proposal or commit')
 p.add_argument('--index-cache',type=Path,required=True)
 p.add_argument('--base-pin',type=Path,required=True)
 p.add_argument('--pin',type=Path,required=True,help='Exact current selected accepted ProgramPin, not implicit head')
 p.add_argument('--history-pin',type=Path,action='append',default=[],help='Exact intervening accepted pins when cache lineage does not already supply them')
 p.add_argument('--node-id',help='Exact original stable literal NodeID or statement-history BlockID')
 p.add_argument('--graph-edit-history',action='store_true',help='Exact adjacent original graph edit history')
 p.add_argument('--graph-edit-revision',help='Exact accepted graph edit revision')
 p.add_argument('--static-signature-history',action='store_true',help='Exact adjacent original static PortID signature lifecycle')
 p.add_argument('--port-id',help='Exact stable PortID for --static-signature-history')
 p.add_argument('--copy-history',action='store_true',help='Exact original accepted copy provenance history only')
 p.add_argument('--definition-history',action='store_true',help='Exact stable definition accepted history only')
 p.add_argument('--all-root-dependency-impact',action='store_true',help='One bounded authenticated reverse-call pass routes every approved ordinary root for recheck; not an approval transfer')
 p.add_argument('--dependency-impact',action='store_true',help='Bounded explicit static dependency paths over exact accepted history; not an edit or authorization')
 p.add_argument('--definition-id',help='Exact stable qualified DefID for --definition-history')
 p.add_argument('--statement-impact',action='store_true',help='Exact original statement request read-set history (not planner or approval)')
 p.add_argument('--request-file',type=Path,help='Original explicit statement insert/delete request; only with --statement-impact')
 p.add_argument('--statement-history',action='store_true',help='Exact statement editor history only; not original small-submit planner')
 p.add_argument('--max-bytes',type=int,default=65536)

def compare_impact(a,*,entry,release,cli_sha):
 if not 4096<=a.max_bytes<=65536 or len(a.history_pin)>15:return fail('E_INPUT','Bounded output and at most 15 exact intervening pins')
 if a.all_root_dependency_impact:
  if any((a.dependency_impact,a.definition_id,a.graph_edit_history,a.graph_edit_revision,a.static_signature_history,a.port_id,a.copy_history,a.definition_history,a.statement_history,a.statement_impact,a.request_file,a.node_id,a.history_pin)):return fail('E_INPUT','All-root impact requires only exact adjacent accepted pins')
 elif a.dependency_impact:
  if not a.definition_id or any((a.graph_edit_history,a.graph_edit_revision,a.static_signature_history,a.port_id,a.copy_history,a.definition_history,a.statement_history,a.statement_impact,a.request_file,a.node_id)):return fail('E_INPUT','Choose exact one DefID for dependency impact')
 elif a.graph_edit_history:
  if not a.graph_edit_revision or any((a.static_signature_history,a.port_id,a.copy_history,a.definition_history,a.statement_history,a.statement_impact,a.definition_id,a.request_file,a.node_id,a.history_pin)):return fail('E_INPUT','Choose one adjacent graph edit revision history')
 elif a.graph_edit_revision:return fail('E_INPUT','--graph-edit-revision requires --graph-edit-history')
 elif a.static_signature_history:
  if not a.port_id or any((a.copy_history,a.definition_history,a.statement_history,a.statement_impact,a.definition_id,a.request_file,a.node_id,a.history_pin)):return fail('E_INPUT','Choose exact one adjacent static signature PortID history')
 elif a.port_id:return fail('E_INPUT','--port-id requires --static-signature-history')
 elif not ((a.copy_history and a.node_id is not None and not a.definition_history and not a.statement_history and not a.statement_impact and a.definition_id is None and a.request_file is None)or(not a.copy_history and ((a.definition_history and a.definition_id is not None and not a.statement_impact and not a.statement_history and a.node_id is None and a.request_file is None)or(not a.definition_history and a.definition_id is None and ((a.statement_impact and a.request_file is not None and a.node_id is None and not a.statement_history)or(not a.statement_impact and a.node_id is not None and a.request_file is None)))))):return fail('E_INPUT','Choose exact copy, definition, statement history or existing NodeID mode')
 entry=Path(entry).resolve();helper=entry.parent/('standard_root_goal_impact.py' if a.all_root_dependency_impact else 'graph_index_v34.py');manifest=entry.parent/'PACK-MANIFEST.json'
 try:
  if manifest.is_symlink()or manifest.stat().st_size>64*1024*1024 or helper.is_symlink():raise ValueError()
  m=json.loads(manifest.read_bytes());rel=str(helper.relative_to(entry.parent.parent));rec=m['files'][rel]
  if helper.stat().st_size!=rec['bytes']or hashlib.sha256(helper.read_bytes()).hexdigest()!=rec['sha256']:raise ValueError()
  if a.all_root_dependency_impact:
   index=entry.parent/'graph_index_v34.py';ir=m['files'][str(index.relative_to(entry.parent.parent))]
   if index.is_symlink()or index.stat().st_size!=ir['bytes']or hashlib.sha256(index.read_bytes()).hexdigest()!=ir['sha256']:raise ValueError()
 except (OSError,ValueError,KeyError,TypeError):return fail('E_ENGINE','Exact installed authenticated index helper unavailable')
 try:
  supplied=[]
  with tempfile.TemporaryDirectory(prefix='bind-owner-impact-pins-')as td:
   out=[]
   for i,path in enumerate([a.base_pin,a.pin,*a.history_pin]):
    fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK)
    with os.fdopen(fd,'rb')as f:
     st=os.fstat(f.fileno())
     if not stat.S_ISREG(st.st_mode)or st.st_size>65536:raise ValueError()
     raw=f.read(65537)
     if len(raw)>65536:raise ValueError()
    supplied.append(json.loads(raw));f=Path(td)/(str(i)+'.json');f.write_bytes(raw);out.append(f)
   args=[sys.executable,str(helper),*([]if a.all_root_dependency_impact else ['compare-impact']),'--cache-dir',str(a.index_cache),'--base-pin',str(out[0]),'--pin',str(out[1]),'--max-bytes',str(a.max_bytes)]
   request=None
   if a.all_root_dependency_impact:pass
   elif a.dependency_impact:args+=['--dependency-impact','--definition-id',a.definition_id]
   elif a.graph_edit_history:args+=['--graph-edit-history','--graph-edit-revision',a.graph_edit_revision]
   elif a.static_signature_history:args+=['--static-signature-history','--port-id',a.port_id]
   elif a.statement_impact:
    fd=os.open(a.request_file,os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK)
    with os.fdopen(fd,'rb')as f:
     st=os.fstat(f.fileno());raw=f.read(65537)
     if not stat.S_ISREG(st.st_mode)or st.st_size>65536 or len(raw)>65536:raise ValueError()
    request=json.loads(raw);captured=Path(td)/'request.json';captured.write_bytes(raw)
    args+=['--statement-impact','--request-file',str(captured)]
   elif a.definition_history:args+=['--definition-history','--definition-id',a.definition_id]
   elif a.copy_history:args+=['--copy-history','--node-id',a.node_id]
   else:args+=['--node-id',a.node_id]
   if a.statement_history:args+=['--statement-history']
   for f in out[2:]:args+=['--history-pin',str(f)]
   x,rc=run_bounded(args)
 except (OSError,ValueError):return fail('E_PIN','Exact bounded regular ProgramPin required')
 except Refusal as e:return fail(e.code,e.msg)
 if not isinstance(x,dict):return fail('E_ENGINE','Malformed exact history compare result')
 if rc or not x.get('ok'):return fail(x.get('code','E_ENGINE'),'Authenticated exact history comparison refused; no partial fallback')
 m=x.get('metrics',{})
 expected_schema='bind-authenticated-all-root-impact-v1'if a.all_root_dependency_impact else 'bind-authenticated-dependency-impact-v1'if a.dependency_impact else 'bind-authenticated-graph-edit-history-v1'if a.graph_edit_history else'bind-authenticated-static-signature-history-v1'if a.static_signature_history else'bind-authenticated-copy-history-v1'if a.copy_history else'bind-authenticated-definition-history-v1'if a.definition_history else'bind-authenticated-statement-impact-v1'if a.statement_impact else'bind-authenticated-statement-history-v1'if a.statement_history else'bind-authenticated-owner-impact-v1'
 selected=x.get('original_root_abi_and_case_scope_unchanged') is True if a.all_root_dependency_impact else x.get('selected_definition_id')==a.definition_id if a.dependency_impact else x.get('selected_graph_edit_revision')==a.graph_edit_revision if a.graph_edit_history else x.get('selected_port_id')==a.port_id if a.static_signature_history else(isinstance(request,dict)and x.get('selected_block_id')==request.get('block_id') and x.get('request_sha256')==hashlib.sha256(wire(request)).hexdigest()) if a.statement_impact else x.get('selected_definition_id')==a.definition_id if a.definition_history else x.get('selected_node_id')==a.node_id
 if x.get('schema')!=expected_schema or x.get('base_program')!=supplied[0]or x.get('current_program')!=supplied[1]or not selected or x.get('authorization_granted') is not False or x.get('committed')is not False or m.get('source_bytes_read')!=0 or m.get('semantic_full_scans')!=0:return fail('E_ENGINE','Unexpected authenticated local history output/scope')
 x.update(release=release,cli_sha256=cli_sha)
 if len(wire(x))+1>a.max_bytes:return fail('E_BUDGET','Exact authenticated history receipt exceeds output budget')
 return x,0

class Refusal(Exception):
 def __init__(self,code,msg):self.code,self.msg=code,msg

def run_bounded(args):
 # The existing CLI owns query correctness. Enforce per-response output limit
 # without collecting unbounded stdout or emitting its diagnostics/codelines.
 with subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}) as p:
  sel=selectors.DefaultSelector();sel.register(p.stdout,selectors.EVENT_READ,'out');sel.register(p.stderr,selectors.EVENT_READ,'err')
  chunks={'out':bytearray(),'err':bytearray()}; deadline=time.monotonic()+20
  try:
   while sel.get_map():
    remaining=deadline-time.monotonic()
    if remaining<=0:raise Refusal('E_RESOURCE','Exact query timed out')
    for key,_ in sel.select(remaining):
     data=os.read(key.fd,8192)
     if not data:sel.unregister(key.fileobj);continue
     buf=chunks[key.data];buf.extend(data)
     if len(buf)>65536:raise Refusal('E_RESOURCE','Exact query exceeded response cap')
   p.wait(timeout=max(0.01,deadline-time.monotonic()))
  except (Refusal,subprocess.TimeoutExpired):
   p.kill();p.wait();raise Refusal('E_RESOURCE','Exact query exceeded time or response cap')
  finally:sel.close()
  try:x=json.loads(chunks['out'])
  except (ValueError,UnicodeError):raise Refusal('E_ENGINE','Exact query returned malformed JSON')
 return x,p.returncode

def indexed(a,*,entry,release,cli_sha):
 """Explicit immutable authenticated cache navigation; never claims current head."""
 rel=a.index_relation or 'self'
 role_id=getattr(a,'role_id',None);field_id=getattr(a,'field_id',None)
 role_mode=rel in ('role-record','role-field')
 owner_port=getattr(a,'owner_port_id',None);owner_return=getattr(a,'owner_return_def_id',None);port_id=getattr(a,'port_id',None);package_coord=getattr(a,'package_coordinate',None);lock_revision=getattr(a,'lock_revision',None);constraint_id=getattr(a,'constraint_id',None)
 block_id=getattr(a,'block_id',None);node_id=getattr(a,'node_id',None);copy_audit=getattr(a,'copy_audit_sha',None);cross_source=getattr(a,'cross_source_coordinate',None);graph_rev=getattr(a,'graph_edit_revision',None)
 node_sha=getattr(a,'node_sha256',None);node_mode=rel=='node'
 if node_sha is not None and not node_mode:return fail('E_INPUT','--node-sha256 requires node index relation')
 if (block_id and rel!='statement-block')or(node_id and rel not in ('node','statement-node-history','copy-target-origin','copy-source-history','cross-copy-target-origin','graph-node-move-history'))or(copy_audit and rel not in ('copy-audit-history','cross-copy-audit-history'))or(cross_source and rel!='cross-copy-source-history')or(graph_rev and rel!='graph-edit-event'):return fail('E_INPUT','Exact selector must match statement relation')
 special_mode=rel in ('callable-interface','closed-callable-target','atomic-constraint','atomic-guard-refs','callable-signature-impact','port-history','lock-package','lock-revision','lock-port-history','statement-block','statement-node-history','definition-history','copy-target-origin','copy-source-history','copy-audit-history','cross-copy-target-origin','cross-copy-source-history','cross-copy-audit-history','static-port-retirement','static-port-addition','graph-edit-event','graph-node-move-history','graph-port-display-history')
 if not a.pin or any((a.package_entry,a.library_lock,a.library_dir,a.references,a.nodes)):
  return fail('E_INPUT','Cached inspection requires an explicit exact --pin and one selected original identity; choose one --index-relation')
 if node_mode:
  if any((a.definition,role_id,field_id,owner_port,owner_return,constraint_id,port_id,package_coord,lock_revision,block_id,copy_audit,cross_source,graph_rev,a.offset,a.index_context_sha256))or not node_id or not isinstance(node_sha,str)or len(node_sha)!=64 or any(c not in '0123456789abcdef' for c in node_sha):return fail('E_INPUT','Exact --node-id and --node-sha256 from same-pin summary; no paging or alternate selector')
  selected=node_id;select_key='node_id'
 elif special_mode:
  if role_id or field_id or (port_id and rel not in ('port-history','lock-port-history','static-port-retirement','static-port-addition','graph-port-display-history'))or (package_coord and rel!='lock-package')or(lock_revision and rel!='lock-revision'):return fail('E_INPUT','Use only exact selector for chosen special standard relation')
  if rel=='graph-edit-event':
   if a.definition or owner_port or owner_return or constraint_id or node_id or block_id or copy_audit or not graph_rev:return fail('E_INPUT','Use exact --graph-edit-revision')
   selected=graph_rev
  elif rel=='cross-copy-source-history':
   if a.definition or owner_port or owner_return or constraint_id or node_id or block_id or copy_audit or not cross_source:return fail('E_INPUT','Use exact --cross-source-coordinate from accepted cross audit')
   selected=cross_source
  elif rel in ('copy-audit-history','cross-copy-audit-history'):
   if a.definition or owner_port or owner_return or constraint_id or not copy_audit or len(copy_audit)!=64 or any(c not in '0123456789abcdef'for c in copy_audit):return fail('E_INPUT','Use one exact --copy-audit-sha')
   selected=copy_audit
  elif rel in ('statement-block','statement-node-history','copy-target-origin','copy-source-history','cross-copy-target-origin','graph-node-move-history'):
   if a.definition or owner_port or owner_return or constraint_id or port_id or package_coord or lock_revision or (rel=='statement-block'and not block_id)or(rel!='statement-block'and not node_id):return fail('E_INPUT','Use one exact --block-id or --node-id for the selected statement relation')
   selected=block_id if rel=='statement-block'else node_id
  elif rel=='lock-package':
   if a.definition or owner_port or owner_return or constraint_id or not package_coord:return fail('E_INPUT','Use one exact --package-coordinate id@version')
   selected=package_coord
  elif rel=='lock-revision':
   if a.definition or owner_port or owner_return or constraint_id or not lock_revision or not lock_revision.isascii()or not lock_revision.isdigit():return fail('E_INPUT','Use one exact --lock-revision accepted revision number')
   selected=lock_revision
  elif rel in ('port-history','lock-port-history','static-port-retirement','static-port-addition','graph-port-display-history'):
   if a.definition or owner_port or owner_return or constraint_id or not port_id:return fail('E_INPUT','Use one exact --port-id for live/retired declaration at selected pin')
   selected=port_id
  elif rel=='callable-signature-impact':
   if a.definition or owner_port or not owner_return or constraint_id or '::'not in owner_return:return fail('E_INPUT','Use one exact --owner-return-def-id for advisory callable signature impact')
   selected='return:'+owner_return
  elif rel=='callable-interface':
   if a.definition or bool(owner_port)==bool(owner_return) or constraint_id:return fail('E_INPUT','Use exactly one --owner-port-id OR --owner-return-def-id')
   if owner_port and not owner_port.startswith('port:'):return fail('E_INPUT','Exact input PortID required')
   if owner_return and '::'not in owner_return:return fail('E_INPUT','Exact return declaring DefID required')
   selected=owner_port or 'return:'+owner_return
  elif rel=='atomic-constraint':
   if a.definition or owner_port or owner_return or not constraint_id:return fail('E_INPUT','Use one exact --constraint-id')
   selected=constraint_id
  else:
   if len(a.definition)!=1 or owner_port or owner_return or constraint_id:return fail('E_INPUT','Use exact one --definition')
   selected=a.definition[0]
  select_key='select'
 elif role_mode:
  if owner_port or owner_return or constraint_id or port_id or package_coord or lock_revision:return fail('E_INPUT','No callable owner/constraint selector in role mode')
  if a.definition or (rel=='role-record' and (not role_id or field_id))or(rel=='role-field'and(not field_id or role_id)):
   return fail('E_INPUT','Use --role-id for role-record or --field-id for role-field, without --definition')
  selected=role_id if rel=='role-record'else field_id
  select_key='role_id'if rel=='role-record'else'field_id'
 else:
  if len(a.definition)!=1 or role_id or field_id or owner_port or owner_return or constraint_id or port_id or package_coord or lock_revision:return fail('E_INPUT','Exact one --definition for function index relation')
  selected=a.definition[0];select_key='select'
 ctx=a.index_context_sha256
 if a.offset and not ctx:return fail('E_PIN','Index continuation requires the exact prior --index-context-sha256')
 if ctx is not None and (len(ctx)!=64 or any(c not in '0123456789abcdef' for c in ctx)):
  return fail('E_PIN','Index context must be exact lowercase SHA256')
 if a.max_bytes<4096:return fail('E_BUDGET','Authenticated index mode needs at least 4096 UTF-8 bytes')
 entry=Path(entry).resolve();helper=entry.parent/'graph_index_v34.py';manifest=entry.parent/'PACK-MANIFEST.json'
 # The original release pins this existing helper and all its engine components.
 # No project source, cache record, private key or authority is parsed here.
 try:
  if manifest.is_symlink() or manifest.stat().st_size>64*1024*1024 or helper.is_symlink():raise ValueError()
  m=json.loads(manifest.read_bytes());helper_rel=str(helper.relative_to(entry.parent.parent));rec=m['files'][helper_rel]
  if helper.stat().st_size!=rec['bytes'] or hashlib.sha256(helper.read_bytes()).hexdigest()!=rec['sha256']:raise ValueError()
 except (OSError,ValueError,KeyError,TypeError):return fail('E_ENGINE','Exact installed authenticated graph-index helper unavailable')
 req={'relation':rel,select_key:selected,'max_bytes':max(2048,a.max_bytes-1024),'expand':True,'include_target_signature':True} if node_mode else {'relation':rel,select_key:selected,'offset':a.offset,'limit':a.limit,'max_bytes':a.max_bytes}
 if ctx is not None:req['expected_index_context_sha256']=ctx
 # Capture only the supplied bounded ProgramPin once; never read a project
 # graph, current head, cache key or raw posting. Existing index owns pin
 # validation, authentication and read accounting.
 try:
  fd=os.open(a.pin,os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK)
  with os.fdopen(fd,'rb') as f:
   st=os.fstat(f.fileno())
   if not stat.S_ISREG(st.st_mode) or st.st_size>65536:raise ValueError()
   raw=f.read(65537)
   if len(raw)>65536:raise ValueError()
  supplied_pin=json.loads(raw)
  with tempfile.TemporaryDirectory(prefix='bind-inspect-index-pin-') as tmp:
   captured=Path(tmp)/'pin.json';captured.write_bytes(raw)
   x,rc=run_bounded([sys.executable,str(helper),'query','--cache-dir',str(a.index_cache),'--pin',str(captured),'--request',wire(req).decode()])
 except (OSError,ValueError):return fail('E_PIN','Exact bounded ProgramPin file required')
 except Refusal as e:return fail(e.code,e.msg)
 if not isinstance(x,dict):return fail('E_ENGINE','Malformed index result')
 if rc or not x.get('ok'):return fail(x.get('code','E_ENGINE'),'Authenticated cache query refused; no fallback or partial result')
 q=x.get('query',{});actual=q.get('index_context_sha256')
 if node_mode:
  row=x.get('node');metrics=q.get('metrics',{})
  if x.get('program')!=supplied_pin or q.get('relation')!='node' or q.get('freshness')!='exact_explicit_cached_pin_only_current_head_not_checked' or not isinstance(row,dict)or row.get('node_id')!=selected or metrics.get('source_bytes_read')!=0 or metrics.get('semantic_full_scans')!=0:return fail('E_ENGINE','Unexpected exact local node result; no fallback')
  if row.get('node_sha')!=node_sha:return fail('E_STALE','Exact same-pin node fingerprint differs')
  if 'value' in row and hashlib.sha256(wire(row['value'])).hexdigest()!=node_sha:return fail('E_ENGINE','Expanded local value identity differs')
  result={'ok':True,'schema':'bind-project-inspect-index-node-v1','release':release,'cli_sha256':cli_sha,'program':supplied_pin,'scope':'Exact authenticated local source node at immutable pin; not current head or business approval; no source scan','max_bytes':a.max_bytes,'query':q,'node':row}
  if len(wire(result))+1>a.max_bytes:return fail('E_BUDGET','Exact local node result exceeds requested budget')
  return result,0
 if not isinstance(actual,str) or len(actual)!=64 or (ctx is not None and actual!=ctx):
  return fail('E_STALE','Exact index context differs')
 if q.get('relation')!=rel or q.get('selection')!=selected or q.get('freshness')!='exact_explicit_cached_pin_only_current_head_not_checked' or x.get('program')!=supplied_pin:
  return fail('E_ENGINE','Unexpected cached pin/result scope')
 metrics=q.get('metrics',{})
 if metrics.get('source_bytes_read')!=0 or metrics.get('semantic_full_scans')!=0:return fail('E_ENGINE','Index did not substantiate zero source scans')
 result={'ok':True,'schema':'bind-project-inspect-index-v1','release':release,'cli_sha256':cli_sha,'program':x['program'],'scope':'Authenticated immutable cached pin only; current head and business constraints are NOT checked; no source or cache build requested; no library lock authority inferred.','max_bytes':a.max_bytes,'query':dict(q)}
 rows=result['query']['rows'];original_next=q.get('next_offset');result['query']['wrapper_omitted_rows']=0
 result['query']['reference_scope']='exact_explicit_one_hop_source_references_no_transitive_or_dynamic_dispatch_claim' if rel=='compact-context' else 'stored_checked_or_declared_special_metadata_not_runtime_dispatch_or_causality'if special_mode else 'exact_original_role_identity_postings'if role_mode else'unknown_not_proof_of_absence' if rel!='self' and q.get('explicit_relation_count') is None else 'explicit_source_references_only_not_dynamic_call_completeness' if rel!='self' else 'local_signature_card_only'
 while len(wire(result))+1>a.max_bytes and rows:
  rows.pop();result['query']['wrapper_omitted_rows']+=1;result['query']['next_offset']=a.offset+len(rows)
 if len(wire(result))+1>a.max_bytes:return fail('E_BUDGET','Exact authenticated identity/coverage receipt exceeds output budget')
 if not rows and (q.get('total',0)>a.offset) and original_next!=None:
  result['query']['next_offset']=a.offset
 return result,0

def invoke(a,*,entry,release,cli_sha):
 if getattr(a,'historical',False):return fail('E_INPUT','--historical requires --capabilities; use explicit authenticated history otherwise')
 if not 2048<=a.max_bytes<=65536 or not 1<=a.limit<=8 or a.offset<0 or len(a.definition)>4 or len(set(a.definition))!=len(a.definition):
  return fail('E_INPUT','Budget 2048–65536, page limit 1–8, nonnegative offset, at most four unique exact definitions')
 if a.index_cache:return indexed(a,entry=entry,release=release,cli_sha=cli_sha)
 if a.index_relation or a.index_context_sha256 or getattr(a,'role_id',None)or getattr(a,'field_id',None)or getattr(a,'owner_port_id',None)or getattr(a,'owner_return_def_id',None)or getattr(a,'port_id',None)or getattr(a,'package_coordinate',None)or getattr(a,'lock_revision',None)or getattr(a,'constraint_id',None)or getattr(a,'block_id',None)or getattr(a,'node_id',None)or getattr(a,'copy_audit_sha',None)or getattr(a,'cross_source_coordinate',None)or getattr(a,'graph_edit_revision',None)or getattr(a,'node_sha256',None):return fail('E_INPUT','Index context/relation requires --index-cache')
 if a.pin and not a.workspace:return fail('E_INPUT','--pin is workspace-only')
 if a.package:
  if not (a.package_entry and a.library_lock and a.library_dir):return fail('E_PIN','Package inspection requires exact entry, local library directory and existing lock')
  locator=['--package',a.package,'--package-entry',a.package_entry,'--library-dir',a.library_dir,'--library-lock',a.library_lock]
 else:
  if any((a.package_entry,a.library_lock,a.library_dir)):return fail('E_INPUT','Package locator fields need --package')
  locator=['--source',a.source] if a.source else ['--workspace',a.workspace]
 if a.definition and a.offset:return fail('E_INPUT','Use --offset for the definition directory page, not a selected definition')
 output={'ok':True,'schema':'bind-project-inspect-v1','release':release,'cli_sha256':cli_sha,'max_bytes':a.max_bytes,
  'scope':'Read-only navigation, not semantic validation. Source-backed queries may internally scan source; no full graph/body is requested or returned. No stored secondary authority.',
  'directory':{},'definitions':[],'omitted_views':0,'queries':32,'query_limit':32}
 pin=None; library=None; count=0; supplied=a.pin
 cap=32
 with tempfile.TemporaryDirectory(prefix='bind-inspect-') as temp:
  pin_path=Path(temp)/'pin.json'
  def query(req,*,unpin=False):
   nonlocal pin,library,count
   count+=1
   if count>cap:raise Refusal('E_RESOURCE','Exact query count limit')
   args=[str(entry),'query',*map(str,locator),'--request',wire(req).decode()]
   if a.workspace and not unpin:
    if pin is not None:args+=['--pin',str(pin_path)]
    elif supplied:args+=['--pin',str(supplied)]
   x,rc=run_bounded(args)
   if not isinstance(x,dict):raise Refusal('E_ENGINE','Exact query returned malformed result')
   if rc or not x.get('ok'):
    code=x.get('code','E_ENGINE')
    if code in ('E_PIN','E_STALE','E_LIBRARY_LOCK','E_CONFLICT','E_ENGINE','E_RESOURCE'):raise Refusal(code,'Exact query refused; no mixed-version result returned')
    return {'unavailable':code}
   now=x.get('program'); lib=x.get('library_input')
   if not isinstance(now,dict) or not now.get('source_sha256'):raise Refusal('E_ENGINE','Exact query lacked ProgramPin')
   if pin is None:
    pin=now;library=lib;pin_path.write_bytes(wire(pin))
   elif now!=pin or lib!=library:raise Refusal('E_PIN','Program or resolved library lock changed during inspection')
   if a.package and not isinstance(lib,dict):raise Refusal('E_PIN','No resolved lock evidence returned')
   return x
  def page(req,rows_key='rows'):
   x=query(req)
   if 'unavailable'in x:return x
   q=x.get('query',x)
   return {k:q[k] for k in ('rows','nodes','next_offset','next_cursor','offset','total','coverage','editor_profile','identity_registry_sha256','port_registry_sha256') if k in q}
  def fits():return len(wire(output))+3<=a.max_bytes
  def attach(dst,key,value):
   dst[key]=value
   if not fits():
    del dst[key];output['omitted_views']+=1
  try:
   first=page({'relation':'contains','offset':a.offset,'limit':a.limit,'max_bytes':2048})
   if 'unavailable'in first:return fail(first['unavailable'],'Definition directory unavailable for this scope')
   output.update(program=pin,library_input=library)
   output['directory']={k:v for k,v in first.items() if k!='rows'}
   output['directory']['rows']=[]
   for row in first.get('rows',[]):
    output['directory']['rows'].append(row)
    if not fits():
     output['directory']['rows'].pop();output['directory']['next_offset']=a.offset+len(output['directory']['rows']);output['omitted_views']+=1;break
   if not fits():return fail('E_RESOURCE','Budget cannot contain exact identity and navigation metadata')
   selected=a.definition or [r['id'] for r in output['directory']['rows'] if r.get('kind')=='definition'][:2]
   for d in selected:
    row={'id':d};output['definitions'].append(row)
    if not fits():output['definitions'].pop();output['omitted_views']+=1;continue
    if not any(r.get('id')==d for r in output['directory']['rows']):
     attach(row,'signature',page({'relation':'self','select':d,'expand':False,'limit':1,'max_bytes':2048}))
    else:attach(row,'signature','directory')
    if a.references:
     for rel in ('incoming','outgoing'):
      attach(row,rel,page({'relation':rel,'select':d,'limit':a.limit,'max_bytes':2048}))
    if a.nodes and a.workspace:
     attach(row,'nodes',page({'relation':'node-list','definition_id':d,'cursor':0,'max_bytes':2048}))
     p=query({'relation':'port-display','definition_id':d})
     if 'unavailable'in p:attach(row,'ports',{'unavailable':p['unavailable'],'scope':'Signature port names are not a historical PortID registry'})
     else:attach(row,'ports',{k:p[k] for k in ('definition_id','editor_profile','ports','display_order','port_registry_sha256','retired_ports','display_scope') if k in p})
    elif a.nodes:attach(row,'nodes',{'unavailable':'E_SCOPE','scope':'File/package projections do not establish persistent NodeIDs'})
   # Re-read current without a historical pin; fail if head/lock moved.
   final=query({'relation':'contains','offset':0,'limit':1,'max_bytes':2048},unpin=True)
   if 'unavailable'in final:return fail(final['unavailable'],'Final current pin check refused')
   output['queries']=count
   output['query_limit']=cap
   if not fits():return fail('E_RESOURCE','Final identity and navigation metadata exceeds budget')
   return output,0
  except Refusal as e:return fail(e.code,e.msg)
