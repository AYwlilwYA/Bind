"""Actual ordinary Bind app source and independent editor business cases."""
import json,sqlite3,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from annotation_store import Store,canonical
def C(x):return {"op":"const","value":x}
def R(x):return {"op":"ref","id":x}
def P(name,*args):return {"op":"prim","name":name,"args":list(args)}
def B(name,value):return {"op":"bind","target":name,"value":value}
def E(value):return {"op":"end","value":value}
def call(target,**ports):return {"op":"call","target":target,"args":[{"port":k,"value":v} for k,v in ports.items()]}
def fn(params,body):return {"params":params,"returns":"i64","body":body}
g={"schema":1,"entry":"main","defs":{
 "main":fn({"source":"i64"},[B("total",call("sum_to",limit=R("source"))),E(call("add",left=R("total"),right=C(0)))]),
 "sum_to":fn({"limit":"i64"},[B("sum",C(0)),B("i",C(1)),
   {"op":"activate","mode":"once","cond":P("lt",R("limit"),C(0)),"body":[E(C(0))],"else":[]},
   {"op":"activate","mode":"keep","cond":P("le",R("i"),R("limit")),"body":[B("sum",call("add",left=R("sum"),right=R("i"))),B("i",call("add",left=R("i"),right=C(1)))],"else":[]},E(R("sum"))]),
 "add":fn({"left":"i64","right":"i64"},[E(P("add",R("left"),R("right")))]),
 "probe":fn({"tag":"i64"},[E(C(2))]),
 "display_probe":fn({},[E(call("probe",tag=C(0)))])
 }}
cases={"id":"editor-approved-sum-contract-v1","cases":[
 {"id":"sum-five","entry":"main","args":{"source":5},"expected":15},
 {"id":"sum-zero","entry":"main","args":{"source":0},"expected":0},
 {"id":"sum-negative","entry":"main","args":{"source":-2},"expected":0},
 {"id":"sum-three","entry":"main","args":{"source":3},"expected":6},
 {"id":"sum-helper","entry":"sum_to","args":{"limit":4},"expected":10},
 {"id":"add-helper","entry":"add","args":{"left":7,"right":2},"expected":9}]}
(ROOT/"editor/demo-source.json").write_bytes(canonical(g)+b"\n")
(ROOT/"editor/business-contract.json").write_bytes(canonical(cases)+b"\n")
modules={"入口":["main"],"求和算法":["sum_to","add"],"编辑演示（不在独立求和合同范围）":["probe","display_probe"]}
notes=[
 {"target":{"kind":"application","id":"editor-demo"},"text":"真实可编辑的程序积木。每次语义修改都先通过语言类型检查，再用独立有限求和合同验收。"},
 {"target":{"kind":"definition","def":"main"},"text":"入口调用 sum_to 求和，再用 add 返回结果。改这里的0为1会使独立合同失败，旧版不变。"},
 {"target":{"kind":"definition","def":"sum_to"},"text":"循环使用 add 累加 1 到 limit。两条初始变量绑定可以交换，后续操作仍按依赖执行。"},
 {"target":{"kind":"definition","def":"add"},"text":"可复用的加法定义；所有调用共享同一 DefID。"},
 {"target":{"kind":"definition","def":"probe"},"text":"演示可合法修改的常量返回值；tag 输入暂未使用。独立求和合同未要求 probe 的输出。"},
 {"target":{"kind":"definition","def":"display_probe"},"text":"调用 probe 的稳定 tag 端口；若删该参数并明确同步断开，则调用仍有效。"},
 {"target":{"kind":"port","def":"main","port":"source"},"text":"求和上限（整数）。"},
 {"target":{"kind":"port","def":"sum_to","port":"limit"},"text":"循环上限，包含此数。"},
 {"target":{"kind":"port","def":"add","port":"left"},"text":"左操作数（i64）。"},
 {"target":{"kind":"port","def":"add","port":"right"},"text":"右操作数（i64）。"},
 {"target":{"kind":"variable","def":"sum_to","slot":"sum"},"text":"sum：当前累加总和。"},
 {"target":{"kind":"variable","def":"sum_to","slot":"i"},"text":"i：当前待加入的整数。"},
 {"target":{"kind":"operation","def":"sum_to","path":["body",0]},"text":"独立初始化总和；允许与 i 初始化交换。"},
 {"target":{"kind":"operation","def":"sum_to","path":["body",1]},"text":"独立初始化计数器。"},
 {"target":{"kind":"call","def":"main","path":["body",0,"value"]},"text":"点击展开同一个 sum_to 定义，不复制实现。"},
 {"target":{"kind":"call","def":"main","path":["body",0,"value"]},"text":"稳定 limit 端口接 source，连接错误会阻止发布。"}
]
demo=ROOT/"editor-demo.sqlite";master=ROOT/"editor-master.sqlite"
if not demo.exists():
    with Store.init(demo,(ROOT/"editor/demo-source.json").read_bytes(),"editor-demo","Bind 真实积木编辑示范",modules,ROOT/"tooling/bind-seed") as s:s.add_many(notes,1)
if not master.exists():
    src=sqlite3.connect((ROOT/"master-notes.sqlite").as_uri()+"?mode=ro",uri=True);dst=sqlite3.connect(master);src.backup(dst);dst.close();src.close()
print("demo and master editor project created; original note database retained")
