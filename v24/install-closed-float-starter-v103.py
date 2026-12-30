#!/usr/bin/env python3
"""V103 verified cold-source starter for concrete closed Float; not the full runtime kit."""
from pathlib import Path
import argparse, ctypes, hashlib, json, os, shutil, subprocess, tempfile, sys
LOCK_SHA='1ac95fe97f6af3246142a76179745abde9dfad84c14d5880d22d9de85f240b63'
BUILDER_SHA='b53fbe5a2a34f1fe9ab24d6e9e93729eb00f819907c10ea8ef1816d54de62987'
REBUILD_SHA='b9a0d92b371df36a5231c61c8924a82a9b820443867ff34b123e49074cf96711'
DCORE='e4957b437acb5ef2588e966bff4a199eaf9ca6dca7308f1b290062a60d44db36'
CLI='bind-public-cli-release-v103-next/bind'
SAMPLE='bind-v102-closed-float-interpreted-candidate/example'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_bytes())
def need(x,msg):
    if not x: raise RuntimeError(msg)
def exact(p,h,size=None):
    need(p.is_file() and not p.is_symlink() and (size is None or p.stat().st_size==size) and sha(p)==h,'E_ENGINE exact source differs '+str(p));return p
def command(*args,good=True,cwd=None):
    p=subprocess.run(list(map(str,args)),cwd=cwd,capture_output=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    x=json.loads(p.stdout);need(x.get('ok') is good and (p.returncode==0)==good,'E_VALIDATOR unexpected actual command result '+str(args[1])+': '+str(x));return x
def publish(src,dst):
    libc=ctypes.CDLL(None,use_errno=True);fn=getattr(libc,'renameat2',None);need(fn is not None,'exclusive directory publication unsupported')
    fn.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];fn.restype=ctypes.c_int
    a=os.open(src.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW);b=os.open(dst.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        if fn(a,os.fsencode(src.name),b,os.fsencode(dst.name),1)!=0:raise OSError(ctypes.get_errno(),'exclusive starter publication failure')
    finally:os.close(a);os.close(b)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('v24_source_directory',type=Path);p.add_argument('new_install_directory',type=Path,nargs='?');p.add_argument('--verify-inputs-only',action='store_true');p.add_argument('--proof-dir',type=Path,help='optional new private verification evidence directory, not installed product');p.add_argument('--source-lock',type=Path,default=Path(__file__).with_name('STARTER-SOURCE-LOCK.json'));a=p.parse_args()
    v=a.v24_source_directory.resolve();lock=read(exact(a.source_lock,LOCK_SHA));exact(v/'SOURCE-LOCK-V103.json',lock['source_lock_sha256']);builder=exact(v/'build-closed-float-runtime-v103.py',BUILDER_SHA);rlock=exact(v/'REBUILD-LOCK.json',REBUILD_SHA)
    rows=lock['latest_cli_and_example']+lock['inherited_V80_source_and_catalog'];need(len(rows)==441 and len({r['public_path']for r in rows})==441,'unexpected source identity list')
    for r in rows:
        path=v.parent/r['public_path'];need(path.resolve().is_relative_to(v),'source outside checkout');exact(path,r['sha256'],r['bytes'])
    # Historical sources that runtime builder needs, not public installed outputs.
    for r in read(rlock)['historical_source_index_members']:exact(v.parent/r['path'],r['sha256'],r['bytes'])
    if a.verify_inputs_only:
        need(a.new_install_directory is None and a.proof_dir is None,'input audit must not request installation');print(json.dumps({'ok':True,'selected_cli_sample_inherited_sources':len(rows),'runtime_build_executed':False,'business_accepted':False}));return
    need(a.new_install_directory is not None,'new directory required');dest=a.new_install_directory.absolute();need(dest.parent.is_dir() and dest.parent.resolve()==dest.parent and not os.path.lexists(dest) and not dest.is_relative_to(v.parent),'choose unused directory outside checkout')
    proof=a.proof_dir.absolute() if a.proof_dir else None
    if proof is not None:need(proof.parent.is_dir() and proof.parent.resolve()==proof.parent and not os.path.lexists(proof) and not proof.is_relative_to(v.parent) and not proof.is_relative_to(dest) and not dest.is_relative_to(proof),'choose a separate unused private proof directory')
    with tempfile.TemporaryDirectory(prefix='.bind-v103-source-starter-',dir=dest.parent)as td:
        w=Path(td);install=w/'install';subprocess.run([sys.executable,str(builder),str(v),str(install),'--rebuild-lock',str(rlock)],check=True)
        for r in rows:
            source=v.parent/r['public_path'];target=install/Path(r['public_path']).relative_to('v24');target.parent.mkdir(parents=True,exist_ok=True);need(not target.exists(),'duplicate install path');shutil.copyfile(source,target);target.chmod(int(r['mode'],8));exact(target,r['sha256'],r['bytes'])
        cli=install/CLI;core=install/'bind-v103-closed-float-native-candidate/bind-core';src=install/SAMPLE/'canonical-source.json';args=install/SAMPLE/'args.json';expected=read(install/SAMPLE/'expected.json');base=['--standard','bind-0.1','--source',src,'--core',core,'--core-sha256',DCORE]
        check=command(cli,'check',*base);run=command(cli,'run',*base,'--args-file',args);out=w/'starter-proof.elf';side=w/'starter-proof.elf.manifest.json';opts=['compile',*base,'--target','amd64','--emit','executable','--native-check-args-file',args,'--output',out];compiled=command(cli,*opts)
        need(not check['business_accepted'] and not run['business_accepted'] and not compiled['business_accepted'] and not compiled['workspace_created'],'detached sample unexpectedly accepted business')
        for x in (run['core'],run['actual_independent_ir'],compiled['actual_source'],compiled['actual_independent_ir'],compiled['actual_native']):need(x['value']==expected and x['steps']==13,'actual distinct execution/value mismatch')
        native=command(out,'--args-file',args);need(native['value']==expected and native['steps']==13 and native['native_regions']==5 and compiled['actual_native']['native_regions']==5,'native standalone and public compile evidence differs')
        before=[sha(out),sha(side)];refuse=command(cli,*opts,good=False);need(refuse['code']=='E_OUTPUT' and before==[sha(out),sha(side)],'overwrite protection failed')
        default_refusal=command(cli,'check','--standard','bind-0.1','--source',src,good=False);need(default_refusal['code']=='E_ENGINE' and default_refusal.get('error')=='Exact installed Bind 0.1 checker unavailable; no fallback','minimal runtime must refuse unavailable old default, never fall back')
        for r in rows:exact(install/Path(r['public_path']).relative_to('v24'),r['sha256'],r['bytes'])
        # Retain actual independently generated proof only when explicitly requested,
        # separate from installed product; never reuse previously installed ELF.
        if proof is not None:
            evidence=w/'private-proof';evidence.mkdir()
            for name,value in [('check',check),('run',run),('compile',compiled),('standalone',native),('overwrite-refusal',refuse),('default-refusal',default_refusal)]:
                (evidence/(name+'.json')).write_text(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
            os.link(out,evidence/'starter-proof.elf');os.link(side,evidence/'starter-proof.elf.manifest.json');need(before==[sha(evidence/'starter-proof.elf'),sha(evidence/'starter-proof.elf.manifest.json')],'private proof artifacts changed')
            # A race in destination publication never authorizes overriding old output.
            # The private detached evidence can exist even if final install races.
            publish(evidence,proof)
        # No sample executable, receipt, accepted project, policy, database or Pin included.
        publish(install,dest)
    print(json.dumps({'ok':True,'standard':'bind-0.1','scope':'detached concrete closed Float source/IR/native starter only','native_sample_completed':True,'business_accepted':False,'directory':str(dest)}))
if __name__=='__main__':main()
