"""Independent Wave2 rank-1 generics/multi-exit/resource actual compiler gate.

First --descriptors-only tests the real Stage1 artifact without C++ linking.
Full gate compares Stage1/Stage2 complete descriptors and executes one ELF
per pair-identical product, using generic builder sequentially. No seed
source lowering or pre-generated target IR in the target compile path.
"""
import argparse,hashlib,json,os,pathlib,shutil,subprocess,tempfile,time,sys
from copy import deepcopy
from contract_wave2_fixtures import *
ROOT=pathlib.Path(__file__).resolve().parents[1];OUT=ROOT/"stage2-evidence"
PROOF=OUT/"master-sync-wave2-proof"
SCAN=ROOT.parent/"bind-vr-frozen-1241/examples/legacy_scan.json"
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def save(p,x):p.write_bytes(canon(x));return p
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def sha_obj(x):return hashlib.sha256(canon(x)).hexdigest()
def audit(path):
    assert path.read_bytes()[:4]==b"\x7fELF"
    syms=subprocess.check_output(["nm","-C",str(path)],text=True)
    assert "bind_selfhost_fn_" in syms and not any(x in syms for x in ("bind::lower(","bind::link_bundle(","bind::VM::call("))
    dynamic=subprocess.check_output(["nm","-D",str(path)],text=True)
    assert not any(" U "+x+"@" in dynamic for x in ("execve","execv","execvp","system","popen","posix_spawn","fork"))
    return {"sha256":sha(path),"bytes":path.stat().st_size,"generated_native_functions":True,"old_lower_or_VM_symbols":False}
def sources():
    scan=json.loads(SCAN.read_text());changed=deepcopy(scan)
    node=changed
    target=["defs","Scan","body",1,"body",3,"body",2,"else",0,"else"]
    for k in target:node=node[k]
    assert node[0]["op"]=="end" and node[0]["reason"]=="error"
    node[0]={"op":"end","reason":"ok","value":C("from-handler")}
    # Source compiler uses direct rank1 generics, not closure/async yet.
    return {
      "generic-parametric":generic_parametric_graph(),
      "generic-dynamic":generic_dynamic_graph(),
      "scan-original":scan,
      "scan-handler-edited":changed,
      "generic-projection-small":generic_projection_graph(4,3),
      "generic-conflict":generic_graph(True),
      "large-type":large_type_graph(),
      "generic-expansion":generic_projection_graph(),
      "unsupported-closure":closure_graph(),
      "unsupported-async":graph("m",{"m":FN({},"any",[{"op":"wait","event":"x","target":"r","timeout":C(1)},E(R("r"))])}),
    }

def read_product(r):return r["value"] if "value" in r else r
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--stage1",type=pathlib.Path,default=PROOF/"stage1/compiler")
    p.add_argument("--stage2",type=pathlib.Path,default=PROOF/"stage2/compiler")
    p.add_argument("--descriptors-only",action="store_true")
    p.add_argument("--budget",type=int,default=1_000_000_000)
    a=p.parse_args()
    log=[];summary={"kind":"actual native Wave2 compiler independent gate","mode":"Stage1 descriptors only" if a.descriptors_only else "actual Stage1/2 descriptors plus actual target ELF", "passed":False}
    raw_name="contract-wave2-stage1-raw.jsonl" if a.descriptors_only else "contract-wave2-gate-raw.jsonl"
    summary_name="contract-wave2-stage1-summary.json" if a.descriptors_only else "contract-wave2-gate-summary.json"
    def run(label,argv,cwd,expected=0,isolate=False):
        env=dict(os.environ)
        if isolate:env["PATH"]="/nonexistent";env.pop("LD_PRELOAD",None);env.pop("PYTHONPATH",None)
        t=time.monotonic();r=subprocess.run(list(map(str,argv)),cwd=cwd,text=True,capture_output=True,timeout=240,env=env)
        log.append({"label":label,"cwd":str(cwd),"exit":r.returncode,"stdout":r.stdout,"stderr":r.stderr,"seconds":round(time.monotonic()-t,6)})
        if r.returncode!=expected:raise AssertionError(f"{label}: exit {r.returncode} != {expected}; {r.stdout[:1200]} {r.stderr[:1200]}")
        return json.loads(r.stdout)
    try:
        # We explicitly avoid the nearly full /tmp filesystem. New empty
        # workspace dirs, automatically cleaned, independent of tooling proof.
        with tempfile.TemporaryDirectory(prefix=".contract-wave2-",dir=ROOT) as tmp:
            root=pathlib.Path(tmp);indices=1 if a.descriptors_only else 2;dirs=[];compilers=[]
            for i,artifact in enumerate([a.stage1,a.stage2][:indices]):
                d=root/f"stage{i+1}";d.mkdir();assert not list(d.iterdir())
                cp=d/"compiler";shutil.copy2(artifact.resolve(),cp)
                dirs.append(d);compilers.append(cp)
            summary["compilers"]=[audit(cp) for cp in compilers]
            summary["original_scan_sha256"]=sha(SCAN)
            data=sources()
            positive=("generic-parametric","generic-dynamic","scan-original","scan-handler-edited","generic-projection-small")
            negative={"generic-conflict":"E_TYPE","large-type":"E_RESOURCE","generic-expansion":"E_RESOURCE",
                      "unsupported-closure":"E_UNSUPPORTED","unsupported-async":"E_UNSUPPORTED"}
            products={};summary["positive"]={};summary["negative"]={}
            for name,g in data.items():
                outputs=[]
                for i,(cp,d) in enumerate(zip(compilers,dirs)):
                    path=save(d/(name+"-source.json"),{"source":g})
                    v=read_product(run(f"stage{i+1} compile original {name}",[cp,"--args-file",path,"--budget",str(a.budget)],d,isolate=True))
                    outputs.append(v)
                if len(outputs)==2:assert canon(outputs[0])==canon(outputs[1]),(name,"Stage1/2 product mismatch")
                v=outputs[0]
                if name in positive:
                    if not (v.get("ok") is True and v.get("kind")=="cpp"):
                        summary["positive"][name]={"passed":False,"diagnostic":v}
                    else:
                        products[name]=v
                        summary["positive"][name]={"passed":True,"descriptor_sha256":sha_obj(v),"generated_source_sha256":hashlib.sha256(v["source"].encode()).hexdigest(),"pair_identical":len(outputs)==2}
                else:
                    expected=negative[name]
                    summary["negative"][name]={"passed":v.get("ok") is False and v.get("code")==expected,"expected":expected,"actual":v}
            budget=[]
            for i,(cp,d) in enumerate(zip(compilers,dirs)):
                r=run(f"stage{i+1} compiler budget",[cp,"--args-file",d/"generic-parametric-source.json","--budget","10"],d,expected=1,isolate=True)
                budget.append({"code":r.get("code"),"steps":r.get("steps")});assert r["code"]=="E_BUDGET"
            summary["compiler_budget"]=budget
            summary["descriptor_gate_passed"]=all(v["passed"] for v in summary["positive"].values()) and all(v["passed"] for v in summary["negative"].values())
            # Preserve exact actual successful products, so a later reversible
            # toolchain failure can be resumed without translating again.
            if a.descriptors_only:
                out_dir=OUT/"contract-wave2-stage1-products";out_dir.mkdir(exist_ok=True)
                for name,value in products.items():save(out_dir/(name+".json"),value)
                summary["passed"]=summary["descriptor_gate_passed"]
                return summary
            # Build once per pair-identical descriptor. This is actual C++
            # generation from both compiler products, not two redundant native
            # links. The link tool sees descriptor only, never source JSON.
            summary["target_execution"]={}
            for name in positive:
                if name not in products:continue
                d=root/"target-build";d.mkdir(exist_ok=True)
                descriptor=save(d/(name+"-descriptor.json"),products[name]);elf=d/(name+".elf")
                receipt=run(name+" exact descriptor generic link",[sys.executable,ROOT/"experiments/build_generated.py",descriptor,elf,"--runtime-root",ROOT],d)
                info=audit(elf);assert receipt["generated_source_sha256"]==summary["positive"][name]["generated_source_sha256"]
                count=0
                def target(label,args,want,error=None,budget=None):
                    nonlocal count
                    p=save(d/"target-args.json",args)
                    argv=[elf,"--args-file",p]+(["--budget",str(budget)] if budget is not None else [])
                    r=run(name+" "+label,argv,d,expected=1 if error else 0,isolate=True)
                    if error:assert r["code"]==error,(label,r)
                    else:assert r["value"]==want,(label,r,want)
                    count+=1
                if name=="generic-parametric":
                    for i,inp in enumerate(generic_parametric_inputs()):target("case "+str(i),inp,generic_parametric_oracle(inp))
                elif name=="generic-dynamic":
                    target("i64 selected",{"input":25,"flag":False},25)
                    target("i64 not selected",{"input":25,"flag":True},17)
                    target("text mismatch",{"input":"bad","flag":False},None,"E_TYPE")
                    target("bool mismatch even if other branch selected",{"input":True,"flag":True},None,"E_TYPE")
                elif name=="scan-original":
                    for i,rows in enumerate(scan_inputs()):target("scan "+str(i),{"input":rows},scan_oracle(rows))
                    target("1000 scan cutoff",{"input":[["more"]*1000]},None,"E_BUDGET",20)
                    target("fresh independent scan after exhausted prior run",{"input":[["found"]]},{"reason":"ok","value":"found"})
                elif name=="scan-handler-edited":
                    target("modified fault handler",{"input":[[{"fault":"bad cell"}]]},{"reason":"ok","value":"from-handler"})
                    target("unchanged hit",{"input":[["found"]]},{"reason":"ok","value":"found"})
                elif name=="generic-projection-small":
                    x={f"f{i:04}":i*3-2 for i in range(4)}
                    target("nested generic record",{"x":x},{f"c{i:02}":x for i in range(3)})
                summary["target_execution"][name]={"cases":count,"artifact":info}
                # Remove only owned generated proof ELF/descriptor after each
                # verified result, keeping original log/receipt hashes. Avoid
                # consuming disk alongside large master builds.
                elf.unlink();descriptor.unlink()
            summary["passed"]=summary["descriptor_gate_passed"] and len(summary["target_execution"])==len(positive)
            return summary
    finally:
        (OUT/summary_name).write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
        (OUT/raw_name).write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in log))
if __name__=="__main__":
    s=main();print(json.dumps(s,ensure_ascii=False,indent=2));raise SystemExit(0 if s["passed"] else 1)
