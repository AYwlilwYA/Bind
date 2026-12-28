"""Python 3.10+  离线事件模拟。与 bind_v2.json 放在同一目录，运行 python3 bind_demo.py。
只解释示例用到的绑定。没有网络、支付 SDK 或操作系统级终止。时间单位为虚拟毫秒。
--trace 显示上下文编号。同刻外部事件按图中 runtime.priority 排序。
"""
import sys
import json
import heapq
from copy import deepcopy
from collections import defaultdict, deque
from itertools import count
from pathlib import Path


def unique(pairs):
    result = {}
    for key, val in pairs:
        if key in result:
            raise ValueError("重复目标 " + key)
        result[key] = val
    return result


GRAPH = json.loads(Path(__file__).with_name("bind_v2.json").read_text(encoding="utf8"),
                   object_pairs_hook=unique)
# 本样例的外部模块签名。声明输入、输出和合法的终点，以便拼写错误在加载时失败。
OPS = {
    "next": (["over"],["item","eof","failed"]),
    "select": (["cond","yes","no"],["out"]),
    "less": (["a","b"],["out"]),
    "int_add": (["a","b"],["out"]),
    "delay": (["ms"],["out"]),
    "mock.charge": (["key","params"],["paid","declined","network","pending409","failed"]),
    "mock.timer": (["ms"],["elapsed","failed"])
}
SINKS = {"view."+x for x in ("scanResult","scanError","scanCancelled","paid","unknown","declined","cancelled")}
SINKS |= {"reconcile.unknown","reconcile.cancelled","reconcile.late"}
ENTRIES = {"ui.scan","ui.stopScan","ui.pay","ui.stopPay"}
RANKS = {"entry","cancel","paid","timer","reply","work","cleanup","watch"}


def compile_edges(graph):
    """在此模型的端口签名内做静态检查。不能证明所有图一定终止。"""
    def need(ok, name):
        if not ok: raise ValueError("绑定检查失败 "+str(name))
    priority=graph["runtime.priority"]
    need(len(priority)==len(RANKS) and set(priority)==RANKS,"runtime.priority")
    scopes={k:v for k,v in graph.items() if isinstance(v,dict) and "exits" in v}
    ops={k:v["ref"] for k,v in graph.items() if isinstance(v,dict) and v.get("ref") in OPS}
    edges=defaultdict(list)
    dests=defaultdict(list)
    inputs=set()
    sources=set(ENTRIES)|{"request.key"}
    targets=set(SINKS)
    declarations=set(scopes)|set(ops)|{"runtime.priority"}
    for node in set(scopes)|set(ops):
        if "." in node: need(node.rsplit(".",1)[0] in scopes,node)
        targets.add(node+".start")
        sources.add(node+".start")
    for path,decl in scopes.items():
        need(set(decl)<= {"life","exits","domains","expires"},path)
        need(set(decl.get("expires",()))<=set(decl["exits"]),path)
        sources.update({path+".input",path+".closed"})
        for reason in decl["exits"]:
            targets.add(path+".end."+reason)
            sources.add(path+".done."+reason)
    sources.update("pay.input."+x for x in ("replaySafe","params","key"))
    for node,op in ops.items():
        need(set(graph[node])=={"ref"},node)
        ins,outs=OPS[op]
        inputs.update(node+"."+x for x in ins)
        sources.update(node+"."+x for x in outs)
        if op.startswith("mock."):
            targets.update(node+"."+x for x in ("stop","release","watch","terminate"))
            sources.update((node+".stopped",node+".watch.expired"))
    def verify(expr):
        if isinstance(expr,dict) and "ref" in expr:
            need(expr["ref"] in sources,expr)
    for key in sorted(graph):
        val=graph[key]
        if key in declarations: continue
        if key in inputs:
            verify(val)
            continue
        target=key.split("#")[0]
        need(target in targets,target)
        need(isinstance(val,dict) and "ref" in val and set(val)<={"ref","when","value","phase"},key)
        verify(val)
        verify(val.get("value"))
        phase=val.get("phase","active")
        need(phase in ("active","expired","closed"),phase)
        if phase!="active":
            # 越过轮次的出口只允许传递已确认的同一操作回执，禁止触发下一轮。
            need(val["ref"].endswith(".paid") and ops.get(val["ref"][:-5])=="mock.charge",key)
            parent=val["ref"].rsplit(".",3)[0]
            need(target==(parent+".end.paid" if phase=="expired" else "reconcile.late"),key)
            need("value" not in val,key)
        edges[val["ref"]].append((target,val))
        dests[target].append(val)
    def require(source,domain=None):
        rules=[rule for _,rule in edges[source] if rule.get("phase","active")=="active"]
        covered=any("when" not in r for r in rules)
        if domain:
            covered |= all(any(r.get("when")==x for r in rules) for x in domain)
        need(covered,source)
    def direct(dst,src):
        need(any(r["ref"]==src and "when" not in r for r in dests[dst]),dst)
    for p in inputs: need(p in graph,p)
    for node in set(ops)|set(scopes): need(dests[node+".start"],node+".start")
    for name,spec in scopes.items():
        for label in spec["exits"]:
            require(name+".done."+label,spec.get("domains",{}).get(label))
    for name,op in ops.items():
        for label in OPS[op][1]:
            require(name+"."+label,[True,False] if op=="less" else None)
        if op.startswith("mock."):
            direct(name+".stop",name.rsplit(".",1)[0]+".closed")
            direct(name+".release",name+".stopped")
            if dests[name+".watch"]:
                direct(name+".watch",name.rsplit(".",1)[0]+".closed")
                direct(name+".terminate",name+".watch.expired")
    for event in ENTRIES: require(event)
    direct("scan.end.cancelled","ui.stopScan")
    direct("pay.end.cancelled","ui.stopPay")
    # 必须有从外部输入可达的启动边，拒绝只有回边的死循环入口。
    live=set(ENTRIES)
    while True:
        old=len(live)
        for src in list(live):
            for dst,_ in edges[src]:
                if dst.endswith(".start"):
                    live.add(dst)
                    if dst[:-6] in ops:
                        live.update(dst[:-6]+"."+label for label in OPS[ops[dst[:-6]]][1])
                elif ".end." in dst:
                    live.add(dst.replace(".end.",".done."))
        if len(live)==old: break
    for name in set(scopes)|set(ops): need(name+".start" in live,name+".start 不可达")
    return edges


class Provider:
    """接收请求与回包分离。真正的模拟副作用记录在独立追加的扣款流水。"""
    def __init__(self,dedup):
        self.dedup=dedup
        self.cache={}
        self.debits=[]
        self.balance=1000000

    def post(self,key,params):
        if self.dedup and key in self.cache:
            old,receipt=self.cache[key]
            if old!=params: raise ValueError("幂等键不允许更换参数")
            return deepcopy(receipt)
        self.balance-=params["amount"]
        self.debits.append((key,params["amount"]))
        receipt={"receipt":len(self.debits),"key":key,"params":deepcopy(params)}
        self.cache[key]=(deepcopy(params),deepcopy(receipt))
        return receipt


class Frame:
    def __init__(self, uid, path, parent, data):
        self.expired, self.pending = False, []
        self.uid, self.path, self.parent = uid, path, parent
        self.active, self.children, self.values, self.resources = True, [], {}, {}
        self.root = parent.root if parent else self
        if parent:
            parent.children.append(self)
            self.values[path + ".input"] = data
        else:
            self.data = data
            self.values["request"] = data
            self.outputs, self.calls, self.retired = [], [], []

    def owner(self, path):
        frame = self
        while frame is not None:
            if frame.path == path:
                return frame
            frame = frame.parent
        raise ValueError("目标不在本次调用链上 " + path)

    def read(self, key):
        frame = self
        while frame is not None:
            if key in frame.values:
                return frame.values[key]
            frame = frame.parent
        if "." in key:
            prefix, field = key.rsplit(".", 1)
            return self.read(prefix)[field]
        raise KeyError(key)


class Machine:
    def __init__(self, graph=GRAPH, dedup=True):
        self.g, self.edges = graph, compile_edges(graph)
        self.ids, self.seq = count(1), count()
        self.now, self.q, self.ready = 0, [], deque()
        self.provider, self.stale = Provider(dedup), 0
        self.rank={k:i for i,k in enumerate(graph['runtime.priority'])}
        self.trace = "--trace" in sys.argv

    def schedule(self, delay, priority, fn, *args):
        heapq.heappush(self.q, (self.now+delay, priority, next(self.seq), fn, args))

    def run(self):
        while self.q:
            self.now, _, _, fn, args = heapq.heappop(self.q)
            fn(*args)
            while self.ready:
                self.dispatch(*self.ready.popleft())

    def job(self, entry, data, **options):
        root = Frame(next(self.ids), "", None, deepcopy(data))
        root.options = options
        self.schedule(0, self.rank['entry'], self.emit, root, entry, root.data)
        return root

    def cancel_at(self, root, delay, event):
        def cancel():
            for frame in list(root.children):
                self.emit(frame, event, {"reason": "cancelled", "request": root.uid})
        self.schedule(delay, self.rank['cancel'], cancel)

    def emit(self, frame, src, val):
        self.ready.append((frame, src, val))

    def resolve(self, frame, val):
        return frame.read(val["ref"]) if isinstance(val, dict) and "ref" in val else val

    def dispatch(self, f, src, value):
        phase = "active"
        if not f.active:
            self.stale += 1
            phase = "expired" if f.expired and f.parent.active else "closed"
            if f.expired and src.startswith(f.path+".A."):
                # 迟到回复到达后，旧轮没有其他请求要等。
                self.detach(f)
            f = f.parent if phase=="expired" else f.root
        if phase=="active":
            f.values[src] = value
        for dest, rule in self.edges[src]:
            if not f.active: break
            if rule.get("phase","active")!=phase: continue
            if "when" in rule and value != rule["when"]:
                continue
            arg = self.resolve(f, rule["value"]) if "value" in rule else value
            if dest.startswith(("view.", "reconcile.")):
                f.root.outputs.append((dest, deepcopy(arg), self.now))
            elif ".end." in dest:
                path, reason = dest.split(".end.")
                owner = f.owner(path)
                domain = self.g[path].get("domains", {}).get(reason)
                if domain and arg not in domain:
                    raise ValueError("未声明的枚举值 " + repr(arg))
                # 单线程事件队列串行裁决。多线程实现需要原子地取得结束权。
                result = deepcopy(arg)
                self.retire(owner,reason in self.g[path].get("expires",()))
                self.emit(owner.parent, path + ".done." + reason, result)
            elif dest.endswith(".start"):
                path = dest[:-6]
                parent = f.owner(path.rpartition(".")[0])
                if "exits" in self.g[path]:
                    child = Frame(next(self.ids), path, parent, arg)
                    self.emit(child, dest, arg)
                else:
                    parent.values[dest] = arg
                    self.operation(parent, path)

    def operation(self, f, path):
        op = self.g[path]["ref"]
        def get(port):
            return self.resolve(f, self.g[path + "." + port])
        if op == "next":
            source = self.g[path+".over"]["ref"]
            owner = f.owner(source.rsplit(".", 1)[0])
            it = owner.values.setdefault(source + ".cursor", iter(get("over")))
            item = next(it, None)
            label = "eof" if item is None else "failed" if isinstance(item, dict) and "fault" in item else "item"
            self.schedule(1, self.rank['work'], self.emit, f, path+"."+label, item)
        elif op == "delay":
            self.schedule(get("ms"),self.rank["work"],self.emit,f,path+".out",f.read(path+".start"))
        elif op == "select":
            self.emit(f, path+".out", get("yes") if get("cond") else get("no"))
        elif op == "less":
            self.emit(f, path+".out", get("a") < get("b"))
        elif op == "int_add":
            self.emit(f, path+".out", get("a") + get("b"))
        elif op in ("mock.charge", "mock.timer"):
            # 模拟外部句柄。回调只根据原调用的身份投递，不复用新一轮的地址。
            opt = f.root.options
            lease = {"path": path, "released": False, "held": False}
            f.resources[path] = lease
            lease["attempt"]=f.uid
            if op == "mock.timer":
                broken = opt.get("timer_error", False)
                self.schedule(0 if broken else get("ms"), self.rank['timer'], self.emit, f,
                              path+(".failed" if broken else ".elapsed"), {"source":"timer"})
                return
            key, params = get("key"), deepcopy(get("params"))
            if not key:
                raise ValueError("缺少业务操作标识")
            i = len(f.root.calls)
            f.root.calls.append((key, params, self.now))
            delay, outcome = opt["replies"][i]
            lease["held"] = i in opt.get("stuck", ())
            lease["isolated"] = i in opt.get("isolated", ())
            # pending409 专指服务商已证实同键操作仍在处理。其他冲突按 failed 处理。
            if outcome=="paid":
                result=self.provider.post(key,params)
                result.update(opt.get("override_receipt",{}))
                if result["key"]!=f.root.data["key"] or result["params"]!=f.root.data["params"]:
                    result={"source":"charge","detail":"unmatched receipt"}
                    outcome="failed"
            else:
                if outcome not in OPS[op][1]: raise ValueError(outcome)
                result={"source":"charge","detail":outcome}
            lease["buffer"]=result
            if delay is not None:
                # 独立的服务商回执，可晚于本地句柄关闭。它只能回到原来的请求。
                self.schedule(delay,self.rank["paid" if outcome=="paid" else "reply"],
                              self.emit,f,path+"."+outcome,deepcopy(result))
        else:
            raise ValueError("未知原语 " + op)

    def retire(self, f, expire=False):
        if not f.active:
            return
        f.active = False
        if self.trace:
            print(self.now, "close", f.path, f.uid)
        for child in list(f.children):
            self.retire(child)
        f.parent.children.remove(f)
        for old in list(f.pending):
            self.detach(old)
        f.values.clear()
        if expire:
            f.expired=True
            f.parent.pending.append(f)
            # 只留下图明确订阅的服务商回执通道，其余资源立即交给清理器。
            keep={name for name in f.resources
                  if any(r.get("phase")=="expired" for _,r in self.edges[name+".paid"])}
            self.release_handles(f,keep)
        else:
            self.release_handles(f,set())

    def detach(self,f):
        f.parent.pending.remove(f)
        f.expired=False
        self.release_handles(f,set())

    def release_handles(self,f,keep):
        for dest, rule in self.edges[f.path+".closed"]:
            path, operation = dest.rsplit(".", 1)
            if path in keep: continue
            lease = f.resources.get(path)
            if lease is None:
                continue
            if operation == "stop":
                f.root.retired.append(lease)
                if not lease["held"]:
                    self.schedule(0, self.rank['cleanup'], self.stopped, lease)
            elif operation == "watch":
                self.schedule(rule["value"], self.rank["watch"], self.watch_expired, lease)
            else:
                raise ValueError(dest)
        f.resources={k:v for k,v in f.resources.items() if k in keep}

    def watch_expired(self, lease):
        if lease["released"]:
            return
        for dest, _ in self.edges[lease["path"]+".watch.expired"]:
            if dest != lease["path"]+".terminate":
                raise ValueError(dest)
            if not lease.get("isolated"):
                lease["quarantined"] = True
                return
            # 仅模拟独立进程的终止，等待外部退出确认。
            lease["terminate_requested"] = self.now
            self.schedule(1, self.rank['cleanup'], self.stopped, lease)

    def stopped(self, lease):
        for dest, _ in self.edges[lease["path"]+".stopped"]:
            if dest != lease["path"]+".release" or lease["released"]:
                raise ValueError("清理目标错误或重复释放")
            lease["released"] = True
            lease["released_at"] = self.now
            # 擦除模拟设备缓冲区，以测试已交给父级的结果是独立值。
            lease.get("buffer", {}).clear()



if __name__=="__main__":
    for plan in ([(4000,"paid")]*3, [(3300,"failed"),(900,"paid")], [(None,"paid")]*3):
        sim=Machine()
        job=sim.job("ui.pay",{"key":"demo","params":{"amount":1200,"currency":"CNY"},
                              "replaySafe":True},replies=plan)
        sim.run()
        print("回包计划",plan,"提交时刻",[v[2] for v in job.calls])
        print("输出",job.outputs,"模拟扣款流水",sim.provider.debits)
