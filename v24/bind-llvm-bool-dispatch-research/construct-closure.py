#!/usr/bin/env python3
"""Build exact candidate source map in memory, no source tree or registration."""
import argparse,hashlib,json,re,stat,difflib
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
C=lambda o:json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
BASE='e8879082a398f007f0be470ea8dfdef9200741cc8c35b0452e9495557430f87a'
P='bind-public-cli-release-v169-next/'
ADAPTER=P+'local_llvm_compile.py'
HELP=P+'llvm_local_bool_return.py'
LOWER=P+'llvm_lower_bool_return_schema4.py'
HELP_SHA='73f54fcbcf2710043456bdf2e9aceafef9b90bbc0df2aa79ac8bc9cc98e98ace'
LOWER_SHA='de8172c9a34d79861e4afa2b28df2aaea2c391d4eb8a767e02e73d9e5f6deff6'
PIN=re.compile(rb'(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])')
def main():
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False);p.add_argument('--base',type=Path,required=True);p.add_argument('--candidate-modules',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 raw={};modes={}
 for f in a.base.rglob('*'):
  assert not f.is_symlink() and f.resolve()==f
  if f.is_dir():continue
  st=f.stat();assert stat.S_ISREG(st.st_mode) and st.st_nlink==1
  path=f.relative_to(a.base).as_posix();raw[path]=f.read_bytes();modes[path]=oct(stat.S_IMODE(st.st_mode));assert modes[path]in ('0o644','0o755')
 agg=lambda fs,ms:H(C({p:[H(b),ms[p]]for p,b in fs.items()}))
 assert len(raw)==524 and agg(raw,modes)==BASE
 old=raw[ADAPTER];assert H(old)=='bf25008683c6d906eba973afad16f525eea15d01fde007cc9c7cf3e6bbe15fd4'
 helper=(a.candidate_modules/'llvm_local_bool_return.py').read_bytes();lower=(a.candidate_modules/'llvm_lower_bool_return_schema4.py').read_bytes()
 assert H(helper)==HELP_SHA and H(lower)==LOWER_SHA and HELP not in raw and LOWER not in raw
 before=b"""  if signed:
   scope,data,build,proof,obj=original.compile_signed_i64_schema4(root=root,here=here,w=w,ir=ir,ih=ih,level=level,captured=captured,files=None,parse=parse,canon=canon,need=need)
"""
 after=f"""  if signed:
   if any(f.get('returns')=={{'kind':'bool'}} for f in fs):
    # New explicit detached research branch, only actual independently checked schema4.
    adapter=here/'llvm_local_bool_return.py'
    _,zi=capture(adapter,MiB,need,'{HELP_SHA}',keep=False)
    need(adapter not in captured and zi[0][:2] not in {{v[0][:2]for v in captured.values()}},'E_ENGINE','distinct exact Boolean optimizer adapter')
    captured[adapter]=zi
    import llvm_local_bool_return as bool_adapter
    need(Path(bool_adapter.__file__).resolve()==adapter and bool_adapter.original is original,'E_ENGINE','exact independent Boolean optimizer adapter')
    scope,data,build,proof,obj=bool_adapter.compile_bool(root=root,here=here,w=w,ir=ir,ih=ih,level=level,captured=captured,parse=parse,canon=canon,need=need)
   else:
    scope,data,build,proof,obj=original.compile_signed_i64_schema4(root=root,here=here,w=w,ir=ir,ih=ih,level=level,captured=captured,files=None,parse=parse,canon=canon,need=need)
""".encode()
 assert old.count(before)==1;local=old.replace(before,after)
 direct={ADAPTER:local};digests={H(b).encode():[]for b in raw.values()}
 for n,b in raw.items():digests[H(b).encode()].append(n)
 refs={p:{n for h in PIN.findall(b)for n in digests.get(h,[])}for p,b in raw.items()}
 affect={ADAPTER}
 while True:
  more=affect|{p for p,r in refs.items()if r&affect}
  if more==affect:break
  affect=more
 left=set(affect);done={};levels=[];changes={};mapping={}
 while left:
  ripe=sorted(p for p in left if not refs[p]&left);assert ripe,'hash closure cycle'
  for p in ripe:
   b=direct.get(p,raw[p])
   z=PIN.sub(lambda m:mapping.get(m.group(),m.group()),b);oh=H(raw[p]);nh=H(z)
   assert oh!=nh and len(digests[oh.encode()])==1
   done[p]=z;changes[p]=[oh,nh];mapping[oh.encode()]=nh.encode()
  left-=set(ripe);levels.append(ripe)
 data={p:done.get(p,b)for p,b in raw.items()};data[HELP]=helper;data[LOWER]=lower
 mm={**modes,HELP:'0o644',LOWER:'0o644'};assert len(data)==526
 assert all(not(set(PIN.findall(b))&set(mapping))for p,b in data.items())
 assert all(data[p]==raw[p] for p in raw if p not in affect)
 assert data[P+'ordinary_llvm_compile.py']==raw[P+'ordinary_llvm_compile.py'] and data[P+'llvm_lower_signed_i64_schema4.py']==raw[P+'llvm_lower_signed_i64_schema4.py'] and data[P+'source_core_build.py']==raw[P+'source_core_build.py']
 assert all((a.base/p).read_bytes()==b for p,b in raw.items())
 report={'scope':'in-memory exact independent 526 source candidate, no complete tree/setup/official registration','base_aggregate':BASE,'new_aggregate':agg(data,mm),'source_files':526,'added':{HELP:[HELP_SHA,'0o644'],LOWER:[LOWER_SHA,'0o644']},'levels':levels,'changed_paths':changes,'old_formal_adapter_unchanged':H(raw[P+'ordinary_llvm_compile.py']),'old_signed_lower_unchanged':H(raw[P+'llvm_lower_signed_i64_schema4.py']),'builder_unchanged':H(raw[P+'source_core_build.py']),'new_cli_sha':H(data[P+'bind'])}
 with (a.output/'SOURCE-MAP.json').open('xb')as f:f.write(C(report)+b'\n')
 with (a.output/'local-compile-bool.patch').open('xb')as f:f.write(b''.join(difflib.diff_bytes(difflib.unified_diff,old.splitlines(keepends=True),local.splitlines(keepends=True),fromfile=b'a/local_llvm_compile.py',tofile=b'b/local_llvm_compile.py')))
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
