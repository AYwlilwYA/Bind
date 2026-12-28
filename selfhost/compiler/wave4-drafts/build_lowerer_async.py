"""Mechanical AST authorship of the Bind lowering program.

This file writes the compiler source graph only. No target graph is read,
parsed, type-checked, compiled, evaluated or transformed by Python here.
The generated Bind definitions implement the algorithm when executed.
"""
import json
from pathlib import Path

D={}
def C(v):return {"op":"const","value":v}
def R(k):return {"op":"ref","id":k}
def P(name,*xs):return {"op":"prim","name":name,"args":list(xs)}
def L(*xs):return {"op":"list","items":list(xs)}
def Rec(**xs):return {"op":"record","fields":xs}
def B(k,v):return {"op":"bind","target":k,"value":v}
def End(v):return {"op":"end","value":v}
def If(c,yes,no=()):return {"op":"activate","mode":"once","cond":c,"body":list(yes),"else":list(no)}
def While(c,b):return {"op":"activate","mode":"keep","cond":c,"body":list(b)}
def Call(target,/,**xs):return {"op":"call","target":target,"args":[{"port":k,"value":v} for k,v in xs.items()]}
def F(name,params,body):
    D[name]={"params":{x:"any" for x in params.split()},"returns":"any","body":list(body)}
def g(x,k):return P("get",x,C(k) if isinstance(k,str) else k)
def has(x,k):return P("has",x,C(k) if isinstance(k,str) else k)
def put(x,k,v):return P("put",x,C(k) if isinstance(k,str) else k,v)
def eq(x,y):return P("eq",x,y)
def ne(x,y):return P("ne",x,y)
def lt(x,y):return P("lt",x,y)
def add(x,y):return P("add",x,y)
def sub(x,y):return P("sub",x,y)
def n(x):return P("len",x)
def cat(a,b):return P("concat",a,b)
def path(p,s):return cat(p,C(s))
def child(p,i):return cat(path(p,"/"),P("i64_text",i))
def land(a,b):return P("and",a,b)
def lor(a,b):return P("or",a,b)
def neg(a):return P("not",a)
def rec(a):return P("is_record",a)
def arr(a):return P("is_list",a)
def txt(a):return P("is_text",a)
def asrt(cond,code,where,msg):return If(neg(cond),[End(Call("lower.error",code=C(code),path=where,message=C(msg)))])
def failstate(code,where,msg):return End(Call("lower.fail",state=R("s"),code=C(code),path=where,message=C(msg)))
def require(cond,code,where,msg):return If(neg(cond),[failstate(code,where,msg)])
def err(s=R("s")):return ne(g(s,"error"),C(None))
def stop():return If(err(),[End(R("s"))])
def pc(s=R("s")):return n(g(s,"code"))
def statecall(fn,**kw):return B("s",Call(fn,state=R("s"),**kw))
def emit(op,p,a=C(0),b=C(0)):
    return statecall("lower.emit",op=C(op),path=p,a=a,b=b)
def literal(op,p,val,a=C(0)):
    return statecall("lower.emit_literal",op=C(op),path=p,a=a,literal=val)
def prim(p,num,arity,canonical):return statecall("lower.emit_prim",path=p,number=num,arity=arity,name=canonical)
def expr(x,p):return [statecall("lower.expr",node=x,path=p,defs=R("defs"),indices=R("indices")),stop()]
def block(x,p):return [statecall("lower.block",nodes=x,path=p,defs=R("defs"),indices=R("indices")),stop()]
def patch(at,to):return statecall("lower.patch",at=at,target=to)

# Stable IR ABI numbers, declared as literal data in the authored Bind program.
# Numeric identities are the fixed stage-0 IR ABI, including the pure
# container/text helpers added for self-hosting. Their order must agree with
# the enum, and the differential test checks actual produced IR.
NAMES=["add","sub","mul","div","mod","eq","ne","lt","le","gt","ge","and","or","not","select",
       "len","get","append","remove","concat","is_list","is_record",
       "alloc","read","write","context_id","group_new","group_close","group_cancel","now","cell_read","cell_write",
       "keys","has","put","drop_key","is_i64","is_bool","is_text","is_unit","is_ref","slice",
       "i64_text","text_i64","text_bytes","bytes_text","json_text","text_json","join_text"]
# Verify by source ABI contract: use pure initial operators through is_record,
# then explicitly named generic helpers. Python creates constant descriptors
# for compiler source, not a lowered target.
ARITIES={k:2 for k in ["add","sub","mul","div","mod","eq","ne","lt","le","gt","ge","and","or","get","append","remove","concat","has","drop_key","join_text"]}
ARITIES.update({k:1 for k in ["not","len","is_list","is_record","keys","is_i64","is_bool","is_text","is_unit","is_ref","i64_text","text_i64","text_bytes","bytes_text","json_text","text_json"]})
ARITIES.update({"select":3,"put":3,"slice":3,"alloc":1,"read":1,"write":2,"context_id":0,"group_new":2,"group_close":1,"group_cancel":2,"now":0,"cell_read":1,"cell_write":2})
PRIMS={name:{"index":i,"arity":ARITIES[name],"name":name} for i,name in enumerate(NAMES) if name in ARITIES}
PRIMS["int_add"]=PRIMS["add"];PRIMS["less"]=PRIMS["lt"]
# Compiler implementation primitives are all ordinary Bind operations.

F("lower.error","code path message",[End(Rec(ok=C(False),code=R("code"),path=R("path"),error=R("message")))])
F("lower.fail","state code path message",[End(put(R("state"),"error",Call("lower.error",code=R("code"),path=R("path"),message=R("message"))))])
F("lower.fields","object required optional",[
    If(neg(rec(R("object"))),[End(C(False))]),
    B("i",C(0)),While(lt(R("i"),n(R("required"))),[
        If(neg(has(R("object"),g(R("required"),R("i")))),[End(C(False))]),B("i",add(R("i"),C(1)))]),
    B("ks",P("keys",R("object"))),B("i",C(0)),
    While(lt(R("i"),n(R("ks"))),[
        B("key",g(R("ks"),R("i"))),
        If(neg(lor(Call("lower.member",items=R("required"),value=R("key")),
                   Call("lower.member",items=R("optional"),value=R("key")))),[End(C(False))]),
        B("i",add(R("i"),C(1)))]),End(C(True))])
F("lower.member","items value",[
    B("i",C(0)),While(lt(R("i"),n(R("items"))),[
        If(eq(g(R("items"),R("i")),R("value")),[End(C(True))]),B("i",add(R("i"),C(1)))]),End(C(False))])
F("lower.index","items value",[
    B("i",C(0)),While(lt(R("i"),n(R("items"))),[
        If(eq(g(R("items"),R("i")),R("value")),[End(R("i"))]),B("i",add(R("i"),C(1)))]),End(C(-1))])
F("lower.short_path","text",[
    B("bytes",P("text_bytes",R("text"))),
    If(P("le",n(R("bytes")),C(1024)),[End(R("text"))]),
    B("cut",C(1008)),While(land(P("ge",g(R("bytes"),R("cut")),C(128)),lt(g(R("bytes"),R("cut")),C(192))),[B("cut",sub(R("cut"),C(1)))]),
    End(cat(P("bytes_text",P("slice",R("bytes"),C(0),R("cut"))),C("...[truncated]")))])
F("lower.segment","text",[
    B("out",C("")),B("i",C(0)),While(lt(R("i"),n(R("text"))),[
        B("part",P("slice",R("text"),R("i"),add(R("i"),C(1)))),
        If(eq(R("part"),C("~")),[B("part",C("~0"))],[If(eq(R("part"),C("/")),[B("part",C("~1"))])]),
        B("out",cat(R("out"),R("part"))),B("i",add(R("i"),C(1)))]),End(Call("lower.short_path",text=R("out")))])
F("lower.emit","state op path a b",[
    B("row",Rec(pc=pc(R("state")),op=R("op"),path=Call("lower.short_path",text=R("path")),a=R("a"),b=R("b"))),
    End(put(R("state"),"code",P("append",g(R("state"),"code"),R("row"))))])
F("lower.emit_literal","state op path a literal",[
    B("row",Rec(pc=pc(R("state")),op=R("op"),path=Call("lower.short_path",text=R("path")),a=R("a"),b=C(0),literal=R("literal"))),
    End(put(R("state"),"code",P("append",g(R("state"),"code"),R("row"))))])
F("lower.emit_prim","state path number arity name",[
    B("row",Rec(pc=pc(R("state")),op=C("prim"),path=Call("lower.short_path",text=R("path")),a=R("number"),b=R("arity"),primitive=R("name"))),
    End(put(R("state"),"code",P("append",g(R("state"),"code"),R("row"))))])
F("lower.emit_call","state path target edges",[
    B("row",Rec(pc=pc(R("state")),op=C("call"),path=Call("lower.short_path",text=R("path")),a=R("target"),b=n(R("edges")),edges=R("edges"))),
    End(put(R("state"),"code",P("append",g(R("state"),"code"),R("row"))))])
F("lower.emit_closure","state path target edges refs",[
    B("row",Rec(pc=pc(R("state")),op=C("closure"),path=Call("lower.short_path",text=R("path")),a=R("target"),b=n(R("edges")),edges=R("edges"))),
    If(ne(n(R("refs")),C(0)),[B("row",put(R("row"),"refs",R("refs")))]),
    End(put(R("state"),"code",P("append",g(R("state"),"code"),R("row"))))])
F("lower.emit_edges","state op path a b edges",[
    B("row",Rec(pc=pc(R("state")),op=R("op"),path=Call("lower.short_path",text=R("path")),a=R("a"),b=R("b"),edges=R("edges"))),
    End(put(R("state"),"code",P("append",g(R("state"),"code"),R("row"))))])
F("lower.emit_event","state op path a b event",[
    B("row",Rec(pc=pc(R("state")),op=R("op"),path=Call("lower.short_path",text=R("path")),a=R("a"),b=R("b"),text=R("event"))),
    End(put(R("state"),"code",P("append",g(R("state"),"code"),R("row"))))])
F("lower.patch","state at target",[End(put(R("state"),"code",put(g(R("state"),"code"),R("at"),put(g(g(R("state"),"code"),R("at")),"a",R("target")))))])
F("lower.slot","state name",[
    If(has(g(R("state"),"slots"),R("name")),[End(R("state"))]),
    B("i",n(g(R("state"),"locals"))),
    End(put(put(R("state"),"locals",P("append",g(R("state"),"locals"),R("name"))),"slots",put(g(R("state"),"slots"),R("name"),R("i"))))])
def fields(obj,req,opt=()):
    return Call("lower.fields",object=obj,required=C(list(req)),optional=C(list(opt)))
def idok(x):return land(txt(x),ne(x,C("")))
# The compiler deliberately returns explicit errors rather than dereferencing
# malformed nodes. Independent full checker remains the source of type facts.
EXPR=[
    B("s",R("state")), stop(),
    require(land(rec(R("node")),has(R("node"),"op")),"E_SCHEMA",R("path"),"expected expression"),
    B("op",g(R("node"),"op")),
    If(eq(R("op"),C("const")),[
        require(fields(R("node"),["op","value"]),"E_SCHEMA",R("path"),"bad const expression"),
        literal("const",R("path"),g(R("node"),"value")),End(R("s"))]),
    If(eq(R("op"),C("ref")),[
        require(fields(R("node"),["op","id"]),"E_SCHEMA",R("path"),"bad ref expression"),
        B("id",g(R("node"),"id")),require(idok(R("id")),"E_REF",R("path"),"invalid local id"),
        require(has(g(R("s"),"slots"),R("id")),"E_REF",R("path"),"unbound local"),
        emit("load",R("path"),g(g(R("s"),"slots"),R("id"))),End(R("s"))]),
    If(eq(R("op"),C("list")),[
        require(fields(R("node"),["op","items"]),"E_SCHEMA",R("path"),"bad list expression"),
        B("items",g(R("node"),"items")),require(arr(R("items")),"E_SCHEMA",R("path"),"items must be list"),
        B("i",C(0)),While(lt(R("i"),n(R("items"))),[
            *expr(g(R("items"),R("i")),child(path(R("path"),"/items"),R("i"))),B("i",add(R("i"),C(1)))]),
        emit("list",R("path"),n(R("items"))),End(R("s"))]),
    If(eq(R("op"),C("record")),[
        require(fields(R("node"),["op","fields"]),"E_SCHEMA",R("path"),"bad record expression"),
        B("fields",g(R("node"),"fields")),require(rec(R("fields")),"E_SCHEMA",R("path"),"fields must be record"),
        B("keys",P("keys",R("fields"))),B("i",C(0)),While(lt(R("i"),n(R("keys"))),[
            B("k",g(R("keys"),R("i"))),require(ne(R("k"),C("")),"E_SCHEMA",R("path"),"empty record field"),
            *expr(g(R("fields"),R("k")),Call("lower.short_path",text=cat(path(R("path"),"/fields/"),Call("lower.segment",text=R("k"))))),
            B("i",add(R("i"),C(1)))]),
        literal("record",R("path"),R("keys"),n(R("keys"))),End(R("s"))]),
    If(eq(R("op"),C("prim")),[
        require(fields(R("node"),["op","name","args"]),"E_SCHEMA",R("path"),"bad primitive expression"),
        B("name",g(R("node"),"name")),require(idok(R("name")),"E_SCHEMA",R("path"),"invalid primitive id"),
        B("catalog",C(PRIMS)),
        If(neg(has(R("catalog"),R("name"))),[
            If(Call("lower.member",items=C([x for x in NAMES if x not in ARITIES]),value=R("name")),
               [failstate("E_UNSUPPORTED",R("path"),"primitive outside pure first-wave subset")],
               [failstate("E_REF",R("path"),"unknown primitive")])]),
        B("sig",g(R("catalog"),R("name"))),B("args",g(R("node"),"args")),
        require(arr(R("args")),"E_SCHEMA",R("path"),"primitive args must be list"),
        require(eq(n(R("args")),g(R("sig"),"arity")),"E_PORT",R("path"),"primitive arity mismatch"),
        If(lor(eq(R("name"),C("and")),eq(R("name"),C("or"))),[
            *expr(g(R("args"),C(0)),path(R("path"),"/args/0")),
            If(eq(R("name"),C("or")),[prim(R("path"),C(PRIMS["not"]["index"]),C(1),C("not"))]),
            B("skip",pc()),emit("jump_false",R("path")),
            *expr(g(R("args"),C(1)),path(R("path"),"/args/1")),
            prim(R("path"),C(PRIMS["not"]["index"]),C(1),C("not")),
            prim(R("path"),C(PRIMS["not"]["index"]),C(1),C("not")),
            B("done",pc()),emit("jump",R("path")),
            patch(R("skip"),pc()),
            literal("const",R("path"),eq(R("name"),C("or"))),
            patch(R("done"),pc()),End(R("s"))]),
        B("i",C(0)),While(lt(R("i"),n(R("args"))),[
            *expr(g(R("args"),R("i")),child(path(R("path"),"/args"),R("i"))),B("i",add(R("i"),C(1)))]),
        prim(R("path"),g(R("sig"),"index"),n(R("args")),g(R("sig"),"name")),End(R("s"))]),
    If(lor(eq(R("op"),C("call")),eq(R("op"),C("closure"))),[
        B("cap",eq(R("op"),C("closure"))),B("edgekey",C("args")),If(R("cap"),[B("edgekey",C("captures"))]),
        require(Call("lower.fields",object=R("node"),required=L(C("op"),C("target"),R("edgekey")),optional=C([])),"E_SCHEMA",R("path"),"bad stable edge expression"),
        B("target",g(R("node"),"target")),require(idok(R("target")),"E_REF",R("path"),"invalid call target"),
        B("foreign",has(g(R("s"),"import_indices"),R("target"))),
        require(lor(has(R("indices"),R("target")),R("foreign")),"E_REF",R("path"),"unknown call target"),
        If(R("foreign"),[require(neg(R("cap")),"E_UNSUPPORTED",R("path"),"foreign import direct calls only")]),
        B("params",P("keys",g(g(R("defs"),R("target")),"params"))),B("args",g(R("node"),R("edgekey"))),
        B("edgepath",cat(path(R("path"),"/"),R("edgekey"))),
        require(arr(R("args")),"E_SCHEMA",R("edgepath"),"stable edges must be list"),
        If(neg(R("cap")),[require(eq(n(R("args")),n(R("params"))),"E_PORT",R("edgepath"),"incorrect input port count")]),
        B("edges",C([])),B("refs",C([])),B("seen",C({})),B("i",C(0)),
        While(lt(R("i"),n(R("args"))),[
            B("edge",g(R("args"),R("i"))),B("q",child(R("edgepath"),R("i"))),
            require(fields(R("edge"),["port","value"]),"E_SCHEMA",R("q"),"bad port edge"),
            B("port",g(R("edge"),"port")),require(idok(R("port")),"E_PORT",R("q"),"invalid input port"),
            B("j",Call("lower.index",items=R("params"),value=R("port"))),
            require(P("ge",R("j"),C(0)),"E_PORT",R("q"),"unknown input port"),
            require(neg(has(R("seen"),R("port"))),"E_PORT",R("q"),"duplicate input port"),
            B("seen",put(R("seen"),R("port"),C(True))),B("edges",P("append",R("edges"),R("j"))),
            B("value",g(R("edge"),"value")),
            *expr(R("value"),path(R("q"),"/value")),
            If(R("cap"),[
                B("capture_slot",C(-1)),If(eq(g(R("value"),"op"),C("ref")),[
                    B("capture_slot",g(g(R("s"),"slots"),g(R("value"),"id")))]),
                B("refs",P("append",R("refs"),R("capture_slot")))]),
            B("i",add(R("i"),C(1)))]),
        If(R("cap"),[statecall("lower.emit_closure",path=R("path"),target=g(R("indices"),R("target")),edges=R("edges"),refs=R("refs"))],
           [If(R("foreign"),[statecall("lower.emit_edges",op=C("foreign_call"),path=R("path"),a=g(g(R("s"),"import_indices"),R("target")),b=n(R("edges")),edges=R("edges"))],
               [statecall("lower.emit_call",path=R("path"),target=g(R("indices"),R("target")),edges=R("edges"))])]),End(R("s"))]),
    If(eq(R("op"),C("invoke")),[
        require(fields(R("node"),["op","value","args"]),"E_SCHEMA",R("path"),"bad invoke expression"),
        *expr(g(R("node"),"value"),path(R("path"),"/value")),
        B("args",g(R("node"),"args")),require(arr(R("args")),"E_SCHEMA",path(R("path"),"/args"),"invoke args must be list"),
        B("names",C([])),B("seen",C({})),B("i",C(0)),While(lt(R("i"),n(R("args"))),[
            B("edge",g(R("args"),R("i"))),B("q",child(path(R("path"),"/args"),R("i"))),
            require(fields(R("edge"),["port","value"]),"E_SCHEMA",R("q"),"bad invoke edge"),
            B("port",g(R("edge"),"port")),require(idok(R("port")),"E_PORT",R("q"),"invalid invoke port"),
            require(neg(has(R("seen"),R("port"))),"E_PORT",R("q"),"duplicate invoke port"),
            B("seen",put(R("seen"),R("port"),C(True))),B("names",P("append",R("names"),R("port"))),
            *expr(g(R("edge"),"value"),path(R("q"),"/value")),B("i",add(R("i"),C(1)))]),
        literal("invoke",R("path"),R("names"),n(R("names"))),End(R("s"))]),
    failstate("E_OP",R("path"),"unknown expression operation")]
F("lower.expr","state node path defs indices",EXPR)
F("lower.block","state nodes path defs indices",[
    B("s",R("state")),stop(),require(arr(R("nodes")),"E_SCHEMA",R("path"),"expected activation list"),
    B("i",C(0)),While(lt(R("i"),n(R("nodes"))),[
        statecall("lower.stmt",node=g(R("nodes"),R("i")),path=child(R("path"),R("i")),defs=R("defs"),indices=R("indices")),
        stop(),B("i",add(R("i"),C(1)))]),End(R("s"))])
F("lower.stmt","state node path defs indices",[
    B("s",R("state")),stop(),require(land(rec(R("node")),has(R("node"),"op")),"E_SCHEMA",R("path"),"expected activation"),
    B("op",g(R("node"),"op")),
    If(eq(R("op"),C("bind")),[
        require(fields(R("node"),["op","target","value"]),"E_SCHEMA",R("path"),"bad bind activation"),
        B("id",g(R("node"),"target")),require(idok(R("id")),"E_SCHEMA",R("path"),"invalid bind id"),
        statecall("lower.slot",name=R("id")),B("slot",g(g(R("s"),"slots"),R("id"))),
        If(eq(g(R("node"),"value"),C(None)),[emit("unbind",R("path"),R("slot"))],[
            *expr(g(R("node"),"value"),path(R("path"),"/value")),emit("bind",R("path"),R("slot"))]),End(R("s"))]),
    If(eq(R("op"),C("activate")),[
        require(fields(R("node"),["op","mode","cond","body"],["else"]),"E_SCHEMA",R("path"),"bad activate"),
        B("mode",g(R("node"),"mode")),
        require(lor(eq(R("mode"),C("once")),eq(R("mode"),C("keep"))),"E_SCHEMA",R("path"),"unknown activation mode"),
        B("otherwise",C([])),If(has(R("node"),"else"),[B("otherwise",g(R("node"),"else"))]),
        B("start",pc()),*expr(g(R("node"),"cond"),path(R("path"),"/cond")),
        B("skip",pc()),emit("jump_false",R("path")),
        *block(g(R("node"),"body"),path(R("path"),"/body")),
        If(eq(R("mode"),C("once")),[
            B("end",pc()),emit("jump",R("path")),patch(R("skip"),pc()),
            *block(R("otherwise"),path(R("path"),"/else")),patch(R("end"),pc())],[
            emit("jump",R("path"),R("start")),patch(R("skip"),pc()),
            *block(R("otherwise"),path(R("path"),"/else"))]),End(R("s"))]),
    If(eq(R("op"),C("end")),[
        require(fields(R("node"),["op","value"],["reason","target"]),"E_SCHEMA",R("path"),"bad end activation"),
        If(has(R("node"),"target"),[require(eq(g(R("node"),"target"),C("current")),"E_END",R("path"),"end targets current instance")]),
        B("reason",C("value")),If(has(R("node"),"reason"),[B("reason",g(R("node"),"reason"))]),
        require(idok(R("reason")),"E_END",R("path"),"invalid exit reason"),
        B("exit_index",Call("lower.index",items=g(R("s"),"exits"),value=R("reason"))),
        require(P("ge",R("exit_index"),C(0)),"E_END",R("path"),"undeclared exit reason"),
        *expr(g(R("node"),"value"),path(R("path"),"/value")),emit("end",R("path"),R("exit_index")),End(R("s"))]),
    If(eq(R("op"),C("emit")),[
        require(fields(R("node"),["op","event","value"],["target"]),"E_SCHEMA",R("path"),"bad emit"),
        B("event",g(R("node"),"event")),require(idok(R("event")),"E_SCHEMA",R("path"),"invalid event id"),
        *expr(g(R("node"),"value"),path(R("path"),"/value")),
        B("has_target",C(0)),If(has(R("node"),"target"),[
            B("has_target",C(1)),*expr(g(R("node"),"target"),path(R("path"),"/target"))]),
        statecall("lower.emit_event",op=C("emit"),path=R("path"),a=R("has_target"),b=C(0),event=R("event")),End(R("s"))]),
    If(eq(R("op"),C("wait")),[
        require(fields(R("node"),["op","event","target"],["timeout"]),"E_SCHEMA",R("path"),"bad wait"),
        B("event",g(R("node"),"event")),B("id",g(R("node"),"target")),
        require(land(idok(R("event")),idok(R("id"))),"E_SCHEMA",R("path"),"invalid wait event/target"),
        B("has_timeout",C(0)),If(has(R("node"),"timeout"),[
            B("has_timeout",C(1)),*expr(g(R("node"),"timeout"),path(R("path"),"/timeout"))]),
        statecall("lower.slot",name=R("id")),
        statecall("lower.emit_event",op=C("wait"),path=R("path"),a=g(g(R("s"),"slots"),R("id")),b=R("has_timeout"),event=R("event")),End(R("s"))]),
    If(eq(R("op"),C("spawn")),[
        require(fields(R("node"),["op","group","target","args"],["bind"]),"E_SCHEMA",R("path"),"bad spawn"),
        *expr(g(R("node"),"group"),path(R("path"),"/group")),
        B("target",g(R("node"),"target")),require(idok(R("target")),"E_REF",R("path"),"invalid spawn target"),
        require(has(R("indices"),R("target")),"E_REF",R("path"),"unknown local spawn target"),
        B("params",P("keys",g(g(R("defs"),R("target")),"params"))),B("args",g(R("node"),"args")),
        B("edgepath",path(R("path"),"/args")),require(arr(R("args")),"E_SCHEMA",R("edgepath"),"spawn args must be list"),
        require(eq(n(R("args")),n(R("params"))),"E_PORT",R("edgepath"),"incorrect spawn port count"),
        B("edges",C([])),B("seen",C({})),B("i",C(0)),While(lt(R("i"),n(R("args"))),[
            B("edge",g(R("args"),R("i"))),B("q",child(R("edgepath"),R("i"))),
            require(fields(R("edge"),["port","value"]),"E_SCHEMA",R("q"),"bad spawn edge"),
            B("port",g(R("edge"),"port")),require(idok(R("port")),"E_PORT",R("q"),"invalid spawn port"),
            B("j",Call("lower.index",items=R("params"),value=R("port"))),require(P("ge",R("j"),C(0)),"E_PORT",R("q"),"unknown spawn port"),
            require(neg(has(R("seen"),R("port"))),"E_PORT",R("q"),"duplicate spawn port"),
            B("seen",put(R("seen"),R("port"),C(True))),B("edges",P("append",R("edges"),R("j"))),
            *expr(g(R("edge"),"value"),path(R("q"),"/value")),B("i",add(R("i"),C(1)))]),
        B("dst",C(-1)),If(has(R("node"),"bind"),[
            B("id",g(R("node"),"bind")),require(idok(R("id")),"E_SCHEMA",R("path"),"invalid spawn binding"),
            statecall("lower.slot",name=R("id")),B("dst",g(g(R("s"),"slots"),R("id")))]),
        statecall("lower.emit_edges",op=C("spawn"),path=R("path"),a=g(R("indices"),R("target")),b=R("dst"),edges=R("edges")),End(R("s"))]),
    If(eq(R("op"),C("join")),[
        require(fields(R("node"),["op","group","target"]),"E_SCHEMA",R("path"),"bad join"),
        *expr(g(R("node"),"group"),path(R("path"),"/group")),B("id",g(R("node"),"target")),
        require(idok(R("id")),"E_SCHEMA",R("path"),"invalid join binding"),
        statecall("lower.slot",name=R("id")),emit("join",R("path"),g(g(R("s"),"slots"),R("id"))),End(R("s"))]),
    If(eq(R("op"),C("atomic")),[
        require(fields(R("node"),["op","body"]),"E_SCHEMA",R("path"),"bad atomic"),
        B("begin",pc()),emit("atomic_begin",R("path")),
        *block(g(R("node"),"body"),path(R("path"),"/body")),
        B("end",pc()),emit("atomic_end",R("path"),R("begin")),patch(R("begin"),R("end")),End(R("s"))]),
    failstate("E_OP",R("path"),"unknown activation")])
F("lower.type","type vars",[
    If(txt(R("type")),[End(lor(Call("lower.member",items=C(["i64","bool","text","unit","any","context","group","task"]),value=R("type")),Call("lower.member",items=R("vars"),value=R("type"))))]),
    If(neg(rec(R("type"))),[End(C(False))]),
    If(ne(n(R("type")),C(1)),[End(C(False))]),
    If(has(R("type"),"list"),[End(Call("lower.type",type=g(R("type"),"list"),vars=R("vars")))]),
    If(has(R("type"),"cell"),[End(Call("lower.type",type=g(R("type"),"cell"),vars=R("vars")))]),
    If(has(R("type"),"closure"),[End(rec(g(R("type"),"closure")))]),
    If(has(R("type"),"resource"),[End(idok(g(R("type"),"resource")))]),
    If(has(R("type"),"record"),[
        B("fields",g(R("type"),"record")),If(neg(rec(R("fields"))),[End(C(False))]),
        B("keys",P("keys",R("fields"))),B("i",C(0)),While(lt(R("i"),n(R("keys"))),[
            B("k",g(R("keys"),R("i"))),If(lor(eq(R("k"),C("")),neg(Call("lower.type",type=g(R("fields"),R("k")),vars=R("vars")))),[End(C(False))]),
            B("i",add(R("i"),C(1)))]),End(C(True))]),End(C(False))])
F("lower.valid_names","names",[
    If(neg(arr(R("names"))),[End(C(False))]),
    B("seen",C({})),B("i",C(0)),While(lt(R("i"),n(R("names"))),[
        B("id",g(R("names"),R("i"))),
        If(neg(idok(R("id"))),[End(C(False))]),
        If(has(R("seen"),R("id")),[End(C(False))]),
        B("seen",put(R("seen"),R("id"),C(True))),B("i",add(R("i"),C(1)))]),
    End(C(True))])
F("lower.with_effects","source effects",[
    asrt(fields(R("source"),["schema","entry","defs"],["imports"]),"E_SCHEMA",C("$"),"bad graph schema"),
    asrt(eq(g(R("source"),"schema"),C(1)),"E_SCHEMA",C("$"),"unknown schema"),
    B("imports_input",C({})),If(has(R("source"),"imports"),[B("imports_input",g(R("source"),"imports"))]),
    asrt(rec(R("imports_input")),"E_SCHEMA",C("$/imports"),"imports must be record"),
    B("defs",g(R("source"),"defs")),asrt(rec(R("defs")),"E_SCHEMA",C("$/defs"),"defs must be record"),
    B("names",P("keys",R("defs"))),asrt(P("gt",n(R("names")),C(0)),"E_SCHEMA",C("$/defs"),"empty definitions"),
    B("entry",g(R("source"),"entry")),asrt(idok(R("entry")),"E_REF",C("$/entry"),"invalid entry"),
    asrt(has(R("defs"),R("entry")),"E_REF",C("$/entry"),"unknown entry"),
    B("indices",C({})),B("i",C(0)),
    # First pass verifies signatures for *all* defs before call lowering.
    While(lt(R("i"),n(R("names"))),[
        B("id",g(R("names"),R("i"))),B("p",Call("lower.short_path",text=cat(C("$/defs/"),Call("lower.segment",text=R("id"))))),
        asrt(idok(R("id")),"E_SCHEMA",R("p"),"empty definition id"),
        B("def",g(R("defs"),R("id"))),
        asrt(fields(R("def"),["params","returns","body"],["exits","type_params"]),"E_SCHEMA",R("p"),"bad function fields"),
        B("vars",C([])),If(has(R("def"),"type_params"),[B("vars",g(R("def"),"type_params"))]),
        asrt(Call("lower.valid_names",names=R("vars")),"E_TYPE",R("p"),"invalid or repeated type parameter"),
        B("j",C(0)),While(lt(R("j"),n(R("vars"))),[
            asrt(neg(Call("lower.member",items=C(["any","i64","bool","text","unit","group","task","context"]),value=g(R("vars"),R("j")))),"E_TYPE",R("p"),"type parameter shadows base type"),B("j",add(R("j"),C(1)))]),
        B("exits",C(["value"])),If(has(R("def"),"exits"),[B("exits",g(R("def"),"exits"))]),
        asrt(Call("lower.valid_names",names=R("exits")),"E_SCHEMA",R("p"),"invalid or duplicate exits"),
        asrt(P("gt",n(R("exits")),C(0)),"E_SCHEMA",R("p"),"empty exits"),
        B("params",g(R("def"),"params")),asrt(rec(R("params")),"E_SCHEMA",path(R("p"),"/params"),"params must be record"),
        B("ports",P("keys",R("params"))),B("j",C(0)),
        While(lt(R("j"),n(R("ports"))),[
            B("k",g(R("ports"),R("j"))),asrt(land(idok(R("k")),Call("lower.type",type=g(R("params"),R("k")),vars=R("vars"))),"E_TYPE",R("p"),"unsupported or invalid port type"),
            B("j",add(R("j"),C(1)))]),
        asrt(Call("lower.type",type=g(R("def"),"returns"),vars=R("vars")),"E_TYPE",R("p"),"unsupported return type"),
        asrt(arr(g(R("def"),"body")),"E_SCHEMA",path(R("p"),"/body"),"body must be list"),
        B("indices",put(R("indices"),R("id"),R("i"))),B("i",add(R("i"),C(1)))]),
    B("import_indices",C({})),B("imports",C([])),B("import_names",P("keys",R("imports_input"))),B("i",C(0)),
    While(lt(R("i"),n(R("import_names"))),[
        B("id",g(R("import_names"),R("i"))),B("decl",g(R("imports_input"),R("id"))),
        B("p",cat(C("$/imports/"),Call("lower.segment",text=R("id")))),
        asrt(neg(has(R("defs"),R("id"))),"E_REF",R("p"),"colliding import id"),
        asrt(fields(R("decl"),["package","version","operation","abi","params","returns"]),"E_SCHEMA",R("p"),"bad imported signature"),
        B("params",g(R("decl"),"params")),asrt(rec(R("params")),"E_SCHEMA",R("p"),"import params must be record"),
        B("keys",P("keys",R("params"))),B("j",C(0)),B("ports",C([])),
        While(lt(R("j"),n(R("keys"))),[
            B("k",g(R("keys"),R("j"))),B("ports",P("append",R("ports"),Rec(id=R("k"),slot=R("j"),type=g(R("params"),R("k"))))),B("j",add(R("j"),C(1)))]),
        B("imports",P("append",R("imports"),Rec(id=R("id"),index=R("i"),package=g(R("decl"),"package"),version=g(R("decl"),"version"),operation=g(R("decl"),"operation"),abi=g(R("decl"),"abi"),ports=R("ports"),returns=g(R("decl"),"returns"),effect=C("external")))),
        B("import_indices",put(R("import_indices"),R("id"),R("i"))),
        B("defs",put(R("defs"),R("id"),R("decl"))),B("i",add(R("i"),C(1)))]),
    B("functions",C([])),B("i",C(0)),
    While(lt(R("i"),n(R("names"))),[
        B("id",g(R("names"),R("i"))),B("def",g(R("defs"),R("id"))),B("params",g(R("def"),"params")),
        B("names2",P("keys",R("params"))),B("ports",C([])),B("slots",C({})),B("j",C(0)),
        While(lt(R("j"),n(R("names2"))),[
            B("k",g(R("names2"),R("j"))),
            B("ports",P("append",R("ports"),Rec(id=R("k"),slot=R("j"),type=g(R("params"),R("k"))))),
            B("slots",put(R("slots"),R("k"),R("j"))),B("j",add(R("j"),C(1)))]),
        B("vars",C([])),If(has(R("def"),"type_params"),[B("vars",g(R("def"),"type_params"))]),
        B("exits",C(["value"])),If(has(R("def"),"exits"),[B("exits",g(R("def"),"exits"))]),
        B("s",Rec(code=C([]),locals=R("names2"),slots=R("slots"),exits=R("exits"),import_indices=R("import_indices"),error=C(None))),
        B("p",Call("lower.short_path",text=cat(cat(C("$/defs/"),Call("lower.segment",text=R("id"))),C("/body")))),
        statecall("lower.block",nodes=g(R("def"),"body"),path=R("p"),defs=R("defs"),indices=R("indices")),
        If(err(),[End(g(R("s"),"error"))]),
        B("functions",P("append",R("functions"),Rec(id=R("id"),index=R("i"),ports=R("ports"),
            locals=g(R("s"),"locals"),returns=g(R("def"),"returns"),exits=R("exits"),type_params=R("vars"),
            effect_mask=g(g(R("effects"),R("id")),"effect_mask"),
            requires_atomic=g(g(R("effects"),R("id")),"requires_atomic"),
            may_pause=P("ge",P("mod",g(g(R("effects"),R("id")),"effect_mask"),C(256)),C(2)),code=g(R("s"),"code")))),
        B("i",add(R("i"),C(1)))]),
    End(Rec(schema=C(1),entry=g(R("indices"),R("entry")),functions=R("functions"),imports=R("imports")))])
# Actual ordinary Bind checker is the sole authority for checked lexical
# types and conservative/exact transitive effects. Standalone lowering runs
# that checker; a master may pass the same just-computed receipt internally.
F("lower","source",[
    B("checked",Call("check",source=R("source"))),
    If(neg(g(R("checked"),"ok")),[End(R("checked"))]),
    End(Call("lower.with_effects",source=R("source"),effects=g(R("checked"),"effects")))])
if __name__=="__main__":
    here=Path(__file__).parent
    checker=json.loads((here.parent/"wave2-drafts/checker_async.json").read_text())["defs"]
    if set(D).intersection(checker):raise ValueError("duplicate stable definition")
    combined={**checker,**D}
    (here/"lowerer.json").write_text(json.dumps({"schema":1,"entry":"lower","defs":combined},ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n")
