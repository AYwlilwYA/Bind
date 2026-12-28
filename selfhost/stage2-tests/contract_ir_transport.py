"""Independent public IR transport gate, using actual Bind lowerer output.
No seed source parser/lower is involved in these executions."""
import hashlib,json,pathlib,tempfile,subprocess
from copy import deepcopy
from contract_fixtures import *
ROOT=pathlib.Path(__file__).resolve().parents[1];OUT=ROOT/"stage2-evidence";BIN=ROOT/"build/bind"
def main():
    with (OUT/"contract-bind-pipeline-raw.jsonl").open() as f:
        ir=next(json.loads(x["stdout"])["value"] for l in f if (x:=json.loads(l))["label"]=="heldout-lowerer")
    log=[];summary={"kind":"public run-ir actual Bind-produced IR; not full compiler fixed point","binary":hashlib.sha256(BIN.read_bytes()).hexdigest()}
    with tempfile.TemporaryDirectory(prefix="bind-ir-contract-") as tmp:
        d=pathlib.Path(tmp);path=d/"checked.json";argfile=d/"args.json"
        def save(x):path.write_text(json.dumps(x,separators=(",",":")))
        def run(label,args,expected=0):
            r=subprocess.run(list(map(str,[BIN,*args])),cwd=d,text=True,capture_output=True,timeout=100)
            log.append({"label":label,"exit":r.returncode,"stdout":r.stdout,"stderr":r.stderr})
            assert r.returncode==expected,(label,r.stdout,r.stderr)
            return json.loads(r.stdout)
        save(ir)
        for i,args in enumerate(heldout_inputs()):
            argfile.write_text(json.dumps(args))
            v=run("actual own IR "+str(i),["run-ir",path,"--args-file",argfile])
            assert v["value"]==heldout_oracle(args)
        summary["actual_cases"]=len(list(heldout_inputs()))
        argfile.write_text(json.dumps(list(heldout_inputs())[1]))
        fidx=ir["entry"]
        jump=next(i for i,c in enumerate(ir["functions"][fidx]["code"]) if c["op"]=="jump_false")
        call_i=next(i for i,c in enumerate(ir["functions"][fidx]["code"]) if c["op"]=="call" and len(c.get("edges",[]))>1)
        mutants=[]
        def change(name,edit,code):
            x=deepcopy(ir);edit(x);mutants.append((name,x,code))
        change("forged_entry",lambda x:x.update(entry=len(x["functions"])),"E_IR")
        change("forged_pc",lambda x:x["functions"][0]["code"][0].update(pc=99),"E_IR")
        change("bad_local_slot",lambda x:x["functions"][0]["code"][0].update(a=99999),"E_IR")
        change("uninitialized_local",lambda x:(x["functions"][0]["locals"].append("ghost"),x["functions"][0]["code"][0].update(a=3)),"E_IR")
        change("stack_underflow",lambda x:x["functions"][0]["code"][0].update(op="pop",a=0,b=0),"E_IR")
        change("bad_branch",lambda x:x["functions"][fidx]["code"][jump].update(a=999999),"E_IR")
        change("duplicate_edges",lambda x:x["functions"][fidx]["code"][call_i]["edges"].__setitem__(0,x["functions"][fidx]["code"][call_i]["edges"][1]),"E_IR")
        change("unknown_opcode",lambda x:x["functions"][0]["code"][0].update(op="compute_everything"),"E_IR")
        change("forged_effect",lambda x:x["functions"][0].update(effect_mask=64),"E_UNSUPPORTED")
        change("forged_foreign_call",lambda x:x["functions"][0]["code"][0].update(op="foreign_call"),"E_UNSUPPORTED")
        change("undeclared_host_import",lambda x:x["imports"].append({"id":"raw","package":"raw","operation":"ptr"}),"E_UNSUPPORTED")
        results={}
        for name,mutant,code in mutants:
            save(mutant);r=run(name,["run-ir",path,"--args-file",argfile],1)
            assert r["ok"] is False and r["code"]==code,(name,r)
            results[name]=code
        summary["negative_controls"]=results;summary["passed"]=True
    (OUT/"contract-ir-transport-summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    (OUT/"contract-ir-transport-raw.jsonl").write_text("".join(json.dumps(x)+"\n" for x in log))
    print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
