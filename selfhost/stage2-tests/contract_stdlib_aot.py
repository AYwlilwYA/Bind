"""New stdlib source bundles through existing native AOT seed.
Not Stage2 self-compiled library evidence."""
import pathlib,json,subprocess,tempfile,hashlib,os
from contract_stdlib import cases
ROOT=pathlib.Path(__file__).resolve().parents[1];OUT=ROOT/"stage2-evidence"
SEED=pathlib.Path(os.environ.get("BIND_CONTRACT_SEED",ROOT.parent/"bind-selfhost-v2-contract-seed"))
BIN=SEED/"build/bind"
def main():
    log=[];summary={"kind":"new standard library through existing seed AOT, NOT self-compiled","cases":{}}
    def run(label,*args):
        r=subprocess.run(list(map(str,args)),cwd=SEED,text=True,capture_output=True,timeout=180)
        log.append({"label":label,"exit":r.returncode,"stdout":r.stdout,"stderr":r.stderr})
        if r.returncode:raise AssertionError(f"{label}: {r.stdout[:1200]} {r.stderr[:1200]}")
        return json.loads(r.stdout)
    with tempfile.TemporaryDirectory(prefix="stdlib-aot-contract-") as tmp:
        d=pathlib.Path(tmp)
        for label,g,want,args in cases():
            try:
                path=d/(label+".json");path.write_text(json.dumps(g,ensure_ascii=False,separators=(",",":")))
                elf=d/(label+".elf")
                scheduler=bool(args)
                run(label+" compiler",BIN,"compile",path,elf,"--source-root",SEED,*(["--scheduler"] if scheduler else []))
                assert elf.read_bytes()[:4]==b"\x7fELF"
                # --scheduler is a compile/seed run mode, not an artifact arg.
                flags=[x for x in args if x!="--scheduler"]
                actual=run(label+" native artifact",elf,*(["--args","{}",*flags] if scheduler else ["{}"]))
                assert actual.get("value",actual.get("outcome",{}).get("value"))==want,(label,actual,want)
                summary["cases"][label]={"passed":True,"sha256":hashlib.sha256(elf.read_bytes()).hexdigest(),"result_fields":len(want)}
            except Exception as e:summary["cases"][label]={"passed":False,"error":str(e)}
    summary["passed"]=all(x["passed"] for x in summary["cases"].values())
    (OUT/"contract-stdlib-aot-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
    (OUT/"contract-stdlib-aot-raw.jsonl").write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in log))
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    return 0 if summary["passed"] else 1
if __name__=="__main__":raise SystemExit(main())
