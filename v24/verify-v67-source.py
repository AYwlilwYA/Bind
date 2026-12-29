#!/usr/bin/env python3
"""Read only: validate the V67 selected original source inventory and optional exact installed file identities."""
from pathlib import Path
import hashlib,json,argparse
p=argparse.ArgumentParser();p.add_argument('--installed-v67',type=Path);a=p.parse_args();root=Path(__file__).resolve().parent.parent
x=json.loads((root/'v24/SOURCE-LOCK-V67.json').read_text())
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
for r in x['sources']:
 path=root/r['public_path'];assert path.is_file()and len(path.read_bytes())==r['bytes']and sha(path)==r['sha256'],r['public_path']
 if a.installed_v67:
  f=a.installed_v67/r['installed_relative_path'];assert f.is_file()and sha(f)==r['sha256'],r['installed_relative_path']
print(json.dumps({'ok':True,'source_files':len(x['sources']),'source_version':'V67','installed_v67_read_only_checked':bool(a.installed_v67),'scope':'selected source identity only, not full runtime certification'},sort_keys=True))
