"""Independent V1.1 executable baseline, including practical persistent stock.
No Stage1/2 claim: these run the frozen public C++ seed runtime/translator.
"""
import collections
from copy import deepcopy
import hashlib,json,os,pathlib,signal,sqlite3,subprocess,sys,tempfile,time
from contract_fixtures import *
ROOT=pathlib.Path(__file__).resolve().parents[1]
FROZEN=pathlib.Path(os.environ.get("BIND_V11_FROZEN",ROOT.parent/"bind-native-v1.1-frozen-1528")).resolve()
REF=ROOT.parent/"bind-vr-frozen-1241"
BIN=FROZEN/"build/bind"; WORKER=FROZEN/"build/native-durability-worker"
OUT=ROOT/"stage2-evidence"; CDS=ROOT/"stage2-tests"
log=[]
def digest(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def write(path,x):path.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")));return path
def cmd(label,*argv,expected=0,input=None,timeout=180):
    start=time.monotonic()
    p=subprocess.run(list(map(str,argv)),cwd=FROZEN,text=True,input=input,capture_output=True,timeout=timeout)
    rec={"label":label,"argv":list(map(str,argv[:3])),"elapsed_seconds":round(time.monotonic()-start,6),"exit":p.returncode,"stdout":p.stdout,"stderr":p.stderr}
    log.append(rec)
    if p.returncode!=expected:raise AssertionError(f"{label}: exit {p.returncode} != {expected}: {p.stdout[:1000]} {p.stderr[:1000]}")
    return json.loads(p.stdout) if p.stdout else None
def ok(label,mode,path,*args):return cmd(label,BIN,mode,path,*args)
def denied(label,path,code,mode="check",*args):
    r=cmd(label,BIN,mode,path,*args,expected=1);assert r["ok"] is False and r["code"]==code,(label,r)
    return r
def main():
    summary={"kind":"V1.1 independent seed baseline, NOT selfhost","frozen_binary_sha256":digest(BIN),"fixtures":{}}
    t0=time.monotonic()
    with tempfile.TemporaryDirectory(prefix="bind-contract-baseline-") as tmp:
        d=pathlib.Path(tmp)
        held=CDS/"contract-heldout.json"; src=heldout()
        summary["fixtures"]["heldout"]=digest(held)
        ir=ok("heldout IR actual","translate",held)["ir"]
        summary["heldout_functions"]=len(ir["functions"])
        cases=list(heldout_inputs())
        for i,args in enumerate(cases):
            r=ok(f"heldout runtime {i}","run",held,"--args",json.dumps(args))
            assert r["value"]==heldout_oracle(args),(i,r)
        for entry,code in (("audit.bounds","E_BOUNDS"),("audit.divide","E_DIV_ZERO"),("audit.order","E_BOUNDS"),("audit.overflow","E_OVERFLOW")):
            denied("heldout runtime "+entry,held,code,"run","--entry",entry)
        denied("budget exhaustion",held,"E_BUDGET","run","--args",json.dumps(cases[1]),"--budget","2")
        mutant=deepcopy(src);mutant["defs"]["arith.affine"]["body"][0]["value"]["name"]="add"
        # Deliberately edit the input program source, not the compiler; independent
        # oracle for changed rule. Compiler-implementation rule mutation is a separate gate.
        mut=write(d/"heldout-mutant.json",mutant);args=cases[1]
        raw=[x*args["weight"]+args["offset"] for x in args["samples"]];bounded=[min(args["ceiling"],max(0,x)) for x in raw]
        want={"accepted":[x for x,b in zip(raw,bounded) if x==b],"rejects":sum(x!=b for x,b in zip(raw,bounded)),"total":sum(bounded),"short_circuit":False}
        actual=ok("input source mutation","run",mut,"--args",json.dumps(args))["value"]
        assert actual==want and actual!=heldout_oracle(args)
        summary["heldout_vm_cases"]=len(cases);summary["input_source_mutation"]=True

        # Pure true native AOT control. Source is absent while the ELF runs.
        elf=d/"heldout-elf";ok("heldout AOT compile","compile",held,elf,"--source-root",FROZEN)
        assert elf.read_bytes()[:4]==b"\x7fELF"
        for i,args in enumerate(cases):
            r=cmd(f"heldout AOT {i}",elf,json.dumps(args));assert r["value"]==heldout_oracle(args)
        summary["heldout_aot_cases"]=len(cases)
        symbols=subprocess.check_output(["nm","-C",str(elf)],text=True)
        assert "bind::VM::call(" not in symbols and "bind::lower(" not in symbols
        summary["heldout_aot_sha256"]=digest(elf)

        # Independent syntax/type/effect rejection cases at the real CLI.
        pure=lambda value,returns="any":graph("m",{"m":FN({},returns,[E(value)])})
        negatives={
          "missing port":(graph("m",{"m":FN({},"i64",[E(Call("f",a=C(1)))]),"f":FN({"a":"i64","b":"i64"},"i64",[E(R("a"))])}),"E_PORT"),
          "unknown local":(pure(R("unbound")),"E_REF"),
          "type confusion":(pure(P("add",C(True),C(1))),"E_TYPE"),
          "unknown primitive":(pure(P("sql_delete_anything",C("nope"))),"E_REF"),
          "return type":(pure(C("text"),"i64"),"E_TYPE"),
          "nested atomic":(graph("m",{"m":FN({},"unit",[{"op":"atomic","body":[{"op":"atomic","body":[]}]},E(C(None))])}),"E_ATOMIC"),
          "forged callback":(graph("m",{"m":FN({},"unit",[{"op":"emit","event":"@callback/builtin-c.i64","value":C(7)},E(C(None))])}),"E_CAPABILITY"),
        }
        for label,(g,code) in negatives.items():denied(label,write(d/("neg-"+str(len(log))+".json"),g),code)

        # Existing public functionality with actual output, not just static check.
        core=ok("native core typed generic/record/list","run",FROZEN/"examples/native_core.json")["value"]
        assert core=={"boolean":True,"collection":[1,3],"exact":(1<<63)-1,"generic_i64":17,"generic_text":"text","length":3,"ordered":-2,"rebound":4,"unicode":"你好🧪","unit":None}
        closure=ok("legacy closure shared capture","run",REF/"examples/legacy_closures.json")["value"];assert closure=={"before":16,"after":26}
        callback=FROZEN/"examples/native_callback.json"
        ca=("--scheduler","--args",'{"input":11,"timeout":10}')
        denied("callback missing authorization",callback,"E_FFI_DENIED","run",*ca)
        r=ok("real C callback","run",callback,*ca,"--allow-callback","builtin-c.i64")
        assert r["outcome"]["value"]=={"status":"event","value":33} and r["outcome"]["time"]==4
        ffi=FROZEN/"examples/bindc_demo.json"
        denied("C ABI import without grant",ffi,"E_FFI_DENIED","run")
        r=ok("C ABI typed capability actual","run",ffi,"--allow-host","builtin-c")
        assert r["value"]=={"sum":42,"pair":{"x":12,"y":5,"enabled":True},"reversed":[128,17,255,0],"counter":15}
        summary["core_ffi_callback"]=True

        # Multi-package source, real linked dependency closure, independent
        # business oracle across full state transitions.
        bundle=CDS/"contract-inventory-bundle.json";durable_bundle=CDS/"contract-inventory-durable-bundle.json"
        summary["fixtures"]["inventory_bundle"]=digest(bundle)
        linked=ok("inventory actual link","link",bundle)["graph"];summary["inventory_reachable_defs"]=len(linked["defs"])
        initial=inventory_initial();req=inventory_requests(500);expected=inventory_oracle(initial,req)
        args={"state":initial,"requests":req}
        result=ok("inventory 500 transitions actual VM","run",bundle,"--args",json.dumps(args))
        assert result["value"]==expected
        summary["inventory_vm"]={"operations":len(req),"steps":result["steps"],"status_counts":dict(collections.Counter(x["reason"] for x in expected["results"])),"final":expected["state"]["items"]}
        inv_elf=d/"inventory-elf";ok("inventory multi-package AOT compile","compile",bundle,inv_elf,"--source-root",FROZEN)
        out=cmd("inventory 500 transitions actual ELF",inv_elf,json.dumps(args))
        assert out["value"]==expected
        summary["inventory_aot"]={"operations":len(req),"sha256":digest(inv_elf),"steps":out["steps"]}
        # Reject references to non-exported implementation and missing version.
        broken=deepcopy(inventory_bundle());broken["packages"][0]["modules"]["application"]["defs"]["Batch"]["body"][2]["body"][0]["value"]["target"]["def"]="Find"
        bad=write(d/"private-call.json",broken)
        r=cmd("private package access denied",BIN,"link",bad,expected=1);assert r["ok"] is False
        broken=deepcopy(inventory_bundle());broken["packages"][0]["modules"]["application"]["defs"]["Batch"]["body"][2]["body"][0]["value"]["target"]["version"]="987"
        r=cmd("unavailable package version denied",BIN,"link",write(d/"missing-version.json",broken),expected=1);assert r["ok"] is False

        # Actual local journal (separate provider journal receives no external
        # requests); 500 business transitions across SIGKILL at step 250.
        durable=ok("durable inventory link","link",durable_bundle)["graph"]
        summary["durable_reachable_defs"]=len(durable["defs"])
        journal,service=d/"inventory-journal.db",d/"independent-provider.db"
        init=[{"op":"publish","graph":durable},{"op":"start","root":"stock-run","state":initial,"event":"inventory","payload":req[0]}]
        init += [{"op":"post","root":"stock-run","kind":"inventory","payload":r,"at":i,"event_id":f"req-{i}"} for i,r in enumerate(req[1:],1)]
        init += [{"op":"post","root":"stock-run","kind":"finish","payload":None,"at":len(req),"event_id":"close"}]
        wa=[WORKER,"--journal",journal,"--service",service,"--budget","1000000"]
        cmd("inventory persistent initial commit",*wa,input=json.dumps(init))
        cmd("inventory actual process death after 250 transitions",*wa,"--until","249","--kill-after",expected=-signal.SIGKILL)
        # Independent disk observation before restart.
        with sqlite3.connect(f"file:{journal}?mode=ro",uri=True) as db:
            intermediate=json.loads(db.execute("SELECT state FROM roots WHERE id='stock-run'").fetchone()[0]);done=db.execute("SELECT COUNT(*) FROM outputs WHERE root='stock-run'").fetchone()[0]
        assert done==250 and intermediate==inventory_oracle(initial,req[:250])["state"]
        cmd("inventory restart continuation",*wa,"--until",str(len(req)))
        r=cmd("inventory final persistent report",*wa,input=json.dumps([{"op":"report","root":"stock-run"},{"op":"provider"}]))["results"]
        assert r[0]["root"]["state"] is None and r[0]["root"]["reconcile"]==expected["state"]
        assert [x["value"] for x in r[0]["outputs"]]==expected["results"]
        with sqlite3.connect(f"file:{service}?mode=ro",uri=True) as db:assert db.execute("SELECT COUNT(*) FROM effects").fetchone()[0]==0
        summary["inventory_durable"]={"operations":500,"pre_kill":done,"post_restart":250,"external_effects":0,"root_closed":True}

        # Baseline limitations: generic host ABI not arbitrary code or custom
        # raw pointers, C++ converter rejects side-effect/unknown signatures.
        rules=FROZEN/"examples/foreign_sdk_rules.json";example=FROZEN/"examples/foreign_sdk_bundle.json"
        for i,body in enumerate(("app(a++,7,c);","app(a,7,c,8);","unregistered(a,7,c);")):
            path=d/f"foreign-bad-{i}.txt";path.write_text(body)
            cmd("compatibility source reject "+body,sys.executable,FROZEN/"experiments/foreign_call.py",path,"--bundle",example,"--sdk",rules,"--variables",'{"a":"i64","c":"i64"}',"--output",d/f"bad-out-{i}.json",expected=1)
            assert not (d/f"bad-out-{i}.json").exists()
        summary["compatibility_rejections"]=3
    summary["elapsed_seconds"]=round(time.monotonic()-t0,6);summary["passed"]=True
    return summary
if __name__=="__main__":
    try:
        summary=main();(OUT/"contract-v11-baseline-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
        print(json.dumps(summary,ensure_ascii=False,indent=2))
    finally:
        (OUT/"contract-v11-baseline-raw.jsonl").write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in log))
