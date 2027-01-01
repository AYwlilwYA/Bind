#!/usr/bin/env python3
"""Generate a detached V165 order-repair request from this example's local graph.
No database reads, program edits, approval, CLI invocation or commit.
"""
import argparse,hashlib,json,re,sys
from pathlib import Path
SCHEMA="bind.standard-locked-call-flow-reference-v1"
INTENT_SHA="52779e5aebee18df2db65465d3a1af1d2a9e8d7354f9a6be55205434e4516d6c"
ROOT="App.Warehouse@1::main"
MODULES={"check_stock":"stock_policy","check_permission":"access_policy"}
CASE_ORDER=("two_line_reservation","stock_denied","permission_denied")
CASES=set(CASE_ORDER)
def need(ok,msg):
    if not ok:raise ValueError(msg)
def load(p,limit):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=limit,"invalid bounded input: "+str(p))
    raw=p.read_bytes()
    def pairs(xs):
        result={}
        for k,v in xs:
            need(k not in result,"duplicate JSON key")
            result[k]=v
        return result
    return json.loads(raw,object_pairs_hook=pairs),raw
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--static",type=Path,required=True)
    p.add_argument("--pin",type=Path,required=True)
    p.add_argument("--intent",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    report,_=load(a.static,4*1024*1024)
    pin,_=load(a.pin,65536)
    intent,raw=load(a.intent,65536)
    need(hashlib.sha256(raw).hexdigest()==INTENT_SHA,"use the separate unmodified synthetic flow intent")
    need(report.get("ok") is True and report.get("status")=="STATIC_CATALOG_ONLY" and report.get("program")==pin and report.get("execution_performed") is False,"static catalogue must describe this current accepted Pin")
    need(report.get("approval_granted") is False and report.get("database_write") is False and report.get("publication")=="NOT_PUBLISHED" and report.get("independent_reference_authority")=="SEPARATE_EXPLICIT_NOT_APPROVED","catalogue must not confer approval")
    c=report["catalog"]
    need({x["id"]for x in c["locked_dependencies"]}=={"Bind.Data.Index","Bind.Data.MapPatch"},"expected two locked libraries")
    selected={}
    for name,module in MODULES.items():
        matches=[x for x in c["anchors"] if x["caller"]==ROOT and x["callee"]=="App.Warehouse@1::"+name]
        need(len(matches)==1,"missing or ambiguous stable call: "+name)
        x=matches[0]
        need(x["caller_module"]=="app"and x["callee_module"]==module and x["boundary"]=="APP","unexpected call scope")
        need(isinstance(x["node_id"],str)and bool(x["node_id"])and re.fullmatch(r"[0-9a-f]{64}",x["node_sha256"])is not None,"missing stable node identity/digest")
        selected[name]=x
    need(len({x["node_id"]for x in selected.values()})==2,"distinct stable call identities required")
    need(set(intent)==CASES,"expected all three independent selected rule IDs")
    def occurrence(n,count):
        x=selected[n];return {"node_id":x["node_id"],"node_sha256":x["node_sha256"],"count":count}
    def relation(a,b):
        return {"from":selected[a]["node_id"],"to":selected[b]["node_id"],"kind":"same_direct_parent_return_before_activation"}
    requests=[]
    for case_id in CASE_ORDER:
        z=intent[case_id]
        need(z=={"counts":{"check_permission":1,"check_stock":1},"relations":[["check_stock","check_permission"]]},"unexpected independent rule: "+case_id)
        requests.append({"case_id":case_id,"occurrences":[occurrence(n,z["counts"][n])for n in ("check_stock","check_permission")],"relations":[relation(a,b)for a,b in z["relations"]]})
    req={"schema":SCHEMA,"cases":requests,"repair":{"family":"app-adjacent-total-call-order-swap-v1","max_candidates":2}}
    b=json.dumps(req,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
    with a.output.open("xb") as f:f.write(b)
    print("Current Pin: "+str(pin.get("revision"))+"; stable nodes: "+", ".join(k+"="+x["node_id"]for k,x in selected.items()))
    print("Detached request SHA256: "+hashlib.sha256(b).hexdigest()+"; no approval or commit.")
if __name__=="__main__":
    try:main()
    except Exception as e:
        print("STOP: "+str(e),file=sys.stderr);sys.exit(1)
