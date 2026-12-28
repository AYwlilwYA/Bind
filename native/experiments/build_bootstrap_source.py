"""Author the *source* of a self-compiler for a tiny single-function Bind subset.

This generator does not compile, evaluate, or generate bytecode. It merely
constructs the Bind JSON AST of the compiler implementation. Runtime lowering
of arbitrary input (including this exact emitted source) is performed by the
Bind program itself.
"""
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]
def C(value):return {"op":"const","value":value}
def R(name):return {"op":"ref","id":name}
def P(name,*args):return {"op":"prim","name":name,"args":list(args)}
def L(*items):return {"op":"list","items":list(items)}
def B(name,value):return {"op":"bind","target":name,"value":value}
def End(value):return {"op":"end","value":value}
def If(cond,yes,no=()):return {"op":"activate","mode":"once","cond":cond,"body":list(yes),"else":list(no)}
def While(cond,body):return {"op":"activate","mode":"keep","cond":cond,"body":list(body),"else":[]}
def g(expr,key):return P("get",expr,C(key))
def eq(a,b):return P("eq",a,b)
def lt(a,b):return P("lt",a,b)
def add(a,b):return P("add",a,b)
def dec(a):return P("sub",a,C(1))
def size(a):return P("len",a)
def push(kind,payload):return B("work",P("append",R("work"),L(C(kind),payload)))
def emit(op,*args):return push("emit",L(C(op),*args))
def append_output(expr):return B("code",P("append",R("code"),expr))
def failure(message):return End(L(C("error"),C(message)))

# Actual primitive numbers belong to the mini bytecode, not a source AST
# interpreter. The independent executable implements this fixed ISA.
PRIMITIVES=["add","sub","mul","div","mod","eq","ne","lt","le","gt","ge","and","or","not",
            "len","get","append","remove","concat","is_list","is_record","select"]
PUSH,LOAD,STORE,PRIM,PACK,JZ,JMP,LABEL,RET,UNBIND=range(10)

def each_reverse(items,kind):
    # An explicit compiler work stack; ordered AST arrays remain semantic.
    return [B("batch",items),B("cursor",size(R("batch"))),
            While(P("gt",R("cursor"),C(0)),[
                B("cursor",dec(R("cursor"))),push(kind,P("get",R("batch"),R("cursor")))])]

def symbol(name):
    """Compiler statements to allocate/reuse dense local index."""
    return [B("wanted",name),B("slot",C(-1)),B("scan",C(0)),
            While(lt(R("scan"),size(R("symbols"))),[
                If(eq(P("get",R("symbols"),R("scan")),R("wanted")),[B("slot",R("scan"))]),
                B("scan",add(R("scan"),C(1)))]),
            If(lt(R("slot"),C(0)),[B("slot",size(R("symbols"))),
                B("symbols",P("append",R("symbols"),R("wanted")))])]

def primitive_number(name):
    return [B("wanted",name),B("opcode",C(-1)),B("scan",C(0)),
            While(lt(R("scan"),size(R("primitives"))),[
                If(eq(P("get",R("primitives"),R("scan")),R("wanted")),[B("opcode",R("scan"))]),
                B("scan",add(R("scan"),C(1)))]),
            If(lt(R("opcode"),C(0)),[failure("unsupported primitive")])]

def dispatch(name,cases,default):
    """Generate nested source conditionals, not an evaluator."""
    body=list(default)
    for key,branch in reversed(cases):
        body=[If(eq(R(name),C(key)),branch,body)]
    return body

def expression_tasks():
    return [B("expr_op",g(R("item"),"op")),*dispatch("expr_op",[
        ("const",[append_output(L(C(PUSH),g(R("item"),"value")))]),
        ("ref",[*symbol(g(R("item"),"id")),append_output(L(C(LOAD),R("slot")))]),
        ("list",[B("items",g(R("item"),"items")),emit(PACK,size(R("items"))),*each_reverse(R("items"),"expr")]),
        ("prim",[*primitive_number(g(R("item"),"name")),B("items",g(R("item"),"args")),
                 emit(PRIM,R("opcode"),size(R("items"))),*each_reverse(R("items"),"expr")]),
    ],[failure("unsupported expression")])]

def activation_tasks():
    # Two fresh integer labels per control activation.
    alloc=[B("lab_a",R("label_counter")),B("lab_b",add(R("label_counter"),C(1))),
           B("label_counter",add(R("label_counter"),C(2)))]
    once_seq=[emit(LABEL,R("lab_b")),push("stmts",g(R("item"),"else")),
              emit(LABEL,R("lab_a")),emit(JMP,R("lab_b")),push("stmts",g(R("item"),"body")),
              emit(JZ,R("lab_a")),push("expr",g(R("item"),"cond"))]
    keep_seq=[push("stmts",g(R("item"),"else")),emit(LABEL,R("lab_b")),
              emit(JMP,R("lab_a")),push("stmts",g(R("item"),"body")),
              emit(JZ,R("lab_b")),push("expr",g(R("item"),"cond")),emit(LABEL,R("lab_a"))]
    return alloc+[B("mode",g(R("item"),"mode")),*dispatch("mode",[("once",once_seq),("keep",keep_seq)],
                                                       [failure("unsupported activation mode")])]

def statement_tasks():
    return [B("stmt_op",g(R("item"),"op")),*dispatch("stmt_op",[
        ("bind",[*symbol(g(R("item"),"target")),
                 If(eq(g(R("item"),"value"),C(None)),[append_output(L(C(UNBIND),R("slot")))],[
                     emit(STORE,R("slot")),push("expr",g(R("item"),"value"))])]),
        ("end",[emit(RET),push("expr",g(R("item"),"value"))]),
        ("activate",activation_tasks()),
    ],[failure("unsupported statement")])]

def graph(body,returns="any"):
    return {"schema":1,"entry":"main","defs":{"main":{"params":{"source":"any"},
                                                         "returns":returns,"body":body}}}

def compiler():
    body=[
        # The mini source contract genuinely restricts the accepted language:
        # a single definition main(source), no calls/captures/types/effects.
        If(P("ne",g(R("source"),"entry"),C("main")),[failure("entry must be main")]),
        B("defs",g(R("source"),"defs")),
        If(P("ne",size(R("defs")),C(1)),[failure("one definition required")]),
        B("definition",g(R("defs"),"main")),
        B("parameters",g(R("definition"),"params")),
        If(P("ne",size(R("parameters")),C(1)),[failure("one source port required")]),
        # get checks the required stable key exists; the mini source port is
        # deliberately untyped at this narrow bootstrap ABI.
        B("parameter_type",g(R("parameters"),"source")),
        If(P("ne",R("parameter_type"),C("any")),[failure("source port must be any")]),
        B("symbols",L(C("source"))),B("code",L()),
        B("primitives",C(PRIMITIVES)),B("label_counter",C(0)),
        B("work",L(L(C("stmts"),g(R("definition"),"body")))),
        While(P("gt",size(R("work")),C(0)),[
            B("last",dec(size(R("work")))),
            B("task",P("get",R("work"),R("last"))),
            B("work",P("remove",R("work"),R("last"))),
            B("kind",g(R("task"),0)),B("item",g(R("task"),1)),
            *dispatch("kind",[
                ("stmts",each_reverse(R("item"),"stmt")),("expr",expression_tasks()),
                ("stmt",statement_tasks()),("emit",[append_output(R("item"))]),
            ],[failure("invalid compiler task")])
        ]),
        End(L(C("BIND-MINI-1"),R("symbols"),R("code")))
    ]
    return graph(body)

def sample(increment=1):
    return graph([
        B("sum",C(0)),B("i",C(1)),
        If(lt(R("source"),C(0)),[End(C(0))]),
        While(P("le",R("i"),R("source")),[
            B("sum",add(R("sum"),R("i"))),
            B("i",add(R("i"),C(increment)))]),
        End(R("sum"))
    ])

if __name__=="__main__":
    (ROOT/"examples/bootstrap_compiler.json").write_text(json.dumps(compiler(),ensure_ascii=False,indent=2)+"\n")
    (ROOT/"examples/bootstrap_sample.json").write_text(json.dumps(sample(),ensure_ascii=False,indent=2)+"\n")
