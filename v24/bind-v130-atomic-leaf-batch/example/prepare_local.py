"""Stage exact already-installed libraries for this exercise. No approval, no Store."""
import argparse,json,hashlib,shutil
from pathlib import Path
D=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--kit',required=True,type=Path);p.add_argument('--library-dir',required=True,type=Path);a=p.parse_args()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
lock=json.loads((D/'expected.lock.json').read_bytes());paths=json.loads((D/'library-paths.json').read_bytes())
root=a.kit.resolve();entries=[]
for z in lock['packages']:
 n=z['id']+'@'+z['version']+'.json';src=root/paths[n]
 if not src.is_file() or src.is_symlink() or not src.resolve().is_relative_to(root):raise SystemExit('Exact installed library missing: '+n)
 raw=src.read_bytes();pkg=json.loads(raw)
 if (pkg['id'],pkg['version'])!=(z['id'],z['version']) or hashlib.sha256(canon(pkg)).hexdigest()!=z['sha256']:raise SystemExit('Exact installed library mismatch: '+n)
 entries.append((n,raw))
a.library_dir.mkdir(parents=True,exist_ok=False)
for n,raw in entries:
 with (a.library_dir/n).open('xb')as f:f.write(raw)
doc=json.loads((D/'practice-rule-draft.json').read_bytes())
print('Ready: seven exact already-installed libraries. Review all 25 practice rules; they are not an approval.')
print('Rule draft canonical SHA (only supply after independent review):',hashlib.sha256(canon(doc)).hexdigest())
