"""Actual source→Bind checker/linker/lowerer→Bind codegen ELF→new ELF.
Compiler components execute on seed native VM, except actual frozen native
Bind codegen artifact. Seed lowerer used only for independent IR comparison,
not as input to generator. Not a combined compiler Stage1/2 fixed point.
"""
import hashlib,json,os,pathlib,shutil,subprocess,tempfile,time
from copy import deepcopy
from contract_fixtures import *
ROOT=pathlib.Path(__file__).resolve().parents[1];OUT=ROOT/"stage2-evidence"
SEED=pathlib.Path(os.environ.get("BIND_CONTRACT_SEED",ROOT.parent/"bind-selfhost-v2-contract-seed"))
BIN=SEED/"build/bind";GEN=ROOT/".codegen-tmp/final-codegen.elf"
def save(path,x):path.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")));return path
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    log=[];summary={"kind":"Bind component end-to-end source pipeline, not combined Stage1/2 selfhost","seed_runtime":sha(BIN),"codegen_elf":sha(GEN)}
    def run(label,argv,cwd,expected=0):
        t=time.monotonic();r=subprocess.run(list(map(str,argv)),cwd=cwd,text=True,capture_output=True,timeout=240)
        log.append({"label":label,"exit":r.returncode,"stdout":r.stdout,"stderr":r.stderr,"seconds":round(time.monotonic()-t,6)})
        if r.returncode!=expected:raise AssertionError(f"{label}: {r.stdout[:1200]} {r.stderr[:1200]}")
        return json.loads(r.stdout)
    try:
        with tempfile.TemporaryDirectory(prefix="bind-owned-pipeline-") as tmp:
            d=pathlib.Path(tmp)
            components={}
            for name in ("checker","lowerer","linker"):
                path=d/(name+".json");shutil.copyfile(ROOT/"compiler"/(name+".json"),path);components[name]=path
            summary["component_hashes"]={k:sha(v) for k,v in components.items()}
            gen=d/"actual-codegen";shutil.copy2(GEN,gen)
            def component(name,g,label,path=None):
                source=save(d/(label+"-original-input.json"),{"source":g})
                # Only compile/execute the Bind compiler component itself via
                # seed; the original input arrives as ordinary source data.
                r=run(label,[BIN,"run",path or components[name],"--args-file",source,"--budget","500000000"],d)
                return r["value"]
            def generate(ir,label):
                assert "functions" in ir and ir["schema"]==1
                args=save(d/(label+"-own-ir-input.json"),{"ir":ir})
                product=run(label+"-actual-Bind-codegen",[gen,"--args-file",args,"--budget","500000000"],d)["value"]
                assert product["ok"] and product["kind"]=="cpp",product
                source=d/(label+".cpp");source.write_text(product["source"])
                elf=d/(label+".elf")
                # Generic linker/compile exact descriptor C++, no seed graph
                # translator, no source graph input passed to compiler driver.
                r=subprocess.run(["g++","-std=c++20","-O2","-pthread","-I"+str(SEED/"include"),str(source),
                    *[str(SEED/"build"/obj) for obj in ("value_ops.o","heap.o","json.o")],"-o",str(elf)],cwd=d,text=True,capture_output=True,timeout=180)
                log.append({"label":label+"-generic-C++-link","exit":r.returncode,"stdout":r.stdout,"stderr":r.stderr})
                assert r.returncode==0,r.stderr[:1200]
                symbols=subprocess.check_output(["nm","-C",str(elf)],text=True)
                assert "bind_selfhost_fn_" in symbols and "bind::lower(" not in symbols and "bind::VM::call(" not in symbols
                return elf,{"source_cpp_sha256":sha(source),"elf_sha256":sha(elf),"own_ir_sha256":sha(args)}
            def target(elf,args,label):
                p=save(d/(label+"-target-input.json"),args)
                return run(label,[elf,"--args-file",p],d)["value"]
            # Heldout: actual own checker and own lowerer consume original source.
            raw=heldout();assert component("checker",raw,"heldout-checker")["ok"]
            own_ir=component("lowerer",raw,"heldout-lowerer")
            seed_oracle=run("heldout independent oracle",[BIN,"translate",save(d/"heldout-seed-comparison.json",raw)],d)["ir"]
            assert own_ir==seed_oracle
            native,evidence=generate(own_ir,"heldout-owned")
            for i,inp in enumerate(heldout_inputs()):assert target(native,inp,f"heldout-{i}")==heldout_oracle(inp)
            summary["heldout"]={"seed_ir_exact":True,"actual_cases":32,**evidence}
            # Multi-package business: own linker output is passed directly
            # into own checker and lowerer, never replaced with seed output.
            raw=inventory_bundle();linked=component("linker",raw,"inventory-linker")
            seed_link=run("inventory independent linker oracle",[BIN,"link",save(d/"inventory-seed-comparison.json",raw)],d)["graph"]
            assert linked==seed_link and component("checker",linked,"inventory-checker")["ok"]
            own_ir=component("lowerer",linked,"inventory-lowerer")
            seed_oracle=run("inventory independent IR oracle",[BIN,"translate",d/"inventory-seed-comparison.json"],d)["ir"]
            assert own_ir==seed_oracle
            native,evidence=generate(own_ir,"inventory-owned")
            inp={"state":inventory_initial(),"requests":inventory_requests()}
            assert target(native,inp,"inventory-500")==inventory_oracle(inp["state"],inp["requests"])
            summary["inventory"]={"seed_link_exact":True,"seed_ir_exact":True,"actual_operations":len(inp["requests"]),**evidence}
            # A real edit to compiler source itself. Only the lowerer's
            # stable primitive mapping table is changed, not input graph or
            # handwritten/native target program. The changed lowerer emits a
            # different program and actual native output.
            probe=graph("rule.probe",{"rule.probe":FN({},"i64",[E(P("sub",C(19),C(7)))])})
            original=component("lowerer",probe,"rule-original")
            lowerer=json.loads(components["lowerer"].read_text())
            table=lowerer["defs"]["lower.expr"]["body"][8]["body"][3]["value"]["value"]
            assert table["sub"]["name"]=="sub" and table["add"]["name"]=="add"
            old=deepcopy(table["sub"]);table["sub"]=deepcopy(table["add"])
            modified=save(d/"lowerer-rule-edited.json",lowerer)
            altered=component("lowerer",probe,"rule-mutated",modified)
            assert altered!=original
            elf1,_=generate(original,"rule-baseline")
            elf2,_=generate(altered,"rule-edited")
            result1=target(elf1,{},"rule-baseline-result");result2=target(elf2,{},"rule-edited-result")
            assert (result1,result2)==(12,26),(result1,result2)
            summary["compiler_rule_mutation"]={"old_mapping":old,"new_mapping":table["sub"],"original_compiler_source_sha256":sha(components["lowerer"]),"modified_compiler_source_sha256":sha(modified),
                "input_same":True,"outputs":[result1,result2],"scope":"actual Bind lowerer source edit via seed runtime; modified whole compiler Stage1/2 fixed point not yet tested"}
            summary["passed"]=True
    finally:
        (OUT/"contract-bind-pipeline-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
        (OUT/"contract-bind-pipeline-raw.jsonl").write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in log))
    print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
