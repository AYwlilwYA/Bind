#!/usr/bin/env python3
"""Detached research comparison, never an installer or replacement for Bind.

Uses only a fresh synthetic project made from already published source. Captures
the original full-Gate compile's actual child transport in temporary storage,
checks exact original inputs before physically copying a detached child kit,
and compares the original and experimental CLI on that same transport. The
only public-facing output is timing/verification JSON; no authority or binary
is exported by this script.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import pstats
import re
import runpy
import shutil
import stat
import statistics
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
MEASURED = "8c11a275dcf11eaaeb93aabf6e61d23d53a8b77d8c2f37dc2ba6d1220d4ad01f"
CANDIDATE = "4db825142236e48c007002b08119cafe821004cfcb683b91f81608d403a02f4a"
PATCH_SHA = "3129456226f9c44c94232a87ee60c6d67fb30ca58cdc96b0a303bb1e1618d833"
CORE = "72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8"
def need(ok, msg):
    if not ok:
        raise RuntimeError(msg)
def raw(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):
    return json.dumps(x, sort_keys=True, separators=(",",":"), ensure_ascii=False,
                      allow_nan=False).encode()
def read(p):
    return json.loads(p.read_bytes())

def apply_exact_patch(original, patch):
    """Apply reviewed unified diff without fuzzy matching or offset guessing."""
    before = original.splitlines(keepends=True)
    lines = patch.splitlines(keepends=True)
    need(lines[:2] == ["--- bind\n", "+++ bind\n"], "unexpected patch target")
    result, at, i = [], 0, 2
    while i < len(lines):
        m = re.match(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@\n$", lines[i])
        need(m is not None, "invalid hunk")
        old_start, old_count = int(m[1])-1, int(m[2] or 1)
        new_start, new_count = int(m[3])-1, int(m[4] or 1)
        need(at <= old_start <= len(before), "invalid hunk placement")
        result += before[at:old_start]
        at = old_start
        need(len(result) == new_start, "new hunk offset differs")
        i += 1
        used = made = 0
        while i < len(lines) and not lines[i].startswith("@@ "):
            row = lines[i]; i += 1
            need(row[0] in " +-", "invalid patch line")
            if row[0] in " -":
                need(at < len(before) and before[at] == row[1:], "old exact context differs")
                at += 1; used += 1
            if row[0] in " +":
                result.append(row[1:]); made += 1
        need((used, made) == (old_count, new_count), "hunk line counts differ")
    result += before[at:]
    return "".join(result)

def capture_internal(argv):
    """Normal Python observer of an unmodified actual CLI; no function replacement."""
    # Private subprocess only, never an installer or authority transport API.
    cli, output, scratch = map(Path, argv[:3])
    need(raw(cli) == MEASURED and output.parent == scratch and not output.exists(),
         "expected this experiment's original CLI and new temporary output")
    captured = []
    def observe(frame, event, arg):
        if event != "call" or frame.f_code.co_name != "run" or not frame.f_code.co_filename.endswith("/subprocess.py"):
            return
        p = frame.f_locals.get("popenargs", ())
        if not p or not isinstance(p[0], (list, tuple)):
            return
        cmd = list(map(str, p[0]))
        if len(cmd)>2 and cmd[:2] == [str(cli), "compile-large"]:
            need(not captured and "--source" in cmd and "--profile" in cmd
                 and cmd[cmd.index("--profile")+1] == "typed", "unexpected native child")
            s = Path(cmd[cmd.index("--source")+1])
            need(s.is_file() and s.name == "bundle.json"
                 and s.resolve().is_relative_to(scratch)
                 and s.parent.name.startswith("bind-large-workspace-"), "unexpected child transport path")
            blob = s.read_bytes()
            with output.open("xb") as f:
                f.write(blob)
            captured.append(hashlib.sha256(blob).hexdigest())
    sys.argv = [str(cli), *argv[3:]]
    sys.path.insert(0, str(cli.parent))
    sys.setprofile(observe)
    try:
        runpy.run_path(str(cli), run_name="__main__")
    finally:
        sys.setprofile(None)
        need(len(captured) == 1, "exact native child transport not observed")

def benchmark(a, root):
    # Import the published fixture inventory/independent ordinary model only.
    p = HERE.parent/"bind-native-medium-benchmark-research/benchmark.py"
    spec = importlib.util.spec_from_file_location("published_warehouse_model", p)
    model = importlib.util.module_from_spec(spec); spec.loader.exec_module(model)
    original_root = a.bind.parent.parent
    project = root/"project"; project.mkdir(mode=0o700)
    for n,h in model.FIXTURE_SHA.items():
        src = model.FIXTURE/n
        need(src.is_file() and not src.is_symlink() and raw(src) == h,
             "published synthetic source differs: "+n)
        (project/n).write_bytes(src.read_bytes())
    def call(cmd, home, cwd=project, expect_ok=True):
        home.mkdir(mode=0o700, exist_ok=True)
        env = {**os.environ, "HOME":str(home), "TMPDIR":str(root),
               "PYTHONDONTWRITEBYTECODE":"1", "LC_ALL":"C"}
        t = time.perf_counter()
        z = subprocess.run([str(v) for v in cmd], cwd=cwd, env=env,
                           capture_output=True, timeout=420)
        elapsed = time.perf_counter()-t
        x = json.loads(z.stdout)
        need((z.returncode==0)==expect_ok and x.get("ok")==expect_ok and not z.stderr,
             "actual command failed or did not refuse as expected")
        return x, elapsed

    home = root/"home-plan"
    plan,_ = call([a.bind,"project","plan","--text-source","modules.bind",
                   "--rules-text","rules.bind","--review","review.json",
                   "--text-package","App.Warehouse"],home)
    need(plan["approval_granted"] is False and not plan["workspace_created"]
         and raw(project/"review.json")==plan["review_sha256"],"actual plan differs")
    start,_ = call([a.bind,"project","start","--review","review.json",
                    "--accept-reviewed-rules","--review-sha256",plan["review_sha256"]],home)
    pin, policy = read(project/"pin.json"), read(project/"policy.json")
    need(start["program"]==pin and pin["revision"]==1 and len(policy["cases"])==14,
         "unexpected synthetic authority")
    def authority():
        return {n:raw(project/n) for n in (*model.FIXTURE_SHA,"program.sqlite",
                "policy.json","workspace.json","review.json","pin.json")}
    before = authority()
    transport = root/"captured-transport.json"
    def outer(label, take_transport):
        out, mf = root/(label+".elf"), root/(label+".manifest.json")
        args = ["compile-large-workspace","--workspace","workspace.json","--pin",
                "pin.json","--output",out,"--manifest",mf]
        cmd = ([sys.executable,"-B",Path(__file__).resolve(),"--capture",a.bind,
                transport,root,*args] if take_transport else [a.bind,*args])
        x,_ = call(cmd,home)
        m=read(mf)
        need(m["program"]==pin and m["stored_gate_sha256"]==m["fresh_gate_sha256"]
             and not m["gate_cache_used"] and raw(out)==m["artifact_sha256"]
             and x["artifact_sha256"]==m["artifact_sha256"] and authority()==before,
             "fresh original Gate or accepted identity differs")
        expected={v["id"]:v for v in policy["cases"]}
        need(len(m["native_case_receipts"])==14 and
             {v["id"] for v in m["native_case_receipts"]}==set(expected),"missing rule")
        for r in m["native_case_receipts"]:
            c=expected[r["id"]];v=model.oracle(c["args"])
            need(v==c["expected"]==r["actual"]["value"]
                 and r["actual"]["mode"]=="native_direct_shared_activation"
                 and r["actual"]["requested_mode"]=="native-required",
                 "independent Python model differs")
        out.unlink();mf.unlink()
        return m
    baseline=outer("original-full", True)
    need(raw(transport)==baseline["transport_source_sha256"],"captured child differs")

    # Exact physical detached copies. Do not create an install receipt or
    # share links with the original installation. Only the known experiment
    # admits this exact CLI and kit version.
    inventory=read(HERE/"copy-inputs.json")
    need(inventory["original_cli_sha256"]==MEASURED and
         inventory["candidate_cli_sha256"]==CANDIDATE,"inventory identity differs")
    kit=root/"kit";kit.mkdir(mode=0o700)
    for row in inventory["files"]:
        rel=Path(row["path"])
        need(not rel.is_absolute() and ".." not in rel.parts, "bad copy path")
        src=original_root/rel;dst=kit/rel
        need(src.is_file() and src.resolve()==src and raw(src)==row["sha256"]
             and src.stat().st_size==row["bytes"] and stat.S_IMODE(src.stat().st_mode)==row["mode"],
             "exact original copy input differs: "+str(rel))
        dst.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(src,dst);dst.chmod(row["mode"])
        need(raw(dst)==row["sha256"] and not os.path.samefile(src,dst), "copy differs")
    original=kit/"bind-public-cli-release-v186-next/bind"
    candidate=original.with_name("bind-candidate")
    patch=HERE/"experimental-parser.patch"
    need(raw(patch)==PATCH_SHA and raw(original)==MEASURED,"patch/original differs")
    candidate.write_text(apply_exact_patch(original.read_text(),patch.read_text()))
    candidate.chmod(0o755);need(raw(candidate)==CANDIDATE,"candidate source differs")
    def reference(m):
        b=m["actual_build"]
        # Replace only the known generated scratch path components. Exact
        # machine/object bytes, dependencies, checks and audit remain compared.
        trace=[]
        for path in b["actual_link_input_trace"]:
            pref=re.escape(str(root))+"/bind-compile-large-[a-z0-9_]{8}/"
            path=re.sub("^"+pref,"<child-scratch>/",path)
            path=re.sub(r"^<child-scratch>/bind-v36-typed-aot-[a-z0-9_]{8}/",
                        "<child-scratch>/<link-scratch>/",path)
            trace.append(path)
        return {**{k:v for k,v in m.items() if k not in ("actual_build","authenticated_cache")},
                "actual_build":{**{k:v for k,v in b.items() if k not in
                ("actual_link_input_trace","partitions","timings","translation_seconds",
                 "partition_hits","encoded_regions","reused_regions")},
                "actual_link_input_trace":trace,
                "partitions":[{k:v for k,v in p.items() if k not in
                  ("key_sha256","hit","encoded_regions","reused_regions")} for p in b["partitions"]]}}
    expected=None;timings=[]
    exes={"original":original,"candidate":candidate}
    for i in range(a.repeats):
        order=("original","candidate") if i%2==0 else ("candidate","original")
        for group in ("uncached","cold","warm"):
            for kind in order:
                with tempfile.TemporaryDirectory(dir=root,prefix="trial-") as td:
                    out,mf=Path(td)/"result.elf",Path(td)/"manifest.json"
                    args=[sys.executable,"-B",exes[kind],"compile-large","--source",transport,"--profile",
                          "typed","--output",out,"--manifest",mf]
                    if group!="uncached":args+=["--cache"]
                    h=root/f"home-{i}-{kind}-{'uncached' if group=='uncached' else 'cache'}"
                    x,t=call(args,h);m=read(mf);b=m["actual_build"]
                    need(raw(out)==x["artifact_sha256"]==m["artifact_sha256"]==baseline["artifact_sha256"]
                         and m["checked_ir_sha256"]==baseline["checked_ir_sha256"]
                         and m["core_sha256"]==CORE and b["independent_check"]==baseline["native_transport_manifest"]["actual_build"]["independent_check"]
                         and b["linked_image_audit"]==baseline["native_transport_manifest"]["actual_build"]["linked_image_audit"]
                         and b["no_interpreted_native_fallback"],"native/IR/audit differs")
                    if expected is None:expected=reference(m)
                    else:need(expected==reference(m),"actual child result differs")
                    if group=="warm":need(b["reused_regions"]==27 and b["encoded_regions"]==0
                         and b["partition_hits"]==3,"warm cache differs")
                    else:need(b["reused_regions"]==0 and b["encoded_regions"]==27,"cold build differs")
                    timings.append({"repeat":i+1,"kind":kind,"group":group,"wall_seconds":t,
                        "encoded_regions":b["encoded_regions"],"reused_regions":b["reused_regions"],
                        "partition_hits":b["partition_hits"]})
    # A separate instrumented actual candidate command verifies the narrow
    # guard was really active, rather than silently timing a full-parser fallback.
    with tempfile.TemporaryDirectory(dir=root,prefix="profile-") as td:
        d=Path(td);out,mf=d/"result.elf",d/"manifest.json";pf=d/"profile.pstats"
        x,_=call([sys.executable,"-B","-m","cProfile","-o",pf,candidate,"compile-large",
                  "--source",transport,"--profile","typed","--output",out,"--manifest",mf],
                 root/"home-profile")
        m=read(mf);need(raw(out)==baseline["artifact_sha256"] and reference(m)==expected,
                        "profiled candidate result differs")
        rows=pstats.Stats(str(pf)).stats
        need(any(n=="add_parser" and f.endswith("/argparse.py") and v[1]==1
                 for (f,l,n),v in rows.items()),"specialized parser not actually selected")

    # Paired refusal probes. In particular, real invalid authenticated cache
    # entries are not silently treated as misses.
    bad_schema=root/"bad-schema.json";bad_schema.write_text('{"schema":"not-bind"}')
    bad_entry=root/"bad-entry.json";s=read(transport);s["entry"]["def"]="NoSuchSyntheticEntry";bad_entry.write_bytes(canon(s))
    bad_json=root/"bad-json.json";bad_json.write_text('{"schema":"bind-bundle-v1","schema":"duplicate"}')
    controls=[]
    specs=[("bad-schema",bad_schema,[],"E_SCOPE"),("bad-entry",bad_entry,[],"E_LINK"),
           ("duplicate-json",bad_json,[],"E_INPUT"),
           ("conflicting-cache-flags",transport,["--cache","--legacy-cache"],"E_INPUT"),
           ("existing-output",transport,[],"E_OUTPUT"),
           ("unsupported-cache",transport,["--cache"],"E_TARGET_UNSUPPORTED"),
           ("tampered-cache",transport,["--cache"],"E_CACHE")]
    for label,source,extra,code in specs:
        replies=[]
        for kind,exe in exes.items():
            with tempfile.TemporaryDirectory(dir=root,prefix="control-") as td:
                out,mf=Path(td)/"output.elf",Path(td)/"manifest.json"
                h=root/f"control-home-{kind}"
                if label=="existing-output":out.write_bytes(b"synthetic marker")
                if label=="tampered-cache":
                    h=root/f"home-{a.repeats-1}-{kind}-cache"
                    [record,*_]=sorted((h/".cache/bind-large-native-v88-current").glob("typed-module-*.json"))
                    record.write_bytes(b'{"synthetic":"tampered"}');bad=raw(record)
                args=[sys.executable,"-B",exe,"compile-large","--source",source,"--profile",
                      "typed-project" if label=="unsupported-cache" else "typed",
                      "--output",out,"--manifest",mf,*extra]
                x,_=call(args,h,expect_ok=False)
                need(x["code"]==code and not mf.exists(),"unexpected refusal")
                if label=="existing-output":need(out.read_bytes()==b"synthetic marker","output overwritten")
                else:need(not out.exists(),"refused compile published ELF")
                if label=="tampered-cache":need(raw(record)==bad,"invalid record silently changed")
                replies.append(x)
        need(replies[0]==replies[1],"original/candidate refusal differs")
        controls.append({"case":label,"code":code,"equal":True})
    final=outer("original-full-final",False)
    for k in ("program","source_sha256","checked_ir_sha256","artifact_sha256","stored_gate_sha256",
              "fresh_gate_sha256","approved_spec_sha256","native_case_receipts"):
        need(final[k]==baseline[k],"final real outer Gate differs")
    for row in inventory["files"]:
        need(raw(original_root/row["path"])==raw(kit/row["path"])==row["sha256"],
             "original or projected input changed")
    return {"ok":True,"scope":"detached child only; original full outer Gate; no installation or candidate whole-workspace speed claim",
            "repeats":a.repeats,"timings":timings,"controls":controls,
            "medians_seconds":{k:{g:statistics.median(v["wall_seconds"] for v in timings if v["kind"]==k and v["group"]==g)
                 for g in ("uncached","cold","warm")}for k in exes},"same_native_IR_ELF_checks":True,
            "original_full_gate_rechecked":True,"guard_selected_actual_candidate":True,
            "not_all_inputs_proved":True}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bind",type=Path,required=True)
    p.add_argument("--scratch-parent",type=Path,default=Path(tempfile.gettempdir()))
    p.add_argument("--repeats",type=int,default=3)
    p.add_argument("--accept-synthetic-rules",action="store_true",required=True)
    a=p.parse_args()
    need(platform.system()=="Linux" and platform.machine() in ("x86_64","amd64")
         and sys.version_info[:3]==(3,12,16),"exact measured Linux AMD64/CPython 3.12.16 scope required")
    need(a.bind.is_absolute() and a.bind.is_file() and raw(a.bind)==MEASURED and 1<=a.repeats<=5,
         "provide exact installed measured V186 CLI; do not change an installation to run this research")
    a.bind=a.bind.resolve(strict=True)
    need(a.bind.parent.name=="bind-public-cli-release-v186-next"
         and shutil.disk_usage(a.scratch_parent).free>=100*1024**2,"wrong source kit or insufficient space")
    with tempfile.TemporaryDirectory(prefix="bind-child-research-",dir=a.scratch_parent) as td:
        report=benchmark(a,Path(td).resolve())
    print(json.dumps(report,sort_keys=True,indent=2))

if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--capture":capture_internal(sys.argv[2:])
    else:main()
