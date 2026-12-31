#!/usr/bin/env python3
"""Own source-only Bind MapPatch candidate. Materialize only after separate approval."""
import argparse, hashlib, json, os
from pathlib import Path
M=1024; C=128; K=128
def can(x): return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
def sha(x): return hashlib.sha256(x).hexdigest()
def mp(t): return {"map":t}
def ls(t): return {"list":t}
def rec(**t): return {"record":t}
def opt(t): return {"sum":{"None":"unit","Some":t}}
R=rec(kind="text",index="i64",key="text")
def result(t): return {"sum":{"Error":R,"Ok":mp(t)}}
def change(t): return rec(key="text",before=opt(t),after=opt(t))
def ref(n): return {"op":"ref","id":n}
def con(v): return {"op":"const","value":v}
def prim(n,*a): return {"op":"prim","name":n,"args":list(a)}
def get(v,k): return prim("get",v,con(k))
def bind(n,v): return {"op":"bind","target":n,"value":v}
def end(v): return {"op":"end","value":v}
def record(**v): return {"op":"record","fields":v}
def variant(t,c,v): return {"op":"variant","type":t,"case":c,"value":v}
def one(cond,body,other=()): return {"op":"activate","mode":"once","cond":cond,"body":list(body),"else":list(other)}
def loop(cond,body): return {"op":"activate","mode":"keep","cond":cond,"body":list(body),"else":[]}
def match(v,none,some,n): return {"op":"match","value":v,"cases":{"None":{"body":list(none)},"Some":{"bind":n,"body":list(some)}}}
def call(package,name,**args): return {"op":"call","target":{"package":package,"version":"1","def":name},"args":[{"port":k,"value":v}for k,v in sorted(args.items())]}
def package(id,defs,entries): return {"id":id,"version":"1","exports":entries,"modules":{"map_patch":{"defs":defs}}}
t="T"; out=result(t); r=ref; p=prim; c=con; b=bind
def err(kind,index=c(-1),key=c("")):return end(variant(out,"Error",record(kind=c(kind),index=index,key=key)))
def rowerr(kind):return err(kind,r("i"),r("key"))
bdy=[
 one(p("gt",p("len",r("base")),c(M)),[err("BaseCapacity")]),
 one(p("gt",p("len",r("changes")),c(C)),[err("ChangeCapacity")]),
 b("seen",{"op":"record","type":mp("bool"),"fields":{}}),
 b("count",p("len",r("base"))),b("i",c(0)),
 loop(p("lt",r("i"),p("len",r("changes"))),[
   b("row",p("get",r("changes"),r("i"))),b("key",get(r("row"),"key")),
   one(p("gt",p("len",r("key")),c(K)),[rowerr("KeyCapacity")]),
   one(p("has",r("seen"),r("key")),[rowerr("Duplicate")]),
   b("seen",p("put",r("seen"),r("key"),c(True))),
   match(get(r("row"),"before"),[
     one(p("has",r("base"),r("key")),[rowerr("ExpectedAbsent")]),
     match(get(r("row"),"after"),[rowerr("EmptyChange")],[b("count",p("add",r("count"),c(1)))],"new_absent")
   ],[
     one(p("not",p("has",r("base"),r("key"))),[rowerr("Missing")]),
     one(p("ne",p("get",r("base"),r("key")),r("expected_old")),[rowerr("Conflict")]),
     match(get(r("row"),"after"),[b("count",p("sub",r("count"),c(1)))],[],"new_present")
   ],"expected_old"),
   b("i",p("add",r("i"),c(1)))
 ]),
 one(p("gt",r("count"),c(M)),[err("ResultCapacity")]),
 b("current",r("base")),b("i",c(0)),
 loop(p("lt",r("i"),p("len",r("changes"))),[
   b("row",p("get",r("changes"),r("i"))),b("key",get(r("row"),"key")),
   match(get(r("row"),"after"),[b("current",p("drop_key",r("current"),r("key")))],[],"skip_insert"),
   b("i",p("add",r("i"),c(1)))
 ]),
 b("i",c(0)),
 loop(p("lt",r("i"),p("len",r("changes"))),[
   b("row",p("get",r("changes"),r("i"))),b("key",get(r("row"),"key")),
   match(get(r("row"),"after"),[],[b("current",p("put",r("current"),r("key"),r("new_value")))],"new_value"),
   b("i",p("add",r("i"),c(1)))
 ]),
 end(variant(out,"Ok",r("current")))
]
lib=package("Bind.Data.MapPatch",{"apply":{"params":{"base":mp(t),"changes":ls(change(t))},"returns":out,"type_params":[t],"body":bdy}},["apply"])
inventory=rec(quantity="i64",revision="i64",status="text")
types={"apply_i64":"i64","apply_text":"text","apply_list":ls("i64"),"preview":inventory}
app=package("Example.InventoryMapPatch",{n:{"params":{"base":mp(t),"changes":ls(change(t))},"returns":result(t),"body":[end(call("Bind.Data.MapPatch","apply",base=r("base"),changes=r("changes")))]}for n,t in types.items()},list(types))
# Independent Python oracle works only on typed transport data and has no Bind
# source, expression, IR, bytecode or runtime input. Validate against declared
# concrete transport types; exact missing/present distinction, no bool-i64 coerce.
def typed_equal(a,b):
 if type(a) is not type(b):return False
 if isinstance(a,dict):return a.keys()==b.keys() and all(typed_equal(v,b[k])for k,v in a.items())
 if isinstance(a,list):return len(a)==len(b) and all(typed_equal(x,y)for x,y in zip(a,b))
 return a==b
def valid(t,v):
 if t=="i64":return type(v)is int and -(1<<63)<=v<(1<<63)
 if t=="text":return isinstance(v,str)and not any(0xD800<=ord(ch)<=0xDFFF for ch in v)
 if isinstance(t,dict) and "list" in t:return type(v)is list and all(valid(t["list"],x)for x in v)
 if isinstance(t,dict) and "record"in t:return type(v)is dict and v.keys()==t["record"].keys() and all(valid(tt,v[k])for k,tt in t["record"].items())
 return False
def option(v):return {"case":"Some","value":v}
NONE={"case":"None","value":None}
def op(k,old,new):return {"key":k,"before":old,"after":new}
def e(k,i=-1,key=""):return {"case":"Error","value":{"kind":k,"index":i,"key":key}}
def oracle(t,base,changes):
 assert type(base)is dict and all(type(k)is str and valid(t,v)for k,v in base.items())
 assert type(changes)is list and all(set(x)=={"key","before","after"} and type(x["key"])is str and all(type(o)is dict and set(o)=={"case","value"} and ((o["case"]=="None" and o["value"] is None) or (o["case"]=="Some" and valid(t,o["value"])))for o in (x["before"],x["after"]))for x in changes)
 if len(base)>1024:return e("BaseCapacity")
 if len(changes)>128:return e("ChangeCapacity")
 seen=set()
 for i,x in enumerate(changes):
  k=x["key"];old=x["before"];new=x["after"]
  if len(k)>128:return e("KeyCapacity",i,k)
  if k in seen:return e("Duplicate",i,k)
  seen.add(k)
  if old["case"]=="None":
   if k in base:return e("ExpectedAbsent",i,k)
   if new["case"]=="None":return e("EmptyChange",i,k)
  elif k not in base:return e("Missing",i,k)
  elif not typed_equal(base[k],old["value"]):return e("Conflict",i,k)
 # Reference constructs a new dictionary from unaffected original values plus
 # all requested Some values simultaneously, independent of edit traversal.
 new={k:v for k,v in base.items()if k not in seen}
 new.update({x["key"]:x["after"]["value"]for x in changes if x["after"]["case"]=="Some"})
 if len(new)>1024:return e("ResultCapacity")
 return {"case":"Ok","value":new}
cases=[]
def add(id,entry,base,changes,declared=None):
 value=oracle(types[entry],base,changes)
 if declared is not None:assert typed_equal(value,declared),(id,value)
 wire_value={"case":"Ok","value":{"entries":value["value"],"type":mp(types[entry])}} if value["case"]=="Ok" else value
 cases.append({"id":id,"entry":"Example.InventoryMapPatch@1::"+entry,"args":{"base":base,"changes":changes},"expected":wire_value})
S=option; N=NONE
def i(id,base,rows,expected=None):add(id,"apply_i64",base,rows,expected)
def ok(v):return {"case":"Ok","value":v}
i("empty",{},[],ok({}))
i("add-zero",{},[op("a",N,S(0))],ok({"a":0}))
i("update-extreme",{"a":-(1<<63)},[op("a",S(-(1<<63)),S((1<<63)-1))],ok({"a":(1<<63)-1}))
i("delete",{"a":1,"b":2},[op("a",S(1),N)],ok({"b":2}))
i("same-value",{"a":3},[op("a",S(3),S(3))],ok({"a":3}))
i("empty-key-valid",{},[op("",N,S(7))],ok({"":7}))
i("mixed",{"a":1,"b":2,"stay":9},[op("new",N,S(4)),op("b",S(2),S(6)),op("a",S(1),N)],ok({"b":6,"new":4,"stay":9}))
i("expected-absent",{"a":0},[op("a",N,S(2))],e("ExpectedAbsent",0,"a"))
i("missing",{},[op("a",S(0),S(2))],e("Missing",0,"a"))
i("conflict",{"a":0},[op("a",S(1),N)],e("Conflict",0,"a"))
i("empty-change",{},[op("a",N,N)],e("EmptyChange",0,"a"))
i("duplicate-identical",{"a":1},[op("a",S(1),S(2)),op("a",S(1),S(2))],e("Duplicate",1,"a"))
i("duplicate-not-sequential",{"a":1},[op("a",S(1),S(2)),op("a",S(2),S(3))],e("Duplicate",1,"a"))
i("late-conflict",{"a":1,"b":2},[op("new",N,S(4)),op("a",S(1),N),op("b",S(5),S(6))],e("Conflict",2,"b"))
i("key128-unicode",{},[op("雪"*128,N,S(7))],ok({"雪"*128:7}))
i("key129-unicode",{},[op("雪"*129,N,S(7))],e("KeyCapacity",0,"雪"*129))
i("distinct-exact-keys",{},[op("A",N,S(1)),op("a",N,S(2)),op("é",N,S(3)),op("e\u0301",N,S(4))],ok({"A":1,"a":2,"é":3,"e\u0301":4}))
full={f"k{j:04}":j for j in range(1024)}
i("base1024",full,[],ok(full))
i("base1025",{**full,"extra":0},[],e("BaseCapacity"))
i("result1025",full,[op("new",N,S(7))],e("ResultCapacity"))
i("full-net-capacity-delete-first",full,[op("new",N,S(7)),op("k0000",S(0),N)],ok({**{k:v for k,v in full.items()if k!="k0000"},"new":7}))
rows=[op(f"new{j:03}",N,S(j))for j in range(128)]
i("changes128",{},rows,ok({f"new{j:03}":j for j in range(128)}))
i("changes129",{},rows+[op("extra",N,S(0))],e("ChangeCapacity"))
i("capacity-priority",{**full,"extra":0},rows+[op("extra",N,S(0))],e("BaseCapacity"))
add("text-empty-present","apply_text",{"a":""},[op("a",S(""),S("雪"))],ok({"a":"雪"}))
add("text-not-absent","apply_text",{"a":""},[op("a",N,S("雪"))],e("ExpectedAbsent",0,"a"))
add("text-unicode-exact","apply_text",{"a":"é"},[op("a",S("e\u0301"),S("x"))],e("Conflict",0,"a"))
add("list-empty-present","apply_list",{"a":[]},[op("a",S([]),S([1,2]))],ok({"a":[1,2]}))
add("list-order-conflict","apply_list",{"a":[1,2]},[op("a",S([2,1]),N)],e("Conflict",0,"a"))
def stock(q,rev,status="active"):return {"quantity":q,"revision":rev,"status":status}
inventory_base={f"SKU{j:04}":stock(j,j%7)for j in range(256)}
a=stock(7,0); updated=stock(6,1); inv={"A":a,"B":stock(2,1)}
add("stock-update","preview",inv,[op("A",S(a),S(updated))],ok({"A":updated,"B":inv["B"]}))
add("stock-stale-revision","preview",inv,[op("A",S(stock(7,1)),S(updated))],e("Conflict",0,"A"))
add("stock-remove-add","preview",inv,[op("C",N,S(stock(4,0))),op("B",S(inv["B"]),N)],ok({"A":a,"C":stock(4,0)}))
add("stock-late-conflict","preview",inv,[op("C",N,S(stock(4,0))),op("B",S(stock(2,0)),N)],e("Conflict",1,"B"))
add("stock-no-change","preview",inv,[],ok(inv))
medium=[op(f"SKU{j:04}",S(inventory_base[f"SKU{j:04}"]),S(stock(j+10,j%7+1)))for j in range(64)]
add("medium-256-stock-64-edits","preview",inventory_base,medium)
add("medium-last-stale","preview",inventory_base,medium[:-1]+[op("SKU0063",S(stock(63,999)),S(stock(73,1)))],e("Conflict",63,"SKU0063"))
# Reverse composition examples for a plain map diff: rows are exact old/new
# presence pairs, not dynamic JSON; actual map.diff call separately optional.
before={"a":1,"b":2,"stay":9};after={"a":3,"c":4,"stay":9}
diff=[op("a",S(1),S(3)),op("b",S(2),N),op("c",N,S(4))]
i("diff-forward",before,diff,ok(after))
i("diff-inverse",after,[op(x["key"],x["after"],x["before"])for x in diff],ok(before))
assert len(cases)==38 and len({x["id"]for x in cases})==38
policy_ids={"stock-update","stock-stale-revision","stock-remove-add","stock-late-conflict","stock-no-change","medium-256-stock-64-edits","medium-last-stale"}
policy={"schema":"bind-approved-flat-workspace-v1","revision":1,"ordinary_rule_pins":None,"provenance":"Independent synthetic typed inventory map batch requirements; no production authority.","cases":[x for x in cases if x["id"]in policy_ids]}
# Exact existing ordinary policy shape; only synthetic draft rules, no approval.
def main():
 parser=argparse.ArgumentParser();parser.add_argument("out",type=Path); a=parser.parse_args()
 out=a.out; assert out.is_absolute() and out.parent.is_dir() and not os.path.lexists(out)
 out.mkdir(mode=0o700);(out/"library").mkdir()
 libraw=can(lib);appraw=can(app)
 lock={"schema":"bind-library-lock-v1","packages":[{"id":"Bind.Data.MapPatch","version":"1","sha256":sha(libraw)}]}
 files={"library/Bind.Data.MapPatch@1.json":libraw,"Example.InventoryMapPatch@1.json":appraw,"library.lock.expected.json":can(lock),"fixtures.json":can(cases),"policy.draft.json":can(policy),"args.json":can(cases[-4]["args"])}
 for name,raw in files.items():
  with (out/name).open("xb")as f:f.write(raw)
 with (out/"SOURCE.sha256").open("xb") as f:f.write("".join(sha(raw)+"  "+name+"\n"for name,raw in sorted(files.items())).encode())
 print(json.dumps({"actual_core_executed":False,"source_files":{n:sha(v)for n,v in files.items()},"case_count":len(cases),"policy_count":len(policy["cases"])},sort_keys=True))
if __name__=="__main__":main()
