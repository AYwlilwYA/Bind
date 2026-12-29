#!/usr/bin/env python3
"""Diagnose the exact reviewed source-build prerequisites; no network or writes.

This only compares the existing public build-lock inputs. A passing preflight
does not certify the complete linker environment or output; the original
installer still builds, verifies each actual object and checks the exact ELF.
"""
import argparse,hashlib,json,pathlib,platform,shutil,subprocess
V=pathlib.Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--lock',type=pathlib.Path,default=V/'PURE-STARTER-BUILD-LOCK-V70.json')
a=p.parse_args()
l=json.loads(a.lock.read_bytes())
def hashfile(f):
 h=hashlib.sha256()
 with f.open('rb')as x:
  for b in iter(lambda:x.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def query(*args):
 try:
  x=subprocess.run(args,capture_output=True,text=True,timeout=15)
  if x.returncode==0:return x.stdout.strip().splitlines()[0]
 except (OSError,subprocess.TimeoutExpired,IndexError):pass
 return None
def row(label,path,key):
 f=pathlib.Path(path).resolve() if path else None
 try:observed=hashfile(f)if f and f.is_file()else None
 except OSError:observed=None
 expected=l[key]
 return {'component':label,'path':str(f)if f else None,'expected_sha256':expected,'actual_sha256':observed,'status':'exact'if observed==expected else 'missing'if observed is None else 'different'}
gcc=shutil.which('gcc-14');gxx=shutil.which('g++-14')
rows=[row('gcc-14',gcc,'gcc14_sha256'),row('g++-14',gxx,'gxx14_sha256'),row('cc1',query(gcc,'-print-prog-name=cc1')if gcc else None,'cc1_sha256'),row('cc1plus',query(gxx,'-print-prog-name=cc1plus')if gxx else None,'cc1plus_sha256')]
z=query(gcc,'-print-file-name=libz.a')if gcc else None
rows.append(row('system libz.a',z if z and pathlib.Path(z).is_absolute()else None,'libz_sha256'))
tools={n:{'found':bool(shutil.which(n)),'version':query(n,'--version')if shutil.which(n)else None}for n in ('python3','make','patch','sha256sum','ld','as')}
target=platform.system()=='Linux'and platform.machine()=='x86_64'
ok=target and all(r['status']=='exact'for r in rows) and all(tools[k]['found']for k in ('python3','make','patch','sha256sum','ld','as'))
print(json.dumps({'ok':ok,'platform':{'system':platform.system(),'machine':platform.machine()},'target_supported':target,'exact_locked_inputs':rows,'tool_versions_presence_only':tools,'expected_core_sha256':l['core_sha256'],'scope':'read-only prerequisite diagnostic only; package names or versions do not establish exact identities or prove build success; installer still verifies every original object and ELF'},ensure_ascii=False,indent=2))
raise SystemExit(0 if ok else 1)
