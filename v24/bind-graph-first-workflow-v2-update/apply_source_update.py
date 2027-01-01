#!/usr/bin/env python3
"""Create a new, exact graph-first CLI source directory from the public V145 learning projection.
No build, execution, installed manifest, program database, Pin or approval is copied.
"""
import argparse, hashlib, json, os, stat
from pathlib import Path, PurePosixPath

HERE=Path(__file__).resolve().parent
BOOT_SHA="6f6d0693249c8e24951baf4c5a862905098c9504d1ff884354820b09b54a96ec"

def sha(b): return hashlib.sha256(b).hexdigest()
def need(x,m):
    if not x: raise ValueError(m)
def rel(s):
    p=PurePosixPath(s)
    need(not p.is_absolute() and p.parts and all(x not in ("",".","..") for x in p.parts),"invalid relative path")
    return p
def read_exact(p,digest,size=None,mode=None):
    st=p.lstat()
    need(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_nlink==1, "expected ordinary exact file: "+str(p))
    if mode is not None: need(stat.S_IMODE(st.st_mode)==mode,"mode differs: "+str(p))
    if size is not None: need(st.st_size==size,"size differs: "+str(p))
    need(st.st_size<=4*1024*1024,"unexpected large source file")
    b=p.read_bytes(); again=p.lstat()
    need((st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)==(again.st_dev,again.st_ino,again.st_size,again.st_mtime_ns,again.st_ctime_ns) and sha(b)==digest,"source identity differs: "+str(p))
    return b
def write(p,b,mode):
    p.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
    with os.fdopen(fd,'wb') as f:
        f.write(b);f.flush();os.fsync(f.fileno());os.fchmod(f.fileno(),mode)
    need(p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==mode,"new source readback mismatch")
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--source",required=True,type=Path)
    a.add_argument("--output",required=True,type=Path)
    x=a.parse_args(); source=x.source.absolute(); dest=x.output.absolute()
    need(source.is_dir() and source.resolve()==source,"exact source directory required")
    need(dest.parent.resolve(strict=True)==dest.parent and not os.path.lexists(dest) and not dest.is_relative_to(source) and not source.is_relative_to(dest),"new output directory outside source required")
    boot=HERE.parent/"bind-source-local-bootstrap-draft"/"BOOTSTRAP-SOURCES.json"
    bb=read_exact(boot,BOOT_SHA); table=json.loads(bb)
    base={r['target']:r for r in table['rows'] if r['root']=='source'}
    need(len(base)==473,"exact source inventory")
    meta=json.loads(read_exact(HERE/'V145-OVERLAY.json','cb4b337f014676afc34a8082fd4cc85b16f2305aaf68cbf430a6a2717b4ca8ef'))
    cli=meta['cli_dir']
    need(meta['baseline_bootstrap_map_sha256']==BOOT_SHA and cli=='bind-public-cli-release-v145-next' and len(meta['rows'])==15,"exact update scope")
    mods={}
    for row in meta['rows']:
        n=str(rel(row['path'])); key=cli+'/'+n
        need(key not in mods and ((key in base and base[key]['sha256']==row['old']) or (key not in base and row['old'] is None)),"exact base hash differs: "+key)
        mods[key]=row
    old_bytes={}
    for k,row in base.items():
        rel(k);old_bytes[k]=read_exact(source/k,row['sha256'],row['bytes'],int(row['mode'],8))
    payload={}
    for k,row in mods.items():
        p=HERE/'source-local-v145'/str(rel(row['path']))
        payload[k]=read_exact(p,row['new'],row['bytes'])
    # Source files only; caches and unrelated files are deliberately not copied.
    dest.mkdir(mode=0o700)
    for k,row in sorted(base.items()):
        write(dest/k,payload.get(k,old_bytes[k]),int(mods[k]['mode'],8) if k in mods else int(row['mode'],8))
    for k,row in sorted(mods.items()):
        if k not in base:write(dest/k,payload[k],int(row['mode'],8))
    print(json.dumps({"status":"source_overlay_materialized","source_files":len(base|mods),"changed_files":len(mods),"cli":str(dest/cli/'bind'),"installation_verified":False,"authority_granted":False},ensure_ascii=False))
if __name__=="__main__":main()
