"""Author real Bind VR graphs and standard-library definitions.

This file only constructs JSON source objects; it is not an evaluator.
"""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]


def const(v):return {"op":"const","value":v}
def ref(id):return {"op":"ref","id":id}
def prim(name,*args):return {"op":"prim","name":name,"args":list(args)}
def edges(**kw):return [{"port":k,"value":v} for k,v in kw.items()]
def call(target,**kw):return {"op":"call","target":target,"args":edges(**kw)}
def closure(target,**kw):return {"op":"closure","target":target,"captures":edges(**kw)}
def invoke(callable_expr,**kw):return {"op":"invoke","value":callable_expr,"args":edges(**kw)}
def record(**kw):return {"op":"record","fields":kw}
def array(*items):return {"op":"list","items":list(items)}
def bind(target,value):return {"op":"bind","target":target,"value":value}
def end(value,reason=None):
    out={"op":"end","value":value}
    if reason is not None:out["reason"]=reason
    return out
def once(cond,yes,no=()):return {"op":"activate","mode":"once","cond":cond,"body":list(yes),"else":list(no)}
def keep(cond,body,otherwise=()):return {"op":"activate","mode":"keep","cond":cond,"body":list(body),"else":list(otherwise)}
def D(params,returns,body,exits=None,type_params=None):
    out={"params":params,"returns":returns,"body":list(body)}
    if exits:out["exits"]=exits
    if type_params:out["type_params"]=type_params
    return out

def graph(entry,definitions):return {"schema":1,"entry":entry,"defs":definitions}

def _iterate(items,body):
    return [bind("i",const(0)),keep(prim("lt",ref("i"),prim("len",ref(items))),
            [*body,bind("i",prim("add",ref("i"),const(1)))])]

def stdlib():
    ints={"list":"i64"}
    return {
        "List.sum":D({"xs":ints},"i64",[bind("total",const(0)),*_iterate("xs",[
            bind("total",prim("add",ref("total"),prim("get",ref("xs"),ref("i"))))]),end(ref("total"))]),
        "List.map_plus":D({"xs":ints,"n":"i64"},ints,[bind("out",array()),*_iterate("xs",[
            bind("out",prim("append",ref("out"),prim("add",prim("get",ref("xs"),ref("i")),ref("n"))))]),
            end(ref("out"))]),
        "List.positive":D({"xs":ints},ints,[bind("out",array()),*_iterate("xs",[
            bind("item",prim("get",ref("xs"),ref("i"))),once(prim("gt",ref("item"),const(0)),[
                bind("out",prim("append",ref("out"),ref("item")))])]),end(ref("out"))]),
        "List.append":D({"xs":{"list":"any"},"item":"any"},{"list":"any"},[
            end(prim("append",ref("xs"),ref("item")))]),
        "List.remove":D({"xs":{"list":"any"},"index":"i64"},{"list":"any"},[
            end(prim("remove",ref("xs"),ref("index")))]),
        "Box.make":D({"value":"T"},{"cell":"T"},[end(prim("alloc",ref("value")))],type_params=["T"]),
        "Box.get":D({"cell":{"cell":"T"}},"T",[end(prim("read",ref("cell")))],type_params=["T"]),
        "Box.set":D({"cell":{"cell":"T"},"value":"T"},"unit",[
            bind("written",prim("write",ref("cell"),ref("value"))),end(const(None))],type_params=["T"]),
    }

def closures():
    cell={"cell":"any"}
    return {
        "Make":D({"initial":"any"},"any",[
            bind("s",call("Box.make",value=ref("initial"))),
            end(record(f=closure("F",cell=ref("s")),set=closure("Set",cell=ref("s"))))]),
        "F":D({"cell":cell,"n":"i64"},"i64",[
            once(prim("lt",ref("n"),const(1)),[
                end(call("Box.get",cell=ref("cell")))],[
                end(prim("add",ref("n"),call("F",cell=ref("cell"),n=prim("sub",ref("n"),const(1)))))])]),
        "Set":D({"cell":cell,"value":"any"},"unit",[
            end(call("Box.set",cell=ref("cell"),value=ref("value")))]),
        "Demo":D({},"any",[
            bind("box",call("Make",initial=const(10))),
            bind("f",prim("get",ref("box"),const("f"))),
            bind("set",prim("get",ref("box"),const("set"))),
            bind("before",invoke(ref("f"),n=const(3))),
            bind("changed",invoke(ref("set"),value=const(20))),
            end(record(before=ref("before"),after=invoke(ref("f"),n=const(3))))]),
    }

def scan():
    # The branch ordering is authored in source. A found cell ends the current
    # activation before later fault rows can execute. Faults return a distinct
    # declared end reason; no business-specific runtime handler is needed.
    return {
        "Scan":D({"input":{"list":"any"}},"any",[
            bind("row_index",const(0)),
            keep(prim("lt",ref("row_index"),prim("len",ref("input"))),[
                bind("row",prim("get",ref("input"),ref("row_index"))),
                once(prim("is_list",ref("row")),[],[end(ref("row"),"error")]),
                bind("cell_index",const(0)),
                keep(prim("lt",ref("cell_index"),prim("len",ref("row"))),[
                    bind("item",prim("get",ref("row"),ref("cell_index"))),
                    once(prim("eq",ref("item"),const("found")),[end(const("found"),"ok")]),
                    # V2 skip exits the current inner row, not just one
                    # item. Its still-unread fault cells remain untouched.
                    once(prim("eq",ref("item"),const("skip")),[
                        bind("cell_index",prim("len",ref("row")))],[
                        once(prim("eq",ref("item"),const("more")),[],[end(ref("item"),"error")])]),
                    bind("cell_index",prim("add",ref("cell_index"),const(1))),
                ]),
                bind("row_index",prim("add",ref("row_index"),const(1))),
            ]),
            end(const("not-found"),"ok")],exits=["ok","error","cancelled"])
    }

def task_definitions():
    def wait(event,target,ms):
        return {"op":"wait","event":event,"target":target,"timeout":const(ms)}
    worker=D({"f":"any","id":"i64","counter":"text"},"any",[
        bind("retried",const(False)),
        once(prim("eq",prim("mod",ref("id"),const(97)),const(0)),[
            wait("reply","first",3),
            once(prim("eq",prim("get",ref("first"),const("status")),const("timeout")),[
                bind("retried",const(True)),wait("reply","second",1)])]),
        bind("adjusted",invoke(ref("f"),n=prim("mod",ref("id"),const(5)))) ,
        {"op":"atomic","body":[
            bind("old_count",prim("cell_read",ref("counter"))),
            bind("committed",prim("cell_write",ref("counter"),prim("add",ref("old_count"),const(1))))]},
        end(record(id=ref("id"),value=ref("adjusted"),retried=ref("retried")))])
    def produce(items):
        return _iterate(items,[
            bind("task_id",prim("get",ref(items),ref("i"))),
            {"op":"spawn","group":ref("group"),"target":"Worker","args":edges(
                f=ref("worker"),id=ref("task_id"),counter=ref("counter")),"bind":"ticket"},
            once(prim("gt",ref("cancel_mod"),const(0)),[
                once(prim("eq",prim("mod",ref("task_id"),ref("cancel_mod")),const(0)),[
                    bind("cancel_result",prim("group_cancel",ref("group"),ref("ticket")))])])])
    wave=D({"ids":{"list":"i64"},"initial":"i64","counter":"text","workers":"i64",
            "pending":"i64","cancel_mod":"i64","append_event":"bool"},{"list":"any"},[
        bind("worker",call("MakeWork",initial=ref("initial"))),
        bind("group",prim("group_new",ref("workers"),ref("pending"))),
        *produce("ids"),
        once(ref("append_event"),[
            wait("append","addition",10),
            once(prim("eq",prim("get",ref("addition"),const("status")),const("event")),[
                bind("more_ids",prim("get",ref("addition"),const("value"))),
                *produce("more_ids")])]),
        bind("closed",prim("group_close",ref("group"))),
        {"op":"join","group":ref("group"),"target":"results"},
        end(ref("results"))])
    return {"Delta":D({"x":"i64"},"i64",[end(prim("add",ref("x"),const(1)))]),
            "MakeWork":D({"initial":"i64"},"any",[
                bind("shared",call("Box.make",value=ref("initial"))),
                end(closure("Compute",cell=ref("shared")))]),
            "Compute":D({"cell":{"cell":"any"},"n":"i64"},"i64",[
                end(call("Delta",x=call("F",cell=ref("cell"),n=ref("n"))))]),
            "Worker":worker,"Wave":wave}

def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")


def main():
    lib=stdlib()
    write(ROOT/"stdlib/core.json",graph("List.sum",lib))
    write(ROOT/"examples/legacy_closures.json",graph("Demo",{**lib,**closures()}))
    write(ROOT/"examples/legacy_scan.json",graph("Scan",scan()))
    write(ROOT/"examples/legacy_combined.json",graph("Demo",{**lib,**closures(),**scan()}))
    write(ROOT/"examples/composite_tasks.json",graph("Wave",{**lib,**closures(),**scan(),**task_definitions()}))


if __name__=="__main__":
    main()
