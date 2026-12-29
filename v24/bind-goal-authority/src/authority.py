"""G06: one independent target-flow authority; no execution or proof engine.
A draft is editable. An approved revision is immutable and only a separate
trusted local host key may approve the exact current draft+parent. This is a
local authority boundary, not protection against an OS/DB administrator.
"""
import copy,hashlib,hmac,json,sqlite3,uuid
from pathlib import Path

class GoalError(ValueError):
    def __init__(self,code,msg):self.code=code;super().__init__(msg)
def need(v,code,msg):
    if not v:raise GoalError(code,msg)
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(x):return hashlib.sha256(canon(x)).hexdigest()
def id_(x):return type(x)is str and 0<len(x.encode())<=512 and '\x00' not in x
SECTIONS=('channels','nodes','edges','cases')
NODE_KINDS={'role','input','output','state','event','obligation'}
EDGE_KINDS={'then','requires','on_true','on_false','observes','state_after','indexed_correspondence','same_completion','observed_order'}
DRAFT='bind.target-flow-draft-v1'
def fields(x,required,optional=()):
    need(type(x)is dict and set(required)<=set(x)<=set(required)|set(optional),'E_SCHEMA','unexpected or missing fields')
def ids(rows,label):
    need(type(rows)is list and len(rows)<=1024,'E_RESOURCE',label+' table limit')
    d={}
    for row in rows:
        need(type(row)is dict and id_(row.get('id')) and row['id'] not in d,'E_ID','duplicate/missing '+label+' stable ID')
        d[row['id']]=row
    return d
def path(p):
    need(type(p)is list and len(p)<=64 and all(id_(k) or type(k)is int and 0<=k<1<<31 for k in p),'E_SCHEMA','invalid observation path')
def validate(doc):
    fields(doc,{'schema','id','root_def_id','interface',*SECTIONS})
    need(doc['schema']==DRAFT and id_(doc['id']) and id_(doc['root_def_id']),'E_SCHEMA','invalid target identity')
    need(len(canon(doc))<=2*1024*1024,'E_RESOURCE','draft size limit')
    interface=doc['interface']
    if interface is not None:
        fields(interface,{'params','returns'}, {'type_params'})
        need(type(interface['params'])is dict and all(id_(x) for x in interface['params']),'E_SCHEMA','interface params must use stable IDs')
    tables={s:ids(doc[s],s) for s in SECTIONS}
    for ch in tables['channels'].values():
        fields(ch,{'id','role','path','cardinality','role_paths','endpoint'},{'match_by','open_channel'})
        need(id_(ch['role']) and ch['cardinality'] in ('one','sequence'),'E_SCHEMA','invalid observation channel')
        path(ch['path']);need(type(ch['role_paths'])is list and len(ch['role_paths'])<=16,'E_SCHEMA','invalid role projection')
        for p in ch['role_paths']:path(p)
        if 'match_by'in ch:need(ch['match_by']=='role','E_SCHEMA','unknown observation identity policy')
        if 'open_channel'in ch:need(type(ch['open_channel'])is bool,'E_SCHEMA','open_channel Bool required')
        e=ch['endpoint']
        if e is not None:
            fields(e,{'def_id','kind'},{'port_id','exit'})
            need(id_(e['def_id']) and e['kind'] in ('input_port','return'),'E_SCHEMA','unsupported stable observation endpoint')
            expected={'def_id','kind','port_id'} if e['kind']=='input_port' else {'def_id','kind','exit'}
            need(set(e)==expected and id_(e.get('port_id',e.get('exit'))),'E_SCHEMA','endpoint needs precise stable PortID or exit')
    for n in tables['nodes'].values():
        fields(n,{'id','kind','role'},{'channel','role_signature','obligation'})
        need(n['kind'] in NODE_KINDS and id_(n['role']),'E_SCHEMA','invalid semantic role node')
        if n['kind'] in ('input','output','state','event'):
            need(n.get('channel') in tables['channels'],'E_REF','observation node needs existing channel')
            sig=n.get('role_signature')
            need(type(sig)is list and len(sig)==len(tables['channels'][n['channel']]['role_paths']),'E_SCHEMA','role signature must match observation selector')
        else:
            need(n.get('channel') is None and n.get('role_signature',[])==[],'E_SCHEMA','logical role cannot impersonate actual observation')
        if n['kind']=='obligation':
            o=n.get('obligation');fields(o,{'constraint_id','revision','predicate_def_id'})
            need(id_(o['constraint_id']) and id_(o['predicate_def_id']) and type(o['revision'])is int and o['revision']>0,'E_SCHEMA','regular G04 constraint reference required')
        else:need('obligation' not in n,'E_SCHEMA','only obligation role can refer to a rule')
    for e in tables['edges'].values():
        fields(e,{'id','from','to','kind'})
        need(e['kind'] in EDGE_KINDS and e['from'] in tables['nodes'] and e['to'] in tables['nodes'],'E_REF','invalid target relation')
        if e['kind'] in ('on_true','on_false'):
            need(tables['nodes'][e['from']]['kind']=='obligation','E_SCHEMA','typed Bool outcome requires ordinary constraint role')
        if e['kind']=='requires':
            need(tables['nodes'][e['to']]['kind']=='obligation','E_SCHEMA','requires must connect a real obligation role')
    # Cases are optional. This authoring pass does not require human to
    # enumerate concrete runs. Existing independently authored finite cases
    # can be attached with exact target observed-value pins.
    for case in tables['cases'].values():
        fields(case,{'id','input_sha256','observations','edges'})
        need(type(case['input_sha256'])is str and len(case['input_sha256'])==64 and all(c in '0123456789abcdef' for c in case['input_sha256']),'E_SCHEMA','invalid independent scenario input pin')
        need(type(case['observations'])is dict and set(case['observations'])<=tables['channels'].keys(),'E_REF','unknown observed channel')
        occ=set()
        for ch,rows in case['observations'].items():
            for key,x in ids(rows,'occurrence').items():
                fields(x,{'id','role_id','value','value_sha256'})
                need(key not in occ and x['role_id'] in tables['nodes'] and tables['nodes'][x['role_id']].get('channel')==ch and sha(x['value'])==x['value_sha256'],'E_REF','invalid independent target occurrence')
                occ.add(key)
        need(type(case['edges'])is list,'E_SCHEMA','invalid occurrence relations')
        for e in case['edges']:
            fields(e,{'from','to','kind'})
            need(e['from'] in occ and e['to'] in occ and e['kind'] in ('indexed_correspondence','same_completion','observed_order'),'E_REF','invalid independent observed relation')
    return doc
def blank(target_id,root_def_id,interface=None):
    return validate({'schema':DRAFT,'id':target_id,'root_def_id':root_def_id,'interface':interface,**{s:[] for s in SECTIONS}})
def fingerprint(key):return hashlib.sha256(key).hexdigest()

class GoalStore:
    def __init__(self,path):
        self.path=Path(path)
        need(self.path.is_file(),'E_STORE','existing goal authority required')
        self.db=sqlite3.connect(self.path,isolation_level=None,timeout=10)
        self.db.row_factory=sqlite3.Row
        self.db.execute('PRAGMA foreign_keys=ON')
    def close(self):self.db.close()
    @classmethod
    def create(cls,path,target_id,host_key_fingerprint):
        need(id_(target_id) and len(host_key_fingerprint)==64 and all(c in '0123456789abcdef' for c in host_key_fingerprint),'E_HOST','invalid explicit host verifier')
        p=Path(path)
        try:
            with p.open('xb'):pass
        except FileExistsError:raise GoalError('E_STORE','refuse overwrite existing authority')
        db=sqlite3.connect(p)
        try:
            db.executescript('''
              CREATE TABLE meta(store_id TEXT PRIMARY KEY,target_id TEXT NOT NULL,host_key_sha256 TEXT NOT NULL,head_revision INTEGER NOT NULL,head_sha TEXT);
              CREATE TABLE drafts(id TEXT PRIMARY KEY,revision INTEGER NOT NULL,payload TEXT NOT NULL,payload_sha TEXT NOT NULL,base_revision INTEGER NOT NULL,base_sha TEXT,status TEXT NOT NULL);
              CREATE TABLE approved(revision INTEGER PRIMARY KEY,sha TEXT NOT NULL UNIQUE,approval_receipt TEXT NOT NULL,nonce TEXT NOT NULL UNIQUE,draft_id TEXT NOT NULL,draft_revision INTEGER NOT NULL,payload_sha TEXT NOT NULL,FOREIGN KEY(draft_id,draft_revision) REFERENCES draft_history(id,revision));
              CREATE TABLE draft_history(id TEXT NOT NULL,revision INTEGER NOT NULL,payload_sha TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(id,revision));
            ''')
            db.execute('INSERT INTO meta VALUES(?,?,?,?,?)',(uuid.uuid4().hex,target_id,host_key_fingerprint,0,None));db.commit()
        finally:db.close()
        return cls(path)
    def _meta(self):return self.db.execute('SELECT * FROM meta').fetchone()
    def _draft(self,idv):
        x=self.db.execute('SELECT * FROM drafts WHERE id=?',(idv,)).fetchone()
        need(x is not None,'E_REF','unknown draft');return x
    def _pin(self,row):
        m=self._meta()
        return {'store_id':m['store_id'],'target_id':m['target_id'],'draft_id':row['id'],'draft_revision':row['revision'],
                'draft_sha256':row['payload_sha'],'base_approved_revision':row['base_revision'],'base_approved_sha256':row['base_sha']}
    def head(self):
        m=self._meta()
        return {'store_id':m['store_id'],'target_id':m['target_id'],'approved_revision':m['head_revision'],'approved_sha256':m['head_sha']}
    def create_draft(self,doc=None):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            m=self._meta()
            if doc is None:
                need(m['head_revision']>0,'E_INPUT','initial draft document required')
                doc=self.approved(m['head_revision'])['payload']
            validate(doc);need(doc['id']==m['target_id'],'E_ID','draft must preserve target identity')
            d=uuid.uuid4().hex;encoded=canon(doc).decode();h=sha(doc)
            self.db.execute('INSERT INTO drafts VALUES(?,?,?,?,?,?,?)',(d,1,encoded,h,m['head_revision'],m['head_sha'],'draft'))
            self.db.execute('INSERT INTO draft_history VALUES(?,?,?,?)',(d,1,h,encoded))
            pin=self._pin(self._draft(d));self.db.execute('COMMIT');return pin
        except BaseException:self.db.execute('ROLLBACK');raise
    def draft(self,idv):
        r=self._draft(idv);doc=json.loads(r['payload']);need(sha(doc)==r['payload_sha'],'E_STORE','corrupt draft content')
        return {'pin':self._pin(r),'status':r['status'],'payload':doc}
    def bind(self,pin,delta):
        need(type(delta)is list and 0<len(delta)<=64,'E_EDIT','small nonempty bind batch required')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            r=self._draft(pin['draft_id']);need(r['status']=='draft' and self._pin(r)==pin,'E_STALE','draft pin changed or no longer editable')
            doc=json.loads(r['payload']);need(sha(doc)==r['payload_sha'],'E_STORE','corrupt draft')
            touched=set()
            for x in delta:
                fields(x,{'section','id','value'});s,k,v=x['section'],x['id'],x['value']
                need(s in SECTIONS and id_(k) and (s,k) not in touched,'E_EDIT','unsupported/duplicate stable binding')
                touched.add((s,k));table=doc[s];i=next((i for i,a in enumerate(table) if a['id']==k),None)
                if v is None:need(i is not None,'E_REF','cannot remove missing object');table.pop(i)
                else:
                    need(type(v)is dict and v.get('id')==k,'E_ID','replace preserves stable object ID')
                    if i is None:table.append(copy.deepcopy(v))
                    else:table[i]=copy.deepcopy(v)
            validate(doc);h=sha(doc);enc=canon(doc).decode();rev=r['revision']+1
            self.db.execute('UPDATE drafts SET revision=?,payload=?,payload_sha=? WHERE id=?',(rev,enc,h,r['id']))
            self.db.execute('INSERT INTO draft_history VALUES(?,?,?,?)',(r['id'],rev,h,enc))
            out=self._pin(self._draft(r['id']));self.db.execute('COMMIT');return out
        except BaseException:self.db.execute('ROLLBACK');raise
    def approved(self,revision=None):
        m=self._meta();rev=m['head_revision'] if revision is None else revision
        r=self.db.execute('SELECT * FROM approved WHERE revision=?',(rev,)).fetchone()
        need(r is not None,'E_REF','no approved revision')
        stored=self.db.execute('SELECT payload,payload_sha FROM draft_history WHERE id=? AND revision=?',(r['draft_id'],r['draft_revision'])).fetchone()
        need(stored is not None,'E_STORE','approved immutable draft history missing')
        payload=json.loads(stored['payload']);receipt=json.loads(r['approval_receipt']);authorization=receipt['authorization']
        need(sha(payload)==stored['payload_sha']==r['payload_sha']==authorization['draft_pin']['draft_sha256'],'E_STORE','approved payload hash mismatch')
        obj=project_approved(payload,authorization,receipt);need(sha(obj)==r['sha'],'E_STORE','approved projection pin mismatch')
        return {'pin':{'store_id':m['store_id'],'target_id':m['target_id'],'approved_revision':rev,'approved_sha256':r['sha']},'object':obj,'payload':payload,'receipt':receipt}
    def apply_approval(self,receipt,key):
        """Trusted host-only path. Public Author API never supplies a key.
        HMAC protects this process authority under trusted local storage.
        """
        fields(receipt,{'authorization','mac'})
        a=receipt['authorization'];fields(a,{'draft_pin','new_revision','actor','scope','note','nonce'})
        need(all(id_(a[x]) for x in ('actor','scope','note','nonce')),'E_APPROVAL','explicit host actor/scope/note/nonce required')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            m=self._meta()
            need(type(key)is bytes and len(key)>=32 and hmac.compare_digest(fingerprint(key),m['host_key_sha256']),'E_APPROVAL','wrong trusted host key')
            expected=hmac.new(key,canon(a),hashlib.sha256).hexdigest()
            need(type(receipt['mac'])is str and hmac.compare_digest(expected,receipt['mac']),'E_APPROVAL','approval authorization signature invalid')
            pin=a['draft_pin'];r=self._draft(pin['draft_id'])
            need(r['status']=='draft' and self._pin(r)==pin,'E_STALE','approval no longer refers to exact editable draft bytes')
            need(m['head_revision']==pin['base_approved_revision'] and m['head_sha']==pin['base_approved_sha256'] and a['new_revision']==m['head_revision']+1,'E_STALE','approval parent changed')
            payload=json.loads(r['payload']);validate(payload);need(sha(payload)==r['payload_sha'],'E_STORE','draft changed')
            obj=project_approved(payload,a,receipt)
            h=sha(obj)
            self.db.execute('INSERT INTO approved VALUES(?,?,?,?,?,?,?)',(a['new_revision'],h,canon(receipt).decode(),a['nonce'],r['id'],r['revision'],r['payload_sha']))
            self.db.execute('UPDATE drafts SET status=? WHERE id=?',('approved',r['id']))
            self.db.execute('UPDATE meta SET head_revision=?,head_sha=?',(a['new_revision'],h))
            self.db.execute('COMMIT');return self.head()
        except BaseException:self.db.execute('ROLLBACK');raise

def authorize(pin,key,*,actor,scope,note):
    """Trusted host explicit action, not an operation in a source/goal draft."""
    need(type(key)is bytes and len(key)>=32,'E_HOST','host secret required')
    need(all(id_(x) for x in (actor,scope,note)),'E_APPROVAL','explicit scope required')
    a={'draft_pin':copy.deepcopy(pin),'new_revision':pin['base_approved_revision']+1,'actor':actor,'scope':scope,'note':note,'nonce':uuid.uuid4().hex}
    return {'authorization':a,'mac':hmac.new(key,canon(a),hashlib.sha256).hexdigest()}

def project_approved(payload,a,receipt):
    # Read-only view over approved same authority draft; preserve original
    # editable payload as historical immutable snapshot (not a second draft).
    nodes=[]
    for n in payload['nodes']:
        row={**n,'channel':n.get('channel'),'role_signature':n.get('role_signature',[])}
        if row['channel'] is not None:
            row['endpoint']=next(c['endpoint'] for c in payload['channels'] if c['id']==row['channel'])
        else:row['endpoint']=None
        nodes.append(row)
    return {'schema':'bind.approved-flow-v1','id':payload['id'],'revision':a['new_revision'],'root_def_id':payload['root_def_id'],
            'interface':payload['interface'],'channels':payload['channels'],'nodes':nodes,'edges':payload['edges'],'cases':payload['cases'],
            'authority':{'kind':'explicit local host approval','actor':a['actor'],'scope':a['scope'],'note':a['note'],
                'receipt_sha256':sha(receipt),'draft_pin':a['draft_pin'],'policy_sha256':a['draft_pin']['draft_sha256'],
                'constraint_id':'goal:'+payload['id'],'current_implementation_not_approved':True},
            'scope':'independently authored target intent; approval is not proof its implementation satisfies it'}

def text_view(doc):
    by={n['id']:n for n in doc['nodes']};channels={c['id']:c for c in doc['channels']}
    lines=[f"目标 {doc['id']} / {doc.get('revision','draft')}",f"观察定义: {doc['root_def_id']}"]
    if 'authority' in doc:lines.append("批准范围: "+doc['authority']['scope'])
    if doc['interface'] is not None:lines.append("独立接口要求: "+canon(doc['interface']).decode())
    lines.append('角色：')
    for n in doc['nodes']:
        label=f"  {n['id']} [{n['kind']}] {n['role']}"
        if n.get('channel'):
            c=channels[n['channel']];label+=f"  观察={canon(c['endpoint']).decode()} 路径={canon(c['path']).decode()}"
            label+=f"  角色选择={canon(c['role_paths']).decode()} 值={canon(n['role_signature']).decode()}"
        if n.get('obligation'):
            o=n['obligation'];label+=f"  普通规则={o['constraint_id']}@{o['revision']} → {o['predicate_def_id']}"
        lines.append(label)
    lines.append('目标关系：')
    for e in doc['edges']:lines.append(f"  {e['id']}: {by[e['from']]['role']} --{e['kind']}--> {by[e['to']]['role']}")
    lines.append(f"独立具体用例：{len(doc['cases'])}。独立目标不是实际程序流程；未观察到或未绑定的关系仍未知。")
    return '\n'.join(lines)+'\n'
def dot_view(doc):
    q=lambda x:json.dumps(x,ensure_ascii=False);channels={c['id']:c for c in doc['channels']}
    lines=['digraph target {','  rankdir=LR; graph [label="Independent goal, not executed program", labelloc=t];','  node [shape=box, style=rounded];']
    for n in doc['nodes']:
        label=n['kind']+'\n'+n['role']
        if n.get('channel'):
            c=channels[n['channel']];ep=c['endpoint']
            label+='\n'+(ep['def_id']+'.'+ep.get('port_id',ep.get('exit','?')) if ep else '外部观察待绑定')
            if n.get('role_signature'):label+='\n'+canon(n['role_signature']).decode()
        if n.get('obligation'):label+='\n'+n['obligation']['predicate_def_id']+' @'+str(n['obligation']['revision'])
        shape='diamond' if n['kind']=='obligation' else 'box'
        lines.append('  '+q(n['id'])+' [shape='+shape+',label='+q(label)+'];')
    for e in doc['edges']:lines.append('  '+q(e['from'])+' -> '+q(e['to'])+' [label='+q(e['kind'])+'];')
    return '\n'.join(lines+['}'])+'\n'
