#!/usr/bin/env python3
"""Optional read-only goal companion using exact original V181 Studio backend."""
import argparse,hashlib,importlib.util,json,os,re,stat,sys
from pathlib import Path
sys.dont_write_bytecode=True
os.environ["PYTHONDONTWRITEBYTECODE"]="1"
HERE=Path(__file__).resolve().parent
PINS={"source_local_studio.py":"1453ecb1b916d3cc7c60d5181d50dc138e16eb583f75b14b3ef33129108d828b","source_local_flow_panel.py":"f0e6d4647bb9294d66ed96222e83ec30ae675a7ebb58222561b6a92901a8e524","source_local_graph_clipboard.py":"700b44b4a1fedb38da127f43e6f3754b4ace469e9efd624617109428bc4c0b32","source_local_sticky_notes.py":"37f1acd2eb735ed83049a38566ac4ac3457a1ddc9ac7f541d41d731e12618ed0"}
def need(x,msg):
    if not x:raise ValueError(msg)
def exact(d,keys):need(type(d)is dict and set(d)==set(keys),"exact goal fields")
def canonical(d):return json.dumps(d,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def sha(d):return hashlib.sha256(d).hexdigest()
def capture(p,limit=1024*1024):
    need(p.is_absolute()and p.resolve(strict=True)==p,"exact absolute path")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and a.st_size<=limit,"bounded single-link regular file")
        with os.fdopen(os.dup(fd),"rb")as f:r=f.read(limit+1)
        sig=lambda z:(z.st_dev,z.st_ino,z.st_mode,z.st_size,z.st_nlink,z.st_ctime_ns,z.st_mtime_ns)
        need(len(r)==a.st_size and sig(a)==sig(os.fstat(fd))==sig(p.lstat())and p.resolve()==p,"file changed");return r,sig(a)
    finally:os.close(fd)
def digest(x):return isinstance(x,str)and re.fullmatch("[0-9a-f]{64}",x)is not None
def load_original(d):
    need(d.is_absolute()and d.resolve()==d,"exact original Studio root")
    captured={k:capture(d/k)for k in PINS}
    need(all(sha(captured[k][0])==v for k,v in PINS.items()),"exact original Studio backend component identity")
    sys.path.insert(0,str(d))
    import source_local_studio as orig
    need(Path(orig.__file__)==d/"source_local_studio.py"and all(Path(sys.modules[k[:-3]].__file__)==d/k for k in PINS),"exact imported original Studio closure")
    def watch():need(all(capture(d/k)==v for k,v in captured.items()),"original Studio module changed")
    watch();return orig,watch
def package_shape(p,pin):
    exact(p,("schema","program","checked_ir_sha256","goal_result_sha256","intent","mapping","graph_links","static_checks","approval_granted"))
    need(p["schema"]=="bind-studio-goal-package-v1"and p["program"]==pin and p["approval_granted"]is False and digest(p["checked_ir_sha256"])and digest(p["goal_result_sha256"]),"same explicit current Pin and goal package")
    need(len(canonical(p))<=65536,"bounded goal package")
    need(type(p["mapping"])is list and type(p["graph_links"])is list and 1<=len(p["mapping"])==len(p["graph_links"])<=32,"bounded exact role mapping")
    rows={};links={}
    for z in p["mapping"]:
        exact(z,("role","node_id","node_sha256"));need(type(z["role"])is str and 1<=len(z["role"])<=128 and z["role"]not in rows and re.fullmatch("N[1-9][0-9]*",z["node_id"])and digest(z["node_sha256"]),"unique role/stable anchor")
        rows[z["role"]]=z
    need(len({z["node_id"]for z in rows.values()})==len(rows),"distinct stable role anchors")
    for z in p["graph_links"]:
        exact(z,("role","node_id","node_sha256","definition_id","callee"))
        r=rows.get(z["role"]);need(r and z["role"]not in links and z["node_id"]==r["node_id"] and z["node_sha256"]==r["node_sha256"] and all(type(z[k])is str and 1<=len(z[k])<=512 for k in("definition_id","callee")),"exact graph navigation mapping")
        links[z["role"]]=z
    roles=set()
    need(type(p["intent"])is dict and 1<=len(p["intent"])<=8,"bounded explicit independent cases")
    for c in p["intent"].values():
        exact(c,("counts","relations"));need(type(c["counts"])is dict and set(c["counts"])==set(rows)and type(c["relations"])is list,"all explicit role counts")
        roles.update(c["counts"])
    need(roles==set(rows),"all roles explicitly mapped")
    return rows,links
def make_session_class(orig,watch):
    class GoalSession(orig.Session):
        def __init__(self,cli,loc,pin,work,mode):
            need(mode in ("flow","graph"),"explicit read-only mode")
            self.goal_mode=mode;self.prefill=None;self.goal_checked=None
            super().__init__(cli,loc,pin,work,False,flow_only=mode=="flow")
        def route(self,path,b):
            watch()
            if self.goal_mode=="flow":
                if path=="/api/flow-catalog":
                    self.prefill=None;return super().route(path,b)
                if path=="/api/goal-prefill":return self.goal_prefill(b)
                if path=="/api/flow-compare":
                    need(self.prefill is not None and b.get("mapping")==self.prefill["mapping"] and b.get("intent_token")==self.prefill["intent_token"],"explicit current goal prefill must match; compare still requires separate confirmation")
                    z=super().route(path,b)
                    runtime=z["status"];static=self.prefill["static_status"]
                    need(runtime in ("MATCH","CONFLICT","UNKNOWN") and static in ("MATCH","CONFLICT","UNKNOWN"),"explicit original runtime/static observation statuses")
                    overall="CONFLICT" if "CONFLICT" in (runtime,static) else "UNKNOWN" if "UNKNOWN" in (runtime,static) else "MATCH"
                    return {**z,"runtime_status":runtime,"independent_static_checks":self.prefill["static_checks"],"independent_static_status":static,"goal_status":overall,"goal_package_sha256":self.prefill["package_sha256"],"static_scope":"checked current static catalogue only; original runtime receipt unchanged"}
                if path=="/api/check":return super().route(path,b)
                raise ValueError("goal flow-only mode exposes no graph/edit routes")
            if path=="/api/goal-open-node":return self.goal_open(b)
            if path=="/api/check":return super().route(path,b)
            raise ValueError("goal graph-only mode exposes no flow/edit routes")
        def goal_prefill(self,b):
            exact(b,("catalog_token","package"));self.prefill=None;self.flow_panel.intent=None;p=b["package"];rows,links=package_shape(p,self.pin)
            z=self.flow_panel.current(b["catalog_token"]);cat=z["catalog"]
            need(cat["checked_ir_sha256"]==p["checked_ir_sha256"]==self.call("check")["core"]["checked_ir_sha256"],"current checked IR changed")
            anchors={a["node_id"]:a for a in cat["anchors"]}
            for k,r in rows.items():
                a=anchors.get(r["node_id"]);l=links[k]
                need(a and a["node_sha256"]==r["node_sha256"] and a["caller"]==l["definition_id"] and a["callee"]==l["callee"],"stale or mismatched explicit current role anchor")
            checks=[]
            need(type(p["static_checks"])is list and 1<=len(p["static_checks"])<=32,"explicit independent static edge checks")
            for x in p["static_checks"]:
                exact(x,("edge","expected_present","actual_present","status"));e=x["edge"];exact(e,("caller","callee","caller_module","callee_module","boundary"))
                need(type(x["expected_present"])is bool,"explicit static expectation")
                known=any(a["caller"]==e["caller"]and a["caller_module"]==e["caller_module"]for a in cat["anchors"]);found=any(all(a.get(k)==v for k,v in e.items())for a in cat["anchors"])
                state="UNKNOWN"if not known else"MATCH"if found==x["expected_present"]else"CONFLICT"
                q={"edge":e,"expected_present":x["expected_present"],"actual_present":found if known else None,"status":state}
                need(q==x,"static target result changed; re-observe before prefilling");checks.append(q)
            ss="CONFLICT"if any(z["status"]=="CONFLICT"for z in checks)else"UNKNOWN"if any(z["status"]=="UNKNOWN"for z in checks)else"MATCH"
            intent=super().route("/api/flow-intent",{"catalog_token":b["catalog_token"],"intent_text":canonical(p["intent"]).decode()+"\n"})
            need(set(intent["roles"])==set(rows),"original independent intent roles differ")
            mapping=[rows[k]for k in intent["roles"]]
            self.prefill={"mapping":mapping,"intent_token":intent["intent_token"],"static_checks":checks,"static_status":ss,"package_sha256":sha(canonical(p))}
            return {**intent,"catalog_token":b["catalog_token"],"mapping":mapping,"static_checks":checks,"static_status":ss,"package_sha256":self.prefill["package_sha256"],"execution_performed":False,"readonly_compare_confirmed":False,"approval_granted":False}
        def goal_open(self,b):
            exact(b,("package","role"));p=b["package"];_,links=package_shape(p,self.pin);z=links.get(b["role"]);need(z,"explicit goal role")
            checked=self.call("check")["core"];need(checked["checked_ir_sha256"]==p["checked_ir_sha256"],"current checked graph differs")
            x=super().route("/api/query",{"action":"node","node_id":z["node_id"]});n=x["node"]
            need(n["node_id"]==z["node_id"]and n["node_sha"]==z["node_sha256"]and n["definition_id"]==z["definition_id"]and n["value"]["op"]=="call"and n["value"]["target"]==z["callee"],"actual current graph node identity differs")
            # Resolve the actual source-to-parameter edges through original static
            # reverse refs and actual callee ports, not pretty-path guessing.
            refs=super().route("/api/query",{"action":"refs","definition_id":z["callee"]})
            ports=super().route("/api/query",{"action":"ports","definition_id":z["callee"]})
            need(refs["program"]==ports["program"]==self.pin and refs.get("next_cursor")is None,"complete current static reference inventory required")
            matches=[r for r in refs["calls"]if r["call_node_id"]==z["node_id"]]
            need(len(matches)==1 and matches[0]["owner"]==z["definition_id"]and matches[0]["old_node_sha"]==z["node_sha256"],"exact stable current call reference")
            portmap={r["port_identity"]:r for r in ports["ports"]};edges=matches[0]["evaluation_edges"]
            need(len(portmap)==len(ports["ports"])and len(edges)==len(n["value"]["args"])and all(e["port_identity"]in portmap for e in edges),"complete current argument-to-port identity")
            connections=[{"argument_node_id":e["argument_node_id"],"evaluation_index":e["evaluation_index"],"port_id":e["port_identity"],"port_name":portmap[e["port_identity"]]["abi_name"],"port_type":portmap[e["port_identity"]]["type"]}for e in edges]
            # Independent targets are supplied, not computed from implementation.
            # Show their case counts/order beside the currently opened node.
            expected=[]
            for cid,c in sorted(p["intent"].items()):
                count=c["counts"][z["role"]];need(type(count)is int and 0<=count<=1024,"explicit independent role count")
                rels=[]
                for edge in c["relations"]:
                    need(type(edge)is list and len(edge)==2 and all(k in links for k in edge),"explicit independent role order")
                    if z["role"]in edge:rels.append(edge)
                expected.append({"case_id":cid,"required_count":count,"independent_order_pairs":rels})
            related=[]
            for k,l in sorted(links.items()):
                if k==z["role"]:continue
                relation="caller_of_current_definition"if l["callee"]==z["definition_id"]else"same_def"if l["definition_id"]==z["definition_id"]else"inside_callee"if l["definition_id"]==z["callee"]else None
                if relation is None:continue
                # A supplied role relation is not sufficient. Check the
                # actual current stable node before offering navigation.
                try:r=super().route("/api/query",{"action":"node","node_id":l["node_id"]})["node"]
                except orig.EngineError as ex:
                    if ex.result.get("code")=="E_REFERENCE" and not self.halted:
                        related.append({"role":k,"status":"UNKNOWN","reason":"current node unavailable"});continue
                    raise
                ok=(r["node_id"]==l["node_id"]and r["node_sha"]==l["node_sha256"]and r["definition_id"]==l["definition_id"]and r["value"].get("op")=="call"and r["value"].get("target")==l["callee"])
                related.append({"role":k,"relation":relation,"status":"VERIFIED_CURRENT_STATIC"if ok else"UNKNOWN","node_id":l["node_id"],"node_sha256":l["node_sha256"],"definition_id":l["definition_id"],"callee":l["callee"]}if ok else{"role":k,"status":"UNKNOWN","reason":"supplied stable link no longer matches"})
            return {"ok":True,"program":self.pin,"role":z["role"],"node":n,"readonly":True,"approval_granted":False,"goal_note":{"scope":"explicit supplied independent expectations, not current runtime proof","role":z["role"],"cases":expected},"verified_connections":connections,"related_goal_nodes":related,"navigation_scope":"current static nodes and argument ports only; no execution or business-equivalence claim"}
    return GoalSession
def main():
    a=argparse.ArgumentParser(description=__doc__)
    for k in ("original-studio","bind","bind-sha256","locator","pin","session-dir","mode"):a.add_argument("--"+k,required=True)
    a.add_argument("--port",type=int,default=0)
    x=a.parse_args();od=Path(x.original_studio);orig,watch=load_original(od);b=Path(x.bind)
    need(digest(x.bind_sha256)and sha(capture(b)[0])==x.bind_sha256,"explicit trusted original CLI")
    loc,pin,work=(Path(z)for z in (x.locator,x.pin,x.session_dir))
    need(all(z.is_absolute()and z.resolve()==z for z in (loc,pin,work))and work.parent.is_dir()and not os.path.lexists(work) and not any(work.is_relative_to(z)for z in (loc.parent,pin.parent,b.parent.parent,od,HERE)),"new independent session evidence directory outside graph and tool")
    need(not os.path.lexists(loc.parent/"program.sqlite-wal") or (loc.parent/"program.sqlite-wal").lstat().st_size==0,"nonempty WAL not admitted by this optional companion")
    capture(loc);capture(pin)
    assets={p:capture(HERE/p)[0]for p in ("goal-studio.html","goal-studio.js")}
    class Handler(orig.Handler):
        def do_GET(self):
            if self.path in ("/","/goal-studio.js"):
                if not self.authorized(False):return self.reply(403,orig.j({"ok":False,"code":"E_AUTH"}))
                return self.reply(200,assets["goal-studio.html"if self.path=="/"else"goal-studio.js"],"text/html; charset=utf-8"if self.path=="/"else"application/javascript; charset=utf-8")
            return super().do_GET()
    s=make_session_class(orig,watch)(b,x.locator,x.pin,x.session_dir,x.mode)
    with orig.ThreadingHTTPServer(("127.0.0.1",x.port),Handler)as server:
        server.session=s;server.host="127.0.0.1:"+str(server.server_port)
        print("http://"+server.host,flush=True);server.serve_forever()
if __name__=="__main__":main()
