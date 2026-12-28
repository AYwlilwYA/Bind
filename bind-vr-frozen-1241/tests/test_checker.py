"""Independent Bind VR static graph gate and automatic dependency checks."""
from copy import deepcopy
import random
import unittest

from runtime.checker import CheckError, analyze, check, primitive_specs


def c(value): return {"op": "const", "value": value}
def r(id): return {"op": "ref", "id": id}
def p(name,*args): return {"op": "prim", "name": name, "args": list(args)}
def edge(port,value): return {"port":port,"value":value}
def call(target,*args): return {"op":"call","target":target,"args":list(args)}
def closure(target,*captures): return {"op":"closure","target":target,"captures":list(captures)}
def bind(target,value): return {"op":"bind","target":target,"value":value}
def end(value,**fields): return {"op":"end","value":value,**fields}
def activate(mode,cond,body,otherwise=()): return {"op":"activate","mode":mode,"cond":cond,"body":list(body),"else":list(otherwise)}
def fn(params,returns,body,**fields): return {"params":params,"returns":returns,"body":body,**fields}
def graph(main,**defs): return {"schema":1,"entry":"main","defs":{"main":main,**defs}}


class CheckerTests(unittest.TestCase):
    def reject(self, code, value, extra=None):
        with self.assertRaises(CheckError) as ctx: check(value, extra)
        self.assertEqual(ctx.exception.code, code,str(ctx.exception))
        return ctx.exception

    def test_stable_port_connections_no_parameter_position_dependency(self):
        program=graph(fn({},"i64",[end(call("difference", edge("right",c(2)),edge("left",c(7))))]),
                      difference=fn({"left":"i64","right":"i64"},"i64",[end(p("sub",r("left"),r("right")))]))
        self.assertIsNone(check(program))
        shuffled=deepcopy(program);shuffled["defs"]["difference"]["params"]={"right":"i64","left":"i64"}
        self.assertEqual(analyze(program),analyze(shuffled))
        args=shuffled["defs"]["main"]["body"][0]["value"]["args"]
        args.pop();self.reject("E_PORT",shuffled)
        args.append(edge("right",c(7)));self.reject("E_PORT",shuffled)
        args[1]["port"]="typo";self.reject("E_PORT",shuffled)

    def test_local_bind_create_modify_and_unbind_initial_parameter(self):
        base=graph(fn({"x":"i64"},"i64",[bind("x",c(7)),end(r("x"))]))
        self.assertIsNone(check(base))
        base["defs"]["main"]["body"].insert(1,bind("x",None))
        self.reject("E_REF",base)
        base=graph(fn({},"unit",[bind("x",c(None)),end(r("x"))]))
        self.assertIsNone(check(base))
        base["defs"]["main"]["body"][0]["value"]=None
        self.reject("E_REF",base)
        self.reject("E_TYPE",graph(fn({},"text",[bind("x",c(1)),bind("x",c("changed")),end(r("x"))])))

    def test_definite_connections_after_conditional_and_loop(self):
        program=graph(fn({},"i64",[activate("once",c(True),[bind("x",c(1))]),end(r("x"))]))
        self.reject("E_REF",program)
        program["defs"]["main"]["body"][0]["else"]=[bind("x",c(2))]
        self.assertIsNone(check(program))
        program=graph(fn({},"unit",[bind("x",c(True)),activate("keep",r("x"),[bind("x",None)]),end(c(None))]))
        self.reject("E_REF",program)

    def test_end_targets_instance_and_declared_reason_coverage(self):
        good=graph(fn({},"i64",[end(c(1),reason="ok")],exits=["ok","error"]))
        self.assertIsNone(check(good))
        bad=deepcopy(good);bad["defs"]["main"]["body"][0]["reason"]="missing";self.reject("E_END",bad)
        bad=deepcopy(good);bad["defs"]["main"]["body"][0]["target"]="main";self.reject("E_END",bad)
        bad=graph(fn({},"i64",[]));self.reject("E_END",bad)
        bad=graph(fn({},"i64",[activate("once",c(True),[end(c(1))])]));self.reject("E_END",bad)
        good=graph(fn({},"i64",[activate("once",c(True),[end(c(1))],[end(c(2))])]))
        self.assertIsNone(check(good))

    def test_structural_types_inferred_from_dynamic_collections(self):
        program=graph(fn({},"i64",[
            bind("xs",{"op":"list","items":[c(1),c(2)]}),
            bind("xs",p("append",r("xs"),c(3))),
            bind("rec",{"op":"record","fields":{"items":r("xs"),"ok":c(True)}}),
            end(p("len",p("get",r("rec"),c("items"))))]))
        self.assertIsNone(check(program))
        bad=deepcopy(program);bad["defs"]["main"]["body"][1]["value"]["args"][1]=c(True);self.reject("E_TYPE",bad)
        bad=deepcopy(program);bad["defs"]["main"]["body"][-1]["value"]["args"][0]["args"][1]=c("missing");self.reject("E_REF",bad)

    def test_generic_types_infer_from_ports_not_names_or_list_position(self):
        generic=fn({"a":"T","b":{"list":"T"}},"T",[end(r("a"))],type_params=["T"])
        good=graph(fn({},"i64",[end(call("g",edge("b",c([1,2])),edge("a",c(7))))]),g=generic)
        self.assertIsNone(check(good))
        bad=deepcopy(good);bad["defs"]["main"]["body"][0]["value"]["args"][1]["value"]=c("bad")
        self.reject("E_TYPE",bad)
        unbound=graph(fn({},"any",[end(call("factory"))]),factory=fn({},"T",[end(c(None))],type_params=["T"]))
        self.reject("E_TYPE",unbound)

    def test_closure_remaining_port_inference_and_ref_capture(self):
        good=graph(fn({},"i64",[bind("x",c(7)),bind("f",closure("plus",edge("a",r("x")))),
                                  end({"op":"invoke","value":r("f"),"args":[edge("b",c(2))]})]),
                   plus=fn({"a":"i64","b":"i64"},"i64",[end(p("add",r("a"),r("b")))]))
        self.assertIsNone(check(good))
        bad=deepcopy(good);bad["defs"]["main"]["body"][-1]["value"]["args"][0]["port"]="a";self.reject("E_PORT",bad)
        bad=deepcopy(good);bad["defs"]["main"]["body"][1]["value"]["captures"][0]["value"]=r("missing");self.reject("E_REF",bad)

    def test_atomic_effect_analysis_transitive_nested_helper_and_dynamic_read_set(self):
        helper=fn({"key":"text"},"unit",[bind("old",p("cell_read",r("key"))),bind("written",p("cell_write",r("key"),p("add",r("old"),c(1)))),end(c(None))])
        good=graph(fn({},"unit",[{"op":"atomic","body":[bind("v",call("increase",edge("key",c("counter"))))]},end(c(None))]),increase=helper)
        report=analyze(good)
        self.assertEqual(report["definitions"]["increase"]["reads"],["*"])
        self.assertEqual(report["definitions"]["main"]["writes"],["*"])
        self.assertTrue(report["definitions"]["increase"]["requires_atomic"])
        self.assertFalse(report["definitions"]["main"]["requires_atomic"])
        bad=deepcopy(good);bad["defs"]["main"]["body"][0]=bad["defs"]["main"]["body"][0]["body"][0];self.reject("E_ATOMIC",bad)
        bad=deepcopy(good);bad["defs"]["increase"]["body"].insert(0,{"op":"wait","event":"reply","target":"response","timeout":c(5)});self.reject("E_ATOMIC",bad)

    def test_atomic_disallows_nonrollbackable_heap_and_external_work(self):
        for op in [p("alloc",c(1)),p("now"),p("group_new",c(1),c(2))]:
            self.reject("E_ATOMIC",graph(fn({},"unit",[{"op":"atomic","body":[bind("x",op)]},end(c(None))])))
        self.reject("E_ATOMIC", graph(fn({},"unit",[{"op":"atomic","body":[end(c(None))]},end(c(None))])))
        extra={"host_request":{"arity":1,"params":["text"],"returns":"any","effect":"external"}}
        x=graph(fn({},"unit",[{"op":"atomic","body":[bind("x",p("host_request",c("request")))]},end(c(None))]))
        self.reject("E_ATOMIC",x,extra)
        self.reject("E_REF",x)

    def test_primitive_registry_and_malformed_graphs_fail_closed(self):
        good=graph(fn({},"any",[end(p("host_request",c("key")))]))
        self.reject("E_REF",good)
        self.assertIsNone(check(good,{"host_request":{"arity":1,"returns":"any","effect":"external"}}))
        with self.assertRaises(CheckError): primitive_specs({"add":{"arity":0,"returns":"unit","effect":"pure"}})
        with self.assertRaises(CheckError): primitive_specs({"host":{"arity":0,"returns":"unit","effect":[]}})
        for bad in [None, [], {}, {"schema":1,"entry":"main","defs":[]}]:
            self.reject("E_SCHEMA",bad)
        cyc={};cyc["x"]=cyc;self.reject("E_SCHEMA",cyc)

    def test_spawn_wait_join_bindings_and_no_atomic_requirement_leak(self):
        worker=fn({"x":"i64"},"i64",[end(r("x"))])
        main=fn({},"unit",[bind("g",p("group_new",c(4),c(8))),
                           {"op":"spawn","group":r("g"),"target":"worker","args":[edge("x",c(1))],"bind":"ticket"},
                           bind("closed",p("group_close",r("g"))),{"op":"join","group":r("g"),"target":"result"},end(c(None))])
        program=graph(main,worker=worker)
        self.assertIsNone(check(program))
        self.assertEqual(analyze(program)["definitions"]["main"]["spawns"],["worker"])
        bad=deepcopy(program);bad["defs"]["main"]["body"][1]["args"]=[];self.reject("E_PORT",bad)
        bad=deepcopy(program);bad["defs"]["worker"]["body"].insert(0,bind("write",p("cell_write",c("x"),c(1))));self.reject("E_ATOMIC",bad)

    def test_atomic_closure_cannot_mutate_captured_cell_during_retry(self):
        program=graph(fn({},"unit",[bind("x",c(1)),bind("f",closure("change",edge("x",r("x")))),
            {"op":"atomic","body":[bind("ignored",{"op":"invoke","value":r("f"),"args":[]})]},end(c(None))]),
            change=fn({"x":"i64"},"unit",[bind("x",c(2)),end(c(None))]))
        self.reject("E_ATOMIC",program)

    def test_generic_projection_resource_rejection_and_real_generic_cell(self):
        from runtime.checker import substitute
        from unittest.mock import patch
        pattern={"record":{str(i):"T" for i in range(128)}}
        replacement={"record":{str(i):"i64" for i in range(200)}}
        with patch("runtime.checker._substitute",side_effect=AssertionError("materialized before measuring")):
            with self.assertRaises(CheckError) as ctx:substitute(pattern,{"T":replacement})
            self.assertEqual(ctx.exception.code,"E_RESOURCE")
        program=graph(fn({},"i64",[bind("cell",call("make",edge("value",c(7)))),end(call("get",edge("cell",r("cell"))))]),
                      make=fn({"value":"T"},{"cell":"T"},[end(p("alloc",r("value")))],type_params=["T"]),
                      get=fn({"cell":{"cell":"U"}},"U",[end(p("read",r("cell")))],type_params=["U"]))
        self.assertIsNone(check(program))

    def test_transport_small_alias_dag_rejects_before_explosion(self):
        current=[]
        for _ in range(70): current=[current,current]
        self.reject("E_RESOURCE",graph(fn({},"any",[end(c(current))])))

    def test_200_object_key_permutations_same_static_analysis(self):
        base=graph(fn({},"i64",[bind("x",{"op":"record","fields":{"a":c(3),"b":c(2)}}),
                                  end(p("add",p("get",r("x"),c("a")),p("get",r("x"),c("b"))))]))
        expected=analyze(base)
        rng=random.Random(517)
        def shuffle(value):
            if type(value) is dict:
                keys=list(value);rng.shuffle(keys);return {k:shuffle(value[k]) for k in keys}
            if type(value) is list:return [shuffle(v) for v in value]
            return value
        for _ in range(200):self.assertEqual(analyze(shuffle(base)),expected)


if __name__ == "__main__": unittest.main()
