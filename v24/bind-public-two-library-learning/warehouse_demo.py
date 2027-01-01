#!/usr/bin/env python3
"""Public V158-based source learning + two exact published libraries.
Only normal public Git objects and the genuine local GCC attested build;
not official V163, not an installer. Synthetic educational project only.
Default interactive review and edit; --synthetic-test permits automated
acceptance solely for these fixed independent sample rules.
"""
import argparse,copy,hashlib,json,os,shlex,stat,subprocess,sys,traceback
from pathlib import Path
V158="e44d9192e18968be536bfac2a84d22ccc3fbb9e1"
T158="8745858c822460ba0168d28f4903d94a0062b6a9"
V161="cfa17a5cb7e34877c093569fb463419b6ca29dc9"
T161="ff5f3a368c1aebce79ab67aeb1eaa8c56ff348db"
MAP_SHA="0b677499f68f45bd5860cacd927eaea0786d23917b674327895db2b337da5ab9"
INDEX_SHA="298133fa76d3f65a1f49274ba3070fc72e15643ca2154e68b2708d3625b5a2ab"
CLI_SHA="ef7df469d4a1f0d8a971436be6314c09e3f9abc74b414296cd210adabc90ccc3"
PROJ_MAP_SHA="beadd6afc0d498e9a22af3eedb4462b0fa4f82c165ad3b41960c11d74a55ebfa"
MAP=(V158,T158,"v24/bind-map-patch-library-research/library/Bind.Data.MapPatch@1.json","b2a7cf47acc0faac9401557adcd2dfa769af4c01",8233,MAP_SHA)
INDEX=(V161,T161,"v24/bind-v161-index-studio-c-roundtrip/current-v161-source-overlay/bind-v161-data-index-catalog/library/Bind.Data.Index@1.json","cf99c9d1404db3e70aad0d24196bd8d7444d7adb",4093,INDEX_SHA)
PKG="App.PublicWarehouse";ENTRY=PKG+"@1::main"
MAPDEF="Bind.Data.MapPatch@1::apply";INDEXDEF="Bind.Data.Index@1::build"
def need(x,msg):
    if not x:raise RuntimeError(msg)
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
def H(b):return hashlib.sha256(b).hexdigest()
def digest(p):return H(p.read_bytes())
def sha(v):return H(canon(v))
def write(p,b):
    with p.open("xb") as f:f.write(b)
def save(p,v):write(p,canon(v)+b"\n")
def text(p,v):write(p,v.encode())
def load(p):return json.loads(p.read_bytes())
def exact(p,directory=False):
    p=p.absolute();s=p.lstat()
    need(p.resolve(strict=True)==p and (stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode)), "exact regular public path required: "+str(p))
    return p
def git(repo,*argv,limit=4096):
    env={"PATH":"/usr/bin:/bin","LANG":"C","LC_ALL":"C","GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":"/dev/null","GIT_TERMINAL_PROMPT":"0","GIT_OPTIONAL_LOCKS":"0","GIT_NO_LAZY_FETCH":"1","GIT_ALLOW_PROTOCOL":"","GIT_CONFIG_COUNT":"1","GIT_CONFIG_KEY_0":"core.hooksPath","GIT_CONFIG_VALUE_0":"/dev/null"}
    z=subprocess.run(["/usr/bin/git","--no-replace-objects","-C",str(repo),*argv],env=env,capture_output=True,timeout=30)
    need(z.returncode==0 and len(z.stdout)<=limit,"exact public Git object not present locally. Update/full-clone the public GitHub repository normally then start in a new output directory; no replacement or lazy fetch.")
    return z.stdout
def public_blob(repo,row):
    c,t,p,o,n,h=row
    need(git(repo,"rev-parse",c+"^{commit}").strip()==c.encode() and git(repo,"rev-parse",c+"^{tree}").strip()==t.encode(),"exact public commit/tree differs")
    need(git(repo,"ls-tree","-z",c,"--",p)==("100644 blob "+o+"\t"+p).encode()+b"\0","exact public library tree row differs")
    need(git(repo,"cat-file","-s",o).strip()==str(n).encode(),"exact Git object size differs")
    b=git(repo,"cat-file","blob",o,limit=n)
    need(len(b)==n and H(b)==h and hashlib.sha1(b"blob "+str(n).encode()+b"\0"+b).hexdigest()==o,"exact published library bytes differ")
    need(sha(json.loads(b))==h,"exact canonical published library digest differs")
    return b
SOURCE='''use("Bind.Data.Index@1::build", "make_index", {"T": "i64"})
use("Bind.Data.MapPatch@1::apply", "apply_patch", {"T": "i64"})

def main(batch_id: i64, rows: Param("make_index", "rows"), changes: Param("apply_patch", "changes")) -> Returns("apply_patch"):
    if batch_id < 0:
        return variant({"sum":{"Error":{"record":{"index":"i64","key":"text","kind":"text"}},"Ok":{"map":"i64"}}}, "Error", {"kind":"InvalidBatch","index":-1,"key":""})
    match make_index(rows=rows):
        case Exit("Error", problem):
            return variant({"sum":{"Error":{"record":{"index":"i64","key":"text","kind":"text"}},"Ok":{"map":"i64"}}}, "Error", problem)
        case Exit("Ok", index):
            return apply_patch(base=index, changes=changes)
'''
def public_index_readback(blob,proof):
    # Explicit synthetic/readback test route, not an ordinary end-user clone.
    # Proof is the prior exact public main commit/tree/path/blob API readback.
    # The input blob itself must be retrieved from that public GitHub object.
    p=exact(proof);b=exact(blob).read_bytes();raw=p.read_bytes()
    need(H(raw)=="68aa1309e3cf22c335e889049278b4a70555ad9bd1a82fb01308f10daf3625ab","exact previously verified public readback receipt")
    d=json.loads(raw);c,t,path,oid,n,h=INDEX
    need(d["ok"]is True and d["repo"]=="AYwlilwYA/Bind" and d["ref"]=="main" and d["commit"]==c and d["tree"]==t and d["exact_changed_paths"]==d["exact_blob_content_readback"]==26,"exact public commit/tree readback")
    row=[r for r in d["rows"]if r["path"]==path]
    need(row==[{"path":path,"sha":oid,"sha256":h,"bytes":n,"mode":"100644"}],"exact public path/blob receipt")
    need(len(b)==n and H(b)==h and hashlib.sha1(b"blob "+str(n).encode()+b"\0"+b).hexdigest()==oid and sha(json.loads(b))==h,"exact public readback blob bytes")
    return b,raw
def Some(v):return {"case":"Some","value":v}
NONE={"case":"None","value":None}
def change(key,before,after):
    return {"key":key,"before":NONE if before is None else Some(before),"after":NONE if after is None else Some(after)}
def rows(items):return [{"key":k,"value":v} for k,v in items]
def Ok(m):return {"case":"Ok","value":{"entries":m,"type":{"map":"i64"}}}
def Err(k,i,key):return {"case":"Error","value":{"kind":k,"index":i,"key":key}}
def C(name,batch,rs,changes,expected):return {"id":name,"entry":ENTRY,"args":{"batch_id":batch,"rows":copy.deepcopy(rs),"changes":copy.deepcopy(changes)},"expected":copy.deepcopy(expected)}
# Independent literals/model, defined before any Bind program is built.
RS=rows([("apple",5),("pear",2)])
CH=[change("apple",5,4),change("pear",2,None),change("lime",None,8)]
OK=Ok({"apple":4,"lime":8});BAD=Err("InvalidBatch",-1,"")
CASES=[
    C("update_delete_insert",1,RS,CH,OK),
    C("duplicate_catalogue",1,rows([("apple",5),("apple",7)]),[],Err("Duplicate",1,"apple")),
    C("late_missing",2,RS,[change("apple",5,4),change("lime",99,8)],Err("Missing",1,"lime")),
    C("conflict",3,RS,[change("apple",6,4)],Err("Conflict",0,"apple")),
    C("negative_batch",-1,RS,CH,BAD),
    C("empty_index",1,[],[],Ok({})),
]
def medium_case():
    base={f"WH-{i:04d}":100+i for i in range(256)}
    ids={i*3 for i in range(64)}
    edits=[change(f"WH-{i:04d}",100+i,98+i)for i in sorted(ids)]
    expected={k:(v-2 if int(k[3:])in ids else v)for k,v in base.items()}
    return C("medium_256_64",4,rows(base.items()),edits,Ok(expected))
def rule_text(cs):
    return "\n".join("case("+repr(c["id"])+", "+", ".join(k+"="+repr(v)for k,v in c["args"].items())+", expected="+repr(c["expected"])+")"for c in cs)+"\n"
def args_text(v):return "args("+", ".join(k+"="+repr(x)for k,x in v.items())+")\n"

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--checkout",required=True,type=Path);a.add_argument("--learning",required=True,type=Path);a.add_argument("--directory",required=True,type=Path)
    a.add_argument("--synthetic-test",action="store_true",help="Explicit automated test only, includes independent medium synthetic case")
    a.add_argument("--synthetic-public-index-blob",type=Path,help="Optional actual public GitHub blob retrieval for fixed synthetic test only; not a full-clone claim")
    a.add_argument("--synthetic-public-index-readback",type=Path,help="Exact public commit/tree/path/blob readback receipt paired with retrieved bytes")
    x=a.parse_args()
    need((x.synthetic_public_index_blob is None)==(x.synthetic_public_index_readback is None) and (x.synthetic_public_index_blob is None or x.synthetic_test),"optional public connector readback pair is fixed synthetic-test only")
    need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and not sys.flags.optimize,"run python3 -I -S -B")
    repo=exact(x.checkout,True);L=exact(x.learning,True);E=x.directory.absolute()
    need((repo/".git").is_dir() and (repo/".git/objects").is_dir() and (repo/".git").resolve()==repo/".git","full ordinary public Git clone required")
    need(E.parent.resolve(strict=True)==E.parent and not os.path.lexists(E) and not E.is_relative_to(repo) and not E.is_relative_to(L) and not repo.is_relative_to(E) and not L.is_relative_to(E),"new output outside public clone and original learning required")
    B=exact(L/"source/bind-public-cli-release-v158-next/bind");A=exact(L/"work/local-core/attestation.json")
    need(os.access(B,os.X_OK) and digest(B)==CLI_SHA and not os.path.lexists(B.parent/"PACK-MANIFEST.json"),"exact public V158 source-learning entry; not official install")
    pm=load(exact(L/"source-learning-projection.json"))
    need(pm["schema"]=="bind-public-source-learning-projection-v158-v1" and pm["current_commit"]==V158 and pm["map_sha256"]==PROJ_MAP_SHA and pm["installation_verified"] is False and pm["authority_granted"] is False and pm["source_files"]==500 and pm["builder_inputs"]==97,"exact original public learning projection facts")
    ad=load(A);ah=digest(A);br=load(exact(L/"logs/build.stdout"))
    need(br["ok"] is True and br["attestation_sha256"]==ah and br["attestation"]==ad and ad["official_equivalence_claimed"] is False and ad["native_target_admitted"] is False and ad["authority_granted"] is False,"exact local compiler build attestation, never official")
    # Both package bytes must come from immutable, published Git objects. Do
    # not read private installs or use current mutable working tree libraries.
    mp=public_blob(repo,MAP);public_proof=None
    if x.synthetic_public_index_blob is None:ip=public_blob(repo,INDEX)
    else:ip,public_proof=public_index_readback(x.synthetic_public_index_blob,x.synthetic_public_index_readback)
    need(digest(exact(L/"work/libraries/Bind.Data.MapPatch@1.json"))==MAP_SHA,"original public MapPatch differs")
    need(x.synthetic_test or sys.stdin.isatty(),"interactive acceptance required (or explicit fixed synthetic test)")
    E.mkdir(mode=0o700);EV=E/"evidence";EV.mkdir(mode=0o700);LIB=E/"libraries";LIB.mkdir(mode=0o700)
    write(LIB/"Bind.Data.MapPatch@1.json",mp);write(LIB/"Bind.Data.Index@1.json",ip)
    if public_proof is not None:write(E/"actual-public-index-readback.json",public_proof)
    save(E/"public-libraries.json",{"scope":"two actual public Git source package objects; not formal installation or authority","index_retrieval":"local_full_clone_immutable_git_object" if public_proof is None else "actual_public_connector_blob_with_prior_exact_commit_tree_path_readback_no_new_full_clone_claim","libraries":[{"coordinate":"Bind.Data.MapPatch@1","commit":MAP[0],"tree":MAP[1],"blob":MAP[3],"sha256":MAP_SHA},{"coordinate":"Bind.Data.Index@1","commit":INDEX[0],"tree":INDEX[1],"blob":INDEX[3],"sha256":INDEX_SHA}]})
    cs=CASES+[medium_case()] if x.synthetic_test else CASES
    text(E/"main.bind",SOURCE);text(E/"rules.bind",rule_text(cs))
    save(E/"independent-expectations.json",cs)
    D=E/"accepted";RV=E/"review.json";seq=0;done={}
    env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"}
    def cmd(label,*argv,code=None,current=None):
        nonlocal seq
        seq+=1;prefix=EV/f"{seq:03d}-{label}";full=[str(B),"project","source-local",*map(str,argv)]
        save(Path(str(prefix)+".argv.json"),full)
        z=subprocess.run(full,cwd=E,env=env,capture_output=True,timeout=360)
        write(Path(str(prefix)+".stdout.json"),z.stdout);write(Path(str(prefix)+".stderr"),z.stderr);text(Path(str(prefix)+".rc"),str(z.returncode))
        r=json.loads(z.stdout)
        if code is None:
            need(z.returncode==0 and r.get("ok")is True,label+" refused: "+str(r.get("error","")))
            if current is not None:need(r.get("program")==current,label+" current Pin differs")
        else:need(z.returncode!=0 and r.get("ok")is False and r.get("code")==code,label+" unexpected refusal")
        return r
    def request(label,req,pin,current,action="query",extra=(),code=None):
        p=E/(label+".request.json");save(p,req)
        return cmd(label,action,"--locator",D/"locator.json","--local-pin",pin,"--request-file",p,*extra,code=code,current=current if code is None and action!="commit" else None)
    def run(label,ar,want,pin,current):
        p=E/(label+".args.bind");text(p,args_text(ar))
        r=cmd(label,"run","--locator",D/"locator.json","--local-pin",pin,"--args-text",p,current=current)
        need(canon(r["core"]["value"])==canon(want),label+" actual accepted execution differs")
        return r
    def confirm(prompt,word):
        if x.synthetic_test:return True
        return input(prompt+" Type "+word+": ")==word
    try:
        p=cmd("plan","plan","--text-source",E/"main.bind","--rules-text",E/"rules.bind","--library-dir",LIB,"--attestation",A,"--attestation-sha256",ah,"--review",RV,"--directory",D,"--package",PKG)
        lock={"schema":"bind-library-lock-v1","packages":[{"id":"Bind.Data.Index","version":"1","sha256":INDEX_SHA},{"id":"Bind.Data.MapPatch","version":"1","sha256":MAP_SHA}]}
        need(p["entry"]==ENTRY and p["complete_lock"]==lock and p["lock_source"]=="generated_from_exact_local_use_closure" and p["policy"]["cases"]==cs and p["review_sha256"]==digest(RV) and all(p[k] is False for k in ("approval_granted","business_accepted","workspace_created","official_equivalence_claimed","native_admitted")) and not D.exists(),"exact local review/independent rules/generated lock differ")
        need(p["local_core_sha256"]==ad["core_sha256"],"actual local core differs")
        done["review"]={"exact_public_two_library_lock":True,"local_core_sha256":ad["core_sha256"],"review_sha256":p["review_sha256"]}
        print("Public source learning only. Two exact independently reviewed local libraries.\n"+p["independent_rules_readable"],flush=True)
        if not confirm("Accept all displayed independent educational rules for this NEW project only?","ACCEPT"):
            print("Stopped before acceptance; unaccepted review retained.");return
        expected_start=[str(B),"project","source-local","start","--review",str(RV),"--accept-reviewed-rules","--review-sha256",p["review_sha256"],"--directory",str(D)]
        need(shlex.split(p["start_command"])==expected_start and digest(RV)==p["review_sha256"],"exact original reviewed start command/token differs")
        st=cmd("start",*expected_start[3:])
        P1=D/"pin.json";pin1=load(P1)
        need(st["program"]==pin1 and pin1["revision"]==1 and st["official_equivalence_claimed"] is False and st["complete_lock"]==lock and st["gate"]["status"]=="tested" and st["gate"]["not_all_inputs_proved"] is True and len(st["gate"]["cases"])==len(cs),"actual original local Gate acceptance differs")
        for c in cs:run("saved-"+c["id"],c["args"],c["expected"],P1,pin1)
        done["accepted"]={"gate_cases":len(cs),"saved_runs":len(cs),"original_two_library_lock":True,"program":pin1}
        d=request("defs",{"relation":"standard-definitions","max_bytes":8192},P1,pin1)
        need(d["entry"]==ENTRY and d["next_cursor"] is None,"actual exact entry/definition list")
        own={r["definition_id"]for r in d["definitions"]if r["app_owned"]}
        owner=ENTRY.split("::")[0]+"::"
        need(own=={ENTRY,owner+"make_index",owner+"apply_patch"} and {MAPDEF,INDEXDEF}<={r["definition_id"]for r in d["definitions"]if not r["app_owned"]},"actual private concrete wrappers and original public library definitions")
        def wrapper(name,target,port_names):
            f=owner+name;ns=request(name+"-nodes",{"relation":"node-list","definition_id":f,"max_bytes":8192},P1,pin1)
            a=[n for n in ns["nodes"]if n["kind"]=="expr" and n["path"]==["body",0,"value"]];need(ns["next_cursor"] is None and len(a)==1,"exact wrapper body node")
            row=request(name+"-node",{"relation":"node","node_id":a[0]["node_id"]},P1,pin1)["node"];v=row["value"]
            need(v["op"]=="call" and v["target"]==target and row["node_sha"]==a[0]["node_sha"]==sha(v),"exact actual original public function call")
            ap=request(name+"-ports",{"relation":"standard-ports","definition_id":f,"max_bytes":8192},P1,pin1)["ports"]
            lp=request(name+"-lib-ports",{"relation":"standard-ports","definition_id":target,"max_bytes":8192},P1,pin1)["ports"]
            m={r["abi_name"]:r["port_identity"]for r in ap};q={r["abi_name"]:r["port_identity"]for r in lp}
            need(set(m)==set(q)==set(port_names) and {z["port_id"]:z["value"]["id"]for z in v["args"]}=={q[k]:m[k]for k in m},"exact original named stable port edges")
            return {"definition_id":f,"node_id":row["node_id"],"node_sha":row["node_sha"]}
        w1=wrapper("make_index",INDEXDEF,("rows",));w2=wrapper("apply_patch",MAPDEF,("base","changes"))
        done["stable_private_wrappers"]=[w1,w2]
        # Actual current graph: small teaching edit on independently visible
        # boundary. Zero is intentionally not approved in these rules.
        zero=copy.deepcopy(cs[0]["args"]);zero["batch_id"]=0
        run("before-zero",zero,OK,P1,pin1)
        main_def=request("main-definition",{"relation":"standard-definition","definition_id":ENTRY,"max_bytes":8192},P1,pin1)
        ns=request("main-node-list",{"relation":"node-list","definition_id":ENTRY,"max_bytes":32768},P1,pin1)
        root_ports=request("main-ports",{"relation":"standard-ports","definition_id":ENTRY,"max_bytes":8192},P1,pin1)["ports"]
        bp=[v["port_identity"]for v in root_ports if v["abi_name"]=="batch_id"];need(len(bp)==1,"exact actual root input PortID")
        need(sha(main_def["source_object"])==main_def["definition_sha256"]and ns["next_cursor"] is None and ns["total"]==len(ns["nodes"]),"exact current local graph definition/identities")
        match={"op":"prim","name":"lt","args":[{"op":"ref","id":bp[0]},{"op":"const","value":0}]}
        hits=[]
        for row in ns["nodes"]:
            z=main_def["source_object"]
            for k in row["path"]:z=z[k]
            need(sha(z)==row["node_sha"],"same exact definition/node fingerprint required")
            if row["kind"]=="expr" and canon(z)==canon(match):hits.append(row)
        need(len(hits)==1,"unique actual batch comparison node; no guessing")
        nid=hits[0]["node_id"];opt=request("edit-options",{"relation":"standard-edit-options","node_id":nid},P1,pin1)
        need(opt["operator_edit_supported"]is True and opt["current_operator"]=="lt" and "le"in opt["allowed_operators"]and opt["node_sha"]==hits[0]["node_sha"],"exact eligible existing comparator")
        edit={**opt["request_template"],"new_operator":"le"}
        v=request("preview",edit,P1,pin1,"preview")
        need(v["preview"]["status"]=="checked_candidate_execution_pending" and v["preview"]["change"]["preserved_node_identity"] is True,"exact candidate stable comparison preview")
        print("Teaching change: batch_id < 0 to batch_id <= 0; zero boundary intentionally absent from approved sample rules. Preview only. This is not proof of all inputs.\n"+json.dumps(v["preview"]["change"],ensure_ascii=False,indent=2),flush=True)
        if not confirm("Submit this exact local learning change through original Gate?","EDIT"):
            print("Stopped at preview; original accepted graph remains.");return
        P2=E/"pin2.json";c=request("commit",edit,P1,pin1,"commit",("--preview-token",v["preview"]["preview_token"],"--next-pin",P2))
        pin2=load(P2);need(c["committed"]and c["program"]==pin2 and pin2["revision"]==2 and pin2["store_id"]==pin1["store_id"],"actual original local CAS successor differs")
        opt2=request("edit-options-r2",{"relation":"standard-edit-options","node_id":nid},P2,pin2);need(opt2["node_id"]==nid and opt2["current_operator"]=="le","same stable node after commit")
        run("after-zero",zero,BAD,P2,pin2)
        request("stale-r1",{"relation":"standard-definitions"},P1,pin1,code="E_STALE")
        for c0 in cs:run("saved-r2-"+c0["id"],c0["args"],c0["expected"],P2,pin2)
        if x.synthetic_test:
            bad={**opt2["request_template"],"new_operator":"gt"}
            rv=request("bad-preview",bad,P2,pin2,"preview");P3=E/"rejected-pin.json"
            request("bad-commit",bad,P2,pin2,"commit",("--preview-token",rv["preview"]["preview_token"],"--next-pin",P3),code="E_VALIDATOR")
            need(not P3.exists(),"rejected candidate must not create Pin")
            run("after-rejected",zero,BAD,P2,pin2);done["bad_gate_rejected"]=True
        done["local_graph_edit"]={"comparison_id":nid,"comparison_node_id_preserved":True,"r1":pin1,"r2":pin2,"zero_before":OK,"zero_after":BAD,"old_pin_refused":True,"no_automatic_business_approval":True}
        need(digest(A)==ah and digest(B)==CLI_SHA and digest(LIB/"Bind.Data.MapPatch@1.json")==MAP_SHA and digest(LIB/"Bind.Data.Index@1.json")==INDEX_SHA,"exact original local build/source libraries unchanged")
        save(E/"SUMMARY-GO.json",{"ok":True,"scope":"V158-based public self-built learning with two independently pinned public libraries; explicit local source-local authority, not current official kit or full compiler","actual_commands":seq,"synthetic_test":x.synthetic_test,"results":done})
        print("Two-library source-local project, original Gate, actual graph edit, and current Pin runs verified. Not official installation.")
    except BaseException as exc:
        save(E/"SUMMARY-HOLD.json",{"ok":False,"commands":seq,"completed":done,"error":str(exc)[:4096],"traceback":traceback.format_exc()[-8192:],"all_evidence_retained":True})
        raise
if __name__=="__main__":
    try:main()
    except (Exception,KeyboardInterrupt)as e:print("STOP: "+str(e),file=sys.stderr);sys.exit(1)
