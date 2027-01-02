#!/usr/bin/env python3
"""One bounded current-Pin graph focus for AI; original queries plus explicit goal roles."""
import argparse,hashlib,json,os,stat,subprocess,sys
from pathlib import Path
ENV={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"}
def need(x,m):
    if not x:raise ValueError(m)
def sha(x):return hashlib.sha256(x).hexdigest()
def encode(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def capture(p,limit=1024*1024):
    need(p.is_absolute()and p.resolve(strict=True)==p,"exact absolute input")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and a.st_size<=limit,"bounded singly linked regular file required")
        with os.fdopen(os.dup(fd),"rb")as f:r=f.read(limit+1)
        sig=lambda z:(z.st_dev,z.st_ino,z.st_mode,z.st_size,z.st_nlink,z.st_mtime_ns,z.st_ctime_ns)
        need(len(r)==a.st_size and sig(a)==sig(os.fstat(fd))==sig(p.lstat())and p.resolve()==p,"input changed")
        return r,sig(a)
    finally:os.close(fd)
def parse(raw):
    def pairs(rows):
        d={}
        for k,v in rows:need(k not in d,"duplicate JSON field");d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError("invalid JSON constant")))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--context",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--definition-id");p.add_argument("--node-id");p.add_argument("--port-id")
    p.add_argument("--goal-package",type=Path);p.add_argument("--goal-package-sha256")
    a=p.parse_args()
    try:
        need(bool(a.definition_id or a.node_id)and not(a.node_id and a.port_id)and(not a.port_id or a.definition_id),"explicit definition, node, or definition+port")
        need(bool(a.goal_package)==bool(a.goal_package_sha256),"explicit goal package and SHA together")
        ctxcap=capture(a.context,65536);ctx=parse(ctxcap[0])
        need(type(ctx)is dict and set(ctx)=={"schema","repo","learning","locator","pin"}and ctx["schema"]=="bindlang-source-local-context-v1","explicit current graph context")
        repo,learning,loc,pf=(Path(ctx[k])for k in("repo","learning","locator","pin"));need(all(v.is_absolute()and v.resolve()==v for v in(repo,learning,loc,pf)),"exact context paths")
        launch=repo/"bindlang";lc=capture(launch);need(sha(lc[0])=="9fb0b4860516c3d90063e8192085a8574e36d358aee50079fb6cadb53b358c62","exact current public launcher")
        guide=repo/"v24/bind-graph-guide/graph-guide.py";gc=capture(guide);need(sha(gc[0])=="6b55070229a35de1a17edf98d006f1ef4b4f03ce6e90e4f9bdd15ce9efb9e87b","exact current graph-guide helper")
        inputs={a.context:ctxcap,launch:lc,guide:gc,loc:capture(loc),pf:capture(pf),loc.parent/"program.sqlite":capture(loc.parent/"program.sqlite",64*1024*1024),loc.parent/"policy.json":capture(loc.parent/"policy.json")}
        wal=loc.parent/"program.sqlite-wal"
        if os.path.lexists(wal):inputs[wal]=capture(wal,0)
        pin=parse(inputs[pf][0]);out=a.output
        need(out.is_absolute()and out.resolve()==out and out.parent.is_dir()and not os.path.lexists(out)and not any(out.is_relative_to(v)for v in (loc.parent,repo,learning)),"new external result directory")
        goal=None
        if a.goal_package:
            cap=capture(a.goal_package,65536);inputs[a.goal_package]=cap;need(sha(cap[0])==a.goal_package_sha256,"exact explicit goal digest")
            goal=parse(cap[0]);need(goal["schema"]=="bind-studio-goal-package-v1" and goal["program"]==pin and goal["approval_granted"]is False,"goal belongs to selected current Pin; no inferred migration")
        def watch():
            need(all(capture(v,64*1024*1024 if v.name=="program.sqlite"else 0 if v==wal else 1024*1024)==z for v,z in inputs.items())and(wal in inputs or not os.path.lexists(wal)),"captured input or authority changed")
        watch();out.mkdir(mode=0o700);seq=0
        def call(cmd,name):
            nonlocal seq
            watch();seq+=1;r=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=120,env=ENV);watch()
            (out/f"{seq:02d}-{name}.stdout").write_bytes(r.stdout);(out/f"{seq:02d}-{name}.stderr").write_bytes(r.stderr)
            need(len(r.stdout)<=1024*1024 and len(r.stderr)<=65536,"bounded original response")
            z=parse(r.stdout)
            if r.returncode or z.get("ok")is not True:raise RuntimeError(encode({"original_code":z.get("code"),"error":z.get("error",z.get("reason"))}))
            return z
        info=call([sys.executable,"-B",launch,"--context",a.context,"tool-info"],"tool-info")
        need(info["source_aggregate"]=="09323715f697dce7248789717c8419b815e7865ce937f5d059abb259f8370345"and info["official_install"]is False and info["authority_granted"]is False,"actual verified current 521 toolset")
        b=Path(info["bind_executable"]);inputs[b]=capture(b);need(sha(inputs[b][0])=="0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd","exact current original CLI")
        # Existing graph-guide dispatch for node/ports/refs/affected, direct
        # original relation only for a selected definition. No full graph reads.
        def graph(name,*args):
            v=call([sys.executable,"-B",guide,"--bind",b,"--locator",loc,"--pin",pf,"--max-bytes","32768",name,*args],name)
            need(v["program"]==pin,"same current graph Pin");return v
        def relation(name,fields):
            q=out/f"request-{seq+1}.json";q.write_text(encode({"relation":name,"max_bytes":32768,**fields}))
            v=call([b,"project","source-local","query","--locator",loc,"--local-pin",pf,"--request-file",q],name)
            need(v["program"]==pin,"same current graph Pin");return v
        selected=None;f=a.definition_id
        if a.node_id:
            selected=graph("node",a.node_id)["node"];need(selected["node_id"]==a.node_id and (f is None or f==selected["definition_id"]),"exact node owner; no guessed definition")
            f=selected["definition_id"]
        d=relation("standard-definition",{"definition_id":f});need(d["definition_id"]==f,"exact current definition")
        ports=graph("ports",f)["ports"];refs=graph("refs",f)
        if a.port_id:need(len([v for v in ports if v["port_identity"]==a.port_id])==1,"unknown actual PortID")
        affected=graph("affected","--node-id",a.node_id)if a.node_id else graph("affected","--definition-id",f)
        need(affected["analysis_only"]is True and affected["approval_granted"]is False,"original static affected query")
        def project_call(r):
            return {"owner":r["owner"],"node_id":r["call_node_id"],"node_sha256":r["old_node_sha"],"evaluation_edges":[{k:e[k]for k in ("argument_node_id","evaluation_index","name","port_identity")}for e in r["evaluation_edges"]]}
        refrows=[project_call(z)for z in refs["calls"] if not a.port_id or any(e["port_identity"]==a.port_id for e in z["evaluation_edges"])]
        nodeview=None;targetrefs=None
        if selected:
            nodeview={k:selected[k]for k in ("node_id","node_sha","definition_id","kind","path")}
            v=selected["value"]
            if type(v)is dict and v.get("op")=="call":
                target=v["target"];nodeview["call_target"]=target;targetrefs=graph("refs",target)
                rr=[z for z in targetrefs["calls"]if z["call_node_id"]==a.node_id]
                need(len(rr)==1 and rr[0]["old_node_sha"]==selected["node_sha"]and rr[0]["owner"]==f,"exact current selected call backlink")
                nodeview["call_connections"]=project_call(rr[0])["evaluation_edges"]
        verified={z["call_node_id"]:(z["old_node_sha"],z["owner"],f)for z in refs["calls"]}
        if targetrefs is not None:
            verified.update({z["call_node_id"]:(z["old_node_sha"],z["owner"],nodeview["call_target"])for z in targetrefs["calls"]})
        if selected and nodeview.get("call_target"):verified[selected["node_id"]]=(selected["node_sha"],selected["definition_id"],nodeview["call_target"])
        goalview=None
        if goal:
            checked=call([b,"project","source-local","check","--locator",loc,"--local-pin",pf],"check-goal-binding")
            need(checked["program"]==pin and checked["core"]["checked_ir_sha256"]==goal["checked_ir_sha256"],"goal checked IR differs from current actual graph")
            goalroles=[];links=goal["graph_links"];mapping={z["role"]:z for z in goal["mapping"]}
            need(len(links)==len(mapping)<=32 and len({z["role"]for z in links})==len(links),"bounded exact explicit goal roles")
            for z in links:
                m=mapping[z["role"]];need(m["node_id"]==z["node_id"]and m["node_sha256"]==z["node_sha256"],"goal mapping/link differs")
                relevant=(z["node_id"]==a.node_id or z["definition_id"]==f or z["callee"]==f)
                if not relevant:continue
                if a.port_id and not any(r["node_id"]==z["node_id"]for r in refrows):continue
                verified_now=verified.get(z["node_id"])==(z["node_sha256"],z["definition_id"],z["callee"])
                # Bounded local outgoing role check if not already a real backlink.
                if not verified_now and len(goalroles)<8:
                    n=graph("node",z["node_id"])["node"];verified_now=n["node_sha"]==z["node_sha256"]and n["definition_id"]==z["definition_id"]and n["value"].get("op")=="call"and n["value"].get("target")==z["callee"]
                if len(goalroles)>=8:break
                cases=[{"case_id":cid,"expected_count":c["counts"][z["role"]],"expected_order_pairs":[p for p in c["relations"]if z["role"]in p]}for cid,c in sorted(goal["intent"].items())]
                goalroles.append({"role":z["role"],"node_id":z["node_id"],"node_sha256":z["node_sha256"],"definition_id":z["definition_id"],"callee":z["callee"],"attachment":"VERIFIED_CURRENT_STATIC"if verified_now else"UNKNOWN","independent_expectations":cases if verified_now else[]})
            static=[]
            for x in goal["static_checks"]:
                e=x["edge"]
                if f in(e["caller"],e["callee"])or (nodeview and nodeview.get("call_target")in(e["caller"],e["callee"])):
                    static.append({"edge":e,"expected_present":x["expected_present"],"scope":"explicit independent static expectation; not fresh validation"})
            goalview={"scope":"explicit independent goal roles/expectations, not program approval or current runtime proof","roles":goalroles,"static_expectations":static,"actual_checked_ir_sha256":checked["core"]["checked_ir_sha256"],"other_roles_not_loaded":True}
        def portrow(v):return {k:v[k]for k in("port_identity","abi_name","type")}
        report={"ok":True,"program":pin,"definition":{"definition_id":d["definition_id"],"definition_sha256":d["definition_sha256"]},"node":nodeview,"ports":[portrow(v)for v in ports if not a.port_id or v["port_identity"]==a.port_id][:16],"port_count":len(ports),"ports_display_complete":bool(a.port_id or len(ports)<=16),"callers":refrows[:8],"caller_count":len(refrows),"callers_complete":refs.get("next_cursor")is None and len(refrows)<=8,"other_reference_counts":{k:len(refs[k])for k in("closures","dynamic","type_refs")},"affected_static":{"definitions":affected["affected_definitions"][:16],"definition_count":len(affected["affected_definitions"]),"definitions_display_complete":len(affected["affected_definitions"])<=16,"complete_static_call_walk":affected["complete_static_call_walk"],"potential_gate_case_ids":affected["potential_gate_case_ids"][:16],"potential_gate_case_count":len(affected["potential_gate_case_ids"]),"potential_gate_cases_display_complete":len(affected["potential_gate_case_ids"])<=16,"original_full_check_and_gate_required":True},"independent_goal":goalview,"all_inputs_proved":False,"approval_granted":False,"database_write":False}
        # A bounded card; raw exact receipts retained privately for troubleshooting.
        need(len(encode(report).encode())<=16384,"focus exceeds 16KiB; narrow to node or port")
        watch();(out/"focus.json").write_text(encode(report));print(encode(report));return 0
    except (OSError,ValueError,TypeError,KeyError,RuntimeError,subprocess.SubprocessError)as e:
        print(encode({"ok":False,"status":"REFUSED","reason":str(e),"approval_granted":False}));return 2
if __name__=="__main__":raise SystemExit(main())
