"""Same graph/input independent process benchmark, with wait4 per-process RSS.

No Python reference is linked into the native CLI or AOT artifact. Phase
times are actual measurements from each executable; process walls include
startup/loader/serialization. Results are not per-token measurements.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import statistics
import signal
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]
REF=Path(os.environ.get("BIND_VR_REFERENCE",str(ROOT.parent/"bind-vr-frozen-1241")))
BIN=ROOT/"build/bind"
GRAPH=ROOT/"examples/bootstrap_sample.json"


def measured(argv,cwd=ROOT,timeout=240):
    # wait4 returns actual per-child RSS (Linux ru_maxrss KiB), rather than
    # process-global RUSAGE_CHILDREN high water from previous benchmarks.
    with tempfile.TemporaryFile() as out,tempfile.TemporaryFile() as err:
        start=time.perf_counter_ns()
        process=subprocess.Popen(list(map(str,argv)),cwd=cwd,stdout=out,stderr=err,
                                 env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"},start_new_session=True)
        try:
            deadline=time.monotonic()+timeout
            while True:
                waited,stat,rusage=os.wait4(process.pid,os.WNOHANG)
                if waited:
                    process.returncode=os.waitstatus_to_exitcode(stat)
                    break
                if time.monotonic()>=deadline:
                    os.killpg(process.pid,signal.SIGKILL)
                    process.wait()
                    raise TimeoutError(f"benchmark process exceeded {timeout}s")
                time.sleep(0.0005)
        finally:
            if process.returncode is None:
                try:os.killpg(process.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                process.wait()
        wall=(time.perf_counter_ns()-start)/1e6
        out.seek(0);err.seek(0)
        response=out.read().decode("utf-8");diagnostic=err.read().decode("utf-8")
        if process.returncode:
            raise RuntimeError(f"{argv[0]} exit={process.returncode}\n{response[:1500]}\n{diagnostic[:1500]}")
        return {"wall_ms":wall,"rss_kib":rusage.ru_maxrss,"user_cpu_s":rusage.ru_utime,
                "system_cpu_s":rusage.ru_stime,"response":json.loads(response)}


def summarize(rows):
    return {"samples":rows,"median_wall_ms":statistics.median(r["wall_ms"] for r in rows),
            "median_peak_rss_kib":statistics.median(r["rss_kib"] for r in rows),
            "median_phase_ns":{key:statistics.median(r["response"]["timing_ns"][key] for r in rows)
                              for key in rows[0]["response"].get("timing_ns",{})}}


def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--output",default=str(ROOT/"build/benchmark.json"))
    a.add_argument("--repeats",type=int,default=3)
    a.add_argument("--sizes",nargs="+",type=int,default=[1000,10000,100000])
    args=a.parse_args()
    if not REF.is_dir():raise RuntimeError("frozen reference not available")
    if args.repeats<1 or any(n<0 or n>10_000_000 for n in args.sizes):raise ValueError("invalid benchmark sizes")
    p=Path(args.output)
    if p.exists():raise FileExistsError(p)
    result={"complete":False,"graph":str(GRAPH.name),"graph_sha256":hashlib.sha256(GRAPH.read_bytes()).hexdigest(),
            "reference_sha256":hashlib.sha256((REF/"runtime/engine.py").read_bytes()).hexdigest(),
            "native_cli_sha256":hashlib.sha256(BIN.read_bytes()).hexdigest(),
            "description":"pure sum loop, same source and stable-port argument; process walls + actual code phase timings and per-process RSS. Dispatch counts differ across runtimes.",
            "cases":[]}
    def write():
        p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    write()
    try:
        with tempfile.TemporaryDirectory() as d:
            elf=Path(d)/"sum-native"
            built=measured([BIN,"compile",GRAPH,elf])
            result["compile"]=built
            result["artifact_sha256"]=hashlib.sha256(elf.read_bytes()).hexdigest()
            result["artifact_bytes"]=elf.stat().st_size
            result["artifact_elf_header"]=subprocess.check_output(["readelf","-h",str(elf)],text=True)
            symbols=subprocess.check_output(["nm","-C",str(elf)],text=True)
            result["native_evidence"]={"generated_native_function":"bind_aot_fn_" in symbols,
                                       "vm_dispatch_linked":"bind::VM::call(" in symbols,
                                       "frontend_lower_linked":"bind::lower(" in symbols}
            assert result["native_evidence"]=={"generated_native_function":True,"vm_dispatch_linked":False,"frontend_lower_linked":False}
            write()
            for n in args.sizes:
                stable_args=json.dumps({"source":n})
                expected=n*(n+1)//2
                runs={"python_reference":[],"native_vm":[],"native_aot":[]}
                # Interleave different orders on repeated runs. Each is a new
                # process, no reused answer cached from a previous invocation.
                methods=[("python_reference",[sys.executable,"-B",ROOT/"experiments/reference_driver.py",REF,GRAPH,stable_args]),
                         ("native_vm",[BIN,"run",GRAPH,"--args",stable_args,"--budget","100000000"]),
                         ("native_aot",[elf,stable_args,"100000000"])]
                for iteration in range(args.repeats):
                    order=methods[iteration%3:]+methods[:iteration%3]
                    for name,argv in order:
                        row=measured(argv)
                        assert row["response"]["ok"] and row["response"]["value"]==expected,(name,row)
                        runs[name].append(row)
                case={"n":n,"value":expected,**{k:summarize(v) for k,v in runs.items()}}
                result["cases"].append(case);write()
                print(json.dumps({"n":n,**{k:{"wall_ms":case[k]["median_wall_ms"],
                                             "rss_kib":case[k]["median_peak_rss_kib"]} for k in runs}},sort_keys=True),flush=True)
        result["complete"]=True;write()
    except BaseException as error:
        result["failure"]=repr(error);write();raise

if __name__=="__main__":
    if not __debug__:raise RuntimeError("benchmark requires assertions")
    main()
