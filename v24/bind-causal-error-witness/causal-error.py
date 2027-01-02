#!/usr/bin/env python3
"""Select one explicit unseen typed-cause hypothesis, then actually observe old graph."""
import argparse,hashlib,importlib.util,json,os,stat,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
ENV={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"}
def need(x,m):
    if not x:raise ValueError(m)
def sha(x):return hashlib.sha256(x).hexdigest()
def cap(p,maxn=8*1024*1024):
    need(p.is_absolute()and p.resolve(strict=True)==p,"exact absolute input")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        st=os.fstat(fd);need(stat.S_ISREG(st.st_mode)and st.st_nlink==1 and st.st_size<=maxn,"bounded regular single-link input")
        with os.fdopen(os.dup(fd),"rb")as f:r=f.read(maxn+1)
        sig=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_size,x.st_nlink,x.st_ctime_ns,x.st_mtime_ns)
        need(len(r)==st.st_size and sig(st)==sig(os.fstat(fd))==sig(p.lstat())and p.resolve()==p,"input changed")
        return r,sig(st)
    finally:os.close(fd)
def read(r):
    def pairs(xs):
        d={}
        for k,v in xs:need(k not in d,"duplicate JSON field");d[k]=v
        return d
    return json.loads(r,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError("invalid JSON constant")))
def canon(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("bind","bind-sha256","core","core-sha256","locator","pin","previous-flow","previous-flow-sha256","intent","intent-sha256","output"):p.add_argument("--"+k,required=True)
    x=p.parse_args()
    try:
        b,core,loc,pinpath,prev,intent,out=(Path(getattr(x,k))for k in ("bind","core","locator","pin","previous_flow","intent","output"))
        need(prev.is_absolute()and prev.resolve()==prev and prev.is_dir() and out.is_absolute()and out.resolve()==out and out.parent.is_dir()and not os.path.lexists(out)and not any(out.is_relative_to(z)for z in (loc.parent,b.parent.parent,core.parent,prev)),"new private external test evidence")
        db=loc.parent/"program.sqlite";policy=loc.parent/"policy.json";wal=loc.parent/"program.sqlite-wal"
        paths=[b,core,loc,pinpath,db,policy,intent,prev/"call-flow-reference.json"]
        limits={db:64*1024*1024,wal:0}
        if os.path.lexists(wal):paths.append(wal)
        caps={z:cap(z,limits.get(z,8*1024*1024))for z in paths}
        obj=lambda z:read(caps[z][0])
        locator,pin,q,old=obj(loc),obj(pinpath),obj(intent),obj(prev/"call-flow-reference.json")
        att=Path(locator["local_build_attestation"]);caps[att]=cap(att)
        need(sha(caps[b][0])==x.bind_sha256=="0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd"and sha(caps[core][0])==x.core_sha256==locator["core_sha256"]==obj(att)["core_sha256"] and sha(caps[att][0])==locator["local_build_attestation_sha256"],"exact explicit attested current Core/CLI")
        need(sha(caps[intent][0])==x.intent_sha256 and sha(caps[prev/"call-flow-reference.json"][0])==x.previous_flow_sha256 and old["program"]==old["catalog"]["program"]==pin and locator["store_id"]==pin["store_id"] and sha(caps[policy][0])==locator["policy_raw_sha256"],"exact current Pin and explicit prior actual evidence")
        need(old["schema"]=="bind.source-local-call-flow-reference-report-v1"and old["source_local_read_only"]is True and old["database_write"]is False and old["approval_granted"]is False,"actual original flow evidence")
        need(set(q)=={"schema","reference","prior_case","root_args_candidates","selected_callee","expected_root_match_path","control_expected_cause"}and q["schema"]=="bind-nested-cause-witness-intent-v1"and type(q["reference"])is str and bool(q["reference"])and 1<=len(q["root_args_candidates"])<=8,"bounded independently supplied causal hypotheses")
        matches=[(i,c)for i,c in enumerate(old["actual_cases"])if c["case_id"]==q["prior_case"]];need(len(matches)==1,"exact prior observed case")
        i,prior=matches[0];need(all(prior[k]is True for k in("actual_source_ir_agreement","complete_validated_lifecycle","original_gate_case_result_verified")),"prior actual complete observed result")
        oldcase=prev/f"case-{i:02d}";checked=prev/"checked"
        for z in [oldcase/"args.json",oldcase/"source.stdout",oldcase/"ir.stdout",checked/"transport.json",checked/"checked-ir.json",checked/"source-check.stdout",checked/"independent-check-ir.stdout"]:caps[z]=cap(z)
        ir=obj(checked/"checked-ir.json");ih=sha(caps[checked/"checked-ir.json"][0]);sp=checked/"transport.json";ip=checked/"checked-ir.json";si=sha(caps[sp][0]);sc=obj(checked/"source-check.stdout");ic=obj(checked/"independent-check-ir.stdout")
        need(ir["schema"]==5 and ir["imports"]==ir["constraints"]==ir["atomic_regions"]==[] and all(f["effect_mask"]==0 and not f["requires_atomic"]and not f["may_pause"]for f in ir["functions"]),"exact no-effect no-host schema5")
        need(ih==old["catalog"]["checked_ir_sha256"]==sc["checked_ir_sha256"]==ic["checked_ir_sha256"]==ic["checked_ir_raw_sha256"] and sc["source_sha256"]==si and ic["source_kind"]=="checked_ir_only" and ic["independent_transport_verified"]is True,"exact old actually checked original transport and separate IR")
        root=ir["functions"][ir["entry"]];callee=q["selected_callee"]
        site=[a for a in old["catalog"]["anchors"]if a["caller"]==root["id"]and a["callee"]==callee];need(len(site)==1,"exact one stable root->cause callsite");site=site[0]
        mm=[z for z in root["code"]if z["op"]=="match"and z["path"]==q["expected_root_match_path"]];need(len(mm)==1,"actual checked root match")
        def watch():
            need(all(cap(z,limits.get(z,8*1024*1024))==v for z,v in caps.items())and(wal in caps or not os.path.lexists(wal)),"captured authority/evidence changed")
        def extract(s,y):
            for v,k,dig in [(s,"bundle_source",si),(y,"checked_ir_only",ih)]:
                need(v["ok"]is True and v["status"]=="returned" and v["source_kind"]==k and v["checked_ir_sha256"]==ih and v["revision"]==pin["revision"]and v["entry"]==root["id"]and v["input_raw_sha256"]==dig and v["effect_mask"]==0 and not v["requires_atomic"]and not v["may_pause"]and v["independent_transport_verified"]is True and v["host_admission"]["default_deny"]is True and v["host_admission"]["profiles"]==[],"exact pure actual Source/IR identity")
            need(s["steps"]==y["steps"]and s["value"]==y["value"]and {k:v for k,v in s["trace"].items()if k!="program"}=={k:v for k,v in y["trace"].items()if k!="program"},"actual Source/IR complete event equality")
            ev=s["trace"]["events"];need(s["trace"]["event_stream_complete"]is True and s["trace"]["omitted_events"]==s["trace"]["projection_failures"]==s["trace"]["program_identity_mismatches"]==0,"complete actual event stream")
            acts=[e for e in ev if e["kind"]=="activation"and e["definition"]==callee and e["parent_context"]==1]
            need(len(acts)==1 and acts[0]["callsite"]["pc"]==site["checked_pc"] and acts[0]["callsite"]["path"]==site["source_path"],"actual direct stable source call")
            ret=[e for e in ev if e["kind"]=="return"and e["context"]==acts[0]["context"]and e["definition"]==callee]
            match=[e for e in ev if e["kind"]=="match"and e["definition"]==root["id"]and e["pc"]==mm[0]["pc"]and e["path"]==mm[0]["path"]]
            need(len(ret)==len(match)==1 and ret[0]["seq"]<match[0]["seq"],"actual source result before root match")
            v=ret[0]["value"];need(v["kind"]=="sum"and v["case"]=="Error"and v["payload"]["kind"]=="sum"and type(v["payload"]["case"])is str and match[0]["case"]=="Error","actual visible typed nested cause tag")
            return {"root_value":s["value"],"outer_case":v["case"],"cause":v["payload"]["case"],"source_return_path":ret[0]["path"],"source_return_pc":ret[0]["pc"],"source_return_seq":ret[0]["seq"],"root_match_path":match[0]["path"],"root_match_pc":match[0]["pc"],"root_match_seq":match[0]["seq"],"payload_complete":v.get("payload_complete",False),"scope":"visible nested sum tags only; omitted payload is not proved"}
        previous=extract(obj(oldcase/"source.stdout"),obj(oldcase/"ir.stdout"))
        oldargs=obj(oldcase/"args.json");gate={canon(z["args"])for z in obj(policy)["cases"]}
        eligible=[]
        for c in q["root_args_candidates"]:
            need(set(c)=={"case_id","args","expected_root","expected_cause"}and set(c["args"])==set(oldargs)and type(c["expected_cause"])is str,"explicit complete causal hypothesis")
            need(all(type(c["args"][k])is type(oldargs[k])for k in oldargs),"exact original root argument types")
            if canon(c["args"]) not in gate and c["expected_root"]==previous["root_value"]and c["expected_cause"]!=previous["cause"]:eligible.append(c)
        need(eligible,"no new same-output different-cause hypothesis")
        selected=min(eligible,key=lambda c:(len(canon(c["args"])),c["case_id"]))
        out.mkdir(mode=0o700);(out/"selected.json").write_bytes(canon(selected))
        def run(name,argv):
            watch();r=subprocess.run(list(map(str,argv)),capture_output=True,timeout=120,env=ENV);watch()
            (out/(name+".stdout")).write_bytes(r.stdout);(out/(name+".stderr")).write_bytes(r.stderr)
            return r.returncode,read(r.stdout)
        rc,ck=run("fresh-check",[b,"project","source-local","check","--locator",loc,"--local-pin",pinpath])
        need(rc==0 and ck["ok"]is True and ck["program"]==pin and ck["core"]==sc,"fresh original current check exact previous actual transport")
        # Original exact source-local flow component loads original lifecycle
        # verifier and its fixed dependency closure, without opening Store here.
        d=b.parent;rt=d.parent;fp=d/"source_local_flow.py";caps[fp]=cap(fp);need(sha(caps[fp][0])=="4314ef4c10a90c087ee4b161fa04e91c01dc4b2c73f2a433061266a994031c04","exact original flow adapter")
        sys.path[:0]=[str(rt/"bind-flat-authority-next/src"),str(rt/"bind-object-model-v30-next"),str(rt/"bind-object-model-unify"),str(d)]
        import source_local_flow
        rows={d/n:cap(d/n)for n in source_local_flow.PINS};caps.update(rows);modules=source_local_flow.load(d,rows,sha);life=modules[1]
        t={"rev":pin["revision"],"ir":ir,"root":root["id"],"h":ih}
        need(life(t,obj(oldcase/"source.stdout"),16384) is not None and life(t,obj(oldcase/"source.stdout"),16384)==life(t,obj(oldcase/"ir.stdout"),16384),"prior original validated lifecycle exact")
        ap=out/"args.json";ap.write_bytes(canon(selected["args"]));caps[ap]=cap(ap)
        results=[]
        for nm,mode,path,opt,dig in (("source","run",sp,"--expect-source-sha",si),("ir","run-ir",ip,"--expect-ir-sha",ih)):
            rc,z=run(nm,[core,mode,path,opt,dig,"--args-file",ap,"--revision",pin["revision"],"--budget","4000000","--trace-limit","16384"]);need(rc==0,"actual test return absent");results.append(z)
        a1,a2=results;need(life(t,a1,16384)==life(t,a2,16384)and life(t,a1,16384)is not None,"actual new original complete lifecycle")
        actual=extract(a1,a2);same=actual["root_value"]==previous["root_value"]==selected["expected_root"]
        status="OBSERVED_DISTINCT_CAUSE"if same and actual["cause"]==selected["expected_cause"] and actual["cause"]!=previous["cause"]else"CONFLICT"
        z={"ok":True,"status":status,"program":pin,"selected":selected,"prior_actual":previous,"actual":actual,"source_call_anchor":site,"actual_source_ir_agreement":True,"root_match_same":actual["outer_case"]==previous["outer_case"],"root_numeric_same":same,"counterfactual_independent_control":{"expected_cause":q["control_expected_cause"],"numeric_status":"MATCH"if same else"CONFLICT","cause_status":"MATCH"if actual["cause"]==q["control_expected_cause"]else"CONFLICT"},"eligible_hypotheses":len(eligible),"unexecuted_candidates":len(q["root_args_candidates"])-1,"original_gate_replayed":False,"all_inputs_proved":False,"approval_granted":False,"committed":False,"database_write":False}
        watch();(out/"result.json").write_bytes(canon(z));print(canon(z).decode());return 0
    except Exception as e:
        print(canon({"ok":False,"status":"UNKNOWN_OR_REFUSED","reason":str(e),"approval_granted":False,"committed":False}).decode());return 2
if __name__=="__main__":raise SystemExit(main())
