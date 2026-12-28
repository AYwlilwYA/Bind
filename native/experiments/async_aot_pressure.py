"""Actual independent asynchronous AOT ELF on unchanged frozen VR pressure graph.

Fresh process for each scenario; runtime cap 768 MiB address space, 120 s wall
clock and bounded stdout. Checks every returned row, not just total counts.
Frozen Python imports are used only to emit exact source JSON. No AST or VM
fallback in the AOT artifact. This is virtual scheduling, not OS-thread speed.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]
REF=Path(os.environ.get('BIND_VR_REFERENCE',ROOT.parent/'bind-vr-frozen-1241')).resolve()
MEMORY=768*1024**2
TIMEOUT=120
MAX_OUTPUT=128*1024**2


def require(value,message):
    if not value:raise AssertionError(message)


def run_bounded(argv,stdout,stderr,timeout=TIMEOUT):
    """Single Linux child wait4 for its actual peak RSS and exit status."""
    def caps():
        resource.setrlimit(resource.RLIMIT_AS,(MEMORY,MEMORY))
        resource.setrlimit(resource.RLIMIT_FSIZE,(MAX_OUTPUT,MAX_OUTPUT))
        resource.setrlimit(resource.RLIMIT_CPU,(timeout,timeout))
        os.setsid()
    started=time.perf_counter()
    with stdout.open('wb') as output,stderr.open('wb') as errors:
        p=subprocess.Popen([str(x) for x in argv],stdout=output,stderr=errors,preexec_fn=caps)
        timed_out=False
        while True:
            pid,status,rss=os.wait4(p.pid,os.WNOHANG)
            if pid:break
            if time.perf_counter()-started>timeout:
                timed_out=True
                os.killpg(p.pid,signal.SIGKILL)
                pid,status,rss=os.wait4(p.pid,0);break
            time.sleep(0.01)
        p.returncode=os.waitstatus_to_exitcode(status)
    return {'wall_seconds':time.perf_counter()-started,'peak_rss_kib':rss.ru_maxrss,'returncode':p.returncode,'timed_out':timed_out}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sizes',type=int,nargs='+',default=[0,1,100,10000,100000])
    parser.add_argument('--wait-sizes',type=int,nargs='+',default=[10000,100000])
    opts=parser.parse_args();sizes=[*opts.sizes,*opts.wait_sizes]
    require(all(0<=n<=100000 for n in sizes),'size outside frozen pressure scope')
    spec=importlib.util.spec_from_file_location('frozen_dynamic_pressure',REF/'experiments/dynamic_pressure.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    failures=0
    with tempfile.TemporaryDirectory(prefix='bind-async-pressure-') as dirname:
        tmp=Path(dirname)
        for waiting,counts in ((False,opts.sizes),(True,opts.wait_sizes)):
            source=tmp/('waiting.json' if waiting else 'no_wait.json');artifact=source.with_suffix('.elf')
            canonical=json.dumps(module.graph(waiting),sort_keys=True,separators=(',',':')).encode();source.write_bytes(canonical)
            identity={'waiting':waiting,'source_bytes':len(canonical),'source_sha256':hashlib.sha256(canonical).hexdigest()}
            out=tmp/'stdout.json';err=tmp/'stderr.log'
            build=run_bounded([ROOT/'build/bind','compile',source,artifact,'--scheduler','--source-root',ROOT],out,err,timeout=240)
            if build['returncode'] or not artifact.is_file():
                print(json.dumps({**identity,'passed':False,'stage':'compile','build':build,'stdout':out.read_text(errors='replace')[-2000:],'stderr':err.read_text(errors='replace')[-2000:]}),flush=True)
                failures+=1;continue
            receipt=json.loads(out.read_text());build.update(bytes=artifact.stat().st_size,timing_ns=receipt['timing_ns'])
            provider_hash=receipt['trusted_c_provider_sha256']
            for n in counts:
                args=tmp/'args.json';args.write_text(json.dumps({'items':list(range(n)),'grow':False},separators=(',',':')))
                result={**identity,'size':n,'mode':'native_async_aot','addrspace_limit_bytes':MEMORY,'wall_limit_seconds':TIMEOUT,'build':build}
                run=run_bounded([artifact,'--args-file',args,'--budget',10_000_000],out,err)
                result['run']=run
                if run['returncode']:
                    failures+=1
                    result.update(passed=False,stage='run',stdout_tail=out.read_text(errors='replace')[-1600:],stderr_tail=err.read_text(errors='replace')[-1600:])
                else:
                    try:
                        receipt=json.load(out.open());require(receipt['ok'] and receipt['mode']=='native_async_aot','wrong executor')
                        require(receipt['provider']['object_sha256']==provider_hash,'provider object identity mismatch')
                        values=receipt['value'];require(len(values)==n,'row count');contexts=set()
                        for i,row in enumerate(values):
                            require(row['status']=='returned' and row['version']==1 and row['value']==i*2 and row['reason']=='value' and row['error'] is None and row['commits']==[],f'row {i} semantics')
                            require(row['context'] not in contexts,f'row {i} duplicate context');contexts.add(row['context'])
                            require(row['time']==(i//8+1 if waiting else 0),f'row {i} time')
                        m=receipt['execution'];require(m['spawns']==n,'spawn count')
                        require(m['active']==m['ready']==m['scheduled']==0 and m['quiescent'],'unfinished contexts/events')
                        require(m['steps']==(25 if waiting else 23)*n+18,'exact native IR ticks')
                        require(m['time']==((n+7)//8 if waiting else 0),'virtual time')
                        require(m['peak_group_active']==min(n,8 if waiting else 1),'peak active')
                        require(m['peak_group_pending']==(max(0,n-8) if waiting else 0),'peak pending')
                        require(receipt['compiled_evidence']['ticks']==m['steps'],'native callback tick count')
                        result.update(passed=True,checked_rows=len(values),unique_task_contexts=len(contexts),execution=m,
                                      compiled_evidence=receipt['compiled_evidence'],runtime_timing_ns=receipt['timing_ns'],provider_sha256=provider_hash,stdout_bytes=out.stat().st_size)
                        del values,receipt,contexts
                    except (ValueError,KeyError,TypeError,AssertionError,MemoryError) as e:
                        failures+=1;result.update(passed=False,stage='check',message=str(e))
                print(json.dumps(result,sort_keys=True),flush=True)
    return int(failures!=0)

if __name__=='__main__':raise SystemExit(main())
