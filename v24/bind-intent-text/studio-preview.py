#!/usr/bin/env python3
"""Project one already observed independent flow goal into current Studio data shapes.
No server, graph edits, token generation, automatic UI confirmation or authority.
"""
import argparse, hashlib, json, os, stat
from pathlib import Path
def need(x,m):
    if not x:raise ValueError(m)
def sha(x):return hashlib.sha256(x).hexdigest()
def enc(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
def capture(p):
    need(p.is_absolute()and p.resolve(strict=True)==p,"exact absolute file required")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        st=os.fstat(fd);need(stat.S_ISREG(st.st_mode)and st.st_nlink==1 and st.st_size<=4*1024*1024,"bounded single regular file")
        with os.fdopen(os.dup(fd),"rb")as f:r=f.read(4*1024*1024+1)
        sig=lambda q:(q.st_dev,q.st_ino,q.st_mode,q.st_nlink,q.st_size,q.st_mtime_ns,q.st_ctime_ns)
        need(len(r)==st.st_size and sig(st)==sig(os.fstat(fd))==sig(p.lstat())and p.resolve()==p,"input changed")
        return r,sig(st)
    finally:os.close(fd)
def parse(raw):
    def pairs(x):
        d={}
        for k,v in x:need(k not in d,"duplicate JSON field");d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError("invalid JSON constant")))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("goal-directory","goal-result-sha256","pin","output"):p.add_argument("--"+k,required=True)
    a=p.parse_args()
    try:
        g=Path(a.goal_directory);out=Path(a.output);pinpath=Path(a.pin)
        need(g.is_absolute()and g.resolve()==g and g.is_dir()and out.is_absolute()and out.resolve()==out and out.parent.is_dir()and not os.path.lexists(out)and not out.is_relative_to(g)and not out.is_relative_to(pinpath.parent),"new external preview directory")
        files={k:g/k for k in ("goal-result.json","intent.json","catalog.stdout","reference.json","observe.stdout","static.json")}
        files["pin"]=pinpath;raw={k:capture(v)for k,v in files.items()}
        j=lambda k:parse(raw[k][0])
        goal,intent,cat,ref,report,st,pin=(j(k)for k in("goal-result.json","intent.json","catalog.stdout","reference.json","observe.stdout","static.json","pin"))
        need(sha(raw["goal-result.json"][0])==a.goal_result_sha256 and goal["schema"]=="bind-goal-observation-entry-v1" and goal["ok"]is True and goal["approval_granted"]is False and goal["database_write"]is False and goal["committed"]is False,"exact completed read-only goal result")
        need(goal["program"]==cat["program"]==report["program"]==st["program"]==pin and cat["catalog"]==report["catalog"] and cat["status"]=="STATIC_CATALOG_ONLY" and cat["execution_performed"]is False and report["source_local_read_only"]is True and report["database_write"]is False and report["approval_granted"]is False,"same actual as-of Pin and checked flow catalogue")
        steps={z["step"]:z for z in goal["steps"]}
        need(steps["catalog"]["stdout_sha256"]==sha(raw["catalog.stdout"][0])and steps["observe"]["stdout_sha256"]==sha(raw["observe.stdout"][0])and report["independent_reference_sha256"]==sha(raw["reference.json"][0]),"actual goal catalog/observation/reference receipt digests")
        need(intent["schema"]=="bind-independent-fulfillment-intent-v1" and ref["schema"]=="bind.standard-locked-call-flow-reference-v1","explicit flow intent only; no search conversion")
        anchors=cat["catalog"]["anchors"];roles=intent["roles"];cases=intent["cases"];selected={}
        static_checks=[]
        for x in intent["static_edges"]:
            edge=x["edge"];need(set(edge)=={"caller","callee","caller_module","callee_module","boundary"}and type(x["present"])is bool,"exact explicit static edge goal")
            known=any(r["caller"]==edge["caller"]and r["caller_module"]==edge["caller_module"]for r in anchors)
            found=any(all(r.get(k)==v for k,v in edge.items())for r in anchors)
            state="UNKNOWN"if not known else"MATCH"if found==x["present"]else"CONFLICT"
            static_checks.append({"edge":edge,"expected_present":x["present"],"actual_present":found if known else None,"status":state})
        static_status="CONFLICT"if any(z["status"]=="CONFLICT"for z in static_checks)else"UNKNOWN"if any(z["status"]=="UNKNOWN"for z in static_checks)else"MATCH"
        need(st["checks"]==static_checks and st["status"]==static_status and goal["detail"]["static_status"]==st["status"] and goal["detail"]["flow_status"]==report["status"],"exact independent static/flow status; no inferred or changed target")

        for k,v in roles.items():
            need(type(v)is dict and set(v)=={"caller","callee","caller_module","callee_module","boundary"},"exact authored stable role selector")
            hits=[r for r in anchors if all(r.get(p)==q for p,q in v.items())]
            need(len(hits)==1,"missing or ambiguous role: "+k)
            selected[k]=hits[0]
        need(len({v["node_id"]for v in selected.values()})==len(selected),"one distinct stable node per Studio role")
        mapping=[{"role":k,"node_id":v["node_id"],"node_sha256":v["node_sha256"]}for k,v in sorted(selected.items())]
        expected=[]
        for cid,c in cases.items():
            need(set(c)=={"counts","relations"}and set(c["counts"])==set(roles),"every role count explicit")
            expected.append({"case_id":cid,"occurrences":[{"node_id":selected[k]["node_id"],"node_sha256":selected[k]["node_sha256"],"count":v}for k,v in c["counts"].items()],"relations":[{"from":selected[x]["node_id"],"to":selected[y]["node_id"],"kind":"same_direct_parent_return_before_activation"}for x,y in c["relations"]]})
        need(ref=={"schema":"bind.standard-locked-call-flow-reference-v1","cases":expected},"exact original stable reference re-expression")
        by={z["case_id"]:z for z in report["actual_cases"]};need(set(by)==set(cases)and len(by)==len(report["actual_cases"]),"actual original case inventory")
        graph=[]
        for k,v in sorted(selected.items()):
            r={"role":k,"node_id":v["node_id"],"expected_node_sha256":v["node_sha256"],"caller":v["caller"],"callee":v["callee"],"source_path":v["source_path"],"checked_pc":v["checked_pc"],"graph_query_body":{"action":"node","node_id":v["node_id"]},"observations":[]}
            for cid,c in by.items():
                matches=[z for z in c.get("occurrence_reference",[])if z["node_id"]==v["node_id"]]
                need(len(matches)<=1,"ambiguous actual occurrence row")
                if c.get("complete_validated_lifecycle")is not True or c.get("actual_source_ir_agreement")is not True or not matches:
                    r["observations"].append({"case_id":cid,"status":"UNKNOWN"});continue
                m=matches[0];r["observations"].append({"case_id":cid,"status":m["status"],"actual":m["actual"],"expected":m["expected"]})
            graph.append(r)
        preview={"schema":"bind-studio-readonly-goal-preview-v1","program":pin,"checked_ir_sha256":cat["catalog"]["checked_ir_sha256"],"as_of_completed_goal_sha256":a.goal_result_sha256,"flow_status":report["status"],"static_status":st["status"],"static_edges_not_expressed_by_studio_flow_panel":st["checks"],"roles":graph,"studio_preview_only":True,"current_graph_recheck_required":True,"approval_granted":False,"committed":False,"database_write":False,"live_browser_or_api_used":False,"automatic_mapping_confirmation":False}
        need(all(capture(files[k])==v for k,v in raw.items()),"captured goal evidence changed")
        package={"schema":"bind-studio-goal-package-v1","program":pin,"checked_ir_sha256":cat["catalog"]["checked_ir_sha256"],"goal_result_sha256":a.goal_result_sha256,"intent":cases,"mapping":mapping,"graph_links":[{"role":z["role"],"node_id":z["node_id"],"node_sha256":z["expected_node_sha256"],"definition_id":z["caller"],"callee":z["callee"]}for z in graph],"static_checks":st["checks"],"approval_granted":False}
        out.mkdir(mode=0o700)
        for name,obj in (("studio-intent.json",cases),("studio-mapping.json",mapping),("graph-preview.json",preview),("studio-goal-package.json",package)):
            with (out/name).open("xb")as f:f.write(enc(obj)+b"\n")
        print(enc({"ok":True,"program":pin,"status":"AS_OF_PREVIEW","flow_status":report["status"],"roles":len(graph),"cases":len(cases),"approval_granted":False,"output":str(out)}).decode());return 0
    except (OSError,ValueError,KeyError,TypeError)as e:
        print(enc({"ok":False,"status":"REFUSED","reason":str(e),"approval_granted":False}).decode());return 2
if __name__=="__main__":raise SystemExit(main())
