#!/usr/bin/env python3
"""Materialize only the three reviewed adapter files into a NEW external folder.
No installation, no compiler execution and no authority. Full public Git required.
"""
import argparse, hashlib, json, os, pathlib, subprocess
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
rows=(
 ('prior_structured_switch.py','a1284d90dc2ce4c8b31ab65446d4b445e23376ea',
  'v24/bind-v175-c-guard-return/source-overlay/bind-c-structured-control-project-v136/structured_switch.py',
  '26021f00e5def805fce6bc4fbd5551ef72837d7121d711d5a68a6c49a60f2920'),
 ('clang_meta.py','cc1756fedb1e65aebf173556775904fe4f5f3964',
  'v24/bind-c-structured-control-project-v136/clang_meta.py',
  '48e73315a01c91d9784a01d1e4214d7207b354f3157f8e45c3052858d41a4697'),
)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',required=True);p.add_argument('--output',required=True);a=p.parse_args()
 root=P(a.repo).resolve(strict=True);dest=P(a.output).absolute();src=P(__file__).resolve().parent
 if dest.parent.resolve(strict=True)!=dest.parent or dest.exists() or dest.is_symlink() or dest.is_relative_to(root) or dest.is_relative_to(src):
  raise ValueError('new external output directory required; no overwrite or repository/adapter writes')
 env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','GIT_OPTIONAL_LOCKS':'0','GIT_NO_LAZY_FETCH':'1','GIT_NO_REPLACE_OBJECTS':'1','GIT_TERMINAL_PROMPT':'0'}
 actual=P(subprocess.run(['git','-C',str(root),'rev-parse','--show-toplevel'],env=env,check=True,capture_output=True,timeout=30).stdout.decode().strip()).resolve(strict=True)
 if actual!=root:raise ValueError('explicit full Git checkout root required')
 g=root/'.git'
 if not g.is_dir() or g.resolve()!=g or (g/'shallow').exists() or list((g/'objects/pack').glob('*.promisor')):raise ValueError('complete local Git object store required; no network fetch')
 material={};receipt={}
 for name,commit,path,sha in rows:
  b=subprocess.run(['git','-C',str(root),'show',commit+':'+path],env=env,check=True,capture_output=True,timeout=30).stdout
  if H(b)!=sha:raise ValueError('exact public source differs: '+name)
  material[name]=b;receipt[name]={'commit':commit,'path':path,'sha256':sha}
 b=(src/'structured_switch.py').read_bytes();sha='b733bcc0d808d2d4d17c2bb623067e78753ea7a375d20d8624f5a8519f50833e'
 if H(b)!=sha:raise ValueError('exact reviewed candidate differs')
 material['structured_switch.py']=b;receipt['structured_switch.py']={'candidate_sha256':sha}
 dest.mkdir(mode=0o700)
 for name,b in material.items():
  with (dest/name).open('xb')as f:f.write(b)
 report={'ok':True,'source_only':True,'official_install':False,'authority_granted':False,'files':receipt}
 with (dest/'projection.json').open('x')as f:json.dump(report,f,indent=2)
 print(json.dumps(report))
if __name__=='__main__':
 try:main()
 except (OSError,ValueError,subprocess.SubprocessError)as e:
  print(json.dumps({'ok':False,'error':str(e)}));raise SystemExit(2)
