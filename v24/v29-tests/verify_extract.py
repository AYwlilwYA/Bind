#!/usr/bin/env python3
"""Actual local scalar function extraction preserving selected old stable NodeIDs."""
import hashlib,json,sqlite3,subprocess,sys,tempfile
from pathlib import Path
r=Path(sys.argv[1]).resolve();cli=r/'bind-public-cli-release-v29-next/bind'
if not cli.is_file():cli=r/'bind-public-cli-release-v24-next/bind'
f=Path(__file__).resolve().parent.parent/'v28-tests/node-studio'
core=r/'bind-v30-unified-core/bind-core-unified';digest=hashlib.sha256(core.read_bytes()).hexdigest()
assert digest=='626cea87e5b4e6993f08cc2ea5333e09c0e456908c582dc85ceea7b965cef72c'
canon=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def go(*a,fail=None):
    p=subprocess.run([str(cli),*map(str,a)],capture_output=True,text=True,timeout=120);x=json.loads(p.stdout)
    if fail:assert p.returncode and not x['ok'] and x['code']==fail,x
    else:assert not p.returncode and x['ok'],x
    return x
def state(db):
    with sqlite3.connect(db) as c:return {t:c.execute('SELECT * FROM '+t+' ORDER BY 1').fetchall()for t in ('head','history','approved')}
with tempfile.TemporaryDirectory(prefix='bind-v29-extract-test-') as t:
    d=Path(t);ws=d/'ws.json';db=d/'db.sqlite';p1=d/'pin1.json';p2=d/'pin2.json';policy=f/'order.policy.json'
    h=hashlib.sha256(canon(json.loads(policy.read_text())).encode()).hexdigest()
    x=go('init','--source',f/'order.source.json','--policy',policy,'--approved-spec-sha256',h,'--workspace',ws,'--database',db,'--core',core,'--core-sha256',digest,'--edit-profile','node-edit-v1')
    p1.write_text(canon(x['program']));before=state(db)
    def query(req,p=p1,hist=False):
        return go('query','--workspace',ws,'--pin',p,*(['--historical']if hist else []),'--request',canon(req))
    n=query({'relation':'node-list','definition_id':'main','max_bytes':65536})['nodes']
    get=lambda path:next(x for x in n if x['path']==path)
    req={'op':'extract_contiguous_pure_root_bindings_v1','definition_id':'main','block_id':get(['body'])['node_id'],'statements':[{'node_id':get(['body',i])['node_id'],'old_node_sha':get(['body',i])['node_sha']}for i in (3,4,5)],'new_definition_id':'shipping_quote','ports':[{'local':'net','type':'i64'},{'local':'qty','type':'i64'}],'result':{'local':'shipping','type':'i64'}}
    def prev(z,fail=None):return go('extract-function','preview','--workspace',ws,'--pin',p1,'--request',canon(z),fail=fail)
    prev({**req,'ports':req['ports'][:1]},fail='E_SCOPE');assert state(db)==before
    v=prev(req)
    c=go('extract-function','commit','--workspace',ws,'--pin',p1,'--request',canon(req),'--preview-token',v['preview']['preview_token'],'--candidate-sha256',v['candidate_source_sha256'])
    p2.write_text(canon(c['program']));ch=c['extraction']
    assert ch['preserved_node_count']==147 and len(ch['moved_node_ids'])==10 and len(ch['allocated_node_ids'])==7 and not ch['retired_node_ids']
    for i in ch['moved_node_ids']:
        q={'relation':'node','node_id':i}
        old=query(q,p1,True)['node'];new=query(q,p2)['node']
        assert old['definition_id']=='main' and new['definition_id']=='shipping_quote' and old['node_sha']==new['node_sha']
    after=state(db);assert after['approved']==before['approved'] and len(after['history'])==len(before['history'])+1
    for case in json.loads(policy.read_text())['cases']:
        v=go('run','--workspace',ws,'--pin',p2,'--args',canon(case['args']))
        assert v['core']['value']==case['expected']
    print(json.dumps({'ok':True,'old_nodes_preserved':147,'moved':10,'new':7,'retired':0,'missing_live_in':'E_SCOPE','gate_cases':3,'approved_unchanged':True,'revision':c['program']['revision'],'scope':'actual ordinary scalar extraction only'},sort_keys=True))
