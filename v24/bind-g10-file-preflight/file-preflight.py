#!/usr/bin/env python3
"""Read-only file capability diagnosis for registered Bind 0.1 tools.

It does not grant files, run programs, accept policies, migrate projects, or
fall back to the OS/Python. It uses the original tool identity resolver or
the original formal file cases command. A successful diagnosis is NOT approval.
"""
import argparse
import hashlib
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

ENV={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"}
LAUNCHER_SHA="9fb0b4860516c3d90063e8192085a8574e36d358aee50079fb6cadb53b358c62"
FORMAL_SHA="8c11a275dcf11eaaeb93aabf6e61d23d53a8b77d8c2f37dc2ba6d1220d4ad01f"
RUNNER="import sys;raw=sys.argv[1];sys.argv=sys.argv[2:];exec(compile(raw,sys.argv[0],'exec'),{'__name__':'__main__','__file__':sys.argv[0],'__package__':None})"
KNOWN={
 ("61bbfedbc34303156fb592cf34b28336afa37c0c","470d487cec811f3ec7ad3a4343a77985c0f94d730f62543bc2dc4e29ab3ec2e7"):"legacy",
 ("e74da824a14642047a4e4a0b4311345570f8056b","09323715f697dce7248789717c8419b815e7865ce937f5d059abb259f8370345"):"current",
 ("243b4ef967f247abf620f1a9934e7e8c0e89570d","be34f2f07e225e22a5bac4aca766687506801201baeb949d7c54433092aa2ec3"):"current-flow",
}
SCHEMA="bind-file-preflight-v1"

def need(ok,msg):
    if not ok: raise ValueError(msg)

def capture(path,limit):
    need(path.is_absolute() and path.resolve(strict=True)==path,"explicit non-symlink path required")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    key=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_size,x.st_mtime_ns,x.st_ctime_ns,x.st_nlink)
    try:
        a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and 0<a.st_size<=limit,"bounded regular single-link file required")
        with os.fdopen(fd,"rb",closefd=False)as f: raw=f.read(limit+1)
        need(len(raw)==a.st_size and key(a)==key(os.fstat(fd))==key(path.lstat())and path.resolve(strict=True)==path,"file changed during capture")
        return raw
    finally: os.close(fd)

def strict(raw):
    def pairs(rows):
        d={}
        for k,v in rows:
            need(k not in d,"duplicate JSON field")
            d[k]=v
        return d
    def nonfinite(_):raise ValueError("nonfinite JSON field")
    d=json.loads(raw,object_pairs_hook=pairs,parse_constant=nonfinite)
    need(type(d)is dict,"JSON object required")
    return d

def digest(raw):return hashlib.sha256(raw).hexdigest()
def emit(d,rc=0):
    print(json.dumps({"schema":SCHEMA,**d},ensure_ascii=False))
    return rc

def execute(argv):
    p=subprocess.run(list(map(str,argv)),env=ENV,capture_output=True,timeout=180)
    need(len(p.stdout)<=4*1024*1024,"unexpected original response size")
    d=strict(p.stdout)
    need(type(d.get("ok"))is bool and (p.returncode==0)==d["ok"],"unexpected original response status")
    return d,p.returncode

def source(args):
    need(not args.directory and not args.pin and args.repo is not None,"source context requires --repo; --directory/--pin belong to formal file projects")
    ctx=Path(args.context).absolute();repo=Path(args.repo).absolute();need(repo.resolve(strict=True)==repo and repo.is_dir(),"exact checkout required")
    initial=capture(ctx,65536);c=strict(initial)
    need(c.get("schema")=="bindlang-source-local-context-v1" and c.get("repo")==str(repo),"source context checkout differs")
    launcher=repo/"bindlang";raw=capture(launcher,1024*1024);need(digest(raw)==LAUNCHER_SHA,"unknown launcher identity; no fallback")
    d,rc=execute([sys.executable,"-I","-S","-B","-c",RUNNER,raw.decode("utf8"),launcher,"--context",ctx,"tool-info"])
    need(capture(ctx,65536)==initial and capture(launcher,1024*1024)==raw,"source context or launcher changed")
    if rc:
        return emit({"ok":False,"code":d.get("code","E_ENGINE"),"error":"Original tool-info refused; no file access","original_response":{"ok":False,"code":d.get("code")}},rc)
    identity=(d.get("public_commit"),d.get("source_aggregate"))
    need(identity in KNOWN and d.get("official_install")is False and d.get("authority_granted")is False,"unexpected tool-info identity")
    out={"ok":args.action=="diagnose","toolset":KNOWN[identity],"official_install":False,"source_identity":{"public_commit":identity[0],"source_aggregate":identity[1]},"file_route_supported":False,"host_granted":False,"program_run":False,"approval_granted":False,"scope":"pure source-local values; no actual file provider authority","next":"Use a real independently verified V186 formal file project and original project file review-text/start-text/run; no implicit fallback. Importing a CSV/JSON library only provides pure value transformations."}
    if args.action=="require-file":out.update(code="E_SCOPE",error="Selected public source-local tool has no supported ordinary file-I/O route")
    return emit(out,0 if args.action=="diagnose" else 1)

def formal(args):
    need(not args.repo and args.directory,"formal diagnosis requires explicit --directory; not the source checkout")
    b=Path(args.installed_bind).absolute();directory=Path(args.directory).absolute()
    before=capture(b,4*1024*1024);need(digest(before)==FORMAL_SHA and b.parent.name=="bind-public-cli-release-v186-next" and b.name=="bind","only exact V186 verified formal file entry; no fallback")
    need(directory.resolve(strict=True)==directory and directory.is_dir(),"explicit real formal file project directory required")
    argv=[b,"project","file","cases","--directory",directory]
    if args.pin:argv.extend(["--pin",Path(args.pin).absolute()])
    d,rc=execute(argv)
    need(capture(b,4*1024*1024)==before,"formal CLI changed")
    if rc:
        return emit({"ok":False,"code":d.get("code","E_ENGINE"),"error":"Original formal file cases query refused; no grants","host_granted":False,"approval_granted":False},rc)
    need(d.get("grant_required_per_run")=="stdlib-stream" and type(d.get("cases"))is list and d["cases"] and type(d.get("program"))is dict,"exact formal file cases query response required")
    return emit({"ok":True,"toolset":"formal-v186","official_cli_sha256":FORMAL_SHA,"file_route_supported":True,"scope":"existing exact bounded inventory CSV selection contract; not generic host I/O","original_gate_case_count":len(d["cases"]),"required_explicit_per_run_grant":"stdlib-stream","host_granted":False,"program_run":False,"approval_granted":False,"next":"Use original project file run with actual approved finite case or separate explicit approved property-contract digest and --grant stdlib-stream --input INPUT --output NEW_OUTPUT; no automatic grant or approval"})

def main(argv):
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    route=p.add_mutually_exclusive_group(required=True)
    route.add_argument("--context",help="explicit original public bindlang context")
    route.add_argument("--installed-bind",help="explicit exact verified formal V186 executable")
    p.add_argument("--repo",help="explicit actual checkout for source context")
    p.add_argument("--directory",help="existing accepted formal file project, never auto discovered")
    p.add_argument("--pin",help="optional exact accepted formal Pin")
    p.add_argument("action",choices=("diagnose","require-file"))
    a=p.parse_args(argv)
    return source(a) if a.context else formal(a)

if __name__=="__main__":
    try:raise SystemExit(main(sys.argv[1:]))
    except (ValueError,KeyError,OSError,subprocess.SubprocessError)as e:
        raise SystemExit(emit({"ok":False,"code":"E_FILE_PREFLIGHT","error":str(e),"host_granted":False,"approval_granted":False},2))
