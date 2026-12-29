#!/usr/bin/env python3
"""Actual concrete C++ inbound, one explicit Bind edit, reverse and exact reimport."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
r=Path(sys.argv[1]).resolve();b=r/'bind-public-cli-release-v30-next/bind'
if not b.is_file():b=r/'bind-public-cli-release-v24-next/bind'
f=Path(__file__).resolve().parent.parent/'v29-tests/cpp/billing.cpp'
def go(*a,fail=None):
    p=subprocess.run([str(b),*map(str,a)],capture_output=True,text=True,timeout=120);x=json.loads(p.stdout)
    if fail:assert p.returncode and not x['ok'] and x['code']==fail,x
    else:assert not p.returncode and x['ok'],x
    return x
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
with tempfile.TemporaryDirectory(prefix='bind-v30-cpp-roundtrip-') as t:
    d=Path(t);base=d/'base.json';edited=d/'edited.json';out=d/'new.cpp';back=d/'back.json'
    def inbound(path,target):return go('translate-language','--from','cpp','--to','bind','--profile','cpp-gcc14-closed','--cpp-namespace','billing','--cpp-entry-symbol','_ZN7billing5quoteEi','--source',path,'--output',target)
    first=inbound(f,base);m=Path(str(base)+'.map.json');desc=json.loads(m.read_text())['descriptor']['functions']
    key=next(k for k,v in desc.items() if v['definition_evidence']['compiler_mangled_symbol']=='_ZN7billing3feeEi')
    x=json.loads(base.read_text());literal=x['defs'][key]['body'][0]['body'][0]['value']['args'][1]
    assert literal['op']=='const_int' and literal['bits_hex']=='00000003';literal['bits_hex']='00000008'
    edited.write_bytes(canon(x)+b'\n')
    reverse=['translate-language','--from','bind','--to','cpp','--profile','cpp-gcc14-closed','--source',edited,'--cpp-base-source',base,'--identity-map',m]
    z=go(*reverse,'--output',out)
    assert z['exact_reimport'] and z['semantic_edit_definitions']==[key]
    v=inbound(out,back);assert canon(json.loads(back.read_text()))==canon(x)
    assert z['checked_ir_sha256']==v['checked_ir_sha256']
    port,ty=next(iter(x['defs'][x['entry']]['params'].items()));args=json.dumps({port:{'type':ty,'bits_hex':'00000009'}})
    old=go('run','--source',base,'--args',args)['core']['value'];new=go('run','--source',edited,'--args',args)['core']['value']
    assert old['bits_hex']=='0000000c' and new['bits_hex']=='00000011'
    driver=d/'driver.cpp';driver.write_text('#include <iostream>\n#include '+json.dumps(str(out))+'\nint main(){std::cout<<::billing::quote(9)<<"\\n";}\n')
    exe=d/'runner';subprocess.run(['g++-14','-std=c++20','-O0','-fsanitize=undefined','-fno-sanitize-recover=all',str(driver),'-o',str(exe)],check=True,capture_output=True)
    assert subprocess.check_output([str(exe)],text=True).strip()=='17'
    prior=hashlib.sha256(out.read_bytes()).hexdigest()
    go(*reverse,'--output',out,fail='E_OUTPUT');assert hashlib.sha256(out.read_bytes()).hexdigest()==prior
    print(json.dumps({'ok':True,'exact_edited_graph_reimport':True,'checked_ir_sha256':z['checked_ir_sha256'],'original':12,'edited_vm':17,'generated_gcc_ubsan':17,'existing_output':'E_OUTPUT','scope':'exact concrete prior C++ identity, no general C++/ABI equivalence'},sort_keys=True))
