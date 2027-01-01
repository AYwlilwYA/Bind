#!/usr/bin/env python3
"""Build the current public V165 CLI source on the original locally attested core.
Only reviewed immutable public Git blobs, no installed manifest, old Store/Pin,
official core reconstruction claim or private binary. Source-local route only.
"""
import argparse,hashlib,json,os,re,shutil,stat,sys
from pathlib import Path
HIST="4a58b4393edb5389a80e55bba69d3514a4eb4eb6"
HIST_TREE="7f4caeadd0e4c3b77777fa585e723119ba62e1c6"
BOOT_SHA="90377c487126c86c3defff1525c6d4efc125b27f44d81d2b2d59584f9ddfe000"
BOOT_MAP="6f6d0693249c8e24951baf4c5a862905098c9504d1ff884354820b09b54a96ec"
V158="e44d9192e18968be536bfac2a84d22ccc3fbb9e1"
T158="8745858c822460ba0168d28f4903d94a0062b6a9"
M158="beadd6afc0d498e9a22af3eedb4462b0fa4f82c165ad3b41960c11d74a55ebfa"
V164="4bd2bdab298323a48dd478a5128242ebb46bbad7"
T164="76c8927fe52c9def49b084497679d68f84a7a26d"
M164="c7117405454dbbe7a8e322a67f9202857505329d23f4ac6def0af494386c6483"
CLI164="015baeb3311dba27b8378a2fffd2b5312577e186482282f2da9795167aae158b"
OLD="bind-public-cli-release-v145-next"
V165="8514e4fbfc12fdf97076f83c45dd6bf4ffa392bf"
T165="ecfc7202e49836327eba31eec78bac9d07c51581"
M165="45501c0179ed2897a93f6f0174cb2664620ef5b5d6d327f84a29619f9b32fc24"
CLI165="5a2e00b26d78827c1d72d4444897d6e521ded97e9e1741a22ee798df5952869f"
ACTIVE="bind-public-cli-release-v165-next"
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def bounded(p,cap):
    p=p.absolute();st=p.lstat()
    need(p.resolve(strict=True)==p and stat.S_ISREG(st.st_mode)and st.st_nlink==1 and 0<st.st_size<=cap,"exact bounded public file: "+str(p))
    b=p.read_bytes();z=p.lstat()
    need(len(b)==st.st_size and (st.st_dev,st.st_ino,st.st_mode,st.st_size,st.st_mtime_ns,st.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_mode,z.st_size,z.st_mtime_ns,z.st_ctime_ns),"input changed: "+str(p))
    return b
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkout",required=True,type=Path);p.add_argument("--directory",required=True,type=Path)
    p.add_argument("--cc",type=Path);p.add_argument("--cxx",type=Path)
    p.add_argument("--base-map",type=Path,default=Path(__file__).resolve().parent/"overlay-v164.json",help="exact prior V164 public source overlay map")
    p.add_argument("--map",type=Path,default=Path(__file__).resolve().parent/"overlay-map.json",help="exact published V165 source overlay map")
    p.add_argument("--materialize-only",action="store_true")
    a=p.parse_args();repo=a.checkout.absolute();dest=a.directory.absolute()
    need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and not sys.flags.optimize,"run python3 -I -S -B")
    need(repo.is_dir()and repo.resolve()==repo and (repo/".git").is_dir() and (repo/".git").resolve()==repo/".git" and (repo/".git/objects").is_dir()and (repo/".git/objects").resolve()==repo/".git/objects","full ordinary local Git clone required; no ZIP/lazy fetch")
    need(dest.parent.resolve(strict=True)==dest.parent and not os.path.lexists(dest)and not dest.is_relative_to(repo)and not repo.is_relative_to(dest),"fresh destination outside clone")
    # Reuse the original explicitly reviewed historical bootstrap helpers.
    bp=repo/"v24/bind-source-local-bootstrap-draft/bootstrap_bind.py"
    b=bounded(bp,65536);need(sha(b)==BOOT_SHA,"frozen public historical bootstrap differs")
    g={"__file__":str(bp),"__name__":"verified_bootstrap_reference"}
    exec(compile(b,str(bp),"exec"),g)
    need(g["MAP_SHA"]==BOOT_MAP and g["COMMIT"]==HIST and g["TREE"]==HIST_TREE and g["ACTIVE"]==OLD,"exact historical bootstrap origin")
    old_rows,builder=g["load_map"]();need(len(old_rows)==570 and len(builder)==97,"original 570 rows/97 exact compiler inputs")
    v158raw=bounded(repo/"v24/bind-v158-public-source-learning/overlay-map.json",128*1024)
    need(sha(v158raw)==M158,"frozen V158 public overlay map")
    v158=json.loads(v158raw)
    need(v158["schema"]=="bind-public-source-learning-overlay-v158-v1" and v158["public_commit"]==V158 and v158["public_tree"]==T158 and v158["historical_commit"]==HIST and v158["historical_tree"]==HIST_TREE and len(v158["rows"])==58 and v158["final_active_count"]==490 and v158["final_active_bytes"]==7545033,"exact V158 public source projection")
    current_raw=bounded(a.base_map,128*1024)
    need(sha(current_raw)==M164,"exact reviewed current public V164 map")
    m=json.loads(current_raw)
    need(m["schema"]=="bind-public-current-source-local-overlay-v164-v1" and m["historical_commit"]==HIST and m["historical_tree"]==HIST_TREE and m["historical_bootstrap_sha256"]==BOOT_SHA and m["historical_bootstrap_map_sha256"]==BOOT_MAP and m["v158_commit"]==V158 and m["v158_tree"]==T158 and m["v158_map_sha256"]==M158 and m["v164_commit"]==V164 and m["v164_tree"]==T164 and len(m["rows"])==70 and m["active_count"]==498 and m["active_bytes"]==7693638 and m["source_count"]==508 and m["builder_count"]==97 and m["active_cli_sha256"]==CLI164,"exact V164 public projection scope")
    v165raw=bounded(a.map,128*1024);need(sha(v165raw)==M165,"exact reviewed V165 overlay map")
    m165=json.loads(v165raw)
    need(m165["schema"]=="bind-public-current-source-local-overlay-v165-v1" and m165["v164_commit"]==V164 and m165["v164_tree"]==T164 and m165["v164_map_sha256"]==M164 and m165["v165_commit"]==V165 and m165["v165_tree"]==T165 and len(m165["v165_rows"])==54 and m165["active_count"]==500 and m165["active_bytes"]==7717890 and m165["source_count"]==510 and m165["builder_count"]==97 and m165["active_cli_sha256"]==CLI165,"exact V165 public projection scope")
    git=g["git"];path_name=g["path_name"];digest=g["digest"];write=g["write_new"];read=g["bounded_file"]
    for c,t in ((HIST,HIST_TREE),(V158,T158),(V164,T164),(V165,T165)):
        need(git(repo,"rev-parse",c+"^{commit}").strip()==c.encode()and git(repo,"rev-parse",c+"^{tree}").strip()==t.encode(),"exact public Git commit/tree missing; complete/update full clone normally and retry in NEW dir")
    def public_blob(r,commit,path_key):
        path=str(path_name(r[path_key]));mode=r["git_mode"];oid=r["blob"];n=r["bytes"]
        need(mode in ("100644","100755") and digest(oid,40) and digest(r["sha256"],64)and type(n)is int and 0<n<=4*1024*1024,"bounded public file identity")
        need(git(repo,"ls-tree","-z",commit,"--",path)==(mode+" blob "+oid+"\t"+path).encode()+b"\0","exact public Git tree path/blob differs: "+path)
        need(git(repo,"cat-file","-s",oid).strip()==str(n).encode(),"exact Git object size differs")
        b=git(repo,"cat-file","blob",oid,limit=n)
        need(len(b)==n and sha(b)==r["sha256"]and hashlib.sha1(b"blob "+str(n).encode()+b"\0"+b).hexdigest()==oid,"exact public Git source bytes differ")
        return b
    # Every historical and V158 replacement remains verified even when V164
    # replaces it. Only public Git trees and immutable objects are read.
    for r in old_rows:g["blob"](repo,r)
    def rename(k):return ACTIVE+k[len(OLD):]if k.startswith(OLD+"/")else k
    chosen={}
    for r in old_rows:
        target=rename(r["target"])if r["root"]=="source"else r["target"]
        k=(r["root"],target);need(k not in chosen,"duplicate historical target")
        chosen[k]=({**r,"target":target},lambda r=r:g["blob"](repo,r))
    def apply_overlay(rows,commit,path_key,latest=False):
        targets=set()
        for r in rows:
            target=str(path_name(r["target"]));pub=str(path_name(r[path_key]))
            # Keep exact flat CLI Python source surface plus existing historical
            # vendor files, external module source files and input map.
            need((target=="bind"or target.endswith(".py")) and "/"not in target and target not in targets,"only exact public active Python overlay targets")
            targets.add(target)
            need(r["mode"]in("0o644","0o755")and (target=="bind")==(r["mode"]=="0o755")and r["git_mode"]==("100755"if target=="bind"else"100644"),"exact source executable mode")
            if latest:
                n=r["published_version"];need(type(n)is int and 159<=n<=165 and pub.startswith("v24/bind-v"+str(n)+"-") and pub.endswith("/current-v"+str(n)+"-source-overlay/"+target),"exact published versioned source path")
            key=("source",ACTIVE+"/"+target);seen=chosen.get(key)
            need((None if seen is None else seen[0]["sha256"])==r["old_sha256"],"actual public predecessor source differs: "+target)
            public_blob(r,commit,path_key)
            chosen[key]=({"root":"source","target":key[1],"sha256":r["sha256"],"bytes":r["bytes"],"mode":r["mode"]},lambda r=r,commit=commit,path_key=path_key:public_blob(r,commit,path_key))
    apply_overlay(v158["rows"],V158,"public_worktree_path")
    pre=[r for r,_ in chosen.values()if r["root"]=="source"and r["target"].startswith(ACTIVE+"/")]
    need(len(pre)==490 and sum(r["bytes"]for r in pre)==7545033,"exact V158 intermediate inventory")
    apply_overlay(m["rows"],V164,"public_path",latest=True)
    table=[r for r,_ in chosen.values()]
    ar=[r for r in table if r["root"]=="source"and r["target"].startswith(ACTIVE+"/")]
    need(len(table)==605 and len(ar)==498 and sum(r["bytes"]for r in ar)==7693638 and sum(r["root"]=="source"for r in table)==508 and sum(r["root"]=="builder"for r in table)==97,"exact final public source-only inventory")
    need(chosen[("source",ACTIVE+"/bind")][0]["sha256"]==CLI164,"exact public predecessor CLI")
    # Recheck exact public V165 published source map before using its rows.
    mp=m165["v165_source_map_path"]
    need(mp=="v24/bind-v165-locked-order-and-read/SOURCE-MAP.json","exact V165 source map path")
    sb=git(repo,"show",V165+":"+mp,limit=65536)
    need(sha(sb)==m165["v165_source_map_sha256"] and hashlib.sha1(b"blob "+str(len(sb)).encode()+b"\0"+sb).hexdigest()==m165["v165_source_map_blob"],"exact public V165 source map bytes")
    sm=json.loads(sb)
    need(sm["schema"]=="bind-v165-reviewed-source-overlay-v1" and sm["previous_release"]=="V164" and sm["current_release"]=="V165" and len(sm["files"])==54,"exact public V165 published source map")
    need([{k:r[k] for k in ("bytes","mode","old_sha256","sha256")}|{"source":r["target"]} for r in m165["v165_rows"]]==sm["files"],"exact published V165 source map row agreement")
    apply_overlay(m165["v165_rows"],V165,"public_path",latest=True)
    table=[r for r,_ in chosen.values()];ar=[r for r in table if r["root"]=="source"and r["target"].startswith(ACTIVE+"/")]
    need(len(table)==607 and len(ar)==500 and sum(r["bytes"]for r in ar)==7717890 and sum(r["root"]=="source"for r in table)==510 and sum(r["root"]=="builder"for r in table)==97,"exact final V165 source-only inventory")
    need(chosen[("source",ACTIVE+"/bind")][0]["sha256"]==CLI165,"exact public current V165 CLI")
    libs=m["libraries"];need(len(libs)==2 and libs[0]==v158["library"],"two exact public learning libraries")
    b0=public_blob(libs[0],V158,"public_worktree_path");b0_current=public_blob(libs[0],V165,"public_worktree_path")
    need(b0==b0_current and libs[0]["target"]=="Bind.Data.MapPatch@1.json"and libs[0]["sha256"]=="0b677499f68f45bd5860cacd927eaea0786d23917b674327895db2b337da5ab9","same public MapPatch object")
    need(libs[1]["target"]=="Bind.Data.Index@1.json"and libs[1]["sha256"]=="298133fa76d3f65a1f49274ba3070fc72e15643ca2154e68b2708d3625b5a2ab"and libs[1]["public_worktree_path"]=="v24/bind-v161-index-studio-c-roundtrip/current-v161-source-overlay/bind-v161-data-index-catalog/library/Bind.Data.Index@1.json","exact public Data.Index identity")
    b1=public_blob(libs[1],V165,"public_worktree_path")
    if not a.materialize_only:
        need(a.cc is not None and a.cxx is not None and sys.platform=="linux" and os.uname().machine=="x86_64" and sys.stdin.isatty()and shutil.disk_usage(dest.parent).free>=2*1024**3,"Linux x86-64 explicit compilers, interactive acceptance and 2 GiB free required")
        cc=g["exact_path"](a.cc.resolve(strict=True));cxx=g["exact_path"](a.cxx.resolve(strict=True))
    dest.mkdir(mode=0o700)
    for r,get in chosen.values():write(dest/r["root"]/r["target"],get(),int(r["mode"],8))
    g["verify_projection"](dest,table)
    q=read(dest/"source"/ACTIVE/"SOURCE-CORE-INPUTS.json",65536)
    need(sha(q)==g["INPUTS"],"original compiler input declaration unchanged")
    exact={(r["path"],r["bytes"],r["sha256"])for r in json.loads(q)["files"]}
    actual={(r["target"],r["bytes"],r["sha256"])for r in table if r["root"]=="builder"}
    need(exact==actual and len(exact)==97,"original 97 compiler inputs exactly covered")
    need(not os.path.lexists(dest/"source"/ACTIVE/"PACK-MANIFEST.json")and not os.path.lexists(dest/"source"/"SCOPED-MANIFEST.json"),"source-only projection must not masquerade as official installation")
    w=dest/"work";w.mkdir(mode=0o700);(dest/"logs").mkdir(mode=0o700);(w/"scratch").mkdir(mode=0o700);(w/"libraries").mkdir(mode=0o700)
    for r,data in zip(libs,(b0,b1)):write(w/"libraries"/r["target"],data,0o644)
    write(dest/"source-learning-projection.json",(json.dumps({"schema":"bind-public-current-source-local-projection-v165-v1","current_public_commit":V165,"current_public_tree":T165,"historic_commit":HIST,"v158_commit":V158,"v164_map_sha256":M164,"v165_map_sha256":M165,"cli_sha256":CLI165,"source_files":510,"builder_inputs":97,"public_libraries":{r["target"]:r["sha256"]for r in libs},"installation_verified":False,"authority_granted":False,"scope":"current public CLI source and original local compiler inputs; source-local only, not official binary or installed features"},sort_keys=True)+"\n").encode())
    print("Exact V165 public CLI source projection: 510 source files, 97 compiler inputs, two published libraries; NOT official installation.",flush=True)
    if a.materialize_only:return
    g["ACTIVE"]=ACTIVE;invoke=g["invoke"]
    for name,key in (("main.bind","SOURCE"),("rules.bind","RULES"),("args.bind","ARGS")):write(w/name,g[key])
    r=invoke(dest,["project","source-local","build","--source-root",dest/"builder","--cc",cc,"--cxx",cxx,"--directory",w/"local-core"],"build",table)
    at=w/"local-core/attestation.json";tok=r["attestation_sha256"]
    need(digest(tok,64)and sha(read(at,65536))==tok and r["attestation"]["official_equivalence_claimed"]is False and r["attestation"]["authority_granted"]is False and r["attestation"]["native_target_admitted"]is False,"original locally attested build; no official claim")
    rv=w/"review.json";project=w/"project"
    p=invoke(dest,["project","source-local","plan","--text-source",w/"main.bind","--rules-text",w/"rules.bind","--library-dir",w/"libraries","--attestation",at,"--attestation-sha256",tok,"--review",rv,"--directory",project],"plan",table)
    rt=p["review_sha256"]
    need(digest(rt,64)and sha(read(rv,1024*1024))==rt and p["review_file"]==str(rv)and p["destination"]==str(project)and p["approval_granted"]is False and p["business_accepted"]is False and p["workspace_created"]is False and p["official_equivalence_claimed"]is False and not os.path.lexists(project),"exact original unaccepted local review")
    g["verify_sample_policy"](p)
    print(g["RULES"].decode()+"\n"+p["independent_rules_readable"],flush=True)
    if input("Accept these exact two independent rules for a NEW learning project? Type ACCEPT: ")!="ACCEPT":
        print("Stopped: no accepted project, unaccepted review retained.");return
    need(sha(read(rv,1024*1024))==rt,"actual reviewed rule receipt changed")
    st=invoke(dest,["project","source-local","start","--review",rv,"--accept-reviewed-rules","--review-sha256",rt,"--directory",project],"start",table)
    locator=project/"locator.json";pin=project/"pin.json"
    need(st["status"]=="local_source_project_initialized"and st["locator"]==str(locator)and st["pin"]==str(pin)and st["official_equivalence_claimed"]is False and st["head_program"]==st["program"]==json.loads(read(pin,65536))and st["program"]["revision"]==1,"actual original source-local Gate accepted r1")
    v=invoke(dest,["project","source-local","run","--locator",locator,"--local-pin",pin,"--args-text",w/"args.bind"],"run",table)
    g["verify_first_run"](p,st,v,tok)
    print(v["core"]["value"])
    print("Current public V165 CLI source, genuine local build + original Gate2 + current Pin run. Source-local learning ONLY; not installed V165 or all V165 features.")
if __name__=="__main__":
    try:main()
    except (Exception,KeyboardInterrupt)as e:
        print("STOP: "+str(e)+"\nAny created output/logs retained; never retry over them.",file=sys.stderr);sys.exit(1)
