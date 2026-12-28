"""在离线虚拟时钟中运行两张图和变异测试，无第三方依赖。"""
import random
from copy import deepcopy
from bind_v2 import Machine, compile_edges, GRAPH
import bind_closures as fn

def view(job):
    out=[x for x in job.outputs if x[0].startswith("view.")]
    assert len(out)==1 and not job.children,job.outputs
    return out[0]

def order(k="o",safe=True):
    return {"key":k,"params":{"amount":1200,"currency":"CNY"},"replaySafe":safe}

def pay(graph,plan,safe=True,stop=None,dedup=True,**opt):
    m=Machine(graph,dedup=dedup)
    j=m.job("ui.pay",order(safe=safe),replies=plan,**opt)
    if stop is not None: m.cancel_at(j,stop,"ui.stopPay")
    m.run()
    return m,j,view(j)

def core(g):
    m=Machine(g)
    s=m.job("ui.scan",[["more","skip",{"fault":"bad"}],[],["more","found"],{"fault":"bad"}])
    e=m.job("ui.scan",[["more",{"fault":"read failed"}]])
    u=m.job("ui.scan",[[],["more"]])
    x=m.job("ui.scan",[["more","found"]])
    m.cancel_at(x,2,"ui.stopScan")
    m.run()
    assert view(s)[:2]==("view.scanResult","found")
    assert view(e)[:2]==("view.scanError",{"fault":"read failed"})
    assert view(u)[:2]==("view.scanResult","not-found")
    assert view(x)[0]=="view.scanCancelled"
    m,j,res=pay(g,[(4000,"paid")]*3)
    assert res[0]=="view.paid" and res[2]==4000 and len(j.calls)==2
    assert res[1]["receipt"]==1 and all(x["released"] for x in j.retired)
    assert all(not x.get("buffer") for x in j.retired)
    assert any(x[0]=="reconcile.late" and x[2]==7000 for x in j.outputs)
    for out in ("failed","network","pending409","declined"):
        _,j,res=pay(g,[(3300,out),(900,"paid")])
        assert len(j.calls)==2 and res[0]=="view.paid" and res[2]==3900
    m,j,res=pay(g,[(None,"paid")]*3)
    assert res[0]=="view.unknown" and res[2]==9000 and len(j.calls)==3
    assert all(c[:2]==j.calls[0][:2] for c in j.calls)
    assert m.provider.debits==[("o",1200)] and m.provider.balance==998800
    assert ("reconcile.unknown","o",9000) in j.outputs
    _,j,res=pay(g,[(None,"paid")],safe=False)
    assert len(j.calls)==1 and res[0]=="view.unknown"
    _,j,res=pay(g,[(10,"declined")])
    assert len(j.calls)==1 and res[0]=="view.declined"
    for plan,params,cause in [([(20,"failed")],{},"charge"), ([(800,"paid")],{"timer_error":True},"timer")]:
        _,j,res=pay(g,plan,**params)
        assert res[0]=="view.unknown" and res[1]["source"]==cause
    _,j,res=pay(g,[(100,"network"),(200,"pending409"),(20,"paid")])
    assert [c[2] for c in j.calls]==[0,350,800] and res[0]=="view.paid" and res[2]==820
    _,j,res=pay(g,[(1,"pending409")],safe=False)
    assert len(j.calls)==1 and res[0]=="view.unknown"
    _,j,res=pay(g,[(None,"paid"),(100,"paid")],stuck=[0])
    assert res[0]=="view.paid" and res[2]==3100
    assert [x["path"] for x in j.retired if not x["released"]]==["pay.attempt.A"]
    assert any(x.get("quarantined") for x in j.retired)
    assert any(x["path"].endswith(".B") and x["released_at"]==3000 for x in j.retired)
    _,j,res=pay(g,[(None,"paid"),(100,"paid")],stuck=[0],isolated=[0])
    w=next(x for x in j.retired if x.get("isolated"))
    assert res[2]==3100 and w["terminate_requested"]==8100 and w["released_at"]==8101
    _,j,res=pay(g,[(3000,"paid")],stop=3000)
    assert res[0]=="view.cancelled" and len(j.calls)==1
    assert ("reconcile.cancelled","o",3000) in j.outputs and any(x[0]=="reconcile.late" for x in j.outputs)
    _,j,res=pay(g,[(3000,"paid")])
    assert res[0]=="view.paid" and res[2]==3000 and len(j.calls)==1
    _,j,res=pay(g,[(4000,"paid"),(900,"paid")],stop=3200)
    assert res[0]=="view.cancelled" and res[2]==3200
    _,j,res=pay(g,[(None,"paid"),(None,"paid"),(5000,"paid")])
    assert res[0]=="view.unknown" and res[2]==9000
    assert any(k=="reconcile.late" and t==11000 for k,_,t in j.outputs)
    _,j,res=pay(g,[(4000,"paid"),(1110,"paid")],override_receipt={"key":"different"})
    assert res[0]=="view.unknown" and res[2]==4110
    # 两条请求在同一个调度器里交错。旧轮只把回执送回自己的根。
    m=Machine(g)
    a=m.job("ui.pay",order("a"),replies=[(4000,"paid"),(None,"paid")])
    b=m.job("ui.pay",order("b"),replies=[(None,"paid"),(1600,"paid")])
    m.run()
    assert (view(a)[1]["key"],view(a)[2])==("a",4000)
    assert (view(b)[1]["key"],view(b)[2])==("b",4600)

def mutations():
    # 原图碰到错误向上转交。只改接线，用普通处理节点恢复并返回替代值。
    g=deepcopy(GRAPH)
    del g["scan.end.error"]
    g.update({"scan.catch":{"ref":"select"},"scan.catch.start":{"ref":"scan.outer.done.error"},
              "scan.catch.cond":True,"scan.catch.yes":"from-handler","scan.catch.no":"unused",
              "scan.end.ok#caught":{"ref":"scan.catch.out"}})
    m=Machine(g)
    bad=m.job("ui.scan",[[{"fault":"bad cell"}]])
    ok=m.job("ui.scan",[["found"]])
    m.run()
    assert view(bad)[:2]==("view.scanResult","from-handler") and view(ok)[1]=="found"
    print("catch：仅改图，错误进入处理函数、正常成功仍走原路径")
    g=deepcopy(GRAPH)
    g["pay.limit.yes"]=2
    _,j,res=pay(g,[(None,"paid")]*3)
    assert len(j.calls)==2 and res[2]==6000
    del g["pay.end.paid#late"]
    _,j,res=pay(g,[(4000,"paid")]*2)
    assert res[0]=="view.unknown" and res[2]==6000
    print("变异：上限 2 只发两次，删除迟到成功线会回到结果未知")
    g=deepcopy(GRAPH)
    g["runtime.priority"]=["entry","paid","cancel","timer","reply","work","cleanup","watch"]
    assert pay(g,[(3000,"paid")],stop=3000)[2][0]=="view.paid"
    print("变异：只改图中的同刻优先级，取消与成功的裁决随之反转")
    g=deepcopy(GRAPH)
    g["pay.backoff.ms"]=500
    assert pay(g,[(1,"network"),(2,"paid")])[2][2]==503
    m,j,_=pay(GRAPH,[(None,"paid")]*3,dedup=False)
    assert len(m.provider.debits)==3 and m.provider.balance==996400
    print("幂等负对照：关掉模拟服务商去重，独立扣款流水 1 → 3，余额 998800 → 996400")
    broken=[]
    for key in ("scan.outer.inner.end.error","scan.outer.end.ok#hit","pay.attempt.end.error#A",
                "pay.attempt.end.error#B","pay.attempt.B.start","pay.end.cancelled","scan.end.cancelled",
                "pay.attempt.A.stop","pay.attempt.B.release","pay.attempt.start#first","pay.check.b"):
        g=deepcopy(GRAPH)
        del g[key]
        broken.append(g)
    for key,src in (("pay.attempt.B.strat","pay.attempt.start"),("pay.attempt.B.start","foo"),
                    ("pay.end.unknown#bad","pay.attempt.A.failed")):
        g=deepcopy(GRAPH)
        g[key]={"ref":src}
        if key.endswith("#bad"): g[key]["phase"]="expired"
        broken.append(g)
    for g in broken:
        try: compile_edges(g)
        except ValueError: pass
        else: raise AssertionError("漏检 "+str(g))
    print("静态检查：拒绝",len(broken),"张有意破坏的图")

if __name__=="__main__":
    if not __debug__: raise RuntimeError("请保留 Python 断言")
    core(GRAPH)
    mutations()
    fn.check()
    rng=random.Random(20261228)
    for _ in range(200):
        pairs=list(GRAPH.items())
        rng.shuffle(pairs)
        core(dict(pairs))
        pairs=list(fn.GRAPH.items())
        rng.shuffle(pairs)
        assert fn.VM(dict(pairs)).call("Demo")=={"before":16,"after":26}
    print("两张图各随机重排 200 次，核心场景全部通过")
