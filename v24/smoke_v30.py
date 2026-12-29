#!/usr/bin/env python3
"""Rebuild persistent List/Record source; compare old V31 semantics explicitly."""
import argparse,hashlib,json,subprocess,tempfile
from pathlib import Path
R=Path(__file__).resolve().parent;B=R/'bind-public-cli-release-v24-next/bind';F=R/'v30-tests/collections'
def go(core,f,args=None,fail=None):
    digest=hashlib.sha256(core.read_bytes()).hexdigest()
    a=[str(B),'run' if args is not None else 'check','--source',str(F/f),'--core',str(core),'--core-sha256',digest]
    with tempfile.TemporaryDirectory(prefix='bind-v30-source-test-') as t:
        if args is not None:
            p=Path(t)/'args.json';p.write_text(json.dumps(args));a+=['--args-file',str(p)]
        q=subprocess.run(a,capture_output=True,text=True,timeout=120);x=json.loads(q.stdout)
    if fail:assert q.returncode and not x['ok'] and x['code']==fail,x
    else:assert not q.returncode and x['ok'],x
    return x
def main():
    p=argparse.ArgumentParser();p.add_argument('--collections-core',type=Path,required=True);p.add_argument('--old-map-core',type=Path);a=p.parse_args();c=a.collections_core.resolve()
    cases=[
      ('list-batch.json',{'data':list(range(10000)),'index':5000,'rounds':300},{'first':1,'last':123,'length':10000,'new':5300,'old':5000,'old_len':10000},5443),
      ('record-batch-16.json',{'rec':{f'f{i:07}':i for i in range(16)},'rounds':3},{'added':'text','is_record':True,'length':16,'new':11,'old':8,'old_field':0,'old_len':16,'removed':True},None),
      ('list-range.json',{'data':[0,1,2,3,4],'lo':1,'hi':4},{'cut':[1,2,3],'new':[1,2,3,99],'old':[0,1,2,3,4]},None)]
    out=[]
    for f,args,expected,steps in cases:
        x=go(c,f,args)['core'];assert x['value']==expected and x['independent_transport_verified'],x
        if steps is not None:assert x['steps']==steps
        if a.old_map_core:
            y=go(a.old_map_core.resolve(),f,args)['core']
            assert y['value']==x['value'] and y['steps']==x['steps'] and y['checked_ir_sha256']==x['checked_ir_sha256']
        out.append({'fixture':f,'value':x['value'],'steps':x['steps']})
    for f,args,err in [('list-wrong-type.json',None,'E_TYPE'),('record-removed-field.json',None,'E_TYPE'),('list-bounds.json',{'data':[1,2]},'E_BOUNDS')]:go(c,f,args,fail=err)
    print(json.dumps({'ok':True,'source_core_sha256':hashlib.sha256(c.read_bytes()).hexdigest(),'cases':out,'prior_comparison':bool(a.old_map_core),'negatives':['E_TYPE','E_TYPE','E_BOUNDS'],'scope':'actual independent source build; exact historical native remains a separate profile'},sort_keys=True))
if __name__=='__main__':main()
