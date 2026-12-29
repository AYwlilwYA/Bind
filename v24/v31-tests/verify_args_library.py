#!/usr/bin/env python3
"""Actual typed application args and rendered report, no ambient OS I/O."""
import json,shutil,subprocess,sys,tempfile
from pathlib import Path
r=Path(sys.argv[1]).resolve();b=r/'bind-public-cli-release-v31-next/bind'
if not b.is_file():b=r/'bind-public-cli-release-v24-next/bind'
rp=Path(__file__).resolve().parent.parent;f=rp/'bind-v35-stdlib-args'
with tempfile.TemporaryDirectory(prefix='bind-v31-args-lib-')as t:
    lib=Path(t)
    for p in (f/'library/Bind.Args@1.json',rp/'v19-stdlib-json/generated/Bind.Std@9.json'):
        if not p.is_file()and p.name=='Bind.Std@9.json':p=r/'bind-v35-stdlib-args/library/Bind.Std@9.json'
        shutil.copy2(p,lib/p.name)
    def run(args):
        p=subprocess.run([str(b),'run','--package',str(f/'fixtures/report-tool.json'),'--package-entry','render','--library-dir',str(lib),'--library-lock',str(f/'fixtures/library.lock.json'),'--args',json.dumps({'args':args,'data':[4,7,9]})],capture_output=True,text=True,timeout=120)
        x=json.loads(p.stdout);assert not p.returncode and x['ok'],x;return x['core']['value']
    x=run(['input.csv','--format=csv','--limit','2','--verbose','output.csv'])
    assert x['case']=='Report' and x['value']['content']=='index,value\n0,4\n1,7\n' and x['value']['rows']==2
    y=run(['input.csv','--unknown'])
    assert y['case']=='Error' or y['case']=='ArgsError',y
    print(json.dumps({'ok':True,'actual_report':x,'unknown_option':y,'scope':'ordinary typed application receives tokenized list and supplied data; labels do not open files'},sort_keys=True))
