#!/usr/bin/env python3
"""Synthetic actual C++ inbound, exact selected symbol, typed argument and derived C."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
r=Path(sys.argv[1]).resolve();b=r/'bind-public-cli-release-v29-next/bind'
if not b.is_file():b=r/'bind-public-cli-release-v24-next/bind'
f=Path(__file__).with_name('billing.cpp')
def go(*a,fail=None):
    p=subprocess.run([str(b),*map(str,a)],capture_output=True,text=True,timeout=120);x=json.loads(p.stdout)
    if fail:assert p.returncode and not x['ok'] and x['code']==fail,x
    else:assert not p.returncode and x['ok'],x
    return x
with tempfile.TemporaryDirectory(prefix='bind-v29-cpp-test-') as tmp:
    d=Path(tmp);out=d/'billing.bind.json'
    common=['translate-language','--from','cpp','--to','bind','--profile','cpp-gcc14-closed','--cpp-namespace','billing','--cpp-entry-symbol','_ZN7billing5quoteEi','--source',f]
    t=go(*common,'--output',out)
    source=json.loads(out.read_text());fid=source['entry'];ports=source['defs'][fid]['params']
    assert len(ports)==1;port,ty=next(iter(ports.items()))
    assert ty=={'bits':32,'kind':'int','signed':True}
    args=json.dumps({port:{'type':ty,'bits_hex':'fffffff6'}})
    v=go('run','--source',out,'--args',args)['core']['value']
    assert v['type']==ty and v['bits_hex']=='fffffff4'
    host=d/'original.cpp';host.write_text('#include <iostream>\n#include '+json.dumps(str(f))+'\nint main(){std::cout<<billing::quote(-10)<<"\\n";}\n')
    exe=d/'original';subprocess.run(['g++-14','-std=c++20','-fsanitize=undefined','-fno-sanitize-recover=undefined',str(host),'-o',str(exe)],check=True,capture_output=True)
    assert subprocess.check_output([str(exe)],text=True).strip()=='-12'
    prior=hashlib.sha256(out.read_bytes()).hexdigest()
    wrong=d/'bad.bind.json'
    bad=common.copy();bad[bad.index('_ZN7billing5quoteEi')]='no-such-symbol'
    # Actual invalid symbol is never published; exact error label comes from mapper.
    p=subprocess.run([str(b),*map(str,bad),'--output',str(wrong)],capture_output=True,text=True,timeout=120)
    x=json.loads(p.stdout);assert p.returncode and not x['ok'] and not wrong.exists()
    assert hashlib.sha256(out.read_bytes()).hexdigest()==prior
    print(json.dumps({'ok':True,'entry_symbol':'_ZN7billing5quoteEi','actual_port_id':port,'typed_result':v,'independent_gcc_ubsan':-12,'checked_ir_sha256':t['checked_ir_sha256'],'unknown_symbol_code':x['code'],'scope':'synthetic bounded C++20 inbound computation; no foreign runtime execution or general C++ translation'},sort_keys=True))
