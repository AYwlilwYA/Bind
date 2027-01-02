#!/usr/bin/env python3
"""Bind explicitly authored fulfillment roles to actual checked static catalog."""
import json,sys,os,stat
from pathlib import Path

ROLE_KEYS={"caller","callee","caller_module","callee_module","boundary"}
def require(v,msg):
    if not v:raise ValueError(msg)
def pairs(xs):
    out={}
    for k,v in xs:
        require(k not in out,"duplicate JSON key")
        out[k]=v
    return out
def reject_constant(x):
    raise ValueError("non-finite JSON constant")
def read(p):
    p=Path(p).absolute()
    require(p.resolve(strict=True)==p,"exact non-symlink path")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        st=os.fstat(fd);require(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=1024*1024,"bounded singly linked regular JSON input")
        with os.fdopen(os.dup(fd),"rb") as f:b=f.read(1024*1024+1)
        x=os.fstat(fd);y=os.stat(p,follow_symlinks=False)
        identity=lambda a:(a.st_dev,a.st_ino,a.st_mode,a.st_nlink,a.st_size,a.st_mtime_ns,a.st_ctime_ns)
        require(p.resolve(strict=True)==p and identity(st)==identity(x)==identity(y) and len(b)==st.st_size,"exact input changed")
        return json.loads(b,object_pairs_hook=pairs,parse_constant=reject_constant)
    finally:os.close(fd)
def matches(anchor,role):
    return all(anchor.get(k)==v for k,v in role.items())
def main():
    require(len(sys.argv)==5,"usage: make-reference.py ACTUAL_CATALOG_JSON INDEPENDENT_INTENT_JSON NEW_FLOW_REFERENCE NEW_STATIC_REPORT")
    c,intent=map(read,sys.argv[1:3]);require(c["ok"] is True and c["status"]=="STATIC_CATALOG_ONLY" and c["execution_performed"] is False,"actual static catalog only required")
    require(intent["schema"]=="bind-independent-fulfillment-intent-v1","explicit authored intent required")
    require(c["catalog"]["program"]==c["program"],"catalogue Pin differs")
    roles=intent["roles"];cases=intent["cases"];anchors=c["catalog"]["anchors"]
    require(type(roles) is dict and type(cases) is dict and 1<=len(cases)<=8 and 1<=len(roles)<=32,"bounded explicit roles/cases")
    selected={}
    for label,role in roles.items():
        require(type(role) is dict and set(role)==ROLE_KEYS,"exact authored role selector")
        rows=[a for a in anchors if matches(a,role)]
        require(len(rows)==1,"missing or ambiguous expected role; do not invent NodeID: "+label)
        selected[label]=rows[0]
    out=[]
    for case,x in cases.items():
        require(set(x)=={"counts","relations"} and set(x["counts"])==set(roles),"all occurrence counts must be independently supplied")
        occ=[];rels=[]
        for label,count in x["counts"].items():
            require(type(count) is int and 0<=count<=1024,"explicit bounded count required")
            a=selected[label];occ.append({"node_id":a["node_id"],"node_sha256":a["node_sha256"],"count":count})
        require(type(x["relations"]) is list and len(x["relations"])<=32,"bounded explicit sibling relations")
        for pair in x["relations"]:
            require(type(pair) is list and len(pair)==2 and all(n in selected and x["counts"][n]==1 for n in pair),"explicit singleton sibling relation")
            a,b=(selected[n] for n in pair);require(a["caller"]==b["caller"],"same direct caller required")
            rels.append({"from":a["node_id"],"to":b["node_id"],"kind":"same_direct_parent_return_before_activation"})
        out.append({"case_id":case,"occurrences":occ,"relations":rels})
    req={"schema":"bind.standard-locked-call-flow-reference-v1","cases":out}
    checks=[]
    require(type(intent["static_edges"]) is list and 1<=len(intent["static_edges"])<=32,"nonempty explicit bounded static edge goals")
    for x in intent["static_edges"]:
        require(type(x) is dict and set(x)=={"edge","present"} and type(x["present"]) is bool and set(x["edge"])==ROLE_KEYS,"explicit static edge expectation")
        role=x["edge"];found=[a for a in anchors if matches(a,role)]
        known=any(a["caller"]==role["caller"] and a["caller_module"]==role["caller_module"] for a in anchors)
        status="UNKNOWN" if not known else "MATCH" if bool(found)==x["present"] else "CONFLICT"
        checks.append({"edge":role,"expected_present":x["present"],"actual_present":bool(found) if known else None,"status":status})
    static={"analysis_only":True,"approval_granted":False,"scope":"observed checked direct static edges of known caller only; no dataflow or business proof",
            "program":c["catalog"]["program"],"checks":checks,
            "status":"CONFLICT" if any(x["status"]=="CONFLICT" for x in checks) else "UNKNOWN" if any(x["status"]=="UNKNOWN" for x in checks) else "MATCH"}
    require(Path(sys.argv[3]).absolute()!=Path(sys.argv[4]).absolute() and not any(os.path.lexists(p) for p in sys.argv[3:5]),"two new distinct output paths required")
    for path,obj in [(sys.argv[3],req),(sys.argv[4],static)]:
        with Path(path).open("x") as f:json.dump(obj,f,sort_keys=True,separators=(",",":"),ensure_ascii=False);f.write("\n")
if __name__=="__main__":main()
