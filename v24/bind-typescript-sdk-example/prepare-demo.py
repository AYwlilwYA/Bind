#!/usr/bin/env python3
"""Create a fresh authored TypeScript starter, no archive/network/approval."""
import argparse,hashlib,json,os
from pathlib import Path
def h(b):return hashlib.sha256(b).hexdigest()
root=Path(__file__).resolve().parent.parent
p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);a=p.parse_args();out=a.directory.absolute()
if os.path.lexists(out)or not out.parent.is_dir():raise SystemExit('new directory with existing parent required')
sdk={}
for path,pin in ((root/'bind-typescript-ast-v27/bind_i64.mts','b9b9b4553e142f6e67d315e1fe726894237157951fe06fdd15cbc1bf560efa86'),(root/'bind-typescript-readonly-v69/bind_value.mts','b1fbfb2cb0cc02d03766d8616e2f0b0fb28f9615c926fcf1f20b1ca5da3701f0')):
 b=path.read_bytes()
 if h(b)!=pin:raise SystemExit('exact project SDK missing or differs')
 sdk[path.name]=b
files={**sdk,'main.mts':b'import { add } from "./bind_i64.mjs";\nexport function total(a: bigint, b: bigint): bigint {\n    return add(a,b);\n}\n'}
manifest={'schema':'bind-ts-readonly-project-v1','files':{n:h(b)for n,b in files.items()}}
policy={'schema':'bind-approved-flat-workspace-v1','revision':1,'ordinary_rule_pins':None,'provenance':'Synthetic starter addition demo; user must explicitly approve only this example policy','cases':[{'id':str(i),'entry':'Import.TS.Hello.main@1::total','args':{'a':a,'b':b},'expected':a+b}for i,(a,b)in enumerate(((2,3),(-3,1),(0,0)))]}
canonical=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
files.update({'project.json':canonical(manifest)+b'\n','policy.json':canonical(policy)})
out.mkdir()
for n,b in files.items():
 with (out/n).open('xb')as f:f.write(b)
print(json.dumps({'ok':True,'directory':str(out),'source':'main.mts','manifest':'project.json','target_package':'Import.TS.Hello','target_version':'1','entry':'main.total','synthetic_policy_sha256':h(files['policy.json']),'policy_approved':False},ensure_ascii=False))
