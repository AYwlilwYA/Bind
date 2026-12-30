"""Non-executing workspace sticky notes in the same real authority DB.

ProgramPin and approvals are read through existing Workspace. Note events are
an independent append-only metadata revision chain; never written into source,
program snapshot or approved policy. SQLite's same writer lock orders a note
mutation against real program commits and other note mutations.
"""
from __future__ import annotations
import copy,json,re,sqlite3,uuid,os
from pathlib import Path
from experiments.object_view import Error,need,canon,sha,locate,at,query as source_query

TABLE='bind_annotation_events_v1'
MAX_EVENTS=4096
MAX_EVENT_BYTES=16384
MAX_TEXT_BYTES=4096
PIN_KEYS={'store_id','revision','snapshot_sha256','source_sha256','source_schema'}
NOTE_PIN_KEYS={'store_id','revision','notes_sha256'}
RETIRING_EDITORS={'semantic-edit-v1','composed-semantic-edit-v1','bundle-semantic-v1'}
HEX=re.compile(r'[0-9a-f]{64}\Z')
ID=re.compile(r'[0-9a-f]{32}\Z')

def exact(x,keys):return isinstance(x,dict)and set(x)==set(keys)
def hexsha(x):return isinstance(x,str)and HEX.fullmatch(x)is not None
def identifier(x):return isinstance(x,str)and bool(x)and len(x)<=512
def path_ok(x):return isinstance(x,list)and 0<len(x)<=128 and all((isinstance(k,str)and 0<len(k)<=512)or(type(k)is int and 0<=k<=1_000_000)for k in x)
def valid_program(p,sid):
    return exact(p,PIN_KEYS)and p['store_id']==sid and type(p['revision'])is int and p['revision']>=1 and hexsha(p['snapshot_sha256'])and hexsha(p['source_sha256'])and (type(p['source_schema'])is int or isinstance(p['source_schema'],str))
def valid_note_pin(p,sid):
    return exact(p,NOTE_PIN_KEYS)and p['store_id']==sid and type(p['revision'])is int and 0<=p['revision']<=MAX_EVENTS and hexsha(p['notes_sha256'])
def empty_pin(sid):
    return {'store_id':sid,'revision':0,'notes_sha256':sha({'schema':'bind.annotation-empty-v1','store_id':sid})}
def text_ok(x):
    return isinstance(x,str)and bool(x.strip())and len(x.encode('utf-8'))<=MAX_TEXT_BYTES and not any(ord(c)<32 and c not in '\n\t\r'for c in x)
def valid_note_id(x):return isinstance(x,str)and ID.fullmatch(x)is not None

def anchor_spec(a):
    b={'kind':a['kind'],'definition_id':a['definition_id']}
    if a['kind']=='port':b['port_id']=a['port_id']
    if a['kind']=='node':b.update(relative_path=a['relative_path'],node_kind=a['node_kind'],node_sha256=a['node_sha256'])
    return b

def build_anchor(spec,pin,source):
    need(isinstance(spec,dict)and spec.get('kind')in ('definition','port','node')and identifier(spec.get('definition_id')),'E_ANNOTATION','exact definition/port/node anchor required')
    k=spec['kind'];fid=spec['definition_id'];base={'kind','definition_id'}
    required=base if k=='definition'else base|{'port_id'}if k=='port'else base|{'relative_path','node_kind','node_sha256'}
    need(set(spec)==required,'E_ANNOTATION','unexpected anchor fields')
    origins=locate(source);need(fid in origins,'E_NOT_FOUND','stable definition target does not exist in selected source')
    owner=origins[fid];fn=at(source,owner['path'])
    a={**copy.deepcopy(spec),'program':copy.deepcopy(pin),'definition_sha256':sha(fn),'object_section':owner['section']}
    if k=='port':
        pid=spec['port_id'];need(identifier(pid)and isinstance(fn.get('params'),dict)and pid in fn['params'],'E_NOT_FOUND','exact declared PortID not found')
        a['port_sha256']=sha(fn['params'][pid])
    elif k=='node':
        need(owner['section']=='defs'and path_ok(spec['relative_path'])and spec['relative_path'][0]=='body'and spec['node_kind']in ('stmt','expr','edge')and hexsha(spec['node_sha256']),'E_ANNOTATION','exact revision semantic body locator and digest required')
        # Same original semantic locator validation as ordinary public
        # source query. Never treat arbitrary constant JSON payload as ops.
        req={'select':fid,'relation':'self','anchor':{'locator':owner['path']+spec['relative_path'],'node_fingerprint':spec['node_sha256']},'expected_source_sha256':pin['source_sha256'],'max_bytes':8192}
        result=source_query(source,req);row=result['rows'][0]
        need(row['kind']==spec['node_kind']and row['node_fingerprint']==spec['node_sha256'],'E_STALE','exact semantic node kind/digest differs')
    return a

def anchor_shape(a,sid):
    if not isinstance(a,dict)or a.get('kind')not in ('definition','port','node'):return False
    k=a['kind'];base={'kind','definition_id','program','definition_sha256','object_section'}
    extra=set()if k=='definition'else {'port_id','port_sha256'}if k=='port'else {'relative_path','node_kind','node_sha256'}
    return exact(a,base|extra)and identifier(a['definition_id'])and valid_program(a['program'],sid)and hexsha(a['definition_sha256'])and a['object_section']in ('defs','imports')and (k!='port'or(identifier(a['port_id'])and hexsha(a['port_sha256'])))and(k!='node'or(path_ok(a['relative_path'])and a['relative_path'][0]=='body'and a['node_kind']in ('stmt','expr','edge')and hexsha(a['node_sha256'])and a['object_section']=='defs'))

def note_shape(n,sid):
    return exact(n,{'note_id','version','text','anchor','created_program','updated_program','deleted'})and valid_note_id(n['note_id'])and type(n['version'])is int and 1<=n['version']<=MAX_EVENTS and text_ok(n['text'])and anchor_shape(n['anchor'],sid)and valid_program(n['created_program'],sid)and valid_program(n['updated_program'],sid)and type(n['deleted'])is bool

def transition(event,previous,notes,sid):
    # Replayed immutable append chain must have exact transitions. A plain
    # SHA chain detects damage, not a hostile local DB owner's authenticity.
    need(exact(event,{'schema','store_id','revision','parent_sha256','program','op','note'})and event['schema']=='bind.annotation-event-v1'and event['store_id']==sid and type(event['revision'])is int and event['revision']==previous['revision']+1 and event['parent_sha256']==previous['notes_sha256']and valid_program(event['program'],sid),'E_ANNOTATION_INTEGRITY','annotation event chain or program identity differs')
    n=event['note'];need(note_shape(n,sid)and n['updated_program']==event['program'],'E_ANNOTATION_INTEGRITY','annotation note fields differ')
    op=event['op'];old=notes.get(n['note_id'])
    if op=='create':
        need(old is None and n['version']==1 and not n['deleted']and n['created_program']==event['program']==n['anchor']['program'],'E_ANNOTATION_INTEGRITY','invalid note creation')
    else:
        need(op in ('edit','delete','reanchor')and old is not None and not old['deleted']and n['version']==old['version']+1 and n['created_program']==old['created_program'] and n['updated_program']['revision']>=old['updated_program']['revision'],'E_ANNOTATION_INTEGRITY','invalid annotation revision transition')
        allowed={'version','updated_program'}|({'text'}if op=='edit'else {'deleted'}if op=='delete'else {'anchor'})
        need(all(n[k]==old[k]for k in n if k not in allowed),'E_ANNOTATION_INTEGRITY','note transition modified unrelated fields')
        if op=='delete':need(n['deleted'],'E_ANNOTATION_INTEGRITY','delete must be an explicit tombstone')
        elif op=='edit':need(n['text']!=old['text'],'E_ANNOTATION_INTEGRITY','empty note edit')
        else:need(n['anchor']['program']==event['program']and n['anchor']!=old['anchor'],'E_ANNOTATION_INTEGRITY','reanchor must bind a new exact anchor')
    notes[n['note_id']]=copy.deepcopy(n)
    return {'store_id':sid,'revision':event['revision'],'notes_sha256':sha(event)}

def present(db):
    r=db.execute('SELECT type FROM sqlite_master WHERE name=?',(TABLE,)).fetchone()
    if r is None:return False
    need(r[0]=='table'and [x[1]for x in db.execute('PRAGMA table_info('+TABLE+')')]==['revision','store_id','parent_sha256','digest','event'],'E_ANNOTATION_INTEGRITY','unknown annotation table layout')
    return True

def load(db,sid,want=None):
    if want is not None:need(valid_note_pin(want,sid),'E_PIN','exact workspace NotePin required')
    p=empty_pin(sid);notes={};events=[]
    if present(db):
        total=db.execute('SELECT count(*) FROM '+TABLE).fetchone()[0];need(total<=MAX_EVENTS,'E_RESOURCE','annotation event bound exceeded')
        end=want['revision']if want is not None else total
        for rev,store,parent,digest,raw in db.execute('SELECT revision,store_id,parent_sha256,digest,event FROM '+TABLE+' WHERE revision<=? ORDER BY revision',(end,)):
            need(type(raw)is bytes and len(raw)<=MAX_EVENT_BYTES,'E_ANNOTATION_INTEGRITY','bounded canonical annotation event required')
            try:x=json.loads(raw)
            except (ValueError,UnicodeError)as e:raise Error('E_ANNOTATION_INTEGRITY','invalid annotation event JSON')from e
            need(canon(x)==raw and store==sid and rev==p['revision']+1 and parent==p['notes_sha256']and digest==sha(x),'E_ANNOTATION_INTEGRITY','annotation row/hash differs')
            p=transition(x,p,notes,sid);need(p['notes_sha256']==digest,'E_ANNOTATION_INTEGRITY','annotation event digest differs');events.append(x)
        if want is None:need(p['revision']==total,'E_ANNOTATION_INTEGRITY','annotation event revision gap')
    if want is not None:need(canon(want)==canon(p),'E_STALE','annotation revision/hash not found')
    return p,notes,events

def open_db(c,write=False):
    need(not write or c['writable']and not c.get('frozen_head_sha256'),'E_READONLY','workspace is read-only for notes')
    uri=c['database'].as_uri()+('?mode=rw'if write else '?mode=ro'+('&immutable=1'if c.get('frozen_head_sha256')else''))
    db=sqlite3.connect(uri,uri=True,timeout=30,isolation_level=None)
    if write:db.execute('PRAGMA synchronous=FULL')
    else:db.execute('PRAGMA query_only=ON')
    return db

def require_raw_head(db,pin):
    # The existing Workspace authenticates the logical source and policy
    # before this call. Under the same real SQLite writer lock check the
    # exact raw authority row, not a stale copied program or second head.
    r=db.execute('SELECT id,rev,digest,snapshot FROM head WHERE single=1').fetchone()
    need(r is not None and r[:3]==(pin['store_id'],pin['revision'],pin['snapshot_sha256']),'E_STALE','program head changed before annotation mutation')
    s=json.loads(r[3]);source=s.get('source',s.get('bundle'))
    need(sha(s)==pin['snapshot_sha256']and s.get('store_id')==pin['store_id']and s.get('revision')==pin['revision']and isinstance(source,dict)and sha(source)==pin['source_sha256']and source.get('schema')==pin['source_schema'],'E_STORE','actual head source integrity differs')

def mutate(c,pin,source,expected,request):
    sid=pin['store_id'];need(valid_note_pin(expected,sid),'E_PIN','exact prior NotePin required')
    need(isinstance(request,dict)and request.get('op')in ('create','edit','delete','reanchor'),'E_ANNOTATION','explicit metadata operation required')
    op=request['op'];keys={'op','anchor','text'}if op=='create'else {'op','note_id','expected_note_version'}|({'text'}if op=='edit'else {'anchor'}if op=='reanchor'else set())
    need(set(request)==keys,'E_ANNOTATION','unexpected annotation mutation fields')
    if op in ('create','edit'):need(text_ok(request['text']),'E_ANNOTATION','note requires nonempty bounded UTF-8 text, no control payloads')
    if op!='create':need(valid_note_id(request['note_id'])and type(request['expected_note_version'])is int and request['expected_note_version']>=1,'E_ANNOTATION','exact stable NoteID and prior note version required')
    a=build_anchor(request['anchor'],pin,source)if op in ('create','reanchor')else None
    db=open_db(c,True)
    try:
        db.execute('BEGIN IMMEDIATE')
        try:
            require_raw_head(db,pin);old,notes,_=load(db,sid)
            need(canon(expected)==canon(old),'E_STALE','annotation head changed; reread before editing')
            need(old['revision']<MAX_EVENTS,'E_RESOURCE','annotation event bound reached')
            if op=='create':
                note_id=uuid.uuid4().hex;need(note_id not in notes,'E_ANNOTATION_INTEGRITY','note identity collision')
                n={'note_id':note_id,'version':1,'text':request['text'],'anchor':a,'created_program':pin,'updated_program':pin,'deleted':False}
            else:
                n=copy.deepcopy(notes.get(request['note_id']));need(n is not None and not n['deleted'],'E_NOT_FOUND','active NoteID not found')
                need(n['version']==request['expected_note_version'],'E_STALE','note version changed');n['version']+=1;n['updated_program']=pin
                if op=='edit':need(n['text']!=request['text'],'E_ANNOTATION','note text is unchanged');n['text']=request['text']
                elif op=='delete':n['deleted']=True
                else:need(n['anchor']!=a,'E_ANNOTATION','anchor is unchanged');n['anchor']=a
            event={'schema':'bind.annotation-event-v1','store_id':sid,'revision':old['revision']+1,'parent_sha256':old['notes_sha256'],'program':pin,'op':op,'note':n}
            new=transition(event,old,notes,sid);data=canon(event);need(len(data)<=MAX_EVENT_BYTES,'E_RESOURCE','annotation event exceeds byte limit')
            if not present(db):
                db.execute('CREATE TABLE '+TABLE+'(revision INTEGER PRIMARY KEY, store_id TEXT NOT NULL, parent_sha256 TEXT NOT NULL, digest TEXT NOT NULL UNIQUE, event BLOB NOT NULL)')
                for action in ('UPDATE','DELETE'):
                    db.execute('CREATE TRIGGER '+TABLE+'_no_'+action.lower()+' BEFORE '+action+' ON '+TABLE+" BEGIN SELECT RAISE(ABORT,'annotation history is append-only'); END")
            db.execute('INSERT INTO '+TABLE+' VALUES(?,?,?,?,?)',(event['revision'],sid,event['parent_sha256'],new['notes_sha256'],data))
            db.execute('COMMIT')
        except BaseException:
            if db.in_transaction:db.execute('ROLLBACK')
            raise
        return {'ok':True,'program':pin,'notes_pin':new,'previous_notes_pin':old,'event':event,'publication':'annotation_metadata_only_program_unchanged','not_business_approval':True}
    finally:db.close()

def attachment(a,pin,source,auth,origins):
    fid=a['definition_id'];k=a['kind']
    if pin['revision']<a['program']['revision']:return {'status':'not_yet_anchored','attached':False}
    if fid not in origins:return {'status':'missing_definition','attached':False}
    o=origins[fid];n=at(source,o['path']);owner_sha=sha(n)
    r={'current_definition_sha256':owner_sha,'anchor_definition_sha256':a['definition_sha256']}
    if k=='port':
        if a['port_id']not in n.get('params',{}):return {**r,'status':'missing_port','attached':False}
        r.update(current_port_sha256=sha(n['params'][a['port_id']]),anchor_port_sha256=a['port_sha256'])
    if canon(a['program'])==canon(pin):return {**r,'status':'attached_exact','attached':True}
    if k=='node':return {**r,'status':'node_needs_reconnect','attached':False,'reason':'revision-scoped locator is not a persistent OpID'}
    if auth.get('editor_profile')not in RETIRING_EDITORS:return {**r,'status':'same_id_continuity_unverified','attached':False,'reason':'selected editor does not provide protected identity retirement evidence'}
    if o['section']!=a['object_section']or owner_sha!=a['definition_sha256']or k=='port'and r['current_port_sha256']!=a['port_sha256']:
        return {**r,'status':'same_id_changed_review','attached':False,'reason':'same stable identity, authored note belongs to earlier content'}
    return {**r,'status':'same_id_unchanged','attached':True,'reason':'same protected stable identity and unchanged authored fingerprint'}

def view(c,ws,pin,box,want,*,definition=None,note_id=None,offset=0,limit=32,include_deleted=False,historical=False):
    need(type(offset)is int and offset>=0 and type(limit)is int and 1<=limit<=64,'E_INPUT','bounded note pagination required')
    need(definition is None or identifier(definition),'E_INPUT','stable DefID selector required')
    need(note_id is None or valid_note_id(note_id),'E_INPUT','stable NoteID selector required')
    db=open_db(c)
    try:
        db.execute('BEGIN');np,notes,events=load(db,pin['store_id'],want);db.execute('COMMIT')
    finally:db.close()
    source=box['source'];auth=box['authority'];origins=locate(source);cache={pin['snapshot_sha256']:box}
    def prior_anchor(a):
        ap=a['program'];d=ap['snapshot_sha256']
        if d not in cache:cache[d]=ws.query_input(ap,True)
        prev=cache[d];need(prev['program']==ap and sha(prev['source'])==ap['source_sha256'],'E_ANNOTATION_INTEGRITY','authored program pin differs')
        try:actual=build_anchor(anchor_spec(a),ap,prev['source'])
        except Error as e:raise Error('E_ANNOTATION_INTEGRITY','authored anchor no longer validates against retained exact history: '+str(e))from e
        need(canon(actual)==canon(a),'E_ANNOTATION_INTEGRITY','authored anchor fingerprint differs from retained exact history')
    if note_id is not None:
        selected=[e for e in events if e['note']['note_id']==note_id];need(bool(selected),'E_NOT_FOUND','NoteID not found in selected annotation revision')
        need(offset<=len(selected),'E_INPUT','note history offset beyond result')
        page=selected[offset:offset+limit]
        for ev in page:prior_anchor(ev['note']['anchor'])
        rows=copy.deepcopy(page)
    else:
        selected=[n for n in notes.values()if (include_deleted or not n['deleted'])and (definition is None or n['anchor']['definition_id']==definition)]
        selected.sort(key=lambda n:(n['anchor']['definition_id'],n['note_id']));need(offset<=len(selected),'E_INPUT','note offset beyond result')
        rows=[]
        for n in selected[offset:offset+limit]:
            prior_anchor(n['anchor'])
            rows.append({'note':copy.deepcopy(n),'attachment':{'status':'deleted','attached':False}if n['deleted']else attachment(n['anchor'],pin,source,auth,origins)})
    if not historical:need(canon(ws.head_pin())==canon(pin),'E_STALE','program head changed during note read')
    nxt=offset+len(rows)
    return {'ok':True,'program':pin,'notes_pin':np,'rows':rows,'total':len(selected),'offset':offset,'next_offset':nxt if nxt<len(selected)else None,'scope':'non_executing_annotation_metadata_not_approval','independent_note_revision':True,'not_business_approval':True}

def register(subs):
    q=subs.add_parser('notes',help='independent non-executing notes on actual workspace objects')
    sub=q.add_subparsers(dest='note_action',required=True)
    for action in ('list','history','mutate'):
        p=sub.add_parser(action);p.add_argument('--workspace',type=Path,required=True);p.add_argument('--pin',type=Path,required=True)
        p.add_argument('--notes-pin',type=Path,required=action=='mutate')
        if action=='mutate':
            r=p.add_mutually_exclusive_group(required=True);r.add_argument('--request');r.add_argument('--request-file',type=Path)
        else:
            p.add_argument('--historical',action='store_true');p.add_argument('--offset',type=int,default=0);p.add_argument('--limit',type=int,default=32)
            if action=='list':p.add_argument('--definition');p.add_argument('--include-deleted',action='store_true')
            else:p.add_argument('--note-id',required=True)

def invoke(args,Workspace,exact_config,read_json,request_value):
    c=exact_config(args.workspace);pin=read_json(args.pin);sid=c['store_id']
    need(valid_program(pin,sid),'E_PIN','exact workspace ProgramPin required')
    want=read_json(args.notes_pin)if args.notes_pin else None
    historical=bool(getattr(args,'historical',False))
    if args.note_action=='mutate':need(c['writable']and not c.get('frozen_head_sha256'),'E_READONLY','workspace is read-only for notes')
    ws=Workspace(c,write=False)
    try:
        box=ws.query_input(pin,historical)
        need(box['program']==pin and sha(box['source'])==pin['source_sha256'],'E_PIN','actual selected source differs')
        if args.note_action=='mutate':return mutate(c,pin,box['source'],want,request_value(args)),0
        return view(c,ws,pin,box,want,definition=getattr(args,'definition',None),note_id=getattr(args,'note_id',None),offset=args.offset,limit=args.limit,include_deleted=getattr(args,'include_deleted',False),historical=historical),0
    except sqlite3.Error as e:raise Error('E_STORE','annotation SQLite operation failed: '+str(e))from e
    finally:ws.close()
