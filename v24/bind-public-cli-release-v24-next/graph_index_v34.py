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
import typed_index_adapter as typed_adapter
import role_index_adapter as role_adapter
import standard_context_adapter as standard_adapter
import owner_impact_index
import statement_history_index
import definition_lifecycle_index
import copy_provenance_index
import cross_copy_provenance_index as crossmeta
import static_signature_index as signaturemeta
import graph_move_history_index as movemeta
import compact_context_index as compactmeta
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
RECORD_KINDS=DEF_RECORDS|{'owner-neighbors','statement-block-card','statement-owner','definition-history-card','copy-audit','copy-target-origin','copy-source-history','copy-template-origin','copy-control-facts',*crossmeta.RELATIONS,*signaturemeta.RELATIONS,*movemeta.RELATIONS,'callable-interface-card','callable-interface-sites','closed-target-sites','callable-impact-family','port-history-card','lock-package-card','lock-revision-card','lock-port-history-card','atomic-constraint-card','atomic-guard-sites','standard-graph','registry-shard','node-meta','node-value','fragment','role-card','role-sites','field-card','field-sites'}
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
    result={'projection_sha256':rawsha(view.__file__),'reference_sha256':rawsha(change_view.__file__),'index_sha256':rawsha(__file__),'cli_sha256':rawsha(HERE/'bind'),'flat_node_profile_sha256':rawsha(HERE/'node_edit_profile.py'),'bundle_node_profile_sha256':rawsha(HERE/'bundle_node_profile.py'),'bundle_node_algorithms_sha256':rawsha(HERE/'bundle_node_algorithms.py'),'bundle_signature_profile_sha256':rawsha(HERE/'bundle_node_signature_profile.py'),'node_signature_sha256':rawsha(HERE/'node_signature.py')}
    result['typed_index_adapter_sha256']=rawsha(typed_adapter.__file__)
    for name in ('typed_bundle_node_profile','typed_bundle_port_profile','typed_bundle_record_profile','typed_bundle_record_lifecycle','typed_bundle_profile','typed_node_profile','typed_port_profile'):
        p=HERE/(name+'.py')
        if p.is_file():result[name+'_sha256']=rawsha(p)
    result['role_index_adapter_sha256']=rawsha(role_adapter.__file__)
    for name in ('nominal_role_profile','composed_role_profile'):
        p=HERE/(name+'.py')
        if p.is_file():result[name+'_sha256']=rawsha(p)
    for name in ('standard_context_adapter','context_graph_runtime','direct_port_project','unified_project_profile','standard_direct_large','standard_large_project','standard_bundle_nodes','standard_semantic_nodes','standard_pure_transport','standard_direct_virtual','standard_virtual_project','standard_virtual_execution','standard_locked_project','standard_locked_import','library_lock','standard_special_metadata','standard_direct_callable','callable_interface_source','standard_closed_callable','closed_callable_execution','standard_atomic_direct','standard_atomic_execution','standard_direct_result','callable_result_source','standard_closed_result','closed_result_execution','callable_signature_lifecycle','standard_callable_lifecycle','standard_callable_port_lifecycle','callable_port_lifecycle_v60','standard_direct_lifecycle_wire','callable_lifecycle_source','standard_closed_lifecycle_runtime','closed_lifecycle_execution','standard_lock_metadata','standard_upgrade_project','standard_lock_upgrade','owner_impact_index','statement_history_index','standard_statement_project','definition_lifecycle_index','standard_definition_project','standard_existing_definition_project','copy_provenance_index','standard_clipboard_project','standard_control_clipboard_project','standard_project_clipboard','cross_copy_provenance_index','standard_signature_lifecycle','static_signature_index','standard_graph_move','graph_move_history_index','standard_multi_edit','standard_multi_entry_exported','standard_multi_entry','multi_entry_history_index','compact_context_index'):
        p=HERE/(name+'.py')
        if p.is_file():result[name+'_sha256']=rawsha(p)
    return result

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
    if not isinstance(id,str) or len(id)<2 or id[0]not in 'NBCPX' or not id[1:].isascii() or not id[1:].isdigit() or len(id)>8:return None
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
        if kind in movemeta.RELATIONS:return id in self.m.get(movemeta.RECORDS[kind]+'_directory',())
        if kind in signaturemeta.RELATIONS:return id in self.m.get(signaturemeta.RECORDS[kind]+'_directory',())
        if kind in crossmeta.RELATIONS:return id in self.m.get(crossmeta.RECORDS[kind]+'_directory',())
        if kind=='copy-audit':return id in self.m.get('copy_audit_directory',())
        if kind=='copy-target-origin':return id in self.m.get('copy_target_directory',())
        if kind=='copy-source-history':return id in self.m.get('copy_source_directory',())
        if kind=='copy-control-facts':return id in self.m.get('copy_control_directory',())
        if kind=='copy-template-origin':return id in self.m.get('copy_template_origin_directory',())
        if kind=='definition-history-card':return id in self.m.get('definition_history_directory',())
        if kind=='statement-owner':return self.m.get('statement_history_projection')is not None and id in self.ids
        if kind=='statement-block-card':return id in self.m.get('statement_block_directory',())
        if kind=='owner-neighbors':return self.m.get('owner_impact_projection') is not None and id in self.ids
        if kind=='standard-graph':return self.m.get('standard_projection') is not None and id=='canonical'
        if kind in ('callable-interface-card','callable-interface-sites'):return any(id in self.m.get('callable_directory',{}).get(k,())for k in ('owner_ports','result_owner_ids'))
        if kind in standard_adapter.lockmeta.RECORDS.values():
            rel=next(r for r,k in standard_adapter.lockmeta.RECORDS.items()if k==kind);return id in self.m.get('lock_metadata_directory',{}).get(rel,())
        if kind=='port-history-card':return id in self.m.get('port_history_directory',())
        if kind=='callable-impact-family':return id in self.m.get('signature_impact_directory',{}).values()
        if kind=='closed-target-sites':return id in self.m.get('callable_directory',{}).get('closed_target_definitions',())
        if kind=='atomic-constraint-card':return id in self.m.get('atomic_directory',{}).get('constraint_ids',())
        if kind=='atomic-guard-sites':return id in self.m.get('atomic_directory',{}).get('guard_definition_ids',())
        role_dir=self.m.get('role_projection')
        if kind in ('role-card','role-sites'):return role_dir is not None and id in role_dir['role_ids']
        if kind in ('field-card','field-sites'):return role_dir is not None and id in role_dir['field_owner']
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
        need(not standard_adapter.file_source(s),'E_SCOPE','standard index needs the exact accepted workspace NodeID/Gate; no file identities guessed')
        profile=role_adapter.source_profile(s)
        if profile:cli.get_flat_project(profile)  # original exact profile import, no workspace or policy creation
        info=role_adapter.observe(s,profile)if profile else None
        return s,pin,'exact_file_content_hash',None,info
    need(a.pin is not None,'E_PIN','workspace index build requires explicit ProgramPin')
    pin=pincheck(cli.read_json(a.pin))
    ws=cli.Workspace(cli.exact_config(a.workspace))
    try:
        # Do not infer a new profile for a known composed source: its actual
        # special walker and constraint context remain on existing CLI.
        need(ws.c.get('source_profile')!='composed-v1','E_SCOPE','composed delegated profile not yet admitted to persistent ordinary index')
        snap=change_view.checked_snapshot(ws,pin,pin,current=True,historical=a.historical);s=change_view.prop(snap)
        info=None
        if ws.kind=='flat' and standard_adapter.is_standard(ws.c.get('edit_profile')):
            info=standard_adapter.observe(s,snap,ws.c['edit_profile'])
        elif standard_adapter.file_source(s):
            need(False,'E_SCOPE','exact direct static standard authority required; old transitional snapshot unchanged')
        elif ws.kind=='flat' and role_adapter.is_role(ws.c.get('edit_profile')):
            info=role_adapter.observe(s,ws.c['edit_profile'],snap)
        elif role_adapter.source_profile(s):
            need(False,'E_SCOPE','role source requires exact admitted original role authority profile; no implicit lifecycle or role migration')
        elif ws.kind=='flat' and ws.c.get('edit_profile')=='node-edit-v1':
            from node_edit_profile import verify as verify_registry
            registry=snap['relation_report']['identity_registry'];verify_registry(s,registry)
            info={'registry':registry,'profile':'node-edit-v1','owners':{}}
        elif ws.kind=='flat' and typed_adapter.is_typed(ws.c.get('edit_profile')):
            info=typed_adapter.accepted(s,snap,ws.c['edit_profile'])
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
        if q in base.ids and canon(base.get('card',q))==canon(cards[q]):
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
    typed_scope=reginfo is not None and typed_adapter.is_typed(reginfo['profile'])
    role_scope=reginfo is not None and reginfo.get('role_scope') is True
    standard_scope=reginfo is not None and reginfo.get('standard_scope') is True
    typed_facts={}
    raw=canon(source);need(len(raw)<=MAX_SOURCE,'E_RESOURCE','source too large for index build')
    e=engines();t=token(pin,e);path=root/(t+'.sqlite')
    old=None
    if a.base_pin:
        old=pincheck(read_small(a.base_pin))
        need(old['store_id']==pin['store_id'] and old['revision']+1==pin['revision'] and old['snapshot_sha256']==parent,'E_PIN','base must be the exact adjacent accepted parent pin')
    if os.path.lexists(path):
        reader,metrics=open_index(root,key,pin);m=reader.m;reader.close()
        return {'ok':True,'status':'already_built_exact_snapshot','program':pin,'manifest':m,'semantic_full_scans':0,'source_canonical_bytes_verified':len(raw),'index_bytes':path.stat().st_size,'records_written':0,'logical_payload_bytes_written':0}
    origins=reginfo['origins']if role_scope or standard_scope else locate(source);need(0<len(origins)<=MAX_DEFS,'E_RESOURCE','definition limit exceeded')
    cards=reginfo['cards']if role_scope or standard_scope else {q:view._object(q,origins[q],at(source,origins[q]['path']))for q in sorted(origins)}
    if typed_scope:typed_adapter.decorate_cards(cards,reginfo)
    stats={'mode':'full_verified_source_walk','semantic_full_scans':1,'semantic_definitions_walked':len(origins),'retained_definitions':0,'base_authenticated_payload_bytes':0}
    rows=None;coverage=None;base=None;metrics=None
    try:
        if old is not None:
            base,metrics=open_index(root,key,old);om=base.m
            need(om['admission']=='exact_accepted_snapshot_original_authority_read','E_PIN','base index is not an accepted workspace snapshot')
            if not typed_scope and not role_scope and not standard_scope and old['source_schema']==pin['source_schema'] and om['explicit_relation_count'] is not None:
                rows,coverage,changed,kept=reuse_definition_rows(source,origins,cards,base)
                stats={'mode':'adjacent_parent_reuse_exact_definition_cards','semantic_full_scans':0,'semantic_definitions_walked':len(changed),'retained_definitions':kept,'base_authenticated_payload_bytes':metrics['authenticated_payload_bytes']}
            else:stats['mode']='full_verified_typed_profile_walk'if typed_scope else'full_fallback_schema_or_old_coverage_changed'
        if typed_scope:
            rows,coverage,typed_facts=typed_adapter.scan(source,origins,reginfo)
            stats['mode']='full_verified_typed_profile_walk'
        elif standard_scope:
            rows,coverage=reginfo['rows'],reginfo['coverage'];typed_facts=reginfo['facts'];stats['mode']='full_exact_direct_standard_registry_projection'
        elif role_scope:
            rows,coverage=reginfo['rows'],reginfo['coverage'];typed_facts=reginfo['facts']
            stats['mode']='full_original_role_lowering_scan'
        elif coverage is None:rows,coverage=change_view.refs(source,origins)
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
                facts=typed_facts.get(tuple(route))if typed_scope or standard_scope else call_facts(obj,origins[q],origins)
                if typed_scope or standard_scope:meta['owner']=origins[q]
                if standard_scope and tuple(route) in reginfo.get('effect_sites',{}):meta['standard_effect_site']=reginfo['effect_sites'][tuple(route)]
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
        if typed_scope:
            m['stable_port_registry_sha256']=sha(reginfo['ports'])
            m['stable_field_registry_sha256']=sha(reginfo['fields'])if reginfo['fields']is not None else None
        if standard_scope:
            m['standard_projection']=reginfo['evidence'];m['canonical_port_declarations_sha256']=reginfo['ports_sha256']
            for directory_key in ('callable_directory','atomic_directory','signature_impact_directory','port_history_directory','lock_metadata_directory'):
                if directory_key in reginfo:m[directory_key]=reginfo[directory_key]
        if standard_scope and reginfo.get('graph_move_projection'):
            m['graph_move_projection']=reginfo['graph_move_projection']
            for name in movemeta.RECORDS.values():m[name+'_directory']=sorted(reginfo[name])
        if standard_scope and reginfo.get('static_signature_projection'):
            m['static_signature_projection']=reginfo['static_signature_projection']
            for name in signaturemeta.RECORDS.values():m[name+'_directory']=sorted(reginfo[name])
        if standard_scope and reginfo.get('cross_projection'):
            m['cross_projection']=reginfo['cross_projection']
            for name in crossmeta.RECORDS.values():m[name+'_directory']=sorted(reginfo[name])
        if standard_scope and reginfo.get('copy_projection'):
            m['copy_projection']=reginfo['copy_projection'];m['copy_audit_directory']=sorted(reginfo['copy_audits']);m['copy_target_directory']=sorted(reginfo['copy_target_records']);m['copy_source_directory']=sorted(reginfo['copy_source_records']);m['copy_template_origin_directory']=sorted(reginfo['copy_template_origins'])
            if 'copy_control_records'in reginfo:m['copy_control_directory']=sorted(reginfo['copy_control_records'])
        if standard_scope and reginfo.get('definition_history_projection'):
            m['definition_history_projection']=reginfo['definition_history_projection'];m['definition_history_directory']=sorted(reginfo['definition_history_records'])
        if standard_scope and reginfo.get('statement_history_projection'):
            m['statement_history_projection']=reginfo['statement_history_projection'];m['statement_block_directory']=sorted(reginfo['statement_block_records'])
        if standard_scope and reginfo.get('owner_impact_projection'):m['owner_impact_projection']=reginfo['owner_impact_projection']
        if role_scope:m['role_projection']={'profile':reginfo['profile'],'role_ids':sorted(reginfo['role_cards']),'field_owner':reginfo['field_owner'],'evidence':reginfo['role_evidence'] if standard_scope else reginfo['evidence']}
        if standard_scope and role_scope:m['role_projection']['retired_fields']=reginfo['retired_fields']
        can_overlay=base is not None and base.depth<MAX_CHAIN
        records=[]
        for q in sorted(origins):
            obj=at(source,origins[q]['path'])
            records.extend([('card',q,cards[q]),('out',q,sorted(outbound[q],key=canon)),('in',q,sorted(inbound[q],key=canon)),('definition-meta',q,{'sha256':sha(obj),'bytes':len(canon(obj))}),('definition',q,obj)])
            if m.get('owner_impact_projection') is not None:records.append(('owner-neighbors',q,owner_impact_index.compact_neighbors(inbound[q],outbound[q],origins)))
            if registry is not None:
                records.extend([('nodes',q,sorted(nodes[q],key=canon)),('node-list',q,node_lists[q])])
                if reginfo['profile'].startswith('bundle-node'):records.append(('bundle-owner',q,reginfo['owners'][q]))
        for row in rows or ():
            obj=at(source,row['locator']);size=len(canon(obj));need(sha(obj)==row['node_fingerprint'],'E_PIN','exact reference fragment changed')
            kind='stmt'if row['relation']=='spawn' else 'closure_type'if row['relation']=='closure_type'else'expr'
            value={'node_sha':row['node_fingerprint'],'value_bytes':size,'kind':kind,'inline':size<=INLINE_BYTES,'call_facts':typed_facts.get(tuple(row['locator']))if typed_scope or role_scope or standard_scope else call_facts(obj,origins[row['owner']],origins)}
            if size<=INLINE_BYTES:value['value']=obj
            records.append(('fragment',fragment_key(row),value))
        if role_scope:
            for rid,value in sorted(reginfo['role_cards'].items()):records.extend([('role-card',rid,value),('role-sites',rid,reginfo['role_sites'].get(rid,[]))])
            for fid,value in sorted(reginfo['field_cards'].items()):records.extend([('field-card',fid,value),('field-sites',fid,reginfo['field_sites'].get(fid,[]))])
        if standard_scope:
            records.append(('standard-graph','canonical',{'rows':rows,'coverage':coverage,'source_sha256':pin['source_sha256']}))
            for i,val in reginfo.get('callable_cards',{}).items():
                records.extend([('callable-interface-card',i,val),('callable-interface-sites',i,reginfo['callable_sites'].get(i,[]))])
            for f,val in reginfo.get('closed_target_sites',{}).items():records.append(('closed-target-sites',f,val))
            for f,val in reginfo.get('signature_impact_families',{}).items():records.append(('callable-impact-family',f,val))
            for i,val in reginfo.get('port_history_records',{}).items():records.append(('port-history-card',i,val))
            for rel,m0 in reginfo.get('lock_metadata_records',{}).items():
                for i,val in m0.items():records.append((standard_adapter.lockmeta.RECORDS[rel],i,val))
            for i,val in reginfo.get('statement_block_records',{}).items():records.append(('statement-block-card',i,val))
            for i,val in reginfo.get('statement_owner_records',{}).items():records.append(('statement-owner',i,val))
            for i,val in reginfo.get('definition_history_records',{}).items():records.append(('definition-history-card',i,val))
            for k,name in movemeta.RECORDS.items():
                for i,val in reginfo.get(name,{}).items():records.append((k,i,val))
            for k,name in signaturemeta.RECORDS.items():
                for i,val in reginfo.get(name,{}).items():records.append((k,i,val))
            for k,name in crossmeta.RECORDS.items():
                for i,val in reginfo.get(name,{}).items():records.append((k,i,val))
            for k,name in (('copy-audit','copy_audits'),('copy-target-origin','copy_target_records'),('copy-source-history','copy_source_records'),('copy-template-origin','copy_template_origins'),('copy-control-facts','copy_control_records')):
                for i,val in reginfo.get(name,{}).items():records.append((k,i,val))
            for i,val in reginfo.get('atomic_cards',{}).items():records.append(('atomic-constraint-card',i,val))
            for f,val in reginfo.get('atomic_refs',{}).items():records.append(('atomic-guard-sites',f,val))
        records.extend(('registry-shard',key,value)for key,value in shards.items());records.extend(node_records)
        need(len(records)<=MAX_RECORDS and len({(k,q)for k,q,_ in records})==len(records),'E_RESOURCE','derived record count limit or duplicate key')
        writes=[]
        if can_overlay:
            for k,q,value in records:
                # Python structural equality aliases distinct canonical JSON
                # values (False == 0, True == 1). Reuse authenticated records
                # only for byte-identical canonical payloads, not that alias.
                if not base.has(k,q) or canon(base.get(k,q))!=canon(value):writes.append((k,q,value))
            m['overlay']={'base_pin':old,'base_manifest_sha256':sha(base.m),'overrides':[[k,q]for k,q,_ in writes],'depth':base.depth+1}
        else:writes=records
        # Supplementary compact records are signed at the exact current
        # token and written directly, including on sparse overlays. They do
        # not inherit from a parent or alter the original full directory.
        compact=[];compact_size=0;compact_status='not_admitted_nonstandard'
        if standard_scope:
            compact_status='unavailable_bound'
            if len(raw)<=8*1024*1024 and len(records)<=120000:
                try:
                    compact,compact_size=compactmeta.build_records(m,e,t,key,signature,inbound,outbound,cards,MAX_RECORDS-len(records)-1)
                    compact_status='prepared'
                except Error as exc:
                    if exc.code!='E_RESOURCE':raise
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
                # Preserve the original checkpoint's room before appending
                # bounded optional projection. A full old build is not
                # rejected solely for an oversized compact supplement.
                if compact and Path(tmp).stat().st_size+3*compact_size+4*1024*1024<=MAX_INDEX:
                    before_logical=logical
                    for k,q,v in compact:put(k,q,v)
                    c.commit()
                    if Path(tmp).stat().st_size>MAX_INDEX:
                        c.executemany('DELETE FROM records WHERE kind=? AND id=?',[(k,q)for k,q,_ in compact]);c.commit();c.execute('VACUUM')
                        logical=before_logical;compact=[];compact_status='unavailable_bound'
                    else:compact_status='built_exact_projection'
                else:
                    compact=[];compact_status='unavailable_bound'if compact_status=='prepared'else compact_status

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
        return {'ok':True,'status':status,'program':pin,'manifest':m,**stats,'source_canonical_bytes_verified':len(raw),'index_bytes':path.stat().st_size,'candidate_index_bytes_written':candidate_bytes,'records_written':1+len(writes)+len(compact),'logical_payload_bytes_written':logical,'compact_projection_status':compact_status,'compact_records_written':len(compact),'compact_logical_payload_bytes_written':compact_size if compact else 0}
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
        if m.get('role_projection'):q['role_projection']=m['role_projection']['evidence']
        if m.get('standard_projection'):q['standard_projection']=m['standard_projection'];q['canonical_port_declarations_sha256']=m['canonical_port_declarations_sha256']
        if typed_adapter.is_typed((m.get('node_registry')or {}).get('profile')):
            q.update(stable_port_registry_sha256=m['stable_port_registry_sha256'],stable_field_registry_sha256=m['stable_field_registry_sha256'])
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
            need(not m.get('role_projection'),'E_SCOPE','original role cache anchor requires exact indexed direct call or role-record/role-field query')
            need(not m.get('role_projection'),'E_SCOPE','original role cache anchor requires exact indexed direct call or role-record/role-field query')
            definition=body(id);walker=typed_adapter.semantic_walk(definition)if typed_adapter.is_typed((m.get('node_registry')or {}).get('profile'))else view.semantic_nodes(definition,strict=True);matches=[(k,n)for path,k,n in walker if path==wanted]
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

def role_read(root,key,pin,r):
    rel=r.get('relation');select_key='role_id'if rel=='role-record'else'field_id'
    need(set(r)<={'relation',select_key,'limit','offset','max_bytes','expected_index_context_sha256'}and isinstance(r.get(select_key),str),'E_QUERY','one exact original RoleID or FieldID required')
    cap=r.get('max_bytes',8192);limit=r.get('limit',40);off=r.get('offset',0)
    need(type(cap)is int and 4096<=cap<=65536 and type(limit)is int and 1<=limit<=200 and type(off)is int and off>=0,'E_QUERY','invalid role page bounds')
    need(off==0 or hexhash(r.get('expected_index_context_sha256')),'E_PIN','role continuation requires exact context digest')
    reader,metrics=open_index(root,key,pin)
    try:
        m=reader.m;rp=m.get('role_projection');need(rp is not None,'E_SCOPE','no verified original role identity table for this exact pin')
        selected=r[select_key];prefix='role'if rel=='role-record'else'field'
        need(prefix!='field' or selected not in rp.get('retired_fields',{}),'E_ID_RETIRED','canonical field retired in exact snapshot')
        need(selected in (rp['role_ids']if prefix=='role'else rp['field_owner']),'E_NOT_FOUND','exact original role or field absent')
        card=reader.get(prefix+'-card',selected);rows=reader.get(prefix+'-sites',selected)
        need(isinstance(rows,list),'E_CACHE','authenticated role source postings malformed')
        ctx=sha([SCHEMA,reader.t,rel,selected,card,rows,rp['evidence']]);need(r.get('expected_index_context_sha256',ctx)==ctx,'E_STALE','exact role context identity differs')
        need(off<=len(rows),'E_QUERY','role offset beyond authenticated postings')
        x={'ok':True,'program':pin,'query':{'relation':rel,'selection':selected,'scope':'exact_original_role_identity_and_source_paths_not_layout_inference_or_runtime_proof','freshness':'exact_explicit_cached_pin_only_current_head_not_checked','policy_goal_and_checked_constraints':'not_supplied_use_original_authority','manifest_sha256':sha(m),'index_context_sha256':ctx,'role_profile':rp['profile'],'role_projection':rp['evidence'],'coverage':m['coverage'],'card':card,'metrics':metrics,'total':len(rows),'offset':off,'next_offset':off if off<len(rows)else None,'rows':[],'oversized_rows':0}}
        q=x['query'];need(len(canon(x))+1<=cap,'E_BUDGET','exact role declaration plus context exceeds byte budget; raise max_bytes')
        for i,item in enumerate(rows[off:off+limit],off):
            q['rows'].append(item);q['next_offset']=i+1 if i+1<len(rows)else None
            if len(canon(x))+1<=cap:continue
            q['rows'].pop();q['next_offset']=i
            if q['rows']:break
            q['rows'].append({'kind':'oversized_role_site_digest','original_kind':item.get('kind'),'row_sha256':sha(item),'row_bytes':len(canon(item)),'offset':i});q['oversized_rows']+=1
            need(len(canon(x))+1<=cap,'E_BUDGET','exact role site omission exceeds budget')
            break
        return x
    finally:reader.close()

def special_read(root,key,pin,r):
    need(isinstance(r,dict)and set(r)<={'relation','select','limit','offset','max_bytes','expected_index_context_sha256'}and r.get('relation')in (*standard_adapter.special.RELATIONS,'statement-block','statement-node-history','definition-history','copy-target-origin','copy-source-history','copy-audit-history',*crossmeta.RELATIONS,*signaturemeta.RELATIONS,*movemeta.RELATIONS) and isinstance(r.get('select'),str),'E_QUERY','exact special standard metadata selection')
    cap,limit,off=standard_adapter.request(r,('statement-block','statement-node-history','definition-history','copy-target-origin','copy-source-history','copy-audit-history',*crossmeta.RELATIONS,*signaturemeta.RELATIONS,*movemeta.RELATIONS));need(off==0 or hexhash(r.get('expected_index_context_sha256')),'E_PIN','exact special metadata continuation')
    reader,metrics=open_index(root,key,pin)
    try:
        rel=r['relation'];q=r['select'];m=reader.m;need(m.get('standard_projection')is not None,'E_SCOPE','exact verified standard metadata index required')
        card=None;rows=[]
        if rel in movemeta.RELATIONS:card,rows=movemeta.read(reader,rel,q,node_serial)
        elif rel in signaturemeta.RELATIONS:card,rows=signaturemeta.read(reader,rel,q)
        elif rel in crossmeta.RELATIONS:card,rows=crossmeta.read(reader,rel,q,node_serial)
        elif rel=='copy-target-origin':
            card,rows=copy_provenance_index.target(reader,q,node_serial)
        elif rel=='copy-source-history':
            card,rows=copy_provenance_index.source(reader,q,node_serial)
        elif rel=='copy-audit-history':
            card,rows=copy_provenance_index.full(reader,q)
        elif rel=='definition-history':
            card,rows=definition_lifecycle_index.selected(reader,q)
        elif rel=='statement-block':
            statement_history_index.proof(reader);st=reader.node_state(q);need(st!='retired','E_ID_RETIRED','exact block retired')
            need(reader.has('statement-block-card',q),'E_NOT_FOUND','exact supported live BlockID absent');v=reader.get('statement-block-card',q);card=v['card'];rows=v['rows']
        elif rel=='statement-node-history':
            card=statement_history_index.node(reader,q,node_serial)
        elif rel in standard_adapter.lockmeta.RELATIONS:
            k=standard_adapter.lockmeta.RECORDS[rel];need(reader.has(k,q),'E_NOT_FOUND','exact original current/historical lock identity absent');v=reader.get(k,q);card=v['card'];rows=v['rows']
        elif rel=='port-history':
            need(reader.has('port-history-card',q),'E_NOT_FOUND','exact original current/historical PortID declaration or tombstone absent');v=reader.get('port-history-card',q);card=v['card'];rows=v['rows']
        elif rel=='callable-signature-impact':
            f=m.get('signature_impact_directory',{}).get(q);need(f is not None and reader.has('callable-impact-family',f),'E_NOT_FOUND','exact checked return owner impact family absent');v=reader.get('callable-impact-family',f);card=v['card'];rows=v['rows']
        elif rel=='callable-interface':
            need(reader.has('callable-interface-card',q),'E_NOT_FOUND','exact declared callable input or return-owner identity absent');card=reader.get('callable-interface-card',q);rows=reader.get('callable-interface-sites',q)
        elif rel=='closed-callable-target':
            need(reader.has('closed-target-sites',q),'E_NOT_FOUND','exact original closed possible target absent');rows=reader.get('closed-target-sites',q)
        elif rel=='atomic-constraint':
            need(reader.has('atomic-constraint-card',q),'E_NOT_FOUND','exact canonical ConstraintID absent');card=reader.get('atomic-constraint-card',q)
        elif rel=='atomic-guard-refs':
            need(reader.has('atomic-guard-sites',q),'E_NOT_FOUND','exact stored guard dependency DefID absent');rows=reader.get('atomic-guard-sites',q)
        ctx=sha([SCHEMA,reader.t,rel,q,card,rows,m['standard_projection']]);need(r.get('expected_index_context_sha256',ctx)==ctx,'E_STALE','exact special source metadata page differs')
        result={'ok':True,'program':pin,'query':{'relation':rel,'selection':q,'scope':'original_accepted_source_or_stored_proof_metadata_not_runtime_dispatch_or_causal_order','index_context_sha256':ctx,'manifest_sha256':sha(m),'freshness':'exact_explicit_cached_pin_only_current_head_not_checked','policy_goal_and_checked_constraints':'stored_exact_original_scope_only_not_rerun','standard_projection':m['standard_projection'],'metrics':metrics,'card':card}}
        return standard_adapter.page(result,rows,cap,limit,off)
    finally:reader.close()

def query(a):
    root=cache_root(a.cache_dir,False);key=keyfile(root,False);pin=pincheck(read_small(a.pin));r=read_small(a.request_file)if a.request_file else parse_small(a.request)
    if isinstance(r,dict)and r.get('relation')=='compact-context':return compactmeta.query(root,key,pin,r,engines,token,connect_ro,verified,hexhash,MAX_DEFS)
    if isinstance(r,dict)and r.get('relation') in (*standard_adapter.special.RELATIONS,'statement-block','statement-node-history','definition-history','copy-target-origin','copy-source-history','copy-audit-history',*crossmeta.RELATIONS,*signaturemeta.RELATIONS,*movemeta.RELATIONS):return special_read(root,key,pin,r)
    if isinstance(r,dict)and r.get('relation') in ('role-record','role-field'):return role_read(root,key,pin,r)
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
        if m.get('standard_projection'):
            rel=r['relation'];cov=m['coverage'];receipt=None;path_pair=None;graph_rows=None
            inc=posting('in',q) if rel in ('incoming','context')else []
            out=posting('out',q) if rel in ('outgoing','context')else []
            if rel=='context':
                capg=get('standard-graph','canonical')
                need(capg['source_sha256']==pin['source_sha256'] and capg['coverage']==cov and len(capg['rows'])==m['explicit_relation_count'],'E_CACHE','authenticated canonical graph differs')
                graph_rows=capg['rows'];a,b,receipt=standard_adapter.graph.run_paths(graph_rows,{q},ids,pin,cov);path_pair=(a,b)
            rows=standard_adapter.render_rows(q,rel,get('card',q)if rel in ('self','context')else None,inc,out,path_pair,graph_rows)
            ctx=sha([SCHEMA,t,rel,q,rows,cov,receipt]);need(r.get('expected_index_context_sha256',ctx)==ctx,'E_STALE','derived canonical standard context differs')
            result={'ok':True,'program':pin,'query':{'relation':rel,'scope':m['scope'],'selection':q,'index_context_sha256':ctx,'manifest_sha256':sha(m),'coverage':cov,'definition_count':m['definition_count'],'explicit_relation_count':m['explicit_relation_count'],'freshness':'exact_explicit_cached_pin_only_current_head_not_checked','policy_goal_and_checked_constraints':'not_supplied_use_authority','metrics':metrics,'standard_projection':m['standard_projection'],'canonical_port_declarations_sha256':m['canonical_port_declarations_sha256'],'stable_node_registry_sha256':m['stable_node_registry_sha256']}}
            if receipt:result['query']['impact_computation']=standard_adapter.display_impact(receipt,m['standard_projection']['profile'])
            return standard_adapter.page(result,rows,cap,limit,off)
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
                    # New accepted typed edge record already binds actual NodeID.
                    # Do not read every owner node list for a large reverse page.
                    if typed_adapter.is_typed((m.get('node_registry')or {}).get('profile')):
                        matches=[e['reference_node_id']]if 'reference_node_id'in e else[]
                    else:matches=[n['node_id'] for n in get('nodes',e['owner'])if n['locator']==e['locator']]
                    need(len(matches)<=1,'E_CACHE','ambiguous authenticated node anchor')
                    if matches:extra={'stable_node_read':{'request':{'relation':'node','node_id':matches[0]},'requires_exact_program_pin':True,'node_sha256':e['node_fingerprint'],'registry_sha256':m['stable_node_registry_sha256']}}
                rows.append({'kind':'explicit_reference','reference':e,'read_authority':{'relation':'self','select':e['owner'],'expand':True,'anchor':{'locator':e['locator'],'node_fingerprint':e['node_fingerprint']},'expected_source_sha256':pin['source_sha256']},**extra})
            if rel=='context':rows+=paths(True)+paths(False)
        ctx=sha([SCHEMA,t,rel,q,rows,cov]);need(r.get('expected_index_context_sha256',ctx)==ctx,'E_STALE','derived context selection or identity differs')
        need(off<=len(rows),'E_QUERY','offset beyond rows')
        result={'ok':True,'program':pin,'query':{'relation':rel,'scope':m['scope'],'selection':q,'index_context_sha256':ctx,'manifest_sha256':sha(m),'engines':m['engines'],'coverage':cov,'definition_count':m['definition_count'],'explicit_relation_count':m['explicit_relation_count'],'freshness':'exact_explicit_cached_pin_only_current_head_not_checked','policy_goal_and_checked_constraints':'not_supplied_use_authority','metrics':metrics,'total':len(rows),'offset':off,'next_offset':None,'rows':[],'oversized_rows':0}}
        v=result['query']
        if m.get('role_projection'):
            v['role_projection']=m['role_projection']['evidence']
            for item in rows:
                if item.get('kind')=='definition':item['read_authority']={'scope':'index_exact_pin_local_definition','request':{'relation':'definition','select':item['card']['id'],'expand':True}}
                elif item.get('kind')=='explicit_reference':
                    ref=item['reference'];item['read_authority']={'scope':'index_exact_pin_local_original_call','request':{'relation':'anchor','select':ref['owner'],'anchor':{'locator':ref['locator'],'node_fingerprint':ref['node_fingerprint']},'expand':True}}
        if typed_adapter.is_typed((m.get('node_registry')or {}).get('profile')):
            v.update(stable_port_registry_sha256=m['stable_port_registry_sha256'],stable_field_registry_sha256=m['stable_field_registry_sha256'],stable_node_registry_sha256=m['stable_node_registry_sha256'])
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
    c=sub.add_parser('compare-impact');c.add_argument('--base-pin',type=Path,required=True);c.add_argument('--pin',type=Path,required=True);c.add_argument('--history-pin',type=Path,action='append',default=[]);c.add_argument('--node-id');c.add_argument('--static-signature-history',action='store_true');c.add_argument('--graph-edit-history',action='store_true');c.add_argument('--graph-edit-revision');c.add_argument('--port-id');c.add_argument('--copy-history',action='store_true');c.add_argument('--definition-history',action='store_true');c.add_argument('--definition-id');c.add_argument('--dependency-impact',action='store_true');c.add_argument('--statement-impact',action='store_true');c.add_argument('--request-file',type=Path);c.add_argument('--max-bytes',type=int,default=65536);c.add_argument('--statement-history',action='store_true')
    for x in (b,q,c):x.add_argument('--cache-dir',type=Path,required=True)
    a=p.parse_args()
    if a.command=='compare-impact':
        need(len(a.history_pin)<=owner_impact_index.MAX_HISTORY-1,'E_RESOURCE','bounded history pins')
        root=cache_root(a.cache_dir,False);key=keyfile(root,False)
        if a.dependency_impact:
            need(a.definition_id is not None and not any((a.graph_edit_history,a.graph_edit_revision,a.static_signature_history,a.port_id,a.copy_history,a.definition_history,a.statement_history,a.statement_impact,a.request_file,a.node_id)),'E_QUERY','exact selected DefID for dependency history only')
            return statement_history_index.compare(root,key,read_small(a.base_pin),read_small(a.pin),[read_small(x)for x in a.history_pin],None,a.max_bytes,IndexReader,pincheck,node_serial,dependency_definition_id=a.definition_id)
        if a.graph_edit_history:
            need(a.graph_edit_revision is not None and not any((a.static_signature_history,a.port_id,a.copy_history,a.definition_history,a.statement_history,a.statement_impact,a.definition_id,a.request_file,a.node_id,a.history_pin)),'E_QUERY','exact one adjacent graph edit revision mode')
            return statement_history_index.compare(root,key,read_small(a.base_pin),read_small(a.pin),[],None,a.max_bytes,IndexReader,pincheck,node_serial,graph_edit_revision=a.graph_edit_revision)
        need(a.graph_edit_revision is None,'E_QUERY','--graph-edit-revision requires --graph-edit-history')
        if a.static_signature_history:
            need(a.port_id is not None and not any((a.copy_history,a.definition_history,a.statement_history,a.statement_impact,a.definition_id,a.request_file,a.node_id,a.history_pin)),'E_QUERY','exact one adjacent static PortID history mode')
            return statement_history_index.compare(root,key,read_small(a.base_pin),read_small(a.pin),[],None,a.max_bytes,IndexReader,pincheck,node_serial,signature_port_id=a.port_id)
        need(a.port_id is None,'E_QUERY','--port-id requires --static-signature-history')
        need((a.copy_history and a.node_id is not None and not a.definition_history and not a.statement_history and not a.statement_impact and a.definition_id is None and a.request_file is None)or(not a.copy_history and ((a.definition_history and a.definition_id is not None and not a.statement_impact and not a.statement_history and a.node_id is None and a.request_file is None)or(not a.definition_history and a.definition_id is None and ((a.statement_impact and a.request_file is not None and a.node_id is None and not a.statement_history)or(not a.statement_impact and a.node_id is not None and a.request_file is None))))),'E_QUERY','choose exact copy/definition/statement history or existing NodeID mode')
        fn=statement_history_index.compare if a.statement_history or a.statement_impact or a.definition_history or a.copy_history else owner_impact_index.read_history
        return fn(root,key,read_small(a.base_pin),read_small(a.pin),[read_small(x)for x in a.history_pin],a.node_id,a.max_bytes,IndexReader,pincheck,node_serial,**({'request':read_small(a.request_file)}if a.statement_impact else{'definition_id':a.definition_id}if a.definition_history else{'copy_history':True}if a.copy_history else{}))
    return build(a)if a.command=='build'else query(a)
if __name__=='__main__':
    try:
        value=main();sys.stdout.buffer.write(canon(value)+b'\n')
    except (Error,OSError,ValueError,KeyError,TypeError,sqlite3.Error,RuntimeError)as exc:
        sys.stdout.buffer.write(canon({'ok':False,'code':getattr(exc,'code','E_CACHE'),'error':str(exc)})+b'\n');raise SystemExit(1)
    except Exception as exc:
        if not hasattr(exc,'code'):raise
        sys.stdout.buffer.write(canon({'ok':False,'code':exc.code,'error':str(exc)})+b'\n');raise SystemExit(1)
