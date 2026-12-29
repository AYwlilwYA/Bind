#!/usr/bin/env python3
"""Fresh accepted stable Node workspace + sparse index overlay, no cache artifacts shipped."""
import hashlib,json,sqlite3,subprocess,sys,tempfile
from pathlib import Path
r=Path(sys.argv[1]).resolve();cli=r/'bind-public-cli-release-v30-next'
if not cli.is_dir():cli=r/'bind-public-cli-release-v24-next'
def go(exe,*a,fail=None):
    cmd=[sys.executable,str(cli/exe),*map(str,a)] if exe.endswith('.py') else [str(cli/exe),*map(str,a)]
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=120);x=json.loads(p.stdout)
    if fail:assert p.returncode and not x['ok'] and x['code']==fail,x
    else:assert not p.returncode and x['ok'],x
    return x
with tempfile.TemporaryDirectory(prefix='bind-v30-sparse-test-') as t:
    d=Path(t);work=d/'demo';cache=d/'local-cache';cold=d/'full-cache'
    n=go('bind','new-project','--template','add','--directory',work,'--demo-policy','add-three-cases-v1','--edit-profile','node-edit-v1')
    p1=work/'program-pin.json';ws=work/'workspace.json';p2=work/'pin2.json'
    def build(pin,cache,base=None):
        return go('graph_index_v33.py','build','--workspace',ws,'--pin',pin,'--cache-dir',cache,*(['--base-pin',base]if base else []))
    b=build(p1,cache)
    old_files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in cache.glob('*.sqlite')}
    req=work/'demo-node-edit.json'
    p=go('bind','preview','--workspace',ws,'--pin',p1,'--request-file',req)['preview']
    c=go('bind','commit','--workspace',ws,'--pin',p1,'--request-file',req,'--preview-token',p['preview_token'])
    p2.write_text(json.dumps(c['program']))
    o=build(p2,cache,p1);full=build(p2,cold)
    assert o['storage_mode']=='authenticated_sparse_overlay' and o['chain_depth']==1 and o['inherited_records']>0 and o['semantic_definitions_walked']==1
    query=json.dumps({'relation':'incoming','select':'add','max_bytes':4096})
    def read(pin,cache,fail=None):return go('graph_index_v33.py','query','--cache-dir',cache,'--pin',pin,'--request',query,fail=fail)
    a=read(p2,cache)['query'];q=read(p2,cold)['query']
    assert a['rows']==q['rows'] and a['index_context_sha256']==q['index_context_sha256']
    assert a['metrics']['source_bytes_read']==0 and a['metrics']['semantic_full_scans']==0
    assert all(hashlib.sha256((cache/k).read_bytes()).hexdigest()==v for k,v in old_files.items())
    old=read(p1,cache)['query'];assert old['rows'][0]['reference']['target']=='add'
    # Remove an ancestor from this disposable cache only; no silent older fallback.
    (cache/next(iter(old_files))).unlink();read(p2,cache,fail='E_CACHE')
    print(json.dumps({'ok':True,'new_revision':c['program']['revision'],'changed_records':o['changed_records_written'],'inherited_records':o['inherited_records'],'one_definition_rewalk':True,'same_cold_rows_digest':True,'old_image_unchanged':True,'missing_ancestor':'E_CACHE','warm_source_reads':0,'scope':'local exact pinned index; no approval or current-head authority'},sort_keys=True))
