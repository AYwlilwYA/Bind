#!/usr/bin/env python3
"""One front door for fixed registered public source-local learning toolsets.

This is a dispatcher, not a compiler, installer, authority or new graph API.
An explicit context names the trusted checkout, verified learning directory,
and (optionally) an actual locator and accepted Pin. Never discover a head.
"""
import argparse
import hashlib
import stat
import json
import os
from pathlib import Path
import subprocess
import sys

CATALOG = "v24/bind-public-library-stage-research"
CATALOG_SHA = "95aec5f8f893a936acd7c2822cb8b7d5c6048d8f0b813167aa1e1cba6bffda82"
CURRENT_CATALOG = "v24/bind-public-library-current-stage-research"
CURRENT_CATALOG_SHA = "72636e05dc166154ab20517acc22d186ec977316892ad407d8e7ef4d0e547c24"
CURRENT_LIBRARY_HELPER_SHA = "150f5dd2b6870d6fcae1686e46093ab50cbf5d4c136a8d3baa1bdf2cb16d8caa"
SCHEMA = "bindlang-source-local-context-v1"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
PY = [sys.executable, "-I", "-S", "-B"]
# Fixed toolset release mapping, not a language-standard/profile selector.
# Existing rows are immutable; setup defaults to the explicitly chosen row.
ROOT = Path(__file__).resolve().parents[2]
DEFAULT = "current"
TOOLSETS = {
 "legacy": {
   "file":"learning.json","identity":{"schema":"bind-public-learning-local-v2","public_commit":"61bbfedbc34303156fb592cf34b28336afa37c0c","source_aggregate":"470d487cec811f3ec7ad3a4343a77985c0f94d730f62543bc2dc4e29ab3ec2e7"},
   "script":"learn.py","sha":"5a8a2d984046ffc46f9b521d8a77388243e5da8a92419c981045edeb27df8c7b","commit":"61bbfedbc34303156fb592cf34b28336afa37c0c","aggregate":"470d487cec811f3ec7ad3a4343a77985c0f94d730f62543bc2dc4e29ab3ec2e7"},
 "current": {
   "file":"learning-current.json","identity":{"schema":"bind-public-combined-learning-local-v1","public_anchor_commit":"e74da824a14642047a4e4a0b4311345570f8056b","source_aggregate":"09323715f697dce7248789717c8419b815e7865ce937f5d059abb259f8370345","cli_sha256":"0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd"},
   "script":"v24/bind-current-learning/learn-current.py","sha":"e174be73974f736edb131cbb611145906be5880e3d9d35ec8a6a92d712700468","commit":"e74da824a14642047a4e4a0b4311345570f8056b","aggregate":"09323715f697dce7248789717c8419b815e7865ce937f5d059abb259f8370345"},
 "current-flow": {
   "file":"learning-current.json","identity":{"schema":"bind-public-source-toolset-local-v1","toolset":"current-flow","public_anchor_commit":"243b4ef967f247abf620f1a9934e7e8c0e89570d","source_aggregate":"be34f2f07e225e22a5bac4aca766687506801201baeb949d7c54433092aa2ec3","cli_sha256":"a680df673e565d88096972354b107337245e82ea9e074cb38e16d0b4f7d814d2"},
   "script":"v24/bind-toolsets/learn-flow.py","sha":"3a00a90b1b87a06c192a33d46a88d921b6aaa8a3433e815b704710a34a1c9786","commit":"243b4ef967f247abf620f1a9934e7e8c0e89570d","aggregate":"be34f2f07e225e22a5bac4aca766687506801201baeb949d7c54433092aa2ec3"}
}
RUNNER = "import sys;raw=sys.argv[1];sys.argv=sys.argv[2:];exec(compile(raw,sys.argv[0],'exec'),{'__name__':'__main__','__file__':sys.argv[0],'__package__':None})"


def capture(path, limit):
    if path.resolve() != path:
        raise ValueError("exact non-symlink path required")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    key = lambda q: (q.st_dev, q.st_ino, q.st_size, q.st_mode, q.st_mtime_ns, q.st_ctime_ns, q.st_nlink)
    try:
        a = os.fstat(fd)
        if not stat.S_ISREG(a.st_mode) or a.st_nlink != 1 or not 0 < a.st_size <= limit:
            raise ValueError("bounded regular single-link file required")
        with os.fdopen(fd, "rb", closefd=False) as f:
            raw = f.read(limit + 1)
        if len(raw) != a.st_size or key(a) != key(os.fstat(fd)) or key(a) != key(path.lstat()) or path.resolve() != path:
            raise ValueError("file changed during capture")
        return raw
    finally:
        os.close(fd)


def strict_json(raw):
    def pairs(rows):
        d = {}
        for k, v in rows:
            if k in d:
                raise ValueError("duplicate JSON field")
            d[k] = v
        return d
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON")))


def selected_learner(c):
    repo, root = Path(c["repo"]), Path(c["learning"])
    if not repo.is_absolute() or repo.resolve() != repo or not root.is_absolute() or root.resolve() != root:
        raise ValueError("exact explicitly selected checkout and learning root required")
    found = [n for n in sorted({r["file"] for r in TOOLSETS.values()}) if os.path.lexists(root / n)]
    if len(found) != 1:
        raise ValueError("one known learning descriptor required; ambiguous/missing descriptors refused")
    name = found[0]
    raw = capture(root / name, 65536)
    descriptor = strict_json(raw)
    choices = [k for k,r in TOOLSETS.items() if r["file"] == name
               and isinstance(descriptor,dict)
               and all(descriptor.get(key) == value for key,value in r["identity"].items())]
    if len(choices) != 1:
        raise ValueError("unknown or conflicting registered toolset; no fallback")
    selected = choices[0]; row = TOOLSETS[selected]
    if name == "learning-current.json" and descriptor.get("repo") != str(repo):
        raise ValueError("current learning descriptor belongs to another checkout")
    script, code = resolver(selected)
    return selected, raw, script, code, row["commit"], row["aggregate"]


def resolver(toolset):
    row = TOOLSETS[toolset]
    p = ROOT / row["script"]
    code = capture(p,1024*1024)
    if hashlib.sha256(code).hexdigest() != row["sha"]:
        raise ValueError("exact registered resolver differs; no fallback")
    return p, code


def setup(args):
    p=argparse.ArgumentParser(prog="bindlang setup",allow_abbrev=False)
    p.add_argument("--version",choices=tuple(TOOLSETS),default=DEFAULT,
                   help="fixed source toolset version (not language profile); default=current")
    p.add_argument("--directory",required=True);p.add_argument("--checkout",default=str(ROOT))
    for name in ("base-learning","legacy-learning","cc","cxx","existing-attestation","existing-attestation-sha256"):
        p.add_argument("--"+name)
    a=p.parse_args(args)
    script,code=resolver(a.version)
    argv=["--directory",a.directory,"setup","--checkout",a.checkout]
    if a.version=="current-flow":
        if not a.base_learning or any(getattr(a,k) is not None for k in ("legacy_learning","cc","cxx","existing_attestation","existing_attestation_sha256")):
            return refuse("current-flow requires explicit verified current 521 --base-learning only")
        argv+=["--base-learning",a.base_learning]
    else:
        if a.base_learning or (a.version=="legacy" and a.legacy_learning):
            return refuse("selected toolset does not accept that predecessor")
        for name in ("legacy-learning","cc","cxx","existing-attestation","existing-attestation-sha256"):
            value=getattr(a,name.replace("-","_"))
            if value is not None:argv+=["--"+name,value]
    return subprocess.run(PY+["-c",RUNNER,code.decode(),str(script),*argv],env=ENV).returncode


def refuse(message, code="E_BINDLANG_CONTEXT"):
    print(json.dumps({"ok": False, "code": code, "error": message}, ensure_ascii=False))
    return 2


def absolute(value):
    # Keep symlink validation to original tools; do not silently change identity.
    return str(Path(value).absolute())


def call(argv):
    return subprocess.run(list(map(str, argv)), env=ENV).returncode


def tool_info(c):
    name, raw, path, code, commit, aggregate = selected_learner(c)
    run = subprocess.run(PY + ["-c", RUNNER, code.decode("utf8"), str(path),
                               "--directory", c["learning"], "tool-info"],
                         env=ENV, capture_output=True, timeout=120)
    if run.returncode:
        sys.stdout.buffer.write(run.stdout)
        sys.stderr.buffer.write(run.stderr)
        raise SystemExit(run.returncode)
    # Do not trust a path selected by a changed/ambiguous descriptor.
    if selected_learner(c) != (name, raw, path, code, commit, aggregate):
        raise ValueError("learning descriptor or published resolver changed")
    info = strict_json(run.stdout)
    if (info.get("ok") is not True
            or info.get("public_commit") != commit or info.get("source_aggregate") != aggregate or info.get("official_install") is not False
            or info.get("authority_granted") is not False
            or not all(Path(info[k]).is_absolute()
                       for k in ("bind_executable", "attestation", "library_dir"))):
        raise ValueError("expected verified source-local tool-info; not official installation")
    if name == "current-flow":
        if info.get("toolset") != name or not isinstance(info.get("protected_learning_roots"),list):
            raise ValueError("actual flow learner toolset/protected roots required")
        roots=info["protected_learning_roots"]
        if len(roots)!=2 or any(type(p)is not str or not Path(p).is_absolute() or Path(p).resolve()!=Path(p) for p in roots):
            raise ValueError("actual flow protected roots differ")
    return info, run, name


def parser():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("--context", help="explicit context JSON; never searches cwd or guesses HEAD")
    p.add_argument("--locator", help="override with actual project locator")
    p.add_argument("--pin", help="override with confirmed accepted Pin; never auto-updated")
    s = p.add_subparsers(dest="action", required=True)
    c = s.add_parser("context", help="print a new path-only context; redirect to a new file")
    c.add_argument("--repo", required=True)
    c.add_argument("--learning", required=True)
    s.add_parser("tool-info", help="verify selected original or current combined learning tool")
    s.add_parser("check", help="check selected accepted project")
    g = s.add_parser("graph", help="original graph-guide lookup: ops/defs/find/node/ports/refs/...")
    g.add_argument("--max-bytes", type=int, default=8192, metavar="512..65536")
    g.add_argument("operation", choices=("ops", "defs", "find", "node", "ports", "refs",
                                         "operator", "expression", "signature-add", "affected"))
    g.add_argument("arguments", nargs=argparse.REMAINDER)
    for name in ("query", "preview", "commit"):
        q = s.add_parser(name, help=f"original source-local {name}; exact request file")
        q.add_argument("--request-file", required=True)
        if name == "commit":
            q.add_argument("--preview-token", required=True)
            q.add_argument("--next-pin", required=True)
            q.add_argument("--accept-reviewed-edit", action="store_true", required=True,
                           help="explicit human decision for this candidate; original Gate still applies")
    r = s.add_parser("run", help="run current confirmed Pin")
    m = r.add_mutually_exclusive_group(required=True)
    m.add_argument("--args-text")
    m.add_argument("--args-file")
    q = s.add_parser("plan", help="original draft plan; no approval")
    m = q.add_mutually_exclusive_group(required=True)
    m.add_argument("--text-source")
    m.add_argument("--module-manifest")
    for v in ("rules-text", "directory", "review"):
        q.add_argument("--" + v, required=True)
    for v in ("library-dir", "library-lock", "package", "version", "entry"):
        q.add_argument("--" + v)
    t = s.add_parser("start", help="original reviewed new project start")
    for v in ("review", "review-sha256", "directory"):
        t.add_argument("--" + v, required=True)
    t.add_argument("--accept-reviewed-rules", action="store_true", required=True)
    t.add_argument("--module-review", action="store_true", help="only for an actual reviewed module plan")
    for family, operations in (("flow", ("catalog", "observe", "propose")),
                               ("branch", ("catalog", "observe", "search"))):
        group = s.add_parser(family, allow_abbrev=False, help="original bounded read-only observation; no approval or commit")
        modes = group.add_subparsers(dest="observation", required=True)
        for mode in operations:
            q = modes.add_parser(mode, allow_abbrev=False, help="original current-Pin " + mode)
            q.add_argument("--output", required=True, help="new evidence directory; original CLI verifies")
            if mode != "catalog":
                q.add_argument("--request-file", required=True, help="explicit independent request")
                if family == "flow":
                    q.add_argument("--request-sha256", required=True, help="explicit reviewed request digest")
                q.add_argument("--trace-limit", type=int, help="original bounded trace limit; may yield UNKNOWN")
    b = s.add_parser("libraries", help="original fixed public-candidate helper")
    k = b.add_subparsers(dest="library_action", required=True)
    k.add_parser("find").add_argument("query")
    t = k.add_parser("prepare", help="prepare exact lock and independent review, no acceptance")
    source = t.add_mutually_exclusive_group(required=True)
    source.add_argument("--text-source")
    source.add_argument("--module-manifest")
    for v in ("rules-text", "output"):
        t.add_argument("--" + v, required=True)
    for v in ("package", "version", "entry"):
        t.add_argument("--" + v)
    t.add_argument("--require-coordinate", action="append", default=[])
    return p


def flags(a, names):
    out = []
    for name in names:
        value = getattr(a, name.replace("-", "_"))
        if value is not None:
            out += ["--" + name, value]
    return out


def main():
    args=sys.argv[1:]
    if args[:1]==["setup"]:
        return setup(args[1:])
    if args in (["-h"],["--help"]):
        print("bindlang setup --directory DIR [--version legacy|current|current-flow]\n"
              "current-flow requires an explicit verified current --base-learning; default remains current.\n",flush=True)
    a = parser().parse_args()
    if a.action == "context":
        if a.context or bool(a.locator) != bool(a.pin):
            return refuse("context creation needs explicit repo/learning; locator and pin together or neither")
        c = {"schema": SCHEMA, "repo": absolute(a.repo), "learning": absolute(a.learning)}
        if a.locator:
            c.update(locator=absolute(a.locator), pin=absolute(a.pin))
        tool_info(c)
        print(json.dumps(c, indent=2, ensure_ascii=False))
        return 0
    if not a.context:
        return refuse("explicit --context is required; run context --help first")
    with open(a.context, "rb") as f:
        raw = f.read(16385)
    if len(raw) > 16384:
        return refuse("context exceeds 16 KiB")
    c = strict_json(raw)
    if (type(c) is not dict or c.get("schema") != SCHEMA
            or set(c) not in ({"schema", "repo", "learning"},
                              {"schema", "repo", "learning", "locator", "pin"})
            or any(type(v) is not str or not Path(v).is_absolute()
                   for k, v in c.items() if k != "schema")):
        return refuse("exact path-only context required; no executable/token/approval fields")
    repo = Path(c["repo"])
    info, run, toolset = tool_info(c)
    if a.action == "tool-info":
        sys.stdout.buffer.write(run.stdout)
        sys.stderr.buffer.write(run.stderr)
        return 0
    bind = info["bind_executable"]
    base = [bind, "project", "source-local", a.action]
    if a.action == "libraries":
        if toolset == "legacy":
            # Preserve the original legacy helper invocation and catalog exactly.
            path = repo / CATALOG
            argv = PY + [path / "public-libraries.py", "--repo", repo, "--manifest", path / "catalog.json",
                         "--manifest-sha256", CATALOG_SHA, a.library_action]
            if a.library_action == "prepare" and a.module_manifest:
                return refuse("original legacy library helper accepts only --text-source")
        else:
            path = ROOT / CURRENT_CATALOG
            helper = path / "public-libraries-current.py"
            manifest = path / "catalog-json-validation.json"
            code = capture(helper, 1024*1024)
            if hashlib.sha256(code).hexdigest() != CURRENT_LIBRARY_HELPER_SHA or hashlib.sha256(capture(manifest, 65536)).hexdigest() != CURRENT_CATALOG_SHA:
                return refuse("exact reviewed current library helper/catalog differs; no fallback")
            # The original helper owns its actual CLI identity guard and
            # all real dependency/approval checks (unsupported identities are refused).
            argv = PY + ["-c", RUNNER, code.decode("utf8"), str(helper), "--repo", repo, "--manifest", manifest,
                         "--manifest-sha256", CURRENT_CATALOG_SHA, a.library_action]
        if a.library_action == "find":
            return call(argv + [a.query])
        argv += ["--bind", bind, "--attestation", info["attestation"],
                 "--attestation-sha256", info["attestation_sha256"]]
        argv += flags(a, ("text-source", "module-manifest", "rules-text", "output", "package", "version", "entry"))
        for coordinate in a.require_coordinate:
            argv += ["--require-coordinate", coordinate]
        return call(argv)
    if a.action == "plan":
        return call(base + ["--attestation", info["attestation"],
                            "--attestation-sha256", info["attestation_sha256"],
                            "--library-dir", a.library_dir or info["library_dir"]]
                    + flags(a, ("text-source", "module-manifest", "rules-text", "directory", "review",
                                "library-lock", "package", "version", "entry")))
    if a.action == "start":
        return call(base + flags(a, ("review", "review-sha256", "directory")) + ["--accept-reviewed-rules"] + (["--module-review"] if a.module_review else []))
    loc, pin = a.locator or c.get("locator"), a.pin or c.get("pin")
    if not loc or not pin or (a.locator and not a.pin):
        return refuse("explicit actual locator and accepted Pin required; changing locator requires matching --pin")
    loc, pin = absolute(loc), absolute(pin)
    # A current resolver must not automatically attach projects inside
    # the explicitly preserved V180 learning root. External project identity
    # remains an explicit locator/Pin and original CLI authority check.
    protected=info.get("protected_learning_roots",[info["legacy_learning"]] if "legacy_learning" in info else [])
    if any(Path(p).resolve().is_relative_to(Path(parent)) for p in (loc,pin) for parent in protected):
        return refuse("predecessor learning project: use its original context")
    # Pass identities separately. The original command checks them and refuses stale versions.
    if a.action == "graph":
        if any(x.startswith(("--bind", "--locator", "--pin")) for x in a.arguments):
            return refuse("graph identity flags belong before the operation, not in helper arguments")
        return call(PY + [repo / "v24/bind-graph-guide/graph-guide.py", "--bind", bind,
                          "--locator", loc, "--pin", pin, "--max-bytes", str(a.max_bytes), a.operation] + a.arguments)
    base += ["--locator", loc, "--local-pin", pin]
    if a.action in ("flow", "branch"):
        # Deliberately omit review/next-pin/commit options. Never form an
        # accepting command for a proposal or substitute another toolset.
        base += ["--output", a.output]
        if a.observation != "catalog":
            base += flags(a, ("request-file", "trace-limit"))
            if a.action == "flow":
                base += flags(a, ("request-sha256",))
                if a.observation == "propose":
                    if toolset == "legacy":
                        return refuse("selected original legacy CLI has no order proposal option", code="E_SCOPE")
                    base += ["--propose-order"]
            else:
                base += ["--searches", "1" if a.observation == "search" else "0"]
        return call(base)
    if a.action in ("query", "preview", "commit"):
        base += flags(a, ("request-file",))
    if a.action == "commit":
        base += flags(a, ("preview-token", "next-pin"))
    if a.action == "run":
        base += flags(a, ("args-file", "args-text"))
    return call(base)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        raise SystemExit(refuse(str(exc)))
