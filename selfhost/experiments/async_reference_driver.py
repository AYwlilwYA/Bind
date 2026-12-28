"""Frozen Python execution endpoint for async benchmark; no native imports."""
import json
from pathlib import Path
import sys
import time

def main():
    ref,graph,args,posts=map(Path,sys.argv[1:5])
    sys.path.insert(0,str(ref))
    from runtime.engine import Engine
    from runtime.concurrency import CellStore
    t=time.perf_counter_ns()
    g=json.loads(graph.read_text());a=json.loads(args.read_text());events=json.loads(posts.read_text())
    parsed=time.perf_counter_ns()
    cells=CellStore();cells.create("count",0)
    vm=Engine(g,cells=cells,budget=100000000)
    root=vm.submit("Wave",a)
    for event in events:vm.post(root,event["event"],event["value"],delay=event.get("delay",0))
    ready=time.perf_counter_ns();result=vm.run();done=time.perf_counter_ns()
    row=vm.result(root)
    print(json.dumps({"ok":row["status"]=="returned","value":vm.export(row["value"]),"cells":{"count":cells.read("count")},
                      "execution":result,"timing_ns":{"load_source_args":parsed-t,"prepare_reference":ready-parsed,"execute":done-ready}},separators=(",",":")))
if __name__=="__main__":main()
