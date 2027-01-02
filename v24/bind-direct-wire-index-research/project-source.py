#!/usr/bin/env python3
"""Project tested wire-index research into a NEW independent source tree.

No Store, attestation, accepted program, installed package or runtime authority
is created. This does not replace a learner, select a new engine automatically,
or claim an official installation. The existing public current-flow projector
must produce the exact supported 522-file base first.
"""
import argparse,collections,ctypes,hashlib,json,os,re,stat,sys,tempfile
from pathlib import Path

BASE='be34f2f07e225e22a5bac4aca766687506801201baeb949d7c54433092aa2ec3'
TARGET='4631a1163289a439f4855f8c97ad6a5a76ed867024a265d1d3f2a457e49d5bf7'
PATCH_SHA='b3cbc35596dd84759313f0b62efa42ce84540f63dc23eca52b2e48bc89da49d1'
MAP_SHA='44b19e3d551c1cf9696d4c892a444318298344ad5bfbeab03cf45deaf6b46c4e'
OLD_DIRECT='2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08'
NEW_DIRECT='ac9c3ce00219bc171ea94f815fcdabd95ccdb7c0ddfe31d85683382b89263385'
BUILDER='79d783401d9fefd4dca8d6dda2c3e823edb119bc0b2e598a0365ccd82d7cbfa6'
DIRECT='bind-public-cli-release-v169-next/standard_direct_large.py'
THIS=Path(__file__).resolve().parent
HASH=re.compile(rb'(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def H(b):return hashlib.sha256(b).hexdigest()
def C(o):return json.dumps(o,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def inv(path):
 need(path.is_absolute() and path.resolve()==path and path.is_dir() and not path.is_symlink(),'exact independent source directory')
 files={};modes={}
 for p in path.rglob('*'):
  need(not p.is_symlink() and p.resolve()==p,'symlink or alias in source')
  if p.is_dir():continue
  need(p.is_file()and p.stat().st_size<=2*1024*1024,'bounded regular source file')
  k=p.relative_to(path).as_posix();b=p.read_bytes();m=oct(stat.S_IMODE(p.stat().st_mode))
  need(m in ('0o644','0o755'),'unexpected source mode')
  files[k]=b;modes[k]=m
  need(len(files)<=522,'extra source file')
 return files,modes
def agg(files,modes):return H(C({k:[H(v),modes[k]]for k,v in files.items()}))
def apply_patch(old,patch):
 lines=patch.splitlines(keepends=True);src=old.splitlines(keepends=True)
 need(lines[:2]==[b'--- a/standard_direct_large.py\n',b'+++ b/standard_direct_large.py\n'],'exact patch labels')
 i=2;j=0;out=[]
 while i<len(lines):
  m=re.fullmatch(rb'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@.*\n',lines[i])
  need(m is not None,'exact hunk header')
  oldpos=int(m[1])-1;newpos=int(m[3])-1;oldcount=int(m[2]or b'1');newcount=int(m[4]or b'1')
  need(j<=oldpos<=len(src),'ordered old hunk positions');out.extend(src[j:oldpos]);j=oldpos
  need(len(out)==newpos,'exact new hunk position');i+=1;used=made=0
  while i<len(lines)and not lines[i].startswith(b'@@ '):
   q=lines[i];need(q[:1]in (b' ',b'+',b'-'),'invalid exact hunk line')
   if q[:1]in (b' ',b'-'):
    need(j<len(src) and src[j]==q[1:],'patch context differs, no fuzz');j+=1;used+=1
   if q[:1]in (b' ',b'+'):out.append(q[1:]);made+=1
   i+=1
  need(used==oldcount and made==newcount,'hunk count mismatch')
 out.extend(src[j:]);return b''.join(out)
def project(base):
 F,M=inv(base)
 need(len(F)==522 and sum(map(len,F.values()))==8050977 and agg(F,M)==BASE,'exact public current-flow 522-source input required; no caches or altered source')
 patch=(THIS/'direct-wire-index.patch').read_bytes();raw_map=(THIS/'SOURCE-MAP.json').read_bytes()
 need(H(patch)==PATCH_SHA and H(raw_map)==MAP_SHA,'exact public patch and map')
 spec=json.loads(raw_map)
 need(H(F[DIRECT])==OLD_DIRECT,'base direct module differs')
 candidate=apply_patch(F[DIRECT],patch);need(H(candidate)==NEW_DIRECT,'patched byte identity differs')
 hashes=collections.defaultdict(list)
 for k,b in F.items():hashes[H(b)].append(k)
 refs={k:{z for h in HASH.findall(b)for z in hashes.get(h.decode(),[])}for k,b in F.items()}
 seen={DIRECT};levels=[[DIRECT]]
 while True:
  rows=sorted(k for k,v in refs.items()if k not in seen and v&seen)
  if not rows:break
  levels.append(rows);seen.update(rows)
 need(len(seen)==93 and levels==spec['levels'],'exact transitive static guard closure differs')
 working=set();done={};changes={}
 def materialize(k):
  if k in done:return done[k]
  if k not in seen:return F[k]
  need(k not in working,'hash closure has cycle');working.add(k)
  b=candidate if k==DIRECT else F[k];replacements={}
  for t in sorted(refs[k]&seen):
   need(t!=k,'unexpected self reference')
   old,new=H(F[t]),H(materialize(t))
   if old!=new:
    need(old not in replacements or replacements[old]==new,'conflicting hash change')
    need(all(H(materialize(p))==new for p in hashes[old]),'aliased source hash changes ambiguously')
    replacements[old]=new
  x=HASH.sub(lambda m:replacements.get(m.group().decode(),m.group().decode()).encode(),b)
  need((x==candidate)if k==DIRECT else (x!=b and len(x)==len(b)),'only direct implementation can change beyond exact static digest replacement')
  changes[k]={'old_sha':H(F[k]),'new_sha':H(x),'literal_rebindings':replacements}
  need(changes[k]==spec['changes'][k],'exact per-source reviewed closure differs: '+k)
  working.remove(k);done[k]=x;return x
 G={k:materialize(k)for k in F}
 need(set(changes)==set(spec['changes'])==seen,'incomplete map')
 need(len(G)==522 and sum(map(len,G.values()))==8051529 and agg(G,M)==TARGET,'exact output aggregate differs')
 builder='bind-public-cli-release-v169-next/source_core_build.py'
 need(H(F[builder])==H(G[builder])==BUILDER,'builder input policy identity differs')
 return F,M,G
def require_external_output(base,output):
 need(base.name=='source' and base.parent.name=='tool','expected actual current-flow tool/source layout')
 flow=base.parent.parent
 repo=THIS.parent.parent
 need(output.is_absolute()and output.resolve()==output and not output.exists()and output.parent.is_dir(),'new exact non-existing output path required')
 need(not output.is_relative_to(flow)and not flow.is_relative_to(output),'output must be outside the old learning root')
 need(not output.is_relative_to(repo)and not repo.is_relative_to(output),'output must be outside the repository')
 # Recognized installation or learning markers also protect other roots.
 # No private descriptor is read or modified.
 markers=('.git','learning-current.json','learning.json','projection-receipt.json','SCOPED-RECEIPT.json','PACK-MANIFEST.json')
 need(not any((p/m).exists()or(p/m).is_symlink()for p in output.parents for m in markers),'output must be outside existing repository, installation or learning roots')
def no_replace(source,destination):
 # Linux/WSL atomic rename without replacing an existing file/directory,
 # including one created after preflight. If the host/filesystem lacks this
 # operation, refuse; do not fall back to a replacing rename.
 need(sys.platform.startswith('linux'),'atomic no-replace publishing requires Linux/WSL')
 libc=ctypes.CDLL(None,use_errno=True)
 need(hasattr(libc,'renameat2'),'host lacks atomic no-replace rename')
 f=libc.renameat2
 f.argtypes=(ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint);f.restype=ctypes.c_int
 if f(-100,os.fsencode(source),-100,os.fsencode(destination),1)!=0:
  e=ctypes.get_errno();raise OSError(e,os.strerror(e))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base-source',required=True,type=Path)
 group=p.add_mutually_exclusive_group(required=True);group.add_argument('--output-source',type=Path);group.add_argument('--verify-candidate',type=Path)
 a=p.parse_args();base=a.base_source;F,M,G=project(base)
 if a.verify_candidate is not None:
  output=a.verify_candidate;actual,m=inv(output);need(output!=base and actual==G and m==M,'candidate differs from exact generated sources')
 else:
  output=a.output_source
  require_external_output(base,output)
  # Publish complete output only after byte/mode verification. Existing source
  # remains untouched even on a failure.
  with tempfile.TemporaryDirectory(prefix='bind-wire-index-generation-',dir=output.parent)as temp:
   stage=Path(temp)/'source';stage.mkdir()
   for k,b in G.items():
    q=stage/k;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b);q.chmod(int(M[k],8))
   actual,m=inv(stage);need(actual==G and m==M and inv(base)==(F,M),'source verification failed')
   no_replace(stage,output)
 need(inv(base)==(F,M),'base changed while being observed')
 print(json.dumps({'ok':True,'source_files':522,'old_aggregate':BASE,'new_aggregate':TARGET,'changed_paths':93,'source_only':True,'authority_granted':False,'host_granted':False,'native_admitted':False,'formal_installation_claimed':False},sort_keys=True))
if __name__=='__main__':
 try:main()
 except Exception as e:print(json.dumps({'ok':False,'code':'E_SOURCE_PROJECTION','error':str(e)},ensure_ascii=False));sys.exit(2)
