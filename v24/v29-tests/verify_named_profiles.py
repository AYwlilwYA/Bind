#!/usr/bin/env python3
"""Actual installed V29 exact named profiles, old default and fail-closed conflicts."""
import json,subprocess,sys,tempfile
from pathlib import Path
r=Path(sys.argv[1]).resolve();b=r/'bind-public-cli-release-v29-next/bind'
if not b.is_file():b=r/'bind-public-cli-release-v24-next/bind'
f=Path(__file__).resolve().parent
advanced=f.parent/'v28-tests/unified/cross-filter.json'
persistent=f/'persistent-map/update-batch.json'
def go(*a,fail=None):
    q=subprocess.run([str(b),*map(str,a)],capture_output=True,text=True,timeout=120)
    x=json.loads(q.stdout)
    if fail:assert q.returncode and not x['ok'] and x['code']==fail,x
    else:assert not q.returncode and x['ok'],x
    return x
cases=[('pure-advanced-v30',advanced,{'rows':[{'sku':'A','stock':1,'debug':'d'},{'sku':'B','stock':9,'debug':'e'}],'minimum':2,'limit':1}, {'count':1,'first':'B','qty':9,'scanned':2,'natural':False},89),
       ('pure-persistent-v31',persistent,{'stock':{'k0':9,'k1':1},'key':'k0','rounds':3,'insert_key':'new'},{'old_value':9,'new_value':12,'old_count':2,'final_count':2,'insert_value':42,'original_unchanged':True,'removed':True},94)]
with tempfile.TemporaryDirectory(prefix='bind-v29-named-') as t:
    d=Path(t);rows=[]
    for name,source,inputs,expected,steps in cases:
        args=json.dumps(inputs);flags=['--source',source,'--language-profile',name]
        c=go('check',*flags);v=go('run',*flags,'--args',args)['core']
        out=d/(name+'.elf');e=go('compile',*flags,'--output',out)
        n=json.loads(subprocess.check_output([str(out),'--args',args],text=True))
        assert n['value']==v['value']==expected and n['steps']==v['steps']==steps
        assert n['checked_ir_sha256']==v['checked_ir_sha256']==c['core']['checked_ir_sha256']==e['checked_ir_sha256']
        assert n['native_regions']>0
        bad=d/'legacy.elf';go('compile',*flags,'--target','i386','--output',bad,fail='E_TARGET_UNSUPPORTED');assert not bad.exists()
        go('check',*flags,'--core',out,fail='E_INPUT')
        rows.append({'profile':name,'value':expected,'steps':steps,'regions':n['native_regions']})
    old=f.parent/'docs/examples/add.bind.json'
    o=go('run','--source',old,'--args','{"x":3,"y":4}')
    assert o['core']['value']==7 and o['engine']['sha256']=='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
    print(json.dumps({'ok':True,'profiles':rows,'old_default_result':7,'invalid_conflicts_denied':True,'scope':'actual exact named VM/independent checked IR and native, not rebuilt-source substitute'},sort_keys=True))
