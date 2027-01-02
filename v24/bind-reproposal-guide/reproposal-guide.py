#!/usr/bin/env python3
"""Read-only, narrow re-proposal guidance for the attested Bind source-local path."""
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
    e = {"ok": ok, "schema": "bind-reproposal-guide-v1", "advisory_only": True,
         "preview_performed": False, "approval_granted": False, "commit_performed": False,
         "request_not_rewritten_by_helper": True}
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


def literal_type(req):
    v = req.get("value")
    if type(v) is not dict or set(v) != {"op", "value"} or v["op"] != "const":
        return None
    n = v["value"]
    if type(n) is int and -(1<<63) <= n < (1<<63):
        return "i64"
    if type(n) is bool:
        return "bool"
    if type(n) is str:
        return "text"
    if n is None:
        return "unit"
    return None


def main():
    ap = argparse.ArgumentParser(description="Read-only suggestion: retain an identical scalar expression or supported comparison edit request only if its target still has the same identity and fingerprint.")
    for arg, hint in (
        ("bind", "trusted absolute Python source-local executable from verified tool-info; never from a request"),
        ("bind-sha256", "trusted CLI SHA-256 from that same verified local tool-info"),
        ("locator", "same accepted project locator"),
        ("base-pin", "exact original accepted Pin used for previous preview"),
        ("head-pin", "actual newer accepted Pin; never inferred"),
        ("request-file", "original unchanged scalar constant replacement or supported i64 comparison edit request"),
        ("prior-preview", "original successful preview JSON for that request; no token is reused"),
    ):
        ap.add_argument("--"+arg, required=True, help=hint)
    args=ap.parse_args()
    b=Path(args.bind)
    if not b.is_absolute() or not hex_digest(args.bind_sha256):
        emit(False,"E_REPROPOSE_INPUT","select the trusted absolute CLI and its independently verified SHA-256")
    inp={k: Path(getattr(args,k)).absolute() for k in ("locator","base_pin","head_pin","request_file","prior_preview")}
    limits={"locator":REQUEST_LIMIT,"base_pin":PIN_LIMIT,"head_pin":PIN_LIMIT,"request_file":REQUEST_LIMIT,"prior_preview":PREVIEW_LIMIT}
    try:
        cli=bounded(b,CLI_LIMIT)
        if sha(cli[0])!=args.bind_sha256 or not cli[1][2]&0o111:
            raise ValueError("trusted executable CLI identity or SHA-256 differs")
        files={k:bounded(p,limits[k]) for k,p in inp.items()}
        raw={k:v[0] for k,v in files.items()}
        base=parse(raw["base_pin"]);head=parse(raw["head_pin"]);req=parse(raw["request_file"]);old=parse(raw["prior_preview"])
    except (OSError,ValueError,TypeError,RecursionError,RuntimeError) as exc:
        emit(False,"E_REPROPOSE_INPUT","invalid bounded exact input or trusted CLI",detail=str(exc))
    if not exact_pin(base) or not exact_pin(head):
        emit(False,"E_REPROPOSE_INPUT","unsupported Pin schema")
    if base["store_id"] != head["store_id"] or base["source_schema"] != head["source_schema"]:
        emit(False,"E_REPROPOSE_CONFLICT","different Store/schema; do not transfer the request")
    if head["revision"] <= base["revision"]:
        emit(False,"E_REPROPOSE_CONFLICT","head must be an explicitly newer accepted Pin")
    if (type(req) is not dict or not isinstance(req.get("node_id"),str)
            or NODE.fullmatch(req["node_id"]) is None or not hex_digest(req.get("old_node_sha"))):
        emit(False,"E_REPROPOSE_SCOPE","exact stable target and original fingerprint required")
    is_operator=(set(req)==OPERATOR_KEYS and req.get("op")=="standard_replace_operator_v1"
                 and isinstance(req.get("new_operator"),str) and req["new_operator"] in COMPARATORS)
    is_scalar=(set(req)==REQ_KEYS and req.get("op")=="standard_replace_expression_v1"
               and literal_type(req) is not None)
    if not is_operator and not is_scalar:
        emit(False,"E_REPROPOSE_SCOPE","only an exact scalar const expression or supported i64 comparator replacement is supported")
    typ=literal_type(req) if is_scalar else None
    relation="standard-edit-options" if is_operator else "standard-development-options"
    try:
        pre=old["preview"];change=pre["change"]
        valid=(old["ok"] is True and all(same(v,base) for v in (old["program"],old["base_program"],pre["program"]))
               and same(pre["request"],req) and type(pre["candidate_revision"]) is int and pre["candidate_revision"]==base["revision"]+1
               and pre["status"]=="checked_candidate_execution_pending"
               and change["node_id"]==req["node_id"] and change["old_node_sha"]==req["old_node_sha"]
               and change["preserved_node_identity"] is True and isinstance(change["definition_id"],str))
        if is_operator:
            valid=valid and (change["operation"]=="replace_operator"
                and change["old_operator"] in COMPARATORS and change["new_operator"]==req["new_operator"]
                and change["old_operator"]!=req["new_operator"] and change["operand_order_unchanged"] is True
                and change["allocated_node_ids"]==[] and change["retired_node_ids"]==[]
                and change["unrelated_source_unchanged"] is True and change["scope"]==COMPARATOR_SCOPE)
        else:
            valid=valid and (change["operation"]=="replace_expression" and change["locked_app_owned"] is True
                and change["checked_root_result_type"]==typ)
    except (KeyError,TypeError,AttributeError):
        valid=False
    if not valid:
        emit(False,"E_REPROPOSE_CONFLICT","previous preview does not exactly match the original accepted Pin and unchanged request")
    request_sha=sha(raw["request_file"])
    info={"node_id":req["node_id"],"base_revision":base["revision"],"head_revision":head["revision"],
          "original_request_sha256":request_sha}
    env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"}
    # Only dispatch the original query with explicit current Pin. It, not this
    # advisory, checks accepted graph/head and its real source-local authority.
    def still_exact():
        return bounded(b,CLI_LIMIT)==cli and all(bounded(inp[k],limits[k])==files[k] for k in inp)

    ret=None
    try:
        if not still_exact():
            emit(False,"E_REPROPOSE_CONFLICT","input or trusted CLI changed before discovery",**info)
        with tempfile.TemporaryDirectory(prefix="bind-reproposal-query-") as d:
            query=Path(d)/"query.json"
            query.write_text(json.dumps({"relation":relation,"node_id":req["node_id"]}))
            with tempfile.TemporaryFile() as out,tempfile.TemporaryFile() as err:
                z=subprocess.run([sys.executable,"-B",str(b),"project","source-local","query",
                                  "--locator",str(inp["locator"]),"--local-pin",str(inp["head_pin"]),
                                  "--request-file",str(query)],env=env,stdout=out,stderr=err,timeout=120)
                ret=z.returncode
                if out.tell()>QUERY_LIMIT or err.tell()>QUERY_LIMIT:
                    emit(False,"E_REPROPOSE_CONFLICT","original query response exceeded bound; target unknown",original_returncode=ret,**info)
                out.seek(0); o=out.read(); err.seek(0); e=err.read()
        if not still_exact():
            emit(False,"E_REPROPOSE_CONFLICT","input or trusted CLI changed during discovery; restart with actual head",
                 original_returncode=ret,**info)
        q=parse(o)
    except subprocess.TimeoutExpired:
        emit(False,"E_REPROPOSE_CONFLICT","original query timed out; target unknown",original_returncode=None,**info)
    except (OSError,ValueError,TypeError,RecursionError,RuntimeError) as exc:
        emit(False,"E_REPROPOSE_CONFLICT","original query or exact input could not confirm target",
             original_returncode=ret,detail=str(exc),**info)
    if type(q) is not dict or ret or e or q.get("ok") is not True:
        emit(False,"E_REPROPOSE_CONFLICT","original query refused or could not confirm current graph; do not retry blindly",
             original_returncode=ret, original_code=q.get("code") if type(q) is dict else None, **info)
    if (not same(q.get("program"),head) or q.get("relation")!=relation or
        q.get("node_id")!=req["node_id"] or q.get("definition_id")!=change["definition_id"]):
        emit(False,"E_REPROPOSE_CONFLICT","current target identity could not be established",**info)
    # In the original comparator query, operator_edit_supported is its own
    # admission of an app-owned comparison with two direct i64 operands.
    if is_scalar and (q.get("app_owned") is not True or q.get("kind")!="expr"):
        emit(False,"E_REPROPOSE_CONFLICT","current owned expression could not be established",**info)
    if q.get("node_sha")!=req["old_node_sha"]:
        emit(False,"E_REPROPOSE_CONFLICT","current node fingerprint changed; review the business intent instead",
             old_node_sha=req["old_node_sha"],current_node_sha=q.get("node_sha"),**info)
    if is_operator:
        template={"op":req["op"],"node_id":req["node_id"],"old_node_sha":req["old_node_sha"],"new_operator":None}
        allowed=q.get("allowed_operators")
        if (q.get("operator_edit_supported") is not True or q.get("scope")!=COMPARATOR_SCOPE or not same(q.get("request_template"),template)
                or q.get("current_operator")!=change["old_operator"] or type(allowed) is not list
                or req["new_operator"] not in allowed):
            emit(False,"E_REPROPOSE_CONFLICT","current tool no longer confirms the same i64 comparator template",**info)
        info.update(old_operator=change["old_operator"],proposed_operator=req["new_operator"])
    else:
        template={"op":req["op"],"node_id":req["node_id"],"old_node_sha":req["old_node_sha"],"value":None}
        opt=q.get("replace_expression")
        if q.get("source_result_type")!=typ or type(opt) is not dict or not same(opt.get("request_template"),template):
            emit(False,"E_REPROPOSE_CONFLICT","current tool no longer confirms the same typed edit template",**info)
    emit(True,suggestion="repreview_identical_request_on_confirmed_head",original_request_unchanged=True,original_returncode=ret,
         definition_id=q["definition_id"],edit_operation=req["op"],old_node_sha=req["old_node_sha"],current_node_sha=q["node_sha"],
         independent_intent_review_required=True,original_preview_required=True,original_full_gate_required=True,
         scope="identical target fingerprint only; no claim of unaffected dependencies, business equivalence, or race-free future preview",
         **info)

if __name__=="__main__":
    main()
