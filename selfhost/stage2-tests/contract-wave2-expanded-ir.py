"""Independent expanded IR runner (separate runtime probe binary).
Uses frozen seed IR strictly as transport control; no claim that current
Wave2 master compiler accepts closures/async/atomic/FFI source."""
import json,pathlib,subprocess,tempfile,hashlib,copy
from contract_wave2_fixtures import *
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/"stage2-evidence";FROZEN=ROOT.parent/"bind-native-v1.1-frozen-1528"
SEED=FROZEN/"build/bind";PROBE=ROOT.parent/"bind-selfhost-v2-ir-cli-probe/build/bind"

def async_graph():
    group={"op":"spawn","group":R("g"),"target":"worker","args":[{"port":"n","value":R("i")}],"bind":"task"}
    worker=FN({"n":"i64"},"any",[
       {"op":"wait","event":"never","target":"waited","timeout":C(1)},
       {"op":"atomic","body":[B("old",P("cell_read",C("stock"))),B("written",P("cell_write",C("stock"),add(R("old"),add(R("n"),C(1)))))]},
       E(Record(n=R("n"),wait=R("waited")))])
    main=FN({},{"list":"any"},[
       B("g",P("group_new",C(2),C(8))),B("i",C(0)),WHILE(lt(R("i"),C(4)),[group,B("i",add(R("i"),C(1)))]),
       B("closed",P("group_close",R("g"))),{"op":"join","group":R("g"),"target":"rows"},E(R("rows"))])
    return graph("main",{"main":main,"worker":worker})

def main():
    summary={"kind":"expanded IR transport on isolated no-frontend runner; seed IR, NOT Wave2 source compilation","runner_sha256":hashlib.sha256(PROBE.read_bytes()).hexdigest()}
    log=[]
    def run(label,argv,cwd,expected=0):
        r=subprocess.run(list(map(str,argv)),cwd=cwd,text=True,capture_output=True,timeout=60)
        log.append({"label":label,"exit":r.returncode,"stdout":r.stdout,"stderr":r.stderr})
        assert r.returncode==expected,(label,r.stdout,r.stderr)
        return json.loads(r.stdout)
    try:
        with tempfile.TemporaryDirectory(prefix=".wave2-expanded-ir-",dir=ROOT) as tmp:
            d=pathlib.Path(tmp)
            syms=subprocess.check_output(["nm","-C",str(PROBE)],text=True)
            assert not any(k in syms for k in ["bind::lower(","bind::link_bundle(","bind::compile_aot(","bind::VersionStore::"])
            def write(label,g):
                p=d/(label+".json");p.write_text(json.dumps(g,ensure_ascii=False,separators=(",",":")));return p
            def translate(label,g):
                source=write(label+"-seed-source",g)
                ir=run(label+" frozen seed transport control",[SEED,"translate",source],d)["ir"]
                p=write(label+"-IR",ir);run(label+" expanded check-ir",[PROBE,"check-ir",p],d);return ir,p
            def execute(label,path,args,flags=(),expected=0):
                a=write(label+"-input",args)
                return run(label,[PROBE,"run-ir",path,"--args-file",a,*flags],d,expected)
            ir,path=translate("new-shared-capture",closure_graph())
            for v in [5,-8,0,73]:
                got=execute(f"closure live capture {v}",path,{"offset":v});assert got["value"]==closure_oracle(v)
            _,path=translate("new-closure-signature-mismatch",closure_signature_mismatch())
            got=execute("closure mismatch real dynamic check",path,{},expected=1)
            assert got["code"]=="E_TYPE";summary["closure"]={"live_capture_cases":4,"dynamic_mismatch":got["code"]}
            _,p=translate("new-generic-dynamic",generic_dynamic_graph())
            got=execute("expanded generic positive",p,{"input":25,"flag":False});assert got["value"]==25
            got=execute("expanded generic dynamic mismatch",p,{"input":False,"flag":True},expected=1);assert got["code"]=="E_TYPE"
            ir,p=translate("new-async-group-atomic",async_graph())
            values=execute("actual expanded group wait atomic",p,{},["--scheduler","--cells",'{"stock":0}'])
            rows=values["outcome"]["value"]
            assert len(rows)==4 and values["cells"]["stock"]==10
            for i,row in enumerate(rows):
                assert row["status"]=="returned" and row["value"]=={"n":i,"wait":{"status":"timeout","value":None}} and len(row["commits"])==1 and row["time"]==i//2+1,row
            assert values["execution"]["active"]==0
            summary["async_atomic"]={"workers":4,"committed_stock":10,"virtual_time":values["execution"]["time"],"all_worker_rows":True}
            forged=copy.deepcopy(ir)
            for f in forged["functions"]:
                f["effect_mask"]=0;f["may_pause"]=False;f["requires_atomic"]=False
            r=run("forged async/effect metadata rejected",[PROBE,"check-ir",write("forged",forged)],d,1);assert r["ok"] is False;summary["forged_effect"]=r["code"]
            raw=run("raw graph no source fallback",[PROBE,"check-ir",write("raw",async_graph())],d,1);assert raw["ok"] is False
            g=json.loads((FROZEN/"examples/native_callback.json").read_text());_,p=translate("actual-C-callback",g)
            no=execute("C callback no grant",p,{"input":17,"timeout":10},["--scheduler"],1)
            assert no["code"]=="E_FFI_DENIED"
            ok=execute("C callback real provider new input",p,{"input":17,"timeout":10},["--allow-callback","builtin-c.i64"])
            assert ok["outcome"]["value"]=={"status":"event","value":51} and ok["outcome"]["time"]==4
            summary["C_callback"]={"output":51,"virtual_time":4,"no_grant":no["code"]}
            summary["no_stage0_lower_symbols"]=True;summary["passed"]=True
    finally:
        (OUT/"contract-wave2-expanded-ir-summary.json").write_text(json.dumps(summary,indent=2)+"\n")
        (OUT/"contract-wave2-expanded-ir-raw.jsonl").write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in log))
    print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
