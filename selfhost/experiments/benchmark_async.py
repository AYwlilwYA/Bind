"""Three actual endpoints, one shared Wave graph, same stable args/events.

AOT and VM both use quantum=1; other quantum sizes change scheduling and are
not silently compared as identical. Python is a separately measured oracle.
"""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
from benchmark import measured,summarize,ROOT,REF,BIN

SOURCE=REF/"examples/composite_tasks.json"
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def verify(row,n):
    response=row["response"]
    assert response["ok"],response
    values=response.pop("value")
    assert len(values)==n+7
    expected_ids=list(range(n+7))
    commits=0;returned=0;cancelled=0;logical=[]
    for id,task in zip(expected_ids,values):
        status=task["status"];receipts=task["commits"];commits+=len(receipts)
        if status=="returned":
            i=id%5;value={"id":id,"retried":id%97==0,"value":10+i*(i+1)//2+1}
            assert task["value"]==value and len(receipts)==1,(id,task)
            returned+=1
        else:
            assert status=="cancelled" and id%137==0,(id,task)
            cancelled+=1
        logical.append([status,task["value"],len(receipts)])
    assert response["cells"]["count"]==commits
    response["result_summary"]={"registered":len(values),"returned":returned,"cancelled":cancelled,"commits":commits,
        "logical_sha256":hashlib.sha256(json.dumps(logical,sort_keys=True,separators=(",",":")).encode()).hexdigest()}
    # Remove duplicated full journal/outcome from report only after verifying
    # every actual row; preserve real counters, phases and generated evidence.
    response.pop("outcome",None);response.pop("commits",None);response.pop("events",None);response.pop("late_events",None)
    return row
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--output",required=True)
    a.add_argument("--sizes",type=int,nargs="+",default=[100,1000,10000]);a.add_argument("--repeats",type=int,default=3)
    args=a.parse_args();out=Path(args.output)
    assert 1<=args.repeats<=10 and all(0<=x<=100000 for x in args.sizes)
    result={"complete":False,"graph_sha256":sha(SOURCE),"native_cli_sha256":sha(BIN),"quantum":1,"cases":[]}
    with open(out,"x") as f:json.dump(result,f)
    save=lambda:out.write_text(json.dumps(result,indent=2)+"\n")
    try:
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);elf=d/"wave.aot"
            built=measured([BIN,"compile",SOURCE,elf,"--scheduler"],timeout=240)
            result["compile"]=built;result["artifact_sha256"]=sha(elf);result["artifact_bytes"]=elf.stat().st_size
            symbols=subprocess.check_output(["nm","-C",str(elf)],text=True)
            result["symbols"]={"native_regions":"bind_resume_fn_" in symbols,
                "vm_step_symbol":"VM::Impl::step()" in symbols,"frontend_lower_symbol":"bind::lower(" in symbols}
            save()
            for n in args.sizes:
                params={"ids":list(range(n)),"initial":10,"counter":"count","workers":8,"pending":n+32,"cancel_mod":137,"append_event":True}
                posts=[{"event":"append","value":list(range(n,n+7)),"delay":1}]
                pa=d/"args.json";po=d/"post.json";pa.write_text(json.dumps(params));po.write_text(json.dumps(posts))
                common=["--args-file",pa,"--entry","Wave","--cells",'{"count":0}',"--post",json.dumps(posts),"--quantum","1","--budget","100000000"]
                methods=[("python_reference",[sys.executable,"-B",ROOT/"experiments/async_reference_driver.py",REF,SOURCE,pa,po]),
                         ("native_vm",[BIN,"run",SOURCE,"--scheduler",*common]),("native_aot",[elf,*common])]
                rows={name:[] for name,_ in methods}
                for i in range(args.repeats):
                    for name,command in methods[i%3:]+methods[:i%3]:
                        rows[name].append(verify(measured(command,timeout=240),n))
                digests={r["response"]["result_summary"]["logical_sha256"] for values in rows.values() for r in values}
                assert len(digests)==1,"three-way result/status/commit mismatch"
                case={"n":n,"logical_sha256":digests.pop(),**{k:summarize(v) for k,v in rows.items()}}
                result["cases"].append(case);save()
                print(json.dumps({"n":n,**{k:case[k]["median_wall_ms"] for k in rows}}),flush=True)
        result["complete"]=True;save()
    except BaseException as e:
        result["failure"]=repr(e);save();raise
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    main()
