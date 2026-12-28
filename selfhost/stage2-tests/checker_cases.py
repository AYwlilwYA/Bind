"""Independent stage0-vs-Bind-checker source-admission regression corpus."""
import copy
import json
import os
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
BIN=ROOT/"build/bind"
CHECKER=ROOT/"compiler/checker.json"

def C(v):return {"op":"const","value":v}
def R(k):return {"op":"ref","id":k}
def P(n,*args):return {"op":"prim","name":n,"args":list(args)}
def E(k,v):return {"port":k,"value":v}
def Call(t,*args):return {"op":"call","target":t,"args":list(args)}
def B(k,v):return {"op":"bind","target":k,"value":v}
def End(v,**kw):return {"op":"end","value":v,**kw}
def F(params,ret,*body,**kw):return {"params":params,"returns":ret,"body":list(body),**kw}
def act(mode,cond,b,otherwise=None):
    return {"op":"activate","mode":mode,"cond":cond,"body":b,**({"else":otherwise} if otherwise is not None else {})}
def G(main,**defs):return {"schema":1,"entry":"main","defs":{"main":main,**defs}}
def stable():
    return G(F({},"i64",End(Call("diff",E("right",C(2)),E("left",C(7))))),
             diff=F({"right":"i64","left":"i64"},"i64",End(P("sub",R("left"),R("right")))))
def positive():
    return {
        "stable_reverse_ports":stable(),
        "branch_join":G(F({"flag":"bool"},"i64",act("once",R("flag"),[B("x",C(3))],[B("x",C(4))]),End(R("x")))),
        "branch_one_returns":G(F({"flag":"bool"},"i64",act("once",R("flag"),[End(C(5))],[B("x",C(4))]),End(R("x")))),
        "loop":G(F({"n":"i64"},"i64",B("i",C(0)),B("sum",C(0)),act("keep",P("lt",R("i"),R("n")),[B("sum",P("add",R("sum"),R("i"))),B("i",P("add",R("i"),C(1)))]),End(R("sum")))),
        "record_list":G(F({},{"record":{"xs":{"list":"i64"},"label":"text"}},
                          End({"op":"record","fields":{"xs":{"op":"list","items":[C(1),C(2)]},"label":C("v")}}))),
        "structural_call":G(F({},"i64",End(Call("read",E("x",C({"item":[5,6]}))))),
                               read=F({"x":{"record":{"item":{"list":"i64"}}}},"i64",End(P("get",P("get",R("x"),C("item")),C(1))))),
        "empty_metadata":G(F({},"unit",End(C(None)),type_params=[],exits=["value"])),
        "record_helpers":G(F({"m":"any"},"any",B("x",P("put",R("m"),C("q"),C(1))),B("y",P("drop_key",R("x"),C("q"))),End(P("keys",R("y"))))),
        "text_helpers":G(F({},"text",End(P("join_text",C(["a","b"]),C(":"))))),
        "self_type_escape":G(F({},"i64",End(Call("a/b~c"))),**{"a/b~c":F({},"i64",End(C(2)))})
    }

def negative():
    # name -> (graph, expected Bind checker code, native expected code or
    # None for deliberately rejected features outside this stage subset)
    tests={}
    def add(name,g,c,native="same"):tests[name]=(g,c,c if native=="same" else native)
    g=stable();g.pop("defs");add("missing_defs",g,"E_SCHEMA")
    g=stable();g["schema"]=True;add("schema_bool",g,"E_SCHEMA")
    g=stable();g["entry"]="unknown";add("unknown_entry",g,"E_REF")
    g=stable();g["defs"]["diff"]["returns"]="wrong";add("bad_return_type",g,"E_TYPE")
    g=stable();g["defs"]["main"]["body"]=[];add("missing_end",g,"E_END")
    g=stable();g["defs"]["main"]["body"][0]["value"]["args"].pop();add("missing_port",g,"E_PORT")
    g=stable();g["defs"]["main"]["body"][0]["value"]["args"][1]["port"]="right";add("duplicate_port",g,"E_PORT")
    g=stable();g["defs"]["main"]["body"][0]["value"]["args"][0]["port"]="unknown";add("wrong_port",g,"E_PORT")
    g=stable();g["defs"]["main"]["body"][0]["value"]["target"]="lost";add("unknown_def",g,"E_REF")
    g=stable();g["defs"]["main"]["body"][0]["value"]["args"][0]["value"]=C(False);add("arg_type",g,"E_TYPE")
    add("bad_ref",G(F({},"i64",End(R("missing")))),"E_REF")
    add("unbound_after_drop",G(F({},"i64",B("x",C(1)),B("x",None),End(R("x")))),"E_REF")
    add("rebind_type",G(F({},"i64",B("x",C(1)),B("x",C(True)),End(R("x")))),"E_TYPE")
    add("branch_missing",G(F({},"i64",act("once",C(True),[B("x",C(1))]),End(R("x")))),"E_REF")
    add("loop_reentry",G(F({},"unit",B("x",C(True)),act("keep",R("x"),[B("x",None)]),End(C(None)))),"E_REF")
    add("cond_type",G(F({},"unit",act("once",C(9),[]),End(C(None)))),"E_TYPE")
    add("bad_mode",G(F({},"unit",act("unknown",C(True),[]),End(C(None)))),"E_SCHEMA")
    add("end_target",G(F({},"unit",End(C(None),target="other"))),"E_END")
    add("end_reason",G(F({},"unit",End(C(None),reason="other"))),"E_END")
    add("return_value_type",G(F({},"i64",End(C("wrong")))),"E_TYPE")
    add("record_unknown_field",G(F({},"any",End(P("get",C({"x":1}),C("missing"))))),"E_REF")
    add("append_wrong_type",G(F({},"any",End(P("append",C([1]),C("wrong"))))),"E_TYPE")
    add("scalar_get",G(F({},"any",End(P("get",C(3),C(0))))),"E_TYPE")
    add("primitive_arity",G(F({},"i64",End(P("add",C(1))))),"E_PORT")
    add("primitive_unknown",G(F({},"i64",End(P("not-a-primitive")))),"E_REF")
    add("keys_wrong_type",G(F({},"any",End(P("keys",C(1))))),"E_TYPE")
    add("put_list_wrong_idx",G(F({},"any",End(P("put",C([1]),C("key"),C(2))))),"E_TYPE")
    add("slice_wrong_type",G(F({},"any",End(P("slice",C(7),C(0),C(1))))),"E_TYPE")
    add("join_text_wrong_item",G(F({},"any",End(P("join_text",C([1]),C(","))))),"E_TYPE")
    add("malformed_expression",G(F({},"any",End({"op":"const"}))),"E_SCHEMA")
    add("unknown_expression",G(F({},"any",End({"op":"nonsense"}))),"E_OP")
    add("malformed_body",G(F({},"unit",{"op":"unknown"})),"E_OP")
    add("unsupported_generic",G(F({"x":"T"},"T",End(R("x")),type_params=["T"])),"E_UNSUPPORTED",None)
    add("unsupported_multi_exit",G(F({},"unit",End(C(None),reason="yes"),exits=["yes"])),"E_UNSUPPORTED",None)
    add("unsupported_closure",G(F({},"any",End({"op":"closure","target":"child","captures":[]})),child=F({},"unit",End(C(None)))),"E_UNSUPPORTED",None)
    add("unsupported_heap",G(F({},"any",End(P("alloc",C(1))))),"E_UNSUPPORTED",None)
    add("unsupported_async",G(F({},"any",{"op":"wait","event":"e","target":"r","timeout":C(1)},End(R("r")))),"E_UNSUPPORTED",None)
    add("unsupported_atomic",G(F({},"unit",{"op":"atomic","body":[]},End(C(None)))),"E_UNSUPPORTED",None)
    g=stable();g["imports"]={};add("unsupported_import",g,"E_UNSUPPORTED",None)
    return tests

def shuffle(x,rng):
    if isinstance(x,dict):
        entries=list(x.items());rng.shuffle(entries);return {k:shuffle(v,rng) for k,v in entries}
    if isinstance(x,list):return [shuffle(v,rng) for v in x]
    return x

class BindCheckerDifferential(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert BIN.exists(),"build/bind required"
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(prefix="bind-checker-corpus-");self.addCleanup(tmp.cleanup)
        self.source=Path(tmp.name)/"source.json";self.args=Path(tmp.name)/"args.json"
    def run_case(self,g):
        self.source.write_text(json.dumps(g,ensure_ascii=False),encoding="utf-8")
        self.args.write_text(json.dumps({"source":g},ensure_ascii=False),encoding="utf-8")
        # Compiler implementation is stage0-seeded, not the input being checked.
        p=subprocess.run([str(BIN),"run",str(CHECKER),"--args-file",str(self.args),"--budget","100000000"],
                         text=True,capture_output=True,timeout=120)
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        r=json.loads(p.stdout)
        self.assertTrue(r["ok"],r)
        native=subprocess.run([str(BIN),"check",str(self.source)],text=True,capture_output=True,timeout=30)
        return r["value"],json.loads(native.stdout)
    def test_positive(self):
        for name,g in positive().items():
            with self.subTest(name=name):
                checked,native=self.run_case(g);self.assertEqual(checked,{"ok":True});self.assertTrue(native["ok"],native)
    def test_negative_and_deliberate_subset(self):
        for name,(g,code,native_code) in negative().items():
            with self.subTest(name=name):
                checked,native=self.run_case(g)
                self.assertFalse(checked["ok"],checked);self.assertEqual(checked["code"],code,checked)
                self.assertTrue(checked["path"]);self.assertTrue(checked["error"])
                if native_code:
                    self.assertFalse(native["ok"],native);self.assertEqual(native["code"],native_code,native)
                    self.assertEqual(checked["path"],native["path"],(checked,native))
    def test_key_order(self):
        rng=random.Random(90177)
        for i in range(25):
            checked,native=self.run_case(shuffle(stable(),rng));self.assertEqual(checked,{"ok":True});self.assertTrue(native["ok"])
    def test_checker_self_and_components(self):
        # Source graphs are values only: this is actual checker-on-checker.
        for filename in ("checker.json","lowerer.json","codegen.json","linker.json"):
            source=ROOT/"compiler"/filename
            if filename!="checker.json" and not source.exists():continue
            checked,native=self.run_case(json.loads(source.read_text()))
            self.assertEqual(checked,{"ok":True},(filename,checked));self.assertTrue(native["ok"],native)

if __name__=="__main__":unittest.main()
