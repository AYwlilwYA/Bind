#!/usr/bin/env python3
"""Non-semantic Bind notes through the original Studio sidecar; explicit NotePin CAS."""
import argparse,hashlib,json,os,stat,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
os.environ["PYTHONDONTWRITEBYTECODE"]="1"
PINS={"source_local_studio.py":"1453ecb1b916d3cc7c60d5181d50dc138e16eb583f75b14b3ef33129108d828b","source_local_sticky_notes.py":"37f1acd2eb735ed83049a38566ac4ac3457a1ddc9ac7f541d41d731e12618ed0","source_local_graph_clipboard.py":"700b44b4a1fedb38da127f43e6f3754b4ace469e9efd624617109428bc4c0b32","source_local_flow_panel.py":"f0e6d4647bb9294d66ed96222e83ec30ae675a7ebb58222561b6a92901a8e524"}
def need(x,m):
    if not x:raise ValueError(m)
def sha(x):return hashlib.sha256(x).hexdigest()
def sig(x):return (x.st_dev,x.st_ino,x.st_mode,x.st_size,x.st_nlink,x.st_mtime_ns,x.st_ctime_ns)
def capture(p,max_bytes=1024*1024):
    need(p.is_absolute()and p.resolve(strict=True)==p,"exact absolute regular file")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and a.st_size<=max_bytes,"bounded singly linked regular file required")
        with os.fdopen(os.dup(fd),"rb")as f:r=f.read(max_bytes+1)
        need(len(r)==a.st_size and sig(a)==sig(os.fstat(fd))==sig(p.lstat())and p.resolve()==p,"input identity changed")
        return r,sig(a)
    finally:os.close(fd)
def read(raw):
    def pairs(rows):
        d={}
        for k,v in rows:need(k not in d,"duplicate JSON field");d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError("invalid JSON constant")))
def encode(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("context","notes-dir","output"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--write-note",action="store_true",help="explicit sidecar metadata write permission, not program permission")
    s=p.add_subparsers(dest="op",required=True)
    r=s.add_parser("list");r.add_argument("--definition",required=True);r.add_argument("--offset",type=int,default=0);r.add_argument("--include-deleted",action="store_true")
    r=s.add_parser("history");r.add_argument("--note-id",required=True);r.add_argument("--offset",type=int,default=0)
    def anchor(r):
        r.add_argument("--definition",required=True);g=r.add_mutually_exclusive_group();g.add_argument("--node-id");g.add_argument("--port-id")
    for op in ("add","edit","delete","reanchor"):
        r=s.add_parser(op);r.add_argument("--expected-note-pin",type=Path,required=True)
        if op!="add":r.add_argument("--note-id",required=True);r.add_argument("--expected-note-version",type=int,required=True)
        if op in("add","edit"):r.add_argument("--text",required=True)
        if op in("add","reanchor"):anchor(r)
    x=p.parse_args();result=None
    try:
        mutate=x.op in ("add","edit","delete","reanchor")
        need(x.write_note==mutate,"explicit --write-note required only for metadata mutations")
        cc=capture(x.context,65536);ctx=read(cc[0]);need(type(ctx)is dict and set(ctx)=={"schema","repo","learning","locator","pin"} and ctx["schema"]=="bindlang-source-local-context-v1","explicit current project context")
        repo,learning,loc,pin=(Path(ctx[k])for k in("repo","learning","locator","pin"))
        need(all(q.is_absolute()and q.resolve()==q for q in(repo,learning,loc,pin)),"exact context paths")
        r=x.notes_dir;out=x.output;need(r.is_absolute()and r.resolve(strict=True)==r and r.is_dir()and not any(r.is_relative_to(q)or q.is_relative_to(r)for q in (loc.parent,repo,learning,out)),"explicit notes directory separate from graph/tool/session")
        need(out.is_absolute()and out.resolve()==out and out.parent.is_dir()and not os.path.lexists(out)and not any(out.is_relative_to(q)for q in(loc.parent,repo,learning,r)),"new separate evidence directory")
        original=repo/"v24/bind-v181-source-local-flow-studio"
        captured={original/k:capture(original/k)for k in PINS}
        need(all(sha(captured[original/k][0])==v for k,v in PINS.items()),"exact original note/Studio components")
        launcher=repo/"bindlang";lc=capture(launcher);need(sha(lc[0])=="9fb0b4860516c3d90063e8192085a8574e36d358aee50079fb6cadb53b358c62","exact existing unified launcher")
        protected={loc:capture(loc),pin:capture(pin),loc.parent/"policy.json":capture(loc.parent/"policy.json"),loc.parent/"program.sqlite":capture(loc.parent/"program.sqlite",64*1024*1024)}
        wal=loc.parent/"program.sqlite-wal"
        if os.path.lexists(wal):
            need(wal.lstat().st_size==0,"nonempty WAL not admitted in this note command")
            protected[wal]=capture(wal,0)
        expected=None
        if mutate:expected=capture(x.expected_note_pin,65536)
        nd=r.stat();identity=(nd.st_dev,nd.st_ino)
        def safe_sidecar():
            st=r.stat();need(r.resolve()==r and (st.st_dev,st.st_ino)==identity,"notes directory changed")
            for fname in ("annotations.json","annotations.lock"):
                q=r/fname
                if os.path.lexists(q):capture(q,2*1024*1024)
        def watch():
            need(capture(x.context,65536)==cc and capture(launcher)==lc and all(capture(q)==v for q,v in captured.items()),"original context/Studio identity changed")
            need(all(capture(q,64*1024*1024 if q.name=="program.sqlite"else 0 if q==wal else 1024*1024)==v for q,v in protected.items())and(wal in protected or not os.path.lexists(wal)),"program authority changed")
            if expected is not None:need(capture(x.expected_note_pin,65536)==expected,"explicit prior NotePin changed")
            safe_sidecar()
        watch();out.mkdir(mode=0o700)
        t=subprocess.run([sys.executable,"-B",str(launcher),"--context",str(x.context),"tool-info"],capture_output=True,timeout=120,env=os.environ.copy())
        (out/"tool-info.stdout").write_bytes(t.stdout);(out/"tool-info.stderr").write_bytes(t.stderr);watch()
        info=read(t.stdout);need(t.returncode==0 and info["ok"]is True and info["official_install"]is False and info["authority_granted"]is False and info["source_aggregate"]=="09323715f697dce7248789717c8419b815e7865ce937f5d059abb259f8370345","verified current 521 source-local tool only")
        b=Path(info["bind_executable"]);need(sha(capture(b)[0])=="0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd","exact current source-local CLI")
        sys.path.insert(0,str(original));import source_local_studio as studio
        need(Path(studio.__file__)==original/"source_local_studio.py" and all(Path(sys.modules[k[:-3]].__file__)==original/k for k in PINS),"exact imported original Studio")
        session=studio.Session(b,loc,pin,out/"session",False,notes_dir=r,allow_note_edit=mutate)
        need(session.allow is False and session.notes.allow==mutate,"no graph commit authority")
        watch()
        if x.op=="list":
            result=session.route("/api/notes-list",{"definition_id":x.definition,"offset":x.offset,"include_deleted":x.include_deleted})
        elif x.op=="history":
            result=session.route("/api/notes-history",{"note_id":x.note_id,"offset":x.offset})
        else:
            req={"op":"create"if x.op=="add"else x.op}
            if x.op!="add":req.update(note_id=x.note_id,expected_note_version=x.expected_note_version)
            if x.op in("add","edit"):req["text"]=x.text
            if x.op in("add","reanchor"):
                a={"kind":"node"if x.node_id else"port"if x.port_id else"definition","definition_id":x.definition}
                if x.node_id:a["node_id"]=x.node_id
                if x.port_id:a["port_identity"]=x.port_id
                req["anchor"]=a
            result=session.route("/api/notes-mutate",{"expected_notes_pin":read(expected[0]),"request":req})
            need(result["publication"]=="independent_metadata_only"and result["not_business_approval"]is True,"original metadata-only publication")
        need(result["ok"]is True and result["program"]==read(protected[pin][0]),"same current program Pin")
        watch()
        (out/"note-pin.json").write_text(encode(result["notes_pin"])+"\n")
        (out/"result.json").write_text(encode(result)+"\n")
        print(encode({"ok":True,"program":result["program"],"original_result":result,"next_note_pin_file":str(out/"note-pin.json"),"program_changed":False,"approval_granted":False}));return 0
    except Exception as e:
        code=getattr(e,"code",None)or (e.result.get("code")if hasattr(e,"result")else"E_NOTE_ENTRY")
        # A metadata operation may have succeeded before the final watch.
        # Never advise retry on a possibly published mutation.
        z={"ok":False,"code":code,"reason":str(e),"approval_granted":False,"do_not_retry":bool(mutate and (result is not None or code=="E_NOTE_UNCONFIRMED"))}
        if result is not None:z["original_result"]=result
        print(encode(z));return 2
if __name__=="__main__":raise SystemExit(main())
