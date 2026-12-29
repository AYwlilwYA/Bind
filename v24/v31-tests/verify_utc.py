#!/usr/bin/env python3
"""Real ordinary pure UTC local package; defined edge values and typed errors."""
import json,subprocess,sys
from pathlib import Path
r=Path(sys.argv[1]).resolve();b=r/'bind-public-cli-release-v31-next/bind'
if not b.is_file():b=r/'bind-public-cli-release-v24-next/bind'
f=Path(__file__).resolve().parent.parent/'bind-v34-stdlib-utc'
def call(n,a):
    p=subprocess.run([str(b),'run','--package',str(f/'fixtures'/n),'--package-entry','main','--library-dir',str(f/'library'),'--library-lock',str(f/'fixtures/library.lock.json'),'--args',json.dumps(a)],capture_output=True,text=True,timeout=120)
    x=json.loads(p.stdout);assert not p.returncode and x['ok'],x;return x['core']['value']
a=call('from_unix_seconds.json',{'seconds':-1})
assert a=={'case':'Ok','value':{'year':1969,'month':12,'day':31,'hour':23,'minute':59,'second':59}}
b1=call('parse_utc.json',{'text':'2023-02-29T12:00:00Z'});assert b1=={'case':'Error','value':{'case':'Field','value':{'field':'day','value':29}}}
c=call('parse_utc.json',{'text':'2024-02-29T12:00:00Z'});assert c['case']=='Ok' and c['value']['day']==29
print(json.dumps({'ok':True,'epoch_minus_one':a,'non_leap_invalid':b1,'leap_day':c,'scope':'pure UTC calendar, no time-zone/leap-second or host grants'},sort_keys=True))
