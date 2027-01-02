#!/usr/bin/env python3
"""Produce a small exact root-registration source proposal after real release binding.
Only writes requested new standalone output directory, never the public checkout.
"""
import argparse,ast,hashlib,json,os,subprocess,sys
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
LAUNCH='9fb0b4860516c3d90063e8192085a8574e36d358aee50079fb6cadb53b358c62'
DISPATCH='675872bd918a8d14a0093ec01cbbc9b1e43cb763d37e55e6e95ddcc616f15eb5'
LIB='ab8fa39d8c7146a978904234120855c8b4e9f908722e59e46b7dce612de787b3'
NEWCLI='36809a1e9f712ed7765913b433d71201b677cf2124c80be04a81e16ff7f1d92f'
AGG='a1a700ab563a0c1117526ccc43a3c34aed0bfde1eb11f4eba42c9a706db7d36a'
NAME='current-unified-525'
LEARN='v24/bind-toolsets/learn-unified-525.py'
NEWLIB='v24/bind-public-library-current-stage-research/public-libraries-unified-525.py'
OLDLIB='v24/bind-public-library-current-stage-research/public-libraries-current.py'
def need(x,msg):
 if not x:raise ValueError(msg)
def replace(s,a,b):
 need(s.count(a)==1,'exact authored replacement expected: '+a[:120]);return s.replace(a,b)
def literal(code,name):
 rows=[n for n in ast.parse(code).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name)and t.id==name for t in n.targets)]
 need(len(rows)==1,'exact literal '+name);return ast.literal_eval(rows[0].value)
def git(repo,*args):
 env={k:v for k,v in os.environ.items()if not k.startswith('GIT_')};env.update(GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_NO_REPLACE_OBJECTS='1',GIT_TERMINAL_PROMPT='0',GIT_CONFIG_GLOBAL=os.devnull,GIT_CONFIG_NOSYSTEM='1')
 r=subprocess.run(['git','-C',str(repo),*args],env=env,capture_output=True,timeout=30);need(r.returncode==0,'exact public release unavailable');return r.stdout
def render(repo,learner):
 raw=learner.read_bytes();anchor=literal(raw,'RELEASE_ANCHOR');tree=literal(raw,'RELEASE_TREE');directory=literal(raw,'BATCH_DIR')
 need(type(anchor)is str and type(tree)is str and type(directory)is str,'actual fixed release binding required')
 need(git(repo,'rev-parse',anchor+'^{commit}').decode().strip()==anchor and git(repo,'rev-parse',anchor+'^{tree}').decode().strip()==tree,'actual release commit/tree')
 project=literal(raw,'PROJECT');ph=literal(raw,'PROJECT_SHA')
 for p,h in {project:ph,directory+'/README.zh-CN.md':literal(raw,'BATCH_README'),**{directory+'/'+n:h for n,h in literal(raw,'BATCH_NAMES').items()}}.items():
  b=git(repo,'show',anchor+':'+p);need(H(b)==h and (repo/p).read_bytes()==b,'exact published release component '+p)
 need(literal(raw,'TOOLSET')==NAME and literal(raw,'CLI')==NEWCLI and literal(raw,'FINAL')==AGG,'exact registration learner identity')
 original={n:(repo/n).read_bytes()for n in ('bindlang','v24/bind-toolsets/dispatch.py',OLDLIB)}
 need([H(original[n])for n in original]==[LAUNCH,DISPATCH,LIB],'exact original root source changed; re-review required')
 # New isolated library helper: only new exact CLI; all previous helper/catalog,
 # original planner, attestation, output, closure and approval checks unchanged.
 lib=original[OLDLIB].decode()
 lib=replace(lib,"CLI_SHA=frozenset({'0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd','a680df673e565d88096972354b107337245e82ea9e074cb38e16d0b4f7d814d2'})",f"CLI_SHA=frozenset({{{NEWCLI!r}}})")
 lib=replace(lib,'exact already prepared public 521 or 522 current external CLI required','exact registered independent unified525 CLI required')
 lib=replace(lib,'Use unchanged original public candidate verification, and actual 521/522 planners.','Use unchanged original public candidate verification and exact new unified525 planner.')
 lb=lib.encode()
 src=original['v24/bind-toolsets/dispatch.py'].decode()
 # Repair actual old-root helper drift, retaining exact old helper semantics.
 src=replace(src,'CURRENT_LIBRARY_HELPER_SHA = "e156c62938d6fd474da8b0e33a0fdcc64685049b8384704908ff90b5bc463517"',f'CURRENT_LIBRARY_HELPER_SHA = "{LIB}"')
 row={'file':'learning-current.json','identity':{'schema':'bind-public-source-toolset-local-v1','toolset':NAME,'public_anchor_commit':anchor,'source_aggregate':AGG,'cli_sha256':NEWCLI},'script':LEARN,'sha':H(raw),'commit':anchor,'aggregate':AGG}
 src=replace(src,'\n}\nRUNNER =',f',\n {NAME!r}: {row!r}\n}}\nRUNNER =')
 src=replace(src,'if a.version=="current-flow":','if a.version in ("current-flow","current-unified-525"):')
 src=replace(src,'current-flow requires explicit verified current 521 --base-learning only','selected source toolset requires its explicit verified predecessor --base-learning only')
 src=replace(src,'if name == "current-flow":','if name in ("current-flow","current-unified-525"):')
 src=replace(src,'if len(roots)!=2 or any(type(p)is not str','if len(roots)!=(3 if name=="current-unified-525" else 2) or any(type(p)is not str')
 src=replace(src,'raise ValueError("actual flow protected roots differ")\n    return info, run, name','raise ValueError("actual flow protected roots differ")\n        if name=="current-unified-525" and info.get("studio_admitted") is not False:\n            raise ValueError("unverified Studio is not admitted")\n    return info, run, name')
 src=replace(src,'bindlang setup --directory DIR [--version legacy|current|current-flow]','bindlang setup --directory DIR [--version legacy|current|current-flow|current-unified-525]')
 src=replace(src,'current-flow requires an explicit verified current --base-learning; default remains current.','current-flow and current-unified-525 require their explicit verified predecessor --base-learning; default remains current.')
 src=replace(src,'    t = s.add_parser("start", help="original reviewed new project start")','''    n = s.add_parser("compile", help="detached attested LLVM object; not accepted-Pin native compilation")
    n.add_argument("--source",required=True)
    n.add_argument("--opt",choices=("O0","O2"),required=True)
    n.add_argument("--target",choices=("x86_64",),default="x86_64")
    n.add_argument("--output",required=True)
    t = s.add_parser("start", help="original reviewed new project start")''')
 src=replace(src,'            helper = path / "public-libraries-current.py"\n            manifest = path / "catalog-pure-values.json"\n            code = capture(helper, 1024*1024)\n            if hashlib.sha256(code).hexdigest() != CURRENT_LIBRARY_HELPER_SHA',f'''            unified = toolset=="current-unified-525"
            helper = path / ("public-libraries-unified-525.py" if unified else "public-libraries-current.py")
            expected_helper = {H(lb)!r} if unified else CURRENT_LIBRARY_HELPER_SHA
            manifest = path / "catalog-pure-values.json"
            code = capture(helper, 1024*1024)
            if hashlib.sha256(code).hexdigest() != expected_helper''')
 src=replace(src,'    if a.action == "start":','''    if a.action == "compile":
        if toolset!="current-unified-525" or a.locator or a.pin or c.get("locator") or c.get("pin") :
            return refuse("detached compile requires explicit unified525 context without locator/Pin overrides",code="E_SCOPE")
        # No native release/approval assertion; original detached compiler owns admission.
        if a.opt not in ("O0","O2"):
            return refuse("only actually reviewed O0/O2 in this initial source route",code="E_SCOPE")
        return call(base + ["--source", a.source, "--attestation",info["attestation"],"--attestation-sha256",info["attestation_sha256"],"-O",a.opt[1:],"--target",a.target,"-o",a.output])
    if a.action == "start":''')
 db=src.encode();launch=replace(original['bindlang'].decode(),DISPATCH,H(db)).encode()
 out={'bindlang':launch,'v24/bind-toolsets/dispatch.py':db,LEARN:raw,NEWLIB:lb}
 for n,b in out.items():ast.parse(b,filename=n)
 need(literal(db,'DEFAULT')=='current','old default must not change')
 oldrows=literal(original['v24/bind-toolsets/dispatch.py'],'TOOLSETS');newrows=literal(db,'TOOLSETS')
 need({k:v for k,v in newrows.items()if k!=NAME}==oldrows,'every original registry row unchanged')
 return original,out
def main():
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False);p.add_argument('--checkout',type=Path,required=True);p.add_argument('--bound-learner',type=Path,required=True);p.add_argument('--output',type=Path);a=p.parse_args()
 old,out=render(a.checkout,a.bound_learner)
 if a.output:
  need(a.output.is_absolute()and a.output.parent.resolve()==a.output.parent and not os.path.lexists(a.output) and not a.output.is_relative_to(a.checkout)and not a.checkout.is_relative_to(a.output),'fresh output outside checkout')
  a.output.mkdir(mode=0o700)
  for n,b in out.items():
   f=a.output/n;f.parent.mkdir(parents=True,exist_ok=True)
   with f.open('xb')as s:s.write(b)
   f.chmod(0o755 if n=='bindlang' else 0o644)
 print(json.dumps({'ok':True,'scope':'source proposal only; no setup, registration or authority','old_sha':{n:H(b)for n,b in old.items()},'new_sha':{n:H(b)for n,b in out.items()},'default':'current','old_rows_unchanged':True},indent=2))
if __name__=='__main__':
 try:main()
 except Exception as e:print(json.dumps({'ok':False,'code':'E_REGISTRY_SOURCE','error':str(e)}));sys.exit(2)
