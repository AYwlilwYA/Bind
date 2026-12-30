"""Immutable bounded NodeID metadata pages from the original accepted snapshot.
No node value/body persistence, new graph authority, checker, Gate or write.
"""
from types import MappingProxyType
import json
from standard_atomic_leaf_batch_session import need,canon,sha,MAX_RECORDS
MAX_NODE_DIRECTORY_BYTES=4*1024*1024
MAX_OWNER_ROWS=4096
CAP=65536
class Directory:
    def __init__(self,direct,s,program,known_defs,certificate):
        need(sha(s)==program['snapshot_sha256'] and sha(s['source'])==program['source_sha256'] and sha(s['gate'])==certificate['stored_gate_sha256'] and s['approved_spec_sha']==certificate['approved_policy_sha256'],'E_PIN','exact already authenticated accepted source/Gate')
        reg=s['relation_report']['identity_registry'];need(sha(reg)==certificate['identity_registry_sha256'] and sha(s['relation_report']['library_lock_provenance'])==certificate['library_lock_provenance_sha256'],'E_PIN','exact original stable registry and fixed lock')
        defs=direct.canonical_defs(s);need(set(defs)==set(known_defs) and 0<len(defs)<=1024 and len(reg['live'])<=MAX_RECORDS,'E_BUDGET','bounded exact original node directory')
        groups={f:[]for f in defs};size=0
        # Original node-list order and canonical stable-node hash. Resolve
        # each ID by the original allocator and traverse the same canonical
        # source path as direct.canon_node; source definitions resolved once.
        for i in sorted(reg['live'],key=direct.tn.serial):
            loc=direct.tn.resolve(reg,i);f=loc['definition_id'];need(f in defs,'E_PIN','original stable node owner differs')
            row=canon({'node_id':i,**loc,'node_sha':direct.sha(direct.at(defs[f],loc['path']))})
            size+=len(row)+1
            need(size<=MAX_NODE_DIRECTORY_BYTES and len(groups[f])<MAX_OWNER_ROWS,'E_BUDGET','bounded immutable node metadata; use original CLI for larger scope')
            groups[f].append(row)
        self._program=canon(program);self._posts=MappingProxyType({f:tuple(rows)for f,rows in groups.items()});self._metadata_bytes=size
    def page(self,program,definition_id,cursor=0,max_bytes=CAP):
        need(canon(program)==self._program,'E_STALE','exact accepted node-directory Pin')
        need(type(definition_id)is str and definition_id in self._posts,'E_REFERENCE','exact original definition')
        rows=self._posts[definition_id];need(type(cursor)is int and 0<=cursor<=len(rows),'E_QUERY','exact cursor')
        need(type(max_bytes)is int and 512<=max_bytes<=CAP,'E_QUERY','exact node-list byte budget')
        # Original public node-list envelope and row-bound check. SHA bytes
        # have the same fixed width as original compatibility projection;
        # only original canonical source node hash is returned.
        out={'ok':True,'program':program,'standard':'bind-0.1-candidate','nodes':[],'total':len(rows),'next_cursor':None}
        for j,raw in enumerate(rows[cursor:],cursor):
            out['nodes'].append(json.loads(raw));out['next_cursor']=j+1 if j+1<len(rows)else None
            if len(canon(out))+1>max_bytes:out['nodes'].pop();out['next_cursor']=j;break
        need(len(canon(out))+1<=max_bytes,'E_BUDGET','exact original node-list byte budget')
        return out
