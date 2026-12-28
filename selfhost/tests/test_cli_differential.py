"""Same exact Bind graph/input through frozen Python, lowered VM and real AOT.

The Python reference checkout is read-only input and is never used by a
native executable. Assertions compare values and semantic trap codes, not
Python's distinct dispatch counter.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
BIN=ROOT/"build/bind"
REF=Path(os.environ.get("BIND_VR_REFERENCE",str(ROOT.parent/"bind-vr-frozen-1241")))
EXAMPLES=ROOT/"examples"


def command(argv,cwd=ROOT,expect=0,timeout=120):
    r=subprocess.run(list(map(str,argv)),cwd=cwd,text=True,capture_output=True,
                     timeout=timeout,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
    if r.returncode!=expect:
        raise AssertionError(f"{argv}: exit={r.returncode}\n{r.stdout[:3000]}\n{r.stderr[:3000]}")
    return json.loads(r.stdout)


def reference(graph,args,entry=None,expect=0):
    argv=[sys.executable,"-B","-m","runtime.cli","--compact","run",graph,"--args",json.dumps(args)]
    if entry is not None:argv+=["--entry",entry]
    result=command(argv,REF,expect)
    out=result["outcome"]
    if expect:
        return out["error"]["code"]
    return out["value"] if out["reason"]=="value" else {"reason":out["reason"],"value":out["value"]}


def native(graph,args,entry=None,expect=0,budget=None):
    argv=[BIN,"run",graph,"--args",json.dumps(args)]
    if entry is not None:argv+=["--entry",entry]
    if budget is not None:argv+=["--budget",budget]
    return command(argv,expect=expect)


@unittest.skipUnless((REF/"runtime/engine.py").is_file(),"frozen Python reference not available; set BIND_VR_REFERENCE")
class Differential(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work=Path(self.temp.name)

    def compile(self,source,name):
        output=self.work/name
        result=command([BIN,"compile",source,output],timeout=180)
        self.assertEqual(result["mode"],"native_aot")
        self.assertEqual(output.read_bytes()[:4],b"\x7fELF")
        self.assertGreater(result["bytes"],0)
        return output

    def aot(self,artifact,args,expect=0,budget=None):
        argv=[artifact,json.dumps(args)]
        if budget is not None:argv.append(budget)
        # No source graph in the execution arguments; a different cwd also
        # tests that the artifact is not a script/VM that rereads the source.
        return command(argv,self.work,expect)

    def test_cli_core_value_and_stable_port_order_differential_real_elf(self):
        source=EXAMPLES/"native_core.json"
        self.assertEqual(command([BIN,"check",source])["status"],"checked")
        ir=command([BIN,"translate",source])
        self.assertEqual(ir["status"],"translated")
        self.assertIn("functions",ir["ir"])
        expected={"boolean":True,"collection":[1,3],"exact":(1<<63)-1,"generic_i64":17,
                  "generic_text":"text","length":3,"ordered":-2,"rebound":4,"unicode":"你好🧪","unit":None}
        self.assertEqual(reference(source,{}),expected)
        vm=native(source,{})
        self.assertEqual(vm["value"],expected)
        artifact=self.compile(source,"core")
        result=self.aot(artifact,{})
        self.assertEqual(result["value"],expected)
        self.assertEqual(result["steps"],vm["steps"])
        self.assertEqual(result["mode"],"native_aot")
        if shutil.which("readelf") and shutil.which("nm") and shutil.which("objdump"):
            header=subprocess.check_output(["readelf","-h",str(artifact)],text=True)
            self.assertIn("ELF64",header)
            symbols=subprocess.check_output(["nm","-C",str(artifact)],text=True)
            self.assertNotIn("bind::VM::call(",symbols)
            self.assertNotIn("bind::lower(",symbols)
            self.assertIn("bind_aot_fn_",symbols)
            assembly=subprocess.check_output(["objdump","-d",str(artifact)],text=True)
            self.assertIn("bind_aot_fn_",assembly)
        old=artifact.read_bytes()
        command([BIN,"compile",source,artifact],expect=1)
        self.assertEqual(artifact.read_bytes(),old)

    def test_original_legacy_closure_and_scan_same_json(self):
        closures=REF/"examples/legacy_closures.json"
        self.assertEqual(reference(closures,{}),{"before":16,"after":26})
        vm=native(closures,{})
        self.assertEqual(vm["value"],{"before":16,"after":26})
        artifact=self.compile(closures,"closure")
        aot=self.aot(artifact,{})
        self.assertEqual(aot["value"],vm["value"])
        self.assertEqual(aot["steps"],vm["steps"])
        scan=REF/"examples/legacy_scan.json"
        cases=[
            {"input":[["more","skip",{"fault":"bad"}],[],["more","found"],{"fault":"bad"}]},
            {"input":[["more",{"fault":"read failed"}]]},
            {"input":[[],["more"]]},
            {"input":[{"fault":"row read"}]},
        ]
        artifact=self.compile(scan,"scan")
        for args in cases:
            with self.subTest(args=args):
                expected=reference(scan,args)
                vm=native(scan,args)
                aot=self.aot(artifact,args)
                self.assertEqual(vm["value"],expected)
                self.assertEqual(aot["value"],expected)
                self.assertEqual(vm["steps"],aot["steps"])

    def test_traps_and_check_failure_no_artifact(self):
        source=EXAMPLES/"native_traps.json"
        artifact=self.compile(source,"trap")
        cases=({"op":"div","a":1,"b":0},{"op":"add","a":(1<<63)-1,"b":1})
        for args,code in zip(cases,("E_DIV_ZERO","E_OVERFLOW")):
            self.assertEqual(reference(source,args,expect=1),code)
            vm=native(source,args,expect=1)
            aot=self.aot(artifact,args,expect=1)
            self.assertEqual(vm["code"],code)
            self.assertEqual(aot["code"],code)
            self.assertEqual(aot["steps"],vm["steps"])
        args={"op":"add","a":2,"b":3}
        self.assertEqual(native(source,args,budget=1,expect=1)["code"],"E_BUDGET")
        self.assertEqual(self.aot(artifact,args,budget=1,expect=1)["code"],"E_BUDGET")
        self.assertEqual(native(source,args)["value"],5)
        self.assertEqual(self.aot(artifact,args)["value"],5)
        bad=json.loads((EXAMPLES/"native_core.json").read_text())
        bad["defs"]["main"]["body"][1]["value"]["args"].pop()
        invalid=self.work/"invalid.json";invalid.write_text(json.dumps(bad))
        target=self.work/"must-not-exist"
        rejected=command([BIN,"compile",invalid,target],expect=1)
        self.assertFalse(rejected["ok"]);self.assertFalse(target.exists())
        command([BIN,"run",invalid],expect=1)

    def test_dynamic_collection_and_generic_library_through_reference(self):
        library=REF/"stdlib/core.json"
        vectors=[
            ("List.sum",{"xs":[]}),("List.sum",{"xs":list(range(100))}),
            ("List.map_plus",{"xs":[1,3,5],"n":7}),
            ("List.positive",{"xs":[-3,0,4,9]}),
            ("List.remove",{"xs":[1,2,3],"index":1}),
            ("List.append",{"xs":[1,2],"item":3}),
        ]
        for target,args in vectors:
            self.assertEqual(native(library,args,entry=target)["value"],reference(library,args,entry=target))

    def test_deep_recursion_checked_vm_without_native_host_recursion(self):
        p=json.loads((REF/"examples/legacy_closures.json").read_text())
        p["entry"]="Deep"
        p["defs"]["Deep"]={"params":{"n":"i64"},"returns":"i64","body":[
            {"op":"bind","target":"box","value":{"op":"call","target":"Make","args":[{"port":"initial","value":{"op":"const","value":20}}]}},
            {"op":"bind","target":"f","value":{"op":"prim","name":"get","args":[{"op":"ref","id":"box"},{"op":"const","value":"f"}]}},
            {"op":"end","value":{"op":"invoke","value":{"op":"ref","id":"f"},"args":[{"port":"n","value":{"op":"ref","id":"n"}}]}}]}
        graph=self.work/"deep.json";graph.write_text(json.dumps(p))
        args={"n":10_000}
        vm=native(graph,args)
        self.assertEqual(vm["value"],50_005_020)
        self.assertGreaterEqual(vm["peak_frames"],10001)
        self.assertEqual(reference(graph,args),50_005_020)


if __name__=="__main__":unittest.main()
