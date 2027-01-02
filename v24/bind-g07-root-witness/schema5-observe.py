#!/usr/bin/env python3
"""Observed branches of a finite pure scalar subdomain in actual verified schema5 flow traces."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import stat
import sys
import tempfile

PIN_LIMIT = 8192
REQUEST_LIMIT = 65536
PREVIEW_LIMIT = 2 * 1024 * 1024
QUERY_LIMIT = 1024 * 1024
CLI_LIMIT = 1024 * 1024
PIN_KEYS = {"revision", "snapshot_sha256", "source_schema", "source_sha256", "store_id"}
REQ_KEYS = {"op", "node_id", "old_node_sha", "value"}
OPERATOR_KEYS = {"op", "node_id", "old_node_sha", "new_operator"}
COMPARATORS = ("eq", "ne", "lt", "le", "gt", "ge")
COMPARATOR_SCOPE = "app-owned binary i64 comparison with unchanged operands and stable NodeID"
HEX = re.compile(r"[0-9a-f]{64}")
NODE = re.compile(r"N[1-9][0-9]*")


def emit(ok, code=None, reason=None, **details):
    e={"ok":ok,"schema":"bind-schema5-observed-subdomain-v1","observation_only":True,
       "prediction_performed":False,"approval_granted":False,"database_write":False,"committed":False,"all_inputs_proved":False}
    if code is not None:e.update(code=code,reason=reason)
    e.update(details);print(json.dumps(e,ensure_ascii=False,sort_keys=True));raise SystemExit(0 if ok else 2)


def obj_pairs(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError("duplicate JSON key")
        out[k] = v
    return out


def reject_constant(s):
    raise ValueError("non-finite JSON constant")


def parse(raw):
    return json.loads(raw, object_pairs_hook=obj_pairs, parse_constant=reject_constant)


def identity(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_nlink, st.st_size,
            st.st_uid, st.st_gid, st.st_mtime_ns, st.st_ctime_ns)


def bounded(path, limit):
    # Exact descriptor-relative traversal prevents symlink components; leaf
    # O_NONBLOCK avoids hanging on a FIFO before its type can be checked.
    if not path.is_absolute() or path.resolve(strict=True)!=path or ".." in path.parts:
        raise ValueError("exact non-symlink absolute file path required")
    if any(not hasattr(os,k) for k in ("O_NOFOLLOW","O_NONBLOCK","O_DIRECTORY","O_CLOEXEC")):
        raise ValueError("safe exact-file open is unavailable on this platform")
    dir_flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC
    fd_dir=os.open(path.anchor,dir_flags)
    fd=None
    try:
        for part in path.parts[1:-1]:
            new=os.open(part,dir_flags,dir_fd=fd_dir)
            os.close(fd_dir)
            fd_dir=new
        # Never follow the leaf link, even if replaced between checks.
        before=os.stat(path.name,dir_fd=fd_dir,follow_symlinks=False)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink!=1 or before.st_size>limit:
            raise ValueError("bounded singly linked regular file required")
        fd=os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=fd_dir)
        first=os.fstat(fd)
        if identity(first)!=identity(before) or not stat.S_ISREG(first.st_mode) or first.st_nlink!=1:
            raise ValueError("file identity changed while opening")
        data=bytearray()
        while len(data)<=limit:
            chunk=os.read(fd,min(65536,limit+1-len(data)))
            if not chunk:
                break
            data.extend(chunk)
        if len(data)>limit or len(data)!=first.st_size:
            raise ValueError("file length changed or exceeded byte limit")
        # Check descriptor, leaf, and exact path after reading. The original
        # CLI still opens its own trusted paths; this is not a hostile-FS sandbox.
        if (path.resolve(strict=True)!=path or
            identity(os.fstat(fd))!=identity(first) or
            identity(os.stat(path.name,dir_fd=fd_dir,follow_symlinks=False))!=identity(first) or
            identity(os.stat(path,follow_symlinks=False))!=identity(first)):
            raise ValueError("file or path identity changed while reading")
        return bytes(data), identity(first)
    finally:
        if fd is not None:
            os.close(fd)
        os.close(fd_dir)


def same(a,b):
    # JSON strict equality: bool and int must not compare as equal.
    return json.dumps(a,sort_keys=True,separators=(",",":"),ensure_ascii=True)==json.dumps(b,sort_keys=True,separators=(",",":"),ensure_ascii=True)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def hex_digest(v):
    return isinstance(v, str) and HEX.fullmatch(v) is not None


def exact_pin(x):
    return (type(x) is dict and set(x)==PIN_KEYS and
            type(x["revision"]) is int and x["revision"] > 0 and
            hex_digest(x["snapshot_sha256"]) and hex_digest(x["source_sha256"]) and
            x["source_schema"] == "bind-standard-bundle-v0.1" and
            isinstance(x["store_id"], str) and bool(x["store_id"]))


TYPES=("i64","bool")
OPS={"const","load","bind","unbind","jump","jump_false","prim","call","end"}
PRIMS={"add","sub","mul","div","lt","le","gt","ge","eq","ne","and","or","not","select"}

def require(v,msg):
    if not v:raise ValueError(msg)

def canonical_sha(x):
    return sha(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode())

def scalar(t,v):
    return (type(v) is int and -(1<<63)<=v<(1<<63)) if t=="i64" else type(v) is bool if t=="bool" else False

def pure_closure(ir,definition):
    require(ir["schema"]==5 and ir["imports"]==[] and ir["constraints"]==[] and ir["atomic_regions"]==[]
            and type(ir["source_schema"]) is int and ir["source_schema"] in (1,2),"exact checked pure schema5 envelope required")
    fs=ir["functions"];require(type(fs) is list and 1<=len(fs)<=512,"bounded checked functions required")
    require(all(f["index"]==i and f["effect_mask"]==0 and not f["requires_atomic"] and not f["may_pause"] for i,f in enumerate(fs)),
            "whole checked graph must remain effect-free synchronous")
    matches=[f for f in fs if f["id"]==definition];require(len(matches)==1,"exact selected checked function required")
    root=matches[0];seen=set();vis=set()
    def walk(i):
        require(i not in vis,"recursive selected closure")
        if i in seen:return
        vis.add(i);f=fs[i];code=f["code"]
        require(f["returns"] in TYPES and f["exits"]==["value"] and f["type_params"]==[]
                and all(p["type"] in TYPES for p in f["ports"]),"selected closure is not plain scalar")
        for pc,x in enumerate(code):
            op=x["op"];require(pc==x["pc"] and op in OPS and (op!="prim" or x["primitive"] in PRIMS),"unsupported selected opcode")
            if op=="const":require(type(x["literal"]) in (bool,int),"non-scalar literal in selected closure")
            if op in ("jump","jump_false"):require(pc<x["a"]<len(code),"unsupported loop or backedge")
            if op=="call":
                j=x["a"];require(type(j) is int and 0<=j<len(fs),"non-static call")
                edges=x["edges"];n=x["b"];require(type(edges) is list and type(n) is int and len(edges)==n==len(fs[j]["ports"])
                                                and sorted(edges)==list(range(n)),"inexact scalar direct-call edges")
                walk(j)
        vis.remove(i);seen.add(i)
    walk(root["index"])
    require(1<=len(seen)<=8 and sum(len(fs[i]["code"])for i in seen)<=2048,"bounded scalar closure only")
    return root,[fs[i]["id"] for i in sorted(seen)]

def prefix(f,path):
    return "$/defs/"+f+"/"+"/".join(str(x).replace("~","~0").replace("/","~1")for x in path)

def anchors(root,rows):
    require(type(rows.get("nodes")) is list and rows.get("next_cursor") is None,"complete node-list required")
    out={}
    for x in root["code"]:
        if x["op"]!="jump_false":continue
        n=[r for r in rows["nodes"]if r["kind"]=="stmt" and r["definition_id"]==root["id"]
           and prefix(root["id"],r["path"])==x["path"]]
        require(len(n)==1 and hex_digest(n[0]["node_sha"]),"unique actual stable branch anchor required")
        out[(x["pc"],x["path"]) ]={"definition_id":root["id"],"checked_pc":x["pc"],"source_path":x["path"],
                                 "node_id":n[0]["node_id"],"node_sha256":n[0]["node_sha"],"false_pc":x["a"],"true_pc":x["pc"]+1}
    require(1<=len(out)<=16,"bounded branch sites")
    return out

def goal_shape(g,root,aa):
    require(type(g) is dict and set(g)=={"schema","definition_id","domain","references","no_activation_cases"}
            and g["schema"]=="bind-schema5-scalar-observation-intent-v1" and g["definition_id"]==root["id"],"explicit selected subdomain intent required")
    ports={p["id"]:p["type"]for p in root["ports"]};d=g["domain"];card=1
    require(type(d) is dict and set(d)==set(ports) and 1<=len(ports)<=8,"exact local finite domain")
    for k,t in ports.items():
        x=d[k]
        if t=="i64":
            require(type(x)is dict and set(x)=={"min","max"} and scalar(t,x["min"]) and scalar(t,x["max"]) and x["min"]<=x["max"],"exact i64 domain")
            card*=x["max"]-x["min"]+1
        else:
            require(type(x)is dict and set(x)=={"values"} and type(x["values"])is list and 1<=len(x["values"])<=2
                    and all(type(z)is bool for z in x["values"]) and len(set(x["values"]))==len(x["values"]),"exact bool domain")
            card*=len(x["values"])
    require(1<=card<=256,"bounded local subdomain, not root reachability")
    def within(args):
        return type(args)is dict and set(args)==set(ports) and all(scalar(t,args[k]) and
          (d[k]["min"]<=args[k]<=d[k]["max"] if t=="i64" else args[k] in d[k]["values"])for k,t in ports.items())
    refs={};paths={a["source_path"]for a in aa.values()}
    require(type(g["references"])is list and 1<=len(g["references"])<=16,"explicit independent local references")
    for r in g["references"]:
        require(type(r)is dict and set(r)=={"args","branches","expected_direct_callees","expected_return"} and within(r["args"])
                and type(r["branches"])is dict and set(r["branches"])==paths and
                all(type(x)is list and all(type(y)is bool for y in x)for x in r["branches"].values())
                and type(r["expected_direct_callees"])is list and all(isinstance(x,str)for x in r["expected_direct_callees"])
                and scalar(root["returns"],r["expected_return"]),"explicit independent local branch/return/call intent")
        k=canonical_sha(r["args"]);require(k not in refs,"duplicate local reference");refs[k]=r
    no=g["no_activation_cases"];require(type(no)is list and all(isinstance(x,str)for x in no)and len(no)==len(set(no)),"explicit no-activation case list")
    return ports,card,within,refs,set(no)

def decoded(v,t):
    require(type(v)is dict and set(v)=={"kind","value"} and v["kind"]==t and scalar(t,v["value"]),"exact typed observed scalar")
    return v["value"]

def main():
    ap=argparse.ArgumentParser(description="Actual observed schema5 pure scalar subdomain branches; no new search or approval.")
    for flag in ("bind","bind-sha256","locator","pin","flow-reference","goal-file","output"):
        ap.add_argument("--"+flag,required=True)
    a=ap.parse_args();b=Path(a.bind);out=Path(a.output).absolute()
    inp={k:Path(getattr(a,k)).absolute() for k in ("locator","pin","flow_reference","goal_file")}
    try:
        require(b.is_absolute() and hex_digest(a.bind_sha256),"explicit trusted CLI identity")
        cli=bounded(b,CLI_LIMIT);require(sha(cli[0])==a.bind_sha256 and cli[1][2]&0o111,"trusted CLI differs")
        files={k:bounded(p,PREVIEW_LIMIT)for k,p in inp.items()};raw={k:v[0] for k,v in files.items()}
        loc=parse(raw["locator"]);pin=parse(raw["pin"]);goal=parse(raw["goal_file"])
        require(exact_pin(pin) and loc["schema"]=="bind-local-source-development-locator-v1" and loc["official_workspace_compatible"] is False
                and loc["store_id"]==pin["store_id"] and exact_pin(loc["program"])
                and loc["program"]["store_id"]==pin["store_id"] and loc["program"]["revision"]<=pin["revision"],"same original source-local locator/store and explicit Pin required")
        p=inp["locator"].parent;db=p/"program.sqlite";wal=p/"program.sqlite-wal";shm=p/"program.sqlite-shm"
        require(not out.exists() and out.parent.is_dir() and out.resolve()==out and not out.is_relative_to(p)
                and not out.is_relative_to(b.parent.parent),"fresh external evidence directory required")
        before_db=bounded(db,64*1024*1024)
        def sidecar():
            if os.path.lexists(wal):
                require(wal.resolve()==wal,"unsupported WAL link")
                z=wal.lstat();require(stat.S_ISREG(z.st_mode) and z.st_nlink==1,"unsupported WAL")
                require(z.st_size==0,"nonempty WAL not admitted")
                w=bounded(wal,0);require(w[0]==b"","nonempty WAL not admitted");return w
            return None
        def shm_check():
            if os.path.lexists(shm):
                require(shm.resolve()==shm,"unsupported SHM link")
                s=shm.lstat();require(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size==32768,"unsupported SHM")
        before_wal=sidecar();shm_check()
    except (KeyError,OSError,ValueError,TypeError,RecursionError,RuntimeError) as exc:
        emit(False,"E_SCHEMA5_OBSERVE_INPUT","exact original scope or WAL/effect safety not confirmed",detail=str(exc))
    def watch():
        require(bounded(b,CLI_LIMIT)==cli and all(bounded(inp[k],PREVIEW_LIMIT)==v for k,v in files.items()),"captured input changed")
        require(bounded(db,64*1024*1024)==before_db and sidecar()==before_wal,"original DB/WAL changed")
        shm_check()
    env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"}
    try:
        watch();out.mkdir(mode=0o700)
        def command(name,args):
            watch();r=subprocess.run(list(map(str,[sys.executable,"-B",b,"project","source-local",*args])),capture_output=True,env=env,timeout=240)
            require(len(r.stdout)<=4*1024*1024 and not r.stderr,"bounded original read-only response")
            (out/(name+".json")).write_bytes(r.stdout)
            d=parse(r.stdout);watch()
            require(r.returncode==0 and d["ok"] is True and same(d["program"],pin),"original read-only response did not confirm selected Pin")
            return d
        flow=command("flow-result",["flow","--locator",inp["locator"],"--local-pin",inp["pin"],"--request-file",inp["flow_reference"],
                                    "--request-sha256",sha(raw["flow_reference"]),"--output",out/"original-flow"])
        require(flow["status"] in ("MATCH","CONFLICT","UNKNOWN") and type(flow["actual_cases"])is list,"actual original flow observation required")
        dest=out/"original-flow";irpath=dest/"checked/checked-ir.json"
        irraw=bounded(irpath,8*1024*1024)[0];ir=parse(irraw);ih=canonical_sha(ir)
        require(ih==sha(irraw)==flow["catalog"]["checked_ir_sha256"] and same(flow["catalog"]["program"],pin),"exact current checked schema5 identity")
        ck=parse(bounded(dest/"checked/independent-check-ir.stdout",QUERY_LIMIT)[0])
        require(ck["ok"] is True and ck["source_kind"]=="checked_ir_only" and ck["checked_ir_raw_sha256"]==ck["checked_ir_sha256"]==ih
                and ck["independent_transport_verified"] is True and ck["revision"]==pin["revision"],"actual original separate checker required")
        root,closure=pure_closure(ir,goal["definition_id"])
        q=out/"node-list.request";q.write_text(json.dumps({"relation":"node-list","definition_id":root["id"],"max_bytes":65536}))
        rows=command("node-list",["query","--locator",inp["locator"],"--local-pin",inp["pin"],"--request-file",q])
        aa=anchors(root,rows);ports,card,within,refs,no=goal_shape(goal,root,aa)
        covered=set();local_inputs=set();observations=[]
        for i,case in enumerate(flow["actual_cases"]):
            cid=case["case_id"];row={"case_id":cid,"status":"UNKNOWN"}
            if not (case.get("complete_validated_lifecycle") is True and case.get("actual_source_ir_agreement") is True
                    and case.get("original_gate_case_result_verified") is True):
                row["reason"]="incomplete original Source/IR lifecycle";observations.append(row);continue
            cd=dest/f"case-{i:02d}";x=parse(bounded(cd/"source.stdout",4*1024*1024)[0]);y=parse(bounded(cd/"ir.stdout",4*1024*1024)[0])
            t=x["trace"];u=y["trace"]
            require(x["ok"] is y["ok"] is True and x["checked_ir_sha256"]==y["checked_ir_sha256"]==ih
                    and x["revision"]==y["revision"]==pin["revision"] and x["source_kind"]=="bundle_source" and y["source_kind"]=="checked_ir_only"
                    and x["independent_transport_verified"] is y["independent_transport_verified"] is True
                    and x["effect_mask"]==y["effect_mask"]==0 and not x["requires_atomic"] and not y["requires_atomic"]
                    and not x["may_pause"] and not y["may_pause"]
                    and same(x["value"],y["value"]) and x["steps"]==y["steps"] and same(t["events"],u["events"])
                    and canonical_sha(x["value"])==case["actual_result_sha256"],"actual original Source/IR receipt differs")
            if not all(z["event_stream_complete"] is True and z["coverage_complete"] is True and z["omitted_events"]==z["projection_failures"]==z["program_identity_mismatches"]==0 for z in (t,u)):
                row["reason"]="incomplete trace";observations.append(row);continue
            ev=t["events"];acts=[z for z in ev if z["kind"]=="activation" and z["definition"]==root["id"]]
            if not acts:
                row["status"]="MATCH" if cid in no else "UNKNOWN"
                row["reason"]="explicit no-activation observed" if cid in no else "selected local function not activated"
                observations.append(row);continue
            require(len(acts)==1,"multiple activations outside finite local adapter")
            a0=acts[0];require(a0["inputs_complete"] is True and a0["input_port_count"]==len(ports) and set(a0["inputs"])==set(ports),"exact observed local inputs")
            args={k:decoded(a0["inputs"][k],typ)for k,typ in ports.items()};row["local_args"]=args
            if not within(args):
                row["reason"]="observed activation outside explicit local domain";observations.append(row);continue
            k=canonical_sha(args);local_inputs.add(k)
            seqs={a["source_path"]:[]for a in aa.values()};seen=[]
            for e in ev:
                if e["kind"]=="branch" and e["definition"]==root["id"] and e["context"]==a0["context"]:
                    anchor=aa[(e["pc"],e["path"])];c=e["condition"]
                    require(type(c)is bool and e["successor_pc"]==anchor["true_pc" if c else "false_pc"],"actual checked branch edge mismatch")
                    seqs[e["path"]].append(c);covered.add((anchor["node_id"],c));seen.append({"anchor":anchor,"condition":c,"trace_seq":e["seq"]})
            calls=[e["definition"]for e in ev if e["kind"]=="activation" and e.get("parent_context")==a0["context"]]
            ret=[e for e in ev if e["kind"]=="return" and e["definition"]==root["id"] and e["context"]==a0["context"]]
            require(len(ret)==1,"complete local return required");val=decoded(ret[0]["value"],root["returns"])
            row.update(actual_branches=seen,actual_direct_callees=calls,actual_return=val,actual_source_ir_agreement=True)
            ref=refs.get(k)
            if ref is None:row["reason"]="missing independent local reference"
            elif cid in no:row["status"]="CONFLICT";row["reason"]="independently forbidden activation observed"
            else:
                row["expected"]=ref;row["status"]="MATCH" if same(seqs,ref["branches"]) and same(calls,ref["expected_direct_callees"]) and same(val,ref["expected_return"]) else "CONFLICT"
            observations.append(row)
        watch()
        status="CONFLICT" if any(x["status"]=="CONFLICT" for x in observations)else"UNKNOWN" if any(x["status"]=="UNKNOWN" for x in observations)else"FINITE_OBSERVED_MATCH"
        report={"ok":True,"schema":"bind-schema5-observed-subdomain-v1","program":pin,"selected_definition":root["id"],"pure_acyclic_scalar_closure":closure,
                "checked_ir_sha256":ih,"status":status,"actual_observations":observations,
                "branch_coverage":[{"anchor":a,"condition":c,"status":"OBSERVED"if(a["node_id"],c)in covered else"UNKNOWN"}for a in aa.values()for c in (False,True)],
                "local_domain_cardinality":card,"observed_local_input_count":len(local_inputs),"unobserved_local_inputs":card-len(local_inputs),
                "other_local_inputs_and_root_paths":"UNKNOWN","prediction":"NOT_SUPPORTED_BY_THIS_OBSERVATION_ADAPTER","all_inputs_proved":False,
                "approval_granted":False,"database_write":False,"committed":False,"scope":"actual complete original flow traces only; no model conversion, unobserved root-input synthesis, or business equivalence"}
        (out/"subdomain-report.json").write_text(json.dumps(report,ensure_ascii=False,sort_keys=True));print(json.dumps(report,ensure_ascii=False,sort_keys=True))
    except (OSError,ValueError,TypeError,KeyError,AttributeError,RecursionError,RuntimeError,subprocess.TimeoutExpired) as exc:
        emit(False,"E_SCHEMA5_OBSERVE_UNKNOWN","original actual evidence could not confirm finite subdomain",detail=str(exc))

if __name__=="__main__":
    main()
