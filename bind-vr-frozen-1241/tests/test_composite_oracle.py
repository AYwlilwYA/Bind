"""Quick end-to-end regression of the same graph as the full 10k experiment."""
from pathlib import Path
import json
import subprocess
import sys
import unittest

from experiments.composite_oracle import graph_wave,threaded,durable_handoff

ROOT=Path(__file__).resolve().parents[1]


class CompositeOracleTests(unittest.TestCase):
    def test_actual_cli_user_entry_dynamic_event_and_cells(self):
        args={"ids":[1,2,3],"initial":10,"counter":"count","workers":2,"pending":4,
              "cancel_mod":0,"append_event":True}
        cmd=[sys.executable,"-m","runtime.cli","--compact","run","examples/composite_tasks.json",
             "--args",json.dumps(args),"--cells",'{"count":0}',
             "--post",'[{"event":"append","value":[4,5],"delay":1}]']
        run=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,timeout=30)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        data=json.loads(run.stdout)
        self.assertEqual(data["cells"],{"count":5})
        self.assertEqual(data["metrics"]["spawns"],5)
        self.assertEqual([r["value"]["id"] for r in data["outcome"]["value"]],[1,2,3,4,5])
        self.assertEqual([r["value"]["value"] for r in data["outcome"]["value"]],[12,14,17,21,11])
        self.assertTrue(data["execution"]["quiescent"])

    def test_same_graph_closure_workers_and_explicit_durable_handoff(self):
        cooperative=graph_wave(100)
        self.assertEqual(cooperative["registered"],131)
        threads,store,values=threaded(100,4)
        self.assertEqual(threads["registered"],137)
        self.assertGreaterEqual(threads["actual_worker_threads"],2)
        receipt=durable_handoff(store,values)
        self.assertEqual(receipt["values"],len(values))
        self.assertEqual(receipt["sum"],sum(values))
        self.assertEqual(receipt["debits"],1)
        self.assertEqual(receipt["process_exit"],73)


if __name__=="__main__":unittest.main()
