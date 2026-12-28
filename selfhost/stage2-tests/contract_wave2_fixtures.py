"""Held-out advanced language fixtures for later actual compiler wave.
Authored independently of component implementation. No source translator."""
from contract_fixtures import *
def generic_graph(bad=False,dynamic=False):
    choose=FN({"flag":"bool","left":"T","right":"T"},"T",[IF(R("flag"),[E(R("left"))]),E(R("right"))],type_params=["T"])
    extract=FN({"packet":{"record":{"key":"text","payload":"T"}}},"T",[E(field(R("packet"),"payload"))],type_params=["T"])
    first=FN({"values":{"list":"T"}},"T",[E(P("get",R("values"),C(0)))],type_params=["T"])
    defs={"packet.choose":choose,"packet.extract":extract,"packet.first":first,"erase":FN({"x":"any"},"any",[E(R("x"))])}
    if bad:
        right=Call("erase",x=C(True)) if dynamic else C(True)
        defs["main"]=FN({},"any",[E(Call("packet.choose",flag=C(True),right=right,left=C(17)))])
    else:
        defs["main"]=FN({"flag":"bool"},"any",[
            B("ints",Call("packet.choose",right=C(23),flag=R("flag"),left=C(-4))),
            B("txt",Call("packet.choose",left=C("中"),flag=R("flag"),right=C("🧪"))),
            B("packet",Call("packet.extract",packet=Record(key=C("nested"),payload=Record(points=C([8,3]),name=C("仓"))))),
            B("list",Call("packet.choose",right=C([3,7]),left=C([8,-1]),flag=R("flag"))),
            E(Record(i=R("ints"),t=R("txt"),packet=R("packet"),list=R("list"),first=Call("packet.first",values=R("list"))))])
    return graph("main",defs)
def generic_oracle(flag):
    data=[8,-1] if flag else [3,7]
    return {"i":-4 if flag else 23,"t":"中" if flag else "🧪","packet":{"points":[8,3],"name":"仓"},"list":data,"first":data[0]}
def closure(target,**captures):return {"op":"closure","target":target,"captures":[{"port":k,"value":v} for k,v in captures.items()]}
def invoke(value,**args):return {"op":"invoke","value":value,"args":[{"port":k,"value":v} for k,v in args.items()]}
def closure_graph():
    return graph("main",{
        "accrue":FN({"held":"i64","delta":"i64"},"i64",[B("held",add(R("held"),R("delta"))),E(R("held"))]),
        "factory":FN({"initial":"i64"},"any",[E(closure("accrue",held=R("initial")))]),
        "main":FN({"offset":"i64"},"any",[
            B("x",C(10)),B("shared",closure("accrue",held=R("x"))),B("x",C(20)),
            B("first",invoke(R("shared"),delta=R("offset"))),B("after",R("x")),
            B("a",Call("factory",initial=C(100))),B("b",Call("factory",initial=C(200))),
            B("a1",invoke(R("a"),delta=C(7))),B("b1",invoke(R("b"),delta=C(-5))),
            B("a2",invoke(R("a"),delta=C(3))),E(Record(first=R("first"),after=R("after"),a1=R("a1"),a2=R("a2"),b1=R("b1")))])
    })
def closure_oracle(offset):return {"first":20+offset,"after":20+offset,"a1":107,"a2":110,"b1":195}
def closure_signature_mismatch():
    required={"closure":{"params":{"n":"i64"},"returns":"i64"}}
    return graph("main",{
        "wrong":FN({"n":"text"},"i64",[E(C(4))]),
        "erase":FN({"x":"any"},"any",[E(R("x"))]),
        "consume":FN({"f":required},"i64",[E(invoke(R("f"),n=C(7)))]),
        "main":FN({},"i64",[E(Call("consume",f=Call("erase",x=closure("wrong"))))])
    })
def multi_exit_graph():return heldout_recursive()

def generic_parametric_graph():
    g=generic_graph()
    g["defs"]["main"]=FN({"flag":"bool","a":"i64","b":"i64","x":"text","y":"text","xs":{"list":"i64"},"ys":{"list":"i64"}},"any",[
        B("i",Call("packet.choose",right=R("b"),flag=R("flag"),left=R("a"))),
        B("t",Call("packet.choose",left=R("x"),right=R("y"),flag=R("flag"))),
        B("ls",Call("packet.choose",flag=R("flag"),right=R("ys"),left=R("xs"))),
        B("rec",Call("packet.extract",packet=Record(key=C("record"),payload=Record(id=R("t"),values=R("ls"))))),
        E(Record(i=R("i"),t=R("t"),list=R("ls"),first=Call("packet.first",values=R("ls")),rec=R("rec")))
    ])
    return g

def generic_parametric_inputs():
    import random
    rng=random.Random(112038)
    for i in range(32):
        yield {"flag":i%2==0,"a":rng.randint(-1000,1000),"b":rng.randint(-1000,1000),
               "x":f"仓{i}","y":f"货🧪{i}","xs":[rng.randint(-50,50) for _ in range(rng.randint(1,9))],
               "ys":[rng.randint(-50,50) for _ in range(rng.randint(1,9))]}
def generic_parametric_oracle(args):
    k=args["flag"];v=args["xs"] if k else args["ys"];text=args["x"] if k else args["y"]
    return {"i":args["a"] if k else args["b"],"t":text,"list":v,"first":v[0],"rec":{"id":text,"values":v}}
def generic_dynamic_graph():
    g=generic_graph()
    g["defs"]["main"]=FN({"input":"any","flag":"bool"},"any",[
        E(Call("packet.choose",flag=R("flag"),left=C(17),right=R("input")))])
    return g

def large_type_graph(fields=8191):
    d={"record":{f"f{i:04}":"i64" for i in range(fields)}}
    return graph("m",{"m":FN({"input":d},"unit",[E(C(None))])})
def generic_projection_graph(fields=1000,multiplicity=10):
    big={"record":{f"f{i:04}":"i64" for i in range(fields)}}
    names=[f"c{i:02}" for i in range(multiplicity)]
    return graph("m",{
        "pack":FN({"x":"T"},{"record":{k:"T" for k in names}},[E(Record(**{k:R("x") for k in names}))],type_params=["T"]),
        "m":FN({"x":big},"any",[E(Call("pack",x=R("x")))])
    })

def scan_inputs():
    # Four exact original test_legacy_tooling cases, plus new boundary cases.
    return [
        [["more","skip",{"fault":"bad"}],[],["more","found"],{"fault":"bad"}],
        [["more",{"fault":"read failed"}]],
        [[],["more"]],
        [{"fault":"row read"}],
        [],
        [["more"]*1000],
        [["more"]*999+["found"]],
        [["skip",{"fault":"ignored"}],["found"]],
        [["more"]*999+[{"fault":"last"}]],
        [[42]],
    ]
def scan_oracle(rows):
    for row in rows:
        if not isinstance(row,list):return {"reason":"error","value":row}
        for item in row:
            if item=="found":return {"reason":"ok","value":"found"}
            if item=="skip":break
            if item=="more":continue
            return {"reason":"error","value":item}
    return {"reason":"ok","value":"not-found"}
