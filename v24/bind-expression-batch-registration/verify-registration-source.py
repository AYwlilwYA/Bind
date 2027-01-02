#!/usr/bin/env python3
"""Exact unified524 -> atomic-expression525 registration source verification; read-only."""
import argparse,ast,hashlib,json,os,re,stat,sys
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
canon=lambda a:json.dumps(a,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
BASE='e8879082a398f007f0be470ea8dfdef9200741cc8c35b0452e9495557430f87a'
FINAL='a1a700ab563a0c1117526ccc43a3c34aed0bfde1eb11f4eba42c9a706db7d36a'
CLI='36809a1e9f712ed7765913b433d71201b677cf2124c80be04a81e16ff7f1d92f'
PATCH='21827a45268dea22d0fb5284d616fdb82e4de53425bce6013942a51c55bb9b7a'
MAP='f60db26d6523ef66244aa06efed86dc76902c4105f2b5f65ec7770b85649446f'
MODULE='52c9173a7cc238888e637ab0c3b6fac74a7167576e37eeb914826d0241e0ce54'
PREFIX='bind-public-cli-release-v169-next/'
EDITOR=PREFIX+'source_local_expression_batch.py'
AUTHORED={PREFIX+'source_local_locked.py',PREFIX+'source_local_workspace.py'}
PIN=re.compile(rb'(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])')
def need(x,m):
    if not x:raise ValueError(m)
def capture(p):
    need(p.is_absolute()and p.resolve()==p,'exact canonical regular input file')
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    ident=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    try:
        a=os.fstat(fd);mode=oct(stat.S_IMODE(a.st_mode))
        need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and 0<a.st_size<=2*1024*1024 and mode in ('0o644','0o755'),'bounded exact regular source file')
        with os.fdopen(os.dup(fd),'rb')as f:b=f.read(a.st_size+1)
        need(len(b)==a.st_size and ident(a)==ident(os.fstat(fd))==ident(p.lstat())and p.resolve()==p,'input changed')
        return b,mode
    finally:os.close(fd)
def inventory(root,n):
    need(root.is_absolute()and root.is_dir()and root.resolve()==root,'exact canonical source root')
    out={}
    for p in root.rglob('*'):
        need(not p.is_symlink()and p.resolve()==p,'source alias')
        if p.is_dir():continue
        out[str(p.relative_to(root))]=capture(p);need(len(out)<=n,'unexpected source file')
    need(len(out)==n,'complete source inventory differs')
    return out
def agg(data):
    return H(canon({p:[H(b),mode]for p,(b,mode)in data.items()}))
def patch_sections(data,raw):
    lines=raw.splitlines(keepends=True);i=0;result={}
    while i<len(lines):
        m=re.fullmatch(rb'--- a/([^\n]+)\n',lines[i]);need(m is not None,'patch original header')
        path=m.group(1).decode();need(path in AUTHORED and path not in result and lines[i+1]==('+++ b/'+path+'\n').encode(),'exact patch path pair');i+=2
        base=data[path][0].splitlines(keepends=True);pos=0;body=[]
        while i<len(lines)and not lines[i].startswith(b'--- a/'):
            m=re.fullmatch(rb'@@ -(\d+),(\d+) \+(\d+),(\d+) @@\n',lines[i]);need(m is not None,'exact patch hunk header')
            a,n,b,k=map(int,m.groups());need(a>0 and b>0 and a-1>=pos,'nonoverlapping exact patch')
            body.extend(base[pos:a-1]);pos=a-1;need(len(body)==b-1,'new hunk position');i+=1;oldcount=newcount=0
            while i<len(lines)and not lines[i].startswith((b'@@ ',b'--- a/')):
                prefix,line=lines[i][:1],lines[i][1:];need(prefix in (b' ',b'+',b'-'),'exact patch line type')
                if prefix in (b' ',b'-'):
                    need(pos<len(base)and base[pos]==line,'exact original patch context');pos+=1;oldcount+=1
                if prefix in (b' ',b'+'):body.append(line);newcount+=1
                i+=1
            need(oldcount==n and newcount==k,'exact patch hunk count')
        body.extend(base[pos:]);result[path]=b''.join(body)
    need(set(result)==AUTHORED,'both original source edits required')
    return result
def construct_data(original,patch_bytes,map_bytes,editor_bytes):
    # Pure shared builder: no caller-provided digest or authority; exact
    # expected base and materials are fixed by this public source.
    need(type(original)is dict and len(original)==524 and all(type(p)is str and type(z)is tuple and len(z)==2 and type(z[0])is bytes and z[1] in ('0o644','0o755')for p,z in original.items())and agg(original)==BASE,'exact unified524 source identity')
    mr,pr,nb,nm=map_bytes,patch_bytes,editor_bytes,'0o644'
    need(all(type(x)is bytes for x in (mr,pr,nb))and H(mr)==MAP and H(pr)==PATCH and H(nb)==MODULE,'exact fixed source materials')
    m=json.loads(mr);need(m['base_sha']==BASE and m['target_sha']==FINAL and m['source_files']==525 and m['added']=={EDITOR:[MODULE,'0o644']}and m['levels_relative_to']==PREFIX,'exact source map fields')
    edited=patch_sections(original,pr)
    need({x:H(b)for x,b in edited.items()}==m['authored_pre_rebind'],'exact authored pre-rebind bytes')
    changes=m['paths_old_new'];need(len(changes)==14 and EDITOR not in original,'exact closure scope')
    mapping={h.encode():n.encode()for h,n in changes.values()};need(len(mapping)==14,'unique SHA identities')
    levels=[[PREFIX+x for x in a]for a in m['levels']];need(len([x for a in levels for x in a])==14 and set(x for a in levels for x in a)==set(changes),'complete acyclic levels')
    data=dict(original);data[EDITOR]=(nb,nm)
    prior=set()
    for level in levels:
        for x in level:
            b,mode=original[x];h,n=changes[x];need(H(b)==h,'exact original closure member')
            authored=edited.get(x,b)
            need(all(old not in PIN.findall(authored)or any(changes[q][0].encode()==old for q in prior)for old in mapping),'closure level depends on later digest')
            z=PIN.sub(lambda v:mapping.get(v.group(),v.group()),authored)
            need(H(z)==n,'exact transformed closure member');ast.parse(z,filename=x);data[x]=z,mode
        prior.update(level)
    ast.parse(nb,filename=EDITOR)
    need(all(not(set(PIN.findall(b))&set(mapping))for b,_ in data.values()),'stale changed source digest remains')
    need(len(data)==525 and agg(data)==FINAL and H(data[PREFIX+'bind'][0])==CLI,'exact final source differs')
    return data
def construct(base,mapfile,patchfile,newfile):
    original=inventory(base,524)
    mr,_=capture(mapfile);pr,_=capture(patchfile);nb,nm=capture(newfile)
    need(nm=='0o644','exact new source file mode')
    data=construct_data(original,pr,mr,nb)
    need(inventory(base,524)==original,'preserved base source differs')
    return data
def main():
    a=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('base','source-map','registration-patch','new-module'):a.add_argument('--'+n,type=Path,required=True)
    a.add_argument('--compare-existing',type=Path);x=a.parse_args();need(sys.dont_write_bytecode and not sys.flags.optimize,'use python3 -B')
    data=construct(x.base,x.source_map,x.registration_patch,x.new_module)
    if x.compare_existing:
        need(not x.compare_existing.is_relative_to(x.base)and not x.base.is_relative_to(x.compare_existing),'independent source roots')
        need(inventory(x.compare_existing,525)==data,'actual target differs')
    return {'ok':True,'source_files':525,'base':BASE,'target':FINAL,'cli_sha256':CLI,'source_only':True,'target_root_compared':x.compare_existing is not None,'toolset_registered':False,'setup_performed':False,'authority_granted':False}
if __name__=='__main__':
    try: print(json.dumps(main(),sort_keys=True));sys.exit(0)
    except Exception as e:print(json.dumps({'ok':False,'code':'E_REGISTRATION_SOURCE','error':str(e)},sort_keys=True));sys.exit(2)
