"""Independent native-v1 runner: no Python VM/runtime executes any graph.

The C++ oracle executes every worker on a checked native Program and preserves
per-task/commit rows. Its exact native VersionStore snapshot is then handed to
the separately built native durable process. A true external-effect fault exit
and SIGKILL/reopen establish the explicit completed-value handoff.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time

ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,value):
    with open(p,"x") as f:json.dump(value,f,ensure_ascii=False,separators=(",",":"));f.write("\n")
def read_native(args,*,input=None,expect=0,timeout=600):
    t=time.perf_counter()
    proc=subprocess.run(list(map(str,args)),input=input,text=True,capture_output=True,timeout=timeout,cwd=ROOT)
    if proc.returncode!=expect:
        raise RuntimeError(f"native exit {proc.returncode}, wanted {expect}: {args[:3]}\n{proc.stderr[-3000:]}\n{proc.stdout[-1200:]}")
    parsed=json.loads(proc.stdout) if proc.stdout and expect==0 else None
    return parsed,{"returncode":proc.returncode,"wall_seconds":time.perf_counter()-t,"stderr":proc.stderr}

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--tasks",type=int,default=10000)
    a.add_argument("--workers",type=int,default=8)
    a.add_argument("--output",required=True)
    a.add_argument("--skip-scales",action="store_true",help="skip 100k scale only for quick smoke")
    args=a.parse_args()
    out=Path(args.output).resolve();out.mkdir(parents=True,exist_ok=False)
    graph=ROOT/"examples/native_integrated.json";scale=ROOT/"examples/native_scale.json"
    native=ROOT/"build/native-composite";durable=ROOT/"build/native-durability-worker"
    summary={"complete":False,"tasks":args.tasks,"workers":args.workers,
             "graph_sha256":sha(graph),"scale_graph_sha256":sha(scale),
             "native_binary_sha256":sha(native),"durable_binary_sha256":sha(durable)}
    def update(): (out/"summary.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n")
    update()
    try:
        row,timing=read_native([native,graph,args.tasks,args.workers],timeout=1000)
        assert row["ok"] and row["tasks"]==args.tasks
        write(out/"native-results.json",row)
        summary["wave"]={k:v for k,v in row["wave"].items() if k!="rows"}
        summary["threaded"]={k:v for k,v in row["threaded"].items() if k not in ("rows","values","snapshot")}
        summary["compute_process"]=timing
        update()
        values=[item["outcome"]["value"]["value"]["value"] for item in row["threaded"]["rows"]
                if item["outcome"]["status"]=="returned"]
        assert values==row["threaded"]["values"]
        assert sum(values)==row["threaded"]["sum_returned"]
        snapshot=row["threaded"]["snapshot"]
        assert snapshot["revision"]==2 and snapshot["graph"]["defs"]["Delta"]["body"][0]["value"]["args"][1]["value"]==2
        write(out/"handoff-snapshot.json",snapshot)
        journal=out/"journal.sqlite";provider=out/"provider.sqlite"
        base=[durable,"--journal",journal,"--service",provider,"--budget",2_000_000]
        commands=[
            {"op":"publish_snapshot","snapshot":snapshot},
            {"op":"plan","key":"composite","entries":[[4000,"paid"]]*3},
            {"op":"start","root":"composite","state":{"key":"composite","params":{"amount":1200,"currency":"CNY"},
                "replaySafe":True,"timer_error":False,"computed_values":values}}]
        init,initialized=read_native(base,input=json.dumps(commands,separators=(",",":")),timeout=240)
        assert init["ok"];version=init["results"][0]
        # External submit committed; local acknowledgement deliberately absent.
        _,crash=read_native(base+["--until",0,"--fault","after_external_submit"],expect=71,timeout=240)
        # Continue through paid receipt and SIGKILL actual process.
        _,killed=read_native(base+["--until",5000,"--kill-after"],expect=-9,timeout=240)
        after,reopened=read_native(base,input=json.dumps([
            {"op":"run","until":15000},{"op":"report","root":"composite"},{"op":"provider"}]),timeout=240)
        assert after["ok"]
        report,service=after["results"][1:]
        outputs=report["outputs"]
        total=[x for x in outputs if x["name"]=="compute.total"]
        front=[x for x in outputs if x["name"].startswith("view.")]
        assert len(total)==1 and total[0]["value"]==sum(values),total
        assert len(front)==1 and front[0]["name"]=="view.paid" and front[0]["time"]==4000,front
        assert service["balance"]==998800 and len(service["debits"])==1,service
        assert all(x["phase"]=="Closed" for x in report["contexts"]),report["contexts"]
        assert len(report["operations"])==1 and report["operations"][0]["status"]=="confirmed",report["operations"]
        assert report["root"]["version"]==version,report["root"]
        write(out/"durable-final.json",after)
        summary["durable"]={"version":version,"store_id":snapshot["store_id"],"source_revision":snapshot["revision"],
                            "snapshot_hash":snapshot["transport_hash"],"values":len(values),"sum":total[0]["value"],
                            "front":front[0],"debits":len(service["debits"]),"balance":service["balance"],
                            "operation_status":report["operations"][0]["status"],
                            "provider_requests":len(service["requests"]),"initial":initialized,"fault_exit":crash,
                            "sigkill":killed,"reopened":reopened,"contexts":len(report["contexts"])}
        update()
        if not args.skip_scales:
            s,timing=read_native([native,"--scales",scale],timeout=1200)
            assert s["ok"] and [x["tasks"] for x in s["dynamic"]]==[0,1,100,10000,100000]
            assert s["hot"]["sum"]==15000
            write(out/"scales.json",s)
            summary["scales"]=s;summary["scales_process"]=timing
        else:summary["scales"]="not run (explicit smoke option)"
        summary["complete"]=True;update()
        print(json.dumps(summary,indent=2,ensure_ascii=False))
    except BaseException as e:
        summary["failure"]=repr(e);update();raise
if __name__=="__main__":
    if not __debug__:raise RuntimeError("requires assertions")
    main()
