"""Actual CLI package and independent linker regressions.
Use --host only on CLI builds exposing the explicit stdlib-local/stdlib-cpp
host authority options. Without it the native SDK tests cover those providers."""
import argparse,copy,json,subprocess,tempfile,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument("--bin",type=Path,required=True)
p.add_argument("--host",action="store_true")
a=p.parse_args(); BIN=a.bin.resolve()
def invoke(*args):
    q=subprocess.run([str(BIN),*map(str,args)],capture_output=True,text=True,timeout=120,cwd=ROOT)
    try:r=json.loads(q.stdout)
    except Exception:raise RuntimeError((q.returncode,q.stdout,q.stderr))
    assert q.returncode==(0 if r["ok"] else 1),r
    return r
def good(*args):
    r=invoke(*args);assert r["ok"],r;return r
def bad(code,*args):
    r=invoke(*args);assert not r["ok"] and r["code"]==code,r
def package(name):return json.loads((ROOT/"stdlib"/name).read_text())
def bundle(entry):
    return {"schema":"bind-bundle-v1","entry":{"package":"stdlib-demo","version":"1","def":entry},
            "packages":[package(name) for name in ["demo.app@1.json","Bind.Std@1.json","Bind.Native@1.json","Bind.IO@1.json","Bind.Cpp@1.json"]]}
def compact(x):return json.dumps(x,separators=(",",":"),ensure_ascii=False)
with tempfile.TemporaryDirectory(prefix="stdlib-cli-",dir=ROOT.parent) as d:
    d=Path(d)
    def save(name,x):
        path=d/name;path.write_text(compact(x));return path
    b=bundle("main"); src=save("main.json",b)
    result=good("run",src,"--args",compact({"x":12,"message":"你好🙂"}))["value"]
    assert len(result)==23 and result["sum"]==6 and result["part"]=="好🙂" and result["gcd"]=={"ok":True,"value":6,"error":""}
    print("actual CLI ordinary stdlib",len(result),"top-level fields")
    src=save("native.json",bundle("native"))
    bad("E_FFI_DENIED","run",src,"--args",'{"x":12}')
    assert good("run",src,"--args",'{"x":12}',"--allow-host","builtin-c")["value"]=={"sum":17,"counter":15,"reverse":[2,255,0]}
    call=d/"call.c";call.write_text("bind_add(a, b);")
    translated=d/"translated.json"
    subprocess.run(["python3",str(ROOT/"experiments"/"foreign_call.py"),str(call),"--bundle",str(src),
        "--sdk",str(ROOT/"stdlib"/"Bind.Native@1.rules.json"),"--variables",'{"a":"i64","b":"i64"}',
        "--language","c","--output",str(translated)],check=True)
    assert good("run",translated,"--args",'{"a":19,"b":23}',"--allow-host","builtin-c")["value"]==42
    print("library-provided C translation exact stable export -> actual C result42")
    for entry in ["main","native","cpp","copy","virtual"]:
        b=bundle(entry);src=save(entry+".json",b)
        native=good("link",src)["graph"]
        own=good("run",ROOT/"compiler"/"linker.json","--args",compact({"source":b}),"--budget",80000000)["value"]
        assert own==native,(entry,own)
        print("ordinary Bind linker exact native graph",entry,len(own["defs"]),"defs")
    b=bundle("main");b["packages"][1]["version"]="2"
    v=good("run",ROOT/"compiler"/"linker.json","--args",compact({"source":b}),"--budget",80000000)["value"]
    assert v["ok"] is False and v["code"]=="E_LINK",v
    if a.host:
        src=save("cpp.json",bundle("cpp"))
        bad("E_FFI_DENIED","run",src,"--args",'{"x":-123}')
        r=good("run",src,"--args",'{"x":-123}',"--allow-host","stdlib-cpp")["value"]
        assert r=={"formatted":"-123","joined":[45,49,50,51,0,255]},r
        call=d/"call.cpp";call.write_text("cpp_format_i64(n);")
        translated=d/"translated-cpp.json"
        subprocess.run(["python3",str(ROOT/"experiments"/"foreign_call.py"),str(call),"--bundle",str(src),
            "--sdk",str(ROOT/"stdlib"/"Bind.Cpp@1.rules.json"),"--variables",'{"n":"i64"}',
            "--language","cpp","--output",str(translated)],check=True)
        assert good("run",translated,"--args",'{"n":-123}',"--allow-host","stdlib-cpp")["value"]==[45,49,50,51]
        print("library-provided C++ translation actual native stdlib decimal")
        src=save("copy.json",bundle("copy")); input_file=d/"input.bin"; output_file=d/"output.bin"
        raw=bytes([0,255,17,128,1]);input_file.write_bytes(raw)
        bad("E_FFI_DENIED","run",src)
        bad("E_INPUT","run",src,"--stdlib-input",input_file,"--stdlib-output",output_file)
        fifo=d/"fifo";os.mkfifo(fifo,0o600)
        symlink=d/"symlink";symlink.symlink_to(input_file)
        bad("E_IO","run",src,"--allow-host","stdlib-local","--stdlib-input",fifo,"--stdlib-output",output_file)
        bad("E_IO","run",src,"--allow-host","stdlib-local","--stdlib-input",symlink,"--stdlib-output",output_file)
        assert not output_file.exists()
        existing=d/"existing.bin";existing.write_bytes(b"untouched")
        bad("E_IO","run",src,"--allow-host","stdlib-local","--stdlib-input",input_file,"--stdlib-output",existing)
        assert existing.read_bytes()==b"untouched"
        r=good("run",src,"--allow-host","stdlib-local","--stdlib-input",input_file,"--stdlib-output",output_file)["value"]
        assert r["read_first"]==[0,255,17] and r["read_rest"]==[128,1] and r["eof"]==[] and r["written"]==5
        assert output_file.read_bytes()==raw and len(r["random"])==16
        print("explicit host CLI actual binary file bytes, EOF, wall/mono/entropy")
