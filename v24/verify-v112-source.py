#!/usr/bin/env python3
"""Verify selected original V112 source identity, not runtime authority."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent.parent
m=json.loads((ROOT/'v24/SOURCE-LOCK-V112.json').read_bytes())
for r in m['sources']:
 p=ROOT/r['public_path'];assert p.is_file()and not p.is_symlink()and p.resolve().is_relative_to(ROOT),r['public_path']
 b=p.read_bytes();assert len(b)==r['bytes']and hashlib.sha256(b).hexdigest()==r['sha256'],r['public_path']
print(json.dumps({'ok':True,'selected_original_sources':len(m['sources']),'standard':'bind-0.1','implementation':'V112','scope':'source identity only; not full runtime install or business approval'},sort_keys=True))
