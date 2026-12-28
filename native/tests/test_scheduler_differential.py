"""Frozen Python vs actual native cooperative scheduler, same graph/input.
Opaque context IDs, instruction counts and concurrent serialization order are
not compared as if they were stable business data. Time, status, values,
error codes, effect events and independently counted cell revisions are.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
BIN=ROOT/"build/bind"
REF=Path(os.environ.get("BIND_VR_REFERENCE",str(ROOT.parent/"bind-vr-frozen-1241"))).resolve()
REFERENCE=r"""
import json,sys
from runtime.engine import Engine
from runtime.concurrency import CellStore
graph=json.load(open(sys.argv[1]))
args,initial,posts=json.loads(sys.argv[2]),json.loads(sys.argv[3]),json.loads(sys.argv[4])
cells=CellStore()
for key,val in initial.items():cells.create(key,val)
engine=Engine(graph,cells=cells)
cid=engine.submit(args=args)
for event in posts:engine.post(cid,**event)
metrics=engine.run()
print(json.dumps(dict(outcome=engine.export(engine.result(cid)),cells={k:engine.export(cells.read(k)) for k in initial},events=engine.events,late_events=engine.late_events,commits=engine.commit_receipts,execution=metrics)))
"""

def native(source,args,cells,posts):
    cmd=[BIN,"run",source,"--scheduler","--args",json.dumps(args),"--cells",json.dumps(cells),"--post",json.dumps(posts)]
    r=subprocess.run(list(map(str,cmd)),cwd=ROOT,text=True,capture_output=True,timeout=90)
    if r.returncode:raise AssertionError(f"native {r.returncode}: {r.stdout[:2000]} {r.stderr[:2000]}")
    return json.loads(r.stdout)

def python_ref(source,args,cells,posts):
    r=subprocess.run([sys.executable,"-B","-c",REFERENCE,str(source),json.dumps(args),json.dumps(cells),json.dumps(posts)],cwd=REF,text=True,capture_output=True,timeout=90,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
    if r.returncode:raise AssertionError(f"reference {r.returncode}: {r.stdout[:2000]} {r.stderr[:2000]}")
    return json.loads(r.stdout)

@unittest.skipUnless((REF/"runtime/engine.py").is_file(),"frozen Python reference not available")
class SchedulerDifferential(unittest.TestCase):
    def compare_wave(self,native,ref,cancel_mod,ids):
        count=sum(1 for i in ids if not cancel_mod or i%cancel_mod)
        self.assertEqual(native["cells"],{"total":count})
        self.assertEqual(ref["cells"],{"total":count})
        def outcomes(result):
            root=result["outcome"]
            self.assertEqual(root["status"],"returned")
            values=root["value"]
            self.assertEqual(len(values),len(ids))
            for ident,row in zip(ids,values):
                if cancel_mod and ident%cancel_mod==0:
                    self.assertEqual(row["status"],"cancelled")
                    self.assertEqual(row["error"]["code"],"E_CANCELLED")
                    self.assertEqual(row["commits"],[])
                else:
                    self.assertEqual(row["status"],"returned")
                    self.assertEqual(row["value"]["id"],ident)
                    self.assertEqual(len(row["commits"]),1)
            return root["time"],[(r["status"],r["version"],r["reason"],r["value"],r["time"],None if r["error"] is None else r["error"]["code"]) for r in values]
        self.assertEqual(outcomes(native),outcomes(ref))
        for d in (native,ref):
            receipts=d["commits"]
            self.assertEqual(len(receipts),count)
            self.assertEqual(sorted(x["writes"]["total"] for x in receipts),list(range(1,count+1)))
            for r in receipts:
                self.assertTrue(r["committed"])
                self.assertEqual(r["reads"]["total"]+1,r["writes"]["total"])
            self.assertEqual(d["execution"]["active"],0)
            self.assertTrue(d["execution"]["quiescent"])
        # These emitted/late events carry ordinary JSON payload. Context IDs are
        # process-specific opaque identities and are normalized, not compared.
        self.assertEqual([(x["event"],x["value"],x["time"]) for x in native["events"]],[(x["event"],x["value"],x["time"]) for x in ref["events"]])
        self.assertEqual([(x["event"],x["value"],x["time"]) for x in native["late_events"]],[(x["event"],x["value"],x["time"]) for x in ref["late_events"]])

    def test_original_composite_wave_9_cases_270_workers(self):
        source=REF/"examples/composite_tasks.json"
        ids=list(range(1,31))
        for workers in (1,4,8):
            for cancel_mod in (0,3,7):
                with self.subTest(workers=workers,cancel_mod=cancel_mod):
                    args=dict(append_event=True,cancel_mod=cancel_mod,counter="total",ids=ids,initial=0,pending=100,workers=workers)
                    self.compare_wave(native(source,args,{"total":0},[]),python_ref(source,args,{"total":0},[]),cancel_mod,ids)

    def test_wait_event_and_emit_exact_order(self):
        const=lambda v:{"op":"const","value":v}
        ref=lambda name:{"op":"ref","id":name}
        def fn(body):return {"params":{},"returns":"any","body":body}
        source={"schema":1,"entry":"main","defs":{
            "main":fn([{"op":"wait","event":"incoming","target":"r","timeout":const(3)},{"op":"emit","event":"out","value":ref("r")},{"op":"end","value":ref("r")}])
        }}
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"wait.json"
            path.write_text(json.dumps(source))
            for posts,expected in [
                ([],{"status":"timeout","value":None}),
                ([dict(event="incoming",value=7,delay=2)],{"status":"event","value":7}),
                ([dict(event="incoming",value=9,delay=3,priority=5)],{"status":"event","value":9}),
                ([dict(event="incoming",value=9,delay=3,priority=15)],{"status":"timeout","value":None}),
                ([dict(event="incoming",value=11,delay=4)],{"status":"timeout","value":None}),
            ]:
                with self.subTest(posts=posts):
                    a,b=native(path,{}, {},posts),python_ref(path,{}, {},posts)
                    self.assertEqual(a["outcome"],b["outcome"])
                    self.assertEqual(a["outcome"]["value"],expected)
                    self.assertEqual(a["events"],b["events"])
                    self.assertEqual(a["late_events"],b["late_events"])

if __name__=="__main__":
    unittest.main()
