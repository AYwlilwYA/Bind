#!/usr/bin/env python3
"""Assemble exact V105 source CLI/sample around a freshly locally rebuilt runtime; no business authority."""
from pathlib import Path
import argparse,ctypes,hashlib,json,os,shutil,tempfile
D='bind-v105-nested-float-native-candidate';C='bind-v105-nested-float-verifier';LOCK='f26f44c712f2559c9b926c9a48ecf7cdbb6bea45241d7cb018081f3850df8835';RUNTIME='32e67b864697540f3537b901914b7b95791203cef562a7aa57cf6ab6d093de0d';OLD='475102626431ea22f87be2be6d2bafab52d41b42541dd2a6a6b653662db0855d'
H=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();R=lambda p:json.loads(Path(p).read_bytes())
def need(x,msg):
    if not x:raise RuntimeError(msg)
def exact(p,dig,size=None):
    p=Path(p);need(p.is_file() and H(p)==dig and (size is None or p.stat().st_size==size),'E_ENGINE exact file differs '+str(p));return p
def publish(src,dst):
    f=getattr(ctypes.CDLL(None,use_errno=True),'renameat2',None);need(f is not None,'exclusive directory publication unavailable');f.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];f.restype=ctypes.c_int;a=os.open(src.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW);b=os.open(dst.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        if f(a,os.fsencode(src.name),b,os.fsencode(dst.name),1)!=0:raise OSError(ctypes.get_errno(),'exclusive starter directory publication refusal')
    finally:os.close(a);os.close(b)
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('v105_source_directory',type=Path);a.add_argument('local_cold_v103_directory',type=Path);a.add_argument('newly_rebuilt_v105_runtime',type=Path);a.add_argument('new_starter_directory',type=Path,nargs='?');a.add_argument('--verify-inputs-only',action='store_true');a.add_argument('--link-verified-local-inputs',action='store_true');a.add_argument('--starter-source-lock',type=Path,default=Path(__file__).with_name('V105-STARTER-SOURCE-LOCK.json'));x=a.parse_args()
    v=x.v105_source_directory.resolve();old=x.local_cold_v103_directory.resolve();rt=x.newly_rebuilt_v105_runtime.resolve();l=R(exact(x.starter_source_lock,LOCK));exact(v/'SOURCE-LOCK-V105.json',l['source_lock_sha256']);om=R(exact(old/'bind-v103-closed-float-native-candidate/runtime-manifest.json',OLD));m=R(exact(rt/D/'runtime-manifest.json',RUNTIME))
    # Verify the original local starter identity without rewriting any old file.
    for rel,dig in om['files'].items():exact(old/rel,dig)
    selected={};metas={}
    def register(rel,p,dig,mode=None):
        need(rel not in selected,'duplicate install path '+rel);p=exact(p,dig);st=p.stat();need(mode is None or oct(stat_mode(st.st_mode))==mode,'exact installed mode differs '+rel);selected[rel]=p;metas[rel]=(dig,st.st_mode)
    for rel,dig in m['files'].items():register(rel,rt/rel,dig)
    for name,sha in ((D,m['source_manifest_sha256']),(C,m['independent_source_manifest_sha256'])):
        p=exact(rt/name/'SOURCE.sha256',sha);register(name+'/SOURCE.sha256',p,sha)
        for line in p.read_text().splitlines():dig,rel=line.split('  ',1);register(name+'/'+rel,rt/name/rel,dig)
    register(D+'/runtime-manifest.json',rt/D/'runtime-manifest.json',RUNTIME)
    for grp,root in [('current_cli_and_sample',v),('prior_local_cold_V103_inherited_sources',old)]:
        for row in l[grp]:
            rel=str(Path(row['public_path']).relative_to('v24'));p=exact(root/rel,row['sha256'],row['bytes']);need(p.resolve().is_relative_to(root),'source outside declared root');register(rel,p,row['sha256'],row['mode'])
    need(len(selected)==587,'unexpected exact starter path count')
    if x.verify_inputs_only:
        need(x.new_starter_directory is None,'preflight cannot request installation');print(json.dumps({'ok':True,'exact_source_and_runtime_paths':len(selected),'native_test_executed':False,'business_accepted':False}));return
    need(x.new_starter_directory is not None,'new directory required');out=x.new_starter_directory.absolute();need(out.parent.is_dir()and out.parent.resolve()==out.parent and not os.path.lexists(out) and all(not out.is_relative_to(q)for q in (v,old,rt)),'choose unused directory outside inputs')
    with tempfile.TemporaryDirectory(prefix='.bind-v105-source-assembly-',dir=out.parent)as d:
        root=Path(d)/'starter';root.mkdir()
        for rel,p in selected.items():
            q=root/rel;q.parent.mkdir(parents=True,exist_ok=True);dig,mode=metas[rel]
            if x.link_verified_local_inputs:
                a0=p.stat();need(a0.st_dev==q.parent.stat().st_dev,'immutable same-device link required');os.link(p,q);b0=q.stat();need(a0.st_ino==b0.st_ino and a0.st_dev==b0.st_dev,'link changed identity')
            else:shutil.copy2(p,q)
            need(H(p)==H(q)==dig and p.stat().st_mode==q.stat().st_mode==mode,'assembly changed input')
        publish(root,out)
    print(json.dumps({'ok':True,'exact_source_and_runtime_paths':len(selected),'native_test_executed':False,'business_accepted':False,'next':'Use explicit check/run/compile/standalone commands in starter guide'}))
def stat_mode(mode):return mode & 0o7777
if __name__=='__main__':main()
