"""One public CLI route to the existing *independent* goal authority.
No program-source or editor operation can approve target intent.
"""
from pathlib import Path
import hashlib,importlib.util,os,stat,sys,json
from experiments.object_view import Error,need,canon
H=Path(__file__).resolve().parent;AUTH=H.parent/'bind-goal-authority/src/authority.py';AUTH_SHA='6943b05f986c6a3f3b9f197bdcf28c59889ef0a9dfc18b29fa6449a64e8cccbc'
CONTEXT_SHA='e0091d8e3018e66575bdcc37e3e5843abb42d18d861efd899f2f354b451011be'

def register(sub):
 p=sub.add_parser('goal',help='independent target-flow draft/history and explicit local host approval');ops=p.add_subparsers(dest='goal_op',required=True)
 def op(name):
  q=ops.add_parser(name);q.add_argument('--store',type=Path,required=True);return q
 q=op('init');q.add_argument('--target-id',required=True);q.add_argument('--host-key-fingerprint',required=True)
 q=op('draft');q.add_argument('--document',type=Path);q.add_argument('--leaf-profile',action='store_true',help='explicit runtime leaf and causal target authoring profile');q.add_argument('--frame-profile',action='store_true',help='explicit independent preservation relation');q.add_argument('--typed-match-profile',action='store_true',help='explicit independent typed case/field/consumer-port target')
 q=op('bind');q.add_argument('--pin',type=Path,required=True);q.add_argument('--delta',type=Path,required=True);q.add_argument('--leaf-profile',action='store_true');q.add_argument('--frame-profile',action='store_true');q.add_argument('--typed-match-profile',action='store_true')
 q=op('view');m=q.add_mutually_exclusive_group(required=True);m.add_argument('--approved',action='store_true');m.add_argument('--draft');m.add_argument('--head',action='store_true');q.add_argument('--revision',type=int);q.add_argument('--format',choices=('json','text','dot'),default='json')
 q.add_argument('--leaf-profile',action='store_true',help='explicit direct-context target-only read (not legacy actual alignment)');q.add_argument('--observed-evidence',type=Path);q.add_argument('--observed-manifest-sha256');q.add_argument('--alignment-output',type=Path,help='new exact goal/actual visual alignment evidence directory');q.add_argument('--alignment-format',choices=('svg','dot'),default='svg')
 q=op('approve');q.add_argument('--draft-pin',type=Path,required=True);q.add_argument('--host-key-file',type=Path,required=True);q.add_argument('--actor',required=True);q.add_argument('--scope',required=True);q.add_argument('--note',required=True);q.add_argument('--leaf-profile',action='store_true');q.add_argument('--frame-profile',action='store_true');q.add_argument('--typed-match-profile',action='store_true')
 q=op('frame-check');q.add_argument('--approved',action='store_true',required=True);q.add_argument('--revision',type=int,required=True);q.add_argument('--observed-evidence',type=Path,required=True);q.add_argument('--observed-manifest-sha256',required=True);q.add_argument('--program-pin',type=Path,required=True)
 q=op('typed-match-check');q.add_argument('--approved',action='store_true',required=True);q.add_argument('--revision',type=int,required=True);q.add_argument('--approved-target-sha256',required=True);q.add_argument('--source',type=Path,required=True);q.add_argument('--args',required=True);q.add_argument('--output',type=Path,required=True);q.add_argument('--trace-limit',type=int,default=2048)
 return p

def rawsha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def private_key(p):
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
 try:
  s=os.fstat(fd);need(stat.S_ISREG(s.st_mode) and s.st_size<=4096 and s.st_size>=32 and not(s.st_mode&0o077),'E_HOST','host key must be a private bounded regular file (mode0600 or stricter)')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(4097)
  need(32<=len(b)<=4096,'E_HOST','invalid host key length');return b
 finally:os.close(fd)

def invoke(args,read_json):
 need(AUTH.is_file()and rawsha(AUTH)==AUTH_SHA,'E_ENGINE','goal authority implementation differs')
 spec=importlib.util.spec_from_file_location('_bind_public_goal_authority',AUTH);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
 context_path=H/'goal_direct_context.py'
 need(rawsha(context_path)==CONTEXT_SHA,'E_ENGINE','exact direct-context target adapter')
 import goal_direct_context as context
 need(Path(context.__file__).resolve()==context_path and rawsha(context_path)==CONTEXT_SHA,'E_ENGINE','exact direct-context adapter origin')
 original_validate=m.validate
 need(sum(bool(getattr(args,k,False))for k in ('leaf_profile','frame_profile','typed_match_profile'))<=1,'E_SCOPE','cannot mix independent target authoring profiles')
 if getattr(args,'typed_match_profile',False):
  from typed_goal_profile import install
  m.validate=install(m.validate)
 if getattr(args,'frame_profile',False):
  from frame_condition import install
  m.validate=install(m.validate)
 if getattr(args,'leaf_profile',False):
  from goal_leaf_profile import install
  m.validate=install(m.validate)
 op=args.goal_op;s=None;scope='independent_target_authoring_not_program_authority'
 legacy_validate=m.validate
 context_validate=context.install(original_validate)
 def validate_by_whole_document(doc):
  is_context=context.marker(doc);prior_context=None
  # The unchanged original write methods invoke validate inside their
  # existing BEGIN IMMEDIATE; do not silently convert an approved target.
  if s is not None and op in ('draft','bind','approve'):
   head=s.head()
   if head['approved_revision']>0:
    current=s.approved(head['approved_revision'])
    need(context.marker(current['payload'])==is_context,'E_SCOPE','direct-context target profile migration/downgrade refused')
    if is_context:prior_context=current['payload']
  if not is_context:return legacy_validate(doc)
  need(getattr(args,'leaf_profile',False)and op in ('draft','approve'),'E_SCOPE','explicit whole direct-context draft/approval only; context bind and legacy modes refused')
  need(op!='draft' or args.document is not None,'E_SCOPE','explicit entire independently authored context draft required')
  if op=='approve':
   prefix='direct-context-origin:'
   need(type(args.scope)is str and args.scope.startswith(prefix)and len(args.scope)==len(prefix)+64 and all(c in '0123456789abcdef'for c in args.scope[len(prefix):]),'E_APPROVAL','explicit reviewed context origin preview digest required in original signed approval scope')
  result=context_validate(doc)
  if prior_context is not None:
   context_validate(prior_context)
   need(context.signed_origin(prior_context)==context.signed_origin(doc),'E_SCOPE','context approved Store fixed signed origin only; no implicit new program binding')
  return result
 m.validate=validate_by_whole_document
 try:
  if op=='init':s=m.GoalStore.create(args.store,args.target_id,args.host_key_fingerprint);v=s.head()
  else:
   s=m.GoalStore(args.store)
   if op=='draft':v=s.create_draft(read_json(args.document)if args.document else None)
   elif op=='bind':
    # Refuse a context draft even if a proposed delta removes every marker.
    # A concurrent ordinary revision change invalidates the exact original CAS pin.
    pin=read_json(args.pin);delta=read_json(args.delta)
    if type(pin)is dict and type(pin.get('draft_id'))is str:
     prior=s.draft(pin['draft_id'])
     if context.marker(prior['payload']):
      need(prior['pin']==pin,'E_STALE','exact original context draft changed')
      need(False,'E_SCOPE','context bind deliberately unsupported until profile continuity proof')
    v=s.bind(pin,delta)
   elif op=='typed-match-check':
    from typed_goal_profile import install
    from typed_goal_alignment import run
    before=rawsha(args.store);approved=s.approved(args.revision)
    need(not context.marker(approved['payload']),'E_SCOPE','direct-context requires future trusted ordinary observer, not legacy typed check')
    need(approved['pin']['approved_sha256']==args.approved_target_sha256,'E_PIN','independent approved typed target pin differs')
    install(m.validate)(approved['payload'])
    v=run(H.parent/'bind-v39-typed-match-flow/bind-core-typed-match-flow',args.source,json.loads(args.args),args.output,args.trace_limit,approved)
    need(rawsha(args.store)==before,'E_PIN','goal authority bytes changed during read-only typed observation')
   elif op=='frame-check':
    from frame_condition import from_collection
    approved=s.approved(args.revision)
    need(not context.marker(approved['payload']),'E_SCOPE','direct-context cannot use legacy frame observation')
    v=from_collection(args.observed_evidence,args.observed_manifest_sha256,approved,read_json(args.program_pin),read_json)
   elif op=='view':
    need(args.revision is None or args.approved,'E_INPUT','history revision applies to approved target')
    need(args.format=='json' or not args.head,'E_INPUT','head is an identity, not target contents')
    visualize=bool(args.observed_evidence or args.observed_manifest_sha256 or args.alignment_output)
    need(not visualize or args.approved,'E_SCOPE','actual alignment view requires exact independently approved goal revision')
    if args.head:
     need(not getattr(args,'leaf_profile',False),'E_SCOPE','explicit direct-context view selects a target, not head identity')
     v=s.head()
    else:
     v=s.approved(args.revision)if args.approved else s.draft(args.draft)
     is_context=context.marker(v['payload'])
     if is_context:
      need(getattr(args,'leaf_profile',False) and not visualize and args.format in ('json','text'),'E_SCOPE','direct-context target-only JSON/text needs explicit --leaf-profile; no legacy actual view, coverage, repair or prediction')
      context_validate(v['payload'])
      if args.format=='text':v={**v,'display':context.target_text(v['payload'])}
     else:
      need(not getattr(args,'leaf_profile',False),'E_SCOPE','explicit direct-context view cannot relabel a legacy target')
     if visualize:
      from frame_condition import has_profile as is_frame
      need(not is_frame(v['object']),'E_SCOPE','use goal frame-check with exact ProgramPin for frame observation')
      from goal_alignment_view import produce
      projected=produce(args,v,read_json);v={**v,'actual_alignment_view':projected}
     if args.format!='json'and not is_context:
      doc=v['object']if args.approved else v['payload']
      from goal_leaf_profile import has_profile,display_view
      display_doc=display_view(doc) if has_profile(doc)else doc
      disp=(m.text_view if args.format=='text'else m.dot_view)(display_doc)
      if any('typed_match_leaf'in c for c in doc['channels'])and args.format=='text':
       disp+='类型化出口/匹配载荷实际观察选择：\n'+''.join('  '+c['id']+': '+canon(c['typed_match_leaf']).decode()+'\n'for c in doc['channels'])
      if has_profile(doc) and args.format=='text':
       disp+='实际观测选择（批准内容未变；branch path 仅适用于当前精确位置）：\n'
       disp+=''.join('  '+c['id']+': '+canon(c['runtime_leaf']).decode()+'\n' for c in doc['channels']if 'runtime_leaf'in c)
      from frame_condition import has_profile as is_frame
      if is_frame(doc)and args.format=='text':disp+='独立保持关系（允许改动路径由批准者指定）：\n'+''.join('  '+c['id']+': '+canon(c['frame_condition']).decode()+'\n'for c in doc['channels'])
      v={**v,'display':disp}
   elif op=='approve':
    # Only explicit terminal host action has this entry; the Studio server
    # never calls it, never accepts a key path/secret/approval receipt.
    key=private_key(args.host_key_file);pin=read_json(args.draft_pin)
    receipt=m.authorize(pin,key,actor=args.actor,scope=args.scope,note=args.note);v=s.apply_approval(receipt,key);scope='explicit_local_host_approval_not_implementation_proof';del key
   else:raise Error('E_INPUT','unknown goal operation')
  need(rawsha(AUTH)==AUTH_SHA and rawsha(context_path)==CONTEXT_SHA,'E_ENGINE','goal authority or direct-context adapter changed during operation')
  if op=='typed-match-check'and v['status']!='observed_match':
   return {'ok':False,'code':'E_FLOW_CONFLICT'if v['status']=='conflict'else 'E_FLOW_UNKNOWN','value':v,'goal_operation':op,'authority_scope':scope,'component_sha256':AUTH_SHA},1
  if op=='frame-check'and v['status']!='observed_match':
   return {'ok':False,'code':'E_FLOW_CONFLICT'if v['status']=='conflict'else 'E_FRAME_UNKNOWN','value':v,'goal_operation':op,'authority_scope':scope,'component_sha256':AUTH_SHA},1
  return {'ok':True,'value':v,'goal_operation':op,'authority_scope':scope,'component_sha256':AUTH_SHA},0
 finally:
  if s:s.close()
