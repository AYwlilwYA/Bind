"""Independent real local IO/clock/random capability tests, no remote data.
Requires public Stage2 CLI authorization for stdlib-local."""
import json,pathlib,os,subprocess,tempfile,time,hashlib
from contract_fixtures import *
ROOT=pathlib.Path(__file__).resolve().parents[1];OUT=ROOT/"stage2-evidence"
BIN=pathlib.Path(os.environ.get("BIND_STAGE2_CLI",ROOT/"build/bind"))
IO=json.loads((ROOT/"stdlib/Bind.IO@1.json").read_text())
def H(name,**args):return Call(Ref("Bind.IO",name),**args)
def app(body):
    return {"schema":"bind-bundle-v1","entry":Ref("audit.io","main"),"packages":[{"id":"audit.io","version":"1","exports":[],"defs":{"main":FN({},"any",body)}},IO]}
def main():
    log=[];summary={"kind":"real public CLI local IO capability; NOT compiler selfhost","cli_sha256":hashlib.sha256(BIN.read_bytes()).hexdigest()}
    def run(label,args,expected=0):
        r=subprocess.run(list(map(str,args)),cwd=ROOT,text=True,capture_output=True,timeout=100)
        log.append({"label":label,"exit":r.returncode,"stdout":r.stdout,"stderr":r.stderr})
        if r.returncode!=expected:raise AssertionError(f"{label}: {r.stdout[:1200]} {r.stderr[:1200]}")
        return json.loads(r.stdout)
    try:
        with tempfile.TemporaryDirectory(prefix="bind-independent-io-") as tmp:
            d=pathlib.Path(tmp);path=d/"copy.json";source=d/"input.bin";destination=d/"output.bin"
            raw=bytes(range(256))*3+b"\x00\xff"+ "中🧪".encode();source.write_bytes(raw)
            graph=app([B("before",H("time.monotonic_ms")),B("input",H("file.input")),B("output",H("file.output")),
                B("total",C(0)),B("chunk",H("file.read",handle=R("input"),max=C(7))),
                WHILE(gt(P("len",R("chunk")),C(0)),[
                    B("n",H("file.write",bytes=R("chunk"),handle=R("output"))),B("total",add(R("total"),R("n"))),
                    B("chunk",H("file.read",max=C(7),handle=R("input")))]),
                B("close_in",H("file.close",handle=R("input"))),B("close_out",H("file.close",handle=R("output"))),
                E(Record(total=R("total"),before=R("before"),after=H("time.monotonic_ms"),wall=H("time.wall_ms"),random=H("random.os_bytes",count=C(32))))])
            path.write_text(json.dumps(graph,separators=(",",":")))
            # Grant and path options are host-owned, not source graph fields.
            denied=run("no grant",[BIN,"run",path],1);assert denied["code"]=="E_FFI_DENIED" and not destination.exists()
            # Path configuration without authority must not open output.
            r=run("path options without grant",[BIN,"run",path,"--stdlib-input",source,"--stdlib-output",destination],1)
            assert r["ok"] is False and not destination.exists()
            flags=["--allow-host","stdlib-local","--stdlib-input",source,"--stdlib-output",destination]
            before=int(time.time()*1000)
            r=run("copy actual host files",[BIN,"run",path,*flags]);after=int(time.time()*1000)
            v=r["value"];assert v["total"]==len(raw) and destination.read_bytes()==raw
            assert v["before"]<=v["after"] and before-1000<=v["wall"]<=after+1000
            assert len(v["random"])==32 and all(type(x) is int and 0<=x<=255 for x in v["random"])
            summary["file_copy"]={"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"read_chunks":(len(raw)+6)//7,"observed":v["total"],"same_output_sha":hashlib.sha256(destination.read_bytes()).hexdigest(),"clock_valid":True,"random_shape_valid":True}
            # Preserve output ordinary file and do not reuse paths in failure probes.
            def bad(name,body,flags,mode="run"):
                p=d/(name+".json");p.write_text(json.dumps(app(body),separators=(",",":")))
                r=run(name,[BIN,mode,p,*flags],1);assert r["ok"] is False;summary[name]=r["code"]
            bad("invalid_read_size",[B("h",H("file.input")),E(H("file.read",handle=R("h"),max=C(65537)))],["--allow-host","stdlib-local","--stdlib-input",source])
            bad("after_close",[B("h",H("file.input")),B("closed",H("file.close",handle=R("h"))),E(H("file.read",handle=R("h"),max=C(1)))],["--allow-host","stdlib-local","--stdlib-input",source])
            bad("unbound_output",[E(H("file.output"))],["--allow-host","stdlib-local"])
            bad("graph_path_not_capability",[E(H("file.input",path=C(str(source))))],[],mode="check")
            bad("io_inside_atomic",[{"op":"atomic","body":[B("h",H("file.input"))]},E(C(None))],[],mode="check")
            assert destination.read_bytes()==raw
            summary["no_grant"]=denied["code"];summary["passed"]=True
    finally:
        (OUT/"contract-io-summary.json").write_text(json.dumps(summary,indent=2)+"\n")
        (OUT/"contract-io-raw.jsonl").write_text("".join(json.dumps(x)+"\n" for x in log))
    print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
