"""Actual C++ stdlib implementation through fixed C ABI, and explicit
foreign-source conversion rule boundaries. Not arbitrary C++ ABI."""
import hashlib,json,pathlib,subprocess,tempfile,sys
from copy import deepcopy
from contract_fixtures import *
ROOT=pathlib.Path(__file__).resolve().parents[1];BIN=ROOT/"build/bind";OUT=ROOT/"stage2-evidence"
CPP=json.loads((ROOT/"stdlib/Bind.Cpp@1.json").read_text())
def Cpp(name,**args):return Call(Ref("Bind.Cpp",name),**args)
def app(body,params=None):return {"schema":"bind-bundle-v1","entry":Ref("audit.cpp","main"),"packages":[{"id":"audit.cpp","version":"1","exports":[],"defs":{"main":FN(params or {},"any",body)}},CPP]}
def main():
    log=[];summary={"kind":"real C++ library adapter through C ABI, not arbitrary C++ translation"}
    def run(label,argv,expected=0):
        r=subprocess.run(list(map(str,argv)),cwd=ROOT,text=True,capture_output=True,timeout=120)
        log.append({"label":label,"exit":r.returncode,"stdout":r.stdout,"stderr":r.stderr})
        assert r.returncode==expected,(label,r.stdout,r.stderr)
        return json.loads(r.stdout) if r.stdout else None
    try:
        with tempfile.TemporaryDirectory() as tmp:
            d=pathlib.Path(tmp)
            def save(name,g):p=d/name;p.write_text(json.dumps(g,separators=(",",":")));return p
            src=save("app.json",app([E(Record(min=Cpp("cpp.format_i64",value=C(-(1<<63))),max=Cpp("cpp.format_i64",value=C((1<<63)-1)),
                joined=Cpp("cpp.join_bytes",right=C([0,255,5]),left=C([9,0,128]))))]))
            denied=run("ungranted C++ wrapper",[BIN,"run",src],1);assert denied["code"]=="E_FFI_DENIED"
            r=run("actual C++ format/join grant",[BIN,"run",src,"--allow-host","stdlib-cpp"])
            assert r["value"]=={"min":list(str(-(1<<63)).encode()),"max":list(str((1<<63)-1).encode()),"joined":[9,0,128,0,255,5]}
            p=save("bounds.json",app([E(Cpp("cpp.join_bytes",left=C([1]*40000),right=C([2]*30000)))]))
            r=run("C++ joined output overflow controlled",[BIN,"run",p,"--allow-host","stdlib-cpp"],1);assert r["ok"] is False;summary["join_exceeds_capacity"]=r["code"]
            p=save("bad_type.json",app([E(Cpp("cpp.format_i64",value=C("not an integer")))]))
            r=run("bad C++ stable type",[BIN,"run",p,"--allow-host","stdlib-cpp"],1);assert r["code"]=="E_TYPE"
            # Explicit compatibility map supports only authenticated known
            # function signature; it cannot invent an arbitrary C++ overload.
            fixture=d/"foreign.cpp";fixture.write_text("cpp_format_i64(n);")
            output=d/"converted.json";rule=ROOT/"stdlib/Bind.Cpp@1.rules.json"
            args=[sys.executable,ROOT/"experiments/foreign_call.py",fixture,"--bundle",src,"--sdk",rule,"--variables",'{"n":"i64"}',"--language","cpp","--output",output]
            run("explicit C++ source adapter",args)
            r=run("converted C++ call real wrapper",[BIN,"run",output,"--args",'{"n":-8342}',"--allow-host","stdlib-cpp"]);assert r["value"]==list(b"-8342")
            for i,body in enumerate(("cpp_format_i64(n++);","cpp_format_i64(n, 1);","cpp_format_i64(other(n));")):
                fixture.write_text(body);out=d/f"bad{i}.json";a=list(args);a[-1]=out
                run("rejected foreign source "+body,a,1);assert not out.exists()
            summary["converted_explicit_call"]=True;summary["rejected_ambiguous_source"]=3;summary["no_grant"]=denied["code"];summary["passed"]=True
    finally:
        (OUT/"contract-cpp-summary.json").write_text(json.dumps(summary,indent=2)+"\n")
        (OUT/"contract-cpp-raw.jsonl").write_text("".join(json.dumps(x)+"\n" for x in log))
    print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
