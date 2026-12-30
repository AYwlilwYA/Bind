"""Exact local package resolution; no evaluator, registry grant or new authority."""
import hashlib,json,os,re,stat,argparse
from pathlib import Path

MAX_BYTES=64*1024*1024
MAX_PACKAGES=256
ID=re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,127}\Z")
VERSION=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z")
SHA=re.compile(r"[0-9a-f]{64}\Z")
class LibraryError(ValueError):
    code="E_LIBRARY_LOCK"

def need(ok,msg):
    if not ok:raise LibraryError(msg)

def unique(pairs):
    d={}
    for k,v in pairs:
        need(k not in d,"duplicate JSON key: "+k);d[k]=v
    return d

def parse(data):
    def bad(x):raise LibraryError("nonfinite JSON")
    return json.loads(data,object_pairs_hook=unique,parse_constant=bad)

def canonical(x):
    return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode("utf8")

def digest(x):return hashlib.sha256(canonical(x)).hexdigest()

def coord(id,version):
    need(isinstance(id,str) and ID.fullmatch(id) and isinstance(version,str) and VERSION.fullmatch(version),"invalid exact library coordinate")
    need(version.lower() not in ("latest","head","stable"),"moving version not allowed")
    return id,version

def package_coordinate(payload):
    need(isinstance(payload,dict),"package object required")
    return coord(payload.get("id"),payload.get("version"))

def read_package(rootfd,id,version):
    # No package-provided filename. No URL, traversal, symlink, or FIFO.
    coord(id,version);name=f"{id}@{version}.json"
    fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK,dir_fd=rootfd)
    try:
        st=os.fstat(fd);need(stat.S_ISREG(st.st_mode) and st.st_size<=MAX_BYTES,"library package must be a bounded regular file")
        with os.fdopen(fd,"rb",closefd=False) as f: raw=f.read(MAX_BYTES+1)
        need(len(raw)<=MAX_BYTES,"library package too large")
        pkg=parse(raw);need(package_coordinate(pkg)==(id,version),"library filename/coordinate mismatch")
        return pkg
    finally:os.close(fd)

def validate_lock(lock):
    need(isinstance(lock,dict) and set(lock)=={"schema","packages"} and lock["schema"]=="bind-library-lock-v1","exact library lock schema required")
    rows=lock["packages"];need(isinstance(rows,list) and len(rows)<=MAX_PACKAGES,"bounded package list required")
    seen=set()
    for row in rows:
        need(isinstance(row,dict) and set(row)=={"id","version","sha256"},"lock entry is exact id/version/content SHA only (no path or grant)")
        k=coord(row["id"],row["version"]);need(k not in seen,"duplicate library coordinate");seen.add(k)
        need(isinstance(row["sha256"],str) and SHA.fullmatch(row["sha256"]),"invalid package content SHA")
    need([ (r["id"],r["version"]) for r in rows ]==sorted(seen),"lock coordinates must have canonical order")
    return rows

def assemble(app,entry,lock,root):
    rootcoord=package_coordinate(app);need(isinstance(entry,str) and 0<len(entry)<=128,"explicit stable entry DefID required")
    rows=validate_lock(lock);packages=[app];total=len(canonical(app))
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        for row in rows:
            k=(row["id"],row["version"])
            need(k!=rootcoord,"application cannot shadow a locked library coordinate")
            pkg=read_package(fd,*k)
            need(digest(pkg)==row["sha256"],"locked library content differs: "+k[0]+"@"+k[1])
            total+=len(canonical(pkg));need(total<=MAX_BYTES,"combined package bytes exceed limit")
            packages.append(pkg)
    finally:os.close(fd)
    # The existing linker owns reachability, visibility, exact call resolution,
    # type/effect checks remain in the checked core. No rewrite or second store.
    bundle={"schema":"bind-bundle-v1","entry":{"package":rootcoord[0],"version":rootcoord[1],"def":entry},"packages":packages}
    return bundle,{"schema":"bind-library-input-evidence-v1","lock_sha256":digest(lock),"application_sha256":digest(app),"packages":rows,"derived_bundle_sha256":digest(bundle),"grant_source":"none_from_library_lock","authority":"ephemeral_exact_bundle"}

def pin(root,coordinates):
    need(len(coordinates)<=MAX_PACKAGES,"too many packages")
    ids=[]
    for c in coordinates:
        need(c.count("@")==1,"expected exact NAME@VERSION")
        ids.append(coord(*c.split("@")))
    need(len(ids)==len(set(ids)),"duplicate library coordinate")
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:return {"schema":"bind-library-lock-v1","packages":[{"id":i,"version":v,"sha256":digest(read_package(fd,i,v))} for i,v in sorted(ids)]}
    finally:os.close(fd)

if __name__=="__main__":
    p=argparse.ArgumentParser(description="Pin trusted locally installed package contents, not execution authority")
    p.add_argument("--library-dir",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("coordinates",nargs="+")
    a=p.parse_args()
    try:
        lock=pin(a.library_dir,a.coordinates)
        with a.output.open("xb") as f:f.write(canonical(lock)+b"\n")
    except (LibraryError,OSError,ValueError) as e:p.exit(1,str(e)+"\n")
