"""Independent component tests; explicit seed IR input to codegen.
Not Stage1/2 self-host results. No authored heldout fixture disclosed.
"""
import json,hashlib,pathlib,os,tempfile,subprocess
from copy import deepcopy
from contract_fixtures import *
ROOT=pathlib.Path(__file__).resolve().parents[1];OUT=ROOT/"stage2-evidence"
SEED=pathlib.Path(os.environ.get("BIND_CONTRACT_SEED",ROOT.parent/"bind-selfhost-v2-contract-seed"))
BIN=SEED/"build/bind";GEN=ROOT/".codegen-tmp/final-codegen.elf"
def read(p):return json.loads(p.read_text())
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,separators=(",",":")));return p
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    rec=[];summary={"kind":"component evidence, NOT selfhost; codegen receives seed-oracle IR","seed_sha256":sha(BIN),"compiler_source_sha256":{}}
    def run(label,*args,expected=0):
        x=subprocess.run(list(map(str,args)),cwd=ROOT,text=True,capture_output=True,timeout=180)
        rec.append({"label":label,"exit":x.returncode,"stdout":x.stdout,"stderr":x.stderr})
        if x.returncode!=expected:raise AssertionError(f"{label}: {x.stdout[:800]} {x.stderr[:800]}")
        return json.loads(x.stdout)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            d=pathlib.Path(tmp)
            checker=ROOT/"compiler/checker.json";linker=ROOT/"compiler/linker.json"
            for source in (checker,linker,ROOT/"compiler/codegen.json"):summary["compiler_source_sha256"][source.name]=sha(source)
            def component(path,g,label,key="source"):
                args=write(d/"component-input.json",{key:g})
                return run(label,BIN,"run",path,"--args-file",args,"--budget","500000000")["value"]
            checker_result=component(checker,read(checker),"checker actual Bind graph checks itself")
            assert checker_result.get("ok") is True
            assert component(checker,heldout(),"pure heldout initial checker").get("ok") is True
            recursive=component(checker,heldout_recursive(),"recursive multi-exit checker")
            assert recursive.get("ok") is False and recursive.get("code")=="E_UNSUPPORTED"
            illegal=heldout();illegal["defs"]["audit.batch"]["body"][4]["body"][1]["value"]["args"].pop()
            bad=component(checker,illegal,"missing stable slot checker")
            assert bad.get("ok") is False and bad.get("code")=="E_PORT",bad
            summary["checker"]={"self":checker_result,"pure_heldout":True,"multi_exit":recursive,"invalid_slot":bad}
            bundle=inventory_bundle();linked=component(linker,bundle,"Bind linker real business bundle")
            expected=run("independent seed linker oracle",BIN,"link",write(d/"inventory.json",bundle))["graph"]
            assert linked==expected
            bad_bundle=deepcopy(bundle);bad_bundle["packages"][0]["modules"]["application"]["defs"]["Batch"]["body"][2]["body"][0]["value"]["target"]["version"]="987"
            invalid=component(linker,bad_bundle,"Bind linker missing version negative")
            assert invalid.get("ok") is False,invalid
            bad_bundle=deepcopy(bundle);bad_bundle["packages"][0]["modules"]["application"]["defs"]["Batch"]["body"][2]["body"][0]["value"]["target"]["def"]="Find"
            private=component(linker,bad_bundle,"Bind linker private def negative")
            assert private.get("ok") is False,private
            summary["linker"]={"exact_seed_linker_equality":True,"reachable_defs":len(linked["defs"]),"missing_version":invalid,"private":private}
            summary["inventory_checker"]=component(checker,linked,"Bind checker real business linked graph")
            # Frozen candidate machine-code generator receives seed-generated
            # IR strictly for isolated component differential. Actual selfhost
            # gate separately prohibits this step.
            summary["codegen_binary_sha256"]=sha(GEN)
            for name,g,inputs,oracle in (("heldout",heldout(),list(heldout_inputs()),heldout_oracle),
                                         ("recursive",heldout_recursive(),recursive_inputs(),recursive_oracle)):
                ir=run(name+" seed IR oracle",BIN,"translate",write(d/(name+".json"),g))["ir"]
                args=write(d/(name+"-ir.json"),{"ir":ir})
                product=run(name+" actual frozen codegen ELF",GEN,"--args-file",args,"--budget","500000000")["value"]
                assert product["ok"] and product["kind"]=="cpp",product
                source=d/(name+".cpp");source.write_text(product["source"]);elf=d/(name+"-elf")
                # This is a generic native link of the descriptor source, not
                # old bind compile/lower. Same private seed runtime ABI objects.
                cc=subprocess.run(["g++","-std=c++20","-O2","-pthread","-I"+str(SEED/"include"),str(source),
                    *[str(SEED/"build"/obj) for obj in ("value_ops.o","heap.o","json.o")],"-o",str(elf)],capture_output=True,text=True,timeout=180)
                rec.append({"label":name+" generated compile","exit":cc.returncode,"stdout":cc.stdout,"stderr":cc.stderr})
                assert cc.returncode==0,cc.stderr[:1200]
                symbols=subprocess.check_output(["nm","-C",str(elf)],text=True)
                assert "bind_selfhost_fn_" in symbols and "bind::VM::call(" not in symbols and "bind::lower(" not in symbols
                for i,x in enumerate(inputs):
                    p=write(d/"input.json",x)
                    r=run(name+" native target "+str(i),elf,"--args-file",p)
                    assert r["value"]==oracle(x),(i,r)
                summary["codegen_"+name]={"cases":len(inputs),"sha256_generated_source":sha(source),"sha256_elf":sha(elf)}
            summary["passed"]=True
    finally:
        (OUT/"contract-component-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
        (OUT/"contract-component-raw.jsonl").write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in rec))
    print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
