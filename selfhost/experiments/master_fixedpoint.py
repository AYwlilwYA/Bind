"""Actual multi-definition Bind compiler fixed point and causal rule mutation.

Stages use the assembled ordinary Bind master graph (check -> lower ->
codegen). Only stage0 runs it on the seed interpreter. Thereafter independent
ELFs consume source graph JSON, return their generated C++ descriptor, and the
generic local builder links fixed runtime support. No Python program here
evaluates, checks or lowers a target graph.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
MASTER=ROOT/"compiler/master.json"
BUILDER=ROOT/"experiments/build_generated.py"
SEED=ROOT/"build/bind"
BUDGET="1000000000"

def sha(data):return hashlib.sha256(data).hexdigest()
def file_sha(path):return sha(path.read_bytes())
def write(path,obj):
    with path.open("x",encoding="utf-8") as f:json.dump(obj,f,ensure_ascii=False,sort_keys=True,separators=(",",":"));f.write("\n")
def stage_dir(path):
    path.mkdir();assert not any(path.iterdir()),path
    return path
def descriptor(path):
    envelope=json.loads(path.read_text())
    assert envelope["ok"] is True,envelope
    value=envelope["value"]
    assert value["ok"] is True and value["kind"]=="cpp" and value["runtime"]=="bind-selfhost-cpp-v1",value
    assert isinstance(value["source"],str)
    return value
def run(argv,stdout,cwd,expect=0,timeout=360):
    t=time.monotonic()
    with stdout.open("x",encoding="utf-8") as out,stdout.with_suffix(stdout.suffix+".stderr").open("x",encoding="utf-8") as err:
        proc=subprocess.run(list(map(str,argv)),cwd=cwd,stdout=out,stderr=err,timeout=timeout)
    if proc.returncode!=expect:
        raise RuntimeError(f"unexpected process exit {proc.returncode} expected {expect}: {argv[0]}\n{stdout.read_text()[-1800:]}\n{stdout.with_suffix(stdout.suffix+'.stderr').read_text()[-1800:]}")
    return {"returncode":proc.returncode,"wall_seconds":time.monotonic()-t}
def build(envelope,directory):
    exe=directory/"compiler"
    receipt=directory/"build.json"
    timing=run([sys.executable,BUILDER,envelope,exe,"--timeout",360],receipt,directory)
    assert exe.read_bytes()[:4]==b"\x7fELF"
    value=json.loads(receipt.read_text());assert value["ok"] and value["artifact_sha256"]==file_sha(exe)
    assert value["generated_source_sha256"]==sha(descriptor(envelope)["source"].encode())
    return exe,{"receipt":value,"timing":timing}
def compile_by(exe,args,output,cwd):
    timings=run([exe,"--args-file",args,BUDGET],output,cwd)
    val=descriptor(output)
    return val,{"source_sha256":sha(val["source"].encode()),"artifact_bytes":len(val["source"].encode()),**timings}
def primitive_uses(value,name):
    """Audit source syntax only, not evaluating any graph or compiling it."""
    if isinstance(value,dict):
        if value.get("op")=="const":return 0
        return int(value.get("op")=="prim" and value.get("name")==name)+sum(primitive_uses(x,name) for x in value.values())
    if isinstance(value,list):return sum(primitive_uses(x,name) for x in value)
    return 0
def mutation(original):
    changed=copy.deepcopy(original)
    # Intentional compiler-rule negative: replace the entire explicit
    # int_add alias entry in the *lowerer source* primitive mapping table.
    # No target graph is consulted; source programs containing that alias
    # will now lower systematically to subtraction. The compiler itself
    # does not execute the alias, enabling a stable different fixed point.
    matches=[]
    for s in changed["defs"]["lower.expr"]["body"]:
        # catalog lives under the "prim" branch, find bind recursively.
        def walk(x):
            if isinstance(x,dict):
                if x.get("op")=="bind" and x.get("target")=="catalog":
                    value=x.get("value",{})
                    if value.get("op")=="const" and "int_add" in value["value"]:matches.append(value["value"])
                if x.get("op")=="const":return
                for v in x.values():walk(v)
            elif isinstance(x,list):
                for v in x:walk(v)
        walk(s)
    assert len(matches)==1
    table=matches[0];old=copy.deepcopy(table["int_add"])
    new=copy.deepcopy(table["sub"])
    assert old=={"arity":2,"index":0,"name":"add"} and new=={"arity":2,"index":1,"name":"sub"}
    table["int_add"]=new
    assert primitive_uses(original,"int_add")==primitive_uses(changed,"int_add")==0
    return changed,{"old_mapping":old,"new_mapping":new,"actual_alias_uses_in_compiler_source":0}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--resume-stage1",action="store_true",help="resume an already built conscious stage1 proof with exact validated receipt and empty stage2")
    args=p.parse_args();out=args.output.resolve()
    original=json.loads(MASTER.read_text())
    summary={"complete":False,"master_source_sha256":file_sha(MASTER),"definition_count":len(original["defs"]),
             "stage0_seed_sha256":file_sha(SEED)}
    if not args.resume_stage1:
        out.mkdir(parents=True,exist_ok=False)
    elif not out.is_dir():raise FileNotFoundError(out)
    def save():(out/"result.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n")
    try:
        master_args=out/"master-args.json";seed_product=out/"stage0-envelope.json"
        if args.resume_stage1:
            assert json.loads(master_args.read_text())=={"source":original}
            s1=out/"stage1";s2=out/"stage2";assert not any(s2.iterdir())
            seed=descriptor(seed_product)
            compiler1=s1/"compiler"
            receipt=json.loads((s1/"build.json").read_text())
            assert receipt["artifact_sha256"]==file_sha(compiler1)
            assert receipt["generated_source_sha256"]==sha(seed["source"].encode())
            summary["stage1_build"]={"receipt":receipt,"resume":True}
        else:
            write(master_args,{"source":original})
            s1=stage_dir(out/"stage1");s2=stage_dir(out/"stage2")
            summary["stage0"]=run([SEED,"run",MASTER,"--args-file",master_args,"--budget",BUDGET],seed_product,out)
            seed=descriptor(seed_product)
            compiler1,summary["stage1_build"]=build(seed_product,s1)
        summary["seed_product_source_sha256"]=sha(seed["source"].encode());save()
        stage1_product=s1/"stage1-generated.json"
        d1,summary["stage1_execution"]=compile_by(compiler1,master_args,stage1_product,s1)
        assert d1==seed,"stage1 product disagrees with Bind compiler on seed"
        compiler2,summary["stage2_build"]=build(stage1_product,s2);save()
        stage2_product=s2/"stage2-generated.json"
        d2,summary["stage2_execution"]=compile_by(compiler2,master_args,stage2_product,s2)
        assert d2==d1,"stage2/compiler self fixed point mismatch"
        summary["fixedpoint"]={"descriptors_identical":True,"generated_cpp_sha256":sha(d2["source"].encode()),"elf_bytes_identical":file_sha(compiler1)==file_sha(compiler2),
            "stage1_elf_sha256":file_sha(compiler1),"stage2_elf_sha256":file_sha(compiler2),
            "source_graph_sha256":file_sha(MASTER),"new_directories":True};save()
        # An unrelated source target exercises the specific compiler rule
        # without changing its authored graph. Both compilers must execute it.
        held={"schema":1,"entry":"run","defs":{"run":{"params":{"a":"i64","b":"i64"},"returns":"i64",
              "body":[{"op":"end","value":{"op":"prim","name":"int_add","args":[{"op":"ref","id":"a"},{"op":"ref","id":"b"}]}}]}}}
        heldargs=out/"heldout-args.json";write(heldargs,{"source":held})
        baseline_dir=stage_dir(out/"baseline-heldout")
        base_product=baseline_dir/"descriptor.json"
        ds,summary["heldout_base_compile"]=compile_by(compiler2,heldargs,base_product,baseline_dir)
        normal,summary["heldout_base_build"]=build(base_product,baseline_dir)
        normal_result=baseline_dir/"result.json";run([normal,'{"a":19,"b":7}'],normal_result,baseline_dir)
        assert json.loads(normal_result.read_text())["value"]==26
        # Baseline compiler executes its own source with one rule edited.
        mutated,rule=mutation(original)
        mutantgraph=out/"mutant-master.json";write(mutantgraph,mutated)
        mutantargs=out/"mutant-args.json";write(mutantargs,{"source":mutated})
        m1=stage_dir(out/"mutant-stage1");m2=stage_dir(out/"mutant-stage2")
        m0_product=m1/"seed-mutant-generated.json"
        md0,summary["mutant_stage1_execution"]=compile_by(compiler2,mutantargs,m0_product,m1)
        assert md0["source"]!=d2["source"],"rule edit did not change compiler"
        m1exe,summary["mutant_stage1_build"]=build(m0_product,m1);save()
        m1_product=m1/"mutant-stage1-generated.json"
        md1,summary["mutant_self_execution"]=compile_by(m1exe,mutantargs,m1_product,m1)
        assert md1==md0,"rule mutation did not reach new fixed point"
        m2exe,summary["mutant_stage2_build"]=build(m1_product,m2);save()
        m2_product=m2/"mutant-stage2-generated.json"
        md2,summary["mutant_stage2_execution"]=compile_by(m2exe,mutantargs,m2_product,m2)
        assert md2==md1,"mutant stage2 not fixed point"
        mutant_held_dir=stage_dir(out/"mutant-heldout")
        held_product=mutant_held_dir/"descriptor.json"
        mheld,summary["mutant_heldout_compile"]=compile_by(m2exe,heldargs,held_product,mutant_held_dir)
        assert mheld["source"]!=ds["source"]
        mheldexe,summary["mutant_heldout_build"]=build(held_product,mutant_held_dir)
        changed_result=mutant_held_dir/"result.json";run([mheldexe,'{"a":19,"b":7}'],changed_result,mutant_held_dir)
        assert json.loads(changed_result.read_text())["value"]==12
        summary["rule_mutation"]={**rule,"mutated_master_sha256":file_sha(mutantgraph),
            "new_fixedpoint_cpp_sha256":sha(md2["source"].encode()),"old_fixedpoint_cpp_sha256":sha(d2["source"].encode()),
            "mutant_stages_equal":True,"heldout_same_input":{"a":19,"b":7},
            "heldout_outputs":[26,12],"heldout_old_cpp_sha256":sha(ds["source"].encode()),
            "heldout_mutant_cpp_sha256":sha(mheld["source"].encode())}
        summary["complete"]=True;save();print(json.dumps(summary,indent=2,ensure_ascii=False))
    except BaseException as exc:
        summary["failure"]=repr(exc);save();raise
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    main()
