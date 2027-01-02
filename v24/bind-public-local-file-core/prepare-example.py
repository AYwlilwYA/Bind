#!/usr/bin/env python3
"""Materialize the exact public Bind graph and separately authored synthetic rules.
No execution, approval, or host capability granted. Only new example directory.
"""
import argparse,hashlib,json,os,stat,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
DRAFT_SHA='bce5d831e7b94e3978c929f94aa9337d6e164cd7fc4b12ee90f65558ee8f88a4'
APP_SHA='75c36411d6b251726276214a424c72ca3184cfa0741f19cac42a6683945091f3'
RULES_SHA='46320401475c4bfd22ad34fcdd0159663cc07e6ce4ec4f4832c8dc01e0165565'
BUNDLE_SHA='98bb107bfcfc0731a8c70d34311d03520ba68616c73c4976d9dd670e2844a954'
LIBS=[
 ('v24/bind-v58-stdlib-config/library/Bind.Config.Input@1.json','a335428e845a0245e48ef9b03c6e0c9c811ed123db25a788368940e153d1f536'),
 ('v24/bind-v43-stdlib-input/library/Bind.IO.InputCursor@1.json','fc8afbddfb2b81736a2914d458ab961e9f354ec58efcb34c7c7d9b5b2105aaad'),
 ('v24/bind-v44-stdlib-output/library/Bind.IO.OutputCursor@1.json','3e7ed07be09dfd664d3c798c2ccbc9f87a5264e331c70534acc9287688efd13e'),
 ('v24/v15-standard-library/stdlib/Bind.Std@9.json','0e2c2add94c217565bd6d29af1b2d7380b558c4f107f7fb78ae292b960a161d9')]
def h(x):return hashlib.sha256(x).hexdigest()
def c(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def read(p):
 require(p.resolve(strict=True)==p,'exact non-symlink input')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  st=os.fstat(fd);require(stat.S_ISREG(st.st_mode)and st.st_nlink==1 and 0<st.st_size<=1024*1024,'bounded ordinary source')
  with os.fdopen(fd,'rb',closefd=False)as f:data=f.read(1024*1024+1)
  key=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_size,x.st_mtime_ns,x.st_ctime_ns,x.st_nlink)
  require(len(data)==st.st_size and key(st)==key(os.fstat(fd))==key(p.lstat()),'source changed');return data
 finally:os.close(fd)
def main():
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False);p.add_argument('--repo',required=True);p.add_argument('--directory',required=True);a=p.parse_args()
 repo=Path(a.repo).absolute();out=Path(a.directory).absolute()
 require(repo.resolve(strict=True)==repo and repo.is_dir(),'exact public checkout')
 require(out.parent.resolve(strict=True)==out.parent and not os.path.lexists(out)and not out.is_relative_to(repo),'new example directory outside checkout')
 draft=read(HERE/'normalize.bind');app=read(HERE/'normalize.graph.json');rules=read(HERE/'example-rules.json')
 require(h(draft)==DRAFT_SHA and h(app)==APP_SHA and h(rules)==RULES_SHA,'exact draft/actual original parser graph/independent rules must match')
 packages=[json.loads(app)]
 for rel,digest in LIBS:
  x=json.loads(read(repo/rel));require(h(c(x))==digest,'exact original library differs');packages.append(x)
 bundle=c({'schema':'bind-bundle-v1','entry':{'package':'Local.JsonFile','version':'1','def':'normalize'},'packages':packages})
 require(h(bundle)==BUNDLE_SHA,'exact original graph formation differs')
 out.mkdir(mode=0o700);(out/'work').mkdir(mode=0o700);(out/'private').mkdir(mode=0o700)
 (out/'normalize.bind').write_bytes(draft);(out/'bundle.json').write_bytes(bundle);(out/'independent-policy.json').write_bytes(rules)
 for case in json.loads(rules)['cases']:
  (out/'work'/(case['id']+'.input.json')).write_bytes(bytes.fromhex(case['input_hex']))
 print(json.dumps({'ok':True,'graph_sha256':BUNDLE_SHA,'independent_rules_sha256':RULES_SHA,'approval_granted':False,'host_granted':False,'program_run':False,'note':'Review the separate independent rules, then explicitly choose their exact digest and one approved finite input; no automatic acceptance.'},ensure_ascii=False))
if __name__=='__main__':
 try:main()
 except (ValueError,OSError,KeyError)as e:print(json.dumps({'ok':False,'code':'E_PREPARE_FILE_EXAMPLE','error':str(e)},ensure_ascii=False));raise SystemExit(1)
