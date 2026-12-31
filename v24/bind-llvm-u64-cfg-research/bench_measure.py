"""Independent checksum+tick oracle and 5 interleaved whole-process samples; not a general benchmark."""
import subprocess,time,resource,pathlib,json,struct,statistics,random
M=(1<<64)-1;ind=0
for seed in range(987654321,987654321+16):
    a=seed
    for i in range(100000):a=(a*33+(i if i%2==0 else -i))&M
    assert a!=M;ind^=a+1
expected=struct.pack('<QQ',ind,16*2350012);levels=['O0','O1','O2','O3','Os'];rows=[];rng=random.Random(20261231)
for trial in range(5):
    order=levels[:];rng.shuffle(order)
    for lv in order:
        for backend in (['llvm','gcc'] if trial%2==0 else ['gcc','llvm']):
            p=('./' if backend=='llvm' else './gcc/')+lv+'.bench';r0=resource.getrusage(resource.RUSAGE_CHILDREN);t=time.perf_counter();r=subprocess.run([p],capture_output=True,timeout=15);wall=time.perf_counter()-t;r1=resource.getrusage(resource.RUSAGE_CHILDREN);assert r.returncode==0 and not r.stderr and r.stdout==expected
            rows.append({'round':trial,'backend':backend,'level':lv,'wall_seconds':wall,'cpu_seconds':(r1.ru_utime+r1.ru_stime)-(r0.ru_utime+r0.ru_stime),'stdout_hex':r.stdout.hex(),'rc':r.returncode})
summary={b:{lv:{'wall_median':statistics.median(r['wall_seconds']for r in rows if r['backend']==b and r['level']==lv),'cpu_median':statistics.median(r['cpu_seconds']for r in rows if r['backend']==b and r['level']==lv)}for lv in levels}for b in ('llvm','gcc')}
with pathlib.Path('timings.json').open('x') as f:json.dump({'workload':'16 x 100000 iterations, 37600192 original ticks per process; alternating backend, randomized level order, 5 trials; same benchmark caller and checksum','expected_hex':expected.hex(),'samples':rows,'median':summary},f,indent=2)
print(json.dumps(summary,indent=2))
