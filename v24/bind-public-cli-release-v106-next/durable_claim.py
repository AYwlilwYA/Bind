#!/usr/bin/env python3
"""Read-only claim projection of an exact quiescent v1.1 durable journal and
independent local synthetic provider snapshot. Not an executor, remote
authentication service, payment operation, or external exactly-once guarantee.
"""
from __future__ import annotations
import argparse,hashlib,json,pathlib,sqlite3,stat,sys
MAX_DB=16*1024*1024
MAX_ROWS=4096
WORKER_SHA='676ff54321a12f049268a7333d26183b1d2221bcbfed827399f4c806bae28566'

class Error(ValueError):pass
def need(x,msg):
    if not x:raise Error(msg)
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(canon(x)).hexdigest()
def rawsha(p):
    p=pathlib.Path(p)
    need(p.is_file()and not p.is_symlink()and p.stat().st_size<=MAX_DB,'expected bounded regular frozen file')
    return hashlib.sha256(p.read_bytes()).hexdigest()
def decode(s):
    if s is None:return None
    def pairs(xs):
        d={}
        for k,v in xs:need(k not in d,'duplicate persisted JSON key');d[k]=v
        return d
    return json.loads(s,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(Error('nonfinite persisted JSON')))
def rows(db,sql,args=()):
    c=db.execute(sql,args);result=c.fetchmany(MAX_ROWS+1);need(len(result)<=MAX_ROWS,'bounded rows exceeded')
    return [dict(r)for r in result]
def only(xs,why):
    need(len(xs)==1,why);return xs[0]
def connect(path):
    # Backup files are self-contained; never read a live WAL as immutable.
    need(not pathlib.Path(str(path)+'-wal').exists()and not pathlib.Path(str(path)+'-shm').exists(),'snapshot sidecar present; use quiescent backup')
    d=sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
    d.row_factory=sqlite3.Row;d.execute('PRAGMA query_only=ON');d.execute('PRAGMA trusted_schema=OFF')
    need(d.execute('PRAGMA integrity_check').fetchone()[0]=='ok','snapshot integrity check failed')
    return d

def observe(directory,manifest_sha,graph_path,graph_raw_sha):
    directory=pathlib.Path(directory).resolve();m=directory/'snapshot.json';gp=pathlib.Path(graph_path)
    need(rawsha(m)==manifest_sha,'snapshot manifest digest differs')
    manifest=decode(m.read_bytes())
    need(manifest.get('schema')=='bind.quiescent-durable-snapshot-v1'and manifest.get('profile')=='archived-native-v1.1-local-synthetic'and manifest.get('worker_sha256')==WORKER_SHA,'unsupported durable evidence profile / worker')
    need(rawsha(gp)==graph_raw_sha,'external graph source pin differs');graph=decode(gp.read_bytes())
    old=manifest['old_graph_sha256'];need(digest(graph)==old,'external immutable graph content differs')
    root,key=manifest['root'],manifest['op_key'];need(type(root)is type(key)is str and root and key and len(root)<=512 and len(key)<=512,'invalid explicit root/key identity')
    def frozen(field,name):
        x=manifest[field];need(set(x)=={'file','sha256'}and x['file']==name,'invalid snapshot locator')
        f=directory/name;need(rawsha(f)==x['sha256'],'snapshot bytes differ: '+field);return f
    jp=frozen('journal','journal.sqlite');pp=frozen('provider','provider.sqlite')
    need(not jp.samefile(pp),'journal and independent provider must be distinct actual snapshot files')
    j=connect(jp);p=connect(pp)
    report={'schema':'bind.actual-durable-claim-v1','profile':manifest['profile'],'stage':manifest['stage'],'snapshot_manifest_sha256':manifest_sha,'journal_sha256':manifest['journal']['sha256'],'provider_sha256':manifest['provider']['sha256'],
            'worker_sha256':WORKER_SHA,'oracle_sha256':manifest['oracle_sha256'],
            'root':root,'op_key':key,'operation_graph_sha256':old,'scope':'read-only finite observation of pinned self-contained local synthetic snapshots; no cryptographic remote authority or guessed missing effect'}
    try:
        r=only(rows(j,'SELECT * FROM roots WHERE id=?',(root,)),'expected actual root')
        need(r['version']==old,'root version differs from pinned operation graph')
        meta={x['k']:x['v']for x in rows(j,"SELECT k,v FROM metadata WHERE k IN ('head','now')")}
        now=int(meta['now']);need(now>=0 and str(now)==meta['now'],'invalid durable clock')
        versions=rows(j,'SELECT id,graph,snapshot,content_hash FROM versions ORDER BY id')
        known=[x for x in versions if x['id']==old]
        if known:
            v=only(known,'ambiguous stored immutable graph')
            need(v['snapshot']is None and v['content_hash']==old and digest(decode(v['graph']))==old and canon(decode(v['graph']))==canon(graph),'stored pinned graph differs')
        elif r['state']is not None:raise Error('active root missing pinned version')
        report.update(virtual_time=now,head_version=meta.get('head'),stored_version_ids=[v['id']for v in versions],
              old_version_retained=bool(known),version_scope='persisted verified graph'if known else 'archived source verified externally; old executable graph no longer retained in durable journal',
              root_state=None if r['state']is None else decode(r['state']),reconciliation=decode(r['reconcile']))
        contexts=rows(j,'SELECT * FROM contexts WHERE root=? ORDER BY created,token',(root,))
        for x in contexts:x['token']=decode(x['token']);x['parent']=decode(x['parent'])
        report['contexts']=contexts
        out=rows(j,'SELECT seq,root,time,name,value FROM outputs WHERE root=? ORDER BY seq',(root,))
        for x in out:x['value']=decode(x['value'])
        report['outputs']=out
        operation=rows(j,'SELECT * FROM operations WHERE root=? AND op_key=?',(root,key))
        if not operation:
            # No registered operation is not an assertion nothing happened
            # externally. Scope: only captured local protocol.
            report.update(claim_state='not_registered',local_operation_status=None,terminal_verified=False,reason='no registered local operation in this snapshot',intents=[],receipts=[],provider_requests=[],provider_effects=[])
            return report
        op=only(operation,'duplicate local operation');need(op['version']==old and op['status']in ('unknown','confirmed','failed','conflict'),'invalid operation version or status')
        if op['status'] in ('unknown','conflict'):need(bool(known),'unresolved operation lost its pinned version')
        payload=decode(op['payload']);endpoint=op['endpoint']
        ids={};intents=rows(j,'SELECT * FROM intents WHERE root=? AND op_key=? ORDER BY created,id',(root,key))
        for x in intents:
            need(x['root']==root and x['op_key']==key and x['endpoint']==endpoint and canon(decode(x['payload']))==canon(payload),'registered intent identity/payload differs')
            need(x['id']not in ids,'duplicate intent identity')
            ids[x['id']]=x
        need(ids,'registered operation has no intent evidence')
        # Query only requests and effects whose exact intent identity belongs
        # to this operation. Equal keys across distinct root intents are not
        # silently attributed. Unknown external effects remain unknown.
        reqs=[];ef=[]
        for k,i in ids.items():
            q=rows(p,'SELECT * FROM requests WHERE id=?',(k,))
            if q:
                t=only(q,'duplicate provider intent identity')
                need(t['key']==key and t['endpoint']==endpoint and canon(decode(t['payload']))==canon(payload),'provider request identity conflict')
                reqs.append({**t,'payload':decode(t['payload'])})
            for t in rows(p,'SELECT * FROM effects WHERE request=?',(k,)):
                need(t['key']==key and canon(decode(t['payload']))==canon(payload),'provider effect identity conflict')
                ef.append({**t,'payload':decode(t['payload'])})
        reqs.sort(key=lambda x:(x['first_time'],x['id']));ef.sort(key=lambda x:x['seq'])
        provider_by={}
        for t in rows(p,'SELECT * FROM deliveries ORDER BY id'):
            e=decode(t['receipt'])
            if not isinstance(e,dict)or e.get('intent_id')not in ids:continue
            need(t['id']==e.get('delivery_id')and t['due']==e.get('due')and t['acked']in (0,1),'provider delivery identity differs')
            provider_by[t['id']]=(t,e)
        local=[];terminal=[];queued=[]
        for q in rows(j,'SELECT * FROM receipts WHERE root=? ORDER BY id',(root,)):
            # Do not read another operation's payload as this operation's.
            i=ids.get(q['intent'])
            if not i:continue
            raw=decode(q['envelope']);need(isinstance(raw,dict),'invalid raw local receipt')
            d=q['id'];provider=provider_by.get(d)
            identity_match=(raw.get('delivery_id')==d and raw.get('intent_id')==i['id']and raw.get('endpoint')==endpoint and raw.get('operation_key')==key and canon(raw.get('payload'))==canon(payload))
            provider_match=provider is not None and canon(provider[1])==canon(raw)
            inbox=rows(j,"SELECT * FROM inbox WHERE id=? AND source='receipt'",('receipt:'+d,))
            event=inbox[0]if len(inbox)==1 else None;auth=False;event_match=False
            if event:
                env=decode(event['payload'])
                if type(env)is dict:
                    auth=env.get('authorized')is True
                    rest={k:v for k,v in env.items()if k not in ('authorized','metadata')}
                    event_match=(event['root']==root and event['ctx']==i['ctx']and event['kind']==i['kind']and event['due']==raw.get('due')
                       and canon(env.get('metadata'))==canon(decode(i['meta'])) and canon(rest)==canon(raw))
                    if q['status']=='consumed':
                        event_match=event_match and event['status']=='consumed' and type(event['processed_at'])is int and event['due']<=event['processed_at']<=now
                    elif q['status']=='queued':event_match=event_match and event['status']=='pending' and event['processed_at']is None
                    else:event_match=False
            verified=identity_match and provider_match and auth and event_match and type(raw.get('terminal'))is bool and type(raw.get('success'))is bool
            item={'delivery_id':d,'intent_id':i['id'],'context':decode(i['ctx']),'known_receipt_id':raw.get('receipt_id'),'terminal':raw.get('terminal'),'success':raw.get('success'),
                'status':q['status'],'provider_exact_raw_match':provider_match,'registered_intent_exact_identity':identity_match,
                'journal_authorized':auth,'inbox_occurrence_exact':event_match,'provider_acked':None if provider is None else bool(provider[0]['acked']),
                'processed_at':None if event is None else event['processed_at'],'inbox_seq':None if event is None else event['seq'],'raw_envelope_sha256':digest(raw),
                'local_receipt_evidence':'corroborated'if verified else 'unknown_or_invalid'}
            local.append(item)
            if verified and raw['terminal']:
                rid=raw.get('receipt_id')
                # Distinct delivery IDs with no stable logical id are NOT
                # silently treated as one terminal result.
                logical=(rid if type(rid)is str and rid else 'delivery:'+d,raw['success'],digest(raw.get('result')))
                if q['status']=='consumed':terminal.append((logical,item))
                elif q['status']=='queued':queued.append(item)
        logical={q[0]for q in terminal};matching=[x for ident,x in terminal if x['known_receipt_id']==op['receipt_id'] and x['success']==(op['status']=='confirmed')]
        if op['status']=='conflict'or len(logical)>1:
            status='conflict';why='durable ledger reports conflict or independently observed consumed terminal identities differ; never choose one arbitrarily';terminal_ok=False
        elif op['status']in ('confirmed','failed'):
            terminal_ok=len(logical)==1 and bool(matching) and (op['status']=='failed'or type(op['receipt_id'])is str and bool(op['receipt_id']))
            status=('terminal_confirmed'if op['status']=='confirmed'else 'terminal_failed')if terminal_ok else 'unknown_unverified_terminal_claim'
            why='journal claim corroborated by consumed authorized terminal receipt and independent exact synthetic provider delivery'if terminal_ok else 'terminal journal label lacks matching authorized consumed provider receipt identity'
        elif queued:
            status='confirmation_queued';why='authorized terminal delivery is durably queued, not consumed/resolved';terminal_ok=False
        elif any(x['status']=='pending'for x in intents):
            status='dispatch_marker_pending';why='local pending mark is not proof the provider did nothing';terminal_ok=False
        else:
            status='outcome_unknown';why='no locally resolved matching terminal confirmation; timeout, closure, or missing response does not establish failure';terminal_ok=False
        report.update(claim_state=status,reason=why,local_operation_status=op['status'],terminal_verified=terminal_ok,
            operation_endpoint=endpoint,operation_payload_sha256=digest(payload),operation_receipt_id=op['receipt_id'],
            intents=[{'id':x['id'],'ctx':decode(x['ctx']),'status':x['status'],'created':x['created'],'local_live':x['local_live']}for x in intents],
            receipts=local,queued_terminal_receipts=len(queued),consumed_terminal_logical_identities=len(logical),
            terminal_witnesses=matching if terminal_ok else [],
            provider_requests=reqs,provider_effects=ef,provider_deliveries=[{'id':z['id'],'due':z['due'],'acked':z['acked'],'intent_id':e['intent_id'],'receipt_id':e.get('receipt_id'),'terminal':e.get('terminal'),'success':e.get('success')}for z,e in provider_by.values()],
            provider_effect_scope='only exact registered intent IDs; no absence or service-wide exactly-once claim')
        return report
    finally:
        j.close();p.close()
        need(rawsha(m)==manifest_sha and rawsha(jp)==manifest['journal']['sha256']and rawsha(pp)==manifest['provider']['sha256']and rawsha(gp)==graph_raw_sha,'snapshot/graph changed during read')

def options(p):
    p.add_argument('--snapshot-dir',type=pathlib.Path,required=True)
    p.add_argument('--manifest-sha256',required=True)
    p.add_argument('--graph',type=pathlib.Path,required=True)
    p.add_argument('--graph-raw-sha256',required=True)
    return p
def register(subs):
    return options(subs.add_parser('durable-claim',help='read-only exact archived local durable journal/provider claim; no execution or external effect'))
def invoke(a):
    try:
        x=observe(a.snapshot_dir,a.manifest_sha256,a.graph,a.graph_raw_sha256)
        return {'ok':True,'value':x},0
    except (Error,ValueError,KeyError,TypeError,sqlite3.Error,OSError)as e:
        return {'ok':False,'code':'E_DURABLE_EVIDENCE','error':str(e)},1
def main():
    p=options(argparse.ArgumentParser(description=__doc__))
    x,rc=invoke(p.parse_args());print(canon(x).decode());return rc
if __name__=='__main__':sys.exit(main())
