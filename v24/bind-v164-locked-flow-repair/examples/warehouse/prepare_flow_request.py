#!/usr/bin/env python3
"""Map the educational independent flow intent to actual stable call anchors.
No DB access, CLI execution, policy modification, approval, Gate or commit.
Read an actual local static catalogue returned by the original read-only tool.
"""
import argparse,hashlib,json,os,re,stat,sys
from pathlib import Path
SCHEMA="bind.standard-locked-call-flow-reference-v1"
ROOT="App.Warehouse@1::main"
MODULES={"load_stock":"catalog","validate_order":"orders","audit_order":"audit","reserve":"reservation"}
CASE_IDS=("two_line_reservation","two_line_high_audit")
INTENT_SHA="794a781cd8a09bc55bb491c12fe9296ce1d8d3c08fc0bb99ffacccba39c91a82"
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
def capture(p,limit):
    p=p.absolute();need(p.resolve(strict=True)==p,"use an exact non-symlink input path")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
    with os.fdopen(fd,"rb")as f:
        a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and 0<a.st_size<=limit,"bounded regular input")
        b=f.read(limit+1);z=os.fstat(f.fileno())
    ident=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    need(len(b)==a.st_size and ident(a)==ident(z)==ident(p.lstat()),"input changed during read")
    return p,b,ident(a)
def parse(b):
    def pairs(v):
        r={}
        for k,x in v:
            need(k not in r,"duplicate JSON key: "+k);r[k]=x
        return r
    return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda x:need(False,"nonfinite JSON"))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--catalog",type=Path,required=True,help="actual static call-flow-reference.json")
    p.add_argument("--pin",type=Path,default=Path("pin.json"),help="same explicitly selected accepted pin used by catalogue")
    p.add_argument("--intent",type=Path,default=Path("independent-flow-intent.json"))
    p.add_argument("--output",type=Path,required=True,help="NEW request; no overwrite")
    a=p.parse_args()
    cat_cap=capture(a.catalog,4*1024*1024);pin_cap=capture(a.pin,65536);intent_cap=capture(a.intent,65536)
    report=parse(cat_cap[1]);pin=parse(pin_cap[1]);intent=parse(intent_cap[1])
    need(type(pin)is dict and set(pin)=={"store_id","revision","snapshot_sha256","source_sha256","source_schema"} and type(pin["revision"])is int and pin["revision"]>0,"exact accepted Pin")
    need(type(report)is dict and report.get("ok")is True and report.get("status")=="STATIC_CATALOG_ONLY" and report.get("program")==pin,"actual static catalogue for same selected Pin required")
    need(report.get("execution_performed")is False and report.get("approval_granted")is False and report.get("database_write")is False and report.get("publication")=="NOT_PUBLISHED" and report.get("independent_reference_authority")=="SEPARATE_EXPLICIT_NOT_APPROVED","only original unapproved nonexecuting catalogue")
    # This helper is an open, fixed educational fixture, not a general
    # intent inference engine. Its independent desired counts/order are inputs.
    need(sha(intent_cap[1])==INTENT_SHA and set(intent)==set(CASE_IDS),"exact separately authored educational flow intent")
    need(intent[CASE_IDS[0]]["audit_level"]==1 and intent[CASE_IDS[1]]["audit_level"]==2,"independent example contexts")
    cat=report["catalog"];need({v["id"]for v in cat["locked_dependencies"]}=={"Bind.Data.Index","Bind.Data.MapPatch"},"actual exact two library identities")
    selected={}
    for n,module in MODULES.items():
        matched=[v for v in cat["anchors"]if v["caller"]==ROOT and v["callee"]=="App.Warehouse@1::"+n]
        need(len(matched)==1,"no unique exact direct call anchor for "+n)
        v=matched[0]
        need(v["caller_module"]=="app" and v["callee_module"]==module and v["boundary"]=="APP","unexpected actual caller/callee module ownership")
        need(type(v["node_id"])is str and bool(re.fullmatch(r"N[1-9][0-9]*",v["node_id"])) and type(v["node_sha256"])is str and bool(re.fullmatch(r"[0-9a-f]{64}",v["node_sha256"])),"exact actual stable call NodeID and fingerprint")
        selected[n]=v
    need(len({v["node_id"]for v in selected.values()})==len(selected),"distinct stable call anchors required")
    def occurrence(n,count):
        need(n in selected and type(count)is int and count==1,"fixed independent required call count")
        v=selected[n];return {"node_id":v["node_id"],"node_sha256":v["node_sha256"],"count":count}
    def relation(x,y):
        need(x in selected and y in selected and x!=y,"explicit independent ordered call pair")
        return {"from":selected[x]["node_id"],"to":selected[y]["node_id"],"kind":"same_direct_parent_return_before_activation"}
    cases=[]
    for cid in CASE_IDS:
        z=intent[cid]
        need(set(z)=={"audit_level","counts","relations"} and set(z["counts"])==set(selected) and z["relations"]==[["load_stock","validate_order"],["validate_order","audit_order"],["audit_order","reserve"]],"exact independent fixed teaching intent")
        cases.append({"case_id":cid,"occurrences":[occurrence(n,z["counts"][n])for n in MODULES],"relations":[relation(x,y)for x,y in z["relations"]]})
    request={"schema":SCHEMA,"cases":cases,"repair":{"family":"app-root-i64-ge-missing-call-v1","max_candidates":2}}
    out=a.output.absolute();need(out.parent.is_dir() and out.parent.resolve()==out.parent and not os.path.lexists(out),"new output required, no overwrite")
    # Check all exact inputs again before making only the new request file.
    for cap,limit in ((cat_cap,4*1024*1024),(pin_cap,65536),(intent_cap,65536)):
        need(capture(cap[0],limit)==cap,"original input changed")
    b=canon(request)
    fd=os.open(out,os.O_WRONLY|os.O_EXCL|os.O_CREAT|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    with os.fdopen(fd,"wb")as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(out.resolve()==out and capture(out,65536)[1]==b,"request output differs")
    print(json.dumps({"ok":True,"scope":"independent detached proposal request only; not approval or acceptance","request_file":str(out),"request_sha256":sha(b),"actual_call_anchors":{k:{"node_id":v["node_id"],"node_sha256":v["node_sha256"]}for k,v in selected.items()},"independent_case_ids":list(CASE_IDS)},ensure_ascii=False,indent=2))
if __name__=="__main__":
    try:main()
    except (ValueError, OSError, KeyError, TypeError)as e:
        print("STOP: "+str(e),file=sys.stderr);sys.exit(1)
