#!/usr/bin/env python3
"""Read-only explicit-site signature collaboration guidance for the attested Bind source-local path."""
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
SIG_KEYS = {"op", "design", "draft_sha256", "bindings"}
DESIGN_KEYS = {"definition_id", "expected_definition_sha", "new_port", "type", "display_index", "body_leaf_id", "old_body_leaf_sha"}
SITE_KEYS = {"call_node_id", "old_node_sha", "owner", "module", "package", "path", "evaluation_edges"}
CHOICE_KEYS = {"call_node_id", "owner", "module", "literal_type", "matching_caller_formals"}
HEX = re.compile(r"[0-9a-f]{64}")
NODE = re.compile(r"N[1-9][0-9]*")


def emit(ok, code=None, reason=None, **details):
    # No preview, approval, or commit authority is ever obtained here.
    e = {"ok": ok, "schema": "bind-signature-reproposal-guide-v1", "advisory_only": True,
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


def require(condition, message):
    if not condition:
        raise ValueError(message)


def node_id(v):
    return isinstance(v,str) and NODE.fullmatch(v) is not None


def canonical_sha(obj):
    return sha(json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode())


def draft_packet(packet,pin,design):
    require(type(packet) is dict and packet.get("ok") is True and
            packet.get("relation")=="standard-signature-draft" and
            packet.get("status")=="EXPLICIT_PRIVATE_SIGNATURE_VALUES_REQUIRED" and
            packet.get("all_values_explicitly_required") is True and
            same(packet.get("program"),pin),"original explicit signature draft not confirmed")
    d=packet["draft"];t=packet["request_template"];choices=packet["binding_choices"]
    require(type(d) is dict and set(d)=={"schema","program","design","dynamic_exclusions","body_leaf","sites"} and
            d["schema"]=="bind-project-signature-draft-v1" and same(d["program"],pin)
            and same(d["design"],design) and d["dynamic_exclusions"]==[],"exact static draft/design required")
    require(type(d["body_leaf"]) is dict and set(d["body_leaf"])=={"node_id","path"}
            and d["body_leaf"]["node_id"]==design["body_leaf_id"],"exact selected body leaf required")
    h=canonical_sha(d)
    require(packet["draft_sha256"]==h and type(t) is dict and set(t)==SIG_KEYS and t["op"]=="standard_signature_add_v1"
            and same(t["design"],design) and t["draft_sha256"]==h,"exact original draft hash/template required")
    s=d["sites"];require(type(s) is list and 1<=len(s)<=256 and type(packet["static_call_count"]) is int
                         and packet["static_call_count"]==len(s),"complete bounded static sites required")
    require(all(type(z) is dict and set(z)==SITE_KEYS and node_id(z["call_node_id"]) and hex_digest(z["old_node_sha"])
                and isinstance(z["owner"],str) and type(z["evaluation_edges"]) is list for z in s),"invalid static site")
    ids=[z["call_node_id"] for z in s];require(len(ids)==len(set(ids)),"duplicate callsite")
    bare=[{k:z[k] for k in ("call_node_id","old_node_sha")} for z in s]
    require(same(t["bindings"],bare),"signature draft template and sites differ")
    require(type(choices) is list and len(choices)==len(s),"all binding choices required")
    require(all(type(c) is dict and set(c)==CHOICE_KEYS and c["call_node_id"]==z["call_node_id"]
                and c["owner"]==z["owner"] and c["module"]==z["module"] and c["literal_type"]=="i64"
                and type(c["matching_caller_formals"]) is list for c,z in zip(choices,s)),"site/formal choices differ")
    for c in choices:
        ps=c["matching_caller_formals"]
        require(all(type(p) is dict and set(p)=={"port_id","abi_name","name","type"}
                    and isinstance(p["port_id"],str) and p["type"]=="i64" for p in ps)
                and len({p["port_id"] for p in ps})==len(ps),"exact i64 formal choices required")
    return d,t,choices


def verify_request(req,packet,base):
    require(type(req) is dict and set(req)==SIG_KEYS and req["op"]=="standard_signature_add_v1","explicit signature-add request required")
    design=req["design"]
    require(type(design) is dict and set(design)==DESIGN_KEYS and design["type"]=="i64"
            and isinstance(design["definition_id"],str) and isinstance(design["new_port"],str)
            and type(design["display_index"]) is int and design["display_index"]>=0
            and node_id(design["body_leaf_id"]) and hex_digest(design["old_body_leaf_sha"])
            and hex_digest(design["expected_definition_sha"]),"exact i64 design with selected body leaf required")
    d,t,choices=draft_packet(packet,base,design)
    require(req["draft_sha256"]==t["draft_sha256"] and type(req["bindings"]) is list
            and len(req["bindings"])==len(t["bindings"]),"all exact original callsite values required")
    for r,b,c in zip(req["bindings"],t["bindings"],choices):
        require(type(r) is dict and set(r)=={"call_node_id","old_node_sha","value"}
                and same({k:r[k] for k in b},b),"original call identity/fingerprint differs")
        val=r["value"]
        require(type(val) is dict and ((set(val)=={"op","value"} and val["op"]=="const"
                    and type(val["value"]) is int and -(1<<63)<=val["value"]<(1<<63))
                or (set(val)=={"op","id"} and val["op"]=="ref"
                    and val["id"] in [p["port_id"] for p in c["matching_caller_formals"]])),"same-type explicit literal or actual caller formal required")
    return d,t,choices


def verify_refs(q,pin,draft):
    require(type(q) is dict and q.get("ok") is True and same(q.get("program"),pin)
            and same(q.get("calls"),draft["sites"]) and q.get("closures")==[] and q.get("dynamic")==[]
            and q.get("type_refs")==[],"complete static references not confirmed")


def verify_affected(q,pin,draft):
    require(type(q) is dict and q.get("ok") is True and same(q.get("program"),pin)
            and q.get("relation")=="standard-affected-definitions" and q.get("analysis_only") is True
            and q.get("complete_static_call_walk") is True and q.get("approval_granted") is False
            and q.get("database_write") is False and q.get("all_inputs_proved") is False
            and q.get("original_full_check_and_gate_required") is True and q.get("gate_cases_to_skip")==[]
            and q.get("scope")=="accepted_static_reverse_calls_only","original static impact scope is not confirmed")
    target=draft["design"]["definition_id"]
    require(q.get("targets")==[{"app_owned":True,"definition_id":target}]
            and type(q.get("affected_definitions")) is list and type(q.get("call_sites")) is list
            and type(q.get("original_gate_case_count")) is int and type(q.get("potential_gate_case_ids")) is list,
            "exact affected definition and call-site closure required")
    direct={(z["call_node_id"],z["caller"],z["call_node_sha256"]) for z in q["call_sites"] if z["callee"]==target}
    expect={(z["call_node_id"],z["owner"],z["old_node_sha"]) for z in draft["sites"]}
    require(direct==expect,"affected direct call sites disagree with complete signature draft")
    return {k:v for k,v in q.items() if k not in ("program","index_stats")}


def verify_preview(old,pin,req,draft):
    pre=old["preview"];c=pre["change"];ids=[x["call_node_id"] for x in draft["sites"]]
    require(old["ok"] is True and all(same(p,pin) for p in (old["program"],old["base_program"],pre["program"]))
            and same(pre["request"],req) and type(pre["candidate_revision"]) is int
            and pre["candidate_revision"]==pin["revision"]+1 and pre["status"]=="checked_candidate_execution_pending"
            and pre["all_binding_values_explicit"] is True and pre["surviving_eval_order_preserved"] is True
            and pre["explicit_static_call_count"]==len(ids) and c["operation"]=="signature_add"
            and c["inverse_source_exact"] is True and same(c["affected_calls"],ids)
            and type(c["allocated_node_ids"]) is list and len(c["allocated_node_ids"])==len(ids),
            "prior candidate does not match original request/Pin and complete explicit sites")


def main():
    ap=argparse.ArgumentParser(description="Review complete explicit-site signature footprint on the real current head; never rewrite or execute a signature request.")
    for flag,hint in (
        ("bind","trusted absolute Python CLI from verified tool-info"),("bind-sha256","same trusted tool-info CLI SHA-256"),
        ("locator","same accepted project locator"),("base-pin","original accepted Pin"),("head-pin","actual newer accepted Pin"),
        ("request-file","original unchanged explicit-site signature-add request"),("prior-preview","original successful preview"),
        ("prior-draft","actual original signature-draft query JSON"),("prior-refs","actual original refs query JSON"),
        ("prior-affected","actual original affected-definitions query JSON"),
    ):
        ap.add_argument("--"+flag,required=True,help=hint)
    a=ap.parse_args();b=Path(a.bind)
    if not b.is_absolute() or not hex_digest(a.bind_sha256):
        emit(False,"E_SIGNATURE_INPUT","trusted absolute CLI and independent SHA required")
    keys=("locator","base_pin","head_pin","request_file","prior_preview","prior_draft","prior_refs","prior_affected")
    inp={k:Path(getattr(a,k)).absolute() for k in keys}
    limits={k:PREVIEW_LIMIT for k in keys};limits.update(locator=REQUEST_LIMIT,base_pin=PIN_LIMIT,head_pin=PIN_LIMIT,request_file=REQUEST_LIMIT)
    try:
        cli=bounded(b,CLI_LIMIT);require(sha(cli[0])==a.bind_sha256 and cli[1][2]&0o111,"trusted CLI SHA/identity differs")
        files={k:bounded(inp[k],limits[k]) for k in keys};raw={k:v[0] for k,v in files.items()}
        base=parse(raw["base_pin"]);head=parse(raw["head_pin"]);req=parse(raw["request_file"])
        old_d=parse(raw["prior_draft"]);old_refs=parse(raw["prior_refs"]);old_aff=parse(raw["prior_affected"]);old_preview=parse(raw["prior_preview"])
        require(exact_pin(base) and exact_pin(head),"unsupported Pin shape")
    except (OSError,ValueError,TypeError,KeyError,RecursionError,RuntimeError) as exc:
        emit(False,"E_SIGNATURE_INPUT","invalid exact bounded input or trusted CLI",detail=str(exc))
    if base["store_id"]!=head["store_id"] or head["revision"]<=base["revision"]:
        emit(False,"E_SIGNATURE_CONFLICT","same Store and actual newer accepted Pin required")
    try:
        draft,template,choices=verify_request(req,old_d,base)
        verify_refs(old_refs,base,draft);aff=verify_affected(old_aff,base,draft);verify_preview(old_preview,base,req,draft)
    except (ValueError,TypeError,KeyError,AttributeError,RecursionError) as exc:
        emit(False,"E_SIGNATURE_CONFLICT","historical explicit-site request, draft, preview, references or impact did not match",detail=str(exc))
    info={"definition_id":req["design"]["definition_id"],"base_revision":base["revision"],"head_revision":head["revision"],
          "original_request_sha256":sha(raw["request_file"]),"old_request_reusable":False}
    env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"}
    def still_exact():
        return bounded(b,CLI_LIMIT)==cli and all(bounded(inp[k],limits[k])==files[k] for k in keys)
    def query(body):
        ret=None
        try:
            if not still_exact():emit(False,"E_SIGNATURE_CONFLICT","input or trusted CLI changed before query",**info)
            with tempfile.TemporaryDirectory(prefix="bind-signature-query-") as tmp:
                q=Path(tmp)/"request.json";q.write_text(json.dumps(body))
                with tempfile.TemporaryFile() as out,tempfile.TemporaryFile() as err:
                    z=subprocess.run([sys.executable,"-B",str(b),"project","source-local","query","--locator",str(inp["locator"]),
                                      "--local-pin",str(inp["head_pin"]),"--request-file",str(q)],env=env,stdout=out,stderr=err,timeout=120)
                    ret=z.returncode
                    if out.tell()>QUERY_LIMIT or err.tell()>QUERY_LIMIT:
                        emit(False,"E_SIGNATURE_CONFLICT","original query output exceeded bound",original_returncode=ret,**info)
                    out.seek(0);o=out.read();err.seek(0);e=err.read()
            if not still_exact():emit(False,"E_SIGNATURE_CONFLICT","input or trusted CLI changed during query",original_returncode=ret,**info)
            d=parse(o)
        except subprocess.TimeoutExpired:
            emit(False,"E_SIGNATURE_CONFLICT","original query timed out; unknown target",original_returncode=None,**info)
        except (OSError,ValueError,TypeError,RecursionError,RuntimeError) as exc:
            emit(False,"E_SIGNATURE_CONFLICT","original query or exact input could not confirm target",original_returncode=ret,detail=str(exc),**info)
        if ret or e or type(d) is not dict or d.get("ok") is not True or not same(d.get("program"),head):
            emit(False,"E_SIGNATURE_CONFLICT","original query refused or did not confirm head",original_returncode=ret,
                 original_code=d.get("code") if type(d) is dict else None,**info)
        return d
    nd=query({"relation":"standard-signature-draft","design":req["design"],"max_bytes":65536})
    nr=query({"relation":"standard-refs","definition_id":info["definition_id"],"max_bytes":65536})
    na=query({"relation":"standard-affected-definitions","targets":[{"definition_id":info["definition_id"]}]})
    try:
        d2,t2,c2=draft_packet(nd,head,req["design"])
        verify_refs(nr,head,d2);aff2=verify_affected(na,head,d2)
    except (ValueError,TypeError,KeyError,AttributeError,RecursionError) as exc:
        emit(False,"E_SIGNATURE_CONFLICT","current complete footprint not confirmed",detail=str(exc),**info)
    before={z["call_node_id"]:z for z in draft["sites"]};after={z["call_node_id"]:z for z in d2["sites"]}
    changed=sorted(k for k in before.keys()&after.keys() if not same(before[k],after[k]))
    added=sorted(after.keys()-before.keys());removed=sorted(before.keys()-after.keys())
    # Only program Pin and its derived draft digest may differ. Caller choices,
    # the whole draft footprint, all references, and reverse impact must agree.
    if (changed or added or removed or not same({k:v for k,v in draft.items() if k!="program"},{k:v for k,v in d2.items() if k!="program"})
        or not same({k:v for k,v in template.items() if k!="draft_sha256"},{k:v for k,v in t2.items() if k!="draft_sha256"})
        or not same(choices,c2) or not same(aff,aff2)):
        emit(False,"E_SIGNATURE_CONFLICT","complete signature footprint or typed binding choices changed; reconsider all original sites",
             changed_call_node_ids=changed,added_call_node_ids=added,removed_call_node_ids=removed,**info)
    if t2["draft_sha256"]==template["draft_sha256"]:
        emit(False,"E_SIGNATURE_CONFLICT","current revision-specific draft identity unexpectedly did not change",**info)
    emit(True,suggestion="obtain_new_signature_draft_and_explicitly_review_every_binding",
         original_request_unchanged=True,verified_static_call_count=len(before),new_draft_required=True,
         independent_intent_review_required=True,original_preview_required=True,original_full_gate_required=True,
         scope="identical observed static footprint only; no automatic mapping, request rewrite, preview, commit, or business equivalence",**info)

if __name__=="__main__":
    main()
