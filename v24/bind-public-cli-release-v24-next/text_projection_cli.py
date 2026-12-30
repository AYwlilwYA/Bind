"""Read/local-edit text view of one existing ordinary Bind ProgramPin.
Only existing Project preview/Gate/CAS may publish a change.
"""
import hashlib,json,os,stat
from pathlib import Path
from experiments.object_view import semantic_nodes
import text_projection as view
def register(subs):
    q=subs.add_parser('text',help='compact pinned structural view (not Python or a second authority)')
    commands=q.add_subparsers(dest='text_command',required=True)
    for op in ('view','roundtrip','preview','commit'):
        p=commands.add_parser(op)
        if op in ('view','roundtrip'):
            loc=p.add_mutually_exclusive_group(required=True);loc.add_argument('--source',type=Path);loc.add_argument('--workspace',type=Path)
            p.add_argument('--pin',type=Path,help='exact workspace/source pin (workspace default current head for read)')
            p.add_argument('--definition',help='only select this stable DefID rather than full view')
        else:
            p.add_argument('--workspace',type=Path,required=True);p.add_argument('--pin',type=Path,required=True);p.add_argument('--definition',required=True)
        if op=='view':
            p.add_argument('--output','-o',type=Path,help='new text view file; omit for inline text')
            p.add_argument('--node-path',help='exact current definition-relative semantic locator JSON (not permanent NodeID)')
            p.add_argument('--expected-node-sha',help='optional exact node fingerprint; requires node path')
            p.add_argument('--show-map',action='store_true',help='show all aliases available from this pin')
            p.add_argument('--node-id',help='exact original standard stable NodeID (read-only)')
            p.add_argument('--max-bytes',type=int,help='bounded ordinary standard structural text response; default 65536')
        else:p.add_argument('--text-file',type=Path,required=True)
        if op=='commit':p.add_argument('--preview-token',required=True)
def read_text(p,need):
    fd=os.open(p,os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC|os.O_NOFOLLOW)
    try:
        s=os.fstat(fd);need(stat.S_ISREG(s.st_mode) and s.st_size<=4*1024*1024,'E_RESOURCE','bounded regular text view required')
        with os.fdopen(fd,'rb',closefd=False) as f:b=f.read(4*1024*1024+1)
        need(len(b)<=4*1024*1024,'E_RESOURCE','text view exceeds limit');return b.decode('utf-8')
    finally:os.close(fd)
def execute(args,Workspace,exact_config,read_json,file_pin,pin_validate,canon,sha,publish_files,need):
    op=args.text_command;ws=None;snapshot=None
    try:
        if getattr(args,'source',None):
            s=read_json(args.source);pin=file_pin(s)
            if args.pin:pin_validate(read_json(args.pin),pin)
        else:
            c=exact_config(args.workspace)
            need(c['kind']=='flat' and not c.get('source_profile'),'E_SCOPE','initial compact text view admits ordinary flat Project authority only')
            if op in ('preview','commit'):
                need(c.get('edit_profile')=='semantic-edit-v1','E_SCOPE','text edits require existing semantic-edit-v1 Project, no migration')
            ws=Workspace(c,write=op=='commit')
            pin=read_json(args.pin) if args.pin else ws.head_pin()
            snapshot=ws.read(pin);s=snapshot['source']
        need(sha(s)==pin['source_sha256'],'E_PIN','source authority differs')
        if isinstance(s,dict) and s.get('schema')=='bind-standard-bundle-v0.1':
            need(snapshot is not None and op=='view','E_SCOPE','standard structural text is a read-only accepted ProgramPin projection, no textual roundtrip/edit or source alias')
            renderer=Path(__file__).resolve().parent/'standard_structural_text.py'
            need(renderer.is_file() and not renderer.is_symlink() and hashlib.sha256(renderer.read_bytes()).hexdigest()=='80ae6460ad17483fbb7729dba1c8fb34959616cbd1f20b6c3c37da80655eec41','E_ENGINE','exact current standard structural renderer differs')
            import standard_structural_text
            return standard_structural_text.execute(args,snapshot,pin,publish_files)
        if op=='view':need(args.node_id is None and args.max_bytes is None,'E_SCOPE','stable NodeID/bounded response options require accepted standard direct structural projection')
        x=view.Projection(s);definition=args.definition
        if op=='view':
            node=None
            if args.node_path is not None:
                need(definition in x.defs,'E_REFERENCE','node view requires stable DefID')
                route=json.loads(args.node_path);need(isinstance(route,list) and len(route)<=192 and all(type(a) in (int,str) and (type(a)is str or a>=0) for a in route),'E_QUERY','invalid current semantic path')
                node=next(((k,n) for p,k,n in semantic_nodes(x.defs[definition],strict=True) if list(p)==route and k in ('stmt','expr')),None)
                need(node is not None,'E_NOT_FOUND','no exact semantic statement/expression at locator')
                kind,obj=node;fp=sha(obj)
                need(args.expected_node_sha is None or args.expected_node_sha==fp,'E_STALE','node fingerprint differs at current pinned path')
                text=x.expr(definition,obj)+'\n' if kind=='expr' else '\n'.join(x.block(definition,[obj],0))+'\n'
                locator={'DefID':definition,'relative_path':route,'node_fingerprint':fp,'kind':kind,
                         'locator_scope':'current_exact_ProgramPin_only_not_permanent_NodeID','program_pin_field':'program'}
            else:
                need(args.expected_node_sha is None,'E_INPUT','node hash requires node path')
                text=x.render(definition);locator=None
            b=text.encode('utf-8');need(len(b)<=4*1024*1024,'E_RESOURCE','text view exceeds bound')
            selected_bytes=len(canon(x.defs[definition])) if definition is not None else len(canon(s))
            if node:selected_bytes=len(canon(node[1]))
            result={'ok':True,'program':pin,'definition_id':definition,'node':locator,'view_sha256':hashlib.sha256(b).hexdigest(),'format':'bind-structural-text-view-v1',
                    'statistics':{'definition_count':len(x.defs),'whole_source_canonical_bytes':len(canon(s)),'selected_canonical_bytes':selected_bytes,'view_bytes':len(b),'view_lines':len(text.splitlines())},
                    'alias_map':x.map(None if args.show_map else definition,None if args.show_map or not node else node[1]),'authority_scope':'pinned_projection_read_only_not_second_source'}
            if args.output:
                p=args.output.absolute();publish_files([(p,b)]);need(hashlib.sha256(p.read_bytes()).hexdigest()==result['view_sha256'],'E_OUTPUT','published view hash differs');result['output']=str(p)
            else:result['text']=text
            return result,0
        text=read_text(args.text_file,need)
        if op=='roundtrip':
            n=x.decode(text,definition);need(canon(n)==canon(s),'E_EDIT','roundtrip must be exactly unchanged; use Project preview for an edit')
            return {'ok':True,'program':pin,'restored_source_sha256':sha(n),'canonical_bytes_identical':True,'definition_id':definition,'authority_scope':'read_only_roundtrip_no_second_authority'},0
        candidate,request=x.delta(text,definition)
        prior=ws.preview(pin,request)
        need(prior.get('candidate_source_sha256')==sha(candidate),'E_PIN','Project candidate differs from exact text projection delta')
        result={'ok':True,'program':pin,'definition_id':definition,'locator_scope':'pinned_revision_relative_expression_anchors_not_permanent_NodeID','request':request,
                'candidate_source_sha256':sha(candidate),'preview':prior,'publication':'not_published'}
        if op=='preview':return result,0
        need(prior.get('preview_token') is not None and prior['preview_token']==args.preview_token,'E_STALE','text edit preview token differs or requires independent approval')
        new,gate=ws.commit(pin,request,args.preview_token,False)
        need(new['source_sha256']==sha(candidate),'E_GATE','published source differs from exact candidate')
        return {**result,'new_program':new,'gate':gate,'publication':'published_by_original_Project_Gate_CAS'},0
    except view.TextRefusal as e:return {'ok':False,'code':e.code,'error':str(e),'publication':'not_published'},1
    finally:
        if ws:ws.close()
