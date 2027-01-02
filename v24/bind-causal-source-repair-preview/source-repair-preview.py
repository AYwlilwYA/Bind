#!/usr/bin/env python3
"""One explicit app-owned source-edge repair preview; original planner/Gate only."""
import argparse,copy,hashlib,importlib.util,importlib.machinery,json,os,stat,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
ENV={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"}
def need(x,m):
    if not x:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
def cap(p,limit=8*1024*1024):
    need(p.is_absolute()and p.resolve(strict=True)==p,"exact absolute input")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and a.st_size<=limit,"bounded regular single-link input")
        with os.fdopen(os.dup(fd),"rb")as f:r=f.read(limit+1)
        sig=lambda z:(z.st_dev,z.st_ino,z.st_mode,z.st_size,z.st_nlink,z.st_mtime_ns,z.st_ctime_ns)
        need(len(r)==a.st_size and sig(a)==sig(os.fstat(fd))==sig(p.lstat())and p.resolve()==p,"input changed");return r,sig(a)
    finally:os.close(fd)
def j(raw):
    def pairs(rows):
        d={}
        for k,v in rows:need(k not in d,"duplicate field");d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _ :(_ for _ in ()).throw(ValueError("invalid constant")))
def main():
    a=argparse.ArgumentParser(description=__doc__)
    for k in ("bind","bind-sha256","locator","pin","independent-intent","intent-sha256","previous-flow","previous-flow-sha256","output"):a.add_argument("--"+k,required=True)
    a.add_argument("--resume-preview");a.add_argument("--resume-preview-sha256");x=a.parse_args();project=None
    try:
        b,l,pf,ip,prev,out=(Path(getattr(x,k))for k in ("bind","locator","pin","independent_intent","previous_flow","output"))
        need(prev.is_absolute()and prev.resolve()==prev and prev.is_dir()and out.is_absolute()and out.resolve()==out and out.parent.is_dir()and not os.path.lexists(out)and not any(out.is_relative_to(z)for z in(l.parent,b.parent.parent,prev)),"new private external preview evidence")
        db=l.parent/"program.sqlite";pol=l.parent/"policy.json";wal=l.parent/"program.sqlite-wal";limits={db:64*1024*1024,wal:0}
        paths=[b,l,pf,ip,db,pol,prev/"call-flow-reference.json"]
        if os.path.lexists(wal):paths.append(wal)
        caps={z:cap(z,limits.get(z,8*1024*1024))for z in paths};obj=lambda z:j(caps[z][0])
        loc,pin,intent,previous=obj(l),obj(pf),obj(ip),obj(prev/"call-flow-reference.json")
        need(sha(caps[b][0])==x.bind_sha256=="0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd"and sha(caps[ip][0])==x.intent_sha256 and sha(caps[prev/"call-flow-reference.json"][0])==x.previous_flow_sha256 and previous["program"]==pin and loc["store_id"]==pin["store_id"] and sha(caps[pol][0])==loc["policy_raw_sha256"],"exact current original graph and independent intent/prior flow")
        need(previous["source_local_read_only"]is True and previous["database_write"]is False and previous["approval_granted"]is False,"previous actual original flow only")
        # Independent source-edge target must be explicit in supplied intent.
        edges=intent["static_edges"];forbid=[z["edge"]for z in edges if z["present"]is False];required=[z["edge"]for z in edges if z["present"]is True]
        anchors=previous["catalog"]["anchors"]
        bad=[(e,z)for e in forbid for z in anchors if all(z.get(k)==v for k,v in e.items())]
        need(len(bad)==1,"one actual forbidden app source edge required")
        e,anchor=bad[0];want=[z for z in required if z["caller"]==e["caller"]and z["caller_module"]==e["caller_module"]and z["boundary"]==e["boundary"]=="APP"]
        need(len(want)==1 and want[0]["callee"]!=e["callee"],"one explicit required replacement app source edge")
        target=want[0]["callee"];oldtarget=e["callee"];owner=e["caller"]
        # Find an actual prior full root execution which visited this forbidden
        # source, while root numeric result satisfied existing independent Gate.
        prior=[]
        for i,c in enumerate(previous["actual_cases"]):
            if c.get("original_gate_case_result_verified")is True and c.get("actual_source_ir_agreement")is True and c.get("complete_validated_lifecycle")is True and any(z.get("site",{}).get("node_id")==anchor["node_id"]for z in c.get("hierarchy",[])):prior.append((i,c))
        need(prior,"no actual root witness of forbidden source")
        ix,case=prior[0];oldcase=prev/f"case-{ix:02d}"
        for z in (oldcase/"args.json",oldcase/"source.stdout",oldcase/"ir.stdout"):caps[z]=cap(z)
        args=obj(oldcase/"args.json");basevalue=obj(oldcase/"source.stdout")["value"]
        att=Path(loc["local_build_attestation"]);caps[att]=cap(att)
        need(sha(caps[att][0])==loc["local_build_attestation_sha256"],"exact current attestation")
        def watch():
            need(all(cap(z,limits.get(z,8*1024*1024))==v for z,v in caps.items())and(wal in caps or not os.path.lexists(wal)),"original authority/evidence changed")
        out.mkdir(mode=0o700);seq=0
        resume=Path(x.resume_preview)if x.resume_preview else None
        need(bool(resume)==bool(x.resume_preview_sha256),"explicit resume preview directory and SHA")
        if resume:
            need(resume.is_absolute()and resume.resolve()==resume and resume.is_dir()and resume!=out,"exact prior preview evidence directory")
            priorpv=resume/"06-original-preview.stdout";caps[priorpv]=cap(priorpv);need(sha(caps[priorpv][0])==x.resume_preview_sha256,"explicit prior original preview digest")
        def run(name,argv):
            nonlocal seq
            watch();seq+=1
            if resume and seq<=6:
                f=resume/f"{seq:02d}-{name}.stdout";caps[f]=cap(f);z=j(caps[f][0]);need(z["ok"]is True and z["program"]==pin,"same explicit prior actual query/preview Pin")
                return z
            r=subprocess.run(list(map(str,argv)),capture_output=True,timeout=120,env=ENV);watch()
            (out/f"{seq:02d}-{name}.stdout").write_bytes(r.stdout);(out/f"{seq:02d}-{name}.stderr").write_bytes(r.stderr)
            z=j(r.stdout);need(r.returncode==0 and z["ok"]is True,"original "+name+" refused: "+str(z.get("code")));return z
        base=[b,"project","source-local"];flags=["--locator",l,"--local-pin",pf]
        def query(name,r):
            q=(resume if resume and seq<5 else out)/f"request-{seq+1}.json";raw=canon({"max_bytes":32768,**r})
            if resume and seq<5:need(cap(q)[0]==raw,"exact previous request bytes")
            else:q.write_bytes(raw)
            z=run(name,[*base,"query",*flags,"--request-file",q]);need(z["program"]==pin,"same current graph");return z
        n=query("node",{"relation":"node","node_id":anchor["node_id"]})["node"]
        option=query("options",{"relation":"standard-development-options","node_id":anchor["node_id"]})
        need(n["node_sha"]==anchor["node_sha256"]==option["node_sha"] and n["definition_id"]==owner and option["app_owned"]is True and n["value"]["op"]=="call"and n["value"]["target"]==oldtarget and "replace_expression"in option,"actual legal app-owned expression root")
        ta=query("target-ownership",{"relation":"standard-development-options","definition_id":target});need(ta["app_owned"]is True,"explicit replacement App-owned definition")
        op=query("old-ports",{"relation":"standard-ports","definition_id":oldtarget})["ports"];np=query("new-ports",{"relation":"standard-ports","definition_id":target})["ports"]
        need(len(op)==len(np)==len(n["value"]["args"]) and {z["abi_name"]:z["type"]for z in op}=={z["abi_name"]:z["type"]for z in np},"exact same typed ABI argument set")
        oldports={z["port_identity"]:z for z in op};newports={z["abi_name"]:z["port_identity"]for z in np}
        replacement={"op":"call","target":target,"args":[{"port_id":newports[oldports[z["port_id"]]["abi_name"]],"value":z["value"]}for z in n["value"]["args"]]}
        req={**option["replace_expression"]["request_template"],"value":replacement};rq=(resume if resume else out)/"candidate-request.json"
        if resume:need(cap(rq)[0]==canon(req),"exact prior original candidate request")
        else:rq.write_bytes(canon(req))
        pv=run("original-preview",[*base,"preview",*flags,"--request-file",rq])["preview"]
        need(pv["program"]==pin and pv["status"]=="checked_candidate_execution_pending"and pv["runtime_cases"]=="not_run_in_preview","actual original legal expression preview")
        # Reuse the exact original Project + LocalExpressionPlanner interfaces
        # with a true readonly connection, no synthetic accepted snapshot.
        d=b.parent;root=d.parent
        pins={"ordinary_graph_development.py":"4de0c9f4ffb920983ce18adbfea6c4294da25f3cde35bf4bf85a09ad94de183b","source_local_locked.py":"874e319637bd6705273df9684c06b203b9d0adf434728cf45327c0ac4cd4c9f8","source_local_flow.py":"4314ef4c10a90c087ee4b161fa04e91c01dc4b2c73f2a433061266a994031c04"}
        for k,v in pins.items():z=d/k;caps[z]=cap(z);need(sha(caps[z][0])==v,"exact original component")
        sys.path[:0]=[str(root/"bind-flat-authority-next/src"),str(root/"bind-object-model-v30-next"),str(root/"bind-object-model-unify"),str(d)]
        spec=importlib.util.spec_from_loader("original_bind_cli",importlib.machinery.SourceFileLoader("original_bind_cli",str(b)))
        cli=importlib.util.module_from_spec(spec);spec.loader.exec_module(cli)
        Policy,_,Project,makepin,_=cli.get_flat_project("standard-0.1-workbench-direct-large-locked")
        import ordinary_graph_development as dev,source_local_flow as flow
        rows={d/k:cap(d/k)for k in flow.PINS};caps.update(rows);life=flow.load(d,rows,sha)[1]
        policy=Policy(obj(pol),loc["approved_spec_sha256"]);profile=dev.LocalExpressionPlanner(policy,att,loc["local_build_attestation_sha256"])
        need(profile.engine.core_sha==loc["core_sha256"]and sha(canon(profile.engine.pins))==loc["engine_pins_sha256"],"exact original current engine/policy")
        project=Project(db,policy,profile,readonly=True,create=False);need(project.readonly is True and project.db.execute("PRAGMA query_only").fetchone()==(1,),"actual original read-only Project")
        version=project.db.execute("PRAGMA data_version").fetchone()[0]
        snap=project.head(loc["store_id"]);need(makepin(snap)==pin and sha(canon(snap["gate"]))==loc["gate_sha256"],"exact accepted current head and Gate")
        candidate,prepared,replay=profile.plan(snap,req);watch()
        need(canon(replay)==canon(pv) and sha(canon(candidate))==pv["candidate_source_sha256"],"exact original real preview replay")
        gate,_=profile.validate(snap,candidate,prepared,replay)
        need(len(gate["cases"])==len(obj(pol)["cases"])and gate["status"]=="tested","actual original complete Gate validation without commit")
        (out/"candidate-gate-summary.json").write_bytes(canon({"status":gate["status"],"cases":len(gate["cases"]),"approved_spec_sha256":loc["approved_spec_sha256"]}))
        eng=profile.engine;wire=eng.lower(candidate);translated=eng.call(wire,pin["revision"]+1,"translate")
        ir=translated["ir"];ih=sha(canon(ir));si=sha(canon(wire));need(ih==translated["checked_ir_sha256"]==prepared["check"]["checked_ir_sha256"]and translated["source_sha256"]==si,"exact original candidate source/checked IR")
        need(ir["schema"]==5 and ir["imports"]==ir["constraints"]==ir["atomic_regions"]==[]and all(f["effect_mask"]==0 and not f["requires_atomic"]and not f["may_pause"]for f in ir["functions"]),"pure candidate checked schema5")
        sp=out/"candidate-source.json";irpath=out/"candidate-ir.json";sp.write_bytes(canon(wire));irpath.write_bytes(canon(ir))
        core=eng.core;caps[core]=cap(core);ap=out/"args.json";ap.write_bytes(canon(args))
        rev=pin["revision"]+1
        cc=run("independent-check-ir",[core,"check-ir",irpath,"--expect-ir-sha",ih,"--revision",rev]);need(cc["source_kind"]=="checked_ir_only"and cc["checked_ir_sha256"]==cc["checked_ir_raw_sha256"]==ih and cc["independent_transport_verified"]is True,"actual separate checker")
        src=run("candidate-run",[core,"run",sp,"--expect-source-sha",si,"--args-file",ap,"--revision",rev,"--budget",4000000,"--trace-limit",16384])
        other=run("candidate-ir-run",[core,"run-ir",irpath,"--expect-ir-sha",ih,"--args-file",ap,"--revision",rev,"--budget",4000000,"--trace-limit",16384])
        need(src["value"]==other["value"]==basevalue and src["steps"]==other["steps"] and {k:v for k,v in src["trace"].items()if k!="program"}=={k:v for k,v in other["trace"].items()if k!="program"},"actual candidate Source/IR and independently approved numeric root value")
        t={"rev":rev,"ir":ir,"root":ir["functions"][ir["entry"]]["id"],"h":ih};acts,rets=life(t,src,16384);need(life(t,other,16384)==(acts,rets),"actual candidate original complete lifecycle")
        # Match actual direct child activation at the edited original call
        # path, not only equality of the numerical result.
        seen=[z for z in acts.values()if z.get("callsite") and z["callsite"]["definition"]==owner and z["callsite"]["path"]==anchor["source_path"]]
        need(len(seen)==1 and seen[0]["definition"]==target,"actual candidate cause at the exact target path")
        # Re-evaluate supplied explicit role counts/order on this exact
        # actual candidate root witness. Other independent cases not replayed
        # as flow observations remain unknown, despite the full numeric Gate.
        c0=intent["cases"][case["case_id"]];m={}
        for k,e0 in intent["roles"].items():
            m[k]=[v for v in acts.values()if v["definition"]==e0["callee"]and v.get("callsite",{}).get("definition")==e0["caller"]]
        mismatch=[k for k,N in c0["counts"].items()if len(m[k])!=N]
        for a1,b1 in c0["relations"]:
            u,v=m[a1],m[b1]
            if len(u)!=1 or len(v)!=1 or u[0]["parent_context"]!=v[0]["parent_context"]or rets[u[0]["context"]]["seq"]>=v[0]["seq"]:mismatch.append(a1+" before "+b1)
        checked_edges={(f["id"],ir["functions"][v["a"]]["id"])for f in ir["functions"]for v in f["code"]if v["op"]=="call"}
        static_bad=[e0 for e0 in edges if ((e0["edge"]["caller"],e0["edge"]["callee"])in checked_edges)!=e0["present"]]
        residual="CONFLICT"if mismatch or static_bad else"UNKNOWN_OTHER_FLOW_CASES_NOT_REPLAYED"
        need(makepin(project.head(loc["store_id"]))==pin and project.db.execute("PRAGMA data_version").fetchone()[0]==version,"original current authority unchanged")
        watch();result={"ok":True,"status":"TARGETED_CAUSAL_REPAIR_MATCH","program":pin,"independent_target":{"forbidden":e,"required":want[0]},"stable_node_id":n["node_id"],"old_target":oldtarget,"candidate_target":target,"actual_original_preview_sha256":pv["candidate_source_sha256"],"actual_original_gate_cases":len(gate["cases"]),"actual_root_probe":{"case_id":case["case_id"],"value":src["value"],"source_ir_agreement":True,"actual_cause":seen[0]["definition"],"actual_call_path":seen[0]["callsite"]["path"],"actual_activation_seq":seen[0]["seq"]},"full_goal_status":residual,"observed_root_role_mismatches":mismatch,"checked_static_edge_mismatches":static_bad,"recommendation":"Targeted source edge repair verified. Do not submit as complete repair: residual root selection conflict requires its own legal checked change.","committed":False,"approval_granted":False,"all_inputs_proved":False}
        (out/"result.json").write_bytes(canon(result));print(canon(result).decode());return 0
    except Exception as ex:
        print(canon({"ok":False,"status":"UNKNOWN_OR_REFUSED","reason":str(ex),"committed":False,"approval_granted":False}).decode());return 2
    finally:
        if project is not None:project.close()
if __name__=="__main__":raise SystemExit(main())
