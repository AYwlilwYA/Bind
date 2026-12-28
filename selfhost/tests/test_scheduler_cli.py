"""Real native scheduler CLI against same frozen VR source and inputs."""
import json
from pathlib import Path
import tempfile
import unittest
from test_cli_differential import ROOT,BIN,REF,command


@unittest.skipUnless((REF/"runtime/engine.py").is_file(),"frozen Python reference required")
class SchedulerCLI(unittest.TestCase):
    def reference(self,graph,args,*,cells=None,post=None):
        import sys
        argv=[sys.executable,"-B","-m","runtime.cli","--compact","run",graph,"--args",json.dumps(args)]
        if cells is not None:argv+=["--cells",json.dumps(cells)]
        if post is not None:argv+=["--post",json.dumps(post)]
        return command(argv,REF)

    def native(self,graph,args,*,cells=None,post=None):
        argv=[BIN,"run",graph,"--args",json.dumps(args),"--scheduler"]
        if cells is not None:argv+=["--cells",json.dumps(cells)]
        if post is not None:argv+=["--post",json.dumps(post)]
        return command(argv)

    def test_event_wait_timeout_and_no_aot_vm_fallback(self):
        def ref(n):return {"op":"ref","id":n}
        graph={"schema":1,"entry":"main","defs":{"main":{"params":{},"returns":"any","body":[
            {"op":"wait","event":"reply","target":"received","timeout":{"op":"const","value":3}},
            {"op":"end","value":ref("received")}]}}}
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/"wait.json";source.write_text(json.dumps(graph))
            for delayed,expected in ((2,{"status":"event","value":42}),(4,{"status":"timeout","value":None})):
                post=[{"event":"reply","value":42,"delay":delayed}]
                reference=self.reference(source,{},post=post)
                native=self.native(source,{},post=post)
                self.assertEqual(native["mode"],"native_scheduler")
                self.assertEqual(reference["outcome"]["value"],expected)
                self.assertEqual(native["value"],expected)
                self.assertEqual(native["outcome"]["time"],reference["outcome"]["time"])
                self.assertTrue(native["execution"]["quiescent"])
            plain=command([BIN,"run",source],expect=1)
            self.assertFalse(plain["ok"])
            # The compiled subset explicitly refuses event/Wait bytecode;
            # never compile an interpreter into the AOT artifact.
            artifact=Path(d)/"not-aot"
            failed=command([BIN,"compile",source,artifact],expect=1)
            self.assertFalse(failed["ok"]);self.assertFalse(artifact.exists())

    def test_same_graph_dynamic_append_and_atomic_results(self):
        graph=REF/"examples/composite_tasks.json"
        args={"ids":[1,2,3],"initial":10,"counter":"count","workers":2,
              "pending":8,"cancel_mod":0,"append_event":True}
        post=[{"event":"append","value":[4,5],"delay":1}]
        initial={"count":0}
        reference=self.reference(graph,args,cells=initial,post=post)
        result=self.native(graph,args,cells=initial,post=post)
        expected=[{"id":1,"retried":False,"value":12},
                  {"id":2,"retried":False,"value":14},
                  {"id":3,"retried":False,"value":17},
                  {"id":4,"retried":False,"value":21},
                  {"id":5,"retried":False,"value":11}]
        self.assertEqual([row["value"] for row in reference["outcome"]["value"]],expected)
        self.assertEqual([row["value"] for row in result["value"]],expected)
        self.assertEqual(result["cells"],reference["cells"])
        self.assertEqual(result["cells"],{"count":5})
        self.assertEqual(len(result["commits"]),5)
        self.assertEqual(result["execution"]["active"],0)
        self.assertEqual(result["execution"]["scheduled"],0)
        self.assertEqual(result["execution"]["ready"],0)
        self.assertEqual(result["outcome"]["version"],reference["outcome"]["version"])


if __name__=="__main__":unittest.main()
