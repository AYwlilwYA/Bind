"""Command-line transport for Bind VR's single checked runtime and version store.

JSON files are transport snapshots. The checker, engine and VersionStore
remain the only sources of program semantics. No business operation is
implemented by this CLI.
"""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import sys
from hashlib import sha256


def _pairs(items):
    out={}
    for key,val in items:
        if key in out:
            raise ValueError(f"duplicate JSON key {key!r}")
        out[key]=val
    return out


def _invalid_number(token):
    raise ValueError(f"nonfinite JSON number {token}")


def _float(token):
    v=float(token)
    return v if math.isfinite(v) else _invalid_number(token)


def parse_json(source):
    return json.loads(source, object_pairs_hook=_pairs,
                      parse_constant=_invalid_number, parse_float=_float)


def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,
                      separators=(",",":"),allow_nan=False).encode("utf-8")


def fingerprint(value):
    return sha256(canonical(value)).hexdigest()


def _load(path):
    return parse_json(Path(path).read_text(encoding="utf-8"))


def _store(document):
    from .checker import check
    from .versioning import VersionStore
    if isinstance(document,dict) and "defs" in document and "entry" in document:
        return VersionStore(document,validator=check)
    # The version-store export retains original definitions and local overlays.
    # A flattened resolved graph is not a replacement for that evidence.
    return VersionStore.restore(document, validator=check)


def _parser():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--compact",action="store_true")
    sub=p.add_subparsers(dest="op",required=True)
    for name,help_text in (("check","check the resolved graph without executing"),
                           ("map","show checker-derived binding and dependency analysis"),
                           ("run","execute a checked graph in the unified runtime"),
                           ("bind","apply exactly one version-store binding to a new output file")):
        q=sub.add_parser(name,help=help_text)
        q.add_argument("graph",help="raw graph JSON or VersionStore exported snapshot")
        if name=="run":
            q.add_argument("--entry",help="stable definition ID; default graph entry")
            q.add_argument("--args",default="{}",help="named stable-port arguments as JSON object")
            q.add_argument("--budget",type=int,default=None)
            q.add_argument("--cells",default="{}",help="initial shared CellStore values as named JSON object (local simulation only)")
            q.add_argument("--post",default="[]",help="external root events as JSON [{event,value,delay?,priority?}]")
        elif name=="bind":
            q.add_argument("--path",required=True,help='JSON path array, e.g. ["defs","add","body",0,"value"]')
            q.add_argument("--value",required=True,help="exact JSON value; null removes local overlay")
            q.add_argument("--output",required=True,help="new version snapshot path (never overwrite)")
            q.add_argument("--expect-version",type=int,help="expected source version")
            q.add_argument("--expect-hash",help="expected canonical input document hash")
    return p


def execute(args):
    from .checker import check,analyze
    document=_load(args.graph)
    store=_store(document)
    if args.op=="bind":
        if args.expect_hash is not None and args.expect_hash!=fingerprint(document):
            raise ValueError("input document hash changed")
        path,value=parse_json(args.path),parse_json(args.value)
        if not isinstance(path,list) or not path:
            raise ValueError("binding target path must be a nonempty JSON array")
        expected=store.current if args.expect_version is None else args.expect_version
        version=store.bind(path,value,expected_version=expected)
        exported=store.export(version)
        # Validate and serialize before creating a new artifact.
        raw=canonical(exported)+b"\n"
        with Path(args.output).open("xb") as f:
            f.write(raw)
        return {"ok":True,"status":"bound","version":version,"previous_version":expected,
                "output":args.output,"document_hash":fingerprint(exported)}
    with store.pin() as lease:
        graph=lease.graph
        version=lease.version
        graph_hash=fingerprint(graph)
        check(graph)
        source={"version":version,"graph_hash":graph_hash}
        if args.op=="check":
            return {"ok":True,"status":"checked",**source}
        if args.op=="map":
            return {"ok":True,"status":"derived_map",**source,"analysis":analyze(graph)}
    # Engine obtains and retains its own root version pin.
    from .engine import Engine
    vals=parse_json(args.args)
    if not isinstance(vals,dict):
        raise ValueError("run arguments must be a JSON object keyed by stable port ID")
    from .concurrency import CellStore
    initial=parse_json(args.cells);events=parse_json(args.post)
    if type(initial) is not dict or type(events) is not list:
        raise ValueError("--cells requires an object and --post requires an array")
    for event in events:
        if type(event) is not dict or not {"event","value"}<=event.keys()<={"event","value","delay","priority"}:
            raise ValueError("invalid root event envelope")
    cells=CellStore()
    for key,value in initial.items():
        cells.create(key,value)
    kwargs={} if args.budget is None else {"budget":args.budget}
    engine=Engine(store,cells=cells,**kwargs)
    ctx=engine.submit(args.entry,vals)
    for event in events:
        engine.post(ctx,event["event"],event["value"],delay=event.get("delay",0),priority=event.get("priority",5))
    # Engine.until is virtual time, not a context ID. Let the engine
    # drain actual queued dispatches; unresolved waits stay explicitly waiting.
    execution=engine.run()
    outcome=engine.export(engine.result(ctx))
    return {"ok":outcome["status"]=="returned","status":"executed",**source,
            "context":ctx,"outcome":outcome,"execution":execution,
            "metrics":dict(engine.metrics),"cells":{key:engine.export(cells.read(key)) for key in initial},
            "handles_are_inspection_only":True}


def main(argv=None):
    args=_parser().parse_args(argv)
    try:
        result=execute(args)
        print(json.dumps(result,ensure_ascii=False,allow_nan=False,sort_keys=True,
                         indent=None if args.compact else 2,
                         separators=(",",":") if args.compact else None))
        return 0 if result.get("ok") else 1
    except (ValueError,TypeError,KeyError,RuntimeError,OSError,RecursionError) as exc:
        # Do not serialize arbitrary Python runtime implementation objects as
        # fabricated language values. Report a transport/runtime error.
        print(json.dumps({"ok":False,"status":"rejected","code":getattr(exc,"code",type(exc).__name__),
                          "message":str(exc)},ensure_ascii=False),file=sys.stderr)
        return 1


if __name__=="__main__":
    sys.exit(main())
