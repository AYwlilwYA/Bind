#!/usr/bin/env python3
"""Explicit local authenticated, read-only derived reference index.

Build obtains an exact source/accepted workspace snapshot through original CLI
authority. Query ONLY a supplied exact ProgramPin, not current head or approval.
No source file read, source mutation, runtime, policy/Goal proof, or implicit
fallback. Cache is disposable, private and independently versioned.
"""
from __future__ import annotations
import argparse,hashlib,hmac,importlib.machinery,importlib.util,json,os,sqlite3,stat,sys,tempfile
from pathlib import Path
from collections import deque
HERE=Path(__file__).resolve().parent
# Warm index queries do not import the heavy authority CLI at all.
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'bind-object-model-unify'))
sys.path.insert(0,str(ROOT/'bind-object-model-v30-next'))
import query_object_view as view
import change_view
from query_object_view import Error,need,canon,sha,locate,at

def load_cli():
    loader=importlib.machinery.SourceFileLoader('bind_index_cli',str(HERE/'bind'))
    spec=importlib.util.spec_from_loader(loader.name,loader)
    cli=importlib.util.module_from_spec(spec);loader.exec_module(cli)
    return cli

def parse_small(text):
    def unique(pairs):
        d={}
        for k,v in pairs:
            need(k not in d,'E_INPUT','duplicate JSON key')
            d[k]=v
        return d
    def bad(v):raise Error('E_INPUT','invalid JSON constant')
    need(len(text)<=65536,'E_RESOURCE','query/pin JSON exceeds 64 KiB')
    return json.loads(text,object_pairs_hook=unique,parse_constant=bad)

def read_small(path):
    fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK)
    with os.fdopen(fd,'rb')as f:
        st=os.fstat(f.fileno());need(stat.S_ISREG(st.st_mode)and st.st_size<=65536,'E_RESOURCE','bounded regular pin/request JSON required')
        return parse_small(f.read(65537))

SCHEMA='bind-authenticated-local-read-index-v3'
INLINE_BYTES=4096
NODE_SHARD=128
MAX_RECORDS=200000
DEF_RECORDS={'card','out','in','nodes','definition','definition-meta','node-list','bundle-owner'}
RECORD_KINDS=DEF_RECORDS|{'registry-shard','node-meta','node-value','fragment'}
MAX_CHAIN=8
MAX_SOURCE=32*1024*1024
MAX_DEFS=4096
MAX_EDGES=100000
MAX_RECORD=32*1024*1024
MAX_INDEX=256*1024*1024
PIN_KEYS={'store_id','revision','snapshot_sha256','source_sha256','source_schema'}

def rawsha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def hexhash(x):return isinstance(x,str) and len(x)==64 and all(c in '0123456789abcdef'for c in x)
def pincheck(pin):
    need(isinstance(pin,dict) and set(pin)==PIN_KEYS and hexhash(pin['source_sha256']),'E_PIN','exact ProgramPin required')
    if pin['store_id'] is None:
        need(pin['snapshot_sha256'] is None and pin['revision']=='sha256:'+pin['source_sha256'],'E_PIN','invalid file ProgramPin')
    else:need(isinstance(pin['store_id'],str)and bool(pin['store_id'])and type(pin['revision'])is int and pin['revision']>0 and hexhash(pin['snapshot_sha256']),'E_PIN','invalid accepted workspace ProgramPin')
    return pin

def engines():
    return {'projection_sha256':rawsha(view.__file__),'reference_sha256':rawsha(change_view.__file__),'index_sha256':rawsha(__file__),'cli_sha256':rawsha(HERE/'bind'),'flat_node_profile_sha256':rawsha(HERE/'node_edit_profile.py'),'bundle_node_profile_sha256':rawsha(HERE/'bundle_node_profile.py'),'bundle_node_algorithms_sha256':rawsha(HERE/'bundle_node_algorithms.py'),'bundle_signature_profile_sha256':rawsha(HERE/'bundle_node_signature_profile.py'),'node_signature_sha256':rawsha(HERE/'node_signature.py')}

def cache_root(path,create):
    path=Path(path).absolute()
    if create:
        try:path.mkdir(mode=0o700)
        except FileExistsError:pass
    info=path.lstat()
    need(stat.S_ISDIR(info.st_mode) and info.st_uid==os.getuid() and not(info.st_mode&0o077),'E_CACHE','cache root must be a private current-user directory (0700); no symlink')
    return path

def private_file(path):
    s=path.lstat()
    need(stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and not(s.st_mode&0o077),'E_CACHE','cache files must be private regular current-user files (0600); no symlink')
    return s

def keyfile(root,create):
    path=root/'.index-key'
    if create and not os.path.lexists(path):
        fd,tmp=tempfile.mkstemp(prefix='.key-build-',dir=root)
        try:
            with os.fdopen(fd,'wb') as f:f.write(os.urandom(32));f.flush();os.fsync(f.fileno())
            try:os.link(tmp,path)
            except FileExistsError:pass
        finally:os.unlink(tmp)
    private_file(path)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb')as f:k=f.read(33)
    need(len(k)==32,'E_CACHE','invalid local index key')
    return k

def token(pin,e):return sha([SCHEMA,pin,e])
def signature(key,t,kind,id,payload):
    # Domain-separated role + selector + exact pin/engine identity.
    return hmac.new(key,canon([SCHEMA,t,kind,id])+b'\0'+payload,hashlib.sha256).hexdigest()

def connect_ro(path):
    s=private_file(path);need(s.st_size<=MAX_INDEX,'E_RESOURCE','derived cache file exceeds index limit')
    return sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True)

def verified(c,key,t,kind,id,metrics):
    row=c.execute('SELECT payload,mac FROM records WHERE kind=? AND id=?',(kind,id)).fetchone()
    need(row is not None,'E_CACHE','signed cache record absent, incomplete or corrupted; rebuild or use authority')
    payload,mac=row
    need(isinstance(payload,bytes)and len(payload)<=MAX_RECORD and hexhash(mac),'E_CACHE','invalid cache record encoding')
    need(hmac.compare_digest(mac,signature(key,t,kind,id,payload)),'E_CACHE','derived cache authentication failed')
    value=json.loads(payload);need(canon(value)==payload,'E_CACHE','noncanonical derived cache payload')
    metrics['authenticated_records']+=1;metrics['authenticated_payload_bytes']+=len(payload)
    return value

def envelope(c,key,t,pin,e,metrics):
    m=verified(c,key,t,'manifest','root',metrics)
    need(m.get('schema')==SCHEMA and m.get('program')==pin and m.get('engines')==e,'E_STALE','cache ProgramPin or engine identity differs')
    need(isinstance(m.get('definitions'),list) and len(m['definitions'])<=MAX_DEFS and len(m['definitions'])==len(set(m['definitions'])) and all(isinstance(q,str)for q in m['definitions']),'E_CACHE','invalid signed definition directory')
    return m

def node_serial(id):
    if not isinstance(id,str) or len(id)<2 or id[0]not in 'NB' or not id[1:].isascii() or not id[1:].isdigit() or len(id)>8:return None
    n=int(id[1:]);return n if n>0 and str(n)==id[1:] else None

def fragment_key(row):return row['owner']+'\x1f'+sha([row['locator'],row['node_fingerprint']])

def call_facts(obj,origin,origins):
    op=obj.get('op')if isinstance(obj,dict) else None
    if op not in ('call','closure','invoke','spawn'):return None
    target=None if op=='invoke' else view.target_q(origin,obj.get('target'))
    edge='captures'if op=='closure'else'args'
    return {'relation':op,'target_definition_id':target,'target_status':'dynamic_unknown'if target is None else'present_source'if target in origins else'unresolved_source','ordered_port_ids':[x['port']for x in obj[edge]],'order_scope':'explicit_source_evaluation_order_not_runtime_execution'}

class IndexReader:
    """Authenticate top manifest and exact parent chain before any lookup.

    Override directory is itself signed. The absence of a declared override
    is a corrupt cache, never a reason to silently consult its predecessor.
    """
    def __init__(self,root,key,pin,metrics,depth=0):
        need(depth<=MAX_CHAIN,'E_CACHE','derived cache chain limit exceeded')
        self.root=root;self.key=key;self.pin=pin;self.e=engines();self.t=token(pin,self.e)
        self.path=root/(self.t+'.sqlite');self.metrics=metrics;self.base=None;self.c=None;self.memo={}
        need(os.path.lexists(self.path),'E_CACHE_MISS'if depth==0 else'E_CACHE','missing exact index or authenticated base; rebuild from authority')
        self.c=connect_ro(self.path);metrics['cache_files_opened']+=1
        try:
            self.m=envelope(self.c,key,self.t,pin,self.e,metrics)
            self.ids=set(self.m['definitions']);self.overlay=self.m.get('overlay');self.overrides=set()
            if self.overlay is None:
                self.depth=0
            else:
                o=self.overlay
                need(isinstance(o,dict)and set(o)=={'base_pin','base_manifest_sha256','overrides','depth'},'E_CACHE','invalid signed overlay descriptor')
                old=pincheck(o['base_pin'])
                need(old['store_id'] is not None and old['store_id']==pin['store_id'] and old['revision']+1==pin['revision'] and hexhash(o['base_manifest_sha256']),'E_CACHE','overlay parent pin mismatch')
                a=o['overrides']
                need(isinstance(a,list)and len(a)<=MAX_RECORDS and all(isinstance(x,list)and len(x)==2 and x[0]in RECORD_KINDS and isinstance(x[1],str) for x in a),'E_CACHE','invalid signed overlay directory')
                self.overrides={tuple(x)for x in a};need(len(self.overrides)==len(a),'E_CACHE','duplicate signed overlay record')
                self.base=IndexReader(root,key,old,metrics,depth+1)
                need(sha(self.base.m)==o['base_manifest_sha256'] and o['depth']==self.base.depth+1,'E_CACHE','authenticated base manifest or depth differs')
                self.depth=o['depth'];need(self.depth<=MAX_CHAIN,'E_CACHE','derived cache chain too deep')
            metrics['chain_depth']=max(metrics.get('chain_depth',0),self.depth)
        except Exception:self.close();raise

    def node_state(self,id):
        serial=node_serial(id);r=self.m.get('node_registry')
        if serial is None or r is None or serial>=r['next_id']:return None
        shard=str(serial//NODE_SHARD)
        need(shard in r['shards'],'E_CACHE','allocated node shard absent')
        values=self.get('registry-shard',shard)
        state=values.get(id)
        need(state in (None,'live','retired'),'E_CACHE','invalid authenticated node status')
        return state

    def has(self,kind,id):
        r=self.m.get('node_registry')
        if kind in DEF_RECORDS:
            if id not in self.ids:return False
            if kind in ('nodes','node-list'):return r is not None
            if kind=='bundle-owner':return r is not None and r['profile'].startswith('bundle-node')
            return True
        if kind=='registry-shard':return r is not None and id in r['shards']
        if kind=='node-meta':return self.node_state(id)=='live'
        if kind=='node-value':return self.node_state(id)=='live' and self.get('node-meta',id)['inline']
        if kind=='fragment':
            owner,sep,digest=id.rpartition('\x1f')
            return bool(sep and hexhash(digest)and owner in self.ids and any(fragment_key(x)==id for x in self.get('out',owner)))
        return False

    def get(self,kind,id):
        k=(kind,id)
        if k in self.memo:return self.memo[k]
        need(self.has(kind,id),'E_CACHE','record absent from authenticated directory')
        if not self.overlay or k in self.overrides:
            value=verified(self.c,self.key,self.t,kind,id,self.metrics)
            self.metrics['direct_record_reads']+=1
        else:
            need(self.base.has(kind,id),'E_CACHE','new record has no declared overlay override')
            self.metrics['inherited_record_reads']+=1
            value=self.base.get(kind,id)
        self.memo[k]=value;return value

    def close(self):
        if self.base:self.base.close();self.base=None
        if self.c:self.c.close();self.c=None

def open_index(root,key,pin):
    metrics={'authenticated_records':0,'authenticated_payload_bytes':0,'source_bytes_read':0,'semantic_full_scans':0,
             'cache_files_opened':0,'chain_depth':0,'direct_record_reads':0,'inherited_record_reads':0}
    return IndexReader(root,key,pin,metrics),metrics


def select_source(a):
    cli=load_cli()
    if a.source:
        need(not a.historical,'E_SCOPE','file snapshot uses content pin, no workspace history')
        s=cli.read_json(a.source);pin=cli.file_pin(s)
        if a.pin:cli.pin_validate(cli.read_json(a.pin),pin)
        return s,pin,'exact_file_content_hash',None,None
    need(a.pin is not None,'E_PIN','workspace index build requires explicit ProgramPin')
    pin=pincheck(cli.read_json(a.pin))
    ws=cli.Workspace(cli.exact_config(a.workspace))
    try:
        # Do not infer a new profile for a known composed source: its actual
        # special walker and constraint context remain on existing CLI.
        need(ws.c.get('source_profile')!='composed-v1','E_SCOPE','composed delegated profile not yet admitted to persistent ordinary index')
        snap=change_view.checked_snapshot(ws,pin,pin,current=True,historical=a.historical);s=change_view.prop(snap)
        info=None
        if ws.kind=='flat' and ws.c.get('edit_profile')=='node-edit-v1':
            from node_edit_profile import verify as verify_registry
            registry=snap['relation_report']['identity_registry'];verify_registry(s,registry)
            info={'registry':registry,'profile':'node-edit-v1','owners':{}}
        elif ws.kind=='relationship' and ws.c.get('edit_profile')in ('bundle-node-edit-v1','bundle-node-signature-v1'):
            import bundle_node_profile as bp
            import bundle_node_algorithms as na
            rep=snap['relation_report'];registry=rep['node_registry'];na.verify(bp.flat_view(s,bp.require_scope(s)),registry)
            owners={}
            for fid,o in rep['structure']['owners'].items():
                k=bp.coordinate(o);owners[fid]={**o,'package_sha256':snap['package_locks'][k],'editable':k in rep['editable_packages']}
            info={'registry':registry,'profile':ws.c['edit_profile'],'owners':owners}
        return s,pin,'exact_accepted_snapshot_original_authority_read',snap.get('parent'),info
    finally:ws.close()

def reuse_definition_rows(source,origins,cards,base):
    """Pure derived recomputation. The caller alone verifies accepted lineage.
 
    A byte-identical owner and unchanged origin route preserve exact reference
    locators and target IDs. Domain changes can alter target presence, not the
    source locator itself. Any unsupported changed walk makes coverage unknown.
    """
    changed=[];retained=[];kept=0
    for q in sorted(origins):
        if q in base.ids and base.get('card',q)==cards[q]:
            for x in base.get('out',q):
                z=dict(x);z['target_status']='dynamic_unknown'if z['target']is None else 'present_source'if z['target']in origins else 'unresolved_source'
                retained.append(z)
            kept+=1
        else:changed.append(q)
    try:
        fresh,d=view._ref_rows(source,origins,changed);rows=retained+fresh
        coverage={'status':'complete_explicit_source_scan_only','unresolved_dynamic_invokes':sum(x['target_status']=='dynamic_unknown'for x in rows),'unresolved_static_targets':sum(x['target_status']=='unresolved_source'for x in rows),'can_rule_out_indirect_callers':False}
    except Error as exc:
        rows=None;coverage={'status':'unknown_unsupported_source_relation','code':exc.code,'reason':str(exc)[:512],'can_rule_out_indirect_callers':False}
    return rows,coverage,changed,kept

def build(a):
    need(not a.base_pin or a.workspace is not None,'E_SCOPE','incremental base requires accepted workspace lineage')
    root=cache_root(a.cache_dir,True);key=keyfile(root,True)
    source,pin,admission,parent,reginfo=select_source(a);pincheck(pin)
    registry=reginfo['registry']if reginfo is not None else None
    raw=canon(source);need(len(raw)<=MAX_SOURCE,'E_RESOURCE','source too large for index build')
    e=engines();t=token(pin,e);path=root/(t+'.sqlite')
    old=None
    if a.base_pin:
        old=pincheck(read_small(a.base_pin))
        need(old['store_id']==pin['store_id'] and old['revision']+1==pin['revision'] and old['snapshot_sha256']==parent,'E_PIN','base must be the exact adjacent accepted parent pin')
    if os.path.lexists(path):
        reader,metrics=open_index(root,key,pin);m=reader.m;reader.close()
        return {'ok':True,'status':'already_built_exact_snapshot','program':pin,'manifest':m,'semantic_full_scans':0,'source_canonical_bytes_verified':len(raw),'index_bytes':path.stat().st_size,'records_written':0,'logical_payload_bytes_written':0}
    origins=locate(source);need(0<len(origins)<=MAX_DEFS,'E_RESOURCE','definition limit exceeded')
    cards={q:view._object(q,origins[q],at(source,origins[q]['path']))for q in sorted(origins)}
    stats={'mode':'full_verified_source_walk','semantic_full_scans':1,'semantic_definitions_walked':len(origins),'retained_definitions':0,'base_authenticated_payload_bytes':0}
    rows=None;coverage=None;base=None;metrics=None
    try:
        if old is not None:
            base,metrics=open_index(root,key,old);om=base.m
            need(om['admission']=='exact_accepted_snapshot_original_authority_read','E_PIN','base index is not an accepted workspace snapshot')
            if old['source_schema']==pin['source_schema'] and om['explicit_relation_count'] is not None:
                rows,coverage,changed,kept=reuse_definition_rows(source,origins,cards,base)
                stats={'mode':'adjacent_parent_reuse_exact_definition_cards','semantic_full_scans':0,'semantic_definitions_walked':len(changed),'retained_definitions':kept,'base_authenticated_payload_bytes':metrics['authenticated_payload_bytes']}
            else:stats['mode']='full_fallback_schema_or_old_coverage_changed'
        if coverage is None:rows,coverage=change_view.refs(source,origins)
        need(rows is None or len(rows)<=MAX_EDGES,'E_RESOURCE','explicit reference limit exceeded')
        inbound={q:[]for q in origins};outbound={q:[]for q in origins}
        for row in rows or ():
            outbound[row['owner']].append(row)
            if row['target_status']=='present_source':inbound[row['target']].append(row)
        nodes={q:[]for q in origins};node_lists={q:[]for q in origins};shards={};node_records=[];registry_meta=None
        if registry is not None:
            inv={(v['definition_id'],tuple(v['path'])):id for id,v in registry['live'].items()}
            for id in registry['retired']:
                shards.setdefault(str(node_serial(id)//NODE_SHARD),{})[id]='retired'
            for id,v in sorted(registry['live'].items(),key=lambda kv:node_serial(kv[0])):
                q=v['definition_id'];need(q in origins,'E_PIN','accepted registry owner absent')
                route=origins[q]['path']+v['path'];obj=at(source,route);size=len(canon(obj));nsha=sha(obj)
                shards.setdefault(str(node_serial(id)//NODE_SHARD),{})[id]='live';node_lists[q].append(id)
                if v['kind'] in ('expr','stmt'):nodes[q].append({'node_id':id,'locator':route})
                meta={'node_id':id,**v,'node_sha':nsha}
                if v['kind']=='stmt':
                    pp=tuple(v['path'][:-1]);ix=v['path'][-1]
                    meta.update(block_id=inv[q,pp],previous_node_id=inv.get((q,pp+(ix-1,))),next_node_id=inv.get((q,pp+(ix+1,))))
                facts=call_facts(obj,origins[q],origins)
                if reginfo['profile'].startswith('bundle-node'):
                    meta['owner']=reginfo['owners'][q]
                    if v['kind']=='expr' and facts and facts['relation']=='call':meta['call']={k:facts[k] for k in ('target_definition_id','ordered_port_ids')}
                inline=size<=INLINE_BYTES
                node_records.append(('node-meta',id,{'node':meta,'value_bytes':size,'inline':inline,'call_facts':facts}))
                if inline:node_records.append(('node-value',id,obj))
            registry_meta={'profile':reginfo['profile'],'next_id':registry['next_id'],'shards':sorted(shards,key=int),'registry_sha256':sha(registry)}
        m={'schema':SCHEMA,'program':pin,'engines':e,'admission':admission,'definitions':sorted(origins),'definition_count':len(origins),
           'source_canonical_bytes':len(raw),'stable_node_registry_sha256':sha(registry)if registry is not None else None,'node_registry':registry_meta,'explicit_relation_count':None if rows is None else len(rows),'coverage':coverage,
           'scope':'exact_pinned_read_only_fragments_and_explicit_references_not_current_head_not_runtime_or_business_proof','overlay':None}
        can_overlay=base is not None and base.depth<MAX_CHAIN
        records=[]
        for q in sorted(origins):
            obj=at(source,origins[q]['path'])
            records.extend([('card',q,cards[q]),('out',q,sorted(outbound[q],key=canon)),('in',q,sorted(inbound[q],key=canon)),('definition-meta',q,{'sha256':sha(obj),'bytes':len(canon(obj))}),('definition',q,obj)])
            if registry is not None:
                records.extend([('nodes',q,sorted(nodes[q],key=canon)),('node-list',q,node_lists[q])])
                if reginfo['profile'].startswith('bundle-node'):records.append(('bundle-owner',q,reginfo['owners'][q]))
        for row in rows or ():
            obj=at(source,row['locator']);size=len(canon(obj));need(sha(obj)==row['node_fingerprint'],'E_PIN','exact reference fragment changed')
            kind='stmt'if row['relation']=='spawn' else 'closure_type'if row['relation']=='closure_type'else'expr'
            value={'node_sha':row['node_fingerprint'],'value_bytes':size,'kind':kind,'inline':size<=INLINE_BYTES,'call_facts':call_facts(obj,origins[row['owner']],origins)}
            if size<=INLINE_BYTES:value['value']=obj
            records.append(('fragment',fragment_key(row),value))
        records.extend(('registry-shard',key,value)for key,value in shards.items());records.extend(node_records)
        need(len(records)<=MAX_RECORDS and len({(k,q)for k,q,_ in records})==len(records),'E_RESOURCE','derived record count limit or duplicate key')
        writes=[]
        if can_overlay:
            for k,q,value in records:
                if not base.has(k,q) or base.get(k,q)!=value:writes.append((k,q,value))
            m['overlay']={'base_pin':old,'base_manifest_sha256':sha(base.m),'overrides':[[k,q]for k,q,_ in writes],'depth':base.depth+1}
        else:writes=records
        if metrics is not None:stats['base_authenticated_payload_bytes']=metrics['authenticated_payload_bytes']
        stats.update(storage_mode='authenticated_sparse_overlay'if can_overlay else 'full_checkpoint',logical_record_count=len(records),changed_records_written=len(writes),inherited_records=len(records)-len(writes),chain_depth=m['overlay']['depth']if can_overlay else 0)
        # Actual bytes written to fresh SQLite image, not physical filesystem
        # write amplification; all pre-existing cache files are untouched.
        fd,tmp=tempfile.mkstemp(prefix='.index-build-',suffix='.sqlite',dir=root);os.close(fd)
        logical=0
        try:
            c=sqlite3.connect(tmp)
            try:
                c.execute('PRAGMA journal_mode=DELETE');c.execute('PRAGMA synchronous=FULL')
                c.execute('CREATE TABLE records(kind TEXT NOT NULL,id TEXT NOT NULL,payload BLOB NOT NULL,mac TEXT NOT NULL,PRIMARY KEY(kind,id)) WITHOUT ROWID')
                def put(kind,id,value):
                    nonlocal logical
                    b=canon(value);need(len(b)<=MAX_RECORD,'E_RESOURCE','posting size limit')
                    c.execute('INSERT INTO records VALUES(?,?,?,?)',(kind,id,b,signature(key,t,kind,id,b)));logical+=len(b)
                put('manifest','root',m)
                for k,q,v in writes:put(k,q,v)
                c.commit()
            finally:c.close()
            need(Path(tmp).stat().st_size<=MAX_INDEX,'E_RESOURCE','derived cache index size limit')
            with open(tmp,'rb')as f:os.fsync(f.fileno())
            need(engines()==e,'E_STALE','index component changed during build; restart')
            candidate_bytes=Path(tmp).stat().st_size
            try:os.link(tmp,path);status='built_exact_snapshot'
            except FileExistsError:
                winner,_=open_index(root,key,pin);m=winner.m;winner.close();status='concurrent_existing_exact_snapshot'
            dirfd=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
            try:os.fsync(dirfd)
            finally:os.close(dirfd)
        finally:os.unlink(tmp)
        return {'ok':True,'status':status,'program':pin,'manifest':m,**stats,'source_canonical_bytes_verified':len(raw),'index_bytes':path.stat().st_size,'candidate_index_bytes_written':candidate_bytes,'records_written':1+len(writes),'logical_payload_bytes_written':logical}
    finally:
        if base:base.close()

def local_read(root,key,pin,r):
    rel=r.get('relation')
    allowed={'relation','select','node_id','definition_id','anchor','expand','max_bytes','limit','offset','expected_index_context_sha256','include_target_signature'}
    need(set(r)<=allowed and rel in ('signature','definition','node','node-list','anchor','call'),'E_QUERY','unsupported precise local read')
    cap=r.get('max_bytes',8192);expand=r.get('expand',True);incsig=r.get('include_target_signature',rel=='call')
    need(type(cap)is int and 2048<=cap<=65536 and type(expand)is bool and type(incsig)is bool,'E_QUERY','invalid precise local read budget/flags')
    schemas={'signature':{'relation','select','max_bytes'},'definition':{'relation','select','max_bytes','expand'},
             'node':{'relation','node_id','max_bytes','expand','include_target_signature'},
             'node-list':{'relation','definition_id','max_bytes','limit','offset','expected_index_context_sha256'},
             'anchor':{'relation','select','anchor','max_bytes','expand','include_target_signature'},
             'call':{'relation','node_id','select','anchor','max_bytes','expand','include_target_signature'}}
    need(set(r)<=schemas[rel],'E_QUERY','unrelated precise read fields')
    reader,metrics=open_index(root,key,pin);m=reader.m
    try:
        res={'ok':True,'program':pin,'query':{'relation':rel,'scope':m['scope'],'freshness':'exact_explicit_cached_pin_only_current_head_not_checked','policy_goal_and_checked_constraints':'not_supplied_use_authority','manifest_sha256':sha(m),'identity_registry_sha256':m['stable_node_registry_sha256'],'metrics':metrics,'max_bytes':cap}}
        q=res['query']
        def fits():return len(canon(res))+1<=cap
        def guard():need(fits(),'E_BUDGET','precise metadata exceeds requested bytes; raise budget')
        def omitted(size,digest):return {'omitted':True,'bytes':size,'sha256':digest,'reason':'exact_value_exceeds_requested_byte_budget'}
        def attach(container,k,size,digest,fetch):
            # Size is signed metadata, so an over-budget object need not be read.
            container[k]=None
            projected=len(canon(res))+1+size-len(canon(None))
            del container[k]
            if projected<=cap:
                value=fetch();need(sha(value)==digest and len(canon(value))==size,'E_CACHE','authenticated exact value fingerprint/size differs')
                container[k]=value
                if fits():return
                del container[k]
            container[k+'_omitted']=omitted(size,digest);guard()
        def owner_id(k='select'):
            id=r.get(k);need(isinstance(id,str)and id in reader.ids,'E_NOT_FOUND','exact cached DefID absent')
            return id
        def body(id):
            value=reader.get('definition',id);meta=reader.get('definition-meta',id)
            need(sha(value)==meta['sha256'] and len(canon(value))==meta['bytes'],'E_CACHE','definition identity differs')
            return value
        def target(facts):
            if facts is None:return
            q['call_facts']=facts
            if incsig and facts['target_status']=='present_source':
                card=reader.get('card',facts['target_definition_id']);q['target_signature']=card
                if not fits():del q['target_signature'];q['target_signature_omitted']=omitted(len(canon(card)),sha(card))
            guard()
        if rel in ('signature','definition'):
            id=owner_id();q['selection']=id
            if rel=='signature':
                card=reader.get('card',id);q['signature']=card
                if not fits():del q['signature'];q['signature_omitted']=omitted(len(canon(card)),sha(card))
            else:
                meta=reader.get('definition-meta',id);row={'id':id,'fingerprint':meta['sha256'],'bytes':meta['bytes']};q['definition']=row
                if expand:attach(row,'source_object',meta['bytes'],meta['sha256'],lambda:body(id))
                else:row['source_object_omitted']={'omitted':True,'bytes':meta['bytes'],'sha256':meta['sha256'],'reason':'metadata_only_requested'}
            guard();return res
        if rel=='node-list':
            need(m.get('node_registry')is not None,'E_SCOPE','no accepted stable-node registry in this exact cached snapshot')
            id=owner_id('definition_id');ids=reader.get('node-list',id);off=r.get('offset',0);limit=r.get('limit',40)
            need(type(off)is int and 0<=off<=len(ids) and type(limit)is int and 1<=limit<=200,'E_QUERY','invalid node list pagination')
            ctx=sha([SCHEMA,reader.t,'node-list',id,ids,m['stable_node_registry_sha256']]);need(off==0 or r.get('expected_index_context_sha256')==ctx,'E_STALE','exact node-list continuation identity required')
            need(r.get('expected_index_context_sha256',ctx)==ctx,'E_STALE','node list identity changed')
            q.update(selection=id,total=len(ids),offset=off,next_offset=None,index_context_sha256=ctx,rows=[])
            for i,nodeid in enumerate(ids[off:off+limit],off):
                item=reader.get('node-meta',nodeid)['node'];row={k:item[k]for k in ('node_id','definition_id','path','kind','node_sha')}
                q['rows'].append(row);q['next_offset']=i+1 if i+1<len(ids)else None
                if fits():continue
                q['rows'].pop()
                if q['rows']:q['next_offset']=i;break
                q['rows'].append({'kind':'oversized_node_metadata','node_id':nodeid,'sha256':sha(row),'bytes':len(canon(row))});break
            guard();return res
        if rel=='node' or (rel=='call' and 'node_id'in r):
            need(not ('select'in r or 'anchor'in r),'E_QUERY','choose one stable NodeID or source anchor')
            need(m.get('node_registry')is not None,'E_SCOPE','no accepted stable-node registry in this exact cached snapshot')
            id=r.get('node_id');state=reader.node_state(id);need(state!='retired','E_ID_RETIRED','stable identity retired in exact cached snapshot');need(state=='live','E_REFERENCE','unknown stable identity in exact cached snapshot')
            meta=reader.get('node-meta',id);row=dict(meta['node']);res['node']=row;q['editor_profile']=m['node_registry']['profile']
            facts=meta['call_facts'];need(rel!='call' or facts is not None,'E_QUERY','exact call-like semantic NodeID required')
            target(facts)
            if expand:
                def fetch():
                    if meta['inline']:return reader.get('node-value',id)
                    return at(body(row['definition_id']),row['path'])
                attach(row,'value',meta['value_bytes'],row['node_sha'],fetch)
            else:row['value_omitted']={'omitted':True,'bytes':meta['value_bytes'],'sha256':row['node_sha'],'reason':'metadata_only_requested'}
            guard();return res
        # Exact source anchor. Explicit references have authenticated small
        # fragment records. Other semantic anchors require only this owner
        # definition, never whole source or arbitrary JSON literal traversal.
        id=owner_id();a=r.get('anchor');card=reader.get('card',id);base=card['origin']['path']
        need(isinstance(a,dict)and set(a)=={'locator','node_fingerprint'}and hexhash(a['node_fingerprint'])and isinstance(a['locator'],list)and len(a['locator'])<=256 and all(type(k)in (str,int)for k in a['locator'])and a['locator'][:len(base)]==base,'E_QUERY','invalid exact anchor')
        loc=a['locator'];fp=a['node_fingerprint'];wanted=tuple(loc[len(base):]);refs=[z for z in reader.get('out',id)if z['locator']==loc]
        need(len(refs)<=1,'E_CACHE','ambiguous authenticated reference anchor')
        obj=None
        if refs:
            need(refs[0]['node_fingerprint']==fp,'E_STALE','reference anchor fingerprint differs')
            meta=reader.get('fragment',fragment_key(refs[0]));kind=meta['kind'];size=meta['value_bytes'];facts=meta['call_facts']
            need(meta['node_sha']==fp,'E_CACHE','fragment fingerprint differs')
            def fetch():return meta['value']if meta['inline']else at(body(id),wanted)
        else:
            definition=body(id);matches=[(k,n)for path,k,n in view.semantic_nodes(definition,strict=True)if path==wanted]
            need(len(matches)==1,'E_NOT_FOUND','anchor not an exact semantic node in selected definition')
            kind,obj=matches[0];need(sha(obj)==fp,'E_STALE','semantic anchor fingerprint differs');size=len(canon(obj));facts=call_facts(obj,card['origin'],reader.ids)
            def fetch():return obj
        need(rel!='call' or facts is not None,'E_QUERY','exact call-like semantic anchor required')
        row={'owner':id,'kind':kind,'locator':loc,'node_fingerprint':fp};q['anchor']=row
        target(facts)
        if expand:attach(row,'source_object',size,fp,fetch)
        else:row['source_object_omitted']={'omitted':True,'bytes':size,'sha256':fp,'reason':'metadata_only_requested'}
        guard();return res
    finally:reader.close()

def query(a):
    root=cache_root(a.cache_dir,False);key=keyfile(root,False);pin=pincheck(read_small(a.pin));r=read_small(a.request_file)if a.request_file else parse_small(a.request)
    if isinstance(r,dict)and r.get('relation') in ('signature','definition','node','node-list','anchor','call'):return local_read(root,key,pin,r)
    need(isinstance(r,dict)and set(r)<={'relation','select','limit','offset','max_bytes','expected_index_context_sha256'}and r.get('relation')in ('self','incoming','outgoing','context')and isinstance(r.get('select'),str),'E_QUERY','derived reference query needs one exact DefID and supported relation')
    cap=r.get('max_bytes',8192);limit=r.get('limit',40);off=r.get('offset',0)
    need(type(cap)is int and 4096<=cap<=65536 and type(limit)is int and 1<=limit<=200 and type(off)is int and off>=0,'E_QUERY','invalid byte/page bounds')
    need(off==0 or hexhash(r.get('expected_index_context_sha256')),'E_PIN','continuation requires exact derived context receipt')
    reader,metrics=open_index(root,key,pin);t=reader.t;m=reader.m
    try:
        ids=reader.ids;q=r['select'];need(q in ids,'E_NOT_FOUND','definition absent from authenticated definition directory of exact cached pin')
        def get(kind,id):return reader.get(kind,id)
        def posting(kind,id):
            rows=get(kind,id)
            need(isinstance(rows,list) and all(isinstance(x,dict)and (x.get('owner')==id if kind=='out'else x.get('target')==id and x.get('target_status')=='present_source')for x in rows),'E_CACHE','invalid authenticated posting')
            return rows
        def paths(forward):
            kind='out'if forward else'in';pred={q:None};work=deque([q])
            while work:
                here=work.popleft()
                for e in sorted(posting(kind,here),key=canon):
                    if e['target_status']!='present_source':continue
                    endpoint=e['target']if forward else e['owner'];need(endpoint in ids,'E_CACHE','authenticated edge target absent')
                    if endpoint not in pred:pred[endpoint]=(here,e);work.append(endpoint)
            out=[]
            for endpoint in sorted(set(pred)-{q}):
                edges=[];z=endpoint
                while pred[z]is not None:
                    z,e=pred[z];edges.append({k:e[k]for k in ('owner','target','locator','node_fingerprint','relation')})
                if forward:edges.reverse()
                out.append({'kind':'potential_forward_dependency'if forward else'potential_reverse_impact','definition_id':endpoint,'distance':len(edges),'witness':edges[:16],'omitted_edges':max(0,len(edges)-16),'scope':'explicit_source_path_not_execution'})
            return sorted(out,key=lambda x:(x['distance'],x['definition_id']))
        rows=[];rel=r['relation'];cov=m['coverage']
        # Unknown source traversal is never converted to authoritative empty postings.
        if rel in ('self','context'):
            rows.append({'kind':'definition','card':get('card',q),'read_authority':{'relation':'self','select':q,'expand':True,'expected_source_sha256':pin['source_sha256']}})
        if m['explicit_relation_count'] is not None and rel!='self':
            refs=(posting('in',q) if rel=='incoming'else posting('out',q)if rel=='outgoing'else posting('in',q)+posting('out',q))
            by={canon(x):x for x in refs}
            for e in sorted(by.values(),key=lambda e:(0 if e['target']==q else 1,e['owner'],canon(e['locator']))):
                extra={}
                if m.get('stable_node_registry_sha256') is not None:
                    matches=[n['node_id'] for n in get('nodes',e['owner'])if n['locator']==e['locator']]
                    need(len(matches)<=1,'E_CACHE','ambiguous authenticated node anchor')
                    if matches:extra={'stable_node_read':{'request':{'relation':'node','node_id':matches[0]},'requires_exact_program_pin':True,'node_sha256':e['node_fingerprint'],'registry_sha256':m['stable_node_registry_sha256']}}
                rows.append({'kind':'explicit_reference','reference':e,'read_authority':{'relation':'self','select':e['owner'],'expand':True,'anchor':{'locator':e['locator'],'node_fingerprint':e['node_fingerprint']},'expected_source_sha256':pin['source_sha256']},**extra})
            if rel=='context':rows+=paths(True)+paths(False)
        ctx=sha([SCHEMA,t,rel,q,rows,cov]);need(r.get('expected_index_context_sha256',ctx)==ctx,'E_STALE','derived context selection or identity differs')
        need(off<=len(rows),'E_QUERY','offset beyond rows')
        result={'ok':True,'program':pin,'query':{'relation':rel,'scope':m['scope'],'selection':q,'index_context_sha256':ctx,'manifest_sha256':sha(m),'engines':m['engines'],'coverage':cov,'definition_count':m['definition_count'],'explicit_relation_count':m['explicit_relation_count'],'freshness':'exact_explicit_cached_pin_only_current_head_not_checked','policy_goal_and_checked_constraints':'not_supplied_use_authority','metrics':metrics,'total':len(rows),'offset':off,'next_offset':None,'rows':[],'oversized_rows':0}}
        v=result['query']
        for i,item in enumerate(rows[off:off+limit],start=off):
            v['rows'].append(item);v['next_offset']=i+1 if i+1<len(rows)else None
            if len(canon(result))+1<=cap:continue
            v['rows'].pop()
            if v['rows']:v['next_offset']=i;break
            v['rows'].append({'kind':'oversized_row_digest','row_sha256':sha(item),'row_bytes':len(canon(item)),'original_kind':item['kind'],'offset':i});v['oversized_rows']+=1
            need(len(canon(result))+1<=cap,'E_BUDGET','minimum derived receipt exceeds byte cap')
            break
        need(len(canon(result))+1<=cap,'E_BUDGET','derived receipt exceeds byte cap')
        return result
    finally:reader.close()

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    b=sub.add_parser('build');g=b.add_mutually_exclusive_group(required=True);g.add_argument('--source',type=Path);g.add_argument('--workspace',type=Path);b.add_argument('--pin',type=Path);b.add_argument('--base-pin',type=Path,help='reuse exact adjacent accepted parent cache when source domain unchanged');b.add_argument('--historical',action='store_true')
    q=sub.add_parser('query');q.add_argument('--pin',type=Path,required=True);g=q.add_mutually_exclusive_group(required=True);g.add_argument('--request');g.add_argument('--request-file',type=Path)
    for x in (b,q):x.add_argument('--cache-dir',type=Path,required=True)
    a=p.parse_args();return build(a)if a.command=='build'else query(a)
if __name__=='__main__':
    try:
        value=main();sys.stdout.buffer.write(canon(value)+b'\n')
    except (Error,OSError,ValueError,KeyError,TypeError,sqlite3.Error,RuntimeError)as exc:
        sys.stdout.buffer.write(canon({'ok':False,'code':getattr(exc,'code','E_CACHE'),'error':str(exc)})+b'\n');raise SystemExit(1)
    except Exception as exc:
        if not hasattr(exc,'code'):raise
        sys.stdout.buffer.write(canon({'ok':False,'code':exc.code,'error':str(exc)})+b'\n');raise SystemExit(1)
