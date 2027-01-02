#!/usr/bin/env python3
"""Bind independently authored finite branch intent to actual current anchors."""
import json,os,stat,sys
from pathlib import Path
def require(v,m):
    if not v:raise ValueError(m)
def pairs(xs):
    d={}
    for k,v in xs:
        require(k not in d,"duplicate key");d[k]=v
    return d
def read(p):
    p=Path(p).absolute();require(p.resolve()==p,"exact non-symlink path")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        st=os.fstat(fd);require(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=1024*1024,"bounded exact ordinary file")
        with os.fdopen(os.dup(fd),"rb") as f:raw=f.read(1024*1024+1)
        identity=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_nlink,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
        require(p.resolve()==p and identity(os.fstat(fd))==identity(st)==identity(os.stat(p,follow_symlinks=False)) and len(raw)==st.st_size,"input identity changed")
        return json.loads(raw,object_pairs_hook=pairs)
    finally:os.close(fd)
def main():
    require(len(sys.argv)==4,"usage: make-request.py CURRENT_CATALOG_JSON INDEPENDENT_INTENT_JSON NEW_REQUEST_JSON")
    catalog,intent=map(read,sys.argv[1:3]);require(catalog["ok"] and catalog["status"]=="STATIC_CATALOG_ONLY" and not catalog["execution_performed"],"actual static current catalog required")
    require(intent["schema"]=="bind-fulfillment-independent-branch-intent-v1","explicit independent intent required")
    roles=intent["roles"];require(1<=len(roles)<=16,"bounded roles")
    found={}
    for role,x in roles.items():
        require(set(x)=={"definition_id","source_path"},"explicit role location")
        rows=[a for a in catalog["catalog"]["branches"]if a["definition_id"]==x["definition_id"]and a["source_path"]==x["source_path"]]
        require(len(rows)==1,"absent/ambiguous current role "+role);found[role]=rows[0]
    refs=[]
    for r in intent["references"]:
        require(set(r)=={"args","expected_value","branches"} and set(r["branches"])==set(roles),"complete independently specified role outcomes")
        branches=[]
        for k,v in r["branches"].items():
            require(type(v)is list and all(type(x)is bool for x in v),"explicit branch sequence")
            branches.append({"anchor":found[k],"expected":v})
        refs.append({"args":r["args"],"expected_value":r["expected_value"],"branches":branches})
    require(1<=len(refs)<=8,"bounded independent reference list")
    req={"schema":"bind.ordinary-branch-request-v1","domain":intent["domain"],"references":refs,"target":intent["target"]}
    with Path(sys.argv[3]).open("x")as f:json.dump(req,f,sort_keys=True,separators=(",",":"));f.write("\n")
if __name__=="__main__":main()
