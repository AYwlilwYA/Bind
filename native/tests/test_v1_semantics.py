"""V1 linker/import semantics through public native CLI, not an alternate VM."""
import copy
import json
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
BIN=ROOT/"build/bind"

def C(v):return {"op":"const","value":v}
def R(v):return {"op":"ref","id":v}
def P(n,*args):return {"op":"prim","name":n,"args":list(args)}
def edge(k,v):return {"port":k,"value":v}
def call(target,*args):return {"op":"call","target":target,"args":list(args)}
def end(v):return {"op":"end","value":v}
def bind(k,v):return {"op":"bind","target":k,"value":v}
def fn(params,returns,body):return {"params":params,"returns":returns,"body":body}
def ref(package,version,definition):return {"package":package,"version":version,"def":definition}
def imp(operation,params,returns):
    return {"package":"BindC","version":"1","operation":operation,"abi":"bind-c-v1","params":params,"returns":returns}
def graph(main,imports=None,**defs):
    g={"schema":1,"entry":"main","defs":{"main":main,**defs}}
    if imports is not None:g["imports"]=imports
    return g

def bundle():
    return {"schema":"bind-bundle-v1","entry":ref("app","1","main"),"packages":[
      {"id":"app","version":"1","exports":[],"modules":{"frontend":{"defs":{
          "main":fn({},"i64",[end(call(ref("math","1","diff"),edge("right",C(2)),edge("left",C(7))))]),
          "unused":fn({},"unit",[end(C(None))])}}}},
      {"id":"math","version":"1","exports":["diff"],"defs":{
          "diff":fn({"left":"i64","right":"i64"},"i64",[end(call("calc",edge("x",R("left")),edge("y",R("right"))))])},
       "modules":{"private":{"defs":{"calc":fn({"x":"i64","y":"i64"},"i64",[end(P("sub",R("x"),R("y")))])}}}},
      {"id":"math","version":"2","exports":["diff"],"defs":{
          "diff":fn({"left":"i64","right":"i64"},"i64",[end(C(999))])}}
    ]}

class V1Semantics(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(prefix="bind-v1-sem-");self.addCleanup(tmp.cleanup)
        self.source=Path(tmp.name)/"graph.json"
        self.assertTrue(BIN.exists(),"build/bind missing")
    def cli(self,g,mode="check",args=()):
        self.source.write_text(json.dumps(g,ensure_ascii=False),encoding="utf-8")
        p=subprocess.run([str(BIN),mode,str(self.source),*args],text=True,capture_output=True,timeout=30)
        try:r=json.loads(p.stdout)
        except Exception:self.fail(f"malformed result: {p.returncode} {p.stdout} {p.stderr}")
        self.assertEqual(p.returncode,0 if r["ok"] else 1,r)
        return r
    def ok(self,g,mode="check",args=()):
        r=self.cli(g,mode,args);self.assertTrue(r["ok"],r);return r
    def bad(self,g,code,mode="check",args=()):
        r=self.cli(g,mode,args);self.assertFalse(r["ok"],r);self.assertEqual(r["code"],code,r);return r

    def test_actual_linked_package_version_and_stable_ports(self):
        b=bundle()
        linked=self.ok(b,"link")["graph"]
        self.assertEqual(linked["entry"],"app@1::main")
        self.assertEqual(set(linked["defs"]),{"app@1::main","math@1::diff","math@1::calc"})
        self.assertEqual(linked["defs"]["app@1::main"]["body"][0]["value"]["target"],"math@1::diff")
        self.assertEqual(self.ok(linked,"run")["value"],5)
        self.assertEqual(self.ok(b,"run")["value"],5)
        # Package array and module storage placement are not bindings.
        h=copy.deepcopy(b);h["packages"].reverse()
        self.assertEqual(self.ok(h,"link")["graph"],linked)
        h=copy.deepcopy(b);m=h["packages"][1];m["defs"].update(m.pop("modules")["private"]["defs"])
        self.assertEqual(self.ok(h,"link")["graph"],linked)

    def test_link_missing_private_version_duplicate_and_no_name_guess(self):
        def target(g):return g["packages"][0]["modules"]["frontend"]["defs"]["main"]["body"][0]["value"]
        for fault in ("missing_version","private","name_only","duplicate_pkg","duplicate_local"):
            b=bundle()
            if fault=="missing_version":target(b)["target"]["version"]="3"
            elif fault=="private":target(b)["target"]["def"]="calc"
            elif fault=="name_only":target(b)["target"]="diff"
            elif fault=="duplicate_pkg":b["packages"].append(copy.deepcopy(b["packages"][1]))
            else:b["packages"][1]["defs"]["calc"]=fn({},"unit",[end(C(None))])
            self.bad(b,"E_LINK","link")

    def test_constants_and_closure_metadata_not_confused(self):
        fake={"op":"call","target":ref("not-installed","999","not-real")}
        b={"schema":"bind-bundle-v1","entry":ref("app","1","main"),"packages":[
            {"id":"app","version":"1","exports":[],"defs":{
                "main":fn({},"any",[end(C(fake))]),
                "other":fn({},"i64",[end(call("not-found"))])}},
        ]}
        linked=self.ok(b,"link")["graph"]
        self.assertEqual(list(linked["defs"]),["app@1::main"])
        self.assertEqual(self.ok(b,"run")["value"],fake)
        # A known callable type's target is a real dependency and uses an exact
        # pinned reference, unlike the same-shaped data record above.
        ctype={"closure":{"target":ref("lib","1","id"),"params":{"x":"i64"},"returns":"i64"}}
        cls={"op":"closure","target":ref("lib","1","id"),"captures":[]}
        b={"schema":"bind-bundle-v1","entry":ref("app","1","main"),"packages":[
            {"id":"app","version":"1","exports":[],"defs":{
                "main":fn({},"i64",[bind("f",call("make")),end({"op":"invoke","value":R("f"),"args":[edge("x",C(9))]})]),
                "make":fn({},ctype,[end(cls)])}},
            {"id":"lib","version":"1","exports":["id"],"defs":{"id":fn({"x":"i64"},"i64",[end(R("x"))])}}
        ]}
        self.assertEqual(self.ok(b,"run")["value"],9)
        linked=self.ok(b,"link")["graph"]
        self.assertEqual(linked["defs"]["app@1::make"]["returns"]["closure"]["target"],"lib@1::id")

    def ffi_graph(self):
        imports={"calc.native":imp("i64_add",{"a":"i64","b":"i64"},"i64")}
        helper=fn({},"i64",[end(call("calc.native",edge("b",C(2)),edge("a",C(7))))])
        return graph(fn({},"i64",[end(call("helper"))]),imports,helper=helper)

    def test_foreign_import_uses_stable_ports_and_derived_effect(self):
        g=self.ffi_graph()
        ir=self.ok(g,"translate")["ir"]
        self.assertEqual(len(ir["imports"]),1)
        i=ir["imports"][0]
        self.assertEqual((i["id"],i["package"],i["version"],i["operation"],i["effect"]),
                         ("calc.native","BindC","1","i64_add","external"))
        self.assertEqual([p["id"] for p in i["ports"]],["a","b"])
        fs={x["id"]:x for x in ir["functions"]}
        fcall=next(x for x in fs["helper"]["code"] if x["op"]=="foreign_call")
        self.assertEqual((fcall["a"],fcall["edges"]),(i["index"],[1,0]))
        self.assertTrue(fs["helper"]["effect_mask"]&64)
        self.assertTrue(fs["main"]["effect_mask"]&64)
        self.assertTrue(fs["main"]["may_pause"])
        self.assertFalse(fs["main"]["requires_atomic"])
        # The same checked source grants no capability by itself.
        self.bad(g,"E_FFI_DENIED","run")
        self.assertEqual(self.ok(g,"run",("--allow-host","builtin-c"))["value"],9)
        mismatched=copy.deepcopy(g);mismatched["imports"]["calc.native"]["version"]="2"
        self.bad(mismatched,"E_FFI_DENIED","run",("--allow-host","builtin-c"))

    def test_imports_cannot_self_authorize_or_bypass_retry_safety(self):
        for key,value,code in [
             ("path","/tmp/untrusted.so","E_SCHEMA"),
             ("symbol","arbitrary_symbol","E_SCHEMA"),
             ("effect","pure","E_SCHEMA"),
             ("abi","wrong-abi","E_ABI"),
             ("version","latest/guess","E_SCHEMA"),
             ("version","latest","E_SCHEMA"),
             ("returns","any","E_TYPE"),
             ("returns","text","E_TYPE"),
             ("returns",{"cell":"i64"},"E_TYPE"),
             ("returns",{"closure":{"params":{},"returns":"i64"}},"E_TYPE")]:
            g=self.ffi_graph();g["imports"]["calc.native"][key]=value
            self.bad(g,code)
        g=self.ffi_graph();g["defs"]["main"]["body"]=[{"op":"atomic","body":[bind("x",call("helper"))]},end(R("x"))]
        self.bad(g,"E_ATOMIC")
        g=self.ffi_graph();g["defs"]["helper"]["body"]=[{"op":"atomic","body":[bind("x",call("calc.native",edge("a",C(1)),edge("b",C(2))))]},end(R("x"))]
        self.bad(g,"E_ATOMIC")
        g=self.ffi_graph();g["imports"]["duplicate.contract"]=imp("i64_add",{"a":"i64","b":"i64"},"bool")
        self.bad(g,"E_ABI")
        g=self.ffi_graph();g["defs"]["calc.native"]=fn({},"i64",[end(C(1))]);self.bad(g,"E_REF")
        g=self.ffi_graph();g["defs"]["main"]=fn({},"any",[end({"op":"closure","target":"calc.native","captures":[]})])
        self.bad(g,"E_UNSUPPORTED")

    def test_resource_nominal_type_and_forged_value(self):
        imports={
            "open":imp("counter_new",{"initial":"i64"},{"resource":"BindC.Counter"}),
            "add":imp("counter_add",{"handle":{"resource":"BindC.Counter"},"delta":"i64"},"i64"),
            "wrong":imp("different_open",{},{"resource":"BindC.Other"})
        }
        g=graph(fn({},"i64",[bind("h",call("open",edge("initial",C(10)))),end(call("add",edge("handle",R("h")),edge("delta",C(4))))]),imports)
        self.ok(g)
        for val in (call("wrong"),C({"$ref":1,"heap":1}),C(1)):
            h=copy.deepcopy(g);h["defs"]["main"]["body"][0]["value"]=val
            self.bad(h,"E_TYPE")

    def test_linked_import_keeps_provider_coordinate(self):
        b={"schema":"bind-bundle-v1","entry":ref("app","1","main"),"packages":[
          {"id":"app","version":"1","exports":[],"defs":{"main":fn({},"i64",[end(call(ref("wrapper","2","add")))])}},
          {"id":"wrapper","version":"2","exports":["add"],"imports":{
              "cap":imp("i64_add",{"a":"i64","b":"i64"},"i64")},
           "defs":{"add":fn({},"i64",[end(call("cap",edge("a",C(6)),edge("b",C(3))))])}}
        ]}
        g=self.ok(b,"link")["graph"]
        self.assertEqual(set(g["imports"]),{"wrapper@2::cap"})
        self.assertEqual(g["imports"]["wrapper@2::cap"]["package"],"BindC")
        self.assertEqual(g["imports"]["wrapper@2::cap"]["version"],"1")
        self.assertEqual(g["defs"]["wrapper@2::add"]["body"][0]["value"]["target"],"wrapper@2::cap")
        self.ok(g)
        h=copy.deepcopy(b);h["packages"][0]["defs"]["main"]["body"][0]["value"]["target"]=ref("wrapper","2","cap")
        self.bad(h,"E_LINK","link")

if __name__=="__main__":unittest.main()
