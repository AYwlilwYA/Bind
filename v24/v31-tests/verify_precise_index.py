#!/usr/bin/env python3
"""Actual precise cached node/call read, same stable identity after accepted insertion."""
import json,subprocess,sys,tempfile
from pathlib import Path
r=Path(sys.argv[1]).resolve();cli=r/'bind-public-cli-release-v31-next'
if not cli.is_dir():cli=r/'bind-public-cli-release-v24-next'
def go(exe,*a,fail=None):
    cmd=[sys.executable,str(cli/exe),*map(str,a)] if exe.endswith('.py') else [str(cli/exe),*map(str,a)]
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=120);x=json.loads(p.stdout)
    if fail:assert p.returncode and not x['ok'] and x['code']==fail,x
    else:assert not p.returncode and x['ok'],x
    return x
with tempfile.TemporaryDirectory(prefix='bind-v31-local-index-') as t:
    d=Path(t);work=d/'demo';cache=d/'private-cache'
    go('bind','new-project','--template','add','--directory',work,'--demo-policy','add-three-cases-v1','--edit-profile','node-edit-v1')
    p1=work/'program-pin.json';ws=work/'workspace.json';p2=work/'pin2.json'
    def authority(pin,req,historical=False):return go('bind','query','--workspace',ws,'--pin',pin,*(['--historical']if historical else []),'--request',json.dumps(req))
    rows=authority(p1,{'relation':'node-list','definition_id':'main','max_bytes':4096})['nodes']
    call=next(x for x in rows if x['kind']=='expr' and x['path']==['body',0,'value']);i=call['node_id']
    def build(pin,base=None):return go('graph_index_v34.py','build','--workspace',ws,'--pin',pin,'--cache-dir',cache,*(['--base-pin',base]if base else []))
    def query(pin,req,fail=None):return go('graph_index_v34.py','query','--cache-dir',cache,'--pin',pin,'--request',json.dumps(req),fail=fail)
    build(p1);req={'relation':'node','node_id':i,'max_bytes':4096}
    a=authority(p1,req)['node'];x=query(p1,req)
    # The cached reply contains exact selected authority object, not a guessed alias.
    cached=x.get('node',x.get('value'))
    assert cached==a,(x,a)
    c=query(p1,{'relation':'call','node_id':i,'max_bytes':8192})
    assert c['query']['metrics']['source_bytes_read']==0 and c['query']['metrics']['semantic_full_scans']==0
    edit=work/'demo-node-edit.json';pv=go('bind','preview','--workspace',ws,'--pin',p1,'--request-file',edit)['preview']
    z=go('bind','commit','--workspace',ws,'--pin',p1,'--request-file',edit,'--preview-token',pv['preview_token'])
    p2.write_text(json.dumps(z['program']));build(p2,p1)
    shifted=authority(p2,req)['node'];q=query(p2,req);cached2=q.get('node',q.get('value'))
    assert cached2==shifted and shifted['node_id']==i and shifted['node_sha']==a['node_sha'] and shifted['path']==['body',1,'value']
    assert query(p1,req)['node']==a
    print(json.dumps({'ok':True,'stable_node_id':i,'original_path':a['path'],'new_path':shifted['path'],'same_exact_node_value':True,'warm_source_reads':0,'scope':'precise authenticated read only at exact pins; no permission or current-head proof'},sort_keys=True))
