#!/usr/bin/env python3
"""Fresh beginner NodeID add, actual signature Studio DOM/HTTP, no tokens exported."""
import json,sqlite3,subprocess,sys,tempfile,threading
from html.parser import HTMLParser
from urllib.request import urlopen
from pathlib import Path
r=Path(sys.argv[1]).resolve();cli=r/'bind-public-cli-release-v31-next'
if not cli.is_dir():cli=r/'bind-public-cli-release-v24-next'
sys.path.insert(0,str(cli))
import studio
def go(*a):
    p=subprocess.run([str(cli/'bind'),*map(str,a)],capture_output=True,text=True,timeout=120);x=json.loads(p.stdout);assert not p.returncode and x['ok'],x;return x
def rows(db):
    with sqlite3.connect(db)as c:return {t:c.execute('SELECT * FROM '+t+' ORDER BY 1').fetchall()for t in ('head','history','approved')}
class IDs(HTMLParser):
    def __init__(self):super().__init__();self.ids={}
    def handle_starttag(self,t,a):
        for k,v in a:
            if k=='id':assert v not in self.ids;self.ids[v]=t
with tempfile.TemporaryDirectory(prefix='bind-v31-newbie-signature-')as t:
    d=Path(t)/'demo';go('new-project','--template','add','--directory',d,'--demo-policy','add-three-cases-v1','--edit-profile','node-edit-v1')
    ws=d/'workspace.json';db=d/'project.sqlite';before=rows(db)
    s=studio.make_server(studio.parser().parse_args(['--workspace',str(ws),'--allow-run','--allow-commit','--port','0']))
    th=threading.Thread(target=s.serve_forever,daemon=True);th.start()
    try:
        ids=IDs();ids.feed(urlopen(s.origin).read().decode())
        p=subprocess.run(['node',str(Path(__file__).with_name('dom.js')),s.origin,json.dumps(ids.ids),'derived'],capture_output=True,text=True,timeout=180)
        assert not p.returncode,(p.stdout,p.stderr);x=json.loads(p.stdout)
    finally:s.shutdown();s.server_close();th.join()
    after=rows(db);assert before['approved']==after['approved'] and len(after['history'])==len(before['history'])+1
    assert go('run','--workspace',ws,'--args','{"a":2,"b":3}')['core']['value']==5
    print(json.dumps({**x,'approved_unchanged':True,'actual_value':5},sort_keys=True))
