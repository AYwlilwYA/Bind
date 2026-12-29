#!/usr/bin/env python3
"""Actual scoped cross-package signature migration with original synthetic stock policy."""
import hashlib,json,sqlite3,subprocess,sys,tempfile
from pathlib import Path
r=Path(sys.argv[1]).resolve();cli=r/'bind-public-cli-release-v29-next/bind'
if not cli.is_file():cli=r/'bind-public-cli-release-v24-next/bind'
f=Path(__file__).resolve().parent
canon=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def go(*a,fail=None):
    p=subprocess.run([str(cli),*map(str,a)],capture_output=True,text=True,timeout=180);x=json.loads(p.stdout)
    if fail:assert p.returncode and not x['ok'] and x['code']==fail,x
    else:assert not p.returncode and x['ok'],x
    return x
def state(db):
    with sqlite3.connect(db) as c:return {t:c.execute('SELECT * FROM '+t+' ORDER BY 1').fetchall()for t in ('head','history','approved')}
with tempfile.TemporaryDirectory(prefix='bind-v29-bundle-test-') as t:
    d=Path(t);ws=d/'ws.json';db=d/'db.sqlite';p1=d/'pin1.json';p2=d/'pin2.json'
    policy=f/'inventory.policy.json';h=hashlib.sha256(canon(json.loads(policy.read_text())).encode()).hexdigest()
    x=go('init','--source',f/'inventory.source.json','--policy',policy,'--approved-spec-sha256',h,'--workspace',ws,'--database',db,'--edit-profile','bundle-node-signature-v1','--editable-package','stock@1','--editable-package','orders@1')
    p1.write_text(canon(x['program']))
    before=state(db)
    def query(req,p=p1,fail=None):
        return go('query','--workspace',ws,'--pin',p,'--request',canon(req),fail=fail)
    def anchor(fid,p=p1):return query({'relation':'signature-anchor','definition_id':fid,'max_bytes':4096},p)
    def req(a,port='memo',value=7):return {'op':'add_port','definition_id':a['definition_id'],'expected_definition_sha':a['definition_sha256'],'port':port,'type':'i64','default_literal':value}
    def preview(z,p=p1,fail=None):return go('preview','--workspace',ws,'--pin',p,'--request',canon(z),fail=fail)
    def commit(z,p,token,fail=None):return go('commit','--workspace',ws,'--pin',p,'--request',canon(z),'--preview-token',token,fail=fail)
    locked=anchor('orders@1::Apply');assert locked['locked_caller_count']==2
    preview(req(locked),fail='E_READONLY');assert state(db)==before
    boundary=anchor('stock@1::Find');v=preview(req(boundary))['preview'];assert v['status']=='needs_reapproval' and v['preview_token'] is None
    target=anchor('stock@1::Move');assert target['inbound_static_calls']==2 and target['locked_caller_count']==0
    z=req(target);v=preview(z)['preview'];m=v['impact']['direct_call_migrations'];assert len(m)==2 and v['impact']['retired_node_ids']==[]
    assert all(x['after']==x['before']+['memo'] for x in m) and len({tuple(x['before']) for x in m})==2
    c=commit(z,p1,v['preview_token']);p2.write_text(canon(c['program']))
    after=state(db);assert after['approved']==before['approved'] and len(after['history'])==len(before['history'])+1
    for x in m:
        n=query({'relation':'node','node_id':x['call_node_id'],'max_bytes':8192},p2)['node']
        assert n['call']['ordered_port_ids']==x['after']
        y=query({'relation':'node','node_id':x['new_argument_value_node_id'],'max_bytes':8192},p2)['node']
        assert y['value']=={'op':'const','value':7}
    assert anchor('stock@1::Move',p2)['signature']['params']['memo']=='i64'
    print(json.dumps({'ok':True,'new_port':'memo','migrated_calls':len(m),'preserved_old_order':True,'actual_locked_callers_denied':'E_READONLY','approved_interface_requires_reapproval':True,'approved_row_unchanged':True,'revision':c['program']['revision'],'scope':'existing full Project compiler, gate and CAS with original synthetic stock policy'},sort_keys=True))
