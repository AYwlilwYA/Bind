"""Bounded exact one-hop local source summary, not transitive context.

Every supplementary record is HMAC signed with the same accepted ProgramPin,
engine token, index private key and domain-separated record kind/identity.
No independent program, execution semantics, authority or cached approval.
"""
from query_object_view import need,canon,sha,Error
SCHEMA='bind-authenticated-compact-context-v1'
SCOPE='exact_explicit_one_hop_source_references_not_transitive_or_runtime_or_authorization'
PAGE=8
MAX_COMPACT_BYTES=16*1024*1024
MAX_COMPACT_RECORDS=20000
ROOT='compact-root'; SHARD='compact-def-shard'; CARD='compact-def'; EDGE='compact-edge-page'
def shard(f):return sha(f)[:2]
def edge_key(f,j):return f+'\x1f'+str(j)
def bounded(value,cap):
    raw=canon(value)
    return value if len(raw)<=cap else {'omitted':True,'sha256':sha(value),'bytes':len(raw),'reason':'expand_exact_original_record_for_detail'}
def summarize(e,f):
    incoming=e['target_status']=='present_source' and e['target']==f;outgoing=e['owner']==f
    need(incoming or outgoing,'E_PIN','exact selected adjacent canonical source edge')
    x={'direction':'both'if incoming and outgoing else'incoming'if incoming else'outgoing',
       'owner':e['owner'],'target':e['target'],'target_status':e['target_status'],
       'relation':e['relation'],'reference_node_id':e['reference_node_id'],
       'node_fingerprint':e['node_fingerprint'],'original_reference_sha256':sha(e)}
    k=next((k for k in ('stable_call','stable_capture','stable_spawn')if k in e),None)
    if k:
        a=e[k]['evaluation_edges'];edge=[{j:z[j]for j in ('port_identity','argument_node_id','evaluation_index')}for z in a]
        need([z['evaluation_index']for z in edge]==list(range(len(edge))) and [z['port_identity']for z in edge]==e['port_order'],'E_PIN','exact canonical ordered argument facts')
        x['ordered_evaluation_edges']=bounded(edge,4096);x['argument_count']=len(edge)
    elif e['target_status']=='dynamic_unknown':
        x['dynamic_dispatch']='UNKNOWN; no runtime target inferred'
        x['explicit_port_order']=bounded(e.get('port_order',[]),4096)
    return x
def build_records(m,e,t,key,signature,inbound,outbound,cards,limit):
    need(m['admission']=='exact_accepted_snapshot_original_authority_read' and m.get('standard_projection') is not None,'E_SCOPE','exact accepted direct standard index only')
    ids=m['definitions'];need(set(ids)==set(cards)==set(inbound)==set(outbound),'E_PIN','exact compact source definition directory')
    shards={};records=[];size=0
    def add(kind,id,value):
        nonlocal size
        n=len(canon(value));need(n<=65536 and len(records)<min(limit,MAX_COMPACT_RECORDS) and size+n<=MAX_COMPACT_BYTES,'E_RESOURCE','compact derived projection exceeds optional bounded storage')
        size+=n;records.append((kind,id,value))
    for f in ids:shards.setdefault(shard(f),[]).append(f)
    for k,x in sorted(shards.items()):add(SHARD,k,x)
    for f in ids:
        card=cards[f];inc=inbound[f];out=outbound[f]
        # Same dedup/sort order as existing exact standard render_rows.
        refs={canon(x):x for x in inc+out}
        rows=[summarize(x,f)for x in sorted(refs.values(),key=lambda x:(0 if x['target']==f else 1,x['owner'],canon(x['locator'])))]
        # No body or locator duplicated. Point to the exact NodeID for
        # full original authority or existing authenticated local read.
        summary={'definition_id':f,'definition_fingerprint':card['fingerprint'],
                 'kind':card['kind'],'ports':bounded(card.get('stable_ports',card['ports']),4096),
                 'returns':bounded(card.get('returns'),2048),'exits':bounded(card.get('exits'),1024),
                 'type_params':bounded(card.get('type_params'),1024),
                 'incoming_count':len(inc),'outgoing_count':len(out),'unique_reference_count':len(rows),
                 'pages':(len(rows)+PAGE-1)//PAGE,
                 'original_direct_reference_sha256':sha(sorted(refs.values(),key=canon)),
                 'detail_scope':'body_and_transitive_paths_not_included_use_original_exact_DefID_or_NodeID'}
        add(CARD,f,summary)
        for j in range(0,len(rows),PAGE):
            page=rows[j:j+PAGE];add(EDGE,edge_key(f,j//PAGE),{'definition_id':f,'start':j,'rows':page})
    raw_m=canon(m)
    # This authenticates the compact projection independently. Presence of
    # the paired full manifest MAC is checked; its unused payload is not
    # re-read or claimed to have been verified in the compact query.
    root={'schema':SCHEMA,'program':m['program'],'engine_pins_sha256':sha(e),
          'admission':m['admission'],'standard_profile':m['standard_projection']['profile'],
          'original_manifest_sha256':sha(m),'original_manifest_mac':signature(key,t,'manifest','root',raw_m),
          'original_stored_gate_sha256':m['standard_projection']['stored_gate_sha256'],
          'definition_count':len(ids),'explicit_relation_count':m['explicit_relation_count'],
          'coverage':m['coverage'],'directory_shards':sorted(shards),'page_size':PAGE,'scope':SCOPE}
    add(ROOT,'root',root)
    return records,size

def query(root,key,pin,r,engines,token,connect_ro,verified,hexhash,MAX_DEFS):
    need(isinstance(r,dict)and set(r)<={'relation','select','limit','offset','max_bytes','expected_index_context_sha256'}and r.get('relation')=='compact-context'and isinstance(r.get('select'),str)and 0<len(r['select'].encode())<=4096,'E_QUERY','exact one compact DefID selector required')
    cap=r.get('max_bytes',8192);limit=r.get('limit',40);off=r.get('offset',0)
    need(type(cap)is int and 4096<=cap<=65536 and type(limit)is int and 1<=limit<=200 and type(off)is int and off>=0,'E_QUERY','bounded compact query')
    need(off==0 or hexhash(r.get('expected_index_context_sha256')),'E_PIN','compact continuation needs exact prior context identity')
    e=engines();t=token(pin,e);p=root/(t+'.sqlite');need(p.exists(),'E_CACHE_MISS','missing exact index for compact projection')
    metrics={'authenticated_records':0,'authenticated_payload_bytes':0,'source_bytes_read':0,'semantic_full_scans':0,'cache_files_opened':1,'direct_record_reads':0,'inherited_record_reads':0,'chain_depth':0}
    c=connect_ro(p)
    try:
        def get(kind,id):
            z=verified(c,key,t,kind,id,metrics);metrics['direct_record_reads']+=1;return z
        # Refuse old/unsupported projection. Do not fallback to full source
        # or trust any unauthenticated directory for omission.
        need(c.execute("select 1 from records where kind=? and id=?",(ROOT,'root')).fetchone() is not None,'E_CACHE','compact projection unavailable; rebuild from authority or select original full index')
        h=get(ROOT,'root')
        need(h.get('schema')==SCHEMA and h.get('program')==pin and h.get('engine_pins_sha256')==sha(e) and h.get('admission')=='exact_accepted_snapshot_original_authority_read'and h.get('scope')==SCOPE and h.get('page_size')==PAGE,'E_PIN','exact compact header identity differs')
        need(type(h['definition_count'])is int and 1<=h['definition_count']<=MAX_DEFS and isinstance(h['directory_shards'],list)and h['directory_shards']==sorted(set(h['directory_shards']))and all(isinstance(z,str)and len(z)==2 and all(x in '0123456789abcdef'for x in z)for z in h['directory_shards']),'E_CACHE','exact compact directory shards')
        mm=c.execute("select mac from records where kind='manifest' and id='root'").fetchone()
        need(mm is not None and hexhash(h['original_manifest_mac'])and mm[0]==h['original_manifest_mac'],'E_CACHE','original paired manifest identity absent or differs')
        f=r['select'];k=shard(f);need(k in h['directory_shards'],'E_NOT_FOUND','exact definition absent from authenticated compact directory shard')
        ids=get(SHARD,k)
        need(isinstance(ids,list)and ids==sorted(set(ids))and all(isinstance(z,str)and shard(z)==k for z in ids),'E_CACHE','exact compact shard membership')
        need(f in ids,'E_NOT_FOUND','exact definition absent from authenticated compact directory')
        a=get(CARD,f);total=a['unique_reference_count']
        need(a['definition_id']==f and type(total)is int and 0<=total<=h['explicit_relation_count']and a['pages']==(total+PAGE-1)//PAGE and 0<=a['incoming_count']<=total and 0<=a['outgoing_count']<=total,'E_CACHE','compact selected definition counts')
        need(off<=total,'E_QUERY','compact offset beyond exact reference count')
        ctx=sha([SCHEMA,t,h,f,a]);need(r.get('expected_index_context_sha256',ctx)==ctx,'E_STALE','exact compact context identity differs')
        out={'ok':True,'program':pin,'query':{'relation':'compact-context','selection':f,'scope':SCOPE,
              'freshness':'exact_explicit_cached_pin_only_current_head_not_checked','index_context_sha256':ctx,
              'original_manifest_sha256':h['original_manifest_sha256'],'original_stored_gate_sha256':h['original_stored_gate_sha256'],
              'coverage':h['coverage'],'definition_count':h['definition_count'],'explicit_relation_count':h['explicit_relation_count'],'card':a,'metrics':metrics,
              'total':total,'offset':off,'next_offset':None,'rows':[],'oversized_rows':0,
              'detail_requests':{'original_definition':{'relation':'standard-definition','definition_id':f},'original_reference_node':{'relation':'node','node_id_from_row':'reference_node_id'},'cached_transitive_context':{'relation':'context','select':f}},
              'detail_scope':'one_hop_only; exact same ProgramPin required for detail; unused full manifest payload is not reauthenticated'}}
        q=out['query'];page=None
        for i in range(off,min(off+limit,total)):
            j=i//PAGE
            if page is None or page['start']!=j*PAGE:
                page=get(EDGE,edge_key(f,j));need(page['definition_id']==f and page['start']==j*PAGE and len(page['rows'])==min(PAGE,total-j*PAGE),'E_CACHE','compact page identity or count differs')
            row=page['rows'][i%PAGE];need(isinstance(row,dict)and (row['owner']==f or row['target']==f and row['target_status']=='present_source'),'E_CACHE','exact compact selected adjacency')
            q['rows'].append(row);q['next_offset']=i+1 if i+1<total else None
            if len(canon(out))+1<=cap:continue
            q['rows'].pop()
            if q['rows']:q['next_offset']=i;break
            q['rows'].append({'kind':'oversized_row_digest','row_sha256':sha(row),'row_bytes':len(canon(row)),'reference_node_id':row['reference_node_id'],'offset':i});q['oversized_rows']+=1
            break
        need(len(canon(out))+1<=cap,'E_BUDGET','compact exact metadata exceeds requested cap')
        return out
    finally:c.close()
