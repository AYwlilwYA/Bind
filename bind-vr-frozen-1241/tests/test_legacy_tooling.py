"""Independent V2 behavior oracles, driven by the new unified Bind engine."""
from copy import deepcopy
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from runtime.checker import check, CheckError
from runtime.engine import Engine
from runtime.versioning import VersionStore
from examples.build_examples import const, end

ROOT=Path(__file__).resolve().parents[1]
COMBINED=ROOT/"examples/legacy_combined.json"
CLOSURES=ROOT/"examples/legacy_closures.json"
SCAN=ROOT/"examples/legacy_scan.json"
STDLIB=ROOT/"stdlib/core.json"
EDIT_PATH=["defs","Demo","body",4,"value","args",0,"value","value"]


def load(path=COMBINED):
    return json.loads(path.read_text(encoding="utf-8"))


def cli(*args,exit=0):
    r=subprocess.run([sys.executable,"-m","runtime.cli","--compact",*map(str,args)],
                     cwd=ROOT,text=True,capture_output=True,timeout=45)
    if r.returncode!=exit:raise AssertionError(f"{args}: {r.returncode}\n{r.stdout}\n{r.stderr}")
    return json.loads(r.stdout if exit==0 else r.stderr)


def shuffle(value,rng):
    if type(value) is dict:
        items=list(value.items());rng.shuffle(items)
        return {k:shuffle(v,rng) for k,v in items}
    if type(value) is list:return [shuffle(v,rng) for v in value]
    return value


# Exact fixtures from the old verify.py, not output extracted from a new VM.
SCAN_CASES=[
    ([["more","skip",{"fault":"bad"}],[],["more","found"],{"fault":"bad"}],"ok","found"),
    ([["more",{"fault":"read failed"}]],"error",{"fault":"read failed"}),
    ([[],["more"]],"ok","not-found"),
    ([{"fault":"row read"}],"error",{"fault":"row read"}),
]


class LegacyCLI(unittest.TestCase):
    def test_cli_real_check_map_bind_run_and_overlay_restore(self):
        checked=cli("check",CLOSURES)
        self.assertEqual(checked["status"],"checked")
        mapped=cli("map",CLOSURES)
        self.assertIn("F",mapped["analysis"]["definitions"]["F"]["calls"])
        self.assertEqual(cli("run",CLOSURES)["outcome"]["value"],{"before":16,"after":26})
        with tempfile.TemporaryDirectory() as d:
            old=Path(d)/"edited.json";new=Path(d)/"unbound.json"
            changed=cli("bind",CLOSURES,"--path",json.dumps(EDIT_PATH),"--value","30","--output",old)
            self.assertNotEqual(changed["version"],checked["version"])
            self.assertEqual(cli("run",old)["outcome"]["value"],{"before":16,"after":36})
            source=old.read_bytes()
            cli("bind",old,"--path",json.dumps(EDIT_PATH),"--value","31","--output",old,exit=1)
            self.assertEqual(old.read_bytes(),source)
            cli("bind",old,"--path",json.dumps(EDIT_PATH),"--value","null","--output",new)
            self.assertEqual(cli("check",new)["graph_hash"],checked["graph_hash"])
            self.assertEqual(cli("run",new)["outcome"]["value"],{"before":16,"after":26})
            self.assertEqual(cli("run",CLOSURES)["outcome"]["value"],{"before":16,"after":26})
        self.assertEqual(cli("run",SCAN,"--args",json.dumps({"input":SCAN_CASES[0][0]}))["outcome"]["value"],"found")

    def test_real_stdlib_generics_dynamic_collections(self):
        e=Engine(load(STDLIB))
        for values in ([],[7],list(range(100))):
            self.assertEqual(e.call("List.sum",{"xs":values}),sum(values))
            self.assertEqual(e.call("List.map_plus",{"xs":values,"n":2}),[v+2 for v in values])
        self.assertEqual(e.call("List.positive",{"xs":[-2,0,3,-1,5]}),[3,5])
        self.assertEqual(e.call("List.append",{"xs":[1,2],"item":3}),[1,2,3])
        self.assertEqual(e.call("List.remove",{"xs":[1,2,3],"index":1}),[1,3])
        # Same generic definition instantiated on values of different types.
        a=e.call("Box.make",{"value":"text"})
        b=e.call("Box.make",{"value":123})
        self.assertEqual(e.call("Box.get",{"cell":a}),"text")
        self.assertEqual(e.call("Box.get",{"cell":b}),123)


class LegacyUnified(unittest.TestCase):
    def test_closures_recursion_cancellation_and_explicit_gc(self):
        vm=Engine(load(),budget=5_000_000)
        self.assertEqual(vm.call("Demo"),{"before":16,"after":26})
        a=vm.submit("Make",{"initial":10});b=vm.submit("Make",{"initial":100});vm.run()
        av,bv=vm.result(a)["value"],vm.result(b)["value"]
        self.assertEqual(vm.call(av["f"],{"n":3}),16)
        vm.call(av["set"],{"value":20})
        self.assertEqual(vm.call(av["f"],{"n":3}),26)
        self.assertEqual(vm.call(bv["f"],{"n":3}),106)
        x=vm.submit(av["f"],{"n":500});y=vm.submit(bv["f"],{"n":20})
        vm.run(max_steps=40)
        self.assertTrue(vm.cancel(x))
        vm.run()
        self.assertEqual(vm.result(x)["status"],"cancelled")
        self.assertEqual(vm.result(y)["value"],310)
        self.assertFalse(vm.contexts)
        self.assertEqual(vm.call(av["f"],{"n":0}),20)
        self.assertEqual(vm.call(av["f"],{"n":10_000}),50_005_020)
        self.assertFalse(vm.contexts)
        self.assertGreaterEqual(vm.metrics["peak_contexts"],10_001)
        # The retained result is an explicit root; release of outer frames
        # alone cannot free the live closure's object/capture edges.
        before=vm.collect()
        self.assertGreater(before["live"],0)
        for cid in list(vm.outcomes):vm.release_result(cid)
        after=vm.collect()
        self.assertEqual(after["live"],0)
        self.assertEqual(vm.heap.stats()["roots"],0)

    def test_scan_early_exit_errors_cancel_and_graph_change(self):
        graph=load();vm=Engine(graph)
        for rows,reason,value in SCAN_CASES:
            ctx=vm.submit("Scan",{"input":rows});vm.run();r=vm.result(ctx)
            self.assertEqual((r["status"],r["reason"],r["value"]),("returned",reason,value))
        pending=vm.submit("Scan",{"input":[["more"]*1000]})
        vm.run(max_steps=20)
        self.assertTrue(vm.cancel(pending))
        vm.run()
        self.assertEqual(vm.result(pending)["status"],"cancelled")
        self.assertFalse(vm.contexts)
        # Change only the inner scan error acceptance edge. The original graph
        # stays untouched and another input still finds the actual winner.
        store=VersionStore(graph,validator=check)
        where=["defs","Scan","body",1,"body",3,"body",2,"else",0,"else",0]
        # Assert exact edit target before binding, so source changes cannot
        # silently turn this into a different experiment.
        with store.pin() as lease:
            raw=lease.graph
            node=raw
            for part in where:node=node[part]
            self.assertEqual(node["op"],"end")
            self.assertEqual(node["reason"],"error")
        store.bind(where,end(const("from-handler"),"ok"),expected_version=store.current)
        changed=Engine(store)
        self.assertEqual(changed.call("Scan",{"input":[[{"fault":"bad cell"}]]}),
                         {"reason":"ok","value":"from-handler"})
        self.assertEqual(changed.call("Scan",{"input":[["found"]]}),{"reason":"ok","value":"found"})

    def test_recursive_json_key_shuffle_200_combined_graph(self):
        rng=random.Random(20261228)
        source=load()
        for i in range(200):
            vm=Engine(shuffle(source,rng))
            self.assertEqual(vm.call("Demo"),{"before":16,"after":26},i)
            for rows,reason,value in SCAN_CASES:
                self.assertEqual(vm.call("Scan",{"input":rows}),{"reason":reason,"value":value},i)
            self.assertFalse(vm.contexts)

    def test_invalid_connections_rejected_by_new_checker(self):
        base=load()
        changes=[]
        def bad(path,value=None,delete=False):
            g=deepcopy(base);item=g
            for part in path[:-1]:item=item[part]
            if delete:del item[path[-1]]
            else:item[path[-1]]=value
            changes.append(g)
        make=["defs","Demo","body",0,"value"]
        bad(make+["target"],"no-such-definition")
        bad(make+["target"],delete=True)
        bad(make+["args"],[])
        bad(make+["args",0,"port"],"not-a-port")
        bad(make+["args"],[{"port":"initial","value":const(10)},{"port":"initial","value":const(20)}])
        bad(["defs","Demo","body",1,"value","name"],"nonexistent-primitive")
        bad(["defs","Demo","body",1,"value","args"],[])
        bad(["defs","Demo","body",1,"value","args",0,"id"],"missing-local")
        bad(["defs","Scan","body",1,"mode"],"unknown")
        bad(["defs","Scan","body",2,"reason"],"not-an-exit")
        bad(["defs","Demo","body",5,"target"],"another-context")
        bad(["defs","Demo","body",0],{"op":"atomic","body":[{"op":"wait","event":"e","target":"v"}]})
        bad(["defs","Demo","body",0],{"op":"join","group":const("fake-group"),"target":"v"})
        bad(["defs","Demo","body",0],{"op":"bind","target":"v","value":{"op":"prim","name":"cell_write","args":[const("shared"),const(1)]}})
        for index,g in enumerate(changes):
            with self.subTest(index=index):
                with self.assertRaises(CheckError):check(g)


if __name__=="__main__":unittest.main()
