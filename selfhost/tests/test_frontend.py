"""Native (not Python semantic checker) admission and translation regressions.

Every test enters the public executable and checks the returned receipt. The
fixture builder below merely spells the authoritative JSON graph.
"""
import copy
import json
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "build" / "bind"

def C(v): return {"op": "const", "value": v}
def R(k): return {"op": "ref", "id": k}
def P(n, *args): return {"op": "prim", "name": n, "args": list(args)}
def E(p, x): return {"port": p, "value": x}
def Call(n, *es): return {"op": "call", "target": n, "args": list(es)}
def Bind(k, x): return {"op": "bind", "target": k, "value": x}
def End(x, **extra): return {"op": "end", "value": x, **extra}
def Act(mode, c, body, other=None):
    v = {"op":"activate", "mode":mode, "cond":c, "body":body}
    if other is not None: v["else"] = other
    return v

def F(params, ret, body, **extra):
    return {"params":params, "returns":ret, "body":body, **extra}
def G(main, **defs): return {"schema":1, "entry":"main", "defs":{"main":main, **defs}}

def shuffled(x, rng):
    if type(x) is dict:
        items = list(x.items()); rng.shuffle(items)
        return {k: shuffled(v,rng) for k,v in items}
    if type(x) is list: return [shuffled(v,rng) for v in x]
    return x

class NativeFrontend(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="bind-native-front-")
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/"g.json"
        self.assertTrue(BIN.exists(), "build/bind missing; run make first")

    def cli(self, g, mode="check", args=(), *, raw=False):
        if raw:
            self.path.write_bytes(g)
        else:
            self.path.write_text(json.dumps(g,ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([str(BIN),mode,str(self.path),*args], text=True,
                           capture_output=True, timeout=20)
        try: receipt=json.loads(r.stdout)
        except Exception: self.fail(f"malformed CLI receipt rc={r.returncode}: {r.stdout}\n{r.stderr}")
        self.assertEqual(r.returncode, 0 if receipt["ok"] else 1, receipt)
        return receipt

    def ok(self, g, mode="check", args=()):
        r=self.cli(g,mode,args); self.assertTrue(r["ok"],r); return r
    def bad(self, g, code, *, raw=False):
        r=self.cli(g,raw=raw); self.assertFalse(r["ok"],r); self.assertEqual(r["code"],code,r)
        self.assertEqual(r["steps"],0,r); self.assertTrue(r["path"])

    def stable(self):
        return G(F({},"i64",[End(Call("diff",E("right",C(2)),E("left",C(7))))]),
                 diff=F({"right":"i64","left":"i64"},"i64",[End(P("sub",R("left"),R("right")))]))

    def test_ports_and_dense_translation(self):
        g=self.stable()
        receipt=self.ok(g,"translate")
        fs={f["id"]:f for f in receipt["ir"]["functions"]}
        self.assertEqual([p["id"] for p in fs["diff"]["ports"]],["left","right"])
        call=next(x for x in fs["main"]["code"] if x["op"]=="call")
        self.assertEqual(call["edges"],[1,0])
        self.assertEqual(call["a"],fs["diff"]["index"])
        self.assertEqual(self.ok(g,"run")["value"],5)
        g["defs"]["diff"]["params"]={"left":"i64","right":"i64"}
        self.assertEqual(self.ok(g,"translate")["ir"],receipt["ir"])

    def test_200_key_permutations(self):
        g=self.stable(); expected=self.ok(g,"translate")["ir"]; rng=random.Random(7802)
        for _ in range(200):
            self.assertEqual(self.ok(shuffled(g,rng),"translate")["ir"],expected)

    def test_missing_duplicate_wrong_stable_port(self):
        for fault in ("missing","duplicate","unknown"):
            g=self.stable(); es=g["defs"]["main"]["body"][0]["value"]["args"]
            if fault=="missing": es.pop()
            elif fault=="duplicate": es[0]["port"]="left"
            else: es[0]["port"]="other"
            self.bad(g,"E_PORT")
        g=self.stable();g["defs"]["main"]["body"][0]["value"]["target"]="other"
        self.bad(g,"E_REF")

    def test_generic_inference_and_strict_types(self):
        pair=F({"a":"T","b":"T"},"T",[End(R("a"))],type_params=["T"])
        g=G(F({},"i64",[End(Call("pair",E("b",C(9)),E("a",C(5))))]),pair=pair)
        self.assertEqual(self.ok(g,"run")["value"],5)
        h=copy.deepcopy(g);h["defs"]["main"]["body"][0]["value"]["args"][0]["value"]=C(True)
        self.bad(h,"E_TYPE")
        h=copy.deepcopy(g);h["defs"]["main"]["returns"]="bool";self.bad(h,"E_TYPE")
        h=G(F({},"any",[End(Call("t"))]),t=F({},"T",[End(C(None))],type_params=["T"]))
        self.bad(h,"E_TYPE")
        identity=F({"x":{"record":{"id":"T"}}},"T",[End(P("get",R("x"),C("id")))],type_params=["T"])
        g=G(F({},"text",[End(Call("identity",E("x",C({"id":"name"}))))]),identity=identity)
        self.assertEqual(self.ok(g,"run")["value"],"name")

    def test_lexical_binding_and_finite_paths(self):
        self.bad(G(F({},"i64",[Bind("x",C(1)),Bind("x",None),End(R("x"))])),"E_REF")
        self.bad(G(F({},"i64",[Bind("x",C(1)),Bind("x",C(True)),End(R("x"))])),"E_TYPE")
        self.bad(G(F({},"i64",[Act("once",C(False),[Bind("x",C(1))]),End(R("x"))])),"E_REF")
        self.bad(G(F({},"unit",[Bind("x",C(True)),Act("keep",R("x"),[Bind("x",None)]),End(C(None))])),"E_REF")
        self.bad(G(F({},"unit",[Act("once",C(True),[End(C(None))])])),"E_END")
        self.bad(G(F({},"unit",[End(C(None),target="other")])),"E_END")
        self.bad(G(F({},"unit",[End(C(None),reason="other")])),"E_END")
        self.assertEqual(self.ok(G(F({},"bool",[Bind("x",C(1)),Bind("x",None),Bind("x",C(True)),End(R("x"))])),"run")["value"],True)

    def test_capture_cells_and_remaining_ports(self):
        f=F({"captured":"i64","delta":"i64"},"i64",
            [Bind("captured",P("add",R("captured"),R("delta"))),End(R("captured"))])
        clos={"op":"closure","target":"add","captures":[E("captured",R("x"))]}
        inv={"op":"invoke","value":R("f"),"args":[E("delta",C(4))]}
        g=G(F({},{"record":{"result":"i64","local":"i64"}},
            [Bind("x",C(6)),Bind("f",clos),Bind("result",inv),
             End({"op":"record","fields":{"result":R("result"),"local":R("x")}})]),add=f)
        self.assertEqual(self.ok(g,"run")["value"],{"result":10,"local":10})
        h=copy.deepcopy(g);h["defs"]["main"]["body"][2]["value"]["args"]=[]
        self.bad(h,"E_PORT")

    def test_dynamic_closure_signature_boundary(self):
        # Both functions are independently well typed. The erased callable
        # crosses a real typed boundary, not just a known static call site.
        expected = {"closure":{"params":{"x":"i64"},"returns":"i64"}}
        erase = F({"v":"any"},"any",[End(R("v"))])
        consume = F({"f":expected},"bool",[End(C(True))])
        def graph(function, captures):
            closure={"op":"closure","target":"actual","captures":captures}
            return G(F({},"bool",[End(Call("consume", E("f",Call("erase",E("v",closure)))))]),
                     actual=function,erase=erase,consume=consume)
        good=graph(F({"x":"i64"},"i64",[End(R("x"))]),[])
        wrong_param=graph(F({"x":"text"},"i64",[End(C(1))]),[])
        wrong_return=graph(F({"x":"i64"},"text",[End(C("wrong"))]),[])
        self.assertTrue(self.ok(good,"run")["value"])
        for g in (wrong_param,wrong_return):
            self.ok(g) # Dynamic value is not statically known.
            r=self.cli(g,"run");self.assertFalse(r["ok"],r);self.assertEqual(r["code"],"E_TYPE",r)
        generic=F({"captured":"T","x":"T"},"T",[End(R("captured"))],type_params=["T"])
        self.assertTrue(self.ok(graph(generic,[E("captured",C(9))]),"run")["value"])
        bad=self.cli(graph(generic,[E("captured",C("wrong"))]),"run")
        self.assertFalse(bad["ok"],bad);self.assertEqual(bad["code"],"E_TYPE",bad)
        free=F({"x":"T"},"T",[End(R("x"))],type_params=["T"])
        self.assertTrue(self.ok(graph(free,[]),"run")["value"])
        # If both stable callable target IDs are already statically known,
        # no dynamic check is needed to reject a wrong identity.
        exact={"closure":{"params":{"x":"i64"},"returns":"i64","target":"wanted"}}
        direct=G(F({},"bool",[End(Call("consume",E("f",{"op":"closure","target":"actual","captures":[]})))]),
                 actual=F({"x":"i64"},"i64",[End(R("x"))]),
                 wanted=F({"x":"i64"},"i64",[End(R("x"))]),
                 consume=F({"f":exact},"bool",[End(C(True))]))
        self.bad(direct,"E_TYPE")

    def test_dynamic_generic_ref_not_any(self):
        erase=F({"v":"any"},"any",[End(R("v"))])
        same=F({"a":"T","b":"T"},"bool",[End(C(True))],type_params=["T"])
        cell=P("alloc",C(5))
        def graph(second):
            return G(F({},"bool",[End(Call("same",E("a",Call("erase",E("v",cell))),
                                      E("b",Call("erase",E("v",second)))))]),erase=erase,same=same)
        self.assertTrue(self.ok(graph(P("alloc",C(9))),"run")["value"])
        for second in (C("not a cell"),P("alloc",C("wrong content"))):
            g=graph(second);self.ok(g)
            r=self.cli(g,"run");self.assertFalse(r["ok"],r);self.assertEqual(r["code"],"E_TYPE",r)

    def test_short_circuit_and_evaluation_order(self):
        trap=P("eq",P("div",C(1),C(0)),C(0))
        for op,v in (("and",False),("or",True)):
            self.assertEqual(self.ok(G(F({},"bool",[End(P(op,C(v),trap))])),"run")["value"],v)
        g=self.stable()
        es=g["defs"]["main"]["body"][0]["value"]["args"]
        es[0]["value"]=P("div",C(1),C(0));es[1]["value"]=P("add",C(9223372036854775807),C(1))
        r=self.cli(g,"run");self.assertFalse(r["ok"]);self.assertEqual(r["code"],"E_DIV_ZERO",r)
        es.reverse()
        r=self.cli(g,"run");self.assertFalse(r["ok"]);self.assertEqual(r["code"],"E_OVERFLOW",r)

    def test_atomic_transitive_gate(self):
        writer=F({},"bool",[End(P("cell_write",C("key"),C(1)))])
        direct=G(F({},"bool",[End(Call("writer"))]),writer=writer)
        self.bad(direct,"E_ATOMIC")
        safe=G(F({},"bool",[{"op":"atomic","body":[Bind("ok",Call("writer"))]},End(R("ok"))]),writer=writer)
        r=self.ok(safe,"translate")
        main=next(f for f in r["ir"]["functions"] if f["id"]=="main")
        begin=next(x for x in main["code"] if x["op"]=="atomic_begin")
        end=next(x for x in main["code"] if x["op"]=="atomic_end")
        self.assertEqual(begin["a"],end["pc"]);self.assertEqual(end["a"],begin["pc"])
        helper=F({},"i64",[End(P("now"))])
        unsafe=G(F({},"i64",[{"op":"atomic","body":[Bind("x",Call("outer"))]},End(R("x"))]),
                 outer=F({},"i64",[End(Call("clock"))]),clock=helper)
        self.bad(unsafe,"E_ATOMIC")
        nested=G(F({},"unit",[{"op":"atomic","body":[{"op":"atomic","body":[]}]},End(C(None))]))
        self.bad(nested,"E_ATOMIC")
        spawn=G(F({},"unit",[Bind("g",P("group_new",C(1),C(1))),
                   {"op":"spawn","group":R("g"),"target":"writer","args":[]},End(C(None))]),writer=writer)
        self.bad(spawn,"E_ATOMIC")

    def test_async_slot_lowering(self):
        child=F({"v":"i64"},"i64",[End(R("v"))])
        g=G(F({},"any",[Bind("g",P("group_new",C(1),C(2))),
              {"op":"spawn","group":R("g"),"target":"child","args":[E("v",C(9))],"bind":"task"},
              Bind("closed",P("group_close",R("g"))),
              {"op":"join","group":R("g"),"target":"results"},End(R("results"))]),child=child)
        fs={f["id"]:f for f in self.ok(g,"translate")["ir"]["functions"]};f=fs["main"]
        spawn=next(x for x in f["code"] if x["op"]=="spawn")
        join=next(x for x in f["code"] if x["op"]=="join")
        self.assertEqual(spawn["a"],fs["child"]["index"]);self.assertEqual(spawn["edges"],[0])
        self.assertEqual(f["locals"][spawn["b"]],"task");self.assertEqual(f["locals"][join["a"]],"results")

    def test_strict_json_transport(self):
        g=G(F({},"text",[End(C("龙🐉\n"))]))
        self.assertEqual(self.ok(g,"run")["value"],"龙🐉\n")
        for raw,code in [
            (b'{"schema":1,"schema":1}',"E_SCHEMA"),
            (b'{"x":"\\ud800"}',"E_SCHEMA"),
            (b'{"x":"\xff"}',"E_SCHEMA"),
            (b'{"x":9223372036854775808}',"E_TYPE"),
            (b'{"x":1.2}',"E_TYPE"),
            (b'{"x":01}',"E_SCHEMA"),
            (b'{} trailing',"E_SCHEMA"),
            (b'['*170+b'0'+b']'*170,"E_RESOURCE"),
        ]: self.bad(raw,code,raw=True)
        h=copy.deepcopy(g);h["defs"]["main"]["body"][0]["extra"]=1
        self.bad(h,"E_SCHEMA")

    def test_bounded_type_expansion(self):
        body=[Bind("x0",C(0))]
        for i in range(1,71):
            body.append(Bind("x"+str(i),{"op":"record","fields":{"a":R("x"+str(i-1)),"b":R("x"+str(i-1))}}))
        body.append(End(C(None)))
        self.bad(G(F({},"unit",body)),"E_RESOURCE")

    def test_3001_definition_call_chain(self):
        defs={"main":F({},"i64",[End(Call("f0001"))])}
        for i in range(1,3001):
            defs[f"f{i:04d}"]=F({},"i64",[End(Call(f"f{i+1:04d}")) if i<3000 else End(C(1))])
        self.assertEqual(self.ok({"schema":1,"entry":"main","defs":defs})["functions"],3001)

if __name__ == "__main__": unittest.main()
