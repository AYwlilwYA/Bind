#!/usr/bin/env python3
"""Finite declared root domain -> actual local activations (read-only)."""
import argparse, importlib.util, itertools, json, os, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode=True
# A bundled, reviewed helper: exact file bytes required by deployment manifest.
spec=importlib.util.spec_from_file_location("observed",Path(__file__).with_name("schema5-observe.py"))
h=importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
R=h.require
def product(d,max_count):
    R(type(d) is dict and 1<=len(d)<=8,"explicit finite root/local domain")
    n=1
    for v in d.values():
        R(type(v)is list and 1<=len(v)<=16 and all(type(x)in(bool,int,str) for x in v) and len({h.canonical_sha(x)for x in v})==len(v),"distinct explicit domain values")
        n*=len(v)
    R(n<=max_count,"finite domain limit exceeded")
    return {h.canonical_sha(dict(zip(d,z))):dict(zip(d,z))for z in itertools.product(*d.values())}
def obs_scalar(t,v):
    if t=="text":return type(v)is str and len(v.encode())<=256
    return h.scalar(t,v)
def main():
    a=argparse.ArgumentParser(description=__doc__)
    for k in ("bind","bind-sha256","locator","pin","goal","prior-report","prior-report-sha256","output"):a.add_argument("--"+k,required=True)
    a.add_argument("--trace-limit",type=int,default=16384)
    x=a.parse_args(); paths={k:Path(getattr(x,k))for k in ("bind","locator","pin","goal","prior_report")};out=Path(x.output)
    try:
        locdir=paths["locator"].parent
        R(out.is_absolute() and out.resolve()==out and out.parent.is_dir() and not os.path.lexists(out) and not out.is_relative_to(locdir) and not out.is_relative_to(paths["bind"].parent.parent),"fresh private output outside original graph/tool")
        paths["policy"]=locdir/"policy.json";paths["db"]=locdir/"program.sqlite"
        data={k:h.bounded(p,64*1024*1024 if k=="db" else 2*1024*1024)for k,p in paths.items()}
        def j(k):return h.parse(data[k][0])
        R(h.sha(data["bind"][0])==x.bind_sha256 and data["bind"][1][2]&0o111,"explicit trusted CLI digest")
        loc,pin,goal,prior,policy=(j(k)for k in ("locator","pin","goal","prior_report","policy"))
        R(h.exact_pin(pin) and loc["schema"]=="bind-local-source-development-locator-v1" and loc["store_id"]==pin["store_id"] and h.sha(data["policy"][0])==loc["policy_raw_sha256"],"same original local source authority")
        R(h.sha(data["prior_report"][0])==x.prior_report_sha256,"explicit prior observation report digest")
        R(1<=x.trace_limit<=16384,"bounded trace limit")
        wal=locdir/"program.sqlite-wal";shm=locdir/"program.sqlite-shm"
        def sidecar():
            w=h.bounded(wal,0) if os.path.lexists(wal)else None
            if os.path.lexists(shm):h.bounded(shm,32768)
            return w
        wa=sidecar()
        def watch():
            R(all(h.bounded(p,64*1024*1024 if k=="db" else 2*1024*1024)==data[k]for k,p in paths.items()) and sidecar()==wa,"protected original bytes/identity changed")
        R(set(goal)=={"schema","selected_definition","branch_source_path","reference","root_domain","local_domain","previous_local_observed","cases"} and goal["schema"]=="bind-independent-root-witness-v1" and type(goal["reference"])is str and bool(goal["reference"]),"explicit independent root intent")
        root_set=product(goal["root_domain"],8);local_set=product(goal["local_domain"],256)
        R(type(goal["cases"])is list and len(goal["cases"])==len(root_set),"one independently supplied reference per exact finite root input")
        cases={};seen=set()
        for c in goal["cases"]:
            R(type(c)is dict and set(c)=={"case_id","root_args","expected_root_return","expected_local"} and type(c["case_id"])is str and c["case_id"] not in cases,"unique explicit root case")
            key=h.canonical_sha(c["root_args"]);R(key in root_set and key not in seen,"exact complete declared root product");seen.add(key)
            l=c["expected_local"]
            R(l is None or (type(l)is dict and set(l)=={"args","expected_return","expected_branch","expected_direct_callee"} and h.canonical_sha(l["args"])in local_set and type(l["expected_branch"])is bool and type(l["expected_direct_callee"])is str),"independent local activation/branch/callee expectation")
            cases[c["case_id"]]=c
        pp={c["id"]:c for c in policy["cases"]}
        R(set(cases)<=set(pp) and all(h.same(pp[k]["args"],c["root_args"])and h.same(pp[k]["expected"],c["expected_root_return"])for k,c in cases.items()),"every declared root input requires current independently reviewed original Gate case; start a separate project for new cases")
        watch();out.mkdir(mode=0o700)
        def command(name,args):
            watch();z=subprocess.run([sys.executable,"-B",str(paths["bind"]),"project","source-local",*map(str,args)],capture_output=True,timeout=240,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
            (out/(name+".json")).write_bytes(z.stdout);(out/(name+".stderr")).write_bytes(z.stderr);watch()
            R(z.returncode==0 and not z.stderr and len(z.stdout)<=4*1024*1024,"original command failed")
            d=h.parse(z.stdout);R(d["ok"]is True and h.same(d["program"],pin),"actual original selected Pin")
            return d
        base=["--locator",paths["locator"],"--local-pin",paths["pin"]]
        cat=command("catalog",["flow",*base,"--output",out/"catalog"])
        R(cat["status"]=="STATIC_CATALOG_ONLY" and h.same(cat["catalog"]["program"],pin),"original checked catalogue")
        checked=out/"catalog/checked";ir=h.parse(h.bounded(checked/"checked-ir.json",8*1024*1024)[0]);ih=h.canonical_sha(ir)
        R(ih==cat["catalog"]["checked_ir_sha256"],"original check identity")
        root=ir["functions"][ir["entry"]];selected,closure=h.pure_closure(ir,goal["selected_definition"])
        names={p["id"]:p["type"]for p in root["ports"]};lnames={p["id"]:p["type"]for p in selected["ports"]}
        R(set(names)==set(goal["root_domain"]) and set(lnames)==set(goal["local_domain"]) and all(obs_scalar(names[k],v)for k,vs in goal["root_domain"].items()for v in vs) and all(obs_scalar(lnames[k],v)for k,vs in goal["local_domain"].items()for v in vs) and root["returns"]=="i64" and all(pp[k]["entry"]==root["id"]for k in cases),"exact actual typed root/local ports")
        R(all(type(c["expected_root_return"])is int and (c["expected_local"] is None or obs_scalar(selected["returns"],c["expected_local"]["expected_return"]))for c in cases.values()),"exact typed independent results")
        refq=out/"node-list.request";refq.write_text(json.dumps({"relation":"node-list","definition_id":selected["id"],"max_bytes":65536}))
        aa=h.anchors(selected,command("nodes",["query",*base,"--request-file",refq]))
        R(len(aa)==1 and next(iter(aa.values()))["source_path"]==goal["branch_source_path"],"one exact stable local branch")
        branch=next(iter(aa.values()))
        ar=cat["catalog"]["anchors"]
        def one(rows,msg):R(len(rows)==1,msg);return rows[0]
        choose=one([z for z in ar if z["caller"]==root["id"] and z["callee"]==selected["id"]],"unique direct root->selected callsite")
        callees=sorted({c["expected_local"]["expected_direct_callee"]for c in cases.values()if c["expected_local"]is not None})
        direct={f:one([z for z in ar if z["caller"]==selected["id"] and z["callee"]==f],"unique required local direct callsite")for f in callees}
        def occ(z,n):return {"node_id":z["node_id"],"node_sha256":z["node_sha256"],"count":n}
        requests=[]
        for c in cases.values():
            l=c["expected_local"];requests.append({"case_id":c["case_id"],"occurrences":[occ(choose,int(l is not None))]+[occ(z,int(l is not None and l["expected_direct_callee"]==f))for f,z in direct.items()],"relations":[]})
        q=out/"flow.request";q.write_text(json.dumps({"schema":"bind.standard-locked-call-flow-reference-v1","cases":requests},sort_keys=True))
        d=command("flow",["flow",*base,"--request-file",q,"--request-sha256",h.sha(q.read_bytes()),"--output",out/"run","--trace-limit",x.trace_limit])
        R(d["catalog"]["checked_ir_sha256"]==ih and h.same(d["catalog"],cat["catalog"]) and [z["case_id"]for z in d["actual_cases"]]==list(cases),"same original exact catalogue and root case order")
        dest=out/"run";ck=h.parse(h.bounded(dest/"checked/independent-check-ir.stdout",2*1024*1024)[0])
        R(ck["ok"]is True and ck["source_kind"]=="checked_ir_only" and ck["checked_ir_sha256"]==ck["checked_ir_raw_sha256"]==ih and ck["revision"]==pin["revision"] and ck["independent_transport_verified"]is True,"original actual independent checker")
        R(prior["schema"]=="bind-schema5-observed-subdomain-v1" and prior["selected_definition"]==selected["id"] and prior["program"]["source_sha256"]==pin["source_sha256"] and prior["checked_ir_sha256"]==ih,"prior report same source and checked IR")
        old={h.canonical_sha(z["local_args"])for z in prior["actual_observations"]if z.get("actual_source_ir_agreement")is True}
        R(old=={h.canonical_sha(z)for z in goal["previous_local_observed"]} and old<=set(local_set),"explicit historical observation set matches prior report")
        rows=[]; reached=set()
        for i,z in enumerate(d["actual_cases"]):
            cid=z["case_id"];c=cases[cid];row={"case_id":cid,"root_args":c["root_args"],"status":"UNKNOWN"}
            rows.append(row)
            if not all(z.get(k)is True for k in ("complete_validated_lifecycle","actual_source_ir_agreement","original_gate_case_result_verified")):row["reason"]="incomplete actual original lifecycle";continue
            cd=dest/f"case-{i:02d}";args=h.parse(h.bounded(cd/"args.json",65536)[0]);R(h.same(args,c["root_args"]),"actual exact root args differ")
            s,y=(h.parse(h.bounded(cd/(k+".stdout"),4*1024*1024)[0])for k in ("source","ir"))
            t,u=s["trace"],y["trace"]
            R(s["source_kind"]=="bundle_source" and y["source_kind"]=="checked_ir_only" and all(v["ok"]is True and v["checked_ir_sha256"]==ih and v["revision"]==pin["revision"] and v["independent_transport_verified"]is True and v["effect_mask"]==0 and not v["requires_atomic"] and not v["may_pause"] for v in (s,y)) and h.same(s["value"],y["value"]) and h.same(s["value"],c["expected_root_return"]) and s["steps"]==y["steps"] and h.same(t["events"],u["events"]) and h.canonical_sha(s["value"])==z["actual_result_sha256"],"actual original pure source / separate IR root evidence")
            R(all(v["event_stream_complete"]is True and v["coverage_complete"]is True and v["omitted_events"]==v["projection_failures"]==v["program_identity_mismatches"]==0 for v in (t,u)),"complete actual traces")
            ev=t["events"];roots=[e for e in ev if e["kind"]=="activation" and e["parent_context"]is None]
            R(len(roots)==1 and roots[0]["definition"]==root["id"],"unique real root activation")
            acts=[e for e in ev if e["kind"]=="activation" and e["definition"]==selected["id"]]
            row.update(root_return=s["value"],actual_source_ir_agreement=True,root_context=roots[0]["context"])
            exp=c["expected_local"]
            if not acts:row.update(status="MATCH" if exp is None else "CONFLICT",actual_local=None);continue
            R(len(acts)==1 and acts[0]["parent_context"]==roots[0]["context"],"one direct selected activation")
            act=acts[0];R(act["inputs_complete"]is True and set(act["inputs"])==set(lnames),"actual complete typed local input")
            la={k:h.decoded(act["inputs"][k],v)for k,v in lnames.items()};key=h.canonical_sha(la)
            R(key in local_set,"actual local input outside declared domain")
            reached.add(key)
            bs=[e for e in ev if e["kind"]=="branch" and e["context"]==act["context"] and e["definition"]==selected["id"]]
            R(len(bs)==1 and bs[0]["pc"]==branch["checked_pc"] and bs[0]["path"]==branch["source_path"] and type(bs[0]["condition"])is bool and bs[0]["successor_pc"]==branch["true_pc" if bs[0]["condition"]else"false_pc"],"actual stable checked local edge")
            calls=[e["definition"]for e in ev if e["kind"]=="activation" and e.get("parent_context")==act["context"]]
            ret=[e for e in ev if e["kind"]=="return" and e["context"]==act["context"] and e["definition"]==selected["id"]];R(len(ret)==1,"actual local return")
            v=h.decoded(ret[0]["value"],selected["returns"])
            local={"args":la,"branch":bs[0]["condition"],"direct_callees":calls,"return":v,"context":act["context"],"activation_seq":act["seq"],"branch_seq":bs[0]["seq"]}
            row.update(actual_local=local,previously_unobserved=key not in old,status="MATCH" if exp is not None and h.same(la,exp["args"]) and h.same(v,exp["expected_return"]) and bs[0]["condition"]is exp["expected_branch"] and calls==[exp["expected_direct_callee"]]else"CONFLICT")
        complete=all(r["status"]!="UNKNOWN"for r in rows)
        report={"ok":True,"schema":"bind-finite-root-witness-report-v1","program":pin,"checked_ir_sha256":ih,"status":"CONFLICT"if any(r["status"]=="CONFLICT"for r in rows)else"FINITE_MATCH"if complete else"UNKNOWN","actual_root_observations":rows,"root_domain_cardinality":len(root_set),"root_domain_complete":complete,"local_domain_cardinality":len(local_set),"local_reached":[local_set[k]for k in sorted(reached)],"new_local_witnesses":[local_set[k]for k in sorted(reached-old)],"not_reached_in_declared_complete_root_domain":[local_set[k]for k in sorted(set(local_set)-reached)]if complete else [],"local_inputs_unobserved_in_current_or_supplied_prior_report":len(set(local_set)-reached-old),"branch_anchor":branch,"prior_report_sha256":h.sha(data["prior_report"][0]),"all_inputs_proved":False,"root_input_synthesis":"explicit exhaustive finite reviewed root cases only","approval_granted":False,"database_write":False,"committed":False}
        watch();(out/"report.json").write_text(json.dumps(report,sort_keys=True));print(json.dumps(report,sort_keys=True))
    except (OSError,ValueError,KeyError,TypeError,AttributeError,RuntimeError,subprocess.TimeoutExpired) as e:
        print(json.dumps({"ok":False,"code":"E_FINITE_ROOT_UNKNOWN","reason":str(e),"approval_granted":False,"committed":False}));return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
