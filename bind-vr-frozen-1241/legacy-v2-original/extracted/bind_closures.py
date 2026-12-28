"""闭包与递归的独立、单线程 bind 解释器。只实现本例中的端口和五个原语。"""
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path
from weakref import WeakSet, ref
from itertools import count
import gc, json

GRAPH = json.loads(Path(__file__).with_suffix(".json").read_text(encoding="utf8"))

class Cell:
    def __init__(self, value):
        self.value = value

@dataclass(frozen=True)
class Fn:
    code: str
    bound: tuple = ()

class Frame:
    def __init__(self, fn, parent, root):
        self.code, self.args = fn.code, dict(fn.bound)
        self.parent, self.root, self.out = parent, root, {}

class VM:
    def __init__(self, graph=GRAPH):
        self.graph = graph
        self.ids, self.frames, self.results, self.q = count(1), {}, {}, deque()
        self.seen_frames, self.seen_cells = WeakSet(), WeakSet()
        self.captures, self.edges = defaultdict(dict), defaultdict(list)
        self.peak = 0
        for path, expr in graph.items():
            owner, _, dest = path.split("#")[0].partition(".")
            if dest.endswith(".start") or dest.startswith("end."):
                self.edges[owner,expr["ref"]].append((dest,expr))
            elif "." in dest:
                name, port = dest.split(".")
                self.captures[owner,name][port] = expr

    def evaluate(self, f, expr):
        if not isinstance(expr, dict):
            return expr
        if "ref" not in expr:
            return {k:self.evaluate(f,v) for k,v in expr.items()}
        name = expr["ref"]
        if name.startswith("arg."):
            return f.args[name[4:]]
        if not name.startswith("local."):
            return Fn(name)
        key = name[6:]
        if "." not in key:
            return self.bound(f,key)
        parts = key.split(".")
        rest = []
        while ".".join(parts) not in f.out:
            if not parts:
                raise KeyError(name)
            rest.append(parts.pop())
        value = f.out[".".join(parts)]
        for field in reversed(rest):
            value = value[field]
        return value

    def bound(self, f, node):
        # 此刻解析绑定值。函数值只带代码引用和这些值，绝不保留旧帧。
        base = self.evaluate(f, self.graph[f.code+"."+node])
        if not isinstance(base,Fn):
            raise TypeError(node)
        ports = dict(base.bound)
        for key, expr in self.captures[f.code,node].items():
            if key in ports:
                raise ValueError("重复传入已绑定参数 "+key)
            ports[key] = self.evaluate(f,expr)
        return Fn(base.code, tuple(ports.items()))

    def enter(self, fn, parent=None, root=None):
        uid = next(self.ids)
        f = Frame(fn,parent,root or uid)
        self.frames[uid] = f
        self.peak = max(self.peak,len(self.frames))
        self.seen_frames.add(f)
        self.q.append((uid,"start",None))
        return uid

    def submit(self, fn, **args):
        if isinstance(fn,str):
            fn=Fn(fn)
        if set(dict(fn.bound)) & set(args):
            raise ValueError("捕获参数不能被实参覆盖")
        fn = Fn(fn.code, fn.bound + tuple(args.items()))
        if fn.code in self.graph:
            return self.enter(fn)
        uid=next(self.ids)
        self.results[uid]=self.primitive(fn)[1]
        return uid

    def primitive(self, fn):
        p = dict(fn.bound)
        if fn.code == "alloc":
            if p["type"]!="int": raise TypeError(p["type"])
            obj=Cell(p["init"])
            self.seen_cells.add(obj)
            return "addr",obj
        if fn.code=="read": return "out",p["addr"].value
        if fn.code=="write":
            p["addr"].value=p["value"]
            return "done",True
        if fn.code=="less": return "out",p["a"] < p["b"]
        if fn.code=="int_add": return "out",p["a"]+p["b"]
        raise ValueError(fn.code)

    def step(self):
        uid,port,value=self.q.popleft()
        f=self.frames.get(uid)
        if not f: return
        f.out[port]=value
        for dest,rule in self.edges[f.code,"local."+port]:
            if "when" in rule and value != rule["when"]: continue
            if dest.startswith("end."):
                result=self.evaluate(f,rule["value"]) if "value" in rule else value
                del self.frames[uid]
                if f.parent is None:
                    self.results[uid]=result
                else:
                    caller,site=f.parent
                    self.q.append((caller,site+".done."+dest[4:],result))
                return
            node=dest.split(".")[0]
            fn=self.bound(f,node)
            if fn.code in self.graph:
                self.enter(fn,(uid,node),f.root)
            else:
                out,v=self.primitive(fn)
                f.out[node+"."+out]=v
                if out=="addr":
                    self.q.append((uid,node+".done",True))
                else:
                    self.q.append((uid,node+"."+out,v))

    def cancel(self, root):
        for uid in [u for u,f in self.frames.items() if f.root==root]:
            del self.frames[uid]
        self.q=deque(x for x in self.q if x[0] in self.frames)

    def result(self, uid):
        while uid not in self.results:
            if not self.q:
                raise RuntimeError("没有就绪事件")
            self.step()
        return self.results.pop(uid)

    def call(self,fn,**args):
        return self.result(self.submit(fn,**args))

def check():
    vm=VM()
    assert vm.call("Demo")=={"before":16,"after":26}
    a=vm.call("Make",initial=10)
    b=vm.call("Make",initial=100)
    gc.collect()
    assert len(vm.seen_frames)==0 and len(vm.seen_cells)==2
    obj=ref(dict(a["f"].bound)["cell"])
    assert obj() is dict(a["set"].bound)["addr"]
    assert obj() is not dict(b["f"].bound)["cell"]
    assert vm.call(a["f"],n=3)==16
    vm.call(a["set"],value=20)
    x=vm.submit(a["f"],n=3)
    y=vm.submit(b["f"],n=3)
    assert (vm.result(x),vm.result(y))==(26,106)
    print("闭包：外层帧 0，共享与隔离通过，16 → 26，另一份 106")
    cancelled=vm.submit(a["f"],n=500)
    kept=vm.submit(b["f"],n=20)
    for _ in range(40): vm.step()
    vm.cancel(cancelled)
    assert vm.result(kept)==310 and not vm.frames and not vm.q
    assert vm.call(a["f"],n=0)==20
    print("递归：取消一条调用链，没有影响另一条或仍被持有的闭包")
    assert vm.call(a["f"],n=10000)==50005020
    assert vm.peak==10001 and not vm.frames
    print("递归：10001 层独立帧，结果 50005020")
    del a["set"]
    gc.collect()
    assert obj() is not None
    del a,b
    gc.collect()
    assert obj() is None and not vm.seen_cells and not vm.seen_frames
    print("回收：最后一个引用消失后，捕获格和调用帧均为 0")

if __name__=="__main__":
    if not __debug__: raise RuntimeError("请启用断言")
    check()
