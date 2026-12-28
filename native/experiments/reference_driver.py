"""Measure the frozen Python reference without modifying its source tree."""
import json
from pathlib import Path
import sys
import time


def main():
    reference=Path(sys.argv[1])
    graph_file=Path(sys.argv[2]);args=json.loads(sys.argv[3])
    # Explicit path import, no use of native compiler/runtime modules.
    sys.path.insert(0,str(reference))
    from runtime.engine import Engine
    start=time.perf_counter_ns()
    graph=json.loads(graph_file.read_text(encoding="utf-8"))
    parsed=time.perf_counter_ns()
    engine=Engine(graph,budget=100_000_000)
    prepared=time.perf_counter_ns()
    ctx=engine.submit(None,args);engine.run()
    executed=time.perf_counter_ns()
    result=engine.export(engine.result(ctx))
    print(json.dumps({"ok":result["status"]=="returned","value":result["value"],
                      "status":result["status"],"reason":result["reason"],"steps":engine.steps,
                      "timing_ns":{"load_source":parsed-start,"prepare_reference":prepared-parsed,
                                   "execute":executed-prepared}},ensure_ascii=False))

if __name__=="__main__":main()
