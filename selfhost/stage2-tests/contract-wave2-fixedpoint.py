"""Independent verification of tooling's actual two-generation raw evidence.
Does not duplicate oversized g++ links. Combine with the actual artifact-only
heldout gate, which invokes each native compiler on fresh original inputs."""
import json,pathlib,hashlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/"stage2-evidence";PROOF=OUT/"master-sync-wave2-proof"
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    master=ROOT/"compiler/wave2-drafts/master_sync_wave2.json"
    source=json.loads(master.read_text());args=json.loads((PROOF/"master-args.json").read_text())
    assert args["source"]==source
    result=json.loads((PROOF/"result.json").read_text())
    # Identify actual raw tool outputs by filename, not summary assertions.
    products=[]
    names=[PROOF/"wave1-compiled-wave2.json",PROOF/"stage1/wave2-self-generated.json"]
    candidates=[]
    for p in (PROOF/"stage2").glob("*.json"):
        if p.name in ("build.json",):continue
        try:
            x=json.loads(p.read_text())
            desc=x.get("value",{})
            if x.get("mode")=="native_aot" and desc.get("kind")=="cpp" and desc.get("ok") is True:candidates.append(p)
        except Exception:pass
    assert len(candidates)==1,candidates
    names.append(candidates[0])
    for p in names:
        raw=json.loads(p.read_text());assert raw["ok"] and raw["mode"]=="native_aot"
        desc=raw["value"];assert desc["kind"]=="cpp" and desc["ok"]
        products.append({"path":str(p.relative_to(ROOT)),"sha256":hashlib.sha256(canon(desc)).hexdigest(),
                         "source_sha256":hashlib.sha256(desc["source"].encode()).hexdigest(),"steps":raw.get("steps"),"raw_sha256":digest(p)})
    assert products[1]["sha256"]==products[2]["sha256"],"Wave2 Stage1/Stage2 self descriptors differ"
    artifacts=[]
    for p in (PROOF/"stage1/compiler",PROOF/"stage2/compiler"):
        assert p.read_bytes()[:4]==b"\x7fELF"
        sym=subprocess.check_output(["nm","-C",str(p)],text=True)
        assert "bind_selfhost_fn_" in sym and "bind::lower(" not in sym and "bind::VM::call(" not in sym
        artifacts.append({"path":str(p.relative_to(ROOT)),"sha256":digest(p),"bytes":p.stat().st_size})
    summary={"kind":"independent raw verification of actual Wave2 generation proof; no duplicate heavy native build",
             "master_sha256":digest(master),"defs":len(source["defs"]),"products":products,"artifacts":artifacts,"same_wave2_self_descriptor":True,"wave1_bootstrap_product_equal":products[0]["sha256"]==products[1]["sha256"],"stage1_stage2_elf_bytes_equal":artifacts[0]["sha256"]==artifacts[1]["sha256"],"note":"Wave1 codegen compiled new Wave2 Stage1; Wave2 Stage1 and Stage2 self-output must match, initial bootstrap output/ELF may differ","tooling_complete_flag":result.get("complete"),"passed":True}
    (OUT/"contract-wave2-fixedpoint-summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
