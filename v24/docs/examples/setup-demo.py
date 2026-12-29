#!/usr/bin/env python3
"""Create a fresh, editable Bind tutorial; does not edit other projects."""
import argparse, hashlib, json, pathlib, subprocess, sys
P=pathlib.Path
CORE_SHA='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser(description='Create an isolated beginner tutorial on an exact full Bind kit.')
 p.add_argument('--kit',required=True,type=P,help='full installed kit root, not source-only GitHub preview')
 p.add_argument('--output',required=True,type=P,help='new directory that must not exist')
 p.add_argument('--accept-example-policy',action='store_true',help='explicitly accept the tutorial sample arithmetic rules (not your real project)')
 a=p.parse_args()
 if not a.accept_example_policy: p.error('Read the example policy: 3+4=7, 0+0=0, -1+2=1. If accepted, add --accept-example-policy.')
 root=a.kit.resolve(); out=a.output.absolute()
 if out.exists() or out.is_relative_to(root):p.error('output must be a new directory outside the installed kit')
 candidates=sorted(root.glob('bind-public-cli-release-v*-next/bind'),key=lambda x:int(x.parent.name.split('-v')[-1].split('-')[0]))
 if not candidates:p.error('no full-kit bind entry found')
 bind=candidates[-1];core=root/'bind-native-v19-gc-resource-runtime-kit/shared/bind-core'
 if not core.is_file() or digest(core)!=CORE_SHA:p.error('exact stable core missing; use full installed kit')
 src=P(__file__).resolve().parent
 out.mkdir(); source=out/'add.bind.json'; policy=out/'add-policy.json'
 source.write_bytes((src/'add.bind.json').read_bytes());policy.write_bytes((src/'add-policy.json').read_bytes())
 h=hashlib.sha256(json.dumps(json.loads(policy.read_bytes()),ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
 cmd=[str(bind),'init','--workspace',str(out/'workspace.json'),'--database',str(out/'program.sqlite'),'--source',str(source),'--policy',str(policy),'--approved-spec-sha256',h,'--core',str(core),'--core-sha256',CORE_SHA,'--edit-profile','semantic-edit-v1']
 q=subprocess.run(cmd,capture_output=True,text=True)
 (out/'init-receipt.json').write_text(q.stdout)
 if q.returncode:print(q.stdout,file=sys.stderr);return q.returncode
 catalog={'schema':'bind-ide-catalog-v1','projects':[{'id':'tutorial','label':'加法入门','kind':'workspace','path':'workspace.json','allow_run':True,'allow_commit':True}]}
 (out/'projects.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n')
 print('示例项目已创建；三个独立示例规则通过。\n网页：',sys.executable,bind.parent/'studio.py','--workspace',out/'workspace.json','--allow-run --allow-commit\n终端IDE：',sys.executable,bind.parent/'ide.py','--catalog',out/'projects.json')
 return 0
if __name__=='__main__':raise SystemExit(main())
