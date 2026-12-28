"""Isolated wave2 direct rank1/multi-exit/resource-gated self-hosting gate.

The earlier *actual* wave1 Stage2 ELF compiles the wave2 master graph; thereafter
the new compiler itself generates its own next executable. The earlier product
may differ (changed codegen rules); the new compiler's two emitted descriptors
must be identical. This is not a full V1.1 async/closure/effect support claim.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from master_fixedpoint import ROOT, BUILDER, sha, file_sha, write, stage_dir, descriptor, run, build

MASTER=ROOT/"compiler/wave2-drafts/master_sync_wave2.json"
PREVIOUS=ROOT/"stage2-evidence/master-proof/stage2/compiler"
BUDGET="1000000000"
REF=Path(os.environ.get("BIND_VR_REFERENCE",str(ROOT.parent/"bind-vr-frozen-1241")))

def invoke(exe,argpath,output,cwd):
    started=time.monotonic()
    env=dict(os.environ,PATH="/nonexistent")
    with output.open("x",encoding="utf-8") as out,output.with_suffix(output.suffix+".stderr").open("x",encoding="utf-8") as err:
        proc=subprocess.run([str(exe.resolve()),"--args-file",str(argpath.resolve()),BUDGET],
                            cwd=cwd,env=env,stdout=out,stderr=err,timeout=420)
    if proc.returncode:
        raise RuntimeError(f"actual compiler exit {proc.returncode}: {output.read_text()[-2000:]} {output.with_suffix(output.suffix+'.stderr').read_text()[-1000:]}")
    envelope=json.loads(output.read_text())
    assert envelope["ok"] is True,envelope
    value=envelope["value"]
    return value,{"wall_seconds":time.monotonic()-started,"actual_dispatches":envelope.get("steps"),"PATH":"nonexistent"}
def compile_graph(exe,graph,folder):
    args=folder/"source-args.json";write(args,{"source":graph})
    product=folder/"descriptor.json"
    value,timing=invoke(exe,args,product,folder)
    assert value.get("ok") is True,(folder,value)
    assert value["kind"]=="cpp" and value["runtime"]=="bind-selfhost-cpp-v1"
    target,buildinfo=build(product,folder)
    return target,{"compile":timing,"build":buildinfo,"generated_cpp_sha256":sha(value["source"].encode())}
def run_target(exe,args,output,cwd):
    started=time.monotonic()
    result=subprocess.run([str(exe.resolve()),json.dumps(args,separators=(",",":"))],cwd=cwd,env=dict(os.environ,PATH="/nonexistent"),
                          text=True,capture_output=True,timeout=120)
    if result.returncode:raise RuntimeError((result.returncode,result.stdout,result.stderr))
    row=json.loads(result.stdout);assert row["ok"]
    write(output,{"response":row,"wall_seconds":time.monotonic()-started,"PATH":"nonexistent"})
    return row["value"]

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--output",type=Path,required=True)
    a.add_argument("--resume-stage1",action="store_true");a.add_argument("--previous",type=Path,default=PREVIOUS)
    args=a.parse_args();out=args.output.resolve();previous=args.previous.resolve()
    source=json.loads(MASTER.read_text())
    summary={"complete":False,"wave2_master_source_sha256":file_sha(MASTER),"definition_count":len(source["defs"]),
             "previous_actual_wave1_stage2_elf_sha256":file_sha(previous),"scope":"direct rank1 + multi-exit + resource-gated sync pure; not closure/heap/async/import"}
    def save():(out/"result.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n")
    try:
        argfile=out/"master-args.json";prior_product=out/"wave1-compiled-wave2.json"
        if args.resume_stage1:
            assert json.loads(argfile.read_text())=={"source":source}
            s1=out/"stage1";s2=out/"stage2";assert not any(s2.iterdir())
            exe1=s1/"compiler";receipt=json.loads((s1/"build.json").read_text())
            assert receipt["artifact_sha256"]==file_sha(exe1)
            initial=descriptor(prior_product)
            assert receipt["generated_source_sha256"]==sha(initial["source"].encode())
            summary["initial_wave2_build"]=receipt
        else:
            out.mkdir(parents=True,exist_ok=False);s1=stage_dir(out/"stage1");s2=stage_dir(out/"stage2")
            write(argfile,{"source":source})
            initial,summary["prior_wave1_compiles_wave2"]=invoke(previous,argfile,prior_product,s1)
            assert initial["ok"] is True
            exe1,summary["initial_wave2_build"]=build(prior_product,s1)
        initial_source=sha(initial["source"].encode());summary["wave1_generated_wave2_cpp_sha"]=initial_source;save()
        one=s1/"wave2-self-generated.json"
        d1,summary["wave2_stage1_self_compile"]=invoke(exe1,argfile,one,s1)
        assert d1["ok"] is True,d1
        summary["new_own_cpp_sha256"]=sha(d1["source"].encode());save()
        exe2,summary["wave2_stage2_build"]=build(one,s2);save()
        two=s2/"wave2-self-generated.json"
        d2,summary["wave2_stage2_self_compile"]=invoke(exe2,argfile,two,s2)
        assert d2==d1,"wave2 new compiler did not reach its own descriptor fixedpoint"
        summary["fixedpoint"]={"new_compiler_descriptors_equal":True,"own_generated_cpp_sha256":sha(d2["source"].encode()),
          "previous_emitter_product_sha256":initial_source,"previous_vs_new_cpp_equal":initial==d1,
          "stage1_elf_sha256":file_sha(exe1),"stage2_elf_sha256":file_sha(exe2),"stage1_vs_stage2_elf_equal":file_sha(exe1)==file_sha(exe2)}
        save()
        # True direct generic instantiation and multiple exits from actual
        # compiler output, not an old native emitter.
        rank_graph=json.loads((ROOT/"stage2-evidence/lower-wave2/fixture.json").read_text())
        gd=stage_dir(out/"generic-exits");generic,summary["generic_exits"]=compile_graph(exe2,rank_graph,gd)
        for flag,num in [(True,17),(False,23)]:
            val=run_target(generic,{"ok":flag,"n":num},gd/f"case-{int(flag)}.json",gd)
            expected={"text":"generic","num":num,"what":{"reason":"accepted" if flag else "rejected","value":num if flag else -1}}
            assert val==expected,(val,expected)
        summary["generic_exits"]["actual_cases"]=2;save()
        # Full untouched original Scan source with actual native generated ELF.
        if not (REF/"examples/legacy_scan.json").is_file():raise FileNotFoundError(REF/"examples/legacy_scan.json")
        source_scan=json.loads((REF/"examples/legacy_scan.json").read_text())
        sd=stage_dir(out/"frozen-scan");scan,summary["frozen_scan"]=compile_graph(exe2,source_scan,sd)
        cases=[
           ([["more","skip",{"fault":"bad"}],[],["more","found"],{"fault":"bad"}],"ok","found"),
           ([["more",{"fault":"read failed"}]],"error",{"fault":"read failed"}),
           ([[],["more"]],"ok","not-found"),
           ([{"fault":"row read"}],"error",{"fault":"row read"})]
        for i,(rows,reason,value) in enumerate(cases):
            actual=run_target(scan,{"input":rows},sd/f"case-{i}.json",sd)
            assert actual=={"reason":reason,"value":value},actual
        summary["frozen_scan"]["actual_cases"]=len(cases)
        summary["frozen_scan"]["original_source_sha256"]=file_sha(REF/"examples/legacy_scan.json")
        save()
        # Independent resource/invalid-generic negatives: no successful C++
        # descriptor may be returned by the actual compiled compiler.
        resource={"schema":1,"entry":"main","defs":{"main":{"params":{"x":{"record":{"x"*1048576:"i64"}}},
                     "returns":"any","body":[{"op":"end","value":{"op":"ref","id":"x"}}]}}}
        invalid={"schema":1,"entry":"main","defs":{
          "same":{"type_params":["T"],"params":{"a":"T","b":"T"},"returns":"T","body":[{"op":"end","value":{"op":"ref","id":"a"}}]},
          "main":{"params":{},"returns":"any","body":[{"op":"end","value":{"op":"call","target":"same","args":[
             {"port":"a","value":{"op":"const","value":7}},{"port":"b","value":{"op":"const","value":"text"}}]}}]}}}
        for name,graph,code in [("resource",resource,"E_RESOURCE"),("bad-generic",invalid,"E_TYPE")]:
            nd=stage_dir(out/name);f=nd/"source-args.json";write(f,{"source":graph})
            val,timing=invoke(exe2,f,nd/"negative.json",nd)
            assert val.get("ok") is False and val["code"]==code and "source" not in val,val
            summary[name]={"actual_error":val,**timing}
        summary["complete"]=True;save();print(json.dumps(summary,indent=2,ensure_ascii=False))
    except BaseException as e:
        summary["failure"]=repr(e);save();raise
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    main()
