"""Mechanical object-package assembly, not an executable compiler.

Compiler components retain their original stable local DefIDs. The ordinary
Bind linker resolves actual, pinned package references and produces the
authoritative checked execution projection; there is no host renaming or
rewriting function bodies.
"""
import json
from pathlib import Path
HERE=Path(__file__).parent
ROOT=HERE.parent
def load(p):return json.loads(p.read_text())
def C(v):return {"op":"const","value":v}
def R(k):return {"op":"ref","id":k}
def P(name,*args):return {"op":"prim","name":name,"args":list(args)}
def Q(pkg,defid):return {"package":pkg,"version":"1","def":defid}
def call(target,**args):return {"op":"call","target":target,"args":[{"port":k,"value":v} for k,v in args.items()]}
def B(k,v):return {"op":"bind","target":k,"value":v}
def End(v):return {"op":"end","value":v}
def IF(c,yes,no=()):return {"op":"activate","mode":"once","cond":c,"body":list(yes),"else":list(no)}
def err(code,error,path):
    return C({"ok":False,"code":code,"error":error,"path":path})
def package(id,exports,defs):
    return {"id":id,"version":"1","exports":exports,"defs":defs}
front=load(HERE/"lowerer.json")["defs"]
checker=load(ROOT/"wave2-drafts/checker_async.json")["defs"]
# This proves that the lowerer's embedded checker is exactly the selected
# compiler checker; no repeated definitions with the same ID are admitted.
for k,v in checker.items():
    assert front[k]==v,k
compile_def={"params":{"source":"any","profile":"text"},"returns":"any","body":[
    IF(P("and",P("ne",R("profile"),C("sync")),P("ne",R("profile"),C("async"))),
       [End(err("E_INPUT","expected explicit sync or async native profile","$/profile"))]),
    B("graph",R("source")),
    IF(P("is_record",R("source")),[
       IF(P("has",R("source"),C("schema")),[
          IF(P("eq",P("get",R("source"),C("schema")),C("bind-bundle-v1")),[
             B("linked",call(Q("Bind.Compiler.Linker","link"),source=R("source"))),
             IF(P("has",R("linked"),C("ok")),[End(R("linked"))]),
             B("graph",R("linked"))
          ])
       ])
    ]),
    B("checked",call(Q("Bind.Compiler.Front","check"),source=R("graph"))),
    IF(P("not",P("get",R("checked"),C("ok"))),[End(R("checked"))]),
    B("ir",call(Q("Bind.Compiler.Front","lower.with_effects"),source=R("graph"),effects=P("get",R("checked"),C("effects")))),
    IF(P("has",R("ir"),C("ok")),[End(R("ir"))]),
    IF(P("eq",R("profile"),C("async")),[End(call(Q("Bind.Compiler.Async","codegen"),ir=R("ir")))]),
    End(call(Q("Bind.Compiler.Sync","codegen"),ir=R("ir")))
]}
bundle={"schema":"bind-bundle-v1","entry":Q("Bind.Compiler","compile"),"packages":[
    package("Bind.Compiler",["compile"],{"compile":compile_def}),
    package("Bind.Compiler.Front",["check","lower.with_effects"],front),
    package("Bind.Compiler.Linker",["link"],load(ROOT/"linker.json")["defs"]),
    package("Bind.Compiler.Sync",["codegen"],load(ROOT/"wave2-drafts/codegen_sync_units.json")["defs"]),
    package("Bind.Compiler.Async",["codegen"],load(ROOT/"wave2-drafts/codegen_async_units.json")["defs"]),
]}
(HERE/"master.bundle.json").write_text(json.dumps(bundle,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n")
