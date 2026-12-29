#!/usr/bin/env python3
"""Source-preview integration smoke without weakening optional exact-kit pins."""
import argparse,hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent
CLI=ROOT/'bind-public-cli-release-v24-next/bind'
FIX=ROOT/'v28-tests/unified'
def run(*a,fail=None):
    p=subprocess.run([str(CLI),*map(str,a)],capture_output=True,text=True,timeout=120)
    r=json.loads(p.stdout)
    if fail:assert p.returncode and r['code']==fail and not r['ok'],r
    else:assert not p.returncode and r['ok'],r
    return r
def main():
    p=argparse.ArgumentParser();p.add_argument('--unified-core',type=Path,required=True);args=p.parse_args()
    core=args.unified_core.resolve()
    digest=hashlib.sha256(core.read_bytes()).hexdigest()
    flags=['--core',core,'--core-sha256',digest]
    inputs={'rows':[{'sku':'A','stock':1,'debug':'d'},{'sku':'B','stock':9,'debug':'e'}],'minimum':2,'limit':1}
    r=run('run','--source',FIX/'cross-filter.json','--args',json.dumps(inputs),*flags)
    assert r['core']['value']=={'count':1,'first':'B','qty':9,'scanned':2,'natural':False}
    assert r['core']['steps']==89 and r['core']['independent_transport_verified']
    for f in ('cross-filter-typo.json','cross-filter-removed.json'):run('check','--source',FIX/f,*flags,fail='E_TYPE')
    assert run('run','--source',FIX/'empty-get-fatal.json',*flags,fail='E_BOUNDS')['core']['steps']==7
    a=run('run','--source',FIX/'empty-get-attempt.json',*flags)
    assert a['core']['steps']==4
    print(json.dumps({'ok':True,'actual_core_sha256':digest,'cross_filter':r['core']['value'],'steps':89,'source_static_field_negatives':2,'terminal_empty_get':'E_BOUNDS','attempt_empty_get':a['core']['value'],'scope':'source build interpreter; independent loader admission; not exact historical native kit'},sort_keys=True))
if __name__=='__main__':main()
