#!/usr/bin/env python3
"""Read-only bounded independent business impact review for the attested Bind source-local path."""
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
    # No preview, approval, or commit authority is ever obtained here.
    e = {"ok": ok, "schema": "bind-business-review-guide-v1", "advisory_only": True,
         "preview_performed": False, "approval_granted": False, "commit_performed": False,
         "request_not_rewritten_by_helper": True, "impact_performed": False, "all_inputs_proved": False}
    if code is not None:
        e.update(code=code, reason=reason)
    e.update(details)
    print(json.dumps(e, ensure_ascii=False, sort_keys=True))
    raise SystemExit(0 if ok else 2)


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


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def canonical_sha(x):
    return sha(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode())


def verify_request(r):
    require(type(r) is dict and isinstance(r.get("node_id"),str) and NODE.fullmatch(r["node_id"]) is not None
            and hex_digest(r.get("old_node_sha")),"exact original target and fingerprint required")
    op=r.get("op")
    if op=="standard_replace_operator_v1":
        require(set(r)==OPERATOR_KEYS and isinstance(r.get("new_operator"),str) and r["new_operator"] in COMPARATORS,
                "only an original direct i64 comparator request is supported")
        return dict(r)
    require(op=="standard_replace_expression_v1" and set(r)==REQ_KEYS and type(r["value"]) is dict
            and set(r["value"])=={"op","value"} and r["value"]["op"]=="const","only exact scalar expression or comparator requests supported")
    v=r["value"]["value"]
    require((type(v) is int and -(1<<63)<=v<(1<<63)) or type(v) in (bool,str) or v is None,
            "exact supported scalar constant required")
    # Original impact admits a scalar leaf, not arbitrary expression editing.
    # A separately verified candidate_source hash below is mandatory.
    return {**r,"op":"standard_replace_leaf_v1"}


def verify_advice(d,r,raw_req,head):
    require(type(d) is dict and d.get("ok") is True and d.get("schema")=="bind-reproposal-guide-v1"
            and d.get("suggestion")=="repreview_identical_request_on_confirmed_head"
            and d.get("advisory_only") is True and d.get("original_request_unchanged") is True
            and d.get("request_not_rewritten_by_helper") is True and d.get("preview_performed") is False
            and d.get("approval_granted") is False and d.get("commit_performed") is False
            and d.get("independent_intent_review_required") is True and d.get("original_preview_required") is True
            and d.get("original_full_gate_required") is True and type(d.get("original_returncode")) is int and d["original_returncode"]==0
            and d.get("edit_operation")==r["op"] and d.get("original_request_sha256")==sha(raw_req)
            and type(d.get("head_revision")) is int and d["head_revision"]==head["revision"]
            and type(d.get("base_revision")) is int and d["base_revision"]<head["revision"]
            and d.get("node_id")==r["node_id"] and d.get("old_node_sha")==d.get("current_node_sha")==r["old_node_sha"]
            and isinstance(d.get("definition_id"),str),"supplied structural re-proposal advice does not match request/head")
    return d["definition_id"]


def verify_preview(d,r,head,definition):
    p=d["preview"];c=p["change"]
    require(d["ok"] is True and all(same(v,head) for v in (d["program"],d["base_program"],p["program"]))
            and same(p["request"],r) and type(p["candidate_revision"]) is int and p["candidate_revision"]==head["revision"]+1
            and p["status"]=="checked_candidate_execution_pending" and hex_digest(p["candidate_source_sha256"])
            and hex_digest(p["approved_spec_sha256"]) and c["node_id"]==r["node_id"] and c["old_node_sha"]==r["old_node_sha"]
            and c["definition_id"]==definition and c["preserved_node_identity"] is True,
            "current original preview did not match actual head and exact request")
    if r["op"]=="standard_replace_operator_v1":
        require(c["operation"]=="replace_operator" and c["operand_order_unchanged"] is True
                and c["new_operator"]==r["new_operator"] and c["scope"]==COMPARATOR_SCOPE,
                "current preview is not the supported comparator replacement")
    else:
        require(c["operation"]=="replace_expression" and c["locked_app_owned"] is True,
                "current preview is not the supported owned scalar expression")
    return p


def read_cases(doc):
    require(type(doc) is dict and set(doc)=={"cases"} and type(doc["cases"]) is list
            and 1<=len(doc["cases"])<=16,"supply 1..16 explicit independent cases only; no guessed inputs/domain")
    wanted={}
    for c in doc["cases"]:
        require(type(c) is dict and set(c)=={"args","expected","reference"} and type(c["args"]) is dict
                and isinstance(c["reference"],str) and 0<len(c["reference"])<=256,
                "each case requires explicit args, expected value, and independent reference")
        key=canonical_sha(c["args"]);require(key not in wanted,"duplicate independent input case")
        wanted[key]=c
    return wanted


def main():
    ap=argparse.ArgumentParser(description="Review independently supplied business witnesses with the actual original read-only impact tool; never commit.")
    for flag,hint in (
        ("bind","trusted absolute Python source-local CLI from verified tool-info"),
        ("bind-sha256","same trusted tool-info CLI SHA-256"),("locator","same accepted project locator"),
        ("head-pin","actual current accepted Pin"),("request-file","original unchanged edit request"),
        ("reproposal-result","supplied original readonly structural advice JSON, not an authority credential"),
        ("current-preview","real fresh original preview JSON for exact request and current head"),
        ("cases-file","1..16 independent explicit expected/reference cases; no automatic inferred rules"),
    ):
        ap.add_argument("--"+flag,required=True,help=hint)
    a=ap.parse_args();b=Path(a.bind)
    if not b.is_absolute() or not hex_digest(a.bind_sha256):
        emit(False,"E_BUSINESS_INPUT","trusted absolute CLI and independent SHA required")
    keys=("locator","head_pin","request_file","reproposal_result","current_preview","cases_file")
    inp={k:Path(getattr(a,k)).absolute() for k in keys}
    limits={"locator":REQUEST_LIMIT,"head_pin":PIN_LIMIT,"request_file":REQUEST_LIMIT,
            "reproposal_result":REQUEST_LIMIT,"current_preview":PREVIEW_LIMIT,"cases_file":REQUEST_LIMIT}
    try:
        cli=bounded(b,CLI_LIMIT);require(sha(cli[0])==a.bind_sha256 and cli[1][2]&0o111,"trusted CLI SHA/identity differs")
        files={k:bounded(inp[k],limits[k]) for k in keys};raw={k:v[0] for k,v in files.items()}
        head=parse(raw["head_pin"]);r=parse(raw["request_file"]);advice=parse(raw["reproposal_result"])
        preview=parse(raw["current_preview"]);doc=parse(raw["cases_file"])
        require(exact_pin(head),"unsupported Pin schema")
        impact_req=verify_request(r)
        wanted=read_cases(doc)
    except (OSError,ValueError,TypeError,KeyError,RecursionError,RuntimeError) as exc:
        emit(False,"E_BUSINESS_INPUT","invalid bounded exact input or explicit independent cases",detail=str(exc))
    try:
        definition=verify_advice(advice,r,raw["request_file"],head)
        pre=verify_preview(preview,r,head,definition)
    except (ValueError,TypeError,KeyError,AttributeError,RecursionError) as exc:
        emit(False,"E_BUSINESS_CONFLICT","structural advice or current candidate identity not confirmed",detail=str(exc))
    info={"head_revision":head["revision"],"node_id":r["node_id"],"definition_id":definition,
          "original_request_sha256":sha(raw["request_file"]),"independent_cases_sha256":sha(raw["cases_file"]),
          "expected_candidate_source_sha256":pre["candidate_source_sha256"]}
    env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"}
    def still_exact():
        return bounded(b,CLI_LIMIT)==cli and all(bounded(inp[k],limits[k])==files[k] for k in keys)
    ret=None;ran=False
    try:
        if not still_exact():emit(False,"E_BUSINESS_CONFLICT","input or trusted CLI changed before impact",**info)
        with tempfile.TemporaryDirectory(prefix="bind-business-review-") as tmp:
            req=Path(tmp)/"impact-request.json"
            req.write_text(json.dumps(impact_req,separators=(",",":")))
            with tempfile.TemporaryFile() as out,tempfile.TemporaryFile() as err:
                ran=True
                z=subprocess.run([sys.executable,"-B",str(b),"project","source-local","impact",
                                  "--locator",str(inp["locator"]),"--local-pin",str(inp["head_pin"]),
                                  "--request-file",str(req),"--cases-file",str(inp["cases_file"])],
                                  env=env,stdout=out,stderr=err,timeout=180)
                ret=z.returncode
                if out.tell()>QUERY_LIMIT or err.tell()>QUERY_LIMIT:
                    emit(False,"E_BUSINESS_CONFLICT","original impact output exceeded bound; witnesses unknown",impact_performed=True,original_returncode=ret,**info)
                out.seek(0);o=out.read();err.seek(0);e=err.read()
        if not still_exact():emit(False,"E_BUSINESS_CONFLICT","input or trusted CLI changed during impact",impact_performed=True,original_returncode=ret,**info)
        d=parse(o)
    except subprocess.TimeoutExpired:
        emit(False,"E_BUSINESS_CONFLICT","original impact timed out; witnesses unknown",impact_performed=ran,original_returncode=None,**info)
    except (OSError,ValueError,TypeError,RecursionError,RuntimeError) as exc:
        emit(False,"E_BUSINESS_CONFLICT","original impact or exact input could not confirm witnesses",
             impact_performed=ran,original_returncode=ret,detail=str(exc),**info)
    info.update(impact_performed=True,original_returncode=ret,original_impact_stdout_sha256=sha(o))
    if ret or e or type(d) is not dict or d.get("ok") is not True:
        emit(False,"E_BUSINESS_CONFLICT","original impact refused or could not confirm witnesses",
             original_code=d.get("code") if type(d) is dict else None,**info)
    if (d.get("schema")!="bind.source-local-impact-v1" or not same(d.get("program"),head)
        or d.get("candidate_source_sha256")!=pre["candidate_source_sha256"]
        or d.get("approved_spec_sha256")!=pre["approved_spec_sha256"]):
        emit(False,"E_BUSINESS_CONFLICT","original impact candidate/head/policy identity mismatch; do not use these witnesses",
             actual_impact_candidate_source_sha256=d.get("candidate_source_sha256"),**info)
    anchor=d.get("anchor")
    if (type(anchor) is not dict or anchor.get("node_id")!=r["node_id"] or anchor.get("definition_id")!=definition
        or d.get("business_approval_granted") is not False or d.get("committed") is not False or d.get("host_granted") is not False):
        emit(False,"E_BUSINESS_CONFLICT","original read-only impact scope did not match target",**info)
    gate=d.get("existing_gate")
    if (type(gate) is not dict or gate.get("status")!="ALL_EXISTING_APPROVED_CASES_TESTED_PASS"
        or gate.get("not_all_inputs_proved") is not True or type(gate.get("tested_cases")) is not int
        or gate["tested_cases"]<1 or type(gate.get("case_ids")) is not list or len(gate["case_ids"])!=gate["tested_cases"]):
        emit(False,"E_BUSINESS_CONFLICT","original finite Gate did not confirm complete replay",existing_gate_status=gate.get("status") if type(gate) is dict else None,**info)
    info.update(existing_gate_status=gate["status"],existing_gate_case_count=gate["tested_cases"])
    probes=d.get("probes");seen=set();rows=[];failed=[]
    try:
        require(type(probes) is list and len(probes)==len(wanted),"missing or additional explicit witness")
        for p in probes:
            key=canonical_sha(p["args"])
            require(key in wanted and key not in seen,"unexpected or duplicate observed input")
            seen.add(key);c=wanted[key]
            require(same(p["args"],c["args"]) and same(p["independent_supplied_expected"],c["expected"])
                    and p["reference"]==c["reference"] and p["reference_provenance"]=="caller_asserted_not_tool_verified"
                    and p["selection"]=="explicit","independent input/reference provenance differs")
            base,cand=p["base"],p["candidate"]
            observed=all(type(x) is dict and x.get("status")=="OBSERVED" and "value" in x
                         and type(x.get("steps")) is int and x["steps"]>=0 and hex_digest(x.get("checked_ir_sha256"))
                         for x in (base,cand))
            status="UNKNOWN_WITNESS"
            if observed:
                status="MATCHES_SUPPLIED_REFERENCE" if same(cand["value"],c["expected"]) else "CONFLICTS_WITH_SUPPLIED_REFERENCE"
                consistent=(p.get("business_truth")==status and p.get("observed_change") in ("CHANGED_AT_THIS_INPUT","NO_CHANGE_AT_THIS_INPUT")
                    and (p["observed_change"]=="NO_CHANGE_AT_THIS_INPUT")==same(base["value"],cand["value"])
                    and type(p.get("base_matches_supplied_reference")) is bool
                    and p["base_matches_supplied_reference"]==same(base["value"],c["expected"]))
                if not consistent:status="UNKNOWN_WITNESS"
            row={"args":c["args"],"expected":c["expected"],"reference":c["reference"],"status":status,
                 "existing_exact_coverage":p.get("exact_input_coverage")}
            if observed:
                row.update(base_value=base["value"],candidate_value=cand["value"],base_steps=base["steps"],candidate_steps=cand["steps"])
            rows.append(row)
            if status!="MATCHES_SUPPLIED_REFERENCE":failed.append(row)
        require(seen==set(wanted),"not every supplied explicit witness observed")
    except (ValueError,TypeError,KeyError,AttributeError,RecursionError) as exc:
        emit(False,"E_BUSINESS_CONFLICT","original impact did not confirm exact complete witnesses",detail=str(exc),**info)
    info.update(witnesses=rows,failed_witnesses=failed,other_inputs_remain_unknown=True,original_request_unchanged=True)
    if failed:
        emit(False,"E_BUSINESS_CONFLICT","at least one required independent witness conflicts or is unknown; do not accept candidate",**info)
    emit(True,suggestion="explicitly_review_finite_witnesses_before_any_acceptance",
         independent_intent_review_required=True,original_full_gate_required=True,
         scope="finite observed witnesses only; no business equivalence, new rule approval, or commit authorization",**info)

if __name__=="__main__":
    main()
