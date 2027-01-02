#!/usr/bin/env python3
"""Optional graph discovery shortcuts; the original Bind query is authoritative."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

MAX_RESULT = 1024 * 1024

def die(code, error):
    print(json.dumps({"ok": False, "code": code, "error": error,
                      "guide_only": True}, ensure_ascii=False))
    raise SystemExit(2)

def cli_args():
    p = argparse.ArgumentParser(
        description="Read only: find stable graph IDs and get the CURRENT Bind request template. No edits or approvals.",
        epilog="Then fill the returned template, run original project source-local preview, review independently, "
               "commit with its exact token and NEW --next-pin only after approval, then run with that Pin.")
    p.add_argument("--bind", required=True, help="actual absolute bind_executable from learn.py tool-info")
    p.add_argument("--locator", required=True, help="actual accepted normal source-local locator")
    p.add_argument("--pin", required=True, help="actual current local Pin (not a preview)")
    p.add_argument("--max-bytes", type=int, default=8192, choices=range(512,65537), metavar="512..65536")
    s=p.add_subparsers(dest="action",required=True)
    s.add_parser("ops",help="actual currently supported development operations")
    d=s.add_parser("defs",help="find actual DefIDs; page with --cursor")
    d.add_argument("--cursor",type=int,default=0)
    f=s.add_parser("find",help="search one definition for exact expression structure")
    f.add_argument("definition")
    f.add_argument("match",help='exact JSON object, e.g. {"op":"prim","name":"lt"}')
    f.add_argument("--cursor",type=int,default=0)
    f.add_argument("--limit",type=int,default=16)
    for name,hint in (("node","exact node value and fingerprint"),("operator","comparison template for actual NodeID"),
                      ("expression","expression template for actual NodeID")):
        s.add_parser(name,help=hint).add_argument("node")
    for name,hint in (("ports","actual definition ports"),("refs","actual static call references")):
        s.add_parser(name,help=hint).add_argument("definition")
    f=s.add_parser("affected",help="current static reverse-call closure (requires backend with affected-definitions)")
    f.add_argument("--definition-id", action="append", default=[])
    f.add_argument("--node-id", action="append", default=[])
    d=s.add_parser("signature-add",help="exact private definition draft; each caller still needs an explicit value")
    d.add_argument("definition");d.add_argument("new_port")
    d.add_argument("type",choices=("i64","bool","text","unit"))
    d.add_argument("display_index",type=int)
    d.add_argument("--body-node",help="optional explicit stable target body leaf")
    return p.parse_args()

def main():
    a=cli_args()
    b=Path(a.bind)
    if not b.is_absolute() or not b.is_file() or not os.access(b,os.X_OK):
        die("E_GUIDE_INPUT","select the actual absolute executable from your verified tool-info")
    loc=Path(a.locator).absolute(); pf=Path(a.pin).absolute()
    try:
        raw=pf.read_bytes()
        if len(raw)>8192: die("E_GUIDE_INPUT","bounded actual local Pin required")
        pin=json.loads(raw)
        if type(pin) is not dict: die("E_GUIDE_INPUT","actual local Pin object required")
    except (OSError,ValueError) as e:
        die("E_GUIDE_INPUT",str(e))
    env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"}
    # Only dispatch the original read-only query. No shell, no Store/database
    # access, no preview/commit invocation and no user-workspace request file.
    with tempfile.TemporaryDirectory(prefix="bind-graph-query-") as temp:
        req=Path(temp)/"request.json"
        def query(r, final=False):
            if pf.read_bytes()!=raw: die("E_GUIDE_STALE","selected Pin file changed; restart discovery")
            req.write_text(json.dumps({**r,"max_bytes":a.max_bytes},ensure_ascii=False)+"\n",encoding="utf-8")
            try:
                with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
                    cp=subprocess.run([str(b),"project","source-local","query","--locator",str(loc),
                                       "--local-pin",str(pf),"--request-file",str(req)],env=env,stdout=out,stderr=err,timeout=120)
                    if out.tell()>MAX_RESULT or err.tell()>MAX_RESULT: die("E_GUIDE_OUTPUT","original receipt exceeds 1 MiB; query narrower")
                    out.seek(0);o=out.read();err.seek(0);e=err.read()
            except (OSError,subprocess.TimeoutExpired) as x: die("E_GUIDE_EXEC",str(x))
            if cp.returncode:
                sys.stdout.buffer.write(o);sys.stderr.buffer.write(e);raise SystemExit(cp.returncode)
            try: q=json.loads(o)
            except ValueError:die("E_GUIDE_OUTPUT","original successful query did not return JSON")
            if not isinstance(q,dict) or q.get("ok") is not True or q.get("program")!=pin or pf.read_bytes()!=raw:
                die("E_GUIDE_STALE","original query did not confirm the same selected Pin; restart discovery")
            if final:
                sys.stdout.buffer.write(o);sys.stderr.buffer.write(e)
            return q
        x=a.action
        if x=="ops": r={"relation":"standard-development-capabilities"}
        elif x=="defs": r={"relation":"standard-definitions","cursor":a.cursor}
        elif x=="find":
            try: m=json.loads(a.match)
            except ValueError:die("E_GUIDE_INPUT","match must be an exact JSON object")
            if not isinstance(m,dict):die("E_GUIDE_INPUT","match must be an exact JSON object")
            r={"relation":"standard-find-expression","definition_id":a.definition,"match":m,
               "cursor":a.cursor,"limit":a.limit}
        elif x in ("node","operator","expression"):
            r={"relation":{"node":"node","operator":"standard-edit-options","expression":"standard-development-options"}[x],
               "node_id":a.node}
        elif x in ("ports","refs"):r={"relation":"standard-"+x,"definition_id":a.definition}
        elif x=="affected":
            targets=[{"definition_id": v} for v in a.definition_id]+[{"node_id": v} for v in a.node_id]
            if not 1<=len(targets)<=16:die("E_GUIDE_INPUT","one to sixteen exact DefID/NodeID selectors required")
            r={"relation":"standard-affected-definitions","targets":targets}
        elif x=="signature-add":
            d=query({"relation":"standard-definition","definition_id":a.definition})
            if d.get("definition_id")!=a.definition or not isinstance(d.get("definition_sha256"),str):
                die("E_GUIDE_OUTPUT","original definition identity is missing")
            design={"definition_id":a.definition,"expected_definition_sha":d["definition_sha256"],
                    "new_port":a.new_port,"type":a.type,"display_index":a.display_index}
            if a.body_node is not None:
                n=query({"relation":"node","node_id":a.body_node}).get("node",{})
                if n.get("node_id")!=a.body_node or n.get("definition_id")!=a.definition or not isinstance(n.get("node_sha"),str):
                    die("E_GUIDE_INPUT","body node must be the exact selected definition node")
                design.update(body_leaf_id=a.body_node,old_body_leaf_sha=n["node_sha"])
            r={"relation":"standard-signature-draft","design":design}
        else:die("E_GUIDE_INPUT","unknown query shortcut")
        query(r,final=True)

if __name__=="__main__":
    main()
