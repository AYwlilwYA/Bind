"""V1.1 checker/entry-point boundary regressions, not an emulated engine."""
import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
BIN=ROOT/"build/bind"
CALLBACK="@callback/builtin-c.i64"

def C(x): return {"op":"const","value":x}
def R(x): return {"op":"ref","id":x}
def edge(k,v): return {"port":k,"value":v}
def call(target,*args): return {"op":"call","target":target,"args":list(args)}
def end(x): return {"op":"end","value":x}
def bind(x,y): return {"op":"bind","target":x,"value":y}
def wait(event,timeout=10):return {"op":"wait","event":event,"target":"reply","timeout":C(timeout)}
def fn(params,returns,body):return {"params":params,"returns":returns,"body":body}
def graph(main,imports=None,**defs):
    g={"schema":1,"entry":"main","defs":{"main":main,**defs}}
    if imports is not None:g["imports"]=imports
    return g

def callback_graph():
    imports={"request":{"package":"BindEvent","version":"1","operation":"request_i64",
        "abi":"bind-c-v1","params":{"input":"i64"},"returns":"bool"}}
    entry=fn({},"any",[bind("accepted",call("request",edge("input",C(7)))),wait(CALLBACK),end(R("reply"))])
    return graph(entry,imports)

class V11Semantics(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(prefix="bind-v11-semantics-")
        self.addCleanup(tmp.cleanup);self.path=Path(tmp.name)/"graph.json"
        self.assertTrue(BIN.exists(),"build/bind missing")
    def cli(self,g,mode="check",args=()):
        self.path.write_text(json.dumps(g,ensure_ascii=False),encoding="utf-8")
        p=subprocess.run([str(BIN),mode,str(self.path),*args],text=True,capture_output=True,timeout=35)
        try:r=json.loads(p.stdout)
        except Exception:self.fail(f"bad receipt {p.returncode}: {p.stdout}\n{p.stderr}")
        self.assertEqual(p.returncode,0 if r["ok"] else 1,r)
        return r
    def ok(self,g,mode="check",args=()):
        r=self.cli(g,mode,args);self.assertTrue(r["ok"],r);return r
    def bad(self,g,code,mode="check",args=()):
        r=self.cli(g,mode,args);self.assertFalse(r["ok"],r);self.assertEqual(r["code"],code,r);return r

    def test_reserved_callback_origin_cannot_be_forged_by_graph(self):
        for event in (CALLBACK,"@callback/future","@callback/"):
            for target in (False,True):
                emit={"op":"emit","event":event,"value":C(21)}
                if target:emit["target"]={"op":"prim","name":"context_id","args":[]}
                g=graph(fn({},"unit",[emit,end(C(None))]))
                self.bad(g,"E_CAPABILITY")
        h=graph(fn({},"any",[{"op":"emit","event":"answer","value":C(21)},wait("answer"),end(R("reply"))]))
        self.ok(h)
        for malformed in ("@callback/","@callback/not/one","@callback/invalid spaces"):
            self.bad(graph(fn({},"any",[wait(malformed),end(R("reply"))])),"E_CAPABILITY")

    def test_callback_uses_same_checked_ir_and_keeps_external_effect(self):
        g=callback_graph();r=self.ok(g,"translate")["ir"]
        self.assertEqual([(x["package"],x["version"],x["operation"],x["effect"]) for x in r["imports"]],
                         [("BindEvent","1","request_i64","external")])
        main=next(f for f in r["functions"] if f["id"]=="main")
        self.assertTrue(main["effect_mask"]&64) # Foreign
        self.assertTrue(main["may_pause"])
        request=next(x for x in main["code"] if x["op"]=="foreign_call")
        w=next(x for x in main["code"] if x["op"]=="wait")
        self.assertEqual(request["edges"],[0])
        self.assertEqual(w["text"],CALLBACK)
        # No untrusted graph metadata can grant or purify a capability.
        for k,v in (("effect","pure"),("callback_id","builtin-c.i64"),("provider_pointer",7)):
            h=copy.deepcopy(g);h["imports"]["request"][k]=v
            self.bad(h,"E_SCHEMA")
        h=copy.deepcopy(g)
        h["defs"]["main"]["body"][0]["value"]["args"][0]["value"]=C("not i64")
        self.bad(h,"E_TYPE")

    def test_callback_foreign_effect_cannot_enter_retriable_atomic(self):
        g=callback_graph()
        req=g["defs"]["main"]["body"][0]
        g["defs"]["main"]["body"]=[{"op":"atomic","body":[req]},end(C(None))]
        self.bad(g,"E_ATOMIC")
        g=callback_graph()
        g["defs"]["helper"]=fn({},"bool",[end(call("request",edge("input",C(7))))])
        g["defs"]["main"]["body"]=[{"op":"atomic","body":[bind("ok",call("helper"))]},end(R("ok"))]
        self.bad(g,"E_ATOMIC")

    def test_nested_language_atomic_rejected_while_sdk_savepoint_is_separate(self):
        nested={"op":"atomic","body":[{"op":"atomic","body":[]}]}
        self.bad(graph(fn({},"unit",[nested,end(C(None))])),"E_ATOMIC")
        g=graph(fn({},"unit",[{"op":"atomic","body":[bind("x",call("helper"))]},end(C(None))]),
                helper=fn({},"unit",[{"op":"atomic","body":[]},end(C(None))]))
        self.bad(g,"E_ATOMIC")
        # One outer atomic may still carry a helper's shared write.
        helper=fn({},"bool",[end({"op":"prim","name":"cell_write","args":[C("x"),C(9)]})])
        good=graph(fn({},"bool",[{"op":"atomic","body":[bind("ok",call("helper"))]},end(R("ok"))]),helper=helper)
        self.ok(good)

    def test_actual_c_provider_grant_routing_timeout_and_cancel(self):
        # Same local C provider fixture as runtime and independent AOT tests.
        g=json.loads((ROOT/"examples/native_callback.json").read_text())
        args=("--args",json.dumps({"input":7,"timeout":10}))
        denied=self.bad(g,"E_FFI_DENIED","run",("--scheduler",*args))
        self.assertFalse(denied["ok"])
        grant=("--allow-callback","builtin-c.i64")
        r=self.ok(g,"run",(*grant,*args))
        self.assertEqual(r["outcome"]["value"],{"status":"event","value":21})
        self.assertEqual(r["outcome"]["time"],4)
        self.assertEqual(r["callback"]["issued"],1)
        self.assertEqual(r["callback"]["accepted"],1)
        self.assertEqual(r["callback"]["delivered"],1)
        self.assertEqual(r["callback"]["live"],0)
        different=self.ok(g,"run",(*grant,*args,"--entry","cross"))
        self.assertEqual(different["outcome"]["value"],{
            "inner":{"status":"event","value":21},"outer":{"status":"timeout","value":None}})
        timed=self.ok(g,"run",(*grant,"--args",json.dumps({"input":7,"timeout":1})))
        self.assertEqual(timed["outcome"]["value"],{"status":"timeout","value":None})
        self.assertEqual(timed["callback"]["delivered"],0)
        self.assertEqual(timed["callback"]["live"],0)
        cancelled=self.bad(g,"E_CANCELLED","run",(*grant,*args,"--cancel",json.dumps([{"delay":2,"priority":0}])))
        self.assertEqual(cancelled["callback"]["delivered"],0)
        self.assertEqual(cancelled["callback"]["live"],0)

    def test_public_post_cannot_impersonate_callback_delivery(self):
        g=graph(fn({},"any",[wait(CALLBACK),end(R("reply"))]))
        fake=json.dumps([{"event":CALLBACK,"value":21,"delay":4,"allow_expired":True}])
        self.bad(g,"E_CAPABILITY","run",("--scheduler","--post",fake))

if __name__=="__main__":unittest.main()
