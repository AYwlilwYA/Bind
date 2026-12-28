"""Independent held-out graph and practical inventory application source.

This file only builds editable Bind JSON; it never translates/checks/lowers
graphs or generates target code. Expected results are computed separately.
Keep heldout fixtures away from compiler implementation until candidate freeze.
"""
import random

def C(v): return {"op":"const","value":v}
def R(k): return {"op":"ref","id":k}
def P(name,*args): return {"op":"prim","name":name,"args":list(args)}
def B(target,value): return {"op":"bind","target":target,"value":value}
def E(value,reason=None):
    x={"op":"end","value":value}
    if reason:x["reason"]=reason
    return x
def IF(cond,body,otherwise=None):
    x={"op":"activate","mode":"once","cond":cond,"body":body}
    if otherwise is not None:x["else"]=otherwise
    return x
def WHILE(cond,body): return {"op":"activate","mode":"keep","cond":cond,"body":body}
def FN(params,returns,body,**kw):return {"params":params,"returns":returns,"body":body,**kw}
def Call(target,**args):return {"op":"call","target":target,"args":[{"port":k,"value":v} for k,v in args.items()]}
def Ref(package,definition,version="1"):return {"package":package,"version":version,"def":definition}
def Record(**fields):return {"op":"record","fields":fields}
def List(*items):return {"op":"list","items":list(items)}
def graph(entry,defs):return {"schema":1,"entry":entry,"defs":defs}
def field(x,k):return P("get",x,C(k))
def add(x,y):return P("add",x,y)
def sub(x,y):return P("sub",x,y)
def eq(x,y):return P("eq",x,y)
def lt(x,y):return P("lt",x,y)
def gt(x,y):return P("gt",x,y)
def both(x,y):return P("and",x,y)
def either(x,y):return P("or",x,y)
def append(x,y):return P("append",x,y)

def heldout():
    # Deliberately non-demo IDs, invocation ports not in sorted order, loops
    # with dynamic list access, conditionals, collections, actual traps and
    # read order. No compiler implementation imports or fixture answers.
    return graph("audit.batch",{
        "arith.affine":FN({"offset":"i64","sample":"i64","weight":"i64"},"i64",[
            E(sub(P("mul",R("sample"),R("weight")),R("offset")))]),
        "arith.bounded":FN({"ceiling":"i64","n":"i64"},"i64",[
            IF(lt(R("n"),C(0)),[E(C(0))]),IF(gt(R("n"),R("ceiling")),[E(R("ceiling"))]),E(R("n"))]),
        "audit.batch":FN({"ceiling":"i64","offset":"i64","samples":{"list":"i64"},"weight":"i64"},"any",[
            B("i",C(0)),B("total",C(0)),B("accepted",List()),B("rejects",C(0)),
            WHILE(lt(R("i"),P("len",R("samples"))),[
                B("sample",P("get",R("samples"),R("i"))),
                B("raw",Call("arith.affine",weight=R("weight"),sample=R("sample"),offset=R("offset"))),
                B("bounded",Call("arith.bounded",n=R("raw"),ceiling=R("ceiling"))),
                IF(eq(R("bounded"),R("raw")),[B("accepted",append(R("accepted"),R("bounded")))],[B("rejects",add(R("rejects"),C(1)))]),
                B("total",add(R("total"),R("bounded"))),B("i",add(R("i"),C(1)))]),
            E(Record(accepted=R("accepted"),rejects=R("rejects"),total=R("total"),short_circuit=P("and",C(False),eq(P("div",C(1),C(0)),C(1)))))]),
        "audit.bounds":FN({},"any",[E(P("get",C([8]),C(4)))]),
        "audit.divide":FN({},"i64",[E(P("div",C(13),C(0)))]),
        "audit.order":FN({},"i64",[E(Call("arith.affine",sample=P("get",C([7]),C(3)),offset=P("div",C(1),C(0)),weight=C(1)))]),
        "audit.overflow":FN({},"i64",[E(add(C((1<<63)-1),C(1)))]),
    })

def heldout_inputs():
    yield {"samples":[],"weight":4,"offset":5,"ceiling":22}
    yield {"samples":[-7,0,1,2,3,4,8,99],"weight":3,"offset":5,"ceiling":17}
    rng=random.Random(843062)
    for _ in range(30):yield {"samples":[rng.randint(-30,90) for _ in range(rng.randrange(1,40))],"weight":rng.randrange(-4,7),"offset":rng.randrange(-10,20),"ceiling":rng.randrange(0,90)}

def heldout_oracle(args):
    raw=[x*args["weight"]-args["offset"] for x in args["samples"]]
    bounded=[min(args["ceiling"],max(0,v)) for v in raw]
    return {"accepted":[v for v,b in zip(raw,bounded) if v==b],"rejects":sum(v!=b for v,b in zip(raw,bounded)),"total":sum(bounded),"short_circuit":False}

def inventory_bundle(durable=False):
    """Three real packages, separate stock ledger/order policy/workflow modules.

    State and business rules are authored in Bind; no host branch performs an
    inventory operation. Requests reserve exactly one SKU and order identifier.
    """
    stock={
      "Find":FN({"items":{"list":"any"},"sku":"text"},"i64",[
        B("i",C(0)),WHILE(lt(R("i"),P("len",R("items"))),[
            IF(eq(field(P("get",R("items"),R("i")),"sku"),R("sku")),[E(R("i"))]),
            B("i",add(R("i"),C(1)))]),E(C(-1))]),
      "Move":FN({"items":{"list":"any"},"sku":"text","available_delta":"i64","held_delta":"i64","sold_delta":"i64"},{"list":"any"},[
        B("i",C(0)),B("out",List()),WHILE(lt(R("i"),P("len",R("items"))),[
            B("row",P("get",R("items"),R("i"))),
            IF(eq(field(R("row"),"sku"),R("sku")),[B("row",Record(sku=R("sku"),available=add(field(R("row"),"available"),R("available_delta")),held=add(field(R("row"),"held"),R("held_delta")),sold=add(field(R("row"),"sold"),R("sold_delta"))))]),
            B("out",append(R("out"),R("row"))),B("i",add(R("i"),C(1)))]),E(R("out"))]),
      "Check":FN({"items":{"list":"any"},"sku":"text","qty":"i64"},"bool",[
        B("idx",Call("Find",sku=R("sku"),items=R("items"))),
        IF(either(lt(R("idx"),C(0)),P("le",R("qty"),C(0))),[E(C(False))]),
        E(P("ge",field(P("get",R("items"),R("idx")),"available"),R("qty")))]),
    }
    order_index={
      "Find":FN({"orders":{"list":"any"},"id":"text"},"i64",[
        B("i",C(0)),WHILE(lt(R("i"),P("len",R("orders"))),[
            IF(eq(field(P("get",R("orders"),R("i")),"id"),R("id")),[E(R("i"))]),B("i",add(R("i"),C(1)))]),E(C(-1))]),
      "Mark":FN({"orders":{"list":"any"},"id":"text","status":"text"},{"list":"any"},[
        B("i",C(0)),B("out",List()),WHILE(lt(R("i"),P("len",R("orders"))),[
            B("row",P("get",R("orders"),R("i"))),
            IF(eq(field(R("row"),"id"),R("id")),[B("row",Record(id=R("id"),sku=field(R("row"),"sku"),qty=field(R("row"),"qty"),status=R("status")))]),
            B("out",append(R("out"),R("row"))),B("i",add(R("i"),C(1)))]),E(R("out"))]),
    }
    # Result wraps state and outcome once rather than duplicating every reject.
    policies={
      "Result":FN({"state":"any","reason":"text","ok":"bool"},"any",[E(Record(state=R("state"),result=Record(ok=R("ok"),reason=R("reason"))))]),
      "Reserve":FN({"state":"any","req":"any"},"any",[
        B("id",field(R("req"),"id")),B("sku",field(R("req"),"sku")),B("qty",field(R("req"),"qty")),
        IF(P("ge",Call("Find",id=R("id"),orders=field(R("state"),"orders")),C(0)),[E(Call("Result",ok=C(False),reason=C("duplicate"),state=R("state")))]),
        IF(P("not",Call(Ref("stock","Check"),sku=R("sku"),qty=R("qty"),items=field(R("state"),"items"))),[E(Call("Result",reason=C("unavailable"),ok=C(False),state=R("state")))]),
        B("items",Call(Ref("stock","Move"),sku=R("sku"),items=field(R("state"),"items"),sold_delta=C(0),held_delta=R("qty"),available_delta=sub(C(0),R("qty")))),
        B("orders",append(field(R("state"),"orders"),Record(id=R("id"),sku=R("sku"),qty=R("qty"),status=C("held")))),
        E(Call("Result",state=Record(items=R("items"),orders=R("orders")),reason=C("reserved"),ok=C(True)))]),
      "Finish":FN({"state":"any","req":"any","action":"text"},"any",[
        B("id",field(R("req"),"id")),B("idx",Call("Find",orders=field(R("state"),"orders"),id=R("id"))),
        IF(lt(R("idx"),C(0)),[E(Call("Result",state=R("state"),ok=C(False),reason=C("missing")))]),
        B("order",P("get",field(R("state"),"orders"),R("idx"))),
        IF(P("ne",field(R("order"),"status"),C("held")),[E(Call("Result",state=R("state"),reason=C("terminal"),ok=C(False)))]),
        B("qty",field(R("order"),"qty")),B("sku",field(R("order"),"sku")),
        B("available",C(0)),B("sold",C(0)),B("status",C("committed")),
        IF(eq(R("action"),C("cancel")),[B("available",R("qty")),B("status",C("cancelled"))],[B("sold",R("qty"))]),
        B("items",Call(Ref("stock","Move"),items=field(R("state"),"items"),sku=R("sku"),available_delta=R("available"),sold_delta=R("sold"),held_delta=sub(C(0),R("qty")))),
        B("orders",Call("Mark",status=R("status"),id=R("id"),orders=field(R("state"),"orders"))),
        E(Call("Result",state=Record(items=R("items"),orders=R("orders")),ok=C(True),reason=R("status")))]),
      "Apply":FN({"state":"any","req":"any"},"any",[
        B("action",field(R("req"),"kind")),
        IF(eq(R("action"),C("reserve")),[E(Call("Reserve",req=R("req"),state=R("state")))]),
        IF(either(eq(R("action"),C("cancel")),eq(R("action"),C("commit"))),[E(Call("Finish",action=R("action"),state=R("state"),req=R("req")))]),
        E(Call("Result",ok=C(False),reason=C("unknown_action"),state=R("state")))]),
    }
    workflow={
      "Batch":FN({"state":"any","requests":{"list":"any"}},"any",[
        B("i",C(0)),B("out",List()),WHILE(lt(R("i"),P("len",R("requests"))),[
            B("r",Call(Ref("orders","Apply"),req=P("get",R("requests"),R("i")),state=R("state"))),
            B("state",field(R("r"),"state")),B("out",append(R("out"),field(R("r"),"result"))),B("i",add(R("i"),C(1)))]),
        E(Record(state=R("state"),results=R("out")))]),
      "Step":FN({"state":"any","event":"any"},"any",[
        IF(eq(field(R("event"),"kind"),C("finish")),[E(Record(state=R("state"),reconcile=R("state"),commands=List(C({"op":"close"}))))]),
        B("r",Call(Ref("orders","Apply"),state=R("state"),req=field(R("event"),"payload"))),
        E(Record(state=field(R("r"),"state"),commands=List(Record(op=C("emit"),name=C("inventory.result"),value=field(R("r"),"result")))))]),
    }
    return {"schema":"bind-bundle-v1","entry":Ref("workflow","Step" if durable else "Batch"),"packages":[
        {"id":"workflow","version":"1","exports":["Batch","Step"],"modules":{"application":{"defs":workflow}}},
        {"id":"orders","version":"1","exports":["Apply"],"modules":{"index":{"defs":order_index},"policy":{"defs":policies}}},
        {"id":"stock","version":"1","exports":["Check","Move"],"modules":{"ledger":{"defs":stock}}},
    ]}

def inventory_initial():
    return {"items":[{"sku":sku,"available":q,"held":0,"sold":0} for sku,q in (("A",90),("B",70),("C",55))],"orders":[]}

def inventory_requests(count=500):
    # Fixed edge cases before randomized interleavings.
    result=[{"kind":"reserve","id":"edge-1","sku":"A","qty":14},
            {"kind":"reserve","id":"edge-1","sku":"B","qty":1},
            {"kind":"cancel","id":"edge-1"},{"kind":"commit","id":"edge-1"},
            {"kind":"reserve","id":"edge-2","sku":"B","qty":70},{"kind":"commit","id":"edge-2"},
            {"kind":"reserve","id":"edge-3","sku":"B","qty":1},
            {"kind":"reserve","id":"edge-4","sku":"C","qty":0},{"kind":"reserve","id":"edge-5","sku":"Z","qty":1},
            {"kind":"cancel","id":"no-such"},{"kind":"bogus","id":"edge-1"}]
    rng=random.Random(403822)
    for i in range(count-len(result)):
        name="order-"+str(rng.randrange(90))
        action=rng.choices(["reserve","commit","cancel","bogus"],[5,3,3,1])[0]
        r={"kind":action,"id":name}
        if action=="reserve":r.update(sku=rng.choice(["A","B","C","Z"]),qty=rng.randint(-1,9))
        result.append(r)
    return result

def inventory_oracle(initial,requests):
    """Independent business rules: imperative standard Python data model,
    not a graph translator or reference Bind interpreter."""
    from copy import deepcopy
    state=deepcopy(initial);items={x["sku"]:x for x in state["items"]};orders={}
    results=[]
    for req in requests:
        kind=req["kind"];oid=req["id"]
        ok=False
        if kind=="reserve":
            if oid in orders:reason="duplicate"
            elif req["sku"] not in items or req["qty"]<=0 or items[req["sku"]]["available"]<req["qty"]:reason="unavailable"
            else:
                item=items[req["sku"]];qty=req["qty"]
                item["available"]-=qty;item["held"]+=qty
                order={"id":oid,"sku":req["sku"],"qty":qty,"status":"held"}
                orders[oid]=order;state["orders"].append(order);ok=True;reason="reserved"
        elif kind in ("commit","cancel"):
            if oid not in orders:reason="missing"
            elif orders[oid]["status"]!="held":reason="terminal"
            else:
                order=orders[oid];item=items[order["sku"]];qty=order["qty"];item["held"]-=qty
                if kind=="cancel":item["available"]+=qty;reason="cancelled"
                else:item["sold"]+=qty;reason="committed"
                order["status"]=reason;ok=True
        else:reason="unknown_action"
        results.append({"ok":ok,"reason":reason})
        for item,original in zip(state["items"],initial["items"]):
            assert item["available"]>=0 and item["held"]>=0 and item["sold"]>=0
            assert item["available"]+item["held"]+item["sold"]==original["available"]
    return {"state":state,"results":results}

def heldout_recursive():
    return graph("rec.audit",{
        "rec.sum":FN({"n":"i64"},"i64",[IF(P("le",R("n"),C(0)),[E(C(0))]),E(add(R("n"),Call("rec.sum",n=sub(R("n"),C(1)))))]),
        "rec.classify":FN({"threshold":"i64","value":"i64"},"i64",[
            IF(P("lt",R("value"),R("threshold")),[E(R("value"),"below")]),E(R("value"),"above")],exits=["below","above"]),
        "rec.audit":FN({"n":"i64","label":"text","threshold":"i64"},"any",[
            B("sum",Call("rec.sum",n=R("n"))),B("kind",Call("rec.classify",value=R("sum"),threshold=R("threshold"))),
            E(Record(result=R("kind"),label=P("concat",R("label"),C("✓")),length=P("len",R("label"))))])
    })

def recursive_inputs():
    return [{"n":n,"label":label,"threshold":threshold} for n,label,threshold in
            [(-2,"零",1),(0,"",0),(1,"🧪",2),(2,"a中",2),(5,"x",15),(10,"合同",90),(40,"a🧪中",600),(100,"",9000)]]

def recursive_oracle(args):
    n=max(0,args["n"]);total=n*(n+1)//2
    return {"result":{"reason":"below" if total<args["threshold"] else "above","value":total},"label":args["label"]+"✓","length":len(args["label"])}
