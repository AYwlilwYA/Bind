"""Independent component checks of the Bind resource meter, not whole checker."""
import pathlib,json,subprocess,tempfile,hashlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
BIN=ROOT.parent/"bind-selfhost-v2-contract-seed/build/bind"
SOURCE=ROOT/"compiler/resource_meter.json";OUT=ROOT/"stage2-evidence"
def metric(x):
    if isinstance(x,str):return 1,8+len(x.encode("utf-8"))
    if isinstance(x,list):
        sizes=[metric(v) for v in x];return 1+sum(k[0] for k in sizes),8+sum(k[1] for k in sizes)
    if isinstance(x,dict):
        sizes=[metric(v) for v in x.values()];return 1+len(x)+sum(k[0] for k in sizes),8+sum(8+len(k.encode("utf-8")) for k in x)+sum(k[1] for k in sizes)
    return 1,8
def substitute(t,subs):
    if isinstance(t,str):return subs.get(t,t)
    if isinstance(t,dict):return {k:substitute(v,subs) for k,v in t.items()}
    return t
def main():
    log=[];summary={"kind":"actual Bind resource meter component only", "source_sha256":hashlib.sha256(SOURCE.read_bytes()).hexdigest()}
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp)/"input.json"
        def run(name,source,want=None,error=None,entry="measure_type"):
            p.write_text(json.dumps({"source":source},ensure_ascii=False,separators=(",",":")))
            r=subprocess.run([BIN,"run",SOURCE,"--entry",entry,"--args-file",p,"--budget","500000000"],text=True,capture_output=True,timeout=120)
            log.append({"case":name,"input_bytes":p.stat().st_size,"exit":r.returncode,"stdout":r.stdout,"stderr":r.stderr})
            assert r.returncode==0,(name,r.stdout,r.stderr)
            v=json.loads(r.stdout)["value"]
            if error:assert not v["ok"] and v["code"]==error,(name,v)
            else: assert v=={"ok":True,"nodes":want[0],"bytes":want[1]},(name,v,want)
            summary[name]=v
        s={"record":{"中":{"list":{"record":{"x":"i64","🧪":"bool"}}},"z":"text"}}
        run("unicode_metric",s,metric(s))
        s=[None]*16383;run("exact_nodes_limit",s,metric(s))
        run("nodes_over_limit",[None]*16384,error="E_RESOURCE")
        # Exact UTF8 bytes incl 8-byte scalar header; one extra codepoint over.
        s="中"*349522+"ab";assert metric(s)[1]==1048576
        run("exact_byte_limit",s,metric(s));run("byte_over_limit",s+"x",error="E_RESOURCE")
        subst={"T":{"record":{"中":"i64","z":"bool"}}};t={"record":{"id":"T","nested":{"list":"T"}}}
        run("generic_projection",{"type":t,"substitutions":subst},metric(substitute(t,subst)),entry="project_type")
        large={"record":{"field_"+str(i):"i64" for i in range(1000)}};t={"record":{"slot_"+str(i):"T" for i in range(10)}}
        assert metric(substitute(t,{"T":large}))[0]>16384
        run("generic_projected_expansion_rejected",{"type":t,"substitutions":{"T":large}},error="E_RESOURCE",entry="project_type")
    summary["passed"]=True
    (OUT/"contract-resource-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
    (OUT/"contract-resource-raw.jsonl").write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in log))
    print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
