#!/usr/bin/env python3
"""Advanced structural text is read-only; exact unchanged roundtrip only."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
r=Path(sys.argv[1]).resolve();b=r/'bind-public-cli-release-v31-next/bind'
if not b.is_file():b=r/'bind-public-cli-release-v24-next/bind'
f=Path(__file__).resolve().parent;typed=f/'typed-exits/batch.json';loop=f.parent/'v28-tests/unified/cross-filter.json'
def go(*a,fail=None):
    p=subprocess.run([str(b),*map(str,a)],capture_output=True,text=True,timeout=90);x=json.loads(p.stdout)
    if fail:assert p.returncode and not x['ok'] and x['code']==fail,x
    else:assert not p.returncode and x['ok'],x
    return x
with tempfile.TemporaryDirectory(prefix='bind-v31-text-')as t:
    d=Path(t);v=go('text','view','--source',typed,'--definition','decide')
    assert 'Exits('in v['text'] and "exit_value('Invalid'"in v['text']
    s=go('text','view','--source',typed,'--definition','batch')
    assert 'match 'in s['text'] and 'case 'in s['text']
    l=go('text','view','--source',loop,'--definition','main')
    assert 'break'in l['text'] and 'continue'in l['text']
    full=go('text','view','--source',typed);p=d/'full.txt';p.write_text(full['text'])
    h=hashlib.sha256(typed.read_bytes()).hexdigest()
    z=go('text','roundtrip','--source',typed,'--text-file',p);assert z['canonical_bytes_identical']
    changed=full['text'].replace('qty <= 0','qty < 0');assert changed!=full['text'];p.write_text(changed)
    go('text','roundtrip','--source',typed,'--text-file',p,fail='E_EDIT');assert hashlib.sha256(typed.read_bytes()).hexdigest()==h
    print(json.dumps({'ok':True,'typed_exit_view_bytes':v['statistics']['view_bytes'],'match_view_bytes':s['statistics']['view_bytes'],'loop_view_bytes':l['statistics']['view_bytes'],'exact_unchanged_roundtrip':True,'modified_text_refused':'E_EDIT','scope':'advanced structures read-only projection; no Python or second authority'},sort_keys=True))
