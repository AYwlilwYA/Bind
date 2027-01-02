#!/usr/bin/env python3
"""Verify every independently reviewed rule through saved ordinary Pin and Core IR.

The app is synthetic, separately accepted by its operator; never approves or
writes a graph. Takes already generated original source-local flow evidence.
"""
import hashlib,json,os,subprocess,sys
from pathlib import Path
B,CORE,PROJECT,FLOW,OUT=map(Path,sys.argv[1:])
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
J=lambda p:json.loads(p.read_bytes())
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
assert not OUT.exists() and OUT.parent.is_dir()
OUT.mkdir(mode=0o700)
p=PROJECT
before={k:H(p/k)for k in ("locator.json","pin.json","policy.json","program.sqlite")}
pin=J(p/"pin.json")
flow=J(FLOW/"call-flow-reference.json")
assert flow["program"]==pin and flow["ok"] is True and flow["status"]=="STATIC_CATALOG_ONLY" and not flow["execution_performed"] and not flow["database_write"] and not flow["approval_granted"]
assert H(CORE)==flow["local_core_sha256"]
checked=FLOW/"checked"; ir=checked/"checked-ir.json"; ih=H(ir)
source=J(checked/"source-check.stdout");tr=J(checked/"source-translate.stdout"); independent=J(checked/"independent-check-ir.stdout")
assert tr["ir"]==J(ir) and all(x["checked_ir_sha256"]==ih and x["ok"] and x["independent_transport_verified"] for x in (source,tr,independent))
assert independent["source_sha256"] is None and independent["checked_ir_raw_sha256"]==ih
results=[]
def run(name,argv,ok=True):
    q=subprocess.run([str(x)for x in argv],capture_output=True,timeout=180,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
    (OUT/(name+".argv.json")).write_bytes(canonical([str(x) for x in argv]))
    (OUT/(name+".stdout")).write_bytes(q.stdout)
    (OUT/(name+".stderr")).write_bytes(q.stderr)
    (OUT/(name+".rc")).write_text(str(q.returncode))
    result=json.loads(q.stdout)
    assert (q.returncode==0)==ok and result["ok"] is ok and not q.stderr,(name,result)
    return result
for case in J(p/"policy.json")["cases"]:
    name=case["id"];args=OUT/(name+".args.json");args.write_bytes(canonical(case["args"]))
    normal=run(name+"-saved",[B,"project","source-local","run","--locator",p/"locator.json","--local-pin",p/"pin.json","--args-file",args])
    other=run(name+"-ir",[CORE,"run-ir",ir,"--expect-ir-sha",ih,"--revision",pin["revision"],"--args-file",args,"--budget",5000000])
    a=normal["core"]
    assert normal["program"]==pin and not normal["host_granted"] and a["checked_ir_sha256"]==ih==other["checked_ir_sha256"] and other["source_kind"]=="checked_ir_only"
    assert a["value"]==other["value"]==case["expected"] and a["steps"]==other["steps"] and a["effect_mask"]==other["effect_mask"]==0
    results.append({"id":name,"case":case["expected"]["case"],"steps":a["steps"],"expected_sha256":hashlib.sha256(canonical(case["expected"])).hexdigest()})
assert before=={k:H(p/k)for k in before}
(OUT/"summary.json").write_bytes(canonical({"ok":True,"rule_count":len(results),"saved_runs":len(results),"independent_ir_runs":len(results),"checked_ir_sha256":ih,"store_unchanged":True,"results":results}))
