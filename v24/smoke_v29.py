#!/usr/bin/env python3
"""Independently rebuilt persistent Map, optional old source comparison."""
import argparse,hashlib,json,subprocess
from pathlib import Path
R=Path(__file__).resolve().parent;B=R/'bind-public-cli-release-v24-next/bind';F=R/'v29-tests/persistent-map'
def go(core,f,args=None,fail=None):
    digest=hashlib.sha256(core.read_bytes()).hexdigest()
    a=[str(B),'run' if args is not None else 'check','--source',str(F/f),'--core',str(core),'--core-sha256',digest]
    if args is not None:a+=['--args',json.dumps(args,ensure_ascii=False)]
    p=subprocess.run(a,capture_output=True,text=True,timeout=120);x=json.loads(p.stdout)
    if fail:assert p.returncode and not x['ok'] and x['code']==fail,x
    else:assert not p.returncode and x['ok'],x
    return x
def main():
    p=argparse.ArgumentParser();p.add_argument('--persistent-core',type=Path,required=True);p.add_argument('--old-unified-core',type=Path);a=p.parse_args()
    c=a.persistent_core.resolve()
    cases=[({'stock':{'k0':9,'k1':1},'key':'k0','rounds':3,'insert_key':'new'},3),
           ({'stock':{'k'+str(i):i for i in range(1000)},'key':'k0','rounds':300,'insert_key':'new'},300)]
    out=[]
    for args,rounds in cases:
        x=go(c,'update-batch.json',args)['core'];old=args['stock'][args['key']];count=len(args['stock'])
        expected={'old_value':old,'new_value':old+rounds,'old_count':count,'final_count':count,'insert_value':42,'original_unchanged':True,'removed':True}
        assert x['value']==expected and x['independent_transport_verified']
        if a.old_unified_core:
            y=go(a.old_unified_core.resolve(),'update-batch.json',args)['core']
            assert y['value']==x['value'] and y['steps']==x['steps'] and y['checked_ir_sha256']==x['checked_ir_sha256']
        out.append({'rows':count,'rounds':rounds,'value':x['value'],'steps':x['steps']})
    args={'stock':{'a':1,'z':2,'é':3,'雪':4}}
    x=go(c,'ordered-keys.json',args)['core']['value']
    assert x=={'keys':['z','é','雪'],'new_has':False,'old_has':True,'original':['a','z','é','雪'],'value':8}
    go(c,'wrong-type.json',None,fail='E_TYPE')
    go(c,'missing-key.json',{'stock':{'a':1}},fail='E_BOUNDS')
    print(json.dumps({'ok':True,'source_core_sha256':hashlib.sha256(c.read_bytes()).hexdigest(),'cases':out,'utf8_order':x,'old_source_comparison':bool(a.old_unified_core),'negative':['E_TYPE','E_BOUNDS'],'scope':'actual independent source build; not exact historical native kit'},ensure_ascii=False,sort_keys=True))
if __name__=='__main__':main()
