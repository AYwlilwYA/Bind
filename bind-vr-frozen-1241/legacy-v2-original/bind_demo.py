"""Python 3.10+  离线事件模拟。与 bind.json 放在同一目录，运行 python3 bind_demo.py。
只解释示例用到的绑定。没有网络、支付 SDK 或操作系统级终止。时间单位为虚拟毫秒。
--trace 显示上下文编号。模拟中同一时刻按取消、定时器、外部结果排序。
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


GRAPH = json.loads(Path(__file__).with_name("bind.json").read_text(encoding="utf8"),
                   object_pairs_hook=unique)
OPS = {"mock.charge": ("paid", "declined", "failed"),
       "mock.timer": ("elapsed", "failed"), "next": ("item", "eof", "failed"),
       "less": ("out",), "int_add": ("out",), "select": ("out",)}


def compile_edges(graph):
    """检查已声明的出口、枚举匹配及示例中外部操作的故障路径。"""
    scopes = {k: v for k, v in graph.items() if isinstance(v, dict) and "exits" in v}
    edges = defaultdict(list)
    for key, rule in graph.items():
        dest = key.split("#")[0]
        if not isinstance(rule, dict) or "ref" not in rule:
            continue
        if ".end." in dest:
            owner, label = dest.split(".end.")
            if owner not in scopes or label not in scopes[owner]["exits"]:
                raise ValueError("未声明的结束原因 " + dest)
        if (dest.endswith((".start", ".stop", ".release", ".watch", ".terminate")) or ".end." in dest
                or dest.startswith(("view.", "reconcile."))):
            edges[rule["ref"]].append((dest, rule))
    def require(port, domain=None):
        rules = [r for _, r in edges[port]]
        if any("when" not in r for r in rules):
            return
        if domain and all(any(r["when"] == x for r in rules) for x in domain):
            return
        raise ValueError("未覆盖的出口 " + port)
    for name, spec in scopes.items():
        for label in spec["exits"]:
            require(name + ".done." + label, spec.get("domains", {}).get(label))
    for name, rule in graph.items():
        op = rule.get("ref") if isinstance(rule, dict) else None
        for label in OPS.get(op, ()):
            require(name + "." + label, [True, False] if op == "less" else None)
        if op in ("mock.timer", "mock.charge"):
            require(name + ".stopped")
    return edges


class Frame:
    def __init__(self, uid, path, parent, data):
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
    def __init__(self, graph=GRAPH):
        self.g, self.edges = graph, compile_edges(graph)
        self.ids, self.seq = count(1), count()
        self.now, self.q, self.ready = 0, [], deque()
        self.ledger, self.stale = {}, 0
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
        self.schedule(0, 2, self.emit, root, entry, root.data)
        return root

    def cancel_at(self, root, delay, event):
        def cancel():
            for frame in list(root.children):
                self.emit(frame, event, {"reason": "cancelled", "request": root.uid})
        self.schedule(delay, 0, cancel)

    def emit(self, frame, src, val):
        self.ready.append((frame, src, val))

    def resolve(self, frame, val):
        return frame.read(val["ref"]) if isinstance(val, dict) and "ref" in val else val

    def dispatch(self, f, src, value):
        if not f.active:
            self.stale += 1
            return
        f.values[src] = value
        for dest, rule in self.edges[src]:
            if not f.active:
                break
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
                self.retire(owner)
                self.emit(owner.parent, path + ".done." + reason, result)
            elif dest.endswith(".start"):
                path = dest[:-6]
                parent = f.owner(path.rpartition(".")[0])
                if "exits" in self.g[path]:
                    child = Frame(next(self.ids), path, parent, arg)
                    self.emit(child, dest, arg)
                else:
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
            self.schedule(1, 2, self.emit, f, path+"."+label, item)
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
            if op == "mock.timer":
                broken = opt.get("timer_error", False)
                self.schedule(0 if broken else get("ms"), 1, self.emit, f,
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
            # 远端可在收到请求后就已成功，回复可迟到或丢失。
            if outcome == "paid":
                old, receipt = self.ledger.setdefault(key, (params, len(self.ledger)+1))
                if old != params:
                    raise ValueError("同一键的参数不一致")
                result = {"receipt": receipt, "key": key}
            else:
                result = {"source":"charge", "detail":outcome}
            lease["buffer"] = result
            if delay is not None:
                self.schedule(delay, 2, self.emit, f, path+"."+outcome, result)
        else:
            raise ValueError("未知原语 " + op)

    def retire(self, f):
        if not f.active:
            return
        f.active = False
        if self.trace:
            print(self.now, "close", f.path, f.uid)
        for child in list(f.children):
            self.retire(child)
        f.parent.children.remove(f)
        # 资源监督器独立于已关闭的业务帧。每个句柄独立确认，无全局等待。
        for dest, rule in self.edges[f.path+".closed"]:
            path, operation = dest.rsplit(".", 1)
            lease = f.resources.get(path)
            if lease is None:
                continue
            if operation == "stop":
                f.root.retired.append(lease)
                if not lease["held"]:
                    self.schedule(0, 3, self.stopped, lease)
            elif operation == "watch":
                self.schedule(rule["value"], 4, self.watch_expired, lease)
            else:
                raise ValueError(dest)
        f.values.clear()
        f.resources.clear()

    def watch_expired(self, lease):
        if lease["released"]:
            return
        for dest, _ in self.edges[lease["path"]+".watch.expired"]:
            if dest != lease["path"]+".terminate":
                raise ValueError(dest)
            if not lease.get("isolated"):
                lease["quarantined"] = True
                return
            # 仅模拟属于此任务的独立进程。请求终止后仍需等待退出确认。
            lease["terminate_requested"] = self.now
            self.schedule(1, 3, self.stopped, lease)

    def stopped(self, lease):
        for dest, _ in self.edges[lease["path"]+".stopped"]:
            if dest != lease["path"]+".release" or lease["released"]:
                raise ValueError("清理目标错误或重复释放")
            lease["released"] = True
            lease["released_at"] = self.now
            # 擦除模拟设备缓冲区，以测试已交给父级的结果是独立值。
            lease.get("buffer", {}).clear()


def check():
    total = 0
    def passed(name):
        nonlocal total
        total += 1
        print("OK", name)
    def view(job):
        items = [x for x in job.outputs if x[0].startswith("view.")]
        assert len(items) == 1 and not job.children, (job.outputs, job.children)
        return items[0]
    def order(key, safe=True):
        return {"key":key,"params":{"amount":1200,"currency":"CNY"},"replaySafe":safe}
    m = Machine()
    good = m.job("ui.scan", [["more","skip",{"fault":"unreachable"}],[],["more","found"],{"fault":"unreachable"}])
    bad = m.job("ui.scan", [["more",{"fault":"read failed"}],["found"]])
    empty = m.job("ui.scan", [[],["more"]])
    cancelled = m.job("ui.scan", [["more","found"]])
    m.cancel_at(cancelled, 2, "ui.stopScan")
    m.run()
    assert view(good)[:2] == ("view.scanResult","found")
    passed("return / 跳出内层 / 跳出外层，跳过的错误没有执行")
    assert view(bad)[:2] == ("view.scanError",{"fault":"read failed"})
    passed("错误逐层传播，保留原值")
    assert view(empty)[:2] == ("view.scanResult","not-found")
    passed("正常遍历到末尾")
    assert view(cancelled)[0] == "view.scanCancelled" and m.stale
    passed("四个调用并发，取消只命中其中一个")
    m = Machine()
    slow = m.job("ui.pay", order("o1"), replies=[(3300,"paid"),(900,"paid")])
    lost = m.job("ui.pay", order("o2"), replies=[(None,"paid")]*3)
    unsafe = m.job("ui.pay", order("o3", False), replies=[(None,"paid")])
    declined = m.job("ui.pay", order("o4"), replies=[(10,"declined")])
    broken = m.job("ui.pay", order("o5"), replies=[(20,"failed")])
    broken_timer = m.job("ui.pay", order("o6"), replies=[(800,"paid")], timer_error=True)
    stuck = m.job("ui.pay", order("o7"), replies=[(None,"paid"),(100,"paid")], stuck=[0])
    race = m.job("ui.pay", order("o8"), replies=[(3000,"paid")])
    isolated = m.job("ui.pay", order("o10"), replies=[(None,"paid"),(100,"paid")],
                     stuck=[0], isolated=[0])
    m.cancel_at(race, 3000, "ui.stopPay")
    deadline = m.job("ui.pay", order("o9"), replies=[(3000,"paid"),(4,"paid")])
    m.run()
    assert view(slow)[0] == "view.paid" and view(slow)[2] == 3900
    assert view(slow)[1]["key"] == "o1" and all(x["released"] for x in slow.retired)
    assert all(x.get("buffer") == {} for x in slow.retired if "buffer" in x)
    passed("迟到的成功不能命中新一轮，回收后回执仍可读")
    assert len(lost.calls) == 3 and view(lost) == ("view.unknown",{"reason":"timeout"},9000)
    assert len(set((key,json.dumps(params)) for key,params,_ in lost.calls)) == 1
    assert [k for k in m.ledger if k=="o2"] == ["o2"] and len(lost.outputs)==2
    passed("三次均无回执，9 秒后结果未知，模拟账本同一键只有一项")
    assert len(unsafe.calls)==1 and view(unsafe)[0]=="view.unknown"
    passed("无安全重放保证时只提交一次")
    assert len(declined.calls)==1 and view(declined)[0]=="view.declined"
    passed("明确拒付不重试")
    assert view(broken)[1]["source"]=="charge" and view(broken)[0]=="view.unknown"
    assert view(broken_timer)[1]["source"]=="timer" and view(broken_timer)[0]=="view.unknown"
    passed("A 和 B 分别故障，走未知结果并保留错误来源")
    assert view(stuck)[0]=="view.paid"
    assert [x["path"] for x in stuck.retired if not x["released"]]==["pay.attempt.A"]
    assert any(x.get("quarantined") for x in stuck.retired)
    assert any(x["path"].endswith(".B") and x["released_at"] == 3000 for x in stuck.retired)
    passed("首轮 A 卡死只隔离自己的资源，不阻塞 B 或重试")
    worker = next(x for x in isolated.retired if x.get("isolated"))
    assert view(isolated)[2] == 3100 and worker["terminate_requested"] == 8000
    assert worker["released_at"] == 8001
    passed("独立进程模拟：超时后等待清理宽限期，收到退出确认才释放")
    assert ("reconcile.unknown","o2",9000) in lost.outputs
    assert ("reconcile.cancelled","o8",3000) in race.outputs
    passed("未知与取消均向父级交出原操作键供对账")
    assert view(race)[0]=="view.cancelled" and len(race.calls)==1 and "o8" in m.ledger
    passed("取消、成功、超时同刻，只发布一次取消，远端仍可能已扣款")
    assert view(deadline)[2]==3004 and len(deadline.calls)==2
    passed("同刻超时优先，旧轮成功不串入新轮")
    for wire in ("scan.outer.inner.end.error", "pay.attempt.end.error#A",
                 "pay.attempt.end.error#B", "scan.outer.end.ok#hit"):
        invalid = dict(GRAPH)
        del invalid[wire]
        try:
            compile_edges(invalid)
        except ValueError as ex:
            assert "未覆盖" in str(ex)
        else:
            raise AssertionError("未拒绝漏接 " + wire)
    passed("静态检查拒绝四个分别漏接的图")
    print(f"{total} 组验证通过")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("请使用普通模式运行，保留断言")
    check()
