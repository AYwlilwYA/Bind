#!/usr/bin/env python3
"""Separate-process authenticated local derived graph index, no cached key/data shipped."""
import json,sqlite3,subprocess,sys,tempfile
from pathlib import Path
r=Path(sys.argv[1]).resolve();cli=r/'bind-public-cli-release-v29-next'
if not cli.is_dir():cli=r/'bind-public-cli-release-v24-next'
source=Path(__file__).resolve().parents[2]/'docs/examples/add.bind.json'
index=cli/'graph_index.py'
def go(*a,fail=None):
    p=subprocess.run([sys.executable,str(index),*map(str,a)],capture_output=True,text=True,timeout=120)
    x=json.loads(p.stdout)
    if fail:assert p.returncode and not x['ok'] and x['code']==fail,x
    else:assert not p.returncode and x['ok'],x
    return x
with tempfile.TemporaryDirectory(prefix='bind-v29-index-test-') as t:
    d=Path(t);cache=d/'private-cache';pin=d/'pin.json';badpin=d/'wrong-pin.json'
    b=go('build','--source',source,'--cache-dir',cache)
    pin.write_text(json.dumps(b['program']))
    request=json.dumps({'relation':'incoming','select':'add','max_bytes':4096})
    cmd=['query','--cache-dir',cache,'--pin',pin,'--request',request]
    x=go(*cmd)['query']
    assert x['total']==1 and x['rows'][0]['reference']['owner']=='main' and x['rows'][0]['reference']['target']=='add'
    assert x['metrics']['source_bytes_read']==0 and x['metrics']['semantic_full_scans']==0
    assert x['freshness']=='exact_explicit_cached_pin_only_current_head_not_checked'
    wrong={**b['program'],'revision':'sha256:'+'0'*64,'source_sha256':'0'*64};badpin.write_text(json.dumps(wrong))
    go('query','--cache-dir',cache,'--pin',badpin,'--request',request,fail='E_CACHE_MISS')
    # Deliberately corrupt only a disposable index database. Never modify program
    # input or an existing accepted workspace/key. Missing signed manifest must fail.
    db=next(cache.glob('*.sqlite'))
    with sqlite3.connect(db) as c:c.execute("DELETE FROM records WHERE kind='manifest'")
    go(*cmd,fail='E_CACHE')
    print(json.dumps({'ok':True,'actual_explicit_edges':1,'warm_source_bytes':0,'warm_full_scans':0,'wrong_pin':'E_CACHE_MISS','corrupt_cache':'E_CACHE','scope':'disposable exact pinned projection; not runtime, current head or business proof'},sort_keys=True))
