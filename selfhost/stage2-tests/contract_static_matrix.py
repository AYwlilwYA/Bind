"""Independent actual Stage2 compiler static rejection matrix after freeze."""
import json,os,pathlib,tempfile,shutil,subprocess,hashlib
from copy import deepcopy
from contract_fixtures import *
ROOT=pathlib.Path(__file__).resolve().parents[1];OUT=ROOT/"stage2-evidence"
BIN=ROOT/"build/bind";COMPILER=OUT/"master-proof/stage2/compiler"
def single(body,ret="any",**kw):return graph("m",{"m":FN({},ret,body,**kw)})
def expr(x,ret="any"):return single([E(x)],ret)
def make_cases():
    base=graph("m",{"m":FN({},"i64",[E(Call("f",left=C(7),right=C(2)))]),
                    "f":FN({"left":"i64","right":"i64"},"i64",[E(P("sub",R("left"),R("right")))])})
    def alter(label,edit):
        g=deepcopy(base);edit(g);return label,g
    yield alter("missing stable port",lambda g:g["defs"]["m"]["body"][0]["value"]["args"].pop())
    yield alter("duplicate stable port",lambda g:g["defs"]["m"]["body"][0]["value"]["args"][1].update(port="left"))
    yield alter("unknown stable port",lambda g:g["defs"]["m"]["body"][0]["value"]["args"][1].update(port="unknown"))
    yield alter("unknown function",lambda g:g["defs"]["m"]["body"][0]["value"].update(target="missing"))
    yield alter("typed wrong port",lambda g:g["defs"]["m"]["body"][0]["value"]["args"][1].update(value=C("bad")))
    yield alter("missing entry",lambda g:g.update(entry="not-found"))
    yield alter("wrong schema",lambda g:g.update(schema=999))
    yield "unknown local",expr(R("no"))
    yield "unbind then read",single([B("x",C(1)),B("x",None),E(R("x"))])
    yield "rebind type conflict",single([B("x",C(1)),B("x",C(True)),E(R("x"))])
    yield "conditional local undefined",single([IF(C(False),[B("x",C(1))]),E(R("x"))])
    yield "loop initialized only in body",single([WHILE(C(False),[B("x",C(1))]),E(R("x"))])
    yield "nonboolean cond",single([IF(C(1),[E(C(1))]),E(C(2))])
    yield "unknown primitive",expr(P("contract_unknown_primitive",C(1)))
    yield "wrong primitive arity",expr(P("add",C(1)))
    yield "bool as i64",expr(P("add",C(True),C(1)))
    yield "wrong return type",expr(C("not i64"),"i64")
    yield "record field type mismatch",expr(C({"a":False}),{"record":{"a":"i64"}})
    yield "wrong select condition",expr(P("select",C(1),C(7),C(9)))
    yield "missing finite end",single([B("x",C(1))])
    yield "unsupported nested atomic",single([{"op":"atomic","body":[{"op":"atomic","body":[]}]},E(C(None))],"unit")
    yield "unsupported callback forge",single([{"op":"emit","event":"@callback/builtin-c.i64","value":C(1)},E(C(None))],"unit")
def main():
    log=[];results={}
    with tempfile.TemporaryDirectory(prefix="stage2-static-independent-") as tmp:
        d=pathlib.Path(tmp);compiler=d/"compiler";shutil.copy2(COMPILER,compiler)
        for i,(name,g) in enumerate(make_cases()):
            path=d/"original.json";path.write_text(json.dumps(g,separators=(",",":")))
            args=d/"source-input.json";args.write_text(json.dumps({"source":g},separators=(",",":")))
            seed=subprocess.run([BIN,"check",path],cwd=d,capture_output=True,text=True,timeout=30)
            target=subprocess.run([compiler,"--args-file",args,"--budget","1000000000"],cwd=d,env={**os.environ,"PATH":"/nonexistent"},text=True,capture_output=True,timeout=30)
            try:
                s=json.loads(seed.stdout);t=json.loads(target.stdout).get("value",{})
                if not s.get("ok") and t.get("ok") is False:
                    state="exact_code" if s.get("code")==t.get("code") else "declared_unsupported" if t.get("code")=="E_UNSUPPORTED" else "different_rejection_code"
                elif not s.get("ok") and t.get("ok") is True:state="FALSE_GREEN"
                else:state="other_or_seed_admission"
                results[name]={"status":state,"seed":{"code":s.get("code"),"path":s.get("path")},"stage2":{"code":t.get("code"),"path":t.get("path"),"error":t.get("error")}}
            except Exception as e:results[name]={"status":"runtime_error","message":str(e)}
            log.append({"label":name,"seed_exit":seed.returncode,"seed_stdout":seed.stdout,"stage2_exit":target.returncode,"stage2_stdout":target.stdout,"stage2_stderr":target.stderr})
    from collections import Counter
    summary={"compiler_sha256":hashlib.sha256(COMPILER.read_bytes()).hexdigest(),"counts":dict(Counter(v["status"] for v in results.values())),"cases":results}
    (OUT/"contract-static-matrix-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
    (OUT/"contract-static-matrix-raw.jsonl").write_text("".join(json.dumps(x)+"\n" for x in log))
    print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
