#!/usr/bin/env python3
"""Document a known V31 typed-exit alternate regression; not a fix or acceptance test."""
import json,subprocess,sys,tempfile
from pathlib import Path
r=Path(sys.argv[1]).resolve();b=r/'bind-public-cli-release-v31-next/bind'
if not b.is_file():b=r/'bind-public-cli-release-v24-next/bind'
f=Path(__file__).resolve().parent
lib=f.parent/'v19-stdlib-json/generated'
if not (lib/'Bind.Std@9.json').is_file():lib=r/'v19-stdlib-json/generated'
core=r/'bind-v33-typed-exits/bind-core-typed-exits'
def invoke(*args):
    p=subprocess.run([str(b),*map(str,args)],capture_output=True,text=True,timeout=120)
    return p.returncode,json.loads(p.stdout)
with tempfile.TemporaryDirectory(prefix='bind-v31-mapdiff-regression-')as t:
    lock=Path(t)/'lock.json';pkg=f/'mapdiff-probe.json'
    rc,x=invoke('package-lock','--package',pkg,'--package-entry','main','--library-dir',lib,'--output',lock);assert not rc and x['ok']
    args=['run','--package',pkg,'--package-entry','main','--library-dir',lib,'--library-lock',lock,'--args','{"before":{"A":1},"after":{"A":2,"B":3}}']
    rc,old=invoke(*args);assert not rc and old['ok'] and [r['change']['case']for r in old['core']['value']['rows']]==['Modified','Added']
    assert old['engine']['sha256']=='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
    rc,new=invoke(*args,'--core',core,'--core-sha256','6f6735d00c0423e9ef81f1e1a275c0e05e773a4ffa88be1cff62bdbc8bdc89d3')
    assert rc and not new['ok'] and new['code']=='E_IR' and new['core']['path']=='Bind.Std@9::map.diff'
    print(json.dumps({'known_regression_reproduced':True,'old_default_actual':['Modified','Added'],'typed_exits_alternate_error':'E_IR','path':'Bind.Std@9::map.diff','diagnostic':new['error'],'fixed':False,'scope':'reproduce known failure; no weaker admission or silent fallback'},sort_keys=True))
