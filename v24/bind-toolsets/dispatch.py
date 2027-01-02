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
CURRENT_CATALOG_SHA = "17e801209991ae2dba8a44b841d2a141534cc08403e02c716cfd9f391daf6829"
# Explicit additive catalog choice, not a language/profile or a new default.
CATALOG_CHOICES = {
    "default": ("catalog-pure-values.json", CURRENT_CATALOG_SHA),
    "values-21": ("catalog-extended-values.json", "5e86e5513796fe2eea128ef417deee81453a2e51d5246972b7515f6b21eceedc"),
    "unicode-22": ("catalog-extended-unicode.json", "ba9d0d17df3b0f26a56432b772d031e7de74ad6025ce27e3d73b68da77006780"),
    "text-24": ("catalog-extended-text.json", "ea407a407c871524bd99c31ea32902a4f2879ca9431cb391febf7dfd739d7ff5"),
    "radix-25": ("catalog-extended-radix.json", "2a567a5fb4cb820f409bcee28fde64741d02ca328e5b1d0e042f065e94e575ca"),
    "radix-26": ("catalog-extended-radix26.json", "03dd4905556ac84589ee5a3f09e34a4ca3099175231c2cb690340efadf2b108d"),
    "extended-27": ("catalog-extended-27.json", "eefec2d9dc653af036d4f7f38e78aa08701c26809431a84ca2c6af36f94b0205"),
}
CURRENT_LIBRARY_HELPER_SHA = "fab4e0a08bce73a133608d9254a60c93f39365bcb15234f887a60f6e83aa6501"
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
   "script":"v24/bind-toolsets/learn-flow.py","sha":"3a00a90b1b87a06c192a33d46a88d921b6aaa8a3433e815b704710a34a1c9786","commit":"243b4ef967f247abf620f1a9934e7e8c0e89570d","aggregate":"be34f2f07e225e22a5bac4aca766687506801201baeb949d7c54433092aa2ec3"},
 'current-unified-525': {'file': 'learning-current.json', 'identity': {'schema': 'bind-public-source-toolset-local-v1', 'toolset': 'current-unified-525', 'public_anchor_commit': '37cab438ccb2c16c046a70e8dc7d03cfa7f697c0', 'source_aggregate': 'a1a700ab563a0c1117526ccc43a3c34aed0bfde1eb11f4eba42c9a706db7d36a', 'cli_sha256': '36809a1e9f712ed7765913b433d71201b677cf2124c80be04a81e16ff7f1d92f'}, 'script': 'v24/bind-toolsets/learn-unified-525.py', 'sha': '8009c8b8b2e3ea8af60154791a867570a6782907ac5577766b560c2a5808ba99', 'commit': '37cab438ccb2c16c046a70e8dc7d03cfa7f697c0', 'aggregate': 'a1a700ab563a0c1117526ccc43a3c34aed0bfde1eb11f4eba42c9a706db7d36a'}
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
    if a.version in ("current-flow","current-unified-525"):
        if not a.base_learning or any(getattr(a,k) is not None for k in ("legacy_learning","cc","cxx","existing_attestation","existing_attestation_sha256")):
            return refuse("selected source toolset requires its explicit verified predecessor --base-learning only")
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
    if name in ("current-flow","current-unified-525"):
        if info.get("toolset") != name or not isinstance(info.get("protected_learning_roots"),list):
            raise ValueError("actual flow learner toolset/protected roots required")
        roots=info["protected_learning_roots"]
        if len(roots)!=(3 if name=="current-unified-525" else 2) or any(type(p)is not str or not Path(p).is_absolute() or Path(p).resolve()!=Path(p) for p in roots):
            raise ValueError("actual flow protected roots differ")
        if name=="current-unified-525" and info.get("studio_admitted") is not False:
            raise ValueError("unverified Studio is not admitted")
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
    n = s.add_parser("compile", help="detached attested LLVM object; not accepted-Pin native compilation")
    n.add_argument("--source",required=True)
    n.add_argument("--opt",choices=("O0","O2"),required=True)
    n.add_argument("--target",choices=("x86_64",),default="x86_64")
    n.add_argument("--output",required=True)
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
        if family == "flow":
            q = modes.add_parser("repair-hypothesis", allow_abbrev=False, help="read-only bounded causal repair hypotheses; not previewed or approved")
            for v in ("intent", "intent-sha256", "flow", "flow-sha256", "output"):
                q.add_argument("--" + v, required=True)
        if family == "branch":
            q = modes.add_parser("predict", allow_abbrev=False, help="read-only finite root prediction from the current stable graph target")
            for v in ("definition", "node", "domain", "domain-sha256", "catalog", "checked-ir", "output"):
                q.add_argument("--" + v, required=True)
            q.add_argument("--condition", choices=("true", "false"), required=True)
            q.add_argument("--max-control-paths", type=int, choices=(4, 8), default=4)
            q = modes.add_parser("verify", allow_abbrev=False, help="actually verify one predicted root witness, read-only test-only execution")
            for v in ("prediction", "prediction-sha256", "prediction-report", "catalog", "checked-source", "checked-ir",
                      "intent", "intent-sha256", "case", "output"):
                q.add_argument("--" + v, required=True)
            q.add_argument("--expected-i64", type=int, required=True)
            q.add_argument("--witness", type=int, default=0)
            q.add_argument("--test-only", action="store_true", required=True, help="explicit new test input; not an approved Gate case or commit")
    f = s.add_parser("file", allow_abbrev=False, help="explicit current521 readonly v3 file project; no implicit grant")
    for flag in ("directory", "build-receipt", "build-receipt-sha256"):
        f.add_argument("--"+flag, required=True)
    v = f.add_subparsers(dest="file_action", required=True)
    for action in ("plan", "start"):
        q = v.add_parser(action, allow_abbrev=False)
        for flag in ("text-source", "policy", "review"):
            q.add_argument("--"+flag, required=True)
        if action == "start":
            q.add_argument("--review-sha256", required=True)
            q.add_argument("--accept-reviewed-rules", action="store_true", required=True)
    v.add_parser("head", allow_abbrev=False)
    v.add_parser("recover-pin", allow_abbrev=False).add_argument("--next-pin", required=True)
    for action in ("nodes", "run", "preview", "commit"):
        q = v.add_parser(action, allow_abbrev=False)
        q.add_argument("--pin", dest="file_pin", required=True)
        if action == "nodes":
            q.add_argument("--definition", required=True)
        elif action == "run":
            q.add_argument("--case", required=True)
            q.add_argument("--input", required=True)
            q.add_argument("--grant", choices=("stdlib-readonly",), required=True)
        else:
            q.add_argument("--request", required=True)
            if action == "commit":
                q.add_argument("--next-pin", required=True)
                q.add_argument("--preview-token", required=True)
                q.add_argument("--accept-edit", required=True, action="store_true")
    b = s.add_parser("libraries", help="original fixed public-candidate helper")
    b.add_argument("--catalog", choices=tuple(CATALOG_CHOICES), default="default",
                   help="explicit fixed additive source catalog; original default unchanged")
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
        print("bindlang setup --directory DIR [--version legacy|current|current-flow|current-unified-525]\n"
              "current-flow and current-unified-525 require their explicit verified predecessor --base-learning; default remains current.\n",flush=True)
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
    if a.action == "file":
        # Do not use the mutable dispatcher's identity as a file graph engine pin.
        # This route only selects the exact published v3 wrapper. Its original
        # versioned verifier, file-build receipt, Gate, permissions and CAS remain authoritative.
        if toolset != "current" or repo != ROOT or a.locator or a.pin or c.get("locator") or c.get("pin"):
            return refuse("file v3 requires exact current521 context in this checkout without ordinary locator/Pin", code="E_SCOPE")
        directory, receipt = map(lambda x: Path(x).absolute(), (a.directory, a.build_receipt))
        if directory.resolve() != directory or receipt.resolve() != receipt or not directory.parent.is_dir():
            return refuse("exact explicit non-symlink file project and file-build receipt paths required")
        path = ROOT / "v24/bind-file-readonly-pin-v3/project-file-readonly.py"
        code = capture(path, 1024*1024)
        if hashlib.sha256(code).hexdigest() != "79ff56547b985a15744ba7d505f62a966e6668d50527eb5ee0e18413682c070b":
            return refuse("exact published readonly v3 wrapper required; no fallback")
        argv = PY + ["-c", RUNNER, code.decode("utf8"), str(path),
                     "--repo", repo, "--learning", c["learning"], "--directory", directory,
                     "--build-receipt", receipt, "--build-receipt-sha256", a.build_receipt_sha256, a.file_action]
        if a.file_action in ("plan", "start"):
            argv += flags(a, ("text-source", "policy", "review"))
            if a.file_action == "start":
                argv += flags(a, ("review-sha256",)) + ["--accept-reviewed-rules"]
        elif a.file_action == "recover-pin":
            argv += flags(a, ("next-pin",))
        elif a.file_action != "head":
            argv += ["--pin", a.file_pin]
            if a.file_action == "nodes":
                argv += flags(a, ("definition",))
            elif a.file_action == "run":
                argv += flags(a, ("case", "input", "grant"))
            else:
                argv += flags(a, ("request",))
                if a.file_action == "commit":
                    argv += flags(a, ("preview-token", "next-pin")) + ["--accept-edit"]
        return call(argv)
    bind = info["bind_executable"]
    base = [bind, "project", "source-local", a.action]
    if a.action == "libraries":
        if toolset == "legacy":
            if a.catalog != "default":
                return refuse("selected additive catalog requires a verified current toolset; use original legacy default", code="E_SCOPE")
            # Preserve the original legacy helper invocation and catalog exactly.
            path = repo / CATALOG
            argv = PY + [path / "public-libraries.py", "--repo", repo, "--manifest", path / "catalog.json",
                         "--manifest-sha256", CATALOG_SHA, a.library_action]
            if a.library_action == "prepare" and a.module_manifest:
                return refuse("original legacy library helper accepts only --text-source")
        else:
            path = ROOT / CURRENT_CATALOG
            unified = toolset=="current-unified-525"
            helper = path / ("public-libraries-unified-525.py" if unified else "public-libraries-current.py")
            expected_helper = '15d245a4abb98ed965d0d08f2c45be26c2ff06f7459547dc162e3280edfb95c3' if unified else CURRENT_LIBRARY_HELPER_SHA
            manifest_name, manifest_sha = CATALOG_CHOICES[a.catalog]
            manifest = path / manifest_name
            code = capture(helper, 1024*1024)
            if hashlib.sha256(code).hexdigest() != expected_helper or hashlib.sha256(capture(manifest, 65536)).hexdigest() != manifest_sha:
                return refuse("exact reviewed current library helper/catalog differs; no fallback")
            # The original helper owns its actual CLI identity guard and
            # all real dependency/approval checks (unsupported identities are refused).
            argv = PY + ["-c", RUNNER, code.decode("utf8"), str(helper), "--repo", repo, "--manifest", manifest,
                         "--manifest-sha256", manifest_sha, a.library_action]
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
    if a.action == "compile":
        if toolset!="current-unified-525" or a.locator or a.pin or c.get("locator") or c.get("pin") :
            return refuse("detached compile requires explicit unified525 context without locator/Pin overrides",code="E_SCOPE")
        # No native release/approval assertion; original detached compiler owns admission.
        if a.opt not in ("O0","O2"):
            return refuse("only actually reviewed O0/O2 in this initial source route",code="E_SCOPE")
        return call(base + ["--source", a.source, "--attestation",info["attestation"],"--attestation-sha256",info["attestation_sha256"],"-O",a.opt[1:],"--target",a.target,"-o",a.output])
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
    if a.action == "flow" and a.observation == "repair-hypothesis":
        # This is a hypothesis over independent intent and actual prior flow,
        # not the original reviewed order proposal or an accepting command.
        if toolset != "current" or repo != ROOT:
            return refuse("flow repair-hypothesis requires its exact current521 context in this checkout", code="E_SCOPE")
        dest = Path(a.output).absolute()
        protected_outputs = [repo, c["learning"], *protected, Path(loc).parent,
                             Path(a.flow).absolute(), Path(a.intent).absolute().parent]
        if dest.resolve() != dest or not dest.parent.is_dir() or os.path.lexists(dest) or any(dest.is_relative_to(Path(z).resolve()) for z in protected_outputs):
            return refuse("fresh explicit causal hypothesis output outside input, checkout and learning roots", code="E_SCOPE")
        path = ROOT / "v24/bind-causal-auto-propose-research/propose.py"
        code = capture(path, 1024 * 1024)
        if hashlib.sha256(code).hexdigest() != "d9f210b6c10445d84a7b0feb8333776aa556895be341fab25eae4cbc5c4be86b":
            return refuse("exact published causal hypothesis helper differs; no fallback", code="E_ENGINE")
        argv = PY + ["-c", RUNNER, code.decode("utf8"), str(path), "--bind", bind, "--locator", loc, "--pin", pin]
        argv += flags(a, ("intent", "intent-sha256", "flow", "flow-sha256", "output"))
        return call(argv)
    if a.action == "branch" and a.observation == "predict":
        # Exact current521 helper only; do not silently grant other engine
        # identities or substitute a domain/target. Original live query,
        # checked IR and independent test semantics remain authoritative.
        if toolset != "current" or repo != ROOT:
            return refuse("branch predict requires its exact current521 context in this checkout", code="E_SCOPE")
        dest = Path(a.output).absolute()
        if dest.resolve() != dest or not dest.parent.is_dir() or os.path.lexists(dest) or any(dest.is_relative_to(Path(z)) for z in [repo, c["learning"], *protected]):
            return refuse("fresh explicit branch prediction output outside checkout and learning roots", code="E_SCOPE")
        helpers = {
            "builder": ("v24/bind-root-prediction/predict-graph.py", "b273d5c5caa3d57d35369787d66db8ae9105aa33b93cb8b0ab9d6b73d40279ac"),
            "predict": ("v24/bind-root-prediction/predict.py", "380ef6c0344d36b6442baf47a693e67c3e1b6d43210549f049f1a799f95e79e4"),
            "root-solver": ("v24/bind-root-invert-research/root-invert.py", "300ad5075f7b85ba05320a3e9574b4f96b01f621a330fc5c910e9b7043ca437d"),
            "path-solver": ("v24/bind-root-path-invert-research/path-invert.py", "96e0dcef94a749a0465279cb582899b3cbc7f5009ecca9a094d5c2c63e6f45d2"),
        }
        picked = {}
        for n, (p, expected) in helpers.items():
            path = ROOT / p
            code = capture(path, 1024 * 1024)
            if hashlib.sha256(code).hexdigest() != expected:
                return refuse("exact published branch prediction helper differs; no fallback", code="E_ENGINE")
            picked[n] = (path, code)
        path, code = picked["builder"]
        argv = PY + ["-c", RUNNER, code.decode("utf8"), str(path), "--bind", bind, "--locator", loc, "--local-pin", pin]
        for n in ("predict", "root-solver", "path-solver"):
            argv += ["--" + n, str(picked[n][0])]
        argv += flags(a, ("definition", "node", "condition", "domain", "domain-sha256", "catalog", "checked-ir", "output", "max-control-paths"))
        return call(argv)
    if a.action == "branch" and a.observation == "verify":
        # Exact current521 read-only witness helper. The user supplies the
        # independent case/expected value and explicitly requests test-only.
        # The original helper owns current Pin, checked IR and execution guards.
        if toolset != "current" or repo != ROOT:
            return refuse("branch verify requires its exact current521 context in this checkout", code="E_SCOPE")
        dest = Path(a.output).absolute()
        if dest.resolve() != dest or not dest.parent.is_dir() or os.path.lexists(dest) or any(dest.is_relative_to(Path(z)) for z in [repo, c["learning"], *protected]):
            return refuse("fresh explicit branch verification output outside checkout and learning roots", code="E_SCOPE")
        path = ROOT / "v24/bind-root-prediction/verify-witness.py"
        code = capture(path, 1024 * 1024)
        if hashlib.sha256(code).hexdigest() != "3e85e0ac9535bd6fd9b7fc10cb9b1bb2ecb11d0ba81880a9195145225e5e56c8":
            return refuse("exact published branch witness verifier differs; no fallback", code="E_ENGINE")
        argv = PY + ["-c", RUNNER, code.decode("utf8"), str(path), "--bind", bind, "--locator", loc, "--local-pin", pin]
        argv += flags(a, ("prediction", "prediction-sha256", "prediction-report", "catalog", "checked-source", "checked-ir",
                          "intent", "intent-sha256", "case", "expected-i64", "witness", "output"))
        return call(argv + ["--test-only"])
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
