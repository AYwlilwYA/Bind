#!/usr/bin/env python3
"""Check the small desktop add-on and its exact V121 public base; no runtime."""
from pathlib import Path
import hashlib,json,stat
ROOT=Path(__file__).resolve().parent.parent.parent
HERE=Path(__file__).resolve().parent
def check(path,sha256,size=None,mode=None):
    p=ROOT/path
    if not p.is_file()or p.is_symlink()or p.resolve()!=p or not p.is_relative_to(ROOT):
        raise SystemExit('E_SOURCE: expected regular exact source '+path)
    raw=p.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha256 or size is not None and len(raw)!=size or mode is not None and stat.S_IMODE(p.stat().st_mode)!=int(mode,8):
        raise SystemExit('E_SOURCE: source identity differs '+path)
    return raw
lock=json.loads((HERE/'OVERLAY-LOCK.json').read_bytes())
base=lock['base_source_lock']
original=json.loads(check(base['path'],base['sha256']))
if len(original['sources'])!=base['selected_original_sources']:
    raise SystemExit('E_SOURCE: original inventory differs')
by_path={r['public_path']:r for r in original['sources']}
for r in lock['original_source_dependencies']:
    if by_path.get(r['public_path'])!=r:raise SystemExit('E_SOURCE: original inventory row differs')
    check(r['public_path'],r['sha256'],r['bytes'],r['mode'])
for r in lock['addon_sources']:
    check(r['path'],r['sha256'],r['bytes'],r['mode'])
print(json.dumps({'ok':True,'scope':'exact selected source identity only; not runtime or business approval','base':'V121','addon_original_sources':len(lock['original_source_dependencies']),'new_sources':len(lock['addon_sources'])},sort_keys=True))
