#!/usr/bin/env python3
"""Actual V30 exact named pure collections VM/native equality on synthetic inputs."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
r=Path(sys.argv[1]).resolve();b=r/'bind-public-cli-release-v30-next/bind'
if not b.is_file():b=r/'bind-public-cli-release-v24-next/bind'
f=Path(__file__).resolve().parent/'collections'
def go(*a,fail=None):
    q=subprocess.run([str(b),*map(str,a)],capture_output=True,text=True,timeout=120);x=json.loads(q.stdout)
    if fail:assert q.returncode and not x['ok'] and x['code']==fail,x
    else:assert not q.returncode and x['ok'],x
    return x
cases=[('list-batch.json',{'data':list(range(10000)),'index':5000,'rounds':300},{'first':1,'last':123,'length':10000,'new':5300,'old':5000,'old_len':10000},5443),
       ('record-batch-16.json',{'rec':{f'f{i:07}':i for i in range(16)},'rounds':3},{'added':'text','is_record':True,'length':16,'new':11,'old':8,'old_field':0,'old_len':16,'removed':True},95)]
with tempfile.TemporaryDirectory(prefix='bind-v30-named-') as t:
    d=Path(t);out=[]
    for name,inputs,expected,steps in cases:
        args=d/(name+'.args');args.write_text(json.dumps(inputs));flags=['--source',f/name,'--language-profile','pure-collections-v32']
        c=go('check',*flags);v=go('run',*flags,'--args-file',args)['core']
        elf=d/(name+'.elf');e=go('compile',*flags,'--output',elf)
        n=json.loads(subprocess.check_output([str(elf),'--args-file',str(args)],text=True))
        assert n['value']==v['value']==expected and n['steps']==v['steps']==steps and n['native_regions']>0
        assert n['checked_ir_sha256']==v['checked_ir_sha256']==e['checked_ir_sha256']==c['core']['checked_ir_sha256']
        out.append({'fixture':name,'value':expected,'steps':steps,'regions':n['native_regions']})
    bad=d/'wrong.elf';go('compile','--source',f/'list-wrong-type.json','--language-profile','pure-collections-v32','--output',bad,fail='E_TYPE');assert not bad.exists()
    print(json.dumps({'ok':True,'profile':'pure-collections-v32','cases':out,'wrong_type_no_elf':True,'scope':'exact installed V30 named profile, no new permission or old default switch'},sort_keys=True))
