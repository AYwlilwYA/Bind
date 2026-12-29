#!/usr/bin/env python3
"""Independently build and exercise the exact ordinary scalar C ABI output with actual C and C++ consumers."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,sys
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--bind',type=Path,required=True);p.add_argument('--fixtures',type=Path,required=True);p.add_argument('--directory',type=Path,required=True);a=p.parse_args();out=a.directory.absolute();out.mkdir();bind=a.bind.resolve();tests=a.fixtures.resolve();sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
def call(*args,input=None,env_override=None):return subprocess.check_output([str(x)for x in args],input=input,env=env if env_override is None else env_override,text=True)
so=out/'libsettlement.so';arc=out/'libsettlement.a';args=[bind,'compile-target','--target','c-abi','--standard','bind-0.1','--source',tests/'source.json']
for x in ('bind_report=Biz.Report@1::report','bind_quote=Biz.Price@1::quote','bind_eligible=Biz.Policy@1::eligible','bind_triangle=Biz.Math@1::triangle','bind_risk=Biz.Policy@1::risk','bind_check_divide=Biz.Policy@1::check_div_if'):args+=['--cabi-export',x]
receipt=json.loads(call(*args,'--output',so));assert receipt['ok']and receipt['target']=='c-abi'and receipt['business_accepted'] is False and receipt['artifact_sha256']==sha(so)and receipt['static_archive_sha256']==sha(arc)
assert so.read_bytes().startswith(b'\x7fELF')and arc.read_bytes().startswith(b'!<arch>\n')
gcc='/usr/bin/x86_64-linux-gnu-gcc-14';gxx='/usr/bin/x86_64-linux-gnu-g++-14'
assert sha(gcc)=='a23ecab8ff08f09ad8c80602c2c5df7f49e09c25905cb8975902e101bf72635f' and sha(gxx)=='6b3696e4dcb85e1c949c732a02befa50e3983ecf94ce7e8e58d9d503b954b79d','exact independent local C/C++ consumer toolchain required'
static=out/'consumer-c';dynamic=out/'consumer-cpp';call(gcc,'-std=c11','-O2','-I'+str(out),tests/'Consumer.c',arc,'-o',static);call(gxx,'-std=c++17','-O2','-I'+str(out),'-x','c++',tests/'Consumer.c','-x','none','-L'+str(out),'-lsettlement','-o',dynamic)
orders={'report':['divisor','mode','priority','q','unit'],'quote':['divisor','priority','q','unit'],'eligible':['priority','q','unit'],'triangle':['n'],'risk':['cap','q'],'checkDivide':['d','enabled','n']};codes={'E_OVERFLOW':1,'E_DIV_ZERO':2,'E_TYPE':3,'E_OUTPUT':4};rows=[];expected=[]
for r in json.loads(call(sys.executable,tests/'oracle.py')):
 v=[int(r['args'][k])for k in orders[r['alias']]];v+=([0]*(5-len(v)));rows.append(' '.join([str(r['id']),r['alias'],*map(str,v)]));expected.append(f"{r['id']} {0 if r['ok'] else codes[r['code']]} {int(r['value']) if r['ok'] else 0}")
assert len(rows)==166 and len(expected)==166
# Explicit ABI controls: invalid bool, null output, post-trap success, invalid bool in another function. Consumer asserts old output unchanged on traps.
rows+=['166 eligible 2 1 3 0 0','167 nullOutput 5 0 0 0 0','168 triangle 5 0 0 0 0','169 quote 1 2 2 3 0'];expected+=['166 3 0','167 4 0','168 0 15','169 3 0'];inp='\n'.join(rows)+'\n'
a1=call(static,input=inp).splitlines();a2=call(dynamic,input=inp,env_override={**env,'LD_LIBRARY_PATH':str(out)}).splitlines();assert a1==a2==expected,'independent static/dynamic C ABI outcomes differ'
result={'ok':True,'shared_sha256':sha(so),'archive_sha256':sha(arc),'independent_oracle_cases':166,'abi_negative_and_recovery_controls':4,'actual_static_C_cases':170,'actual_dynamic_CPP_cases':170,'business_accepted':False,'derived_GCC_C11_not_Bind_native':True,'platform':'actual Linux x86-64 GCC14 only; no Rust/Android/Windows claim'};(out/'verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
