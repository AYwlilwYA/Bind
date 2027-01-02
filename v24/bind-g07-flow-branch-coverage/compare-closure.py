#!/usr/bin/env python3
"""Compare independently checked schema5 and detached schema1 scalar closures.
Only function indices/static call target indices are normalized to DefID.
Never converts schema5 to schema1 or executes a model on unverified input.
"""
import hashlib,json,os,stat,sys
from pathlib import Path
TYPES={"i64","bool"}
OPS={"const","load","bind","unbind","jump","jump_false","prim","call","end"}
PRIMS={"add","sub","mul","div","lt","le","gt","ge","eq","ne","and","or","not","select"}
def require(v,msg):
    if not v:raise ValueError(msg)
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def pairs(xs):
    d={}
    for k,v in xs:
        require(k not in d,"duplicate key");d[k]=v
    return d
def read(p):
    require(p.is_absolute()and p.resolve()==p,"exact input path")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        st=os.fstat(fd);require(stat.S_ISREG(st.st_mode)and st.st_nlink==1 and st.st_size<=8*1024*1024,"bounded regular singlelink input")
        with os.fdopen(os.dup(fd),"rb") as f:b=f.read(8*1024*1024+1)
        identity=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_size,x.st_nlink,x.st_mtime_ns,x.st_ctime_ns)
        require(p.resolve()==p and identity(st)==identity(os.fstat(fd))==identity(os.stat(p,follow_symlinks=False))and len(b)==st.st_size,"input changed")
        return b,json.loads(b,object_pairs_hook=pairs)
    finally:os.close(fd)
def checked(d,schema):
    raw,ir=read(d/"checked-ir.json");_,ck=read(d/"independent-check-ir.stdout");h=sha(raw)
    require(sha(canon(ir))==h and ir["schema"]==schema and ir["imports"]==[] and
            ck["ok"] is True and ck["source_kind"]=="checked_ir_only" and ck["checked_ir_sha256"]==ck["checked_ir_raw_sha256"]==h
            and ck["independent_transport_verified"] is True,"actual original independent checked transport required")
    if schema==5:require(ir["constraints"]==[]and ir["atomic_regions"]==[],"pure schema5 scope required")
    return ir,h
def normalize(ir,definition):
    fs=ir["functions"];require(1<=len(fs)<=512 and all(f["index"]==i for i,f in enumerate(fs)),"exact linked function indices")
    roots=[f["index"]for f in fs if f["id"]==definition];require(len(roots)==1,"exact selected definition")
    done={};vis=set()
    def walk(i):
        require(i not in vis,"recursive closure")
        source=fs[i];key=source["id"]
        if key in done:return
        vis.add(i);f=json.loads(canon(source));f.pop("index")
        require(f["returns"]in TYPES and f["exits"]==["value"] and f["effect_mask"]==0 and not f["requires_atomic"]and not f["may_pause"]
                and f["type_params"]==[] and all(p["type"]in TYPES for p in f["ports"]),"non-scalar/effectful closure")
        for pc,x in enumerate(f["code"]):
            op=x["op"];require(pc==x["pc"]and op in OPS and(op!="prim"or x["primitive"]in PRIMS),"unsupported selected opcode")
            if op=="const":require(type(x["literal"])in(int,bool),"non-scalar constant")
            if op in ("jump","jump_false"):require(pc<x["a"]<len(f["code"]),"backedge")
            if op=="call":
                j=x["a"];require(type(j)is int and 0<=j<len(fs),"static target only")
                n=x["b"];edges=x["edges"];require(type(n)is int and len(edges)==n==len(fs[j]["ports"]) and sorted(edges)==list(range(n)),"exact call edges")
                walk(j);x["a"]=fs[j]["id"]
        vis.remove(i);done[key]=f
    walk(roots[0]);require(1<=len(done)<=8 and sum(len(f["code"])for f in done.values())<=2048,"bounded scalar closure")
    return done
def main():
    require(len(sys.argv)==4,"usage: compare-closure.py ORIGINAL_SCHEMA5_CHECKED_DIR DETACHED_SCHEMA1_CHECKED_DIR DEFINITION_ID")
    a,ah=checked(Path(sys.argv[1]).absolute(),5);b,bh=checked(Path(sys.argv[2]).absolute(),1)
    x=normalize(a,sys.argv[3]);y=normalize(b,sys.argv[3])
    same=canon(x)==canon(y)
    print(json.dumps({"ok":same,"status":"EXACT_NORMALIZED_SCALAR_CLOSURE_MATCH"if same else"UNKNOWN_CLOSURE_DIFFERS",
      "schema5_checked_ir_sha256":ah,"detached_schema1_checked_ir_sha256":bh,"definition_id":sys.argv[3],
      "selected_function_count":len(x),"selected_instruction_count":sum(len(f["code"])for f in x.values()),
      "normalized_schema5_sha256":sha(canon(x)),"normalized_schema1_sha256":sha(canon(y)),
      "only_normalized_fields":"function index and static call target index -> existing DefID",
      "scope":"actual independent checked scalar subprogram comparison only; no root input reachability, no all-input or business proof, no schema conversion",
      "approval_granted":False,"database_write":False},sort_keys=True))
    raise SystemExit(0 if same else 2)
if __name__=="__main__":
    try:main()
    except (KeyError,ValueError,TypeError,OSError,RecursionError)as exc:
        print(json.dumps({"ok":False,"status":"UNKNOWN","reason":str(exc),"approval_granted":False,"database_write":False}));raise SystemExit(2)
