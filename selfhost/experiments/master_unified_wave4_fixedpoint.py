"""Actual package-aware dual native codegen master self-hosting gate.

Wave3's validated native Stage2 compiler builds the execution projection
from the ordinary native Bind linker's object-package output. The new
compiler rebuilds from the *original* bundle (not a host-rewritten graph)
via its own linker/checker/lowerer/codegen. Both profiles use the same
language checking/lowering authority. Native async execution uses fixed
runtime sources and explicitly host-pinned C provider objects.
"""
import argparse,json,os,subprocess,time
from pathlib import Path
import sys
from master_fixedpoint import ROOT,sha,file_sha,write,stage_dir,run
from master_sync_wave2_fixedpoint import run_target,REF

BUNDLE=ROOT/"compiler/wave4-drafts/master.bundle.json"
LINKED=ROOT/"compiler/wave4-drafts/master.linked.json"
WAVE3=ROOT/"stage2-evidence/master-sync-wave3-proof/stage2/compiler"
LINK_BOOT=ROOT/"stage2-evidence/master-unified-wave4-bootstrap"
BUILDER=ROOT/"experiments/build_generated_units.py"
LOCK=ROOT/"stage2-evidence/wave4-async-units-builder/provider-lock.json"

def descriptor(path):
    envelope=json.loads(path.read_text())
    assert envelope["ok"] is True
    value=envelope["value"]
    assert value["ok"] is True and value["kind"]=="cpp"
    assert value["runtime"] in ("bind-selfhost-cpp-v1","bind-selfhost-async-cpp-v1")
    assert isinstance(value["source"],str) and isinstance(value["units"],list)
    return value

def invoke(exe,arg,product,cwd):
    started=time.monotonic()
    with product.open("x") as out,product.with_suffix(product.suffix+".stderr").open("x") as err:
        cp=subprocess.run([str(exe.resolve()),"--args-file",str(arg.resolve()),"1000000000"],
            cwd=cwd,env=dict(os.environ,PATH="/nonexistent"),stdout=out,stderr=err,timeout=1800)
    if cp.returncode:raise RuntimeError((cp.returncode,product.read_text()[-2000:]))
    envelope=json.loads(product.read_text())
    assert envelope["ok"] is True,envelope
    return envelope["value"],{"wall_seconds":time.monotonic()-started,"actual_dispatches":envelope["steps"],"PATH":"nonexistent"}
def units_build(product,directory,exe_name="compiler",scheduled=False):
    exe=directory/exe_name;receipt=directory/"build.json"
    cmd=[sys.executable,BUILDER,product,exe,"--timeout",360,"--jobs",2]
    if scheduled:cmd.extend(["--provider-lock",LOCK])
    timing=run(cmd,receipt,directory,timeout=2400)
    r=json.loads(receipt.read_text());d=descriptor(product)
    assert r["ok"] and r["artifact_sha256"]==file_sha(exe)
    assert r["generated_source_sha256"]==sha(d["source"].encode())
    assert r["unit_source_sha256"]=={u["name"]:sha(u["source"].encode()) for u in d["units"]}
    if scheduled:
        assert r["native_only_scheduler"] and r["provider_object_sha256"]==json.loads(LOCK.read_text())["providers"]
    return exe,{"receipt":r,"timing":timing}
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--output",required=True,type=Path);a=ap.parse_args()
    # Frozen wave3 must actually pass its own whole master proof before
    # starting the next integrated compiler upgrade.
    proof=json.loads((WAVE3.parent.parent/"result.json").read_text())
    assert proof["complete"] and proof["fixedpoint"]["stage2_elf_sha256"]==file_sha(WAVE3)
    bundle=json.loads(BUNDLE.read_text());linked=json.loads(LINKED.read_text())
    linker=json.loads((LINK_BOOT/"link-envelope.json").read_text())
    assert linker["ok"] and linker["value"]==linked
    root=stage_dir(a.output.resolve());s1=stage_dir(root/"stage1");s2=stage_dir(root/"stage2")
    summary={"complete":False,"kind":"package-aware compiler with explicit sync and async native profiles",
        "source_bundle_sha256":file_sha(BUNDLE),"linked_projection_sha256":file_sha(LINKED),"defs":len(linked["defs"]),
        "previous_actual_wave3_compiler_sha256":file_sha(WAVE3),
        "actual_native_linker_dispatches":linker["steps"],
        "scope":"V1.1 core source checks, lower, sync/async native codegen and integrated package linking; host FFI capabilities remain explicit; external durability/OS-thread orchestration is runtime/SDK scope"}
    def save():(root/"result.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n")
    try:
        previous_args=root/"previous-compiler-args.json";write(previous_args,{"source":linked})
        integrated_args=root/"master-bundle-args.json";write(integrated_args,{"source":bundle,"profile":"sync"})
        bootstrap=root/"wave3-generated.json"
        d0,summary["wave3_actual_compile"]=invoke(WAVE3,previous_args,bootstrap,stage_dir(root/"previous-compiler"))
        assert d0["ok"] is True and d0["runtime"]=="bind-selfhost-cpp-v1" and len(d0["units"])==len(linked["defs"])+1,d0.get("code")
        preflight=LINK_BOOT/"preflight-wave3-stage1-descriptor.json"
        if preflight.is_file() and preflight.stat().st_size:
            assert descriptor(preflight)==d0,"different outputs from independently built Wave3 native generations"
            summary["wave3_generation_preflight_matches"]=True
        save()
        compiler1,summary["stage1_build"]=units_build(bootstrap,s1);save()
        one=s1/"master-self-generated.json"
        d1,summary["stage1_bundle_self_compile"]=invoke(compiler1,integrated_args,one,s1)
        assert d1==d0,"integrated package linker/checker/lower succeeds but descriptor drifted from wave3-built compiler"
        summary["stage1_descriptor_matches_previous_compiler"]=True;save()
        compiler2,summary["stage2_build"]=units_build(one,s2);save()
        two=s2/"master-self-generated.json"
        d2,summary["stage2_bundle_self_compile"]=invoke(compiler2,integrated_args,two,s2)
        assert d2==d1,"native dual-codegen compiler fixedpoint drift"
        summary["fixedpoint"]={"descriptors_and_every_unit_exact":True,"units":len(d2["units"]),"cpp_sha256":sha(d2["source"].encode()),
            "stage1_elf_sha256":file_sha(compiler1),"stage2_elf_sha256":file_sha(compiler2),"elf_identical":file_sha(compiler1)==file_sha(compiler2)}
        save()
        # Real untouched scheduler callback source, C object machine code,
        # separate runtime and native continuation artifact. No native VM
        # bytecode operation decoder is linked.
        fixture=ROOT/"examples/native_callback.json"
        args=stage_dir(root/"callback");f=args/"source-args.json";write(f,{"source":json.loads(fixture.read_text()),"profile":"async"})
        p=args/"descriptor.json";d,summary["actual_async_compile"]=invoke(compiler2,f,p,args)
        assert d["ok"] and d["runtime"]=="bind-selfhost-async-cpp-v1"
        target,summary["actual_async_build"]=units_build(p,args,"target",True)
        def callback(allow):
            command=[str(target),"--args",'{"input":7,"timeout":10}']
            if allow:command.extend(["--allow-callback","builtin-c.i64"])
            cp=subprocess.run(command,cwd=args,env=dict(os.environ,PATH="/nonexistent"),capture_output=True,text=True,timeout=120)
            return {"exit":cp.returncode,"body":json.loads(cp.stdout)}
        good=callback(True);bad=callback(False)
        write(args/"allowed.json",good);write(args/"denied.json",bad)
        # Exact oracle fields checked against original graph, not target
        # outputs guessed after compilation.
        assert good["body"]["ok"] and good["body"]["value"]=={"status":"event","value":21},good
        assert not bad["body"]["ok"] and bad["body"]["outcome"]["error"]["code"]=="E_FFI_DENIED",bad
        summary["actual_callback"]={"granted_value":good["body"]["value"],"denied":not bad["body"]["ok"],
            "native_callback_provider":good["body"]["callback_provider"]}
        # Sync profile cannot silently accept async work.
        neg=stage_dir(root/"sync-profile-negative");nf=neg/"source-args.json"
        write(nf,{"source":json.loads(fixture.read_text()),"profile":"sync"})
        n,timing=invoke(compiler2,nf,neg/"descriptor.json",neg)
        assert n["ok"] is False and "source" not in n,n
        summary["sync_profile_rejection"]={"error":n,**timing};save()
        # Ordinary user-owned stdlib package source through actual integrated
        # linker and native codegen. Result expected from legacy oracle.
        packages=[json.loads((ROOT/"stdlib"/x).read_text()) for x in
            ["demo.app@1.json","Bind.Std@1.json","Bind.Native@1.json","Bind.IO@1.json","Bind.Cpp@1.json"]]
        b={"schema":"bind-bundle-v1","entry":{"package":"stdlib-demo","version":"1","def":"main"},"packages":packages}
        std=stage_dir(root/"linked-stdlib");sf=std/"source-args.json";write(sf,{"source":b,"profile":"sync"})
        sp=std/"descriptor.json";sd,summary["actual_stdlib_compile"]=invoke(compiler2,sf,sp,std)
        assert sd["ok"] and sd["runtime"]=="bind-selfhost-cpp-v1"
        se,summary["actual_stdlib_build"]=units_build(sp,std,"target")
        value=run_target(se,{"x":12,"message":"你好🙂"},std/"result.json",std)
        assert len(value)==23 and value["sum"]==6 and value["part"]=="好🙂" and value["gcd"]=={"ok":True,"value":6,"error":""},value
        summary["stdlib_fields"]=len(value)
        summary["complete"]=True;save();print(json.dumps(summary,indent=2,ensure_ascii=False))
    except BaseException as exc:
        summary["failure"]=repr(exc);save();raise
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    main()
