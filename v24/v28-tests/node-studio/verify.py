#!/usr/bin/env python3
"""Synthetic actual HTTP/DOM NodeID regression against installed exact kit."""
import hashlib,json,re,sqlite3,subprocess,sys,tempfile,threading
from pathlib import Path
R=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve()
cli=root/'bind-public-cli-release-v28-next'
if not cli.is_dir():cli=root/'bind-public-cli-release-v24-next'
sys.path.insert(0,str(cli))
import studio
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def rows(db):
    with sqlite3.connect(db) as c:return {t:c.execute('SELECT * FROM '+t+' ORDER BY 1').fetchall() for t in ('head','history','approved')}
with tempfile.TemporaryDirectory(prefix='bind-v28-node-studio-') as tmp:
    d=Path(tmp);ws=d/'workspace.json';db=d/'program.sqlite'
    policy=R/'order.policy.json'
    digest=hashlib.sha256(canon(json.loads(policy.read_text()))).hexdigest()
    core=root/'bind-v30-unified-core/bind-core-unified'
    core_sha=hashlib.sha256(core.read_bytes()).hexdigest()
    assert core_sha=='626cea87e5b4e6993f08cc2ea5333e09c0e456908c582dc85ceea7b965cef72c'
    p=subprocess.run([str(cli/'bind'),'init','--core',str(core),'--core-sha256',core_sha,'--source',str(R/'order.source.json'),'--policy',str(policy),'--approved-spec-sha256',digest,'--workspace',str(ws),'--database',str(db),'--edit-profile','node-edit-v1'],capture_output=True,text=True,check=True)
    assert json.loads(p.stdout)['ok']
    before=rows(db)
    s=studio.make_server(studio.parser().parse_args(['--workspace',str(ws),'--allow-run','--allow-commit','--allow-note-edit']))
    threading.Thread(target=s.serve_forever,daemon=True).start()
    try:
        ids={m[1]:m[0] for m in re.findall(r'<([a-z][a-z0-9]*)[^>]*?\bid="([^"]+)"',(cli/'static/index.html').read_text())}
        p=subprocess.run(['node',str(R/'dom_node.js'),s.origin,json.dumps(ids)],capture_output=True,text=True,timeout=180)
        assert not p.returncode,(p.stdout,p.stderr)
        x=json.loads(p.stdout)
    finally:s.shutdown();s.server_close()
    after=rows(db);assert before['approved']==after['approved'] and len(after['history'])==len(before['history'])+4
    print(json.dumps({k:x[k] for k in ('ok','requests','revision','old_id','inserted_retired_id','gate_cases','scope')}|{'approved_unchanged':True},sort_keys=True))
