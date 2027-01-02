#!/usr/bin/env python3
"""Run actual original check/translate/check-ir/source/IR for each old/new entry.
Raw receipts are gzip JSONL to preserve exact UTF-8 stdout without thousands
of small files. Independent expected-matrix.json must already exist.
"""
import gzip,json,hashlib,os,subprocess,sys
from pathlib import Path
B,CORE,LIB,EXPECTED,OUT=map(Path,sys.argv[1:])
assert not OUT.exists();OUT.mkdir(mode=0o700)
scratch=OUT/"scratch";scratch.mkdir()
H=lambda b:hashlib.sha256(b).hexdigest()
C=lambda x:json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
J=lambda p:json.loads(p.read_bytes())
groups={"values":("Bind.Std@9","Bind.Std.Pure.Values@1"),"pointer":("Bind.JSON.Pointer@1","Bind.JSON.Pointer@2"),"merge":("Bind.JSON.MergePatch@1","Bind.JSON.MergePatch@2"),"decimal":("Bind.Decimal.Fixed@2","Bind.Decimal.Fixed@3")}
expected=J(EXPECTED)
assert len(expected)==105 and len({(x["group"],x["entry"])for x in expected})==15
results=[];mismatches=[];contexts=[];unsupported=[]
def run(log,key,args,allow_break=False):
    argv=list(map(str,args))
    z=subprocess.run(argv,capture_output=True,timeout=180,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
    # Save verbatim JSON/stdout and stderr as strings, checked decoding.
    log.write(C({"key":key,"argv":argv,"rc":z.returncode,"stdout":z.stdout.decode(),"stderr":z.stderr.decode(),"stdout_sha256":H(z.stdout)})+b"\n");log.flush()
    r=json.loads(z.stdout)
    if allow_break and z.returncode and not r.get("ok") and not z.stderr and r.get("code")=="E_LIBRARY_LOCK" and r.get("evidence",{}).get("checker",{}).get("core",{}).get("code")=="E_OP" and r.get("error")=="selected entry check failed: unknown activation break":
        return r
    if z.returncode or not r.get("ok") or z.stderr:
        raise RuntimeError(str((key,z.returncode,r.get("code"),r.get("error"),r.get("message"))))
    return r
def floor():
    total=sum(p.stat().st_blocks*512 for p in OUT.parent.parent.rglob("*")if p.is_file())
    free=os.statvfs(OUT.parent.parent).f_bavail*os.statvfs(OUT.parent.parent).f_frsize
    tfree=os.statvfs("/tmp").f_bavail*os.statvfs("/tmp").f_frsize
    assert total<7*1024*1024 and free>=1568*1024*1024 and tfree>=1568*1024*1024,("budget",total,free,tfree)
with gzip.open(OUT/"entry-receipts.jsonl.gz","xb")as receipts,gzip.open(OUT/"run-receipts.jsonl.gz","xb")as log:
    for group,entry in dict.fromkeys((x["group"],x["entry"])for x in expected):
        candidates=[x for x in expected if x["group"]==group and x["entry"]==entry]
        bycase={x["id"]:[]for x in candidates}
        for version,coordinate in zip(("old","new"),groups[group]):
            prefix=f"{group}/{entry}/{version}"
            pkgfile=LIB/(coordinate+".json");pkg=J(pkgfile)
            lockfile=scratch/"lock.json"
            if lockfile.exists():lockfile.unlink()
            lock_result=run(receipts,prefix+"/package-lock",[B,"package-lock","--package",pkgfile,"--package-entry",entry,"--library-dir",LIB,"--output",lockfile,"--core",CORE,"--core-sha256",H(CORE.read_bytes())],allow_break=group=="decimal" and entry=="parse")
            if not lock_result.get("ok"):
                unsupported.append({"group":group,"entry":entry,"version":version,"coordinate":coordinate,"code":"E_LIBRARY_LOCK","underlying_code":"E_OP","reason":"unknown activation break","cases_not_run":len(candidates)})
                continue
            lock=J(lockfile);assert lock_result["lock"]==lock
            deps=[row["id"]+"@"+row["version"]for row in lock["packages"]]
            if version=="new":assert "Bind.Std@9"not in deps
            check_cli=run(receipts,prefix+"/ordinary-check",[B,"check","--package",pkgfile,"--package-entry",entry,"--library-dir",LIB,"--library-lock",lockfile,"--language-profile","pure-typed-exits-v37"])
            packages=[pkg]
            for row in lock["packages"]:
                obj=J(LIB/(row["id"]+"@"+row["version"]+".json"))
                assert H(C(obj))==row["sha256"];packages.append(obj)
            bundle={"schema":"bind-bundle-v1","entry":{"package":pkg["id"],"version":pkg["version"],"def":entry},"packages":packages}
            src=scratch/"bundle.json";src.write_bytes(C(bundle));sh=H(src.read_bytes())
            assert check_cli["engine"]["sha256"]==H(CORE.read_bytes())and check_cli["library_input"]["derived_bundle_sha256"]==sh
            base=[src,"--expect-source-sha",sh,"--revision",1]
            a=run(receipts,prefix+"/source-check",[CORE,"check",*base]);t=run(receipts,prefix+"/translate",[CORE,"translate",*base])
            ir=scratch/"checked-ir.json";ir.write_bytes(C(t["ir"]));ih=H(ir.read_bytes())
            c=run(receipts,prefix+"/independent-check-ir",[CORE,"check-ir",ir,"--expect-ir-sha",ih,"--revision",1])
            assert a["source_sha256"]==t["source_sha256"]==sh and c["source_sha256"]is None and c["checked_ir_raw_sha256"]==ih
            assert all(x["checked_ir_sha256"]==ih and x["independent_transport_verified"] for x in (a,t,c))
            assert a["effect_mask"]==c["effect_mask"]==0 and not a["requires_atomic"] and not c["requires_atomic"] and not a["may_pause"] and not c["may_pause"]
            assert check_cli["core"]["checked_ir_sha256"]==ih
            # Selected-entry checked IR, not a claim about old whole mixed source.
            contexts.append({"group":group,"entry":entry,"version":version,"coordinate":coordinate,"source_sha256":sh,"checked_ir_sha256":ih,"deps":deps,"functions":a["functions"],"effect_mask":a["effect_mask"]})
            for case in candidates:
                args=scratch/"args.json";args.write_bytes(C(case["args"]))
                label=prefix+"/"+case["id"]
                x=run(log,label+"/source",[CORE,"run",*base,"--args-file",args,"--budget",50000000])
                y=run(log,label+"/ir",[CORE,"run-ir",ir,"--expect-ir-sha",ih,"--revision",1,"--args-file",args,"--budget",50000000])
                assert x["checked_ir_sha256"]==y["checked_ir_sha256"]==ih and y["source_kind"]=="checked_ir_only" and x["value"]==y["value"] and x["steps"]==y["steps"] and x["effect_mask"]==y["effect_mask"]==0
                got=x["value"]
                if got!=case["expected"]:mismatches.append({"group":group,"entry":entry,"case":case["id"],"version":version,"actual":got,"expected":case["expected"]})
                bycase[case["id"]].append({"version":version,"value":got,"steps":x["steps"]})
            floor()
        for case in candidates:
            pair=bycase[case["id"]]
            if not pair:
                assert group=="decimal" and entry=="parse" and len([x for x in unsupported if x["entry"]==entry])==2
                continue
            a,b=pair;assert a["value"]==b["value"],(group,entry,case["id"],a,b)
            results.append({"group":group,"entry":entry,"id":case["id"],"expected_match":a["value"]==case["expected"],"old_steps":a["steps"],"new_steps":b["steps"]})
        floor()
# Scratch transient source/IR/arguments only; exact derivation hashes and
# raw translate IR/argv/receipts retained. Preserve scratch on failure.
for p in scratch.iterdir():p.unlink()
scratch.rmdir()
summary={"ok":not mismatches and not unsupported,"supported_matrix_ok":not mismatches,"unsupported":unsupported,"cases":len(results),"exported_entries":15,"contexts":contexts,"actual_source_runs":2*len(results),"actual_ir_runs":2*len(results),"old_new_values_equal":True,"mismatches":mismatches,"results":results}
(OUT/"summary.json").write_bytes(C(summary))
assert not mismatches,mismatches
if unsupported:sys.exit(2)
