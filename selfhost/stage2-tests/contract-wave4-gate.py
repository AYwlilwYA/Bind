"""Independent Wave4 original-source gate, not a seed lowering or IR fixture.
Both actual compiler generations run in blank directories with no PATH.
A fresh emitted target links only the descriptor through the generic builder.
"""
import copy, hashlib, importlib.util, json, os, pathlib, subprocess, sys, tempfile, time
from contract_wave2_fixtures import *
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/"stage2-evidence/contract-wave4-products"
PROOF=ROOT/"stage2-evidence/master-unified-wave4-proof"
OLD=ROOT/"stage2-evidence/master-sync-wave3-proof"
FROZEN=ROOT.parent/"bind-native-v1.1-frozen-1528"
BUILDER=ROOT/"experiments/build_generated_units.py"
LOCK=ROOT/"stage2-evidence/wave4-async-units-builder/provider-lock.json"
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def file_sha(p):return sha(p.read_bytes())
def read(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes(canonical(v)+b"\n");return p
def unit_hashes(d):return {u["name"]:sha(u["source"].encode()) for u in d["units"]}
def new_graph():
    # Authored independent of compiler: actual live mutable capture followed
    # by task group with stable-ID port permutation and one atomic per task.
    g=closure_graph()
    main=g["defs"]["main"]
    main["body"][-1]=B("captures",main["body"][-1]["value"])
    main["body"] += [B("g",P("group_new",C(2),C(8))),B("i",C(0)),
        WHILE(lt(R("i"),C(4)),[
           {"op":"spawn","group":R("g"),"target":"worker","args":[
               {"port":"n","value":R("i")},{"port":"quantity","value":R("first")}],"bind":"task"},
           B("i",add(R("i"),C(1)))]),
        B("closed",P("group_close",R("g"))),
        {"op":"join","group":R("g"),"target":"rows"},
        E(Record(captures=R("captures"),rows=R("rows")))]
    g["defs"]["worker"]=FN({"quantity":"i64","n":"i64"},"any",[
        {"op":"wait","event":"never","target":"waited","timeout":C(1)},
        {"op":"atomic","body":[B("old",P("cell_read",C("stock"))),
             B("written",P("cell_write",C("stock"),add(R("old"),add(R("n"),R("quantity")))))]},
        E(Record(n=R("n"),wait=R("waited")))])
    # Dynamic mismatch through erased any; this is separately checked by
    # the actual generated ELF, not inferred from the compile response.
    mismatch=closure_signature_mismatch()
    for k,v in mismatch["defs"].items():
        if k!="main":assert k not in g["defs"];g["defs"][k]=v
    g["defs"]["mismatch"]=mismatch["defs"]["main"]
    return g
def old_combined():return read(ROOT.parent/"bind-vr-frozen-1241/examples/legacy_combined.json")
def bad_capture():
    g=closure_graph()
    g["defs"]["main"]["body"][1]["value"]["captures"][0]["port"]="not-a-port"
    return g
def bad_atomic():
    g=new_graph()
    g["defs"]["worker"]["body"][1]["body"].append({"op":"wait","event":"illegal","target":"never","timeout":C(0)})
    return g
def bad_spawn():
    g=new_graph();g["defs"]["main"]["body"][-4]["body"][0]["args"][0]["port"]="missing"
    return g
def run_gate():
    OUT.mkdir(exist_ok=True)
    summary={"scope":"Unified Wave4 true compiler-original source to emitted units; independent held-out live closure/group/atomic, frozen Wave3 closure and actual C callback. Durable SDK and OS threads not claimed.",
             "compilers":{str(i):file_sha(PROOF/f"stage{i}/compiler") for i in [1,2]},"cases":{}}
    log=[]
    def save():
        write(OUT.parent/"contract-wave4-summary.json",summary)
        (OUT.parent/"contract-wave4-raw.jsonl").write_bytes(b"".join(canonical(x)+b"\n" for x in log))
    def command(label,exe,args,cwd,expect=None,full=True):
        t=time.monotonic()
        p=subprocess.run([str(exe),*map(str,args)],cwd=cwd,env=dict(os.environ,PATH="/nonexistent"),capture_output=True,timeout=240)
        try:r=json.loads(p.stdout)
        except Exception:raise RuntimeError((label,p.returncode,p.stdout[-1000:],p.stderr[-1000:]))
        row={"label":label,"exe_sha256":file_sha(exe),"exit":p.returncode,"elapsed":time.monotonic()-t,
             "stdout_sha256":sha(p.stdout),"stderr":p.stderr.decode(errors="replace")}
        if full:row["result"]=r
        else:
            v=r.get("value",{});row["result"]={"ok":r.get("ok"),"steps":r.get("steps"),"value":{
                "ok":v.get("ok"),"code":v.get("code"),"path":v.get("path"),"runtime":v.get("runtime"),
                "descriptor_sha256":sha(canonical(v)),"source_sha256":sha(v["source"].encode()) if v.get("ok") else None,
                "units":unit_hashes(v) if v.get("ok") else None}}
        log.append(row);save()
        if expect is not None:assert p.returncode==expect,(label,p.returncode,r)
        return r
    def compile_both(label,source,profile,wave=4,want=None):
        results=[];name=f"w{wave}-{label}"
        for i in (1,2):
            compiler=(PROOF if wave==4 else OLD)/f"stage{i}/compiler"
            with tempfile.TemporaryDirectory(prefix=".contract-wave4-compiler-",dir=ROOT) as d:
                cwd=pathlib.Path(d);assert not any(cwd.iterdir())
                inputs={"source":source}
                if wave==4:inputs["profile"]=profile
                inp=write(cwd/"source.json",inputs)
                r=command(f"{name}-stage{i}",compiler,["--args-file",inp,1000000000],cwd,0,False)
                assert r["ok"] is True,(label,r)
                results.append(r["value"])
        a,b=results;assert a==b,(name,"descriptor drift")
        if want is None:assert a["ok"] is True,(name,a)
        else:
            assert a["ok"] is False and "source" not in a and "units" not in a,(name,a)
            if want!="any":assert a["code"]==want,(name,a)
        summary["cases"][name]={"source_sha256":sha(canonical(source)),"both_exact":True,"descriptor_sha256":sha(canonical(a)),
                                 "ok":a["ok"],"runtime":a.get("runtime"),"code":a.get("code"),
                                 "source_product_sha256":sha(a["source"].encode()) if a["ok"] else None,
                                 "units":unit_hashes(a) if a["ok"] else None}
        write(OUT/f"{name}-input.json",{"source":source,**({"profile":profile} if wave==4 else {})})
        write(OUT/f"{name}-descriptor.json",a);save()
        print("compiled",name,a["ok"],a.get("code"),len(a.get("units",[])),flush=True)
        return a
    def verify_reuse(d,target,receipt):
        r=read(receipt)
        assert r["artifact_sha256"]==file_sha(target)
        assert r["generated_source_sha256"]==sha(d["source"].encode()) and r["unit_source_sha256"]==unit_hashes(d)
        syms=subprocess.check_output(["nm","-C",str(target)],text=True)
        assert not any(x in syms for x in ["bind::lower(","VM::Impl::step("])
        return r
    def target_run(label,target,args,options=(),expected=0):
        with tempfile.TemporaryDirectory(prefix=".contract-wave4-run-",dir=ROOT) as d:
            cwd=pathlib.Path(d);assert not any(cwd.iterdir())
            return command(label,target,["--args-file",write(cwd/"args.json",args),*options],cwd,expected)
    try:
        # Actual previous Wave3 source result and exact target re-use,
        # independently recompiled descriptors in both prior generations.
        old=compile_both("old-combined",old_combined(),"sync",3)
        olddir=OLD/"frozen-combined";t=olddir/"compiler"
        verify_reuse(old,t,olddir/"build.json")
        r=target_run("wave3 old exact target rerun",t,{})
        assert r["value"]=={"before":16,"after":26};summary["wave3_reuse"]={"artifact_sha256":file_sha(t),"value":r["value"]}
        # Unified compiler on the original old source, same expected result
        # if exact emitted descriptor agrees with previous target.
        current=compile_both("old-combined",old_combined(),"sync")
        if current==old:
            verify_reuse(current,t,olddir/"build.json")
            r=target_run("wave4 exact old generated ELF rerun",t,{})
            assert r["value"]=={"before":16,"after":26}
            summary["wave4_legacy_reuse"]={"artifact_sha256":file_sha(t),"value":r["value"],"descriptor_exact_to_wave3":True}
        else:summary["wave4_legacy_reuse"]={"descriptor_exact_to_wave3":False,"runtime_unverified":True}
        c=compile_both("new-closure",closure_graph(),"sync")
        async_src=new_graph()
        async_d=compile_both("new-closure-group-atomic",async_src,"async")
        compile_both("closure-group-sync-forbidden",async_src,"sync",want="any")
        compile_both("bad-capture-port",bad_capture(),"sync",want="E_PORT")
        compile_both("atomic-wait-forbidden",bad_atomic(),"async",want="E_ATOMIC")
        callback=read(FROZEN/"examples/native_callback.json")
        callback_d=compile_both("old-callback",callback,"async")
        compile_both("callback-sync-forbidden",callback,"sync",want="any")
        # Reuse only if compiler-emitted source AND all units are identical
        # to the independent trusted provider build; otherwise no reuse.
        d=ROOT/"stage2-evidence/wave4-async-units-builder"
        try:r=verify_reuse(callback_d,d/"callback",d/"build.json")
        except AssertionError:summary["C_callback"]={"reuse_refused":"descriptor/unit or artifact mismatch"}
        else:
            assert r["native_only_scheduler"] and r["provider_object_sha256"]==read(LOCK)["providers"]
            yes=target_run("actual C callback granted new input",d/"callback",{"input":17,"timeout":10},["--allow-callback","builtin-c.i64"])
            no=target_run("actual C callback denied",d/"callback",{"input":17,"timeout":10},expected=1)
            assert yes["value"]=={"status":"event","value":51} and yes["outcome"]["time"]==4
            assert no["code"]=="E_FFI_DENIED"
            summary["C_callback"]={"artifact_sha256":file_sha(d/"callback"),"granted":51,"time":4,"denied":no["code"]}
        summary["descriptor_gate_passed"]=True;save()
        # Fresh actual target compiled from own emitted units. No seed IR.
        target=OUT/"fresh-closure-group-target";desc=OUT/"w4-new-closure-group-atomic-descriptor.json"
        assert not target.exists()
        p=subprocess.run([sys.executable,str(BUILDER),str(desc),str(target),"--provider-lock",str(LOCK),"--jobs","1","--timeout","360"],cwd=ROOT,capture_output=True,text=True,timeout=900)
        log.append({"label":"actual generic linker for freshly emitted units","exit":p.returncode,"stdout":p.stdout,"stderr":p.stderr});save()
        assert p.returncode==0,p.stderr
        build=json.loads(p.stdout);write(OUT/"fresh-build.json",build)
        assert verify_reuse(async_d,target,OUT/"fresh-build.json")["native_only_scheduler"]
        results=[]
        for value in (5,-8,0,73):
            for q in (1,128):
                r=target_run(f"heldout offset={value} quantum={q}",target,{"offset":value},
                    ["--cells",'{"stock":0}',"--quantum",str(q),"--revision","73"])
                actual=r["value"];assert actual["captures"]==closure_oracle(value),actual
                rows=actual["rows"];assert len(rows)==4 and r["cells"]["stock"]==4*(20+value)+6
                for i,row in enumerate(rows):
                    assert row["status"]=="returned" and row["value"]=={"n":i,"wait":{"status":"timeout","value":None}} and len(row["commits"])==1 and row["time"]==i//2+1 and row["version"]==73,row
                assert r["execution"]["active"]==0 and r["execution"]["quiescent"]
                results.append({"offset":value,"quantum":q,"stock":r["cells"]["stock"],"time":r["execution"]["time"]})
        r=target_run("heldout dynamic closure signature mismatch",target,{},["--entry","mismatch"],1)
        assert r["code"]=="E_TYPE",r
        summary["fresh_target"]={"artifact_sha256":file_sha(target),"provider_lock_sha256":file_sha(LOCK),"oracle":results,"dynamic_mismatch":r["code"]}
        summary["passed"]=True;save()
    finally:save()
    print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=="__main__":run_gate()
