"""Personal AI context projection: reuse exact cached reads and original policy.

No build, graph edits, approval changes, new identity DB or inferred business
intent. Explicit cached pin without workspace is deliberately non-current.
"""
from __future__ import annotations
import hashlib,json,os,stat,tempfile
from pathlib import Path
from types import SimpleNamespace
import project_inspect as I

wire=I.wire
fail=I.fail
def register(subs):
 p=subs.add_parser('context-pack',help='Exact function signature, dependencies and original business evidence for AI')
 p.add_argument('--index-cache',type=Path,required=True)
 p.add_argument('--pin',type=Path,required=True)
 g=p.add_mutually_exclusive_group(required=True)
 g.add_argument('--definition')
 g.add_argument('--role-id')
 g.add_argument('--field-id')
 p.add_argument('--workspace',type=Path,help='Original current workspace; required for actual independent policy evidence')
 p.add_argument('--goal-store',type=Path)
 p.add_argument('--goal-pin',type=Path,help='Explicit approved independent GoalPin JSON')
 p.add_argument('--max-bytes',type=int,default=8192)
 p.add_argument('--limit',type=int,default=8,help='Maximum rows requested per independent edge/evidence page')
 p.add_argument('--expected-pack-context-sha256')
def sha(x):return hashlib.sha256(wire(x)).hexdigest()
def read_pin(p):
 fd=os.open(p,os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK)
 with os.fdopen(fd,'rb')as f:
  st=os.fstat(f.fileno())
  if not stat.S_ISREG(st.st_mode)or st.st_size>65536:raise ValueError('bounded exact pin required')
  b=f.read(65537)
  if len(b)>65536:raise ValueError('pin exceeds bounds')
  return b,json.loads(b)
def hexsha(x):return isinstance(x,str)and len(x)==64 and all(c in '0123456789abcdef'for c in x)
def authority_query(entry,workspace,pinfile,request,goal_store=None):
 cmd=[str(entry),'query','--workspace',str(workspace),'--pin',str(pinfile),'--request',wire(request).decode()]
 if goal_store:cmd+=['--context-goal-store',str(goal_store)]
 x,rc=I.run_bounded(cmd)
 if not isinstance(x,dict):raise I.Refusal('E_ENGINE','Original authority returned malformed result')
 if rc or not x.get('ok'):raise I.Refusal(x.get('code','E_ENGINE'),'Original pinned business-evidence query refused; no partial mixed pack')
 return x
def invoke(a,*,entry,release,cli_sha):
 role_id=getattr(a,'role_id',None);field_id=getattr(a,'field_id',None)
 role_mode=bool(role_id or field_id);selected=role_id or field_id or a.definition
 selection={'kind':'role'if role_id else'field','id':selected}if role_mode else selected
 if sum(bool(x)for x in (role_id,field_id,a.definition))!=1 or not 4096<=a.max_bytes<=65536 or not 1<=a.limit<=32 or not isinstance(selected,str)or not selected or len(selected.encode())>1024:
  return fail('E_INPUT','Context package requires one exact DefID/RoleID/FieldID, 4096–65536 bytes and 1–32 rows per view')
 if bool(a.goal_store)!=bool(a.goal_pin)or (a.goal_store and not a.workspace):
  return fail('E_SCOPE','Independent goal evidence requires exact --goal-store, --goal-pin and current --workspace')
 if a.expected_pack_context_sha256 is not None and not hexsha(a.expected_pack_context_sha256):return fail('E_PIN','Exact expected pack context SHA256 required')
 try:
  raw,pin=read_pin(a.pin)
  gp=read_pin(a.goal_pin)[1] if a.goal_pin else None
 except (ValueError,OSError,UnicodeError):return fail('E_PIN','Explicit bounded valid pin file required')
 with tempfile.TemporaryDirectory(prefix='bind-context-pack-pin-')as t:
  pf=Path(t)/'pin.json';pf.write_bytes(raw)
  try:
   # Explicit cache reads only; each existing engine authenticates its own
   # selected posting and exact same immutable snapshot. Internal read cap is
   # bounded independently of final presentation cap, never grows with source.
   indexed={}
   role_relation='role-record'if role_id else'role-field'
   for rel in ((role_relation,)if role_mode else ('self','incoming','outgoing')):
    opts=SimpleNamespace(index_cache=a.index_cache,pin=pf,definition=[]if role_mode else[a.definition],role_id=role_id,field_id=field_id,package_entry=None,library_lock=None,library_dir=None,references=False,nodes=False,index_relation=rel,index_context_sha256=None,offset=0,max_bytes=16384,limit=a.limit)
    x,rc=I.indexed(opts,entry=entry,release=release,cli_sha=cli_sha)
    if rc or not x.get('ok'):raise I.Refusal(x.get('code','E_ENGINE'),'Authenticated index read refused; no source fallback')
    if x['program']!=pin:raise I.Refusal('E_PIN','Index returned a different ProgramPin')
    indexed[rel]=x['query']
   manifests={q['manifest_sha256']for q in indexed.values()}
   if len(manifests)!=1:raise I.Refusal('E_PIN','Authenticated index context changed across reads')
   h=indexed[role_relation if role_mode else'self']
   if role_mode:
    signature=h.get('card',{});need_key='role_id'if role_id else'field_id'
    if signature.get(need_key)!=selected:raise I.Refusal('E_PIN','Exact original role declaration absent')
   else:
    cards=[r['card']for r in h['rows']if r.get('kind')=='definition'and 'card'in r]
    if len(cards)!=1 or cards[0].get('id')!=a.definition:raise I.Refusal('E_BUDGET','Exact unique signature cannot be shown at this supported size')
    signature=cards[0]
   # Original workspace context supplies business evidence; it is deliberately
   # not derived from cached caller postings. This public command may parse
   # source internally. code_bytes=0 suppresses body retrieval/presentation.
   ctx=None;rules=[];kind_counts={};authority={'scope':'not_supplied_cache_is_not_policy_authority','policy':None,'goal':None}
   req={'relation':'context','select':selection,'expected_source_sha256':pin['source_sha256'],'code_bytes':0,'limit':a.limit,'max_bytes':32768}
   if gp is not None:req['approved_goal_pin']=gp
   def is_obligation(k):return k in ('independent_policy','source_constraint')or k.startswith('approved_goal_')
   if a.workspace:
    x=authority_query(entry,a.workspace,pf,req,a.goal_store)
    if x.get('program')!=pin:raise I.Refusal('E_STALE','Original workspace differs from authenticated ProgramPin')
    q=x.get('query',{});ctx=q.get('context_sha256')
    if not hexsha(ctx):raise I.Refusal('E_ENGINE','Original authority omitted its context identity')
    kind_counts={k:v for k,v in q.get('total_by_kind',{}).items()if is_obligation(k)}
    rules=[(i,r)for i,r in enumerate(q.get('rows',[]),start=q.get('offset',0))if is_obligation(r.get('kind',''))]
    authority={'scope':'original_current_workspace_context_may_internally_scan_source_no_new_gate','policy':q.get('policy'),'goal':q.get('goal'),'goal_relevance':q.get('goal_relevance'),'source_constraints':q.get('source_constraints'),'context_sha256':ctx,'coverage':{k:v for k,v in q.get('coverage',{}).items() if k in ('status','can_rule_out_indirect_callers','dynamic_or_unresolved_unknown','unresolved_dynamic_invokes','unresolved_static_targets','known_reverse_impact_count','known_forward_dependency_count','explicit_relation_count')},'original_context_total':q.get('total'),'original_context_next_offset':q.get('next_offset'),'obligation_total_by_kind':kind_counts}
   pack_id=sha({'program':pin,**({'selection':selection}if role_mode else{'definition':a.definition}),'index_manifest':next(iter(manifests)),'index_contexts':{k:v['index_context_sha256']for k,v in indexed.items()},'original_context_sha256':ctx,'goal_pin':gp})
   if a.expected_pack_context_sha256 and a.expected_pack_context_sha256!=pack_id:raise I.Refusal('E_STALE','Pack context identity differs')
   # Mandatory meta tells an AI in advance exactly which page was selected
   # and which records were omitted, without duplicating source bodies.
   out={'ok':True,'schema':'bind-ai-context-pack-v1','release':release,'cli_sha256':cli_sha,'program':pin,**({'selection':selection}if role_mode else{'definition_id':a.definition}),'pack_context_sha256':pack_id,'max_bytes':a.max_bytes,'scope':'Read-only exact projection; no edit, business proof, reapproval or automatic cache creation','freshness':'current_workspace_rechecked'if a.workspace else 'immutable_explicit_cached_pin_not_current_head',**({'role_declaration':signature}if role_mode else{'signature':signature}),
   'index':{'manifest_sha256':next(iter(manifests)),('role_context_sha256'if role_mode else'signature_context_sha256'):h['index_context_sha256'],'source_bytes_read':sum(q['metrics']['source_bytes_read']for q in indexed.values()),'semantic_full_scans':sum(q['metrics']['semantic_full_scans']for q in indexed.values()),'direct_record_reads':sum(q['metrics']['direct_record_reads']for q in indexed.values()),'authenticated_payload_bytes':sum(q['metrics']['authenticated_payload_bytes']for q in indexed.values())},
   'business':{'authority':authority,'rows':[],'visible_by_kind':{},'summary_by_kind':{},'digest_stubs_by_kind':{},'omitted_by_kind':dict(kind_counts),'unrepresented_by_kind':dict(kind_counts),'query_hint':{'relation':'context','select':selection,'code_bytes':0,'expected_context_sha256':ctx,'expected_source_sha256':pin['source_sha256'],'offset':0,**({'approved_goal_pin':gp} if gp is not None else {})}if a.workspace else None},
   'edges':{}}
   section_keys=(role_relation,)if role_mode else ('incoming','outgoing')
   for k in section_keys:
    q=indexed[k];known=role_mode or q.get('explicit_relation_count') is not None
    out['edges'][k]={'scope':q.get('reference_scope'),'index_context_sha256':q['index_context_sha256'],'known_explicit_total':q['total']if known else None,'returned_rows':0,'omitted_rows':q['total']if known else None,'next_offset':0 if known and q['total'] else None,'rows':[],'unknown_dynamic_or_unresolved':True}
   # New typed index binds the actual accepted identity registries. Expose
   # their exact digests, never synthesize IDs from type or field spelling.
   if h.get('coverage',{}).get('typed_editor_profile'):
    keys=('stable_node_registry_sha256','stable_port_registry_sha256','stable_field_registry_sha256')
    if any(any(q.get(k)!=h.get(k)for k in keys)for q in indexed.values()):
     raise I.Refusal('E_PIN','Authenticated typed identity registry differs across views')
    out['index'].update(typed_editor_profile=h['coverage']['typed_editor_profile'],**{k:h.get(k)for k in keys})
    out['index']['typed_reference_scope']={k:v for k,v in h['coverage'].items()if k in ('stable_call_edge_scope','record_field_scope','known_direct_field_references','unknown_or_undeclared_record_return_uses','unresolved_dynamic_invokes','unresolved_static_targets','can_rule_out_indirect_callers')}
   if h.get('role_projection'):
    if any(q.get('role_projection')!=h['role_projection']for q in indexed.values()):raise I.Refusal('E_PIN','Original role transport evidence differs across views')
    out['index']['role_projection']=h['role_projection']
   def fits():return len(wire(out))+1<=a.max_bytes
   if not fits():raise I.Refusal('E_BUDGET','Mandatory exact signature/pin/evidence accounting exceeds budget; raise max-bytes')
   # Prioritize identities and exact stored evidence for ALL obligations.
   # Full input/output previews may be large; a concise summary is explicitly
   # non-full, digest-bound to original row and reversible via exact offset.
   sec=out['business'];upgrades=[]
   def compact_rule(off,r):
    k=r['kind']
    if r.get('omitted_row'):return r,'digest_stubs_by_kind'
    if k=='independent_policy':
     case=r.get('case',{})
     keys=('case_id','constraint_id','root','policy_sha256','case_sha256','args_sha256','expected_sha256','results')
     selected={k:case[k]for k in keys if k in case}
     if selected.get('policy_sha256')==(authority.get('policy')or {}).get('approved_spec_sha256'):del selected['policy_sha256']
     if isinstance(selected.get('results'),list):
      selected['results']=[{k:v for k,v in result.items()if k!='actual_sha256'}|({'actual_equals_expected_sha256':True}if result.get('actual_sha256')==case.get('expected_sha256')and hexsha(case.get('expected_sha256')) else {'actual_sha256':result.get('actual_sha256')}) for result in selected['results']]
     return {'kind':k,'summary_only':True,'authority_offset':off,'original_row_sha256':sha(r),'original_row_bytes':len(wire(r)),'relevance':r.get('relevance'),'gate_use':r.get('gate_use'),'case':selected,'omitted_fields':sorted(set(case)-set(selected))},'summary_by_kind'
    return {'kind':k,'summary_only':True,'authority_offset':off,'original_row_sha256':sha(r),'original_row_bytes':len(wire(r)),**({'constraint_id':r.get('constraint',{}).get('id')}if k=='source_constraint'else {'object_id':r.get('object_id'),'relevance':r.get('relevance')})},'summary_by_kind'
   def inc(group,k,n):
    m=sec[group];m[k]=m.get(k,0)+n
    if m[k]==0:del m[k]
   for off,r in rules:
    k=r['kind'];v,group=compact_rule(off,r)
    sec['rows'].append(v);inc(group,k,1);sec['unrepresented_by_kind'][k]-=1
    if not fits():
     sec['rows'].pop();inc(group,k,-1);sec['unrepresented_by_kind'][k]+=1
     break
    if group=='summary_by_kind':upgrades.append((len(sec['rows'])-1,off,r))
   # If full rule data fits, upgrade compact summaries later; first make
   # room for explicit dependency/reverse-reference pages.
   # Explicit no policy is not evidence of no rules. Retain original scope
   # and all counts even when page or output budget omits them.
   for k in section_keys:
    sec=out['edges'][k];q=indexed[k]
    for row in q['rows']:
     if row.get('kind')in ('oversized_row_digest','oversized_role_site_digest'):break
     if not role_mode and row.get('kind')!='explicit_reference':raise I.Refusal('E_ENGINE','Unexpected authenticated edge row kind')
     sec['rows'].append(row)
     sec['returned_rows']+=1
     if sec['known_explicit_total']is not None:
      sec['omitted_rows']-=1;sec['next_offset']=sec['returned_rows']if sec['omitted_rows'] else None
     if not fits():
      sec['rows'].pop();sec['returned_rows']-=1
      if sec['known_explicit_total']is not None:
       sec['omitted_rows']+=1;sec['next_offset']=sec['returned_rows']
      break
   sec=out['business'];full_offsets=set()
   for i,off,r in upgrades:
    k=r['kind'];old=sec['rows'][i];sec['rows'][i]=r
    inc('summary_by_kind',k,-1);inc('visible_by_kind',k,1);sec['omitted_by_kind'][k]-=1
    if not fits():
     sec['rows'][i]=old;inc('summary_by_kind',k,1);inc('visible_by_kind',k,-1);sec['omitted_by_kind'][k]+=1
    else:full_offsets.add(off)
   if a.workspace:
    missing=[off for off,_ in rules if off not in full_offsets]
    # All obligations are deliberately first in original context projection.
    # Any omitted or digest-stub row must be recoverable at its exact ordinal.
    sec['query_hint']['offset']=None if not any(sec['omitted_by_kind'].values())else min(missing)if missing else (authority['original_context_next_offset']or 0)
   # Original authority is re-read with exact context; a change in head or
   # policy/goal is a full refusal, never combine revisions.
   if a.workspace:
    final=authority_query(entry,a.workspace,pf,{**req,'limit':1,'expected_context_sha256':ctx},a.goal_store)
    if final.get('program')!=pin or final.get('query',{}).get('context_sha256')!=ctx:raise I.Refusal('E_STALE','Original business authority changed during pack')
   if not fits():raise I.Refusal('E_BUDGET','Pack exceeds final byte bound')
   return out,0
  except I.Refusal as e:return fail(e.code,e.msg)
