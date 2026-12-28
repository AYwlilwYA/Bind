"""Independent oracle for wave2 Bind checker async/atomic/ABI source gate."""
import copy,json,hashlib,pathlib,subprocess,tempfile
from checker_cases import C,R,P,E,Call,B,End,F,G

ROOT=pathlib.Path(__file__).resolve().parents[1]
SEED=ROOT/"compiler/wave2-drafts/checker_async.json"
RUNNER=ROOT/"stage2-evidence/checker-temp/checker-seed-runner"
BIN=ROOT/"build/bind"
def atom(*xs):return {"op":"atomic","body":list(xs)}
def emit(event,value,**kw):return {"op":"emit","event":event,"value":value,**kw}
def wait(event,**kw):return {"op":"wait","event":event,"target":"answer",**kw}
def spawn(group,target,*args,**kw):return {"op":"spawn","group":group,"target":target,"args":list(args),**kw}
def closure(target,*captures):return {"op":"closure","target":target,"captures":list(captures)}
def inv(value,*args):return {"op":"invoke","value":value,"args":list(args)}
def imp(package="BindC",version="1",operation="i64_add",params=None,returns="i64",abi="bind-c-v1",**extra):
    return {"package":package,"version":version,"operation":operation,"abi":abi,"params":params or {"a":"i64","b":"i64"},"returns":returns,**extra}
def foreign_graph():
    g=G(F({},"i64",End(Call("c.add",E("b",C(2)),E("a",C(7))))))
    g["imports"]={"c.add":imp()};return g

def cases():
    out={}
    def add(n,g,e=None):out[n]=(g,e)
    writer=F({},"bool",End(P("cell_write",C("counter"),C(8))))
    add("writer_under_atomic",G(F({},"bool",atom(B("ok",Call("writer"))),End(R("ok"))),writer=writer))
    add("root_writer_unprotected",G(writer),"E_ATOMIC")
    add("transitive_root_writer_unprotected",G(F({},"bool",End(Call("writer"))),writer=writer),"E_ATOMIC")
    add("atomic_nested_direct",G(F({},"unit",atom(atom()),End(C(None)))),"E_ATOMIC")
    add("atomic_nested_indirect",G(F({},"unit",atom(B("ok",Call("helper"))),End(C(None))),helper=F({},"unit",atom(),End(C(None)))),"E_ATOMIC")
    add("atomic_direct_end",G(F({},"unit",atom(End(C(None))),End(C(None)))),"E_ATOMIC")
    add("atomic_heap",G(F({},"unit",atom(B("x",P("alloc",C(1)))),End(C(None)))),"E_ATOMIC")
    add("atomic_heap_transitive",G(F({},"unit",atom(B("x",Call("helper"))),End(C(None))),helper=F({},"any",End(P("alloc",C(1))))),"E_ATOMIC")
    add("atomic_invoke",G(F({"f":"any"},"unit",atom(B("x",inv(R("f")))),End(C(None)))),"E_ATOMIC")
    add("atomic_wait",G(F({},"unit",atom(wait("event",timeout=C(2))),End(C(None)))),"E_ATOMIC")
    add("atomic_now_transitive",G(F({},"unit",atom(B("x",Call("time"))),End(C(None))),time=F({},"i64",End(P("now")))),"E_ATOMIC")
    add("spawn_requires_atomic",G(F({},"unit",B("g",P("group_new",C(1),C(2))),spawn(R("g"),"writer"),End(C(None))),writer=writer),"E_ATOMIC")
    add("spawn_helper_atomic",G(F({},"unit",B("g",P("group_new",C(1),C(2))),spawn(R("g"),"child"),End(C(None))),child=F({},"bool",atom(B("ok",Call("writer"))),End(R("ok"))),writer=writer))
    add("wait_wrong_timeout",G(F({},"unit",wait("event",timeout=C("text")),End(C(None)))),"E_TYPE")
    add("emit_wrong_target",G(F({},"unit",emit("event",C(1),target=C(1)),End(C(None)))),"E_TYPE")
    add("emit_reserved_callback",G(F({},"unit",emit("@callback/builtin-c.i64",C(21)),End(C(None)))),"E_CAPABILITY")
    add("wait_malformed_callback",G(F({},"unit",wait("@callback/invalid/name"),End(C(None)))),"E_CAPABILITY")
    add("wait_valid_callback",G(F({},"any",wait("@callback/builtin-c.i64",timeout=C(4)),End(R("answer")))))
    add("foreign_good",foreign_graph())
    h=foreign_graph();h["defs"]["main"]=F({},"i64",atom(B("ok",Call("c.add",E("b",C(2)),E("a",C(7))))),End(R("ok")))
    add("foreign_atomic_direct",h,"E_ATOMIC")
    h=foreign_graph();h["defs"]["helper"]=h["defs"]["main"];h["defs"]["main"]=F({},"i64",atom(B("ok",Call("helper"))),End(R("ok")))
    add("foreign_atomic_indirect",h,"E_ATOMIC")
    for key,value,code in [("path","/tmp/library.so","E_SCHEMA"),("symbol","native_add","E_SCHEMA"),("effect","pure","E_SCHEMA"),("abi","unknown","E_ABI"),("version","latest","E_SCHEMA"),("returns","text","E_TYPE"),("returns",{"cell":"i64"},"E_TYPE")]:
        h=foreign_graph();h["imports"]["c.add"][key]=value;add("foreign_"+key+str(len(out)),h,code)
    h=foreign_graph();h["imports"]["c.other"]=imp(returns="bool");add("foreign_conflict",h,"E_ABI")
    h=foreign_graph();h["defs"]["c.add"]=F({},"unit",End(C(None)));add("import_definition_collision",h,"E_REF")
    h=foreign_graph();h["defs"]["main"]=F({},"any",End(closure("c.add")));add("foreign_capture",h,"E_UNSUPPORTED")
    h=foreign_graph();h["defs"]["main"]=F({},"unit",B("g",P("group_new",C(1),C(1))),spawn(R("g"),"c.add"),End(C(None)));add("foreign_spawn",h,"E_UNSUPPORTED")
    h=foreign_graph();h["defs"]["main"]=F({"f":{"closure":{"params":{},"returns":"i64","target":"c.add"}}},"i64",End(inv(R("f"))));add("foreign_invoke_target",h,"E_UNSUPPORTED")
    h=G(F({},"unit",B("h",Call("open",E("initial",C(1)))),End(Call("close",E("handle",R("h"))))))
    h["imports"]={"open":imp(operation="counter_new",params={"initial":"i64"},returns={"resource":"BindC.Counter"}),
                  "close":imp(operation="counter_close",params={"handle":{"resource":"BindC.Other"}},returns="unit")}
    add("wrong_resource_role",h,"E_TYPE")
    return out

def main():
    out=[]
    with tempfile.TemporaryDirectory(dir=ROOT/"stage2-evidence/checker-temp") as d:
        d=pathlib.Path(d);paths=[]
        cases_=cases()
        for name,(g,expected) in cases_.items():
            p=d/(name+".json");p.write_text(json.dumps(g,separators=(",",":")));paths.append(p)
        r=subprocess.run([str(RUNNER),str(SEED),*map(str,paths)],capture_output=True,text=True,check=True,timeout=180)
        for line in r.stdout.splitlines():
            row=json.loads(line);p=pathlib.Path(row.pop("input"));name=p.stem;expected=cases_[name][1]
            native=subprocess.run([str(BIN),"translate",str(p)],capture_output=True,text=True,timeout=20)
            ref=json.loads(native.stdout);a=row.get("result",{})
            if expected is None:
                fx={f["id"]:{"effect_mask":f["effect_mask"],"requires_atomic":f["requires_atomic"]} for f in ref.get("ir",{}).get("functions",[])}
                passed=a.get("ok") and ref.get("ok") and a.get("effects")==fx
            else:
                passed=a.get("ok") is False and ref.get("ok") is False and a.get("code")==ref.get("code")==expected and a.get("path")==ref.get("path")
            row.update(name=name, input_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),seed_sha256=hashlib.sha256(SEED.read_bytes()).hexdigest(),expected=expected,native_code=ref.get("code"),native_path=ref.get("path"),passed=bool(passed))
            print(name,a.get("code",a.get("effects")),passed,a.get("path"),ref.get("path"));out.append(row)
    (ROOT/"stage2-evidence/checker-async-cases.jsonl").write_text("\n".join(json.dumps(r) for r in out)+"\n")
    print("async checker",sum(r["passed"] for r in out),"/",len(out))
    assert all(r["passed"] for r in out)
if __name__=="__main__":main()
