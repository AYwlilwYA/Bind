#!/usr/bin/env python3
"""Exact public Git source-only projection + original locally attested build.
No prebuilt library or core, installed manifest, private Store or approval.
Run with python3 -I -S -B. The selected Git commits must already exist locally.
"""
import argparse, hashlib, json, os, re, shutil, stat, sys
from pathlib import Path
BOOT_SCRIPT_SHA='90377c487126c86c3defff1525c6d4efc125b27f44d81d2b2d59584f9ddfe000'
BOOT_MAP_SHA='6f6d0693249c8e24951baf4c5a862905098c9504d1ff884354820b09b54a96ec'
HISTORIC='4a58b4393edb5389a80e55bba69d3514a4eb4eb6'
HISTORIC_TREE='7f4caeadd0e4c3b77777fa585e723119ba62e1c6'
CURRENT='e44d9192e18968be536bfac2a84d22ccc3fbb9e1'
CURRENT_TREE='8745858c822460ba0168d28f4903d94a0062b6a9'
OLD_ACTIVE='bind-public-cli-release-v145-next'
ACTIVE='bind-public-cli-release-v158-next'
def need(x,m):
    if not x: raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,cap):
    st=p.lstat()
    need(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=cap,'exact bounded regular file required: '+str(p))
    b=p.read_bytes();z=p.lstat()
    need(len(b)==st.st_size and (st.st_dev,st.st_ino,st.st_mode,st.st_size,st.st_mtime_ns,st.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_mode,z.st_size,z.st_mtime_ns,z.st_ctime_ns),'input changed: '+str(p))
    return b
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--checkout',required=True,type=Path)
    a.add_argument('--directory',required=True,type=Path)
    a.add_argument('--map',required=True,type=Path)
    a.add_argument('--map-sha256',required=True)
    a.add_argument('--cc',type=Path);a.add_argument('--cxx',type=Path)
    a.add_argument('--materialize-only',action='store_true')
    x=a.parse_args();repo=x.checkout.absolute();dest=x.directory.absolute();map_path=x.map.absolute()
    need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and not sys.flags.optimize,'run python3 -I -S -B')
    need(repo.is_dir() and repo.resolve()==repo and (repo/'.git').is_dir() and (repo/'.git').resolve()==repo/'.git' and (repo/'.git/objects').is_dir() and (repo/'.git/objects').resolve()==repo/'.git/objects','full ordinary local Git clone required')
    need(dest.parent.resolve(strict=True)==dest.parent and not os.path.lexists(dest) and not dest.is_relative_to(repo) and not repo.is_relative_to(dest),'new directory outside clone required')
    bootpath=repo/'v24/bind-source-local-bootstrap-draft/bootstrap_bind.py'
    raw=read(bootpath,65536);need(sha(raw)==BOOT_SCRIPT_SHA,'frozen public historical bootstrap source differs')
    g={'__file__':str(bootpath),'__name__':'verified_bootstrap_reference'}
    exec(compile(raw,str(bootpath),'exec'),g)
    need(g['MAP_SHA']==BOOT_MAP_SHA and g['COMMIT']==HISTORIC and g['TREE']==HISTORIC_TREE and g['ACTIVE']==OLD_ACTIVE,'frozen bootstrap declarations differ')
    old_rows,builder=g['load_map']()
    need(len(old_rows)==570 and len(builder)==97,'original 570/97 source closure')
    mraw=read(map_path,128*1024);need(re.fullmatch('[0-9a-f]{64}',x.map_sha256) and sha(mraw)==x.map_sha256,'exact reviewed current public overlay map required')
    m=json.loads(mraw)
    need(m['schema']=='bind-public-source-learning-overlay-v158-v1' and m['historic_bootstrap_map_sha256']==BOOT_MAP_SHA and m['historical_commit']==HISTORIC and m['historical_tree']==HISTORIC_TREE and m['public_commit']==CURRENT and m['public_tree']==CURRENT_TREE and len(m['rows'])==58 and m['remote_blob_matches']==m['actual_verified_public_git_rows']==59 and m['final_active_count']==490 and m['final_active_bytes']==7545033,'exact reviewed map scope mismatch')
    git=g['git'];path_name=g['path_name'];digest=g['digest'];write=g['write_new'];bounded=g['bounded_file']
    for c,t in ((HISTORIC,HISTORIC_TREE),(CURRENT,CURRENT_TREE)):
        need(git(repo,'rev-parse',c+'^{commit}').strip()==c.encode() and git(repo,'rev-parse',c+'^{tree}').strip()==t.encode(),'public Git commit/tree unavailable or differs')
    # Direct initial source projection from historic immutable Git rows; never
    # read overlaid source content from mutable checkout or private installation.
    source={r['target']:r for r in old_rows if r['root']=='source'}
    need(len(source)==473,'historical source count')
    mods={}
    for r in m['rows']:
        p=path_name(r['target']);pub=path_name(r['public_worktree_path'])
        need(str(p)=='bind' or str(p).endswith('.py'),'source-only active file target')
        key=OLD_ACTIVE+'/'+str(p)
        need(key not in mods and (source.get(key,{}).get('sha256')==r['old_sha256']) and digest(r['sha256'],64) and digest(r['blob'],40) and type(r['bytes']) is int and 0<r['bytes']<=4*1024*1024 and r['mode'] in ('0o644','0o755') and r['git_mode'] in ('100644','100755'),'exact new map row or baseline differs')
        need((str(p)=='bind')==(r['mode']=='0o755'),'exact executable scope')
        mods[key]=r
    def public_blob(r):
        p=r['public_worktree_path'];mode=r['git_mode'];oid=r['blob']
        expected=(mode+' blob '+oid+'\t'+p).encode()+b'\0'
        need(git(repo,'ls-tree','-z',CURRENT,'--',p)==expected,'current Git tree mode/blob/path differs: '+p)
        need(git(repo,'cat-file','-s',oid).strip()==str(r['bytes']).encode(),'current public Git object size differs')
        b=git(repo,'cat-file','blob',oid,limit=r['bytes'])
        need(len(b)==r['bytes'] and sha(b)==r['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==oid,'current public Git source bytes differ')
        return b
    # All base rows remain independently verified, even the replaced bytes.
    for r in old_rows:g['blob'](repo,r)
    for r in mods.values():public_blob(r)
    lib=m['library'];need(lib['target']=='Bind.Data.MapPatch@1.json' and lib['public_worktree_path']=='v24/bind-map-patch-library-research/library/Bind.Data.MapPatch@1.json' and lib['bytes']==8233 and lib['sha256']=='0b677499f68f45bd5860cacd927eaea0786d23917b674327895db2b337da5ab9','exact optional public package identity')
    public_blob(lib)
    def rename(key):
        return ACTIVE+key[len(OLD_ACTIVE):] if key.startswith(OLD_ACTIVE+'/') else key
    selected=[]
    for r in old_rows:
        if r['root']=='source' and r['target'] in mods:continue
        selected.append(({**r,'target':rename(r['target']) if r['root']=='source' else r['target']},lambda r=r:g['blob'](repo,r)))
    for key,r in mods.items():
        selected.append(({'root':'source','target':rename(key),'sha256':r['sha256'],'bytes':r['bytes'],'mode':r['mode']},lambda r=r:public_blob(r)))
    table=[r for r,_ in selected]
    need(len(table)==597 and len({(r['root'],r['target']) for r in table})==597 and sum(r['root']=='source' for r in table)==500 and sum(r['root']=='builder' for r in table)==97,'exact final projection inventory')
    act=[r for r in table if r['root']=='source' and r['target'].startswith(ACTIVE+'/')]
    need(len(act)==490 and sum(r['bytes'] for r in act)==7545033,'exact final active source set')
    if not x.materialize_only:
        need(x.cc is not None and x.cxx is not None and sys.platform=='linux' and os.uname().machine=='x86_64' and sys.stdin.isatty() and shutil.disk_usage(dest.parent).free>=2*1024**3,'Linux x86-64, explicit compilers, interactive acceptance and 2GiB free required')
        cc=g['exact_path'](x.cc.resolve(strict=True));cxx=g['exact_path'](x.cxx.resolve(strict=True))
    dest.mkdir(mode=0o700)
    for r,get in selected:write(dest/r['root']/r['target'],get(),int(r['mode'],8))
    g['verify_projection'](dest,table)
    b=bounded(dest/'source'/ACTIVE/'SOURCE-CORE-INPUTS.json',65536)
    need(sha(b)==g['INPUTS'],'original compiler input declaration changed')
    want={(r['path'],r['bytes'],r['sha256']) for r in json.loads(b)['files']}
    got={(r['target'],r['bytes'],r['sha256']) for r in table if r['root']=='builder'}
    need(want==got and len(want)==97,'exact original 97 compiler source inputs')
    work=dest/'work';work.mkdir(mode=0o700);(dest/'logs').mkdir(mode=0o700);(work/'scratch').mkdir(mode=0o700);(work/'libraries').mkdir(mode=0o700)
    write(work/'libraries'/lib['target'],public_blob(lib),0o644)
    write(dest/'source-learning-projection.json',(json.dumps({'schema':'bind-public-source-learning-projection-v158-v1','historical_commit':HISTORIC,'current_commit':CURRENT,'map_sha256':sha(mraw),'source_files':500,'builder_inputs':97,'optional_public_library_sha256':lib['sha256'],'installation_verified':False,'authority_granted':False},sort_keys=True)+'\n').encode())
    print('Exact public V158 source projection (500 source files, 97 compiler inputs). Not an installed kit.',flush=True)
    if x.materialize_only:return
    # Reuse original invocation & Hello checks, with exact current entry folder.
    g['ACTIVE']=ACTIVE
    invoke=g['invoke'];SOURCE=g['SOURCE'];RULES=g['RULES'];ARGS=g['ARGS']
    for name,data in (('main.bind',SOURCE),('rules.bind',RULES),('args.bind',ARGS)):write(work/name,data)
    r=invoke(dest,['project','source-local','build','--source-root',dest/'builder','--cc',cc,'--cxx',cxx,'--directory',work/'local-core'],'build',table)
    att=work/'local-core/attestation.json';token=r['attestation_sha256']
    need(digest(token,64) and sha(bounded(att,65536))==token and r['attestation']['official_equivalence_claimed'] is False and r['attestation']['authority_granted'] is False and r['attestation']['native_target_admitted'] is False,'original local build attestation differs')
    review=work/'review.json';project=work/'project'
    p=invoke(dest,['project','source-local','plan','--text-source',work/'main.bind','--rules-text',work/'rules.bind','--library-dir',work/'libraries','--attestation',att,'--attestation-sha256',token,'--review',review,'--directory',project],'plan',table)
    rt=p['review_sha256'];need(digest(rt,64) and sha(bounded(review,1024*1024))==rt and p['review_file']==str(review) and p['destination']==str(project) and p['approval_granted'] is False and p['business_accepted'] is False and p['workspace_created'] is False and not os.path.lexists(project),'original exact unapproved review')
    g['verify_sample_policy'](p)
    print(RULES.decode()+'\n'+p['independent_rules_readable'],flush=True)
    if input('Accept these exact two independent rules for a NEW learning project? Type ACCEPT: ')!='ACCEPT':
        print('Stopped; no accepted project. Draft retained.');return
    need(sha(bounded(review,1024*1024))==rt,'review changed before actual start')
    st=invoke(dest,['project','source-local','start','--review',review,'--accept-reviewed-rules','--review-sha256',rt,'--directory',project],'start',table)
    locator=project/'locator.json';pin=project/'pin.json'
    need(st['status']=='local_source_project_initialized' and st['locator']==str(locator) and st['pin']==str(pin) and st['official_equivalence_claimed'] is False and st['head_program']==st['program']==json.loads(bounded(pin,65536)) and st['program']['revision']==1,'actual local source accepted candidate differs')
    v=invoke(dest,['project','source-local','run','--locator',locator,'--local-pin',pin,'--args-text',work/'args.bind'],'run',table)
    g['verify_first_run'](p,st,v,token)
    print(v['core']['value'])
    print('Exact original local build + Gate2 + current Pin run. Source-learning only; not an installed kit or independent runtime IR execution.')
if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt)as e:
        print('STOP: '+str(e)+'\nCreated output/logs retained; never retry over them.',file=sys.stderr);sys.exit(1)
