"""Resume exact previously generated mutation product after /tmp exhausted.
Does not retranslate original source using seed; new compiler is built from
actual Stage2 descriptor bytes recorded before the local disk error."""
import hashlib,json,os,pathlib,shutil,subprocess,sys,tempfile,time
ROOT=pathlib.Path(__file__).resolve().parents[1];OUT=ROOT/"stage2-evidence"
SUMMARY=OUT/"contract-stage12-summary.json";RAW=OUT/"contract-stage12-raw.jsonl"
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def save(p,x):p.write_bytes(canon(x));return p
def main():
    summary=json.loads(SUMMARY.read_text())
    prior=OUT/"contract-stage12-initial-summary.json"
    if not prior.exists():shutil.copyfile(SUMMARY,prior)
    lines=[json.loads(x) for x in RAW.open()]
    def prior_result(name):return json.loads(next(x["stdout"] for x in lines if x["label"]==name))["value"]
    original=prior_result("rule-original");product=prior_result("rule-mutated")
    attempted=next(x for x in lines if x["label"]=="rule-mutated build")
    assert attempted["exit"]!=0 and "No space left on device" in attempted["stderr"]
    assert product["ok"] is True and product["kind"]=="cpp"
    assert hashlib.sha256(canon(product)).hexdigest()!=summary["self_product_sha256"]
    source=json.loads((ROOT/"compiler/master.json").read_text())
    assert hashlib.sha256((ROOT/"compiler/master.json").read_bytes()).hexdigest()==summary["source_sha256"]
    path=["defs","check.prim","body",5,"body",1,"value","fields","code","value"]
    node=source
    for k in path[:-1]:node=node[k]
    assert node[path[-1]]=="E_REF";node[path[-1]]="E_INDEPENDENT_RULE_MUTATION"
    log=[]
    def run(label,argv,d,isolated=False):
        env=dict(os.environ)
        if isolated:env["PATH"]="/nonexistent";env.pop("LD_PRELOAD",None);env.pop("PYTHONPATH",None)
        start=time.monotonic();r=subprocess.run(list(map(str,argv)),cwd=d,capture_output=True,text=True,timeout=360,env=env)
        log.append({"label":label,"cwd":str(d),"argv":list(map(str,argv)),"exit":r.returncode,"seconds":round(time.monotonic()-start,6),"stdout":r.stdout,"stderr":r.stderr})
        assert r.returncode==0,(label,r.stdout[:1000],r.stderr[:1000])
        return json.loads(r.stdout)
    try:
        # Large C++ object/assembly must be built on workspace filesystem, not
        # /tmp tmpfs. Fresh directory; never touch other project files.
        with tempfile.TemporaryDirectory(prefix=".independent-rule-resume-",dir=ROOT) as tmp:
            d=pathlib.Path(tmp);descriptor=save(d/"exact-prior-product.json",product);elf=d/"mutated-compiler"
            receipt=run("resume exact descriptor generic link",[sys.executable,ROOT/"experiments/build_generated.py",descriptor,elf,"--runtime-root",ROOT],d)
            assert receipt["generated_source_sha256"]==hashlib.sha256(product["source"].encode()).hexdigest()
            symbols=subprocess.check_output(["nm","-C",str(elf)],text=True)
            assert "bind_selfhost_fn_" in symbols and "bind::lower(" not in symbols and "bind::VM::call(" not in symbols
            probe=json.loads((ROOT/"stage2-tests/contract-compiler-rule-probe.json").read_text())
            restored=run("actual mutated compiler diagnostic",[elf,"--args-file",save(d/"probe-input.json",{"source":probe}),"--budget","1000000000"],d,True)["value"]
            assert original["ok"] is False and original["code"]=="E_REF"
            assert restored["ok"] is False and restored["code"]=="E_INDEPENDENT_RULE_MUTATION" and restored["path"]==original["path"]
            again=run("actual mutated compiler self-compilation",[elf,"--args-file",save(d/"mutated-source-input.json",{"source":source}),"--budget","1000000000"],d,True)["value"]
            assert canon(again)==canon(product),"new mutated compiler product not fixed point"
            summary["compiler_rule_mutation"]={"old_diagnostic":original,"new_diagnostic":restored,"artifact":receipt,"new_fixed_point":True,
                "original_product_sha256":summary["self_product_sha256"],"mutated_product_sha256":hashlib.sha256(canon(product)).hexdigest(),
                "recovery_note":"First linking attempt failed because local /tmp tmpfs exhausted. Resumed the exact descriptor already emitted by actual Stage2; no retranslation."}
            summary["passed_wave1"]=True
            # The multi-exit graph still has the explicit declared unsupported
            # result; this gate must not turn that into claimed full coverage.
            summary["passed_full_gate"]=summary["recursive_multi_exit"]["status"]=="passed"
            summary["passed"]=summary["passed_full_gate"]
    finally:
        (OUT/"contract-stage12-resume-raw.jsonl").write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in log))
        SUMMARY.write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
