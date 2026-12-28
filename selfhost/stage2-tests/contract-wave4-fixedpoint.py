"""Independent raw descriptor/source/ELF lineage audit: no compiler invocation."""
import hashlib,json,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1]
P=ROOT/"stage2-evidence/master-unified-wave4-proof"
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_bytes())
def canonical(b):return json.dumps(b,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def main():
    paths=[P/"wave3-generated.json",P/"stage1/master-self-generated.json",P/"stage2/master-self-generated.json"]
    reports=[read(p) for p in paths]
    a,b,c=(x["value"] for x in reports)
    assert a==b==c and a["ok"] is True
    bundle=ROOT/"compiler/wave4-drafts/master.bundle.json"
    src=read(bundle);args=read(P/"master-bundle-args.json");assert args=={"source":src,"profile":"sync"}
    receipts=[read(P/f"stage{i}/build.json") for i in (1,2)]
    results=[]
    for i,r in zip((1,2),receipts):
        exe=P/f"stage{i}/compiler"
        assert exe.read_bytes()[:4]==b"\x7fELF"
        assert r["artifact_sha256"]==sha(exe.read_bytes())
        assert r["generated_source_sha256"]==sha(a["source"].encode())
        assert r["unit_source_sha256"]=={u["name"]:sha(u["source"].encode()) for u in a["units"]}
        assert len(a["units"])==116
        syms=subprocess.check_output(["nm","-C",str(exe)],text=True)
        assert not any(s in syms for s in ("bind::lower(","bind::link_bundle(","VM::Impl::step(","bind::VM::call(","bind::compile_aot("))
        results.append({"artifact_sha256":sha(exe.read_bytes()),"bytes":exe.stat().st_size,"no_seed_lower_link_vm_or_aot_symbols":True})
    assert results[0]==results[1]
    summary={"kind":"independent raw fixedpoint lineage audit (three actual emitted products)",
             "all_three_descriptors_equal":True,"bundle_sha256":sha(bundle.read_bytes()),
             "descriptor_sha256":sha(canonical(a)),"source_sha256":sha(a["source"].encode()),
             "unit_count":len(a["units"]),"packages":len(src["packages"]),
             "actual_steps":[r["steps"] for r in reports],
             "both_actual_ELFs":results,
             "stage1_stage2_identical":True,"scope":"unified master normally self-built in sync profile; async target generation tested separately"}
    file=ROOT/"stage2-evidence/contract-wave4-fixedpoint-summary.json"
    file.write_bytes(canonical(summary)+b"\n")
    print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
