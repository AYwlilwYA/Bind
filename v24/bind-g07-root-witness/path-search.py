#!/usr/bin/env python3
"""One finite root-path prediction and actual test-only replay; never commits."""
import argparse, importlib.util, itertools, json, os, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode=True
a=argparse.ArgumentParser(description=__doc__)
for k in ("helper","helper-sha256","bind","bind-sha256","core","core-sha256","locator","pin","intent","intent-sha256","prior-local","prior-local-sha256","prior-root","prior-root-sha256","checked-ir","checked-ir-sha256","local-model","local-model-sha256","closure","closure-sha256","output"):a.add_argument("--"+k,required=True)
a.add_argument("--trace-limit",type=int,default=16384)
x=a.parse_args()
# Helper path is explicitly trusted by caller, with exact SHA before import.
import hashlib,stat
helper=Path(x.helper)
# Local module from the previously reviewed helper distribution.
support=helper.with_name("schema5-observe.py")
spec=importlib.util.spec_from_file_location("observer",support);h=importlib.util.module_from_spec(spec)
try:
    if not helper.is_absolute() or helper.resolve(strict=True)!=helper or support.resolve(strict=True)!=support:raise ValueError("exact trusted support path")
    fd=os.open(support,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        before=os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink!=1 or before.st_size>65536:raise ValueError("bounded single-link support")
        raw=os.read(fd,65537);after=os.fstat(fd);leaf=support.lstat()
        sig=lambda z:(z.st_dev,z.st_ino,z.st_mode,z.st_nlink,z.st_size,z.st_ctime_ns,z.st_mtime_ns)
        if len(raw)!=before.st_size or sig(before)!=sig(after)or sig(before)!=sig(leaf) or hashlib.sha256(raw).hexdigest()!="5befde5231140cadb4f45a77d464196e64721302383c5d898c496a31371fcdce":raise ValueError("exact support module required")
    finally:os.close(fd)
    # Execute exactly the verified source bytes, not a second file read.
    exec(compile(raw,str(support),"exec"),h.__dict__)
except (ValueError,OSError,ImportError)as e:
    print(json.dumps({"ok":False,"status":"UNKNOWN","reason":str(e),"approval_granted":False,"committed":False}));raise SystemExit(2)
R=h.require
def key(x):return h.canonical_sha(x)
def main():
    try:
        R(1<=x.trace_limit<=16384,"bounded trace")
        paths={k:Path(getattr(x,k))for k in ("helper","bind","core","locator","pin","intent","prior_local","prior_root","checked_ir","local_model","closure")}
        paths["support"]=support
        caps={k:h.bounded(p,8*1024*1024)for k,p in paths.items()}
        R(caps["support"][0]==raw,"same verified support module")
        def j(k):return h.parse(caps[k][0])
        for k in ("helper","bind","core","intent","prior_local","prior_root","checked_ir","local_model","closure"):
            R(h.sha(caps[k][0])==getattr(x,k+"_sha256"),"exact explicit trusted input digest: "+k)
        out=Path(x.output);locdir=paths["locator"].parent
        R(out.is_absolute() and out.resolve()==out and out.parent.is_dir() and not os.path.lexists(out) and not out.is_relative_to(locdir) and not out.is_relative_to(paths["core"].parent) and not out.is_relative_to(paths["bind"].parent.parent),"new external evidence path")
        for k,p in (("db",locdir/"program.sqlite"),("policy",locdir/"policy.json")):
            paths[k]=p;caps[k]=h.bounded(p,64*1024*1024)
        wal=locdir/"program.sqlite-wal"
        if os.path.lexists(wal):paths["wal"]=wal;caps["wal"]=h.bounded(wal,0)
        def watch():
            R(all(h.bounded(p,64*1024*1024 if k in ("db","policy")else 0 if k=="wal"else 8*1024*1024)==caps[k]for k,p in paths.items()) and ("wal"in paths or not os.path.lexists(wal)),"authority or captured evidence changed")
        pin=j("pin");loc=j("locator");old=j("prior_root");prior=j("prior_local");ir=j("checked_ir");m=j("local_model");cl=j("closure");intent=j("intent")
        R(h.exact_pin(pin) and loc["store_id"]==pin["store_id"] and old["program"]==pin and prior["program"]==pin and h.sha(caps["policy"][0])==loc["policy_raw_sha256"],"exact currently selected graph and same previous observations")
        R(old["schema"]=="bind-finite-root-witness-report-v1" and old["test_only"]is True and old["root_domain_complete"]is True and old["original_gate_case_result_verified"]is False and old["prior_report_sha256"]==h.sha(caps["prior_local"][0]),"exact actual prior root test-only observations")
        ih=key(ir)
        R(ih==h.sha(caps["checked_ir"][0])==prior["checked_ir_sha256"]==old["checked_ir_sha256"]==cl["schema5_checked_ir_sha256"] and cl["status"]=="EXACT_NORMALIZED_SCALAR_CLOSURE_MATCH" and cl["normalized_schema1_sha256"]==cl["normalized_schema5_sha256"] and cl["detached_schema1_checked_ir_sha256"]==m["checked_ir_sha256"],"same actual checked IR and independently checked scalar closure model")
        R(m["ok"]is True and m["approval_granted"]is False and m["prediction"]["model_enumeration_complete"]is True,"actual bounded prior local model")
        R(type(intent)is dict and set(intent)=={"schema","goal","root_to_local_hypothesis","priority_root_ports","branch_port","selection"} and intent["schema"]=="bind-finite-root-path-search-intent-v1","explicit finite search intent")
        g=intent["goal"];f,closure=h.pure_closure(ir,g["selected_definition"]);root=ir["functions"][ir["entry"]]
        R(cl["definition_id"]==f["id"]==prior["selected_definition"] and old["branch_anchor"]["definition_id"]==f["id"],"same selected local definition")
        mapping=intent["root_to_local_hypothesis"];prior_ports=intent["priority_root_ports"];bp=intent["branch_port"];lp={p["id"]:p for p in f["ports"]};rp={p["id"]:p for p in root["ports"]}
        R(type(mapping)is dict and set(mapping)==set(lp) and all(v in rp and lp[k]["type"]==rp[v]["type"]for k,v in mapping.items()) and bp in lp and lp[bp]["type"]=="bool" and type(prior_ports)is list and 1<=len(prior_ports)<=4 and len(set(prior_ports))==len(prior_ports) and all(p in rp for p in prior_ports),"exact independently supplied root/local mapping hypothesis")
        branch=old["branch_anchor"];pc=branch["checked_pc"];code=f["code"]
        R(pc==1 and code[0]["op"]=="load" and code[0]["a"]==lp[bp]["slot"] and code[1]["op"]=="jump_false" and code[1]["path"]==g["branch_source_path"]==branch["source_path"] and code[1]["a"]==branch["false_pc"] and branch["true_pc"]==2,"local branch condition is direct checked Bool port (not guessed symbolic relation)")
        # Only direct load*, call, end in the two branch arms. Model confirms
        # both paths; obtain predicted callee from actual checked instructions.
        targets={}
        for cond,lo,hi in [(True,2,code[1]["a"]),(False,code[1]["a"],len(code))]:
            arm=code[lo:hi]
            if cond and len(arm)>=2 and arm[-2]["op"]=="end" and arm[-1]["op"]=="jump" and arm[-1]["a"]==hi:arm=arm[:-1] # unreachable forward jump after terminal end
            calls=[z for z in arm if z["op"]=="call"]
            # terminal end only; no alternative dispatch in this scope.
            R(len(calls)==1 and all(z["op"]=="load"for z in arm[:arm.index(calls[0])]) and len(arm[arm.index(calls[0])+1:])==1 and arm[-1]["op"]=="end","single direct call/return checked branch arm")
            targets[cond]=ir["functions"][calls[0]["a"]]["id"]
        classes=m["prediction"]["model_path_classes"]
        R(len(classes)==2 and {key(z["branch_sequence"])for z in classes}=={key([[f["id"],pc,branch["source_path"],c]])for c in (False,True)},"independent scalar model covers exactly these checked branch classes")
        observed=[z for z in old["actual_root_observations"]if z.get("actual_source_ir_agreement")is True and z.get("status")in ("MATCH","CONFLICT") and z.get("actual_local")is not None]
        R(len(observed)>=2 and all(h.same(z["actual_local"]["args"],{k:z["root_args"][v]for k,v in mapping.items()}) and z["actual_local"]["branch"]is z["actual_local"]["args"][bp] and z["actual_local"]["direct_callees"]==[targets[z["actual_local"]["branch"]]]for z in observed),"mapping hypothesis must agree with existing actual root-local traces")
        old_local={key(z["actual_local"]["args"])for z in observed}|{key(z["local_args"])for z in prior["actual_observations"]if z.get("actual_source_ir_agreement")is True}
        known_root={key(z["root_args"])for z in old["actual_root_observations"]};gate={key(z["args"])for z in j("policy")["cases"]}
        context=lambda r,c:key([*[r[k]for k in prior_ports],c])
        contexts={context(z["root_args"],z["actual_local"]["branch"])for z in observed}
        axes=g["root_domain"];R(set(axes)==set(rp) and all(type(v)is list and v for v in axes.values()),"exact finite root domain")
        size=1
        for v in axes.values():size*=len(v)
        R(1<=size<=8,"bounded root search candidates")
        domain={key(dict(zip(axes,z)))for z in itertools.product(*axes.values())}
        R(len(domain)==size==len(g["cases"]) and {key(c["root_args"])for c in g["cases"]}==domain,"complete distinct independently supplied root candidates")
        options=[]
        for c in g["cases"]:
            args=c["root_args"];locargs={k:args[v]for k,v in mapping.items()};l=c["expected_local"]
            R(type(args)is dict and set(args)==set(rp) and all((type(args[k])is str and len(args[k].encode())<=256)if p["type"]=="text"else h.scalar(p["type"],args[k])for k,p in rp.items()) and type(l)is dict and set(l)=={"args","expected_return","expected_branch","expected_direct_callee"} and h.same(l["args"],locargs) and type(locargs[bp])is bool and type(l["expected_branch"])is bool and h.scalar(f["returns"],l["expected_return"]) and h.scalar(root["returns"],c["expected_root_return"]),"explicit typed root/local independent expected activation")
            branchval=locargs[bp]
            if key(args)in known_root or key(args)in gate:continue
            new_context=context(args,branchval)not in contexts;new_local=key(locargs)not in old_local
            conflict=targets[branchval]!=l["expected_direct_callee"]
            if not(new_context or new_local):continue
            options.append(((-int(new_context),-int(new_local),-int(conflict),c["case_id"]),c,{"local_args":locargs,"branch":branchval,"direct_callee":targets[branchval],"new_context_branch_combination":new_context,"new_local_input":new_local,"predicted_source_conflict":conflict}))
        watch();out.mkdir(mode=0o700)
        if not options:
            report={"ok":True,"status":"UNKNOWN_NO_NEW_CANDIDATE","actual_test_count":0,"candidate_domain_count":size,"all_inputs_proved":False,"approval_granted":False,"committed":False};(out/"search-report.json").write_text(json.dumps(report));print(json.dumps(report));return 0
        _,c,pred=min(options,key=lambda z:z[0])
        selected={**g,"root_domain":{k:[v]for k,v in c["root_args"].items()},"cases":[c]}
        q=out/"selected-test-intent.json";q.write_text(json.dumps(selected,sort_keys=True));qcap=h.bounded(q,65536)
        plan={"prediction":pred,"selected_case":c,"candidate_domain_count":size,"eligible_novel_count":len(options),"prediction_only":True,"root_to_local_mapping_hypothesis":mapping,"all_inputs_proved":False}
        (out/"prediction.json").write_text(json.dumps(plan,sort_keys=True))
        watch()
        cmd=[sys.executable,"-B",str(paths["helper"]),"--bind",str(paths["bind"]),"--bind-sha256",x.bind_sha256,"--core",str(paths["core"]),"--core-sha256",x.core_sha256,"--locator",str(paths["locator"]),"--pin",str(paths["pin"]),"--goal",str(q),"--prior-report",str(paths["prior_local"]),"--prior-report-sha256",x.prior_local_sha256,"--test-only","--trace-limit",str(x.trace_limit),"--output",str(out/"actual")]
        r=subprocess.run(cmd,capture_output=True,timeout=300,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"});(out/"actual.stdout").write_bytes(r.stdout);(out/"actual.stderr").write_bytes(r.stderr);watch();R(h.bounded(q,65536)==qcap,"selected explicit test changed")
        d=h.parse(r.stdout);R(r.returncode==0 and not r.stderr and d["ok"]is True and d["test_only"]is True and d["original_gate_case_result_verified"]is False and d["program"]==pin and d["checked_ir_sha256"]==ih and len(d["actual_root_observations"])==1,"actual original test-only receipt unavailable")
        z=d["actual_root_observations"][0];l=z.get("actual_local")
        confirmed=z.get("actual_source_ir_agreement")is True and z["status"]in ("MATCH","CONFLICT") and l is not None and h.same(l["args"],pred["local_args"])and l["branch"]is pred["branch"]and l["direct_callees"]==[pred["direct_callee"]]
        report={"ok":True,"status":("OBSERVED_CONFLICT"if z["status"]=="CONFLICT"else"OBSERVED_MATCH")if confirmed else"UNKNOWN","program":pin,"checked_ir_sha256":ih,"actual_test_count":1,"complete_confirmed_source_ir_pair_count":1 if confirmed else 0,"candidate_domain_count":size,"unexecuted_candidate_count":size-1,"prediction_confirmed":bool(confirmed),"selected":plan,"actual":z,"root_domain_complete":False,"all_inputs_proved":False,"novelty_scope":"new root context + known local branch model class; not a previously unseen complete local branch sequence","efficiency_scope":"one selected root test instead of exhaustive candidate domain; no claim of walltime or superiority to another selection policy","approval_granted":False,"committed":False,"database_write":False}
        (out/"search-report.json").write_text(json.dumps(report,sort_keys=True));print(json.dumps(report,sort_keys=True));return 0
    except (ValueError,OSError,KeyError,TypeError,RuntimeError,subprocess.TimeoutExpired)as e:
        print(json.dumps({"ok":False,"status":"UNKNOWN","reason":str(e),"approval_granted":False,"committed":False}));return 2
if __name__=="__main__":raise SystemExit(main())
