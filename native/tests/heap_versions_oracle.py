"""Frozen VR differential oracle for the exact JSON literals in native tests.

Python here runs only a reference test, not the native executable or loader.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import resource
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]

def fixture(name):
    source=(ROOT/'tests'/'test_heap_versions.cpp').read_text()
    matches=re.findall(r'Json '+name+r'\(\)\{\s*return parse\(R"\((.*?)\)"\);',source,re.S)
    if len(matches)!=1:raise AssertionError(f'expected one exact native JSON fixture: {name}')
    raw=matches[0]
    return json.loads(raw),hashlib.sha256(raw.encode()).hexdigest()


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--native',required=True,type=Path)
    ap.add_argument('--reference',required=True,type=Path)
    ap.add_argument('--output',type=Path)
    args=ap.parse_args()
    source,source_hash=fixture('add_graph')
    callback,callback_hash=fixture('closure_graph')
    # Native compiled test contains strict per-root equality/revision and
    # all heap/cycle assertions; a failure terminates nonzero.
    start=time.perf_counter()
    native=subprocess.run([str(args.native.resolve())],capture_output=True,text=True)
    native_wall=time.perf_counter()-start
    if native.returncode:raise AssertionError(native.stdout+'\n'+native.stderr)
    assert 'total=15000' in native.stdout and 'native VM self-callback capture' in native.stdout
    native_rss=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    sys.path.insert(0,str(args.reference.resolve()))
    from runtime.engine import Engine
    from runtime.checker import check
    from runtime.versioning import VersionStore
    from runtime.heap import Ref
    start=time.perf_counter()
    store=VersionStore(source,validator=check);e=Engine(store,budget=2000000)
    old=[e.submit('root',{'x':0}) for _ in range(5000)]
    e.run(max_steps=5000)
    new_version=store.bind(['defs','add','body',0,'value','args',1,'value'],2,expected_version=1)
    new=[e.submit('root',{'x':0}) for _ in range(5000)]
    assert store.collect()['reclaimed']==0
    e.run()
    old_results=[e.result(i) for i in old];new_results=[e.result(i) for i in new]
    assert all(r['status']=='returned' and r['version']==1 and r['value']==1 for r in old_results)
    assert all(r['status']=='returned' and r['version']==new_version and r['value']==2 for r in new_results)
    total=sum(r['value'] for r in old_results+new_results);assert total==15000
    for cid in list(e.outcomes):e.release_result(cid)
    swept=e.collect();assert swept['live']==0 and swept['versions']['removed']==[1]
    python_root_s=time.perf_counter()-start
    start=time.perf_counter()
    store=VersionStore(callback,validator=check);e=Engine(store)
    returned=e.call('make',{});assert type(returned) is Ref
    creator=e.last_context
    guard=e.heap.add_root(returned);e.release_result(creator)
    v2=store.bind(['defs','callback','body',0,'value'],{'op':'const','value':'new'},expected_version=1)
    assert e.collect()['live']>0 and store.collect()['reclaimed']==0
    assert e.call(returned,{})==returned and e.result(e.last_context)['version']==1
    fresh=e.call('make',{})
    assert e.call(fresh,{})=='new' and e.result(e.last_context)['version']==v2
    guard.close()
    for cid in list(e.outcomes):e.release_result(cid)
    swept_callback=e.collect()
    assert swept_callback['live']==0 and swept_callback['versions']['removed']==[1]
    result={'shared_native_literal_sha256':{'add_graph':source_hash,'closure_graph':callback_hash},
            'native_executable_sha256':hashlib.sha256(args.native.read_bytes()).hexdigest(),
            'native_process_wall_s':native_wall,'native_process_maxrss_KiB':native_rss,
            'native_stdout':native.stdout,
            'python_reference':{'version_batch':{'old_roots':5000,'new_roots':5000,'sum':total,
                'each_old_value':1,'each_new_value':2,'final_heap_live':0,'old_version_reclaimed':True,
                'elapsed_s':python_root_s},
                'callback':{'old_returns_self':True,'fresh_value':'new','final_heap_live':0,
                 'old_version_reclaimed':True,'elapsed_s':time.perf_counter()-start}},
            'semantic_match':True,
            'timing_scope':'same exact source JSON/input and root version semantics. Native independent process wall includes component GC/deep destruction, VM version batch and closure. Python reference root elapsed includes scheduler operations; native printed batch elapsed includes VM preparation, hot publication and execution. Not a controlled isolated instruction benchmark.'}
    text=json.dumps(result,ensure_ascii=False,indent=2)
    print(text)
    if args.output:args.output.write_text(text+'\n')

if __name__=='__main__':main()
