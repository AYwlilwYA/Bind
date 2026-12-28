"""Actual Bind lowering -> independently verified loaded IR.

Python authors fixtures and asserts, never lowers the target graph.
The stage0 translate command executes only as separate differential oracle
*after* Bind lowering has already produced an artifact.
"""
import copy
import json
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
BIN=ROOT/"build/bind"
LOWER=ROOT/"compiler/lowerer.json"
CHECKER=ROOT/"compiler/checker.json"

def C(x):return {"op":"const","value":x}
def R(x):return {"op":"ref","id":x}
def P(name,*args):return {"op":"prim","name":name,"args":list(args)}
def Call(target,**args):return {"op":"call","target":target,"args":[{"port":k,"value":v} for k,v in args.items()]}
def B(k,v):return {"op":"bind","target":k,"value":v}
def End(v):return {"op":"end","value":v}
def If(cond,yes,no=()):return {"op":"activate","mode":"once","cond":cond,"body":list(yes),"else":list(no)}
def While(cond,body):return {"op":"activate","mode":"keep","cond":cond,"body":list(body)}
def F(params,ret,body):return {"params":params,"returns":ret,"body":body}
def Rec(**fields):return {"op":"record","fields":fields}
def L(*items):return {"op":"list","items":list(items)}

def fixture():
    return {"schema":1,"entry":"main","defs":{
        "subtract/~π":F({"right":"i64","left":"i64"},"i64",[End(P("sub",R("left"),R("right")))]),
        "main":F({"size":"i64"},"any",[
            B("idx",C(0)),B("total",C(0)),
            While(P("lt",R("idx"),R("size")),[
                B("idx",P("add",R("idx"),C(1))),
                B("total",P("add",R("total"),R("idx")))]),
            If(P("gt",R("size"),C(5)),[B("result",Call("subtract/~π",right=C(2),left=R("total")))],
               [B("result",Call("subtract/~π",right=R("total"),left=C(100)))]),
            B("bound",C("old")),B("bound",None),B("bound",C("new")),
            End(Rec(**{
                "a/~字段":L(R("result"),R("bound")),
                "short":P("and",C(False),P("eq",P("div",C(1),C(0)),C(1))),
                "second":P("or",C(True),P("eq",P("div",C(1),C(0)),C(1))),
                "helpers":P("keys",P("put",C({"b":2}),C("a"),C(1)))
            }))
        ])}}
class BindLowererTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/"build");self.d=Path(self.temp.name)
    def tearDown(self):self.temp.cleanup()
    def call(self,*args,ok=True):
        r=subprocess.run([str(BIN),*map(str,args)],cwd=ROOT,text=True,capture_output=True,timeout=180)
        self.assertEqual(r.returncode,0 if ok else 1,(r.stdout[-3000:],r.stderr[-3000:]))
        response=json.loads(r.stdout);self.assertEqual(response["ok"],ok,response)
        return response
    def file(self,name,x):
        p=self.d/name;p.write_text(json.dumps(x,ensure_ascii=False,separators=(",",":")));return p
    def lower(self,graph,check=True):
        arg=self.file("source-args.json",{"source":graph})
        if check:self.assertEqual(self.call("run",CHECKER,"--args-file",arg,"--budget",1000000000)["value"],{"ok":True})
        return self.call("run",LOWER,"--args-file",arg,"--budget",1000000000)["value"]
    def test_real_multifunction_lower_execution_and_exact_source_paths(self):
        graph=fixture();p=self.file("fixture.json",graph)
        ir=self.lower(graph);self.assertEqual(ir,self.call("translate",p)["ir"])
        program=self.file("generated-ir.json",ir)
        for size,expect in ((10,53),(3,94)):
            row=self.call("run-ir",program,"--args",json.dumps({"size":size}))
            self.assertEqual(row["mode"],"loaded_ir_vm")
            self.assertIn("verify_ir",row["timing_ns"]);self.assertNotIn("lower",row["timing_ns"])
            self.assertEqual(row["value"],{"a/~字段":[expect,"new"],"short":False,"second":True,"helpers":["a","b"]})
        # Raw source cannot sneak through the distinct run-ir transport.
        self.call("run-ir",p,"--args",'{"size":10}',ok=False)
        bad=copy.deepcopy(ir)
        for fn in bad["functions"]:
            if fn["id"]=="main":
                jump=next(x for x in fn["code"] if x["op"]=="jump_false");jump["a"]=1000000000
        self.call("run-ir",self.file("malformed-ir.json",bad),"--args",'{"size":10}',ok=False)
    def test_exact_self_and_compiler_component_outputs(self):
        for p in (LOWER,CHECKER,ROOT/"compiler/codegen.json",ROOT/"compiler/linker.json"):
            with self.subTest(component=p.name):
                graph=json.loads(p.read_text())
                ir=self.lower(graph,check=False)
                self.assertEqual(ir,self.call("translate",p)["ir"])
                self.assertEqual(len(ir["functions"]),len(graph["defs"]))
    def test_lower_rejects_unsupported_and_bad_edges(self):
        graph=fixture()
        graph["defs"]["main"]["body"][0]["value"]={"op":"closure","target":"main","captures":[]}
        rejected=self.lower(graph,check=False)
        self.assertIs(rejected["ok"],False);self.assertEqual(rejected["code"],"E_UNSUPPORTED")
        graph=fixture();graph["defs"]["main"]["body"][3]["body"][0]["value"]["args"][1]["port"]="right"
        rejected=self.lower(graph,check=False)
        self.assertIs(rejected["ok"],False);self.assertEqual(rejected["code"],"E_PORT")
        graph=fixture();graph["defs"]["main"]["body"][0]["value"]=R("missing")
        rejected=self.lower(graph,check=False)
        self.assertIs(rejected["ok"],False);self.assertEqual(rejected["code"],"E_REF")
if __name__=="__main__":unittest.main()
