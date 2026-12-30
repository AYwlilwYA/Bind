#!/usr/bin/env python3
"""Verified V105 incremental runtime rebuild from an exact locally cold-built V103 starter; not a full latest cold install."""
from pathlib import Path
import argparse,ctypes,hashlib,json,os,platform,shlex,shutil,subprocess,tempfile
C='bind-v105-nested-float-verifier';D='bind-v105-nested-float-native-candidate';OC='bind-v102-closed-float-interpreted-candidate';OD='bind-v103-closed-float-native-candidate';FLAGS=['-std=c++20','-O1','-pipe','-g0','-Wall','-Wextra','-Werror','-Iinclude','-Isrc'];LOCK='0fceca120cf72dec4ea864d4a7310b6d8a95a2095aed8007b4f880f46f52045a';KREL='bind-native-v37-flow-fix-next/kit/manifest.json'
H=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();R=lambda p:json.loads(Path(p).read_bytes());canon=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def exact(p,dig):
    p=Path(p);need(p.is_file() and H(p)==dig,'E_ENGINE exact input differs '+str(p));return p
def sources(root,name,digest):
    m=exact(root/name/'SOURCE.sha256',digest);out={}
    for line in m.read_text().splitlines():
        h,r=line.split('  ',1);p=root/name/r;need(p.resolve().is_relative_to((root/name).resolve()),'source path escape');exact(p,h);out[r]=h
    need(sum(x.startswith('source/')for x in out)==50,'complete compiler source required');return out
def deps(cc,src,name):
    v=subprocess.check_output([cc,*FLAGS,'-M','src/'+name+'.cpp'],cwd=src,text=True);p=shlex.split(v.replace('\\\n',' ').split(':',1)[1]);return {x:H(src/x) if not Path(x).is_absolute() else H(x)for x in p}
def run(*args,cwd):subprocess.run(list(map(str,args)),cwd=cwd,check=True,env={**os.environ,'LC_ALL':'C','PYTHONDONTWRITEBYTECODE':'1'})
def publish(src,dst):
    libc=ctypes.CDLL(None,use_errno=True);f=getattr(libc,'renameat2',None);need(f is not None,'exclusive directory publication unavailable');f.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];f.restype=ctypes.c_int
    a=os.open(src.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW);b=os.open(dst.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        if f(a,os.fsencode(src.name),b,os.fsencode(dst.name),1)!=0:raise OSError(ctypes.get_errno(),'exclusive runtime directory publication refusal')
    finally:os.close(a);os.close(b)
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('current_v105_source_directory',type=Path);ap.add_argument('locally_cold_built_v103_directory',type=Path);ap.add_argument('new_runtime_directory',type=Path,nargs='?');ap.add_argument('--verify-inputs-only',action='store_true');ap.add_argument('--link-verified-local-inputs',action='store_true',help='explicit immutable same-device local prior objects/source only; no chmod of hardlinked files');ap.add_argument('--rebuild-lock',type=Path,default=Path(__file__).with_name('V105-REBUILD-LOCK.json'));a=ap.parse_args()
    v=a.current_v105_source_directory.resolve();old=a.locally_cold_built_v103_directory.resolve();lock=R(exact(a.rebuild_lock,LOCK));need(platform.system()=='Linux' and platform.machine()=='x86_64','Linux x86-64 only');prev=R(exact(old/OD/'runtime-manifest.json',lock['previous_runtime_manifest_sha256']));m=R(exact(v/D/'runtime-manifest.json',lock['runtime_manifest_sha256']));km=R(exact(old/KREL,lock['toolchain_manifest_sha256']));cc=km['compiler']
    # This verifies a caller-provided prior installation's exact identity;
    # it cannot prove that a different person's matching byte image was cold-built.
    for r,h in prev['files'].items():exact(old/r,h)
    for p,x in (km['toolchain']|km['system_link_inputs']).items():need(str(Path(p).resolve())==x['resolved'],'toolchain path changed');exact(p,x['sha256'])
    oldobj={Path(r).name:old/r for r in prev['runtime_objects']};newsrc={};verified=0
    for label,oldname,newname in [('C',OC,C),('D',OD,D)]:
        a0=sources(old,oldname,lock['old_core_source_manifest'][label]);b0=sources(v,newname,lock['new_core_source_manifest'][label]);a0={r:h for r,h in a0.items()if r.startswith('source/')};b={r:h for r,h in b0.items()if r.startswith('source/')};need({r for r in a0.keys()|b.keys()if a0.get(r)!=b.get(r)}=={'source/src/load_v5.cpp'},'header or unrelated source changed');newsrc[label]=(newname,b0)
        wanted=lock['core_rebuild'][label]['preprocessor_dependency_hashes'];need(len(wanted)==19,'exact preprocessor census')
        for name,row in wanted.items():
            before=deps(cc,old/oldname/'source',name);after=deps(cc,v/newname/'source',name);changed=sorted(k for k in before.keys()|after.keys()if before.get(k)!=after.get(k));need(changed==row['changed'] and hashlib.sha256(canon(before)).hexdigest()==row['old_sha256'] and hashlib.sha256(canon(after)).hexdigest()==row['new_sha256'],'E_ENGINE actual dependency hash differs '+name);verified+=1
        fresh=lock['core_rebuild'][label]['fresh_tus']
        for row in lock['core_rebuild'][label]['ordered_link_objects']:
            if Path(row['name']).stem not in fresh:exact(oldobj[row['name']],row['sha256'])
    generated_paths={m['core'],m['independent_core'],m['driver'],D+'/objects/load_v5.o'}
    for r,h in m['files'].items():
        if r in generated_paths:continue
        if r==m['emitter']:exact(v/r,h)
        else:exact(old/r,h)
    if a.verify_inputs_only:
        need(a.new_runtime_directory is None,'preflight cannot request installation');print(json.dumps({'ok':True,'old_exact_runtime_files':len(prev['files']),'new_exact_input_dependencies_verified':verified,'new_source_loader_only_changed':True,'actual_rebuild_executed':False,'old_byte_identity_not_origin_attestation':True}));return
    need(a.new_runtime_directory is not None,'new runtime directory required');out=a.new_runtime_directory.absolute();need(out.parent.is_dir()and out.parent.resolve()==out.parent and not os.path.lexists(out)and not out.is_relative_to(v)and not out.is_relative_to(old),'new directory must be outside both existing roots')
    def materialize(source,target,local_generated=False):
        before=source.stat();dig=H(source)
        # New local generated objects have no other authority. Old input links
        # are explicit only; never change a hardlinked mode or file bytes.
        if local_generated or a.link_verified_local_inputs:
            need(before.st_dev==target.parent.stat().st_dev,'explicit immutable link requires same filesystem')
            os.link(source,target);after=target.stat();need(after.st_ino==before.st_ino and after.st_dev==before.st_dev,'immutable link identity changed')
        else:shutil.copy2(source,target)
        need(H(source)==dig and H(target)==dig and source.stat().st_mode==before.st_mode and target.stat().st_mode==before.st_mode,'materialization identity changed')
    with tempfile.TemporaryDirectory(prefix='.bind-v105-local-rebuild-',dir=out.parent)as td:
        w=Path(td);install=w/'runtime';install.mkdir();cores={};generated={}
        for label in ('C','D'):
            name,source=newsrc[label];b=w/label;b.mkdir()
            for r,dig in source.items():p=b/r;p.parent.mkdir(parents=True,exist_ok=True);materialize(exact(v/name/r,dig),p)
            objs=dict(oldobj);meta=lock['core_rebuild'][label];expected={r['name']:r['sha256']for r in meta['ordered_link_objects']};expected['host_driver.o']=lock['new_matching_driver_sha256']
            for n in meta['fresh_tus']:
                p=b/(n+'.o');run(cc,*FLAGS,'-c','src/'+n+'.cpp','-o',p,cwd=b/'source');objs[p.name]=exact(p,expected[p.name])
            ordered=[exact(objs[r['name']],r['sha256'])for r in meta['ordered_link_objects']];core=b/'bind-core';run(cc,'-std=c++20','-pthread','-Wl,-z,noexecstack','-o',core,*ordered,'-ldl',cwd=b/'source');cores[label]=exact(core,meta['core_sha256']);generated[label]=objs
        need(H(generated['C']['load_v5.o'])==H(generated['D']['load_v5.o'])==lock['new_loader_sha256'],'fresh independent loaders differ')
        local={m['core']:cores['D'],m['independent_core']:cores['C'],m['driver']:generated['D']['host_driver.o'],D+'/objects/load_v5.o':generated['D']['load_v5.o'],m['emitter']:v/m['emitter']}
        for r,dig in m['files'].items():p=exact(local.get(r,old/r),dig);q=install/r;q.parent.mkdir(parents=True,exist_ok=True);materialize(p,q,local_generated=p.is_relative_to(w))
        for _,(name,source) in newsrc.items():
            for r,dig in source.items():q=install/name/r;q.parent.mkdir(parents=True,exist_ok=True);materialize(exact(v/name/r,dig),q)
            materialize(v/name/'SOURCE.sha256',install/name/'SOURCE.sha256')
        materialize(v/D/'runtime-manifest.json',install/D/'runtime-manifest.json')
        for r,dig in m['files'].items():exact(install/r,dig)
        publish(install,out)
    print(json.dumps({'ok':True,'scope':'local exact runtime extension only; latest CLI and application verification still separate','business_accepted':False}))
if __name__=='__main__':main()
