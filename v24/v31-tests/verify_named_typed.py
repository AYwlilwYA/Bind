#!/usr/bin/env python3
"""Installed exact pure typed exit profile; real ELF, VM and independent checked identity."""
import json,subprocess,sys,tempfile
from pathlib import Path
r=Path(sys.argv[1]).resolve();b=r/'bind-public-cli-release-v31-next/bind'
if not b.is_file():b=r/'bind-public-cli-release-v24-next/bind'
f=Path(__file__).resolve().parent/'typed-exits'
def go(*a,fail=None):
    p=subprocess.run([str(b),*map(str,a)],capture_output=True,text=True,timeout=120);x=json.loads(p.stdout)
    if fail:assert p.returncode and not x['ok'] and x['code']==fail,x
    else:assert not p.returncode and x['ok'],x
    return x
inputs={'stock':{'A':5,'B':2},'requests':[{'sku':'A','qty':3},{'sku':'A','qty':3},{'sku':'X','qty':1},{'sku':'B','qty':0}]}
expected={'stock':{'type':{'map':'i64'},'entries':{'A':2,'B':2}},'results':[{'reason':'Reserved','sku':'A','qty':2},{'reason':'Insufficient','sku':'A','qty':2},{'reason':'Missing','sku':'X','qty':0},{'reason':'Invalid','sku':'B','qty':0}]}
with tempfile.TemporaryDirectory(prefix='bind-v31-named-')as t:
    d=Path(t);exe=d/'inventory.elf';flags=['--source',f/'batch.json','--language-profile','pure-typed-exits-v33']
    c=go('check',*flags);v=go('run',*flags,'--args',json.dumps(inputs))['core'];e=go('compile',*flags,'--output',exe)
    n=json.loads(subprocess.check_output([str(exe),'--args',json.dumps(inputs)],text=True))
    assert n['value']==v['value']==expected and n['steps']==v['steps']==256
    assert n['checked_ir_sha256']==c['core']['checked_ir_sha256']==v['checked_ir_sha256']==e['checked_ir_sha256'] and n['native_regions']>0
    wrong=d/'bad.elf';go('compile','--source',f/'added-exit-unhandled.json','--language-profile','pure-typed-exits-v33','--output',wrong,fail='E_MATCH');assert not wrong.exists()
    print(json.dumps({'ok':True,'profile':'pure-typed-exits-v33','same_vm_native_ir':True,'steps':256,'regions':n['native_regions'],'value':expected,'unhandled_new_exit':'E_MATCH','no_bad_elf':True},sort_keys=True))
