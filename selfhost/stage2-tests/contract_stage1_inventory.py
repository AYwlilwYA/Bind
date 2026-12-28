"""Entire held-out inventory compilation by actual native Bind linker ELF
and Stage1 native compiler ELF; no seed source checker/lower at target
compilation. The separate actual linker was itself built with seed so this
does not imply combined master accepts raw bundles or full Stage2 fixedpoint.
"""
import hashlib,json,os,pathlib,shutil,subprocess,tempfile,sys
from contract_fixtures import *
ROOT=pathlib.Path(__file__).resolve().parents[1];OUT=ROOT/"stage2-evidence"
STAGE=OUT/"master-proof/stage1/compiler";LINK=ROOT/".codegen-tmp/linker-generated.elf"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    log=[];summary={"kind":"actual native Bind linker and Stage1 compiler, 500 heldout inventory operations","compiler_sha256":sha(STAGE),"linker_sha256":sha(LINK)}
    def run(label,argv,cwd,isolated=False):
        env=dict(os.environ)
        if isolated:env["PATH"]="/nonexistent";env.pop("LD_PRELOAD",None)
        r=subprocess.run(list(map(str,argv)),cwd=cwd,env=env,text=True,capture_output=True,timeout=180)
        log.append({"label":label,"stdout":r.stdout,"stderr":r.stderr,"exit":r.returncode})
        assert r.returncode==0,(label,r.stdout[:1000],r.stderr[:1000])
        return json.loads(r.stdout)
    try:
        with tempfile.TemporaryDirectory(prefix="bind-stage1-inventory-") as tmp:
            d=pathlib.Path(tmp);ldir=d/"link";cdir=d/"compile";ldir.mkdir();cdir.mkdir()
            linker=ldir/"linker";compiler=cdir/"compiler";shutil.copy2(LINK,linker);shutil.copy2(STAGE,compiler)
            for p in (linker,compiler):
                syms=subprocess.check_output(["nm","-C",str(p)],text=True)
                assert "bind::lower(" not in syms and "bind::VM::call(" not in syms and "bind_selfhost_fn_" in syms
            p=ldir/"source.json";p.write_text(json.dumps({"source":inventory_bundle()},ensure_ascii=False,separators=(",",":")))
            linked=run("native Bind linker original bundle",[linker,"--args-file",p,"--budget","1000000000"],ldir,True)["value"]
            assert linked["schema"]==1 and len(linked["defs"])==10
            expected_link=next(json.loads(x["stdout"])["value"] for l in (OUT/"contract-bind-pipeline-raw.jsonl").open() if (x:=json.loads(l))["label"]=="inventory-linker")
            assert linked==expected_link # compare only, not substitute
            p=cdir/"original-linked-output.json";p.write_text(json.dumps({"source":linked},ensure_ascii=False,separators=(",",":")))
            product=run("actual Stage1 output",[compiler,"--args-file",p,"--budget","1000000000"],cdir,True)["value"]
            assert product["ok"] and product["kind"]=="cpp"
            p=cdir/"descriptor.json";p.write_text(json.dumps(product,sort_keys=True,separators=(",",":")))
            native=cdir/"target"
            receipt=run("generic linker from descriptor",[sys.executable,ROOT/"experiments/build_generated.py",p,native,"--runtime-root",ROOT],cdir)
            source=inventory_initial();requests=inventory_requests(500)
            p=cdir/"target-input.json";p.write_text(json.dumps({"state":source,"requests":requests}))
            actual=run("independent 500 operations actual target",[native,"--args-file",p],cdir,True)
            assert actual["value"]==inventory_oracle(source,requests)
            summary.update({"linked_defs":len(linked["defs"]),"operations":len(requests),"steps":actual["steps"],"generated_source_sha256":receipt["generated_source_sha256"],"target_elf_sha256":sha(native),"passed":True})
    finally:
        (OUT/"contract-stage1-inventory-summary.json").write_text(json.dumps(summary,indent=2)+"\n")
        (OUT/"contract-stage1-inventory-raw.jsonl").write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in log))
    print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
