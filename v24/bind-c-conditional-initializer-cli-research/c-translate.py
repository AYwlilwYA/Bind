#!/usr/bin/env python3
"""Explicit, source-only C conditional initializer translation, not installed Bind.
Reuse *actual installed V186* standard direct constructor and check plus the
published V175 adapter route. No Store, acceptance, executable C or apply-to.
"""
import argparse, hashlib, json, os, pathlib, stat, sys, tempfile
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
class Refusal(Exception):
 def __init__(self,code,error):super().__init__(error);self.code=code
def need(ok,code,error):
 if not ok:raise Refusal(code,error)
def parse(raw):
 def unique(rows):
  d={}
  for k,v in rows:
   need(k not in d,'E_INPUT','duplicate JSON key '+k);d[k]=v
  return d
 def bad(v):raise Refusal('E_INPUT','nonfinite JSON value '+v)
 return json.loads(raw,object_pairs_hook=unique,parse_constant=bad)
LIMIT=16*1024**2
def bounded(path,limit=LIMIT):
 p=P(path);need(p.resolve(strict=True)==p.absolute(),'E_PIN','exact regular non-symlink path: '+str(p))
 fd=os.open(p,os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK|os.O_NOFOLLOW)
 try:
  s=os.fstat(fd);need(stat.S_ISREG(s.st_mode)and s.st_size<=limit,'E_RESOURCE','bounded regular input')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(limit+1)
  need(len(b)<=limit,'E_RESOURCE','bounded regular input')
  return b
 finally:os.close(fd)
ROOT_PINS={'SCOPED-MANIFEST.json':'42ecbffd765c363e43a8e04048f990e1cccbec1b7ea8fa61ca11a10aae12e11b','SCOPED-RECEIPT.json':'d57b62bfc3913a04a4db814aef8f4de76362149ff8be3bcafd4dc3d304219e1c','bind-public-cli-release-v186-next/PACK-MANIFEST.json':'4810bef537b48b03d94b8e1c2a89fd1392ea50f5f9c84c7afc3120a7ceee0ff6','bind-public-cli-release-v186-next/bind':'8c11a275dcf11eaaeb93aabf6e61d23d53a8b77d8c2f37dc2ba6d1220d4ad01f','bind-v37-flow-fix/bind-core-flow-fix':'72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'}
MODULE='bind-public-cli-release-v186-next/'
IMPORTED_ROOTS=(MODULE[:-1],'bind-flat-authority-next/src','bind-bundle-authority-probe','bind-object-model-v30-next','bind-object-model-unify')
SOURCE_PINS={'v24/bind-c-conditional-initializer-research/structured_switch.py':'b733bcc0d808d2d4d17c2bb623067e78753ea7a375d20d8624f5a8519f50833e','v24/bind-c-structured-control-project-v136/clang_meta.py':'48e73315a01c91d9784a01d1e4214d7207b354f3157f8e45c3052858d41a4697'}
def verify(root,repo):
 for name,digest in ROOT_PINS.items():need(H(bounded(root/name,32*1024**2 if name.endswith('/PACK-MANIFEST.json') else LIMIT))==digest,'E_PIN','exact installed V186 identity differs: '+name)
 scope=parse(bounded(root/'SCOPED-MANIFEST.json'))['files']
 # Every Python source in the original direct-constructor import roots is
 # authenticated against the actual scope manifest; reject extra Python files.
 expected={n for n in scope if n.endswith('.py') and any(n.startswith(d+'/')for d in IMPORTED_ROOTS)}
 actual=set()
 for d in IMPORTED_ROOTS:
  path=root/d;need(path.resolve()==path and path.is_dir(),'E_PIN','exact installed Python import root')
  need(not any(path.rglob('*.pyc')),'E_PIN','unreviewed Python bytecode in installed import root')
  actual.update(str(p.relative_to(root))for p in path.rglob('*.py'))
 need(actual==expected,'E_PIN','installed Python source inventory differs')
 for n in sorted(expected):
  p=root/n;rec=scope[n];b=bounded(p)
  need(len(b)==rec['bytes'] and H(b)==rec['sha256'] and oct(stat.S_IMODE(p.stat().st_mode))==rec['mode'],'E_PIN','exact installed component differs: '+n)
 for name,digest in SOURCE_PINS.items():
  p=repo/name;need(H(bounded(p))==digest and not any(p.parent.glob('*.pyc')) and not (p.parent/'__pycache__').exists(),'E_PIN','exact public research source/cache differs: '+name)
 wrapper=P(__file__).resolve().parent/'c_conditional_initializer_cli.py'
 need(not any(wrapper.parent.glob('*.pyc')) and not (wrapper.parent/'__pycache__').exists(),'E_PIN','unreviewed research wrapper bytecode')
 need(H(bounded(wrapper))=='94837b3ac8c6769b0843eea61cf4a0c99f7129415633bc4381208290d2dd3573','E_PIN','exact research route wrapper differs')
 return root/MODULE
def path(v):return P(v).absolute()
def parser():
 p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='command',required=True);q=s.add_parser('translate-language',allow_abbrev=False)
 q.add_argument('--install-root',type=path,required=True);q.add_argument('--repo',type=path,required=True);q.add_argument('--scratch',type=path,required=True,help='existing private external temporary directory')
 q.add_argument('--from',dest='from_language',required=True,choices=('c','bind'));q.add_argument('--to',dest='to_language',required=True,choices=('c','bind'))
 q.add_argument('--standard',required=True,choices=('bind-0.1',));q.add_argument('--profile',required=True,choices=('c-lp64-structured-switch-project-v1',))
 q.add_argument('--source-dialect',required=True,choices=('c11',));q.add_argument('--source-abi',required=True,choices=('lp64-signed-char',))
 for n in ('source','output'):q.add_argument('--'+n,type=path,required=True)
 for n in ('identity-map','standard-base-source'):q.add_argument('--'+n,type=path)
 for n in ('expect-input-sha256','expect-map-sha256','entry','target-package','target-version','c-struct-namespace'):q.add_argument('--'+n)
 return p.parse_args()
def main():
 a=parser()
 for n in ('map','cpp_namespace','cpp_entry_symbol','java_namespace','java_entry_name','java_entry_descriptor','java_managed_selection','c_callback_namespace'):setattr(a,n,None)
 need(a.from_language!=a.to_language,'E_INPUT','only C to Bind or Bind to C')
 need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,'E_ENGINE','run Python with -I -S -B')
 os.environ['PYTHONDONTWRITEBYTECODE']='1'
 root=a.install_root;repo=a.repo
 need(root.resolve()==root and repo.resolve()==repo,'E_PIN','explicit exact installation and checkout roots')
 protected=(root,repo,P(__file__).resolve().parent)
 for p in (a.output,a.scratch):
  need(p.parent.resolve(strict=True)==p.parent and not any(p.is_relative_to(r)for r in protected),'E_OUTPUT','new output or existing scratch must be outside installation/repository')
 need(a.scratch.is_dir() and a.scratch.resolve()==a.scratch,'E_OUTPUT','explicit existing external scratch')
 need(not os.path.lexists(a.output) and not os.path.lexists(P(str(a.output)+'.origin.json')),'E_OUTPUT','new output only')
 os.environ['TMPDIR']=str(a.scratch);tempfile.tempdir=None
 auth=verify(root,repo);sys.path.insert(0,str(auth))
 import standard_language_translation as original
 import direct_translation_candidate as direct
 need(P(original.__file__).resolve()==auth/'standard_language_translation.py' and P(direct.__file__).resolve()==auth/'direct_translation_candidate.py','E_ENGINE','actual original standard/direct module')
 # Import only the one independently pinned research route.
 sys.path.insert(0,str(P(__file__).resolve().parent))
 import c_conditional_initializer_cli as route
 # Reuse original exact bind source publication (already SHA-pinned above);
 # compile just the actual AST function, not the original script entry point.
 import ast
 tree=ast.parse(bounded(auth/'bind'))
 funcs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='publish_files']
 need(len(funcs)==1,'E_ENGINE','exact original publication function')
 scope={'os':os,'tempfile':tempfile,'Path':P,'need':need}
 exec(compile(ast.Module(body=funcs,type_ignores=[]),'original V186 publish_files','exec'),scope)
 original_publish=scope['publish_files']
 def publish(files):
  for output,*rest in files:
   need(output.parent.resolve()==output.parent and not any(output.is_relative_to(x)for x in protected),'E_OUTPUT','protected output path')
  return original_publish(files)
 adapter,clang=(repo/n for n in SOURCE_PINS)
 result,rc=route.invoke(a,root=root,adapter=adapter,clang=clang,installation_identity=ROOT_PINS,bounded=bounded,need=need,canon=canon,parse=parse,preflight=original.preflight,publish_files=publish)
 if rc==0:need(result.get('ok') is True,'E_ENGINE','actual research route result')
 print(json.dumps({**result,'research_source_only':True,'business_accepted':False,'workspace_created':False},ensure_ascii=False))
 return rc
if __name__=='__main__':
 try:raise SystemExit(main())
 except Exception as e:
  print(json.dumps({'ok':False,'code':getattr(e,'code','E_INPUT'),'error':str(e),'published':False,'business_accepted':False,'workspace_created':False},ensure_ascii=False))
  raise SystemExit(2)
