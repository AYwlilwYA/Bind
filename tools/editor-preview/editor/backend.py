"""Loopback-only typed object editor. Source edits are actual native-checked
CAS transactions, not canvas coordinates. Business oracle is host-provided
finite cases independent of candidate implementation."""
from __future__ import annotations
import argparse,copy,hashlib,hmac,html,json,os,pathlib,secrets,subprocess,sys,tempfile,urllib.parse
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from annotation_store import Store,NoteError,require,canonical,compact,SHA,digest,index_graph,selector_key,path_value,strict_json,check_source,POS_KINDS
import presentation

class EditError(NoteError):
    def __init__(self,code,message,details=None):super().__init__(code,message);self.details=details or {}
def trusted_binary(path,expected):
    p=pathlib.Path(path).resolve();data=p.read_bytes();require(SHA(data)==expected,"E_CHECKER","checker binary differs from project-pinned identity");return data
def native_run(source,args,entry,checker_bytes,directory,budget=100000):
    with tempfile.TemporaryDirectory(prefix="editor-run-",dir=directory) as d:
        d=pathlib.Path(d);p=d/"source.json";p.write_bytes(source);a=d/"args.json";a.write_bytes(canonical(args))
        executable=d/"bind";executable.write_bytes(checker_bytes);executable.chmod(0o700)
        command=[str(executable),"run",str(p),"--args-file",str(a),"--budget",str(budget)]
        if entry:command+=["--entry",entry]
        try:r=subprocess.run(command,capture_output=True,timeout=20)
        except (OSError,subprocess.TimeoutExpired) as exc:raise EditError("E_RUN",str(exc)) from exc
        try:result=json.loads(r.stdout)
        except Exception as exc:raise EditError("E_RUN","invalid native runtime receipt") from exc
        require((r.returncode==0)==(result.get("ok") is True),"E_RUN","native runtime exit mismatch")
        return result
class BusinessGate:
    def __init__(self,file):
        self.raw=pathlib.Path(file).read_bytes();self.sha=SHA(self.raw);self.spec=strict_json(self.raw)
        require(isinstance(self.spec,dict) and set(self.spec)=={"id","cases"} and type(self.spec["id"]) is str and isinstance(self.spec["cases"],list) and 1<=len(self.spec["cases"])<=32,"E_POLICY","bad host business cases")
        ids=set()
        for c in self.spec["cases"]:
            require(isinstance(c,dict) and set(c)=={"id","entry","args","expected"} and type(c["id"]) is str and c["id"] not in ids and type(c["entry"]) is str and isinstance(c["args"],dict),"E_POLICY","bad host business case")
            ids.add(c["id"])
    def validate(self,raw,checker_bytes,directory):
        results=[]
        for case in self.spec["cases"]:
            r=native_run(raw,case["args"],case["entry"],checker_bytes,directory)
            ok=r.get("ok") is True and canonical(r["value"])==canonical(case["expected"])
            results.append({"id":case["id"],"passed":ok,"expected":case["expected"],"actual":r.get("value"),"code":r.get("code")})
            if not ok:raise EditError("E_BUSINESS","独立业务规则未通过，未发布候选程序",{"policy":self.spec["id"],"policy_sha":self.sha,"results":results})
        return {"policy":self.spec["id"],"policy_sha":self.sha,"passed":len(results),"results":results}
def impact(old,new):
    a=old["defs"];b=new["defs"];changed=sorted(k for k in set(a)|set(b) if k not in a or k not in b or a[k]!=b[k])
    calls=[];unaligned=[]
    def collect(g,phase):
        for e in index_graph(g).values():
            if e.kind!="call" or not isinstance(e.sample,dict):continue
            node=e.sample;target=node.get("target")
            if type(target) is not str:continue
            args=node.get("args",[]);ports=[x.get("port") for x in args if isinstance(x,dict)] if isinstance(args,list) else []
            if target in g["defs"]:
                expected=set(g["defs"][target]["params"]);provided={x for x in ports if type(x) is str}
                missing=sorted(expected-provided);extra=sorted(provided-expected);duplicate=sorted(x for x in provided if ports.count(x)>1)
            else:missing=[];extra=[];duplicate=[]
            row={"caller":e.defid,"target":target,"path":e.selector["path"],"phase":phase,"missing":missing,"extra":extra,"duplicate":duplicate}
            if target in changed or e.defid in changed:calls.append(row)
            if phase=="candidate" and (missing or extra or duplicate or target not in g["defs"]):unaligned.append(row)
    collect(old,"before");collect(new,"candidate")
    return {"changed_definitions":changed,"affected_calls":calls[:200],"unaligned_ports":unaligned[:200]}
def apply_edit(store,action,expected,checker,business):
    require(isinstance(action,dict) and type(action.get("op")) is str,"E_INPUT","edit action required")
    meta,old_raw,old,anchors=store.preview(expected);new=copy.deepcopy(old);op=action["op"];entities=index_graph(old)
    lookup={a["id"]:a for a in anchors}
    transforms=[] # exact source edit history, indexed relative to stage of edit
    def target(kinds):
        a=lookup.get(action.get("anchor"));require(a is not None and a["kind"] in kinds,"E_TARGET","active compatible anchor required")
        return a,a["selector"]["def"],a["selector"]["path"]
    def get_def():
        did=action.get("def");require(type(did) is str and did in new["defs"],"E_TARGET","unknown definition");return did
    def replace_list(did,parent,at,delta):
        transforms.append(("list",did,parent,at,delta))
    if op=="move":
        a,did,path=target({"operation","data_edge"})
        require(path and type(path[-1]) is int and type(action.get("to_index")) is int,"E_MOVE","same-list reorder only")
        parent=path[:-1];i=path[-1];j=action["to_index"];lst=path_value(new["defs"][did],parent)
        require(isinstance(lst,list) and 0<=i<len(lst) and 0<=j<len(lst) and i!=j,"E_MOVE","invalid reorder")
        lst.insert(j,lst.pop(i));transforms.append(("move",did,parent,i,j))
    elif op=="insert":
        did=get_def();parent=action.get("block");at=action.get("index");node=action.get("statement")
        require(isinstance(parent,list) and parent and parent[-1] in ("body","else") and type(at) is int and isinstance(node,dict),"E_INPUT","real statement/block required")
        lst=path_value(new["defs"][did],parent);require(isinstance(lst,list) and 0<=at<=len(lst),"E_INPUT","invalid insert location")
        lst.insert(at,node);replace_list(did,parent,at,1)
    elif op=="delete":
        a,did,path=target({"operation"});parent=path[:-1];at=path[-1]
        require(type(at) is int,"E_TARGET","actual statement required");path_value(new["defs"][did],parent).pop(at);replace_list(did,parent,at,-1)
    elif op=="constant":
        a,did,path=target({"value"});require(a["label"]=="literal payload" and path[-1]=="value" and "value" in action,"E_TARGET","literal payload target required")
        node=path_value(new["defs"][did],path[:-1]);require(node.get("op")=="const","E_TARGET","not a literal");node["value"]=copy.deepcopy(action["value"])
    elif op in ("connect","disconnect"):
        a,did,path=target({"call"});node=path_value(new["defs"][did],path)
        callee=node.get("target");port=action.get("port")
        require(type(callee) is str and callee in new["defs"] and isinstance(node.get("args"),list) and type(port) is str and port in new["defs"][callee]["params"],"E_TARGET","local typed call and existing callee port required")
        args=node["args"];positions=[i for i,x in enumerate(args) if x.get("port")==port]
        require(len(positions)<=1,"E_SOURCE","duplicate current argument")
        if op=="disconnect":
            require(positions,"E_TARGET","port not connected");at=positions[0];args.pop(at);replace_list(did,path+["args"],at,-1)
        else:
            value=action.get("value");require(isinstance(value,dict) and type(value.get("op")) is str,"E_INPUT","real source expression required")
            if positions:
                at=positions[0];args[at]["value"]=copy.deepcopy(value)
                transforms.append(("replace_subtree",did,path+["args",at,"value"],0,0))
            else:
                args.append({"port":port,"value":copy.deepcopy(value)})
    elif op=="signature":
        did=get_def();params=action.get("params");require(isinstance(params,dict) and "returns" in action,"E_INPUT","function params/returns required")
        removed=set(new["defs"][did]["params"])-set(params)
        new["defs"][did]["params"]=copy.deepcopy(params);new["defs"][did]["returns"]=copy.deepcopy(action["returns"])
        # Explicit user-authorized signature transaction: removing a port can
        # remove its actual edges at affected call sites in the same commit.
        if action.get("propagate_remove") is True and removed:
            sites=[e for e in entities.values() if e.kind=="call" and isinstance(e.sample,dict) and e.sample.get("target")==did]
            # Deep nested calls first, then reverse lexicographic path encoded
            # indices; removing nested children cannot displace parent site.
            sites.sort(key=lambda e:(len(e.selector["path"]),str(e.selector["path"])),reverse=True)
            for site in sites:
                owner=site.defid;path=site.selector["path"];node=path_value(new["defs"][owner],path);lst=node.get("args",[])
                for at in reversed(range(len(lst))):
                    if lst[at].get("port") in removed:lst.pop(at);replace_list(owner,path+["args"],at,-1)
    elif op=="new_definition":
        did=action.get("id");definition=action.get("definition")
        require(type(did) is str and did and did not in new["defs"] and isinstance(definition,dict),"E_INPUT","new unique stable definition required")
        new["defs"][did]=copy.deepcopy(definition)
    elif op=="delete_definition":
        did=get_def();require(did!=new["entry"],"E_TARGET","cannot delete application entry");del new["defs"][did]
    else:raise EditError("E_INPUT","unknown semantic edit")
    affected=impact(old,new);raw=canonical(new)+b"\n"
    try:
        check_source(raw,checker,meta["checker_sha"],store.path.parent)
    except NoteError as e:
        raise EditError(e.code,str(e),{"impact":affected,"old_head":expected}) from e
    try:
        proof=business.validate(raw,trusted_binary(checker,meta["checker_sha"]),store.path.parent) if business else None
    except EditError as e:
        e.details.update(impact=affected,old_head=expected);raise
    next_entities=index_graph(new);chosen={}
    for a in anchors:
        if a["kind"] in ("application","module"):continue
        sel=copy.deepcopy(a["selector"]);orphan=False
        if a["kind"] in POS_KINDS:
            path=sel["path"]
            for kind,did,parent,i,j in transforms:
                if sel["def"]!=did:continue
                if kind=="replace_subtree" and path[:len(parent)]==parent:
                    orphan=True;break
                if len(path)<=len(parent) or path[:len(parent)]!=parent or type(path[len(parent)]) is not int:continue
                n=path[len(parent)]
                if kind=="list":
                    if j<0 and n==i:orphan=True;break
                    if j>0 and n>=i:path[len(parent)]=n+1
                    if j<0 and n>i:path[len(parent)]=n-1
                elif kind=="move":
                    if n==i:path[len(parent)]=j
                    elif i<j and i<n<=j:path[len(parent)]=n-1
                    elif j<i and j<=n<i:path[len(parent)]=n+1
        chosen[a["id"]]=None if orphan else next_entities.get(selector_key(sel))
    result=store._publish(expected,meta,raw,new,anchors,next_entities,chosen,"editor_"+op)
    result.update(impact=affected,business=proof);return result

def tree(store):
    with store.read_snapshot():
        _,source=store.source();head=store.head()
        modules=[dict(r) for r in store.db.execute("SELECT * FROM modules ORDER BY id")]
        members={r["def_anchor"]:r["module"] for r in store.db.execute("SELECT * FROM members")}
        by={selector_key(a["selector"]):a for a in store.anchors(status="active")}
        counts={}
        for n in store.query():counts[n["anchor"]]=counts.get(n["anchor"],0)+1
        grouped={m["id"]:{"id":m["id"],"anchor":by[selector_key({"kind":"module","id":m["id"]})]["id"],"definitions":[]} for m in modules}
        grouped["unassigned"]={"id":"unassigned","anchor":None,"definitions":[]}
        for did,d in source["defs"].items():
            a=by[selector_key({"kind":"definition","def":did})]
            grouped[members.get(a["id"],"unassigned")]["definitions"].append({"id":did,"anchor":a["id"],"ports":d["params"],"returns":d["returns"],"notes":counts.get(a["id"],0)})
        return {"head":head,"entry":source["entry"],"modules":[m for m in grouped.values() if m["definitions"] or m["anchor"]],"application_anchor":by[selector_key({"kind":"application","id":head["application"]})]["id"]}
def definition(store,did):
    with store.read_snapshot():
        _,source=store.source();head=store.head();d=source["defs"].get(did);require(d is not None,"E_TARGET","unknown definition")
        anchors=store.anchors(defid=did,status="active");by={selector_key(a["selector"]):a for a in anchors}
        notes={}
        for n in store.query(defid=did):notes.setdefault(n["anchor"],[]).append(n)
        # Build one definition's semantic entity index from real source, not a
        # second copy of any callee implementation.
        entities=index_graph({"schema":1,"entry":did,"defs":{did:d}})
        objects=[]
        for a in anchors:
            e=entities.get(selector_key(a["selector"]))
            objects.append({**a,"notes":notes.get(a["id"],[]),"sample":e.sample if e else None})
        f=presentation.flow(d)
        def link(steps):
            for step in steps:
                key=selector_key({"kind":"operation","def":did,"path":step["path"]});a=by.get(key)
                if a:step["anchor"]=a["id"];step["notes"]=len(notes.get(a["id"],[]))
                link(step.get("body",[]));link(step.get("alternative",[]))
        link(f["steps"])
        return {"head":head,"id":did,"definition":d,"flow":f,"objects":objects}
def create_handler(projects,checker,token,origin):
    page=(ROOT/"editor/index.html").read_text().replace("__BIND_TOKEN__",token)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def send_json(self,value,status=200):
            data=canonical(value);self.send_response(status);self.send_header("Content-Type","application/json; charset=utf-8");self.send_header("Cache-Control","no-store");self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data)
        def guard(self,api=True):
            require(self.headers.get("Host")==origin.removeprefix("http://"),"E_AUTH","invalid loopback host")
            if api:require(hmac.compare_digest(self.headers.get("X-Bind-Session",""),token),"E_AUTH","local session token required")
            if self.command=="POST":require(self.headers.get("Origin")==origin,"E_AUTH","same-origin local editor required")
        def project(self,name):
            require(type(name) is str and name in projects,"E_PROJECT","unknown preconfigured local project");return projects[name]
        def do_GET(self):
            try:
                u=urllib.parse.urlsplit(self.path);q=urllib.parse.parse_qs(u.query)
                if u.path=="/":
                    self.guard(False);data=page.encode();self.send_response(200);self.send_header("Content-Type","text/html; charset=utf-8");self.send_header("Cache-Control","no-store");self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data);return
                self.guard()
                if u.path=="/api/projects":self.send_json({"ok":True,"result":[{"id":k,"title":v["title"],"editable":v["editable"],"business":v["gate"].spec["id"] if v["gate"] else None} for k,v in projects.items()]});return
                if u.path=="/api/catalog":self.send_json({"ok":True,"result":presentation.PRIMS});return
                cfg=self.project(q.get("project",[None])[0])
                with Store(cfg["db"],readonly=True) as store:
                    if u.path=="/api/tree":r=tree(store)
                    elif u.path=="/api/definition":r=definition(store,q.get("def",[None])[0])
                    elif u.path=="/api/notes":
                        anchor=q.get("anchor",[None])[0];r={"anchor":store.get_anchor(anchor),"notes":store.query(target=anchor),"head":store.head()}
                    elif u.path=="/api/source":
                        raw,_=store.source();r={"source":raw.decode("utf-8"),"head":store.head()}
                    else:raise EditError("E_ROUTE","unknown route")
                self.send_json({"ok":True,"result":r})
            except (NoteError,ValueError,OSError) as e:self.send_json({"ok":False,"code":getattr(e,"code","E_IO"),"message":str(e)},403 if getattr(e,"code","")=="E_AUTH" else 400)
        def do_POST(self):
            try:
                self.guard()
                size=int(self.headers.get("Content-Length","0"));require(0<size<=1024*1024,"E_RESOURCE","request too large")
                request=strict_json(self.rfile.read(size));require(isinstance(request,dict),"E_INPUT","request object required")
                cfg=self.project(request.get("project"))
                if self.path=="/api/run":
                    with Store(cfg["db"],readonly=True) as store:
                        with store.read_snapshot():raw,_=store.source();head=store.head()
                        require(isinstance(request.get("args"),dict) and (request.get("entry") is None or type(request.get("entry")) is str),"E_INPUT","args object and stable entry required")
                        r={"execution":native_run(raw,request["args"],request.get("entry"),trusted_binary(checker,head["checker_sha"]),store.path.parent),"head":head}
                else:
                    with Store(cfg["db"]) as store:
                        expect=request.get("expect")
                        if self.path=="/api/edit":
                            require(cfg["editable"],"E_READONLY","此项目仅导航/便签，源语义编辑禁用")
                            r=apply_edit(store,request.get("action"),expect,checker,cfg["gate"])
                        elif self.path=="/api/note/add":r=store.add_many([{"target":request.get("anchor"),"text":request.get("text")}],expect)
                        elif self.path=="/api/note/edit":r=store.edit(request.get("note_id"),request.get("text"),expect)
                        elif self.path=="/api/note/delete":r=store.edit(request.get("note_id"),None,expect,True)
                        else:raise EditError("E_ROUTE","unknown route")
                self.send_json({"ok":True,"result":r})
            except (NoteError,ValueError,OSError) as e:self.send_json({"ok":False,"code":getattr(e,"code","E_IO"),"message":str(e),"details":getattr(e,"details",{})},403 if getattr(e,"code","")=="E_AUTH" else 400)
    return Handler
def serve(args):
    checker=pathlib.Path(args.checker).resolve()
    projects={"demo":{"db":str(pathlib.Path(args.demo).resolve()),"title":"求和 + 加法（可编辑）","editable":True,"gate":BusinessGate(args.contract)},
              "master":{"db":str(pathlib.Path(args.master).resolve()),"title":"49定义编译器（导航/便签）","editable":False,"gate":None}}
    for cfg in projects.values():
        with Store(cfg["db"],readonly=True) as s:trusted_binary(checker,s.head()["checker_sha"])
    token=secrets.token_urlsafe(32);origin=f"http://127.0.0.1:{args.port}"
    server=ThreadingHTTPServer(("127.0.0.1",args.port),create_handler(projects,checker,token,origin))
    print(origin,flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--port",type=int,default=8765);p.add_argument("--demo",default=ROOT/"editor-demo.sqlite");p.add_argument("--master",default=ROOT/"editor-master.sqlite");p.add_argument("--checker",default=ROOT/"tooling/bind-seed");p.add_argument("--contract",default=ROOT/"editor/business-contract.json")
    serve(p.parse_args())
