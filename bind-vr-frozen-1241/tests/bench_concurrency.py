"""Reproducible component benchmark; run from Bind VR root with PYTHONPATH=."""
import argparse
import json
import random
import resource
import time
import tracemalloc

from runtime.concurrency import CellStore, TaskGroup


def percentile(values, p):
    if not values:
        return 0
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int((len(ordered) - 1) * p))] / 1_000_000


def dynamic(size, workers):
    tracemalloc.start()
    start = time.perf_counter()
    group = TaskGroup(workers, max_pending=256)
    # A reservation remains open after sealing, so registration and settling
    # overlap while the eventual item count is determined by this runtime input.
    with group.producer() as source:
        group.close()
        for i in range(size):
            submitted = time.perf_counter_ns()
            def item(token, i=i, submitted=submitted):
                return i * 2, time.perf_counter_ns() - submitted
            source.add(item, task_id=i, version='dynamic-v1')
    report = group.join(300)
    elapsed = time.perf_counter() - start
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert report.registered == size and report.counts.get('succeeded', 0) == size
    assert all(result.state == 'succeeded' and result.value[0] == 2 * key and result.version == 'dynamic-v1'
               for key, result in report.outcomes.items())
    latencies = [o.value[1] for o in report.outcomes.values()]
    return {'kind':'dynamic', 'size':size, 'workers':workers, 'seconds':elapsed,
            'throughput_tasks_s':size / elapsed, 'threads':len(report.threads),
            'peak_active':report.max_active, 'peak_queued':report.max_pending,
            'queue_latency_p50_ms':percentile(latencies,.5), 'queue_latency_p95_ms':percentile(latencies,.95),
            'tracemalloc_peak_bytes':peak, 'tracemalloc_live_bytes_at_report':current,
            'process_maxrss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            'counts':report.counts, 'sum':sum(o.value[0] for o in report.outcomes.values())}


def updates(size, workers, cancel=False):
    store = CellStore(); store.create('counter',0)
    group = TaskGroup(workers, max_pending=256)
    rng = random.Random(632)
    canceled = set(rng.sample(range(size),size*3//10)) if cancel else set()
    order = list(range(size)); rng.shuffle(order)
    start = time.perf_counter()
    for i in order:
        submitted = time.perf_counter_ns()
        def job(token, i=i, submitted=submitted):
            def body(tx):
                x = tx.read('counter')
                if i % 17 == 0: time.sleep(0.00005)  # test-only delay outside cell locks
                tx.write('counter',x+1)
                return x+1
            receipt = store.transaction(body,token=token)
            return receipt, time.perf_counter_ns() - submitted
        group.add(job,task_id=i,version='counter-v1')
        if i in canceled: group.cancel(i)
    group.close(); report=group.join(300)
    elapsed=time.perf_counter()-start
    successes=[o.value for o in report.outcomes.values() if o.state=='succeeded']
    count=sum(o.commits for o in report.outcomes.values())
    assert count==store.read('counter')==len(successes)
    assert set(r.writes['counter'] for r,_ in successes)==set(range(1,count+1))
    assert not report.counts.get('failed',0)
    if not cancel: assert count==size
    latencies=[latency for _,latency in successes]
    return {'kind':'counter_cancel' if cancel else 'counter','size':size,'workers':workers,
            'seconds':elapsed,'throughput_tasks_s':size/elapsed,'threads':len(report.threads),
            'peak_active':report.max_active,'peak_queued':report.max_pending,'counts':report.counts,
            'commits':count,'actual_counter':store.read('counter'),'attempts_successes':sum(r.attempts for r,_ in successes),
            'completion_latency_p50_ms':percentile(latencies,.5),'completion_latency_p95_ms':percentile(latencies,.95),
            'process_maxrss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}


def blocking(size,workers):
    group=TaskGroup(workers,max_pending=64)
    start=time.perf_counter()
    for i in range(size):
        def job(token):
            time.sleep(.002) # deliberate cooperative I/O-like wait, not CPU workload
            return 1
        group.add(job)
    group.close(); report=group.join(30)
    elapsed=time.perf_counter()-start
    assert report.counts.get('succeeded')==size
    return {'kind':'blocking_wait','size':size,'workers':workers,'seconds':elapsed,
            'throughput_tasks_s':size/elapsed,'threads':len(report.threads),'peak_active':report.max_active}


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('kind',choices=('dynamic','counter','counter_cancel','blocking_wait'))
    ap.add_argument('size',type=int);ap.add_argument('workers',type=int);a=ap.parse_args()
    if a.kind=='dynamic': out=dynamic(a.size,a.workers)
    elif a.kind=='blocking_wait': out=blocking(a.size,a.workers)
    else: out=updates(a.size,a.workers,a.kind=='counter_cancel')
    print(json.dumps(out,sort_keys=True))
