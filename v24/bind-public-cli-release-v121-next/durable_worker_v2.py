"""Separate host-selected local synthetic checked-v2 worker. No migration,
ordinary execution change, cross-provider retry safety or independent policy approval.
Observe corroborates actual archive rows; it never sends commands to the worker.
"""
from pathlib import Path
from durable_worker import (ROOT, CORE_SHA, PROVIDER, MAX_DB, MAX_REPORT, Error,
                            need, sha, json_exact, pinned, catalog,
                            open_db, rows, equal_rows, run)
WORKER=ROOT/'bind-durable-checked-v2-runtime-kit/bin/bind-durable-worker-v2'
WORKER_SHA='ffd61069b902adb87f66d0e5a2cddf1a5e739478ca79931470da7ee5cc7e0e3e'
PROFILE='bind.durable.checked-v2'

def rowmap(xs,key):
    m={x[key]:x for x in xs}
    need(len(xs)==len(m),'E_DURABLE_EVIDENCE','duplicate persisted identity')
    return m

def observe(a):
    d=a.snapshot_dir.resolve();mp=d/'manifest.json';m=json_exact(pinned(mp,a.manifest_sha256,65536))
    need(m.get('schema')=='bind.durable.checked-v2-observation-v1' and m.get('worker_sha256')==WORKER_SHA and m.get('catalog_sha256')==a.catalog_sha256,
         'E_DURABLE_EVIDENCE','exact checked-v2 archive profile and worker required')
    _,cat=catalog(a.catalog,a.catalog_sha256);versions={}
    for row in cat['versions']:
        v=row['version']
        need(row['id']==sha(v) and row['id']not in versions and v['compiler_sha256']==CORE_SHA,'E_DURABLE_EVIDENCE','catalog version identity differs')
        versions[row['id']]=v
    designated=versions[m['program_version']]
    need(designated['checked_ir_sha256']==m['checked_ir_sha256'] and designated['goal_pin']==m['runtime_goal_pin'],'E_DURABLE_EVIDENCE','exact archived runtime program/goal pin differs')
    rp=d/'report.json';r=json_exact(pinned(rp,m['report_sha256'],MAX_REPORT))
    need(r.get('ok') is True and r.get('profile')==PROFILE and r.get('provider')==PROVIDER and r.get('catalog_sha256')==a.catalog_sha256 and 2<=len(r['results'])<=257,'E_DURABLE_EVIDENCE','expected archived root report(s) + one provider observation')
    vrs=r['results'][:-1];pr=r['results'][-1]
    need(len({v['root']['id']for v in vrs})==len(vrs),'E_DURABLE_EVIDENCE','duplicate root report')
    jp=d/'journal.sqlite';pp=d/'provider.sqlite';need(not jp.samefile(pp),'E_DURABLE_EVIDENCE','independent physical backups required')
    j=open_db(jp,m['journal_sha256'])
    try:
        p=open_db(pp,m['provider_sha256'])
        try:
            meta={x['k']:x['v']for x in rows(j,'SELECT * FROM metadata')}
            settings={x['key']:x['value']for x in rows(p,'SELECT * FROM settings')}
            need(meta['profile']==settings['durable_profile']==PROFILE and meta['pair_instance']==settings['pair_instance'] and int(meta['now'])==r['now'],'E_DURABLE_EVIDENCE','actual pair profile/clock differs')
            req=rowmap(rows(p,'SELECT * FROM requests',decode=('payload',)),'id')
            equal_rows(list(req.values()),pr['requests'],('id',),'provider request')
            delivs=rowmap(rows(p,'SELECT * FROM deliveries',decode=('receipt',)),'id')
            equal_rows(list(delivs.values()),pr['receipts'],('id',),'provider delivery')
            equal_rows(rows(p,'SELECT * FROM leases'),pr['leases'],('request',),'provider lease')
            effects=rows(p,'SELECT * FROM effects ORDER BY seq',decode=('payload',))
            need([{'amount':e['amount'],'key':e['key'],'request':e['request'],'receipt':e['seq']}for e in effects]==pr['debits'] and int(settings['opening'])-sum(e['amount']for e in effects)==pr['balance'],'E_DURABLE_EVIDENCE','provider effects/balance differ')
            published=rows(j,'SELECT * FROM published_versions',decode=('goal_pin',))
            for t in published:
                v=versions[t['id']]
                need(t['checked_ir_sha256']==v['checked_ir_sha256'] and t['goal_pin']==v['goal_pin'] and t['source_sha256']==v['source_sha256'],'E_DURABLE_EVIDENCE','actual published version differs from catalog')
            seen=[]
            for v in vrs:
                root=v['root']['id']
                need(v['profile']==PROFILE and v['catalog_sha256']==a.catalog_sha256 and v['now']==r['now'],'E_DURABLE_EVIDENCE','root observation scope differs')
                need(rows(j,'SELECT * FROM roots WHERE id=?',(root,),('state','reconcile'))==[v['root']],'E_DURABLE_EVIDENCE','root backup differs')
                equal_rows(published,v['published_versions'],('id',),'published versions')
                acts=rowmap(rows(j,'SELECT * FROM activation_receipts WHERE root=?',(root,),('goal_pin',)),'event_id')
                equal_rows(list(acts.values()),v['activation_receipts'],('event_id',),'activation receipt')
                for act in acts.values():
                    cv=versions[act['version']];need(act['checked_ir_sha256']==cv['checked_ir_sha256'] and act['goal_pin']==cv['goal_pin'],'E_DURABLE_EVIDENCE','activation version / GoalPin differs')
                events=rowmap(rows(j,'SELECT * FROM inbox WHERE root=?',(root,),('ctx','payload')),'id')
                equal_rows(list(events.values()),v['events'],('id',),'actual inbox event')
                intents=rowmap(rows(j,'SELECT * FROM intents WHERE root=?',(root,),('ctx','meta','payload')),'id')
                equal_rows(list(intents.values()),v['intents'],('id',),'intents')
                origins=rows(j,'SELECT * FROM intent_origins WHERE root=?',(root,))
                equal_rows(origins,v['intent_origins'],('intent',),'intent origin')
                attempts=rows(j,'SELECT a.* FROM dispatch_attempts a JOIN intents i ON i.id=a.intent WHERE i.root=?',(root,))
                equal_rows(attempts,v['dispatch_attempts'],('seq',),'dispatch attempts')
                ar=rowmap(attempts,'seq')
                for o in origins:
                    need(o['intent'] in intents and o['event_id']in acts and acts[o['event_id']]['version']==o['version'],'E_DURABLE_EVIDENCE','intent actual origin missing')
                for at in attempts:
                    if at['status']=='blocked_unsent':
                        if at['blocking_attempt'] is not None:
                            prior=ar[at['blocking_attempt']]
                            need(prior['seq'] < at['seq'] and intents[prior['intent']]['op_key']==intents[at['intent']]['op_key'],'E_DURABLE_EVIDENCE','blocking transport origin not same operation')
                        need(at['intent'] not in req,'E_DURABLE_EVIDENCE','blocked unsent had actual provider request')
                ops=rows(j,'SELECT * FROM operations WHERE root=?',(root,),('payload',))
                equal_rows(ops,v['operations'],('root','op_key'),'operation')
                rec=rowmap(rows(j,'SELECT * FROM receipts WHERE root=?',(root,),('envelope',)),'id')
                equal_rows(list(rec.values()),v['receipts'],('id',),'receipt')
                claims=rowmap(rows(j,'SELECT * FROM terminal_claims WHERE root=?',(root,),('identity','assertion')),'delivery_id')
                equal_rows(list(claims.values()),v['terminal_claims'],('delivery_id',),'terminal claims')
                resolution=rows(j,'SELECT * FROM operation_resolutions WHERE root=?',(root,))
                equal_rows(resolution,v['operation_resolutions'],('event_id','command_ordinal'),'operation resolution origins')
                for z in resolution:
                    identity=z['delivery_id'];act=acts[z['event_id']];env=rec[identity]['envelope'];event=events[z['event_id']]['payload'];intent=intents[env['intent_id']]
                    need(z['version']==act['version'] and z['event_id']=='receipt:'+identity and event['authorized'] is True and event['terminal'] is True and event['delivery_id']==identity and z['receipt_id']==env['receipt_id'] and rec[identity]['status']=='consumed' and delivs[identity]['receipt']==env and claims[identity]['op_key']==z['op_key']==env['operation_key']==intent['op_key'] and env['endpoint']==intent['endpoint'] and env['payload']==intent['payload'],'E_DURABLE_EVIDENCE','actual terminal identity/cause differs')
                out=rows(j,'SELECT seq,root,time,name,value FROM outputs WHERE root=? ORDER BY seq',(root,),('value',))
                need([{k:x[k]for k in ('time','name','value')}for x in out]==v['outputs'],'E_DURABLE_EVIDENCE','output sequence differs')
                output_origins=rowmap(rows(j,'SELECT * FROM output_origins WHERE root=?',(root,)),'seq')
                equal_rows(list(output_origins.values()),v['output_origins'],('seq',),'output origin')
                need(set(output_origins)=={x['seq']for x in out} and all(o['event_id'] in acts for o in output_origins.values()),'E_DURABLE_EVIDENCE','actual output origin missing')
                seen.append({'root':root,'operations':ops,'actual_ordered_outputs':[{'output':x,'origin':output_origins[x['seq']]}for x in out],'intent_origins':origins,'dispatch_attempts':attempts,'operation_resolutions':resolution,'receipts':list(rec.values())})
            return {'ok':True,'value':{'schema':'bind.durable.checked-v2-archived-observation-v1','profile':PROFILE,'scope':'exact archived local synthetic pair and selected report rows; no rerun, no remote result, no new user approval or independent policy decision','manifest_sha256':a.manifest_sha256,'catalog_sha256':a.catalog_sha256,'worker_sha256':WORKER_SHA,'core_sha256':CORE_SHA,'runtime_goal_pin':m['runtime_goal_pin'],'independent_goal_pin_manifest_only':m['independent_goal_pin'],'actual_roots':seen,'actual_provider':pr,'report':r,'all_business_semantics_proven':False}},0
        finally:p.close()
    finally:
        j.close()
        for path,digest,limit in ((mp,a.manifest_sha256,65536),(rp,m['report_sha256'],MAX_REPORT),(jp,m['journal_sha256'],MAX_DB),(pp,m['provider_sha256'],MAX_DB),(a.catalog,a.catalog_sha256,8*1024*1024)):pinned(path,digest,limit)

def invoke(a):
    return run(a,worker=WORKER,worker_sha=WORKER_SHA,profile=PROFILE) if a.durable_action=='run' else observe(a)
