"""Wave3 genuine sync compiler self rebuild, with compiler-emitted TUs.

Initial compiler is component-bootstrapped: actual Bind checker/lowerer IR,
independent IR-only verification and actual native units-generator. Its own
next two compiler invocations use a fully native combined master artifact,
not those seed components or source lower. Unit boundaries are authored by
the Bind compiler, never parsed/split by this driver.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from master_fixedpoint import ROOT,sha,file_sha,write,stage_dir,descriptor,run
from master_sync_wave2_fixedpoint import invoke,run_target,REF

MASTER=ROOT/"compiler/wave3-drafts/master_sync_units.json"
BUILDER=ROOT/"experiments/build_generated_units.py"

def units_build(product,directory):
    exe=directory/"compiler";receipt=directory/"build.json"
    timing=run([sys.executable,BUILDER,product,exe,"--timeout",360,"--jobs",2],receipt,directory,timeout=1800)
    r=json.loads(receipt.read_text());d=descriptor(product)
    assert r["ok"] and r["artifact_sha256"]==file_sha(exe)
    assert r["generated_source_sha256"]==sha(d["source"].encode())
    assert r["unit_source_sha256"]=={u["name"]:sha(u["source"].encode()) for u in d["units"]}
    return exe,{"receipt":r,"timing":timing}

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--proof-dir",required=True,type=Path,help="existing actual component bootstrap proof and newly built stage1")
    args=a.parse_args();p=args.proof_dir.resolve();s1=p/"stage1";s2=p/"stage2"
    compiler1=s1/"compiler";argfile=p/"master-args.json";seedproduct=p/"native-units-descriptor.json"
    source=json.loads(MASTER.read_text())
    assert json.loads(argfile.read_text())=={"source":source}
    assert not any(s2.iterdir())
    initial=descriptor(seedproduct)
    ir_receipt=json.loads((p/"independent-ir-verifier.json").read_text())
    assert ir_receipt["ok"] and ir_receipt["functions"]==len(source["defs"])
    r=json.loads((s1/"build.json").read_text())
    assert r["artifact_sha256"]==file_sha(compiler1) and r["generated_source_sha256"]==sha(initial["source"].encode())
    assert r["unit_source_sha256"]=={u["name"]:sha(u["source"].encode()) for u in initial["units"]}
    summary={"complete":False,"kind":"wave3 synchronous master, actual component bootstrap -> own compiler rebuild",
        "master_sha256":file_sha(MASTER),"defs":len(source["defs"]),"initial_ir_check":ir_receipt,
        "component_unit_compiler_receipt":r,"bootstrap_generated_units":len(initial["units"]),
        "scope":"synchronous closure/heap/invoke/direct generic/multi-exit, typed/effects checker; async and imports excluded"}
    def save():(p/"result.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n")
    try:
        direct=p/"wave2-direct-descriptor.json"
        if direct.is_file() and direct.stat().st_size:
            previous=descriptor(direct);summary["previous_wave2_actual_compiler_cpp_sha256"]=sha(previous["source"].encode())
        save()
        one=s1/"master-self-generated.json"
        d1,summary["stage1_self_compile"]=invoke(compiler1,argfile,one,s1)
        assert d1["ok"] is True,d1
        assert d1==initial,"component-generated units differ from actual combined self compiler"
        summary["stage1_descriptor_matches_component"]=True
        compiler2,summary["stage2_build"]=units_build(one,s2);save()
        two=s2/"master-self-generated.json"
        d2,summary["stage2_self_compile"]=invoke(compiler2,argfile,two,s2)
        assert d2==d1,"wave3 complete compiler descriptors fail self fixedpoint"
        summary["fixedpoint"]={"descriptors_and_every_unit_exact":True,"cpp_sha256":sha(d2["source"].encode()),
                               "units":len(d2["units"]),"stage1_elf_sha256":file_sha(compiler1),"stage2_elf_sha256":file_sha(compiler2),
                               "elf_identical":file_sha(compiler1)==file_sha(compiler2)}
        save()
        # Exact untouched frozen combined graph, including legacy closure,
        # generics/record/list, original Scan definitions. Artifact entry Demo
        # uses true shared-capture mutation and direct + dynamic calls.
        frozen=REF/"examples/legacy_combined.json";g=json.loads(frozen.read_text())
        held=stage_dir(p/"frozen-combined")
        target_args=held/"source-args.json";write(target_args,{"source":g})
        prod=held/"descriptor.json"
        product,summary["frozen_combined_compile"]=invoke(compiler2,target_args,prod,held)
        assert product["ok"] is True and len(product["units"])==len(g["defs"])+1
        target,summary["frozen_combined_build"]=units_build(prod,held)
        value=run_target(target,{},held/"result.json",held)
        assert value=={"before":16,"after":26},value
        summary["frozen_combined_actual_value"]=value
        summary["frozen_combined_original_source_sha256"]=file_sha(frozen);save()
        # Typed negative: one exact captured port is invalid in the
        # original copied graph, not a modified execution fixture.
        invalid=json.loads(frozen.read_text())
        def find_closure(value):
            if isinstance(value,dict):
                if value.get("op")=="closure" and value.get("captures"):return value
                if value.get("op")=="const":return None
                for item in value.values():
                    result=find_closure(item)
                    if result is not None:return result
            elif isinstance(value,list):
                for item in value:
                    result=find_closure(item)
                    if result is not None:return result
        node=find_closure(invalid);assert node is not None
        node["captures"][0]["port"]="missing_capture_port"
        nd=stage_dir(p/"bad-capture");f=nd/"source-args.json";write(f,{"source":invalid})
        val,timing=invoke(compiler2,f,nd/"negative.json",nd)
        assert val.get("ok") is False and val["code"]=="E_PORT" and "source" not in val,val
        summary["bad_capture"]={"actual_error":val,**timing}
        summary["complete"]=True;save();print(json.dumps(summary,indent=2,ensure_ascii=False))
    except BaseException as exc:
        summary["failure"]=repr(exc);save();raise
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    main()
