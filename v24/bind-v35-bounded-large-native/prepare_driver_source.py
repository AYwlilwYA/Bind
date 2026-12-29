#!/usr/bin/env python3
"""Reconstruct the exact bounded-driver sources from published V24 source and new patches.
No compiler, historical runtime or existing destination modified by this preparation."""
import hashlib,json,shutil,subprocess,sys
from pathlib import Path
r=Path(__file__).resolve().parent;root=r.parent;dest=Path(sys.argv[1]).resolve()
assert not dest.exists(), 'Choose a new directory'
m=json.loads((r/'driver-build-lock.json').read_text())
assert hashlib.sha256((r/'driver-build-lock.json').read_bytes()).hexdigest()=='db7a9674263bfc2aebf1e8a1ce3fe0b10067ca8076679c23784d32cfc25305c3'
dest.mkdir()
for name,digest in m['source_sha256'].items():
    src=root/'core-source'/name;out=dest/name;out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,out)
for n in ('PATCH-new-host-driver.diff','PATCH-new-region-gate.diff'):
    with (r/n).open('rb') as patch:subprocess.run(['patch','-p1'],cwd=dest,stdin=patch,check=True)
for n,h in m['source_sha256'].items():assert hashlib.sha256((dest/n).read_bytes()).hexdigest()==h,n
print(json.dumps({'ok':True,'exact_verified_source_files':len(m['source_sha256']),'scope':'source preparation only; complete precise old runtime/toolchain kit required for link'}))
