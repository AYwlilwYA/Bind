#!/usr/bin/env python3
"""Create local graph requests for the exact published V166 warehouse example.

Read-only graph queries through the real CLI; no direct database access, preview,
commit or approval. The independent flow mode uses authored example rules.
"""
import argparse,hashlib,json,os,re,subprocess,sys
from pathlib import Path
ROOT="App.Warehouse@1::"
SCHEMA="bind.standard-locked-call-flow-reference-v1"
INTENT_SHA="60edcce42a1cb20040bbecc186eea25298f1eefabf88caf9450cb40732579a90"
ORDER=("roles","quota","catalogue","orders","reserve")
NAMES={"roles":"role_allowed","quota":"within_limit","catalogue":"load_stock","orders":"validate_order","reserve":"reserve"}
EXPECTED={
    "two_line_reservation":dict(zip(ORDER,(1,1,1,1,1))),
    "role_denied":dict(zip(ORDER,(1,0,0,0,0))),
    "duplicate_order":dict(zip(ORDER,(1,1,1,1,0))),
}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def parse(raw):
    def pairs(xs):
        out={}
        for k,v in xs:
            need(k not in out,"duplicate JSON key")
            out[k]=v
        return out
    return json.loads(raw,object_pairs_hook=pairs)
def load(p,limit):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=limit,"invalid bounded input: "+str(p))
    b=p.read_bytes()
    return parse(b),b
def save(p,req):
    b=json.dumps(req,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
    with p.open("xb")as f:f.write(b)
    print("Read-only request SHA256: "+hashlib.sha256(b).hexdigest())
    print("No approval, preview or commit performed.")
def edit(a,pin):
    b=a.bind
    need(b.is_absolute() and b.is_file()and os.access(b,os.X_OK),"use the exact absolute installed Bind executable, not Bash bind")
    def q(relation,**kw):
        argv=[str(b),"query","--standard","bind-0.1","--workspace",str(a.workspace),"--pin",str(a.pin),"--request",json.dumps({"relation":relation,**kw},separators=(",",":"))]
        z=subprocess.run(argv,capture_output=True,timeout=120,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
        need(len(z.stdout)<=4*1024*1024,"unexpected query response size")
        r=parse(z.stdout)
        need(z.returncode==0 and r.get("ok") is True and r.get("program")==pin,"query failed or no longer matches this Pin: "+str(r.get("code")))
        return r
    cap=q("standard-development-capabilities")
    need(cap["request_fields_besides_op"]["standard_replace_expression_v1"]=="node_id old_node_sha value" and "locked" in cap["scope"],"this genuine locked-workspace editing capability is required")
    f=ROOT+"reserve"
    r=q("standard-find-expression",definition_id=f,match={"op":"prim","name":"sub"})
    need(r["total_matches"]==1 and len(r["matches"])==1,"expected exactly one subtraction in reserve")
    old=r["matches"][0];nid=old["node_id"];x,y=old["value"]["args"]
    need(x=={"op":"ref","id":"qty0"} and y=={"op":"ref","id":"units0"},"this is not the intended original quantity-minus-units expression")
    opt=q("standard-development-options",node_id=nid)
    need(opt["app_owned"] is True and opt["source_result_type"]=="i64" and "replace_expression" in opt,"APP-owned closed i64 expression is required")
    t=opt["replace_expression"]["request_template"]
    need(t.get("op")=="standard_replace_expression_v1" and t.get("node_id")==nid and re.fullmatch(r"[0-9a-f]{64}",t.get("old_node_sha","")) is not None,"current stable root and digest required")
    d=q("standard-ports",definition_id=ROOT+"remaining")
    ports={p["abi_name"]:p["port_identity"]for p in d["ports"]}
    need(len(d["ports"])==2 and set(ports)=={"quantity2","requested2"} and len(set(ports.values()))==2,"actual current target must expose two distinct stable argument ports")
    req={**t,"value":{"op":"call","target":ROOT+"remaining","args":[{"port_id":ports["quantity2"],"value":x},{"port_id":ports["requested2"],"value":y}]}}
    print("Expression root: "+str(nid)+" (current Pin "+str(pin["revision"])+")")
    print("Target: "+ROOT+"remaining; stable ports: "+str(ports))
    save(a.output,req)
def flow(a,pin):
    cat,_=load(a.static,4*1024*1024);intent,raw=load(a.intent,65536)
    need(hashlib.sha256(raw).hexdigest()==INTENT_SHA and intent==EXPECTED,"use the independent fixed example flow intent")
    need(cat.get("ok")is True and cat.get("status")=="STATIC_CATALOG_ONLY" and cat.get("program")==pin and cat.get("execution_performed")is False,"static catalogue must match this current Pin")
    need(cat.get("approval_granted")is False and cat.get("database_write")is False and cat.get("publication")=="NOT_PUBLISHED" and cat.get("independent_reference_authority")=="SEPARATE_EXPLICIT_NOT_APPROVED","static catalogue confers no authority")
    c=cat["catalog"];need({z["id"]for z in c["locked_dependencies"]}=={"Bind.Data.Index","Bind.Data.MapPatch"},"expected the exact two example libraries")
    selected={}
    for key,fn in NAMES.items():
        xs=[z for z in c["anchors"]if z["caller"]==ROOT+"main" and z["callee"]==ROOT+fn]
        need(len(xs)==1 and xs[0]["caller_module"]=="app" and xs[0]["boundary"]=="APP","missing/ambiguous stable call: "+key)
        z=xs[0];need(re.fullmatch(r"[0-9a-f]{64}",z["node_sha256"])is not None,"missing call identity digest")
        selected[key]=z
    need(len({z["node_id"]for z in selected.values()})==5,"distinct actual call identities required")
    def occ(k,count):
        z=selected[k];return {"node_id":z["node_id"],"node_sha256":z["node_sha256"],"count":count}
    def rel(x,y):
        return {"from":selected[x]["node_id"],"to":selected[y]["node_id"],"kind":"same_direct_parent_return_before_activation"}
    cases=[]
    # JSON object field ordering is not a flow rule. This fixed authored example
    # explicitly requires roles -> quota -> catalogue -> orders -> reserve.
    for cid in ("two_line_reservation","role_denied","duplicate_order"):
        counts=intent[cid]
        active=[k for k in ORDER if counts[k]]
        cases.append({"case_id":cid,"occurrences":[occ(k,counts[k])for k in ORDER],"relations":[rel(x,y)for x,y in zip(active,active[1:])]})
    save(a.output,{"schema":SCHEMA,"cases":cases})
def main():
    p=argparse.ArgumentParser(description=__doc__);subs=p.add_subparsers(dest="action",required=True)
    e=subs.add_parser("edit");e.add_argument("--bind",type=Path,required=True);e.add_argument("--workspace",type=Path,required=True)
    f=subs.add_parser("flow");f.add_argument("--static",type=Path,required=True);f.add_argument("--intent",type=Path,required=True)
    for sub in (e,f):
        sub.add_argument("--pin",type=Path,required=True);sub.add_argument("--output",type=Path,required=True)
    a=p.parse_args();pin,_=load(a.pin,65536)
    need(isinstance(pin.get("revision"),int) and pin["revision"]>=1,"current accepted Pin required")
    (edit if a.action=="edit" else flow)(a,pin)
if __name__=="__main__":
    try:main()
    except Exception as e:
        print("STOP: "+str(e),file=sys.stderr);sys.exit(1)
