"""Independent composite oracle. Execute one authored source graph, never a Python evaluator.

Cooperative graph spawn and OS-thread TaskGroup are separately identified.
The durable graph consumes completed result values through a serialized handoff;
it does not checkpoint suspended live closures/stacks.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import threading
import time

from runtime.checker import check
from runtime.engine import Engine
from runtime.versioning import VersionStore
from runtime.concurrency import CellStore,TaskGroup
from runtime.durability import DurableRuntime
from examples.payment_provider import PaymentService
from examples.payment_graph import request

ROOT=Path(__file__).resolve().parents[1]
DELTA=["defs","Delta","body",0,"value","args",1,"value"]


def source():
    return json.loads((ROOT/"examples/integrated_vr.json").read_text())


def expect(task_id,initial,delta):
    n=task_id%5
    return {"id":task_id,"retried":task_id%97==0,"value":initial+n*(n+1)//2+delta}


def args(ids,base,counter,workers=8,pending=6000,cancel_mod=0,append_event=False):
    return {"ids":list(ids),"initial":base,"counter":counter,"workers":workers,"pending":pending,
            "cancel_mod":cancel_mod,"append_event":append_event}


def graph_wave(n):
    begin=time.perf_counter()
    store=VersionStore(source(),validator=check)
    cells=CellStore();cells.create("count",0)
    vm=Engine(store,cells=cells,budget=20_000_000)
    old_version=store.current
    half=n//2
    old_ids=list(range(half));new_ids=list(range(half,n))
    rng=random.Random(41)
    extra_old=list(range(n,n+17));extra_new=list(range(n+17,n+31))
    rng.shuffle(extra_old);rng.shuffle(extra_new)
    # Both roots generate tasks from runtime lists; the second list arrives as
    # an actual posted event while the producer graph is still active.
    old=vm.submit("Wave",args(old_ids,10,"count",pending=half+32,cancel_mod=137,append_event=True))
    vm.post(old,"append",extra_old,delay=1)
    vm.run(max_steps=65)
    assert vm.result(old)["status"] not in ("returned","cancelled","error")
    new_version=store.bind(DELTA,2,expected_version=old_version)
    new=vm.submit("Wave",args(new_ids,100,"count",pending=n-half+32,cancel_mod=137,append_event=True))
    vm.post(new,"append",extra_new,delay=1)
    run_result=vm.run()
    total_commits=0; returned=0; cancelled=0; retries=0; returned_ids=set()
    for ctx,ids,base,delta,version in ((old,old_ids+extra_old,10,1,old_version),
                                       (new,new_ids+extra_new,100,2,new_version)):
        row=vm.result(ctx)
        assert row["status"]=="returned",row
        assert row["version"]==version
        assert len(row["value"])==len(ids),(len(row["value"]),len(ids))
        for task_id,out in zip(ids,row["value"]):
            assert out["version"]==version,(task_id,out)
            commits=out["commits"]
            assert len(commits)<=1 and all(c["committed"] for c in commits),out
            total_commits+=len(commits)
            if out["status"]=="returned":
                assert out["value"]==expect(task_id,base,delta),(task_id,out,expect(task_id,base,delta))
                assert task_id not in returned_ids
                returned_ids.add(task_id);returned+=1;retries+=out["value"]["retried"]
                assert len(commits)==1
            else:
                assert out["status"]=="cancelled" and task_id%137==0,out
                cancelled+=1
    assert returned+cancelled==n+31
    assert total_commits==cells.read("count"),(total_commits,cells.read("count"))
    assert run_result["active"]==run_result["scheduled"]==0
    assert vm.metrics["spawns"]==n+31
    heap_before=vm.heap.stats()
    for ctx in list(vm.outcomes):vm.release_result(ctx)
    reclaimed=vm.collect()
    assert reclaimed["live"]==0 and vm.heap.stats()["roots"]==0,reclaimed
    assert reclaimed["versions"]["live"]==1 and store.current==new_version
    return {"registered":n+31,"returned":returned,"cancelled":cancelled,"commits":total_commits,
            "retry_waits":retries,"versions":[old_version,new_version],"actual_spawn_graph":True,
            "scheduler":"cooperative Engine","heap_before":heap_before,"collected":reclaimed,
            "execution":run_result,"metrics":vm.metrics,"seconds":time.perf_counter()-begin}


def threaded(n, workers=8):
    begin=time.perf_counter()
    store=VersionStore(source(),validator=check)
    cells=CellStore();cells.create("count",0)
    owner=Engine(store,cells=cells)
    old_version=store.current
    old_closure=owner.call("MakeWork",{"initial":10},version=old_version)
    half=n//2
    extra=37
    old_ids=list(range(half))+list(range(n,n+extra//2))
    new_ids=list(range(half,n))+list(range(n+extra//2,n+extra))
    all_ids=old_ids+new_ids
    cancel_ids=set(random.Random(20261228).sample(all_ids,max(1,len(all_ids)//67)))
    versions={i:old_version for i in old_ids}
    group=TaskGroup(workers,max_pending=128)
    gate=threading.Event();started=threading.Event()
    local=threading.local();engines=[];errors=[];lock=threading.Lock()

    def callback(worker,task_id,version):
        def execute(token):
            engine=getattr(local,"engine",None)
            if engine is None:
                engine=Engine(store,heap=owner.heap,cells=cells,budget=20_000_000)
                local.engine=engine
                with lock:engines.append(engine)
            ctx=engine.submit("Worker",{"f":worker,"id":task_id,"counter":"count"},version=version,token=token)
            if not gate.is_set():
                # There is a real, already admitted context pinned to old
                # source before the version publication. Do not merely hold a
                # queued callback that will secretly select the new version.
                engine.run(max_steps=6);started.set()
                if not gate.wait(60):raise RuntimeError("hot edit gate timed out")
            if task_id%19==0:time.sleep((task_id%7)*0.00004)
            engine.run()
            result=engine.result(ctx)
            assert not engine.contexts
            for cid in list(engine.outcomes):engine.release_result(cid)
            if result["status"]!="returned":
                token.check()
                raise RuntimeError(str(result))
            assert result["version"]==version
            return result
        return execute

    def produce(lease, ids, worker, version):
        try:
            for i in ids:
                lease.add(callback(worker,i,version),task_id=i,version=version,timeout=120)
                if i in cancel_ids:group.cancel(i)
        except BaseException as exc:
            with lock:errors.append(repr(exc))

    with group.producer() as first,group.producer() as second:
        a=threading.Thread(target=produce,args=(first,old_ids,old_closure,old_version))
        a.start()
        try:
            assert started.wait(60),"no real old-version worker started"
            new_version=store.bind(DELTA,2,expected_version=old_version)
            new_closure=owner.call("MakeWork",{"initial":100},version=new_version)
            # Calling a retained old closure even via the newest host root
            # must use the old closure's captured version when it recurses.
            assert owner.call(old_closure,{"n":0},version=new_version)==11
            assert owner.call(new_closure,{"n":0},version=new_version)==102
            versions.update({i:new_version for i in new_ids})
            b=threading.Thread(target=produce,args=(second,new_ids,new_closure,new_version));b.start()
            group.close()  # reserved producers still admit dynamically
        finally:
            gate.set()
        a.join(180);b.join(180)
        assert not a.is_alive() and not b.is_alive()
    group.close()
    r=group.join(240)
    assert not errors,errors
    assert r.registered==n+extra,r.registered
    assert len(r.threads)>=min(2,workers)
    assert r.max_pending<=128
    good=[];commits=0;cancelled_after_commit=0;retry_count=0
    for task_id,out in r.outcomes.items():
        assert out.version==versions[task_id]
        assert out.commits in (0,1)
        commits+=out.commits
        if out.state=="succeeded":
            result=out.value;version=versions[task_id]
            delta=1 if version==old_version else 2
            base=10 if version==old_version else 100
            assert result["version"]==version
            assert result["value"]==expect(task_id,base,delta),(task_id,result)
            assert len(result["commits"])==out.commits==1
            good.append(result["value"]["value"]);retry_count+=result["value"]["retried"]
        else:
            assert out.state=="cancelled" and task_id in cancel_ids,(task_id,out)
            cancelled_after_commit+=out.commits
    assert cells.read("count")==commits,(cells.read("count"),commits)
    assert commits==len(good)+cancelled_after_commit
    assert len(r.outcomes)==len(set(all_ids))
    assert all(not engine.contexts for engine in engines)
    before=owner.heap.stats()
    for cid in list(owner.outcomes):owner.release_result(cid)
    after=owner.collect()
    assert after["live"]==0 and owner.heap.stats()["roots"]==0,after
    assert after["versions"]["live"]==1
    stats={"registered":r.registered,"counts":r.counts,"actual_worker_threads":len(r.threads),
           "max_active":r.max_active,"max_pending":r.max_pending,"commits":commits,
           "cancelled_after_commit":cancelled_after_commit,"retry_waits_returned":retry_count,
           "versions":[old_version,new_version],"random_cancel_requests":len(cancel_ids),
           "heap_before":before,"collected":after,"seconds":time.perf_counter()-begin,
           "sum_returned":sum(good),"returned":len(good),
           "engine_metrics":{key:sum(e.metrics[key] for e in engines) for key in engines[0].metrics}}
    return stats,store,good


def durable_handoff(store, values):
    # A real durable workflow in the same graph consumes completed values.
    # The process exits after the external service executes, before local
    # outbox acknowledgement; restart must not repeat the external debit or
    # the compute.total publication.
    begin=time.perf_counter()
    with tempfile.TemporaryDirectory() as directory:
        p=Path(directory);journal=p/"journal.db";provider=p/"provider.db"
        service=PaymentService(provider)
        service.plan("composite",[(4000,"paid")]*3)
        version=None
        with DurableRuntime(journal,service,budget=2_000_000) as runtime:
            version=runtime.publish(store)
            runtime.start("composite",dict(request("composite"),computed_values=values),version=version)
        process=subprocess.run([sys.executable,"-c",
            "import os,sys\nfrom runtime.durability import DurableRuntime\nfrom examples.payment_provider import PaymentService\ns=PaymentService(sys.argv[2])\ndef fail(point):\n if point=='after_external_submit': os._exit(73)\nwith DurableRuntime(sys.argv[1],s,fault=fail,budget=2000000) as r:r.run_until(5000)",
            str(journal),str(provider)],cwd=ROOT,capture_output=True,text=True,timeout=120)
        assert process.returncode==73,(process.returncode,process.stdout,process.stderr)
        with DurableRuntime(journal,service,budget=2_000_000) as runtime:
            runtime.run_until(15000)
            outputs=runtime.outputs("composite")
            computed=[e for e in outputs if e["name"]=="compute.total"]
            assert len(computed)==1 and computed[0]["value"]==sum(values),(computed,sum(values))
            front=[e for e in outputs if e["name"].startswith("view.")]
            assert len(front)==1 and front[0]["name"]=="view.paid" and front[0]["time"]==4000
            assert len(service.debits())==1 and service.balance==998800
            assert all(c["phase"]=="Closed" for c in runtime.contexts("composite"))
            assert runtime.operations("composite")[0]["status"]=="confirmed"
            return {"process_exit":process.returncode,"graph_version":version,"values":len(values),
                    "sum":computed[0]["value"],"front":front[0],"debits":len(service.debits()),
                    "requests":len(service.requests()),"balance":service.balance,
                    "closed_contexts":len(runtime.contexts("composite")),
                    "checkpoint":"completed graph values + journal/outbox; not live VM frame",
                    "seconds":time.perf_counter()-begin}


def _source_manifest():
    return {str(path.relative_to(ROOT)):sha256(path.read_bytes()).hexdigest()
            for path in sorted((ROOT/"runtime").glob("*.py"))}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--tasks",type=int,default=10000)
    p.add_argument("--workers",type=int,default=8);p.add_argument("--output",required=True)
    a=p.parse_args();assert a.tasks>=20
    output=Path(a.output)
    if output.exists():raise ValueError("choose a new evidence output path")
    manifest=_source_manifest()
    result={"completed":False,"tasks_requested":a.tasks,"workers_requested":a.workers,
            "source_files":manifest,"program_sha256":sha256((ROOT/"examples/integrated_vr.json").read_bytes()).hexdigest(),
            "qualification":"Combined graph/runtime with explicit completed-value durable handoff; no in-flight heap/thread checkpoint claimed."}
    def save():
        # Preserve completed stages even if a later stage fails.
        output.write_text(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    save()
    stage="graph_wave"
    try:
        result[stage]=graph_wave(a.tasks);save()
        print(stage,json.dumps(result[stage],sort_keys=True),flush=True)
        stage="threaded"
        result[stage],store,values=threaded(a.tasks,a.workers);save()
        print(stage,json.dumps(result[stage],sort_keys=True),flush=True)
        stage="durable_handoff"
        result[stage]=durable_handoff(store,values);save()
        print(stage,json.dumps(result[stage],sort_keys=True),flush=True)
        result["runtime_files_changed_during_run"]=_source_manifest()!=manifest
        result["completed"]=True;save()
    except BaseException as error:
        result["failure"]={"stage":stage,"type":type(error).__name__,"message":str(error)}
        result["runtime_files_changed_during_run"]=_source_manifest()!=manifest
        save();raise

if __name__=="__main__":main()
