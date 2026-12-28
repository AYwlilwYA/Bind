"""Direct native self-host compiler user command. No Stage0 fallback.

This is transport and build glue only. The explicitly selected native Bind
compiler ELF runs in an empty directory (PATH unavailable), receives the
original graph/bundle as JSON data, performs compilation itself and returns
the source descriptor. The fixed builder invokes the local C++ toolchain on
that exact output. The executable result runs independently.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
MAX_INPUT=64*1024*1024
def write_new(path,data):
    with Path(path).open("xb") as f:f.write(data)
def jsonbytes(x):return (json.dumps(x,ensure_ascii=False,separators=(",",":"))+"\n").encode()
def bounded_json(path):
    with Path(path).open("rb") as f:b=f.read(MAX_INPUT+1)
    if len(b)>MAX_INPUT:raise ValueError("input exceeds 64 MiB")
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError("duplicate JSON key "+k)
            d[k]=v
        return d
    return json.loads(b,object_pairs_hook=unique)
def sha(b):return hashlib.sha256(b).hexdigest()
def positive(s):
    n=int(s)
    if not 0<n<=2**63-1:raise argparse.ArgumentTypeError("expected positive signed-64-bit integer")
    return n
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--compiler",required=True,type=Path,help="actual native Bind compiler ELF; no automatic Stage0 fallback")
    p.add_argument("--interface",choices=("source","source-profile"),default="source-profile",help="source-only frozen waves1–3; unified profile compiler later")
    p.add_argument("--profile",choices=("sync","async"),default="sync")
    p.add_argument("--compiler-budget",type=positive,default=1000000000)
    p.add_argument("--provider-lock",type=Path,help="explicit host-owned expected C object SHA lock for async target")
    p.add_argument("--jobs",type=int,choices=(1,2),default=1)
    s=p.add_subparsers(required=True,dest="command")
    for name in ("check","translate","compile","run"):
        q=s.add_parser(name);q.add_argument("source",type=Path)
        if name in ("translate","compile"):q.add_argument("output",type=Path)
        if name=="run":
            q.add_argument("--args-file",required=True,type=Path);q.add_argument("--budget",type=positive,default=100000000)
            q.add_argument("--allow-host",choices=("builtin-c",));q.add_argument("--allow-callback",choices=("builtin-c.i64",))
    a=p.parse_args()
    compiler=a.compiler.resolve()
    if not compiler.is_file() or not os.access(compiler,os.X_OK):
        raise ValueError("--compiler must select an existing executable local ELF")
    with compiler.open("rb") as f:
        if f.read(4)!=b"\x7fELF":raise ValueError("--compiler must select an existing executable local ELF")
    if a.interface=="source" and a.profile!="sync":raise ValueError("this source-only compiler interface is synchronous")
    if a.command in ("translate","compile") and os.path.lexists(a.output):raise ValueError("output already exists")
    if a.command=="run" and a.profile=="sync" and (a.allow_host or a.allow_callback):raise ValueError("sync target cannot grant host capabilities")
    # JSON parsing is transport only; the actual native compiler owns and
    # executes all source/typing/lowering/codegen semantics.
    source=bounded_json(a.source)
    if a.command=="run":target_args=bounded_json(a.args_file)
    with tempfile.TemporaryDirectory(prefix=".selfhost-user-",dir=ROOT) as td:
        w=Path(td);empty=w/"compiler-cwd";empty.mkdir();arg=w/"compiler-args.json"
        envelope={"source":source}
        if a.interface=="source-profile":envelope["profile"]=a.profile
        write_new(arg,jsonbytes(envelope))
        cp=subprocess.run([str(compiler),"--args-file",str(arg),str(a.compiler_budget)],cwd=empty,
            env=dict(os.environ,PATH="/nonexistent"),capture_output=True,timeout=1800)
        try:reply=json.loads(cp.stdout)
        except Exception:raise RuntimeError(f"native compiler produced no valid JSON; exit {cp.returncode}: {cp.stderr[-2000:]!r}")
        if cp.returncode or not reply.get("ok"):
            print(json.dumps(reply,ensure_ascii=False));return 1
        descriptor=reply.get("value")
        if not isinstance(descriptor,dict) or descriptor.get("ok") is not True:
            print(json.dumps(descriptor,ensure_ascii=False));return 1
        expected="bind-selfhost-async-cpp-v1" if a.profile=="async" else "bind-selfhost-cpp-v1"
        if descriptor.get("kind")!="cpp" or descriptor.get("runtime")!=expected or not isinstance(descriptor.get("source"),str):
            raise RuntimeError("actual compiler descriptor profile mismatch; no interpreter fallback")
        receipt={"ok":True,"mode":"native_bind_selfhost","compiler_sha256":sha(compiler.read_bytes()),
                 "source_transport_sha256":sha(jsonbytes(source)),"actual_compiler_dispatches":reply.get("steps"),"profile":a.profile,
                 "generated_source_sha256":sha(descriptor["source"].encode()),"compiler_PATH":"nonexistent"}
        if a.command=="check":print(json.dumps(dict(receipt,status="checked_and_codegen_supported"),ensure_ascii=False));return 0
        generated=w/"descriptor.json";write_new(generated,cp.stdout)
        if a.command=="translate":
            write_new(a.output,cp.stdout);print(json.dumps(dict(receipt,descriptor_sha256=sha(cp.stdout)),ensure_ascii=False));return 0
        out=a.output.absolute() if a.command=="compile" else w/"target"
        split="units" in descriptor
        if a.profile=="async" and (not split or not a.provider_lock):raise ValueError("async build requires actual emitted units and explicit provider lock")
        if a.profile=="sync" and a.provider_lock:raise ValueError("sync build does not grant foreign provider")
        builder=ROOT/"experiments"/("build_generated_units.py" if split else "build_generated.py")
        command=[sys.executable,str(builder),str(generated),str(out),"--timeout","360"]
        if split:command.extend(["--jobs",str(a.jobs)])
        if a.profile=="async":command.extend(["--provider-lock",str(a.provider_lock.resolve())])
        build=subprocess.run(command,cwd=w,capture_output=True,timeout=2400)
        if build.returncode:raise RuntimeError("actual local target build failed: "+build.stderr.decode(errors="replace")[-3000:])
        build_receipt=json.loads(build.stdout)
        assert build_receipt["ok"] and build_receipt["artifact_sha256"]==sha(out.read_bytes())
        receipt["build"]=build_receipt
        if a.command=="compile":
            print(json.dumps(receipt,ensure_ascii=False));return 0
        argfile=w/"target-args.json";write_new(argfile,jsonbytes(target_args))
        if a.profile=="async":
            command=[str(out),"--args-file",str(argfile),"--budget",str(a.budget)]
            if a.allow_host:command.extend(["--allow-host",a.allow_host])
            if a.allow_callback:command.extend(["--allow-callback",a.allow_callback])
        else:command=[str(out),"--args-file",str(argfile),str(a.budget)]
        target=subprocess.run(command,cwd=empty,env=dict(os.environ,PATH="/nonexistent"),capture_output=True,timeout=1800)
        actual=json.loads(target.stdout)
        print(json.dumps({"ok":target.returncode==0 and bool(actual.get("ok")),"compiler":receipt,"execution":actual},ensure_ascii=False))
        return 0 if target.returncode==0 and actual.get("ok") else 1
if __name__=="__main__":
    try:raise SystemExit(main())
    except (ValueError,OSError,RuntimeError,subprocess.TimeoutExpired) as e:
        print(json.dumps({"ok":False,"code":"E_TOOL","error":str(e)},ensure_ascii=False));raise SystemExit(1)
