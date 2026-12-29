#!/usr/bin/env python3
"""Actual bounded C++ control input/edit/reverse, real GCC symbol and typed ports."""
import json,subprocess,sys,tempfile
from pathlib import Path
r=Path(sys.argv[1]).resolve();b=r/'bind-public-cli-release-v31-next/bind'
if not b.is_file():b=r/'bind-public-cli-release-v24-next/bind'
f=Path(__file__).with_name('policy.cpp')
def go(*a,fail=None):
    p=subprocess.run([str(b),*map(str,a)],capture_output=True,text=True,timeout=120);x=json.loads(p.stdout)
    if fail:assert p.returncode and not x['ok'] and x['code']==fail,x
    else:assert not p.returncode and x['ok'],x
    return x
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
with tempfile.TemporaryDirectory(prefix='bind-v31-cpp-control-')as t:
    d=Path(t);base=d/'base.json';edited=d/'edited.json';out=d/'projected.cpp';back=d/'back.json'
    def inbound(src,dst):return go('translate-language','--from','cpp','--to','bind','--profile','cpp-gcc14-control','--cpp-namespace','policy','--cpp-entry-symbol','_ZN6policy5countEi','--source',src,'--output',dst)
    inbound(f,base);m=Path(str(base)+'.map.json');x=json.loads(base.read_text());dsc=json.loads(m.read_text())['descriptor']['functions']
    fid=x['entry'];loop=x['defs'][fid]['body'][2];assert loop['op']=='activate' and loop['mode']=='keep'
    inc=loop['body'][1]['value']['args'][1];assert inc['bits_hex']=='00000001';inc['bits_hex']='00000002'
    edited.write_bytes(canon(x)+b'\n')
    port,ty=next(iter(x['defs'][fid]['params'].items()));args=json.dumps({port:{'type':ty,'bits_hex':'00000005'}})
    assert go('run','--source',base,'--args',args)['core']['value']['bits_hex']=='0000000a'
    assert go('run','--source',edited,'--args',args)['core']['value']['bits_hex']=='00000006'
    boolid=next(k for k,v in dsc.items()if v['definition_evidence']['compiler_mangled_symbol']=='_ZN6policy3viaEb')
    bp,bty=next(iter(x['defs'][boolid]['params'].items()));assert bty=='bool'
    assert go('run','--source',base,'--entry',boolid,'--args',json.dumps({bp:True}))['core']['value'] is False
    go('run','--source',base,'--entry',boolid,'--args',json.dumps({bp:1}),fail='E_TYPE')
    y=go('translate-language','--from','bind','--to','cpp','--profile','cpp-gcc14-control','--source',edited,'--cpp-base-source',base,'--identity-map',m,'--output',out)
    z=inbound(out,back);assert y['exact_reimport'] and y['checked_ir_sha256']==z['checked_ir_sha256'] and canon(json.loads(back.read_text()))==canon(x)
    driver=d/'driver.cpp';driver.write_text('#include <iostream>\n#include '+json.dumps(str(out))+'\nint main(){std::cout<<policy::count(5)<<" "<<policy::via(true)<<"\\n";}\n')
    exe=d/'runner';subprocess.run(['g++-14','-std=c++20','-O0','-fsanitize=undefined','-fno-sanitize-recover=all',str(driver),'-o',str(exe)],check=True,capture_output=True)
    assert subprocess.check_output([str(exe)],text=True).strip()=='6 0'
    print(json.dumps({'ok':True,'loop_old':10,'loop_new':6,'bool_port':True,'numeric_bool_refused':'E_TYPE','generated_gcc_ubsan':'6 0','exact_current_graph_and_ir_reimport':True,'scope':'bounded Bool, local ordered updates and pre-test loop; not arbitrary C++'},sort_keys=True))
