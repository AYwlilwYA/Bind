#!/usr/bin/env python3
"""Proposed V103 exact runtime rebuild extension; not independently executed from clean source checkout."""
from pathlib import Path
import argparse, ctypes, hashlib, json, os, platform, shutil, subprocess, tempfile
C='bind-v102-closed-float-interpreted-candidate'
D='bind-v103-closed-float-native-candidate'
M='bind-native-v37-flow-fix-next/kit/manifest.json'
TUS='core_main event_bridge ffi frontend heap json linker scheduler selfhost_ir value_ops vm load_v5 emit_v5 float_numeric'.split()
SHARED_CPP='digest stdlib_cpp_provider java_provider digest_bridge'.split()
SHARED_C='c_provider event_provider stdlib_host provider'.split()
FLAGS=['-std=c++20','-O1','-pipe','-g0','-Wall','-Wextra','-Werror','-Iinclude','-Isrc']
CORE_LINK=['-std=c++20','-pthread','-Wl,-z,noexecstack','-o']
CORE_SHA={'C':'c5b4797afb6b21295659d53d3bead0e72605fdafda846be15904c1c9a0b819e8','D':'e4957b437acb5ef2588e966bff4a199eaf9ca6dca7308f1b290062a60d44db36'}
SOURCE_SHA={C:'f11d8b2f0690295235431b2f8088abf8e58a4e33f66f60f52a6023f7770cc01a',D:'5a32d8f41a63899765b815a3da102d2c800a1d190c788ab351def82bb4c64717'}
LOCK_SHA='b9a0d92b371df36a5231c61c8924a82a9b820443867ff34b123e49074cf96711'
MAN_SHA='475102626431ea22f87be2be6d2bafab52d41b42541dd2a6a6b653662db0855d'
KIT_SHA='006d9265e158eac10e25f53b08e40972f52958bc3a86bde40cdca0756d9e9856'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_bytes())
def need(ok,message):
    if not ok: raise RuntimeError(message)
def exact(p,digest):
    p=Path(p);need(p.is_file() and sha(p)==digest,'E_ENGINE exact expected source/build input differs: '+str(p));return p
def run(*cmd,cwd):
    subprocess.run(list(map(str,cmd)),cwd=cwd,check=True,env={**os.environ,'LC_ALL':'C','PYTHONDONTWRITEBYTECODE':'1'})
def publish_directory(src,dst):
    libc=ctypes.CDLL(None,use_errno=True);fn=getattr(libc,'renameat2',None)
    need(fn is not None,'exclusive publication unsupported')
    fn.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];fn.restype=ctypes.c_int
    a=os.open(src.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC|os.O_NOFOLLOW);b=os.open(dst.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC|os.O_NOFOLLOW)
    try:
        if fn(a,os.fsencode(src.name),b,os.fsencode(dst.name),1)!=0:raise OSError(ctypes.get_errno(),'exclusive publication failure')
    finally:os.close(a);os.close(b)
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('v24_source_directory',type=Path);ap.add_argument('new_runtime_directory',type=Path);ap.add_argument('--rebuild-lock',type=Path,default=Path(__file__).with_name('REBUILD-LOCK.json'));a=ap.parse_args()
    v=a.v24_source_directory.resolve();dest=a.new_runtime_directory.absolute()
    need(platform.system()=='Linux' and platform.machine()=='x86_64','Linux x86-64 only')
    need(dest.parent.is_dir() and dest.parent.resolve()==dest.parent and not os.path.lexists(dest) and not dest.is_relative_to(v),'choose unused directory outside source tree')
    lock=read(exact(a.rebuild_lock,LOCK_SHA));manifest=read(exact(v/D/'runtime-manifest.json',MAN_SHA));km=read(exact(v/M,KIT_SHA))
    for p,row in (km['toolchain']|km['system_link_inputs']).items():
        need(str(Path(p).resolve())==row['resolved'],'E_TOOLCHAIN path differs '+p);exact(p,row['sha256'])
    gcc=shutil.which('gcc-14');gxx=km['compiler'];need(gcc is not None,'exact gcc-14 required')
    old=read(v/'PURE-STARTER-BUILD-LOCK-V80.json');exact(gcc,old['gcc14_sha256']);exact(gxx,old['gxx14_sha256'])
    for row in lock['historical_source_index_members']:exact(v.parent/row['path'],row['sha256'])
    # Verify before any actual compiling. Select source paths from frozen manifest only.
    srcfiles={}
    for k in (C,D):
        srcfiles[k]={}
        for line in exact(v/k/'SOURCE.sha256',SOURCE_SHA[k]).read_text().splitlines():
            dig,rel=line.split('  ',1);p=v/k/rel;need(p.resolve().is_relative_to(v/k),'source path escape');srcfiles[k][rel]=exact(p,dig)
    encoder='bind-freestanding-i386-probe/src/i386.py';exact(v/encoder,manifest['files'][encoder]);exact(v/D/'closed_float_emit.py',manifest['files'][D+'/closed_float_emit.py'])
    z=Path(subprocess.check_output([gcc,'-print-file-name=libz.a'],text=True).strip()).resolve();exact(z,old['libz_sha256'])
    with tempfile.TemporaryDirectory(prefix='.bind-v103-local-build-',dir=dest.parent) as td:
        work=Path(td);historical=work/'historical';install=work/'runtime';install.mkdir()
        # Original exact V80 source-only assembly; no previous runtime binary consumed.
        run('sh',v/'build-standard-pure-v55.sh',historical,'--source-only',cwd=v)
        run('make','-C',historical,'-j1',*[f'build/{n}.o' for n in SHARED_CPP+['sqlite_provider','jvm_objects_provider']],cwd=historical)
        for name in SHARED_C:
            run(gcc,'-std=c11','-O1','-Wall','-Wextra','-Werror','-Iinclude','-Isrc','-c','src/'+name+'.c','-o','build/'+name+'.o',cwd=historical)
        shutil.copyfile(historical/'providers/sqlite/manifest.c',historical/'sqlite_provider_manifest.c')
        run(gcc,'-std=c11','-O1','-Wall','-Wextra','-Werror','-Iinclude','-Isrc','-c','sqlite_provider_manifest.c','-o','build/sqlite_manifest.o',cwd=historical)
        shared={n+'.o':historical/'build'/f'{n}.o' for n in SHARED_CPP+SHARED_C+['sqlite_provider','sqlite_manifest','jvm_objects_provider']};shared['libz.a']=z
        engines={};core_objects={}
        for label,k in [('C',C),('D',D)]:
            build=work/label;build.mkdir();source=build/'source';source.mkdir()
            for rel,p in srcfiles[k].items():
                target=build/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,target)
            objs=dict(shared)
            for name in TUS+(['host_driver']if label=='D'else[]):
                p=build/(name+'.o');run(gxx,*FLAGS,'-c','src/'+name+'.cpp','-o',p,cwd=source);objs[p.name]=p
            ordered=[]
            for row in lock[label]['ordered_link_objects']:ordered.append(exact(objs[row['name']],row['sha256']))
            core=build/'bind-core';run(gxx,*CORE_LINK,core,*ordered,'-ldl',cwd=source);exact(core,CORE_SHA[label]);engines[label]=core;core_objects[label]=objs
        exact(core_objects['D']['host_driver.o'],lock['driver_sha256'])
        # Construct only the local runtime extension. Existing public CLI/source installation
        # remains separate and must itself be verified; no accepted workspace is created.
        generated={manifest['core']:engines['D'],manifest['independent_core']:engines['C'],manifest['driver']:core_objects['D']['host_driver.o']}
        for p in manifest['runtime_objects']:generated[p]=core_objects['D'][Path(p).name]
        for path,digest in manifest['files'].items():
            src=exact(generated.get(path,v/path),digest);dst=install/path;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
        for k in (C,D):
            for rel,p in srcfiles[k].items():
                dst=install/k/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dst)
            shutil.copy2(v/k/'SOURCE.sha256',install/k/'SOURCE.sha256')
        shutil.copy2(v/D/'runtime-manifest.json',install/D/'runtime-manifest.json')
        for path,digest in manifest['files'].items():exact(install/path,digest)
        publish_directory(install,dest)
    print('Exact local runtime reconstruction complete. No CLI sample or business approval implied.')
if __name__=='__main__':main()
