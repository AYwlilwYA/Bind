"""Mechanical constructors for the independent Bind package linker graph.
This script only creates source objects. All validation, traversal, queueing,
reference rewriting and visibility logic below execute inside Bind."""
import json
from pathlib import Path
A="any"; I="i64"; B="bool"; T="text"; LA={"list":"any"}
def C(x):return {"op":"const","value":x}
def R(x):return {"op":"ref","id":x}
def P(name,*args):return {"op":"prim","name":name,"args":list(args)}
def F(name,**args):return {"op":"call","target":name,"args":[{"port":k,"value":v} for k,v in args.items()]}
def obj(**fields):return {"op":"record","fields":fields}
def bind(name,v):return {"op":"bind","target":name,"value":v}
def ret(v):return {"op":"end","value":v}
def iff(cond,body,otherwise=()):return {"op":"activate","mode":"once","cond":cond,"body":list(body),"else":list(otherwise)}
def keep(cond,body):return {"op":"activate","mode":"keep","cond":cond,"body":body,"else":[]}
def fn(params,typ,*body):return {"params":params,"returns":typ,"body":list(body)}
def get(x,k):return P("get",R(x),C(k))
def has(x,k):return P("has",R(x),C(k))
def NOT(x):return P("not",x)
def eq(x,y):return P("eq",x,y)
def OR(*args):
    out=args[0]
    for x in args[1:]:out=P("or",out,x)
    return out
def AND(*args):
    out=args[0]
    for x in args[1:]:out=P("and",out,x)
    return out
def cat(*args):
    out=args[0]
    for x in args[1:]:out=P("concat",out,x)
    return out
def plus(name):return bind(name,P("add",R(name),C(1)))
def iterate(seq,index,body):return [bind(index,C(0)),keep(P("lt",R(index),P("len",R(seq))),body+[plus(index)])]
def ok(v):return obj(ok=C(True),value=v)
def bad(code,msg,path=None):return obj(ok=C(False),code=C(code),path=path if path is not None else R("path"),error=C(msg))
def require(cond,code,msg):return iff(NOT(cond),[ret(bad(code,msg))])
def extract(name,expr,out):return [bind(name,expr),iff(NOT(get(name,"ok")),[ret(R(name))]),bind(out,get(name,"value"))]
def rule(key,kind):return {"key":key,"kind":kind}
D={}
D["in_list"]=fn({"xs":LA,"x":A},B,*iterate("xs","i",[iff(eq(P("get",R("xs"),R("i")),R("x")),[ret(C(True))])]),ret(C(False)))
D["shape"]=fn({"x":A,"required":LA,"optional":LA},B,
    iff(NOT(P("is_record",R("x"))),[ret(C(False))]),
    *iterate("required","i",[iff(NOT(P("has",R("x"),P("get",R("required"),R("i")))),[ret(C(False))])]),
    bind("ks",P("keys",R("x"))),
    *iterate("ks","i",[bind("k",P("get",R("ks"),R("i"))),
      iff(NOT(OR(F("in_list",xs=R("required"),x=R("k")),F("in_list",xs=R("optional"),x=R("k")))),[ret(C(False))])]),ret(C(True)))
D["identity"]=fn({"x":A,"bound":I},B,iff(NOT(P("is_text",R("x"))),[ret(C(False))]),bind("length",P("len",P("text_bytes",R("x")))),ret(AND(P("gt",R("length"),C(0)),P("le",R("length"),R("bound")))))
D["coord_valid"]=fn({"x":A},B,iff(NOT(F("identity",x=R("x"),bound=C(128))),[ret(C(False))]),bind("bytes",P("text_bytes",R("x"))),
    *iterate("bytes","i",[bind("n",P("get",R("bytes"),R("i"))),iff(NOT(OR(
       AND(P("ge",R("n"),C(65)),P("le",R("n"),C(90))),
       AND(P("ge",R("n"),C(97)),P("le",R("n"),C(122))),
       AND(P("ge",R("n"),C(48)),P("le",R("n"),C(57))),
       eq(R("n"),C(46)),eq(R("n"),C(95)),eq(R("n"),C(45)))),[ret(C(False))])]),ret(C(True)))
D["version_valid"]=fn({"x":A},B,ret(AND(F("coord_valid",x=R("x")),NOT(OR(eq(R("x"),C("latest")),eq(R("x"),C("head")),eq(R("x"),C("stable")))))))
D["add_refs"]=fn({"a":LA,"b":LA},LA,*iterate("b","i",[bind("a",P("append",R("a"),P("get",R("b"),R("i"))))]),ret(R("a")))
D["coord"]=fn({"package":T,"version":T},T,ret(cat(R("package"),C("@"),R("version"))))
D["reference"]=fn({"coord":T,"defid":T},A,ret(obj(coord=R("coord"),defid=R("defid"),name=cat(R("coord"),C("::"),R("defid")))))
D["pinned"]=fn({"x":A,"path":T},A,
    require(F("shape",x=R("x"),required=C(["package","version","def"]),optional=C([])),"E_SCHEMA","invalid pinned reference shape"),
    require(AND(F("coord_valid",x=get("x","package")),F("version_valid",x=get("x","version")),F("identity",x=get("x","def"),bound=C(1024))),"E_LINK","invalid pinned reference coordinate"),
    ret(ok(F("reference",coord=F("coord",package=get("x","package"),version=get("x","version")),defid=get("x","def")))))
D["partition"]=fn({"block":A,"parts":A,"path":T},A,
    bind("defs",get("parts","defs")),bind("imports",get("parts","imports")),
    # Known section names only. No recursive arbitrary JSON rewrite.
    iff(has("block","defs"),[bind("section",get("block","defs")),require(P("is_record",R("section")),"E_SCHEMA","expected defs map"),
      bind("names",P("keys",R("section"))),*iterate("names","i",[bind("name",P("get",R("names"),R("i"))),
       require(AND(F("identity",x=R("name"),bound=C(1024)),NOT(P("has",R("defs"),R("name"))),NOT(P("has",R("imports"),R("name")))),"E_LINK","duplicate or invalid definition ID"),
       bind("defs",P("put",R("defs"),R("name"),P("get",R("section"),R("name"))))])]),
    iff(has("block","imports"),[bind("section",get("block","imports")),require(P("is_record",R("section")),"E_SCHEMA","expected imports map"),
      bind("names",P("keys",R("section"))),*iterate("names","i",[bind("name",P("get",R("names"),R("i"))),
       require(AND(F("identity",x=R("name"),bound=C(1024)),NOT(P("has",R("defs"),R("name"))),NOT(P("has",R("imports"),R("name")))),"E_LINK","duplicate or invalid import ID"),
       bind("imports",P("put",R("imports"),R("name"),P("get",R("section"),R("name"))))])]),
    ret(ok(obj(defs=R("defs"),imports=R("imports")))))
D["prepare_package"]=fn({"package":A,"path":T},A,
    require(F("shape",x=R("package"),required=C(["id","version","exports"]),optional=C(["defs","imports","modules"])),"E_SCHEMA","invalid package shape"),
    require(AND(F("coord_valid",x=get("package","id")),F("version_valid",x=get("package","version"))),"E_LINK","invalid exact package coordinate"),
    require(OR(has("package","defs"),has("package","modules")),"E_LINK","package needs definition/module partition"),
    *extract("v",F("partition",block=R("package"),parts=C({"defs":{},"imports":{}}),path=R("path")),"parts"),
    iff(has("package","modules"),[bind("modules",get("package","modules")),require(P("is_record",R("modules")),"E_SCHEMA","expected modules map"),
        bind("names",P("keys",R("modules"))),*iterate("names","i",[bind("name",P("get",R("names"),R("i"))),bind("mod",P("get",R("modules"),R("name"))),
         require(F("identity",x=R("name"),bound=C(1024)),"E_LINK","invalid module ID"),
         require(F("shape",x=R("mod"),required=C([]),optional=C(["defs","imports"])),"E_SCHEMA","invalid module partition"),
         require(OR(has("mod","defs"),has("mod","imports")),"E_LINK","empty module partition"),
         *extract("v",F("partition",block=R("mod"),parts=R("parts"),path=cat(R("path"),C("/modules/"),R("name"))),"parts")])]),
    bind("defs",get("parts","defs")),bind("exports",get("package","exports")),require(P("is_list",R("exports")),"E_SCHEMA","expected exports list"),
    bind("published",C({})),*iterate("exports","i",[bind("ex",P("get",R("exports"),R("i"))),
      require(F("identity",x=R("ex"),bound=C(1024)),"E_LINK","invalid export ID"),
      require(AND(P("has",R("defs"),R("ex")),NOT(P("has",R("published"),R("ex")))),"E_LINK","unknown or duplicate export"),
      bind("published",P("put",R("published"),R("ex"),C(True)))]),
    ret(ok(obj(coord=F("coord",package=get("package","id"),version=get("package","version")),defs=R("defs"),imports=get("parts","imports"),exports=R("published")))))
D["resolve"]=fn({"packages":A,"caller":T,"target":A,"allow_import":B,"path":T},A,
    iff(F("identity",x=R("target"),bound=C(1024)),[bind("ref",F("reference",coord=R("caller"),defid=R("target")))],[
       *extract("v",F("pinned",x=R("target"),path=R("path")),"ref")]),
    bind("coord",get("ref","coord")),bind("defid",get("ref","defid")),
    require(P("has",R("packages"),R("coord")),"E_LINK","missing exact package"),
    bind("package",P("get",R("packages"),R("coord"))),bind("defs",get("package","defs")),bind("imports",get("package","imports")),bind("exports",get("package","exports")),
    iff(NOT(eq(R("caller"),R("coord"))),[
        require(AND(P("has",R("exports"),R("defid")),P("has",R("defs"),R("defid"))),"E_LINK","cross-package target is not exported definition")
    ],[
        require(OR(P("has",R("defs"),R("defid")),AND(R("allow_import"),P("has",R("imports"),R("defid")))),"E_LINK","missing local stable target")
    ]),ret(ok(R("ref"))))
# Recursive walkers return both rewritten node and discovered references; no
# check/lower oracle is called. Constants and unknown positions are opaque.
def w(node,kind,path):return F("walk",node=node,kind=kind,packages=R("packages"),caller=R("caller"),path=path)
def merge_refs(refs):return bind("refs",F("add_refs",a=R("refs"),b=refs))
D["walk_rules"]=fn({"node":A,"rules":LA,"packages":A,"caller":T,"path":T},A,
    bind("refs",C([])),*iterate("rules","i",[bind("rule",P("get",R("rules"),R("i"))),bind("key",get("rule","key")),
        iff(P("has",R("node"),R("key")),[
            *extract("v",w(P("get",R("node"),R("key")),get("rule","kind"),cat(R("path"),C("/"),R("key"))),"child"),
            bind("node",P("put",R("node"),R("key"),get("child","node"))),merge_refs(get("child","refs"))])]),ret(ok(obj(node=R("node"),refs=R("refs")))))
D["walk_list"]=fn({"node":A,"child_kind":T,"packages":A,"caller":T,"path":T},A,
    iff(NOT(P("is_list",R("node"))),[ret(ok(obj(node=R("node"),refs=C([]))))]),bind("refs",C([])),
    *iterate("node","i",[*extract("v",w(P("get",R("node"),R("i")),R("child_kind"),cat(R("path"),C("/"),P("i64_text",R("i")))),"child"),
      bind("node",P("put",R("node"),R("i"),get("child","node"))),merge_refs(get("child","refs"))]),ret(ok(obj(node=R("node"),refs=R("refs")))))
D["walk_map"]=fn({"node":A,"child_kind":T,"packages":A,"caller":T,"path":T},A,
    iff(NOT(P("is_record",R("node"))),[ret(ok(obj(node=R("node"),refs=C([]))))]),bind("refs",C([])),bind("ks",P("keys",R("node"))),
    *iterate("ks","i",[bind("key",P("get",R("ks"),R("i"))),
       *extract("v",w(P("get",R("node"),R("key")),R("child_kind"),cat(R("path"),C("/"),R("key"))),"child"),
       bind("node",P("put",R("node"),R("key"),get("child","node"))),merge_refs(get("child","refs"))]),ret(ok(obj(node=R("node"),refs=R("refs")))))
def rules(lst,node=R("node")):return F("walk_rules",node=node,rules=C(lst),packages=R("packages"),caller=R("caller"),path=R("path"))
def target(allow):return [iff(has("node","target"),[*extract("v",F("resolve",packages=R("packages"),caller=R("caller"),target=get("node","target"),allow_import=allow,path=cat(R("path"),C("/target"))),"ref"),
    bind("node",P("put",R("node"),C("target"),get("ref","name"))),bind("refs",P("append",R("refs"),R("ref")))])]
def apply_rules(lst):return [*extract("v",rules(lst),"part"),bind("node",get("part","node")),merge_refs(get("part","refs"))]
def walk_cases():
    out=[]
    for kind,child in [("block","stmt"),("expr_list","expr"),("edges","edge")]:
        out.append(iff(eq(R("kind"),C(kind)),[ret(F("walk_list",node=R("node"),child_kind=C(child),packages=R("packages"),caller=R("caller"),path=R("path")))]))
    for kind,child in [("type_map","type"),("expr_map","expr")]:
        out.append(iff(eq(R("kind"),C(kind)),[ret(F("walk_map",node=R("node"),child_kind=C(child),packages=R("packages"),caller=R("caller"),path=R("path")))]))
    out.append(iff(NOT(P("is_record",R("node"))),[ret(ok(obj(node=R("node"),refs=C([]))))]))
    out.append(bind("refs",C([])))
    out.append(iff(eq(R("kind"),C("edge")),[ret(rules([rule("value","expr")]))]))
    out.append(iff(eq(R("kind"),C("definition")),[ret(rules([rule("params","type_map"),rule("returns","type"),rule("body","block")]))]))
    out.append(iff(eq(R("kind"),C("type")),[ret(rules([rule("list","type"),rule("cell","type"),rule("record","type_map"),rule("closure","closure_type")]))]))
    out.append(iff(eq(R("kind"),C("closure_type")),[*target(C(False)),*apply_rules([rule("params","type_map"),rule("returns","type")]),ret(ok(obj(node=R("node"),refs=R("refs"))))]))
    out.append(iff(NOT(has("node","op")),[ret(ok(obj(node=R("node"),refs=R("refs"))))]))
    out.append(bind("op",get("node","op")))
    expr=[]
    expr.append(iff(OR(eq(R("op"),C("const")),eq(R("op"),C("ref"))),[ret(ok(obj(node=R("node"),refs=R("refs"))))]))
    expr.append(iff(eq(R("op"),C("call")),[*target(C(True)),*apply_rules([rule("args","edges")])]))
    expr.append(iff(eq(R("op"),C("closure")),[*target(C(False)),*apply_rules([rule("captures","edges")])]))
    for op,rs in [("invoke",[rule("value","expr"),rule("args","edges")]),("record",[rule("fields","expr_map")]),("list",[rule("items","expr_list")]),("prim",[rule("args","expr_list")])]:
        expr.append(iff(eq(R("op"),C(op)),apply_rules(rs)))
    expr.append(ret(ok(obj(node=R("node"),refs=R("refs")))))
    out.append(iff(eq(R("kind"),C("expr")),expr))
    stmts=[]
    for op,rs in [("bind",[rule("value","expr")]),("end",[rule("value","expr")]),("emit",[rule("value","expr"),rule("target","expr")]),("activate",[rule("cond","expr"),rule("body","block"),rule("else","block")]),("atomic",[rule("body","block")]),("wait",[rule("timeout","expr")]),("join",[rule("group","expr")])]:
        stmts.append(iff(eq(R("op"),C(op)),apply_rules(rs)))
    stmts.append(iff(eq(R("op"),C("spawn")),[*target(C(False)),*apply_rules([rule("group","expr"),rule("args","edges")])]))
    stmts.append(ret(ok(obj(node=R("node"),refs=R("refs")))))
    out.append(iff(eq(R("kind"),C("stmt")),stmts))
    out.append(ret(ok(obj(node=R("node"),refs=R("refs")))))
    return out
D["walk"]=fn({"node":A,"kind":T,"packages":A,"caller":T,"path":T},A,*walk_cases())
D["link"]=fn({"source":A},A,bind("path",C("$")),
    require(F("shape",x=R("source"),required=C(["schema","entry","packages"]),optional=C([])),"E_SCHEMA","invalid bundle shape"),
    require(eq(get("source","schema"),C("bind-bundle-v1")),"E_SCHEMA","unsupported bundle schema"),
    bind("ps",get("source","packages")),require(P("is_list",R("ps")),"E_SCHEMA","packages list required"),
    bind("packages",C({})),*iterate("ps","i",[bind("path",cat(C("$/packages/"),P("i64_text",R("i")))),
       *extract("v",F("prepare_package",package=P("get",R("ps"),R("i")),path=R("path")),"norm"),
       bind("coord",get("norm","coord")),require(NOT(P("has",R("packages"),R("coord"))),"E_LINK","duplicate package coordinate"),
       bind("packages",P("put",R("packages"),R("coord"),R("norm")))]),
    bind("path",C("$/entry")),*extract("v",F("pinned",x=get("source","entry"),path=R("path")),"root"),
    bind("coord",get("root","coord")),require(P("has",R("packages"),R("coord")),"E_LINK","missing exact root package"),
    bind("pkg",P("get",R("packages"),R("coord"))),require(P("has",get("pkg","defs"),get("root","defid")),"E_LINK","root must be checked local definition"),
    bind("queue",P("append",C([]),R("root"))),bind("seen",C({})),bind("seen",P("put",R("seen"),get("root","name"),C(True))),
    bind("defs",C({})),bind("imports",C({})),
    *iterate("queue","q",[
       bind("ref",P("get",R("queue"),R("q"))),bind("coord",get("ref","coord")),bind("id",get("ref","defid")),bind("name",get("ref","name")),
       bind("path",cat(C("$/linked/"),R("name"))),bind("pkg",P("get",R("packages"),R("coord"))),bind("local_defs",get("pkg","defs")),
       iff(P("has",R("local_defs"),R("id")),[
         *extract("v",F("walk",node=P("get",R("local_defs"),R("id")),kind=C("definition"),packages=R("packages"),caller=R("coord"),path=R("path")),"walked"),
         bind("defs",P("put",R("defs"),R("name"),get("walked","node"))),bind("refs",get("walked","refs")),
         *iterate("refs","i",[bind("child",P("get",R("refs"),R("i"))),bind("child_name",get("child","name")),
             iff(NOT(P("has",R("seen"),R("child_name"))),[bind("seen",P("put",R("seen"),R("child_name"),C(True))),bind("queue",P("append",R("queue"),R("child")))])])
       ],[
         bind("local_imports",get("pkg","imports")),require(P("has",R("local_imports"),R("id")),"E_LINK","missing reached import"),
         bind("imports",P("put",R("imports"),R("name"),P("get",R("local_imports"),R("id"))))
       ])]),
    bind("linked",obj(schema=C(1),entry=get("root","name"),defs=R("defs"))),
    iff(P("gt",P("len",R("imports")),C(0)),[bind("linked",P("put",R("linked"),C("imports"),R("imports")))]),ret(R("linked")))
Path(__file__).with_name("linker.json").write_text(json.dumps({"schema":1,"entry":"link","defs":D},sort_keys=True,indent=2)+"\n")
