"""Independent standard-library public bundle contract tests.
Executes actual Bind graph exports via a supplied native CLI; not a compiler
selfhost test. Results are handwritten/independently computed.
"""
import hashlib,json,os,pathlib,subprocess,tempfile,time
from contract_fixtures import *
ROOT=pathlib.Path(__file__).resolve().parents[1]
BIN=pathlib.Path(os.environ.get("BIND_STAGE2_CLI",ROOT/"build/bind"))
OUT=ROOT/"stage2-evidence"
STD=json.loads((ROOT/"stdlib/Bind.Std@1.json").read_text())
NATIVE=json.loads((ROOT/"stdlib/Bind.Native@1.json").read_text())

def S(defn,**args):return Call(Ref("Bind.Std",defn),**args)
def N(defn,**args):return Call(Ref("Bind.Native",defn),**args)
def res(value):return {"ok":True,"value":value,"error":""}
def err(message):return {"ok":False,"value":None,"error":message}
def app(body,packages=(STD,),params=None):
    return {"schema":"bind-bundle-v1","entry":Ref("audit.stdlib","run"),"packages":[{"id":"audit.stdlib","version":"1","exports":[],"modules":{"app":{"defs":{"run":FN(params or {},"any",body)}}}},*packages]}

def cases():
    sample={"z":[0,2],"a":"中🧪","nil":None}
    yield "numeric_results_random",app([E(Record(
        min=S("num.min",a=C(19),b=C(-3)),max=S("num.max",a=C(19),b=C(-3)),
        clamp=S("num.clamp",value=C(9),low=C(1),high=C(4)),
        inverted=S("num.clamp",value=C(9),low=C(4),high=C(1)),
        abs=S("num.abs",value=C(-17)),abs_overflow=S("num.abs",value=C(-(1<<63))),
        gcd=S("num.gcd",a=C(252),b=C(105)),gcd_negative=S("num.gcd",a=C(-4),b=C(2)),
        divmod=S("num.divmod",a=C(-29),b=C(6)),div_zero=S("num.divmod",a=C(8),b=C(0)),
        random=S("random.next",seed=C(91)),random_invalid=S("random.next",seed=C(0)),
        numbers=S("text.i64",value=C(-123)),decoded_number=S("text.to_i64",value=C("-123"))
    ))]),{"min":-3,"max":19,"clamp":res(4),"inverted":err("invalid bounds"),"abs":res(17),"abs_overflow":err("i64 overflow"),
           "gcd":res(21),"gcd_negative":err("nonnegative inputs required"),"divmod":res({"quotient":-4,"remainder":-5}),
           "div_zero":err("division by zero"),"random":res({"seed":91*48271%2147483647,"value":91*48271%2147483647}),"random_invalid":err("seed must be 1..2147483646"),"numbers":"-123","decoded_number":-123},[]
    yield "unicode_bytes_json",app([B("bytes",S("bytes.from_text",value=C("A中🧪\0Z"))),B("encoded",S("json.encode",value=C(sample))),
        E(Record(length=S("text.length",value=C("A中🧪\0Z")),slice=S("text.slice",value=C("A中🧪\0Z"),start=C(1),end=C(3)),
                 concat=S("text.concat",a=C("中"),b=C("🧪")),prefix=S("text.starts_with",value=C("中🧪Z"),prefix=C("中🧪")),
                 no_prefix=S("text.starts_with",value=C("中"),prefix=C("中🧪")),join=S("text.join",values=C(["浦","港","口"]),separator=C("/")),
                 bytes=R("bytes"),roundtrip=S("bytes.to_text",value=R("bytes")),reverse=S("bytes.reverse",value=C([0,255,16])),
                 byte_slice=S("bytes.slice",value=C([0,255,16]),start=C(1),end=C(3)),
                 valid=S("bytes.valid",value=C([0,255,16])),range_invalid=S("bytes.valid",value=C([256])),type_invalid=S("bytes.valid",value=C([True])),
                 roundtrip_json=S("json.decode",value=R("encoded"))))]),\
        {"length":5,"slice":"中🧪","concat":"中🧪","prefix":True,"no_prefix":False,"join":"浦/港/口",
         "bytes":list("A中🧪\0Z".encode()),"roundtrip":"A中🧪\0Z","reverse":[16,255,0],"byte_slice":[255,16],"valid":True,"range_invalid":False,"type_invalid":False,"roundtrip_json":sample},[]
    yield "collections_options_records_buffer",app([
        B("row",S("record.put",value=C({"a":4,"z":"x"}),key=C("b"),item=C(None))),
        B("buffer",S("buffer.append",buffer=S("buffer.new"),chunk=C([0,255,7]))),
        E(Record(
            summed=S("list.sum",values=C([4,-1,8])),reversed=S("list.reverse",values=C(["z",None,3])),
            contains=S("list.contains",values=C([False,0,"x"]),value=C(0)),
            appended=S("list.append",values=C([1,2]),value=C(3)),
            missing=S("list.try_get",values=C([1,2]),index=C(-1)),
            present=S("list.try_get",values=C([1,None]),index=C(1)),
            keys=S("record.keys",value=R("row")),has=S("record.has",value=R("row"),key=C("b")),
            absent=S("record.try_get",value=R("row"),key=C("miss")),
            present_null=S("record.try_get",value=R("row"),key=C("b")),
            changed=S("record.drop",value=R("row"),key=C("z")),
            fallback=S("option.or",value=S("option.none"),fallback=C("fallback")),
            defined=S("option.or",value=S("option.some",value=C(None)),fallback=C("fallback")),
            check=S("test.equal",actual=C({"a":1}),expected=C({"a":1})),
            reject=S("test.equal",actual=C(False),expected=C(0)),
            log=S("log.entry",level=C("info"),message=C("stock accepted"),data=R("row")),
            chunk=S("buffer.take",buffer=R("buffer"),max=C(2)),chunk_invalid=S("buffer.take",buffer=R("buffer"),max=C(-1))
        ))]),{"summed":11,"reversed":[3,None,"z"],"contains":True,"appended":[1,2,3],
              "missing":{"present":False,"value":None},"present":{"present":True,"value":None},"keys":["a","b","z"],"has":True,
              "absent":{"present":False,"value":None},"present_null":{"present":True,"value":None},"changed":{"a":4,"b":None},
              "fallback":"fallback","defined":None,"check":res(True),"reject":err("values differ"),
              "log":{"level":"info","message":"stock accepted","data":{"a":4,"b":None,"z":"x"}},
              "chunk":res({"chunk":[0,255],"rest":[7]}),"chunk_invalid":err("negative chunk size")},[]
    yield "cell_and_clock",app([
        B("cell",S("cell.new",value=C(17))),B("before",S("cell.read",cell=R("cell"))),
        B("wrote",S("cell.write",cell=R("cell"),value=C(41))),B("after",S("cell.read",cell=R("cell"))),
        B("time0",S("time.now_virtual")),{"op":"wait","event":"no-input","target":"waited","timeout":C(3)},
        E(Record(before=R("before"),after=R("after"),time0=R("time0"),time1=S("time.now_virtual"),wait=R("waited")))
    ]),{"before":17,"after":41,"time0":0,"time1":3,"wait":{"status":"timeout","value":None}},["--scheduler"]
    yield "compat_native_wrapper_actual",app([
        B("handle",N("c.counter_new",initial=C(50))),B("counter",N("c.counter_add",handle=R("handle"),delta=C(-7))),
        B("closed",N("c.counter_close",handle=R("handle"))),
        E(Record(counter=R("counter"),sum=N("c.add",a=C(18),b=C(-3)),reverse=N("c.reverse",bytes=C([0,255,9])),pair=N("c.pair_adjust",value=C({"x":5,"y":2,"enabled":True}))))
    ],(NATIVE,)),{"counter":43,"sum":15,"reverse":[9,255,0],"pair":{"x":7,"y":2,"enabled":True}},["--allow-host","builtin-c"]

def execute(label,argv,log,expected=0):
    t=time.monotonic();p=subprocess.run(list(map(str,argv)),cwd=ROOT,text=True,capture_output=True,timeout=180)
    log.append({"label":label,"exit":p.returncode,"stdout":p.stdout,"stderr":p.stderr,"elapsed_seconds":round(time.monotonic()-t,6)})
    if p.returncode!=expected:raise AssertionError(f"{label}: {p.returncode} {p.stdout[:1500]} {p.stderr[:1500]}")
    return json.loads(p.stdout)
def main():
    log=[];results={}
    with tempfile.TemporaryDirectory(prefix="contract-stdlib-") as tmp:
        d=pathlib.Path(tmp)
        for label,g,want,args in cases():
            path=d/(label+".json");path.write_text(json.dumps(g,ensure_ascii=False,separators=(",",":")))
            try:
                linked=execute(label+" link",[BIN,"link",path],log)["graph"]
                r=execute(label+" run",[BIN,"run",path,*args],log)
                actual=r.get("value",r.get("outcome",{}).get("value"))
                assert actual==want,(label,actual,want)
                if label=="compat_native_wrapper_actual":
                    denied=execute(label+" no grant",[BIN,"run",path],log,1);assert denied["code"]=="E_FFI_DENIED"
                results[label]={"passed":True,"reachable_defs":len(linked["defs"]),"result_fields":len(want),"value":actual}
            except Exception as e:results[label]={"passed":False,"error":str(e)}
        # Explicit negative cases exercise actual exported functions. No
        # fallback to Python decoding, raw pointer or guessed ABI.
        for label,g,args in (
          ("invalid_utf8",app([E(S("bytes.to_text",value=C([0xc0,0xaf])))]),[]),
          ("duplicate_json_key",app([E(S("json.decode",value=C('{"a":1,"a":2}')))]),[]),
          ("overflow_text_i64",app([E(S("text.to_i64",value=C("9223372036854775808")))]),[]),
          ("raw_pointer_not_resource",app([E(N("c.counter_add",handle=C(1),delta=C(2)))],(NATIVE,)),["--allow-host","builtin-c"]),
          ("native_bytes_outside_range",app([E(N("c.reverse",bytes=C([256])))],(NATIVE,)),["--allow-host","builtin-c"]),
        ):
            path=d/(label+".json");path.write_text(json.dumps(g,separators=(",",":")))
            try:r=execute(label,[BIN,"run",path,*args],log,1);assert r["ok"] is False;results[label]={"passed":True,"code":r["code"]}
            except Exception as e:results[label]={"passed":False,"error":str(e)}
    result={"kind":"actual Stage2 CLI runtime library boundary, not compiler selfhost","binary_sha256":hashlib.sha256(BIN.read_bytes()).hexdigest(),"checks":results,"passed":all(x["passed"] for x in results.values())}
    (OUT/"contract-stdlib-summary.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    (OUT/"contract-stdlib-raw.jsonl").write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in log))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if result["passed"] else 1
if __name__=="__main__":raise SystemExit(main())
