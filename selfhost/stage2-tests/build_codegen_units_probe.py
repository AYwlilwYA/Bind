"""Generic system compiler adapter for the Bind-emitted multi-TU descriptor.
It only validates declared file names/sizes, writes unit bytes unchanged and
invokes GCC. No source/IR lowering, string splitting or C++ rewriting.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--descriptor',required=True,type=Path)
    p.add_argument('--output',required=True,type=Path)
    p.add_argument('--runtime-object-dir',required=True,type=Path)
    p.add_argument('--work-dir',type=Path,default=ROOT/'.codegen-tmp')
    args=p.parse_args();output=args.output.resolve()
    if output.exists() or output.is_symlink():raise SystemExit('E_OUTPUT: output already exists')
    raw=json.loads(args.descriptor.read_text());d=raw.get('value',raw)
    if not(d['ok'] is True and d['kind']=='cpp' and d['runtime']=='bind-selfhost-cpp-v1'):raise SystemExit('E_INPUT: wrong descriptor profile')
    units=d['units'];assert isinstance(units,list) and 1<len(units)<=4097
    seen=set();source_bytes=0
    for u in units:
        assert set(u)=={'name','source'} and type(u['source'])is str and type(u['name'])is str
        assert re.fullmatch(r'(?:entry|fn_(?:0|[1-9][0-9]*))\.cpp',u['name']),u['name']
        assert u['name']not in seen;seen.add(u['name']);source_bytes+=len(u['source'].encode())
    assert seen=={'entry.cpp',*(f'fn_{i}.cpp'for i in range(len(units)-1))},'noncanonical unit names'
    assert source_bytes<=128*1024*1024
    args.work_dir.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='bind-units-',dir=args.work_dir.resolve()) as work:
        work=Path(work);environment={**os.environ,'TMPDIR':str(work)};objects=[];records=[];start=time.monotonic()
        # Compile smallest units first, largest last, but never compile two
        # simultaneously. The host writes exactly the bytes the graph supplied.
        for u in sorted(units,key=lambda u:(len(u['source'].encode()),u['name'])):
            src=work/u['name'];obj=src.with_suffix('.o');data=u['source'].encode();src.write_bytes(data);t=time.monotonic()
            subprocess.run(['g++','-std=c++20','-O0','-pipe','-pthread','-I'+str(ROOT/'include'),'-c',str(src),'-o',str(obj)],env=environment,check=True,timeout=180)
            records.append({'name':u['name'],'source_bytes':len(data),'source_sha256':hashlib.sha256(data).hexdigest(),'compile_seconds':time.monotonic()-t,'object_bytes':obj.stat().st_size});objects.append(obj);print(json.dumps({'unit':records[-1]}),flush=True)
        binary=work/'generated.elf';objects+= [args.runtime_object_dir.resolve()/(n+'.o')for n in ('json','heap','value_ops')]
        subprocess.run(['g++','-pthread',*[str(x)for x in objects],'-o',str(binary)],env=environment,check=True,timeout=120)
        if output.exists() or output.is_symlink():raise SystemExit('E_OUTPUT: output now exists')
        os.link(binary,output)
        print(json.dumps({'ok':True,'units':len(units),'source_bytes':source_bytes,'largest_unit_bytes':max(len(u['source'].encode())for u in units),'build_seconds':time.monotonic()-start,'artifact_bytes':output.stat().st_size,'artifact_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'descriptor_sha256':hashlib.sha256(args.descriptor.read_bytes()).hexdigest()}),flush=True)

if __name__=='__main__':main()
