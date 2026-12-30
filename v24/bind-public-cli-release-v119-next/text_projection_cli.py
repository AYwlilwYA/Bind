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
            p.add_argument('--workspace',type=Path,required=True);p.add_argument('--pin',type=Path,required=True);p.add_argument('--definition',required=op=='commit')
        if op=='view':
            p.add_argument('--output','-o',type=Path,help='new text view file; omit for inline text')
            p.add_argument('--node-path',help='exact current definition-relative semantic locator JSON (not permanent NodeID)')
            p.add_argument('--expected-node-sha',help='optional exact node fingerprint; requires node path')
            p.add_argument('--show-map',action='store_true',help='show all aliases available from this pin')
            p.add_argument('--node-id',help='exact original standard stable NodeID (read-only)')
            p.add_argument('--max-bytes',type=int,help='bounded ordinary standard structural text response; default 65536')
            p.add_argument('--copy-template-output',type=Path,help='copy selected stable expression into a new derived graph clipboard file')
        elif op=='preview':
            form=p.add_mutually_exclusive_group(required=True);form.add_argument('--text-file',type=Path);form.add_argument('--node-id',help='select an exact original standard NodeID for a guided graph proposal, not editable text')
            p.add_argument('--value-type',choices=('i64','bool','text'));p.add_argument('--value',help='explicit scalar literal value (no evaluation)')
            p.add_argument('--add-i64',help='optional explicit second i64 operand; insert the existing add expression instead of a literal')
            p.add_argument('--call-target',help='exact existing static DefID to call at the selected replaceable leaf')
            p.add_argument('--paste-template',type=Path,help='explicitly replace selected leaf with an existing same-Store copied graph expression')
            p.add_argument('--bind',action='append',nargs=3,metavar=('TARGET_PORT','KIND','VALUE'),help='one explicit binding in evaluation order: i64|bool|text|port|old; old uses value -')
            p.add_argument('--expected-node-sha',help='optional fingerprint from the pinned structural view')
            p.add_argument('--request-output',type=Path,help='new ordinary request file for the existing commit command; never overwrite')
        else:p.add_argument('--text-file',type=Path,required=True)
        if op in ('preview','commit'):
            p.add_argument('--receipt',choices=('full','compact'),default='full',help='Explicit compact terminal receipt; original full result remains default')
            p.add_argument('--full-receipt',type=Path,help='With --receipt compact, optional NEW exact full original receipt file')
        if op=='commit':
            p.add_argument('--preview-token',required=True)
            p.add_argument('--next-pin',type=Path,help='Save exact accepted new ProgramPin as a NEW file, never overwrite or use later head')
def read_text(p,need):
    fd=os.open(p,os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC|os.O_NOFOLLOW)
    try:
        s=os.fstat(fd);need(stat.S_ISREG(s.st_mode) and s.st_size<=4*1024*1024,'E_RESOURCE','bounded regular text view required')
        with os.fdopen(fd,'rb',closefd=False) as f:b=f.read(4*1024*1024+1)
        need(len(b)<=4*1024*1024,'E_RESOURCE','text view exceeds limit');return b.decode('utf-8')
    finally:os.close(fd)
def locked_clipboard(need):
    path=Path(__file__).resolve().parent/'standard_locked_expression_clipboard.py'
    need(path.is_file() and not path.is_symlink() and hashlib.sha256(path.read_bytes()).hexdigest()=='68b3bdb646378b13635cc4d74bac3e658eb61a3db553c0e7ca6febeea4454be3','E_ENGINE','exact locked expression clipboard helper differs')
    import standard_locked_expression_clipboard
    return standard_locked_expression_clipboard

def guided_preview(args,ws,snapshot,pin,renderer,canon,sha,publish_files,need):
    # The text view is only a selector/display. The original graph supplies the
    # leaf and fingerprint; the original Project is the sole candidate planner.
    if args.call_target is None and args.paste_template is None:need(args.bind is None and args.value_type is not None and args.value is not None,'E_INPUT','explicit typed value required for guided node preview')
    x=renderer.Presentation(snapshot,pin);row=x.live.get(args.node_id)
    need(row is not None and row.get('kind')=='expr','E_NOT_FOUND','exact current expression NodeID required')
    f=row['definition_id'];need(args.definition is None or args.definition==f,'E_NOT_FOUND','NodeID belongs to another definition')
    need(f.split('::',1)[0] not in x.locked,'E_SCOPE','locked library definition is not an application edit')
    d=x.select(f);old=renderer.at(d,row['path']);oldhash=sha(old)
    need(args.expected_node_sha is None or args.expected_node_sha==oldhash,'E_STALE','selected node fingerprint differs')
    literal=isinstance(old,dict)and set(old)=={'op','value'}and old['op']=='const'and type(old['value'])in (int,bool,str)
    ref=isinstance(old,dict)and set(old)=={'op','id'}and old['op']=='ref'and isinstance(old['id'],str)
    need(literal or ((args.call_target is not None or args.paste_template is not None) and ref),'E_EDIT','guided preview replaces ordinary scalar constants or references in explicit call/paste')
    def integer(v):
        import re
        need(isinstance(v,str)and len(v)<=20 and re.fullmatch(r'-?(0|[1-9][0-9]*)',v) is not None,'E_INPUT','explicit decimal i64 required')
        q=int(v);need(-(1<<63)<=q<(1<<63),'E_INPUT','i64 value outside signed bounds');return q
    def scalar(kind,value):
        if kind=='i64':v=integer(value)
        elif kind=='bool':
            need(value in ('true','false'),'E_INPUT','Boolean value must be true or false');v=value=='true'
        else:
            need(kind=='text' and len(value.encode('utf8'))<=4096,'E_INPUT','typed bounded text value required');v=value
        return {'op':'const','value':v}
    call_plan=None;paste_plan=None
    if args.paste_template is not None:
        need(args.call_target is None and args.value_type is None and args.value is None and args.add_i64 is None,'E_INPUT','choose explicit graph paste alone, not another edit form')
        clipboard=locked_clipboard(need);val,paste_plan=clipboard.plan_paste(args,ws,snapshot,f,old,row,scalar,read_text);op='standard_replace_node_v1'
    elif args.call_target is None:
        need(args.bind is None and args.value_type is not None and args.value is not None,'E_INPUT','explicit typed value required for guided node preview')
        # Preserve the original scalar input/refusal contract.
        if args.value_type=='text':need(len(args.value.encode('utf8'))<=4096,'E_RESOURCE','guided text literal exceeds 4096 bytes')
        val=scalar(args.value_type,args.value);op='standard_replace_leaf_v1'
        if args.add_i64 is not None:
            need(args.value_type=='i64','E_INPUT','add requires two explicit i64 values')
            val={'op':'prim','name':'add','args':[val,{'op':'const','value':integer(args.add_i64)}]};op='standard_replace_node_v1'
    else:
        need(args.value_type is None and args.value is None and args.add_i64 is None,'E_INPUT','choose literal/add or an explicit shared call, not both')
        target=args.call_target;need(target in x.defs,'E_NOT_FOUND','exact existing static DefID required')
        owner=f.split('::',1)[0];tp,member=target.split('::',1);dest=x.defs[target]
        if owner!=tp:
            pkg=next((p for p in x.src['packages'] if p['id']+'@'+p['version']==tp),None)
            need(pkg is not None and member in pkg['exports'],'E_SCOPE','cross-package target must already be exported')
        b=args.bind or [];need(len(b)<=32,'E_RESOURCE','at most 32 explicit call bindings')
        ports=dest['ports'];need(len(ports)<=32,'E_RESOURCE','guided target has more than 32 parameters')
        edges=[];seen=set();old_uses=0
        for pid,kind,value in b:
            need(pid in ports and pid not in seen,'E_BIND','binding must select each exact target PortID once')
            seen.add(pid)
            if kind=='old':
                need(value=='-','E_INPUT','old binding requires the explicit - marker');operand=old
            elif kind=='port':
                need(value in d['ports'],'E_BIND','source parameter PortID must belong to selected caller definition')
                operand={'op':'ref','id':value}
            else:
                need(kind in ('i64','bool','text'),'E_INPUT','binding kind must be i64, bool, text, port or old')
                operand=scalar(kind,value)
            old_uses+=canon(operand)==canon(old)
            edges.append({'port_id':pid,'value':operand})
        need(seen==set(ports),'E_BIND','all exact target PortIDs must be explicitly bound, no guessed defaults')
        need(not ref or old_uses==1,'E_BIND','selected reference must be retained exactly once; no implicit discard or duplication')
        val={'op':'call','target':target,'args':edges};op='standard_replace_node_v1'
        need(len(canon(val))<=8192,'E_RESOURCE','explicit call expression exceeds original planner limit')
        call_plan={'target_definition_id':target,'display_order':dest['port_display_order'],'evaluation_order':[z['port_id']for z in edges],'call_edges':edges,
                   'old_reference_uses':old_uses if ref else None,'scope':'new static call only; original surrounding edge order and definitions are not edited'}
    need(canon(old)!=canon(val),'E_EDIT','no change to selected original node')
    request={'op':op,'node_id':args.node_id,'old_node_sha':oldhash,'value':val}
    prior=ws.preview(pin,request)
    need(prior.get('program')==pin and prior.get('request')==request and prior.get('status')=='checked_candidate_execution_pending' and isinstance(prior.get('preview_token'),str),'E_ENGINE','original checked graph preview receipt differs')
    result={'ok':True,'program':pin,'definition_id':f,'node_id':args.node_id,'old_node_sha256':oldhash,'old_value':old,'new_value':val,'request':request,
            'candidate_source_sha256':prior['candidate_source_sha256'],'preview_token':prior['preview_token'],'status':prior['status'],'publication':'not_published','runtime_cases':'not_run_in_preview','scope':'guided graph proposal at exact original ProgramPin; original commit still requires independent business Gate and CAS'}
    if call_plan is not None:result['call_plan']=call_plan
    if paste_plan is not None:result['paste_plan']=clipboard.verify_preview(snapshot,row,args.node_id,val,paste_plan,prior)
    need(len(canon(result))<=32768,'E_RESOURCE','guided response exceeds bound')
    if args.request_output:
        p=args.request_output.absolute();publish_files([(p,canon(request)+b'\n')]);need(p.read_bytes()==canon(request)+b'\n','E_OUTPUT','new request bytes differ');result['request_file']=str(p)
    return result,0

def stable_text_delta(need):
    path=Path(__file__).resolve().parent/'standard_text_leaf_edit.py'
    need(path.is_file() and not path.is_symlink() and hashlib.sha256(path.read_bytes()).hexdigest()=='19dc302994ac9b0595145c8bade496d2cde92a7e08fff3cdf143c6fe3121a6bb','E_ENGINE','exact additive stable text delta adapter differs')
    import standard_text_leaf_edit
    return standard_text_leaf_edit

def execute(args,Workspace,exact_config,read_json,file_pin,pin_validate,canon,sha,publish_files,need):
    op=args.text_command;ws=None;snapshot=None;next_pin=None
    guided=op=='preview' and args.node_id is not None
    try:
        if op=='commit' and getattr(args,'next_pin',None) is not None:next_pin=stable_text_delta(need).pin_destination(args.next_pin,Path(__file__).resolve().parent.parent)
        if op=='preview' and not guided:
            need(args.definition is not None and all(v is None for v in (args.value_type,args.value,args.add_i64,args.expected_node_sha,args.request_output,args.call_target,args.bind,args.paste_template)),'E_INPUT','legacy preview selects definition and text file only')
        if getattr(args,'source',None):
            s=read_json(args.source);pin=file_pin(s)
            if args.pin:pin_validate(read_json(args.pin),pin)
        else:
            c=exact_config(args.workspace)
            need(c['kind']=='flat' and not c.get('source_profile'),'E_SCOPE','initial compact text view admits ordinary flat Project authority only')
            if op in ('preview','commit') and not guided:
                need(c.get('edit_profile') in ('semantic-edit-v1','node-edit-v1','standard-0.1-workbench-direct-large','standard-0.1-workbench-direct-large-locked','standard-0.1-workbench-direct-graph-move'),'E_SCOPE','text-file edits require an existing supported original editor operation; no migration or guessed profile')
            ws=Workspace(c,write=op=='commit')
            pin=read_json(args.pin) if args.pin else ws.head_pin()
            snapshot=ws.read(pin);s=snapshot['source']
        need(sha(s)==pin['source_sha256'],'E_PIN','source authority differs')
        if isinstance(s,dict) and s.get('schema')=='bind-standard-bundle-v0.1':
            need(snapshot is not None,'E_SCOPE','standard structural text requires an existing accepted ProgramPin; no textual source alias')
            if op in ('preview','commit') and not guided:
                helper=stable_text_delta(need);x,rc=helper.standard_edit(args,ws,snapshot,pin,read_text,canon,sha,need,next_pin)
                return helper.save_accepted_pin(x,rc,next_pin,publish_files,canon)
            need(op=='view' or guided,'E_SCOPE','standard structural text roundtrip remains read-only projection, no source alias')
            renderer=Path(__file__).resolve().parent/'standard_structural_text.py'
            need(renderer.is_file() and not renderer.is_symlink() and hashlib.sha256(renderer.read_bytes()).hexdigest()=='80ae6460ad17483fbb7729dba1c8fb34959616cbd1f20b6c3c37da80655eec41','E_ENGINE','exact current standard structural renderer differs')
            import standard_structural_text
            if guided:return guided_preview(args,ws,snapshot,pin,standard_structural_text,canon,sha,publish_files,need)
            if args.copy_template_output is not None:return locked_clipboard(need).copy_expression(args,ws,snapshot,pin,standard_structural_text,publish_files)
            return standard_structural_text.execute(args,snapshot,pin,publish_files)
        need(not guided,'E_SCOPE','guided stable NodeID edits require accepted ordinary standard source')
        if op=='view':need(args.node_id is None and args.max_bytes is None and args.copy_template_output is None,'E_SCOPE','stable NodeID/bounded response options require accepted standard direct structural projection')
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
        delta_capture=None
        if (c.get('edit_profile')=='node-edit-v1' and op in ('preview','commit')) or next_pin is not None:path,text,delta_capture=stable_text_delta(need).text_capture(args.text_file)
        else:text=read_text(args.text_file,need)
        if op=='roundtrip':
            n=x.decode(text,definition);need(canon(n)==canon(s),'E_EDIT','roundtrip must be exactly unchanged; use Project preview for an edit')
            return {'ok':True,'program':pin,'restored_source_sha256':sha(n),'canonical_bytes_identical':True,'definition_id':definition,'authority_scope':'read_only_roundtrip_no_second_authority'},0
        candidate,request=x.delta(text,definition);delta=None
        if c.get('edit_profile')=='node-edit-v1':
            helper=stable_text_delta(need);request,delta=helper.legacy_request(ws,snapshot,request,candidate,canon,sha);delta['edited_draft_sha256']=hashlib.sha256(delta_capture[0]).hexdigest();helper.text_guard(path,delta_capture)
        prior=ws.preview(pin,request)
        if delta is not None:
            helper.text_guard(path,delta_capture);need(canon(prior.get('program'))==canon(pin) and canon(prior.get('request'))==canon(request),'E_PIN','exact original preview program/request differs')
        need(prior.get('candidate_source_sha256')==sha(candidate),'E_PIN','Project candidate differs from exact text projection delta')
        result={'ok':True,'program':pin,'definition_id':definition,'locator_scope':'pinned_revision_relative_expression_anchors_not_permanent_NodeID','request':request,
                'candidate_source_sha256':sha(candidate),'preview':prior,'publication':'not_published'}
        if delta is not None:
            need(sha(prior['identity_registry'])==delta['new_registry_sha256'],'E_PIN','original node planner stable registry differs');result.update(locator_scope='original_stable_NodeID_at_exact_ProgramPin',text_delta=delta)
        if op=='preview':return result,0
        need(prior.get('preview_token') is not None and prior['preview_token']==args.preview_token,'E_STALE','text edit preview token differs or requires independent approval')
        if delta is not None or next_pin is not None:
            helper=stable_text_delta(need);x,rc=helper.commit_checked(args,ws,pin,request,candidate,prior,result,path,delta_capture,canon,sha,next_pin=next_pin)
            return helper.save_accepted_pin(x,rc,next_pin,publish_files,canon)
        new,gate=ws.commit(pin,request,args.preview_token,False)
        need(new['source_sha256']==sha(candidate),'E_GATE','published source differs from exact candidate')
        return {**result,'new_program':new,'gate':gate,'publication':'published_by_original_Project_Gate_CAS'},0
    except view.TextRefusal as e:return {'ok':False,'code':e.code,'error':str(e),'publication':'not_published'},1
    finally:
        if ws:ws.close()
