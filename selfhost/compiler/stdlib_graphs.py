"""Mechanical graph constructors for the initial editable stdlib package JSON.
No parser/checker/lowerer, no precomputed output or test-specific branches.
The emitted graphs themselves are ordinary Bind source."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1] / "stdlib"
ROOT.mkdir(exist_ok=True)
def J(name,x): (ROOT/name).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
def c(x): return {"op":"const","value":x}
def r(x): return {"op":"ref","id":x}
def p(name,*args): return {"op":"prim","name":name,"args":list(args)}
def call(target,**args): return {"op":"call","target":target,"args":[{"port":k,"value":v} for k,v in args.items()]}
def rec(**fields): return {"op":"record","fields":fields}
def b(name,value): return {"op":"bind","target":name,"value":value}
def end(value): return {"op":"end","value":value}
def branch(cond,yes,no=()): return {"op":"activate","mode":"once","cond":cond,"body":list(yes),"else":list(no)}
def loop(cond,body): return {"op":"activate","mode":"keep","cond":cond,"body":body,"else":[]}
def L(t): return {"list":t}
def R(**fields): return {"record":fields}
def cell(t): return {"cell":t}
def fn(params,ret,*body,types=None): return dict(params=params,returns=ret,body=list(body),**({"type_params":types} if types else {}))
I="i64"; T="text"; B="bool"; A="any"; U="unit"; LB=L(I); LA=L(A); LT=L(T)
OPT=R(present=B,value=A); RES=R(ok=B,value=A,error=T)
def ok(v): return call("result.ok",value=v)
def err(s): return call("result.error",error=c(s))
def some(v): return call("option.some",value=v)
def none(): return call("option.none")
def op2(name,x,y):return p(name,r(x),r(y))
def field(name,key):return p("get",r(name),c(key))
def step(name):return b(name,p("add",r(name),c(1)))
def wrap(params,ret,prim,ports=None):return fn(params,ret,end(p(prim,*(r(k) for k in (ports or params)))))
mods={}
mods["result"]={
"option.some":fn({"value":A},OPT,end(rec(present=c(True),value=r("value")))),
"option.none":fn({},OPT,end(rec(present=c(False),value=c(None)))),
"option.or":fn({"value":OPT,"fallback":A},A,end(p("select",field("value","present"),field("value","value"),r("fallback")))),
"result.ok":fn({"value":A},RES,end(rec(ok=c(True),value=r("value"),error=c("")))),
"result.error":fn({"error":T},RES,end(rec(ok=c(False),value=c(None),error=r("error")))),
"result.is_ok":fn({"result":RES},B,end(field("result","ok"))),
}
mods["numeric"]={
"num.min":fn({"a":I,"b":I},I,end(p("select",op2("lt","a","b"),r("a"),r("b")))),
"num.max":fn({"a":I,"b":I},I,end(p("select",op2("gt","a","b"),r("a"),r("b")))),
"num.clamp":fn({"value":I,"low":I,"high":I},RES,branch(op2("gt","low","high"),[end(err("invalid bounds"))]),end(ok(call("num.min",a=call("num.max",a=r("value"),b=r("low")),b=r("high"))))),
"num.abs":fn({"value":I},RES,branch(p("eq",r("value"),c(-(2**63))),[end(err("i64 overflow"))]),branch(p("lt",r("value"),c(0)),[end(ok(p("sub",c(0),r("value"))))]),end(ok(r("value")))),
"num.gcd":fn({"a":I,"b":I},RES,branch(p("or",p("lt",r("a"),c(0)),p("lt",r("b"),c(0))),[end(err("nonnegative inputs required"))]),loop(p("ne",r("b"),c(0)),[b("rem",op2("mod","a","b")),b("a",r("b")),b("b",r("rem"))]),end(ok(r("a")))),
"num.divmod":fn({"a":I,"b":I},RES,branch(p("eq",r("b"),c(0)),[end(err("division by zero"))]),branch(p("and",p("eq",r("a"),c(-(2**63))),p("eq",r("b"),c(-1))),[end(err("i64 overflow"))]),end(ok(rec(quotient=op2("div","a","b"),remainder=op2("mod","a","b"))))),
}
mods["text"]={
"text.length":wrap({"value":T},I,"len"),
"text.concat":wrap({"a":T,"b":T},T,"concat"),
"text.slice":wrap({"value":T,"start":I,"end":I},T,"slice"),
"text.starts_with":fn({"value":T,"prefix":T},B,b("n",p("len",r("prefix"))),branch(p("gt",r("n"),p("len",r("value"))),[end(c(False))]),end(p("eq",p("slice",r("value"),c(0),r("n")),r("prefix")))),
"text.join":wrap({"values":LT,"separator":T},T,"join_text"),
"text.i64":wrap({"value":I},T,"i64_text"),
"text.to_i64":wrap({"value":T},I,"text_i64"),
}
mods["bytes"]={
"bytes.from_text":wrap({"value":T},LB,"text_bytes"),
"bytes.to_text":wrap({"value":LB},T,"bytes_text"),
"bytes.slice":wrap({"value":LB,"start":I,"end":I},LB,"slice"),
"bytes.valid":fn({"value":A},B,branch(p("not",p("is_list",r("value"))),[end(c(False))]),b("i",c(0)),loop(p("lt",r("i"),p("len",r("value"))),[b("item",p("get",r("value"),r("i"))),branch(p("not",p("is_i64",r("item"))),[end(c(False))]),branch(p("or",p("lt",r("item"),c(0)),p("gt",r("item"),c(255))),[end(c(False))]),step("i")]),end(c(True))),
"bytes.reverse":fn({"value":LB},LB,b("i",p("len",r("value"))),b("out",c([])),loop(p("gt",r("i"),c(0)),[b("i",p("sub",r("i"),c(1))),b("out",p("append",r("out"),p("get",r("value"),r("i"))))]),end(r("out"))),
}
mods["collections"]={
"list.sum":fn({"values":LB},I,b("total",c(0)),b("i",c(0)),loop(p("lt",r("i"),p("len",r("values"))),[b("total",p("add",r("total"),p("get",r("values"),r("i")))),step("i")]),end(r("total"))),
"list.contains":fn({"values":LA,"value":A},B,b("i",c(0)),loop(p("lt",r("i"),p("len",r("values"))),[branch(p("eq",p("get",r("values"),r("i")),r("value")),[end(c(True))]),step("i")]),end(c(False))),
"list.try_get":fn({"values":LA,"index":I},OPT,branch(p("or",p("lt",r("index"),c(0)),p("ge",r("index"),p("len",r("values")))),[end(none())]),end(some(p("get",r("values"),r("index"))))),
"list.reverse":fn({"values":LA},LA,b("out",c([])),b("i",p("len",r("values"))),loop(p("gt",r("i"),c(0)),[b("i",p("sub",r("i"),c(1))),b("out",p("append",r("out"),p("get",r("values"),r("i"))))]),end(r("out"))),
"list.append":fn({"values":L("T"),"value":"T"},L("T"),end(p("append",r("values"),r("value"))),types=["T"]),
"record.try_get":fn({"value":A,"key":T},OPT,branch(p("not",p("is_record",r("value"))),[end(none())]),branch(p("has",r("value"),r("key")),[end(some(p("get",r("value"),r("key"))))]),end(none())),
"record.put":wrap({"value":A,"key":T,"item":A},A,"put"),
"record.drop":wrap({"value":A,"key":T},A,"drop_key"),
"record.has":wrap({"value":A,"key":T},B,"has"),
"record.keys":wrap({"value":A},LT,"keys"),
}
mods["json"]={"json.encode":wrap({"value":A},T,"json_text"),"json.decode":wrap({"value":T},A,"text_json")}
mods["time_random"]={
"time.now_virtual":wrap({},I,"now"),
"random.next":fn({"seed":I},RES,branch(p("or",p("le",r("seed"),c(0)),p("ge",r("seed"),c(2147483647))),[end(err("seed must be 1..2147483646"))]),b("next",p("mod",p("mul",r("seed"),c(48271)),c(2147483647))),end(ok(rec(seed=r("next"),value=r("next"))))),
}
mods["test_log"]={
"test.equal":fn({"actual":A,"expected":A},RES,branch(p("eq",r("actual"),r("expected")),[end(ok(c(True)))]),end(err("values differ"))),
"log.entry":fn({"level":T,"message":T,"data":A},R(level=T,message=T,data=A),end(rec(level=r("level"),message=r("message"),data=r("data")))),
}
mods["resources"]={
"cell.new":fn({"value":"T"},cell("T"),end(p("alloc",r("value"))),types=["T"]),
"cell.read":fn({"cell":cell("T")},"T",end(p("read",r("cell"))),types=["T"]),
"cell.write":fn({"cell":cell("T"),"value":"T"},B,end(p("write",r("cell"),r("value"))),types=["T"]),
}
mods["buffers"]={
"buffer.new":fn({},LB,end(c([]))),
"buffer.append":fn({"buffer":LB,"chunk":LB},LB,b("i",c(0)),loop(p("lt",r("i"),p("len",r("chunk"))),[b("buffer",p("append",r("buffer"),p("get",r("chunk"),r("i")))),step("i")]),end(r("buffer"))),
"buffer.take":fn({"buffer":LB,"max":I},RES,branch(p("lt",r("max"),c(0)),[end(err("negative chunk size"))]),b("size",call("num.min",a=r("max"),b=p("len",r("buffer")))),end(ok(rec(chunk=p("slice",r("buffer"),c(0),r("size")),rest=p("slice",r("buffer"),r("size"),p("len",r("buffer"))))))),
}
def package(id,mods,imports=None):
    data={"id":id,"version":"1","exports":sorted(k for m in mods.values() for k in m),"modules":{k:{"defs":v} for k,v in mods.items()}}
    if imports:data["modules"]["capability_imports"]={"imports":imports}
    return data
std=package("Bind.Std",mods)
J("Bind.Std@1.json",std)
def foreign(package_name,name,params,ret):return {"package":package_name,"version":"1","operation":name,"abi":"bind-c-v1","params":params,"returns":ret}
def proxy(name,params,ret,imports,pack,operation=None):
    imports[name]=foreign(pack,operation or name,params,ret)
    return fn(params,ret,end(call(name,**{k:r(k) for k in params})))
counter={"resource":"BindC.Counter"};pair=R(x=I,y=I,enabled=B)
ci={}; cm={}
for name,op,params,ret in [
("c.add","i64_add",{"a":I,"b":I},I),("c.pair_adjust","pair_adjust",{"value":pair},pair),
("c.reverse","bytes_reverse",{"bytes":LB},LB),("c.counter_new","counter_new",{"initial":I},counter),
("c.counter_add","counter_add",{"handle":counter,"delta":I},I),("c.counter_close","counter_close",{"handle":counter},U)]:
    cm[name]=proxy("native."+op,params,ret,ci,"BindC",op)
native_package=package("Bind.Native",{"c":cm},ci)
native_package["defs"]=native_package["modules"].pop("c")["defs"]
J("Bind.Native@1.json",native_package)
stream={"resource":"Bind.StdHost.Stream"}; hi={}; hm={}
for name,op,params,ret in [
("file.input","input",{},stream),("file.output","output",{},stream),
("file.read","read",{"handle":stream,"max":I},LB),("file.write","write",{"handle":stream,"bytes":LB},I),
("file.close","close",{"handle":stream},U),("time.monotonic_ms","monotonic_ms",{},I),
("time.wall_ms","wall_ms",{},I),("random.os_bytes","os_bytes",{"count":I},LB)]:
    hm[name]=proxy("native."+op,params,ret,hi,"Bind.StdHost",op)
J("Bind.IO@1.json",package("Bind.IO",{"io":hm},hi))
# Explicit limited library-supplied foreign call translation, not arbitrary C/C++.
J("Bind.Native@1.rules.json",{"schema":"bind-foreign-call-v1","calls":{
    "bind_add":{"languages":["c","cpp"],"ports":["a","b"],"source_parameters":["a","b"],"target":{"package":"Bind.Native","version":"1","def":"c.add"}},
},"streams":{}})

def cross(pkg,name,**args):
    return call({"package":pkg,"version":"1","def":name},**args)
def stdcall(name,**args):return cross("Bind.Std",name,**args)
def nativecall(name,**args):return cross("Bind.Native",name,**args)
def iocall(name,**args):return cross("Bind.IO",name,**args)
# One real package application with stable cross-module calls and user inputs.
demo=package("stdlib-demo",{
"main":{"main":fn({"x":I,"message":T},A,
    b("box",stdcall("cell.new",value=r("x"))),b("changed",stdcall("cell.write",cell=r("box"),value=p("add",r("x"),c(1)))),
    b("opt",stdcall("record.try_get",value=c({"z":9,"a":4}),key=c("a"))),
    b("encoded",stdcall("json.encode",value=rec(message=r("message"),x=r("x")))),
    end(rec(gcd=stdcall("num.gcd",a=r("x"),b=c(18)),clamp=stdcall("num.clamp",value=r("x"),low=c(0),high=c(20)),
       division=stdcall("num.divmod",a=c(-7),b=c(3)),overflow=stdcall("num.abs",value=c(-(2**63))),
       length=stdcall("text.length",value=r("message")),prefix=stdcall("text.starts_with",value=r("message"),prefix=c("你")),
       part=stdcall("text.slice",value=r("message"),start=c(1),end=c(3)),
       joined=stdcall("text.join",values=c(["甲","乙","丙"]),separator=c("/")),
       roundtrip=stdcall("bytes.to_text",value=stdcall("bytes.from_text",value=r("message"))),
       reverse=stdcall("bytes.reverse",value=c([0,255,2])),invalid_bytes=stdcall("bytes.valid",value=c([0,256])),
       updated=stdcall("record.put",value=c({"a":1}),key=c("b"),item=r("x")),
       keys=stdcall("record.keys",value=c({"z":9,"a":4})),option=stdcall("option.or",value=r("opt"),fallback=c(0)),
       missing=stdcall("list.try_get",values=c([1,2]),index=c(-1)),sum=stdcall("list.sum",values=c([1,2,3])),
       appended=stdcall("list.append",values=c([1,2]),value=r("x")),decoded=stdcall("json.decode",value=r("encoded")),
       random=stdcall("random.next",seed=c(1)),cell=stdcall("cell.read",cell=r("box")),
       test=stdcall("test.equal",actual=c(4),expected=c(4)),log=stdcall("log.entry",level=c("info"),message=r("message"),data=r("x")),
       buffer=stdcall("buffer.take",buffer=stdcall("buffer.append",buffer=c([1,2]),chunk=c([3,4])),max=c(3))
    )))},
"native":{"native":fn({"x":I},A,b("h",nativecall("c.counter_new",initial=r("x"))),b("counter",nativecall("c.counter_add",handle=r("h"),delta=c(3))),b("closed",nativecall("c.counter_close",handle=r("h"))),end(rec(sum=nativecall("c.add",a=r("x"),b=c(5)),counter=r("counter"),reverse=nativecall("c.reverse",bytes=c([0,255,2])))))},
"io":{"copy":fn({},A,b("src",iocall("file.input")),b("dst",iocall("file.output")),b("first",iocall("file.read",handle=r("src"),max=c(3))),b("rest",iocall("file.read",handle=r("src"),max=c(65536))),b("eof",iocall("file.read",handle=r("src"),max=c(1))),
    b("w1",iocall("file.write",handle=r("dst"),bytes=r("first"))),b("w2",iocall("file.write",handle=r("dst"),bytes=r("rest"))),
    b("closed_in",iocall("file.close",handle=r("src"))),b("closed_out",iocall("file.close",handle=r("dst"))),
    end(rec(read_first=r("first"),read_rest=r("rest"),eof=r("eof"),written=p("add",r("w1"),r("w2")),
       monotonic=iocall("time.monotonic_ms"),wall=iocall("time.wall_ms"),random=iocall("random.os_bytes",count=c(16))))),
    "open_without_close":fn({},A,b("h",iocall("file.input")),end(c(True))),
    "random_bad":fn({},LB,end(iocall("random.os_bytes",count=c(65537)))),
    "file_bad_mode":fn({},A,b("h",iocall("file.output")),end(iocall("file.read",handle=r("h"),max=c(1)))),
    "virtual":fn({},I,end(stdcall("time.now_virtual")))}})
J("demo.app@1.json",demo)
cppi={}; cppm={}
for name,op,params,ret in [
("cpp.format_i64","format_i64",{"value":I},LB),
("cpp.join_bytes","join_bytes",{"left":LB,"right":LB},LB)
]:
    cppm[name]=proxy("native."+op,params,ret,cppi,"BindCpp",op)
cpp_package=package("Bind.Cpp",{"cpp":cppm},cppi)
cpp_package["defs"]=cpp_package["modules"].pop("cpp")["defs"]
J("Bind.Cpp@1.json",cpp_package)
J("Bind.Cpp@1.rules.json",{"schema":"bind-foreign-call-v1","calls":{
    "cpp_format_i64":{"languages":["cpp"],"ports":["value"],"source_parameters":["n"],"target":{"package":"Bind.Cpp","version":"1","def":"cpp.format_i64"}}
},"streams":{}})
demo["modules"]["cpp"]={"defs":{
"cpp":fn({"x":I},A,b("formatted",cross("Bind.Cpp","cpp.format_i64",value=r("x"))),
    end(rec(formatted=stdcall("bytes.to_text",value=r("formatted")),joined=cross("Bind.Cpp","cpp.join_bytes",left=r("formatted"),right=c([0,255]))))),
"cpp_overflow":fn({"left":LB,"right":LB},LB,end(cross("Bind.Cpp","cpp.join_bytes",left=r("left"),right=r("right"))))}}
demo["exports"]+=["cpp","cpp_overflow"];demo["exports"].sort();J("demo.app@1.json",demo)
