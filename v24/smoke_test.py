#!/usr/bin/env python3
"""No network, external host grants or historical workspace writes."""
from pathlib import Path
import hashlib,json,subprocess,tempfile
R=Path(__file__).resolve().parent
B=R/'bind-public-cli-release-v24-next/bind'
core=R/'core-source/build/bind-core'
sha=hashlib.sha256(core.read_bytes()).hexdigest()
examples=R/'bind-unified-value-core-probe/examples'
def invoke(*args):
    out=subprocess.run([str(B),*map(str,args),'--core',str(core),'--core-sha256',sha],capture_output=True,text=True,check=True)
    receipt=json.loads(out.stdout)
    assert receipt['ok'],receipt
    return receipt
check=invoke('check','--source',examples/'arithmetic.json')
assert check['core']['independent_transport_verified']
run=invoke('run','--source',examples/'arithmetic.json','--args','{"x":41,"y":13}')
assert run['core']['value']==28
fixed=invoke('run','--source',examples/'fixed-integer.json','--args-file',examples/'fixed-args.json')
assert fixed['core']['value']['bits_hex']=='00000000'
with tempfile.TemporaryDirectory(prefix='bind-v24-smoke-') as td:
    elf=Path(td)/'wrap.elf'
    receipt=invoke('compile','--source',examples/'fixed-integer.json','--target','x86_64','--emit','executable','-o',elf)
    assert elf.read_bytes()[:4]==b'\x7fELF'
    assert subprocess.check_output([str(elf),'4294967295'],text=True).strip()=='0'
    print(json.dumps({'ok':True,'actual_core_sha256':sha,'checked_arithmetic':True,'actual_arithmetic':28,'interpreted_wrap':fixed['core']['value'],'actual_elf_wrap':0,'compiled_elf_sha256':receipt['executable_sha256']},sort_keys=True))
