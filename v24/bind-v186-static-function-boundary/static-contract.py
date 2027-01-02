#!/usr/bin/env python3
"""Read-only, separate function-boundary contract for original source-local flow."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

# Explicitly bounded known, non-dispatching instructions. All others are UNKNOWN,
# even if a future Core knows how to execute them.
NONCALL = frozenset("bind const end jump jump_false list load match prim record unbind variant".split())

def require(condition, message):
    if not condition:
        raise ValueError(message)

def unique(pairs):
    obj = {}
    for k, v in pairs:
        require(k not in obj, "duplicate key: " + k)
        obj[k] = v
    return obj

def read(path):
    require(path.is_file() and not path.is_symlink(), "regular non-symlink file required")
    raw = path.read_bytes()
    require(len(raw) <= 16*1024*1024, "bounded JSON required")
    return json.loads(raw, object_pairs_hook=unique), hashlib.sha256(raw).hexdigest()

def names(v):
    require(type(v) is list and all(type(x) is str and x for x in v) and len(set(v)) == len(v), "unique nonempty names required")
    return set(v)

def report_contract(contract, ir, anchors, app_prefix):
    require(type(contract) is dict and set(contract) == {"schema", "functions"} and contract["schema"] == "bind.static-function-boundary-v1", "contract schema")
    require(type(contract["functions"]) is list and 1 <= len(contract["functions"]) <= 128, "bounded functions required")
    require(ir["schema"] == 5 and ir["imports"] == [] and ir["atomic_regions"] == [], "bounded original pure non-atomic schema5 only")
    functions = ir["functions"]
    require(type(functions) is list and 1 <= len(functions) <= 512, "bounded original function graph")
    for i, f in enumerate(functions):
        require(type(f) is dict and type(f.get("id")) is str and type(f.get("index")) is int and f["index"]==i, "complete checked function identities required")
        require(type(f.get("effect_mask")) is int and f["effect_mask"] >= 0 and type(f.get("may_pause")) is bool and type(f.get("requires_atomic")) is bool, "complete checked effect metadata required")
        require(names(f.get("exits")) and type(f.get("code")) is list and f["code"], "complete checked exits/code required")
        require(all(type(x) is dict and type(x.get("pc")) is int and x["pc"]==j and type(x.get("path")) is str and type(x.get("op")) is str for j,x in enumerate(f["code"])), "complete checked instruction metadata required")
    require(sum(len(f["code"]) for f in functions) <= 25000, "bounded checked instructions")
    require(type(ir.get("entry")) is int and 0<=ir["entry"]<len(functions), "original entry required")
    lookup = {f["id"]: f for f in functions}
    byindex = {f["index"]: f["id"] for f in functions}
    require(len(lookup)==len(byindex)==len(functions), "unique checked identifiers")
    results=[]; roots=set()
    for rule in contract["functions"]:
        require(type(rule) is dict and set(rule)=={"function","allow_transitive_calls","require_pure","allowed_exits"}, "explicit exact function contract")
        root=rule["function"]
        require(type(root) is str and root not in roots and rule["require_pure"] is True, "distinct functions and require_pure=true required")
        roots.add(root)
        allowed=names(rule["allow_transitive_calls"]); exits=names(rule["allowed_exits"])
        require(root not in allowed and exits, "root is implicit; exits required")
        if root not in lookup or not allowed <= lookup.keys():
            results.append({"function":root,"status":"UNKNOWN","reason":"declared checked function not found", "missing": sorted(({root}|allowed)-lookup.keys())})
            continue
        seen=set(); queue=[root]; conflicts=[]; unknown=[]; edges=[]
        while queue:
            name=queue.pop()
            if name in seen: continue
            seen.add(name)
            f=lookup[name]
            if f.get("effect_mask") != 0 or f.get("may_pause") is not False or f.get("requires_atomic") is not False:
                conflicts.append({"kind":"PURE_BOUNDARY","function":name})
            actual_exits=names(f["exits"])
            if name==root and not actual_exits <= exits:
                conflicts.append({"kind":"EXIT_BOUNDARY","function":name,"extra_exits":sorted(actual_exits-exits)})
            for ins in f["code"]:
                op=ins.get("op")
                if op=="call":
                    target=byindex.get(ins.get("a")) if type(ins.get("a")) is int else None
                    if target is None:
                        unknown.append({"function":name,"pc":ins["pc"],"reason":"unknown checked call target"})
                        continue
                    row={"caller":name,"callee":target,"checked_pc":ins["pc"],"path":ins["path"]}
                    matches=[a for a in anchors if a["caller"]==name and a["callee"]==target and a["checked_pc"]==ins["pc"]]
                    if len(matches)==1:
                        row["node_id"]=matches[0]["node_id"]
                    elif name.startswith(app_prefix):
                        unknown.append({"function":name,"pc":ins["pc"],"reason":"missing or ambiguous stable app call anchor"})
                    edges.append(row)
                    queue.append(target)
                    if target != root and target not in allowed:
                        conflicts.append({"kind":"UNDECLARED_TRANSITIVE_CALL",**row})
                elif op not in NONCALL:
                    unknown.append({"function":name,"pc":ins["pc"],"reason":"unsupported checked opcode","op":op})
        results.append({"function":root,"status":"UNKNOWN" if unknown else "CONFLICT" if conflicts else "MATCH","declared_allowed_calls":sorted(allowed),"reachable_functions":sorted(seen),"all_checked_static_edges":edges,"declared_allowed_root_exits":sorted(exits),"actual_root_exits":lookup[root]["exits"],"conflicts":conflicts,"unknown":unknown})
    return results

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for opt in ("bind","locator","pin","contract","contract-sha256","output"):
        p.add_argument("--"+opt,required=True)
    a=p.parse_args()
    result={"schema":"bind.static-function-boundary-report-v1","approval_granted":False,"database_write":False,"host_granted":False,"all_inputs_proved":False,"production_enforcement":False}
    try:
        contract,contract_hash=read(Path(a.contract));require(contract_hash==a.contract_sha256,"explicit independent contract hash mismatch")
        result["contract_sha256"]=contract_hash
        pin, pin_hash=read(Path(a.pin))
        loc, loc_hash=read(Path(a.locator))
        out=Path(a.output).absolute()
        require(not out.exists() and not out.is_symlink() and out.parent.is_dir(),"fresh flow evidence directory required")
        # Original CLI pins and re-checks source, independently verifies schema5
        # IR, and checks every stored Gate case before returning its catalog.
        cmd=[str(Path(a.bind).absolute()),"project","source-local","flow","--locator",str(Path(a.locator).absolute()),"--local-pin",str(Path(a.pin).absolute()),"--output",str(out)]
        run=subprocess.run(cmd,capture_output=True,timeout=120,env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1"))
        require(run.returncode==0 and not run.stderr and len(run.stdout)<=4*1024*1024,"original flow rejected: "+run.stdout[:500].decode(errors="replace"))
        # Original flow report from same invocation; both files must agree with
        # selected current Pin, and the checked IR raw bytes with Core identity.
        flow=json.loads(run.stdout,object_pairs_hook=unique)
        stored,_=read(out/"call-flow-reference.json"); require(flow==stored,"original report changed")
        require(flow["ok"] is True and flow["status"]=="STATIC_CATALOG_ONLY" and flow["program"]==pin and flow["source_local_read_only"] is True and flow["approval_granted"] is False and flow["host_granted"] is False and flow["database_write"] is False,"exact read-only current Pin scope required")
        catalog,_=read(out/"catalog.json")
        require(catalog==flow["catalog"] and catalog["program"]==pin,"catalog Pin mismatch")
        ir, ir_hash=read(out/"checked"/"checked-ir.json")
        # The original canonical identity encoding is stored as raw bytes.
        require(ir_hash==catalog["checked_ir_sha256"],"checked IR hash differs")
        source_check,_=read(out/"checked"/"source-check.stdout")
        translation,_=read(out/"checked"/"source-translate.stdout")
        require(source_check["ok"] is True and source_check["functions"]==len(ir["functions"]) and source_check["checked_ir_sha256"]==ir_hash and translation["ok"] is True and translation["ir"]==ir and translation["checked_ir_sha256"]==ir_hash and translation["source_sha256"]==source_check["source_sha256"], "complete original translated checked graph required")
        check,_=read(out/"checked"/"independent-check-ir.stdout")
        require(check["ok"] is True and check["functions"]==len(ir["functions"]) and check["checked_ir_sha256"]==check["checked_ir_raw_sha256"]==ir_hash and check["independent_transport_verified"] is True and check["source_sha256"] is None and check["revision"]==pin["revision"], "original independently checked IR required")
        app=catalog["app"]
        require(type(app["id"]) is str and type(app["version"]) is str, "original application identity")
        rows=report_contract(contract,ir,catalog["anchors"],app["id"]+"@"+app["version"]+"::")
        require(read(Path(a.contract))[1]==contract_hash and read(Path(a.pin))[1]==pin_hash and read(Path(a.locator))[1]==loc_hash,"inputs changed")
        states={r["status"] for r in rows}
        result.update(program=pin,checked_ir_sha256=ir_hash,functions=rows,status="UNKNOWN" if "UNKNOWN" in states else "CONFLICT" if "CONFLICT" in states else "MATCH")
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
        result.update(status="UNKNOWN",reason=str(error))
    result["ok"]=result["status"]=="MATCH"
    print(json.dumps(result,ensure_ascii=False,sort_keys=True))
    return 0 if result["ok"] else 2
if __name__=="__main__":
    sys.exit(main())
