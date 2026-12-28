"""Run the two *unmodified* frozen VR tests, plus observe their Scan checkpoint.

Python here is independent reference evidence only. Native counterpart is
tests/test_v11_legacy.cpp, which reads the identical frozen graph directly.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
REF=Path(os.environ.get("BIND_VR_REFERENCE",str(ROOT.parent/"bind-vr-frozen-1241"))).resolve()
EXPECTED_SHA="69b440474fd490693139b414f96bbe6d703b366e47d115a09087f71c7fc8ec94"

def main():
    path=REF/"examples/legacy_combined.json"
    assert hashlib.sha256(path.read_bytes()).hexdigest()==EXPECTED_SHA
    sys.path.insert(0,str(REF))
    spec=importlib.util.spec_from_file_location("frozen_legacy_tooling",REF/"tests/test_legacy_tooling.py")
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    cases=["test_closures_recursion_cancellation_and_explicit_gc","test_scan_early_exit_errors_cancel_and_graph_change"]
    suite=unittest.TestSuite(module.LegacyUnified(case) for case in cases)
    report=unittest.TextTestRunner(verbosity=2).run(suite)
    if not report.wasSuccessful():raise SystemExit(1)
    source=json.loads(path.read_text())
    engine=module.Engine(source)
    ctx=engine.submit("Scan",{"input":[["more"]*1000]})
    engine.run(max_steps=20)
    state=engine.contexts[ctx]
    locals={k:engine.heap.get(v) for k,v in state.locals.items()}
    nodes=[]
    for gen in state.driver.stack:
        if gen.gi_frame is None:continue
        frame=gen.gi_frame;node=frame.f_locals.get("node")
        if isinstance(node,dict):
            nodes.append({"generator":frame.f_code.co_name,"op":node.get("op"),"name":node.get("name")})
    assert engine.steps==20 and locals=={"input":[["more"]*1000],"row_index":0,"row":["more"]*1000,"cell_index":0}
    assert nodes[-1]=={"generator":"_expr","op":"prim","name":"len"}
    assert engine.cancel(ctx)
    engine.run()
    assert engine.result(ctx)["status"]=="cancelled" and not engine.contexts
    engine.release_result(ctx);gc=engine.collect();assert gc["live"]==0
    print(json.dumps({"frozen_graph_sha256":EXPECTED_SHA,"unmodified_reference_tests":report.testsRun,
          "scan":{"python_ast_ticks":20,"checkpoint":{"row_index":0,"row_len":1000,"cell_index":0,
          "item_bound":False,"deepest_generator":nodes[-1],"generator_stack":nodes},
          "status":"cancelled","heap_live":gc["live"]}},separators=(",",":")))
if __name__=="__main__":main()
