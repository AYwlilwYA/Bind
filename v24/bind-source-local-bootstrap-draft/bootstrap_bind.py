#!/usr/bin/env python3
"""DRAFT: verified local public Git source projection; not an official installer."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys

MAP_SHA = "ee917a2a2bd55dbab8de9aacc5a7afe132c41936f92e797115b37a14f9cdade0"
COMMIT = "4a58b4393edb5389a80e55bba69d3514a4eb4eb6"
TREE = "7f4caeadd0e4c3b77777fa585e723119ba62e1c6"
ACTIVE = "bind-public-cli-release-v145-next"
INPUTS = "374457c92d398ad8accf878bcebd2e0ad9c4c4e7f6ce3e3e36815e2e20f36ef5"
EXT = frozenset(("LICENSE", "bind-object-model-unify/bundle_store.py",
    "bind-object-model-unify/experiments/connection_gate.py",
    "bind-object-model-unify/experiments/object_view.py",
    "bind-object-model-v30-next/query_object_view.py",
    "bind-flat-authority-next/src/flat_profile.py", "bind-flat-authority-next/src/relations.py",
    "bind-program-authority-bridge/src/authority.py",
    "bind-program-authority-bridge/src/constraint_approval.py"))
META = frozenset(("SOURCE-CORE-INPUTS.json", "vendor/pycparser-LICENSE",
    "vendor/PYCPARSER-MANIFEST.json", "vendor/pycparser/_c_ast.cfg"))
SOURCE = b'def main(message: text) -> text:\n    return message\n'
RULES = b'case("greeting", message="Hello, Bind!", expected="Hello, Bind!")\ncase("empty", message="", expected="")\n'
ARGS = b'args(message="Hello, Bind!")\n'

def need(value, msg):
    if not value:
        raise RuntimeError(msg)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def exact_path(p, directory=False):
    p = p.absolute()
    need(p.resolve(strict=True) == p, "noncanonical or symlink path: " + str(p))
    st = p.lstat()
    need(stat.S_ISDIR(st.st_mode) if directory else
         stat.S_ISREG(st.st_mode) and st.st_nlink == 1, "expected exact regular path: " + str(p))
    return p

def bounded_file(p, limit):
    p = exact_path(p)
    need(p.stat().st_size <= limit, "file exceeds bound")
    with p.open("rb") as f:
        b = f.read(limit+1)
    need(len(b) <= limit, "file exceeds bound")
    return b

def path_name(s):
    need(type(s) is str and re.fullmatch(r"[A-Za-z0-9_.@+/ -]{1,300}", s) is not None,
         "unexpected mapped path")
    p = PurePosixPath(s)
    need(not p.is_absolute() and str(p) == s and all(x not in ("", ".", "..") for x in p.parts),
         "unsafe mapped path")
    return p

def digest(s,n):
    return type(s) is str and re.fullmatch("[0-9a-f]{"+str(n)+"}",s) is not None

def load_map():
    raw = bounded_file(Path(__file__).resolve().parent / "BOOTSTRAP-SOURCES.json", 512*1024)
    need(sha(raw)==MAP_SHA,"bootstrap map differs from reviewed source")
    d = json.loads(raw)
    need(d["schema"]=="bind-public-source-local-bootstrap-map-draft-v1"
         and d["commit"]==COMMIT and d["tree"]==TREE, "map origin mismatch")
    rows=d["rows"]; seen=set(); total=0; builder=[]
    need(type(rows) is list and len(rows)==567,"map row count")
    for r in rows:
        p=path_name(r["target"]); pub=path_name(r["public_path"]); root=r["root"]
        need((root,str(p)) not in seen and root in ("source","builder"),"duplicate/unknown target")
        seen.add((root,str(p)))
        need(digest(r["blob"],40) and digest(r["sha256"],64) and
             type(r["bytes"]) is int and 0<=r["bytes"]<=4*1024*1024 and
             r["git_mode"] in ("100644","100755") and r["mode"] in ("0o644","0o755","0o600"),
             "invalid map identity")
        total+=r["bytes"]
        if root=="source":
            if str(p) not in EXT:
                need(p.parts[0]==ACTIVE and len(p.parts)>=2,"external scope not allowed")
                rel="/".join(p.parts[1:])
                need(rel=="bind" or rel in META or (rel.endswith(".py") and rel not in
                     ("test_cli.py","standard_test_workspace.py")), "non-source target refused")
        else:
            need(str(pub)=="v24/"+str(p),"builder source origin changed")
            builder.append(r)
    need(total==8434608 and len(builder)==97,"map byte/count mismatch")
    return rows,builder

def git_env():
    return {"PATH":"/usr/bin:/bin","LANG":"C","LC_ALL":"C","GIT_CONFIG_NOSYSTEM":"1",
            "GIT_CONFIG_GLOBAL":"/dev/null","GIT_TERMINAL_PROMPT":"0","GIT_OPTIONAL_LOCKS":"0",
            "GIT_NO_LAZY_FETCH":"1","GIT_ALLOW_PROTOCOL":"","GIT_CONFIG_COUNT":"1",
            "GIT_CONFIG_KEY_0":"core.hooksPath","GIT_CONFIG_VALUE_0":"/dev/null"}

def git(repo,*args,limit=4096):
    # Full local clone required. No lazy network access, no mutable checkout reads.
    r=subprocess.run(["/usr/bin/git","--no-replace-objects","-C",str(repo),*args],
                     env=git_env(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                     timeout=30,check=False)
    need(r.returncode==0 and len(r.stdout)<=limit,
         "E_SOURCE_OBJECT_UNAVAILABLE: local Git object read refused; finish a full exact clone before offline use")
    return r.stdout

def blob(repo,row):
    p=row["public_path"]; oid=row["blob"]; mode=row["git_mode"]
    expected=(mode+" blob "+oid+"\t"+p).encode()+b"\0"
    need(git(repo,"ls-tree","-z",COMMIT,"--",p)==expected,"public tree entry mismatch")
    need(git(repo,"cat-file","-s",oid).strip()==str(row["bytes"]).encode(),"Git object size mismatch")
    b=git(repo,"cat-file","blob",oid,limit=row["bytes"])
    need(len(b)==row["bytes"] and sha(b)==row["sha256"] and
         hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==oid,
         "public source bytes mismatch")
    return b

def write_new(p,data,mode=0o600):
    p.parent.mkdir(parents=True,exist_ok=True)
    need(p.parent.resolve(strict=True)==p.parent,"output parent changed")
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
    with os.fdopen(fd,"wb") as f:
        f.write(data);f.flush();os.fsync(f.fileno())
    p.chmod(mode)

def verify_projection(dest,rows):
    for root in ("source","builder"):
        base=dest/root
        expected={r["target"]:r for r in rows if r["root"]==root}
        files=set()
        for p in base.rglob("*"):
            need(not p.is_symlink(),"unexpected source symlink")
            if p.is_dir():continue
            rel=p.relative_to(base).as_posix()
            need(rel in expected,"unexpected projected source file")
            r=expected[rel];b=bounded_file(p,r["bytes"])
            need(len(b)==r["bytes"] and sha(b)==r["sha256"] and
                 stat.S_IMODE(p.stat().st_mode)==int(r["mode"],8),"projected source changed")
            files.add(rel)
        need(files==set(expected),"missing projected source file")

def materialize(repo,dest,rows,builder):
    need(git(repo,"rev-parse",COMMIT+"^{commit}").strip()==COMMIT.encode() and
         git(repo,"rev-parse",COMMIT+"^{tree}").strip()==TREE.encode(),"public commit/tree differs")
    # Validate every raw source once before creating the destination; repeat before writing.
    for r in rows:blob(repo,r)
    dest.mkdir(mode=0o700)
    for r in rows:
        b=blob(repo,r);write_new(dest/r["root"]/r["target"],b,int(r["mode"],8))
    verify_projection(dest,rows)
    q=bounded_file(dest/"source"/ACTIVE/"SOURCE-CORE-INPUTS.json",65536)
    need(sha(q)==INPUTS,"original builder pin mismatch")
    original={(r["path"],r["bytes"],r["sha256"])for r in json.loads(q)["files"]}
    selected={(r["target"],r["bytes"],r["sha256"])for r in builder}
    need(original==selected and len(original)==97,"original 97 input closure differs")

def invoke(dest,argv,label,rows):
    work=dest/"work"; logs=dest/"logs"
    command=[sys.executable,"-E","-s","-B",str(dest/"source"/ACTIVE/"bind"),*map(str,argv)]
    env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8",
         "HOME":str(work),"TMPDIR":str(work/"scratch"),"PYTHONDONTWRITEBYTECODE":"1"}
    # Captured original stdout/stderr separately; a timeout/error preserves files, no retry.
    with (logs/(label+".stdout")).open("xb") as out,(logs/(label+".stderr")).open("xb") as err:
        p=subprocess.run(command,env=env,cwd=work,stdout=out,stderr=err,timeout=1300,check=False)
    verify_projection(dest,rows)
    b=bounded_file(logs/(label+".stdout"),16*1024*1024)
    need(p.returncode==0,"original "+label+" refused; inspect logs; do not retry")
    d=json.loads(b);need(type(d) is dict and d.get("ok") is True,"original receipt not ok")
    return d

def verify_sample_policy(plan):
    """Check the exact independently authored sample before any human approval."""
    entry="App.Local@1::main"
    expected=[("greeting",{"message":"Hello, Bind!"},"Hello, Bind!"),("empty",{"message":""},"")]
    rows=[{"id":i,"entry":entry,"args":a,"expected":e}for i,a,e in expected]
    def canonical(x):
        return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
    need(plan["entry"]==entry and plan["checked"]["entry"]==entry
         and canonical(plan["policy"]["cases"])==canonical(rows)
         and sha(canonical(plan["policy"]))==plan["policy_sha256"],
         "independent reviewed sample rules differ")
    return entry,expected

def verify_first_run(plan,start,run,build_token):
    """Reconcile genuine local original Gate, checked IR identity and typed result.
    This does not execute an independent runtime IR run; it checks the original
    transport verification and receipt identities, not a second execution.
    """
    def same(x,y):
        return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False)==json.dumps(y,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    def value_sha(x):
        return sha(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode())
    greeting="Hello, Bind!"
    entry,expected=verify_sample_policy(plan)
    pin=start["program"];gate=start["gate"];checked=gate["checked"];core=run["core"]
    need(type(pin) is dict and set(pin)=={"store_id","revision","snapshot_sha256","source_sha256","source_schema"}
         and type(pin["store_id"]) is str and bool(pin["store_id"]) and type(pin["revision"]) is int
         and pin["revision"]==1 and pin["source_schema"]=="bind-standard-bundle-v0.1"
         and digest(pin["snapshot_sha256"],64) and digest(pin["source_sha256"],64),
         "invalid original accepted Pin")
    need(all(k in run and same(run[k],pin)for k in ("program","base_program","selected_program","head_program"))
         and run.get("program_scope")=="selected_current_at_verified_observation"
         and run.get("host_granted") is False and run.get("args_input_format")=="bind-readable-args-v1"
         and run.get("args_text_raw_sha256")==sha(ARGS)
         and run.get("args_canonical_json_sha256")==run.get("args_sha256")==value_sha(expected[0][1]),
         "actual current run Pin or reviewed argument identity differs")
    need(gate.get("status")=="tested" and gate.get("mode")=="actual_direct_static_port_project_vm"
         and gate.get("not_all_inputs_proved") is True
         and gate.get("program_sha")==pin["source_sha256"]==plan["source_sha256"]
         and gate.get("spec_sha")==plan["policy_sha256"]
         and gate.get("transport_source_sha256")==checked["source_sha256"]
         and gate["pins"]["local_source_attestation"]==start["local_build_attestation_sha256"]==build_token
         and gate["pins"]["core_sha256"]==plan["local_core_sha256"]
         and start.get("host_granted") is False and start.get("native_admitted") is False,
         "actual original accepted Gate/source/policy/engine identity differs")
    fields=("entry","source_sha256","source_kind","source_schema","revision","resolved_graph_sha256",
            "checked_ir_sha256","effect_mask","requires_atomic","may_pause","independent_transport_verified")
    run_fields=fields+("checked_ir_raw_sha256","ports","returns","returns_canonical_scalar_type","exits","type_params")
    need(all(k in checked and k in plan["checked"] and same(checked[k],plan["checked"][k])for k in fields)
         and checked.get("ok") is True and checked.get("status")=="checked" and checked["entry"]==entry
         and type(checked["revision"]) is int and checked["revision"]==pin["revision"]
         and digest(checked["resolved_graph_sha256"],64) and digest(checked["checked_ir_sha256"],64)
         and "checked_ir_raw_sha256" in checked and checked["checked_ir_raw_sha256"] is None
         and checked["independent_transport_verified"] is True
         and type(checked["effect_mask"]) is int and checked["effect_mask"]==0
         and checked["requires_atomic"] is False and checked["may_pause"] is False
         and same(checked["ports"],[{"id":"message","type":"text"}])
         and checked["returns"]=="text" and checked["returns_canonical_scalar_type"] is None
         and checked["exits"]==["value"] and checked["type_params"]==[],
         "actual original checked ABI/source/IR/purity differs")
    def returned(c,value):
        host=c["host_admission"]
        need(all(k in c and same(c[k],checked[k])for k in run_fields)
             and c.get("ok") is True and c.get("status")=="returned" and c.get("reason")=="value"
             and c.get("mode")==c.get("requested_mode")=="interpreted"
             and type(c.get("value")) is str and c["value"]==value
             and type(c.get("steps")) is int and c["steps"]>0 and type(c.get("peak_frames")) is int and c["peak_frames"]>0
             and same(host,{"default_deny":True,"profiles":[],"external_effects_transactional":False,
                            "input_endpoint_configured":False,"output_endpoint_configured":False,
                            "scope":"all_checked_imports_exact_registry_signature"}),
             "original typed text return/checked identity/pure no-host admission differs")
    cases=gate["cases"]
    need(type(cases) is list and len(cases)==len(expected),"original full Gate sample case count differs")
    for c,(i,a,e) in zip(cases,expected):
        need(c["id"]==i and c["entry"]==entry and c["args_sha256"]==value_sha(a)
             and c["expected_sha256"]==c["actual_sha256"]==value_sha(e),
             "original ordered independent Gate case receipt differs")
        returned(c["actual"],e)
    returned(core,greeting)

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--checkout",type=Path,required=True,help="existing complete trusted public Git clone")
    a.add_argument("--directory",type=Path,required=True,help="new absent directory outside clone")
    a.add_argument("--cc",type=Path);a.add_argument("--cxx",type=Path)
    a.add_argument("--materialize-only",action="store_true",help="verify/copy source only; no build or project")
    x=a.parse_args();repo=exact_path(x.checkout,True);dest=x.directory.absolute()
    # A Download ZIP or exported worktree has no original Git object database.
    # Require a normal full clone, not a gitfile, bare repo or linked worktree.
    need((repo/".git").is_dir() and not (repo/".git").is_symlink() and
         (repo/".git").resolve(strict=True)==repo/".git",
         "E_SOURCE_NOT_CLONE: GitHub Download ZIP is not a complete local Git clone")
    need((repo/".git"/"objects").is_dir() and
         (repo/".git"/"objects").resolve(strict=True)==repo/".git"/"objects",
         "E_SOURCE_NOT_CLONE: missing original local Git object database")
    need(dest.parent.resolve(strict=True)==dest.parent and not os.path.lexists(dest) and
         not dest.is_relative_to(repo),"new directory outside checkout required")
    rows,builder=load_map()
    if not x.materialize_only:
        need(x.cc is not None and x.cxx is not None,"explicit genuine --cc and --cxx required")
        cc=exact_path(x.cc.resolve(strict=True));cxx=exact_path(x.cxx.resolve(strict=True))
        need(sys.platform=="linux" and os.uname().machine=="x86_64","Linux x86-64 only")
        need(sys.stdin.isatty(),"interactive rule acceptance required; no unattended project start")
        need(shutil.disk_usage(dest.parent).free>=2*1024**3,"need conservative 2 GiB free")
    materialize(repo,dest,rows,builder)
    print("Verified public source projection; not an official installed toolpack.",flush=True)
    if x.materialize_only:return
    work=dest/"work";work.mkdir(mode=0o700);(dest/"logs").mkdir(mode=0o700)
    (work/"scratch").mkdir(mode=0o700);(work/"libraries").mkdir(mode=0o700)
    for name,b in (("main.bind",SOURCE),("rules.bind",RULES),("args.bind",ARGS)):
        write_new(work/name,b)
    g=invoke(dest,["project","guide","--topic","start"],"guide",rows)
    need(g.get("source_preview") is True and g.get("installation_verified") is False,
         "source guide not explicit preview")
    print("Source guide verified as source preview only. Building your local core.",flush=True)
    r=invoke(dest,["project","source-local","build","--source-root",dest/"builder",
                    "--cc",cc,"--cxx",cxx,"--directory",work/"local-core"],"build",rows)
    att=work/"local-core"/"attestation.json";token=r.get("attestation_sha256")
    need(digest(token,64) and sha(bounded_file(att,65536))==token and
         r["attestation"].get("official_equivalence_claimed") is False and
         r["attestation"].get("authority_granted") is False,"original build attestation differs")
    rev=work/"review.json";project=work/"project"
    r=invoke(dest,["project","source-local","plan","--text-source",work/"main.bind",
                   "--rules-text",work/"rules.bind","--library-dir",work/"libraries",
                   "--attestation",att,"--attestation-sha256",token,"--review",rev,
                   "--directory",project],"plan",rows)
    review_token=r.get("review_sha256")
    need(digest(review_token,64) and r.get("review_file")==str(rev) and
         r.get("destination")==str(project) and sha(bounded_file(rev,1024*1024))==review_token and
         r.get("approval_granted") is False and r.get("business_accepted") is False and
         r.get("workspace_created") is False and not os.path.lexists(project),
         "original reviewed draft not exact")
    verify_sample_policy(r)
    print("\nIndependent sample rules:\n"+RULES.decode()+"\nOriginal review:\n"+
          r["independent_rules_readable"],flush=True)
    planned=r
    if input("Accept these exact sample rules for this NEW practice project? Type ACCEPT: ")!="ACCEPT":
        print("Stopped, no accepted project. Draft retained.");return
    need(sha(bounded_file(rev,1024*1024))==review_token,"review changed before start")
    r=invoke(dest,["project","source-local","start","--review",rev,
                   "--accept-reviewed-rules","--review-sha256",review_token,
                   "--directory",project],"start",rows)
    locator=project/"locator.json";pin=project/"pin.json"
    need(r.get("status")=="local_source_project_initialized" and r.get("locator")==str(locator) and
         r.get("pin")==str(pin) and r.get("official_equivalence_claimed") is False and
         r.get("head_program")==r.get("program")==json.loads(bounded_file(pin,65536)) and
         type(r["program"].get("revision")) is int and r["program"]["revision"]==1,
         "actual local accepted receipt not exact; preserve project; do not retry")
    exact_path(locator)
    v=invoke(dest,["project","source-local","run","--locator",locator,"--local-pin",pin,
                   "--args-text",work/"args.bind"],"run",rows)
    verify_first_run(planned,r,v,token)
    print(v["core"]["value"])
    print("Verified original local text return, both original Gate cases and current Pin/checked IR identity.")
    print("Independent transport verified; no separate IR runtime execution performed by this bootstrap.")
    print("Local practice project retained; not an official installation.")

if __name__=="__main__":
    try:main()
    except (Exception,KeyboardInterrupt) as e:
        print("STOP: "+str(e)+"\nAny created directory/logs are retained; do not retry over them.",file=sys.stderr)
        sys.exit(1)
