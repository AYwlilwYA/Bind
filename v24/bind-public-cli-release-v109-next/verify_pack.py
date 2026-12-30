"""Verify readable files inside the same extracted root against manifest."""
import hashlib,json,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
m=json.loads((H/'PACK-MANIFEST.json').read_bytes())
for name,row in m['files'].items():
    p=R/name
    assert p.is_file() and p.resolve().is_relative_to(R),('missing or escaping',name)
    b=p.read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'],('integrity differs',name)
print('All listed runtime/example/proof bytes verified:',len(m['files']))
