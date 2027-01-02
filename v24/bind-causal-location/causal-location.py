#!/usr/bin/env python3
"""Locate a typed cause disagreement in a confirmed current graph; never edits."""
import argparse,hashlib,json,os,stat,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
ENV={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"}
def need(x,m):
    if not x:raise ValueError(m)
def sha(x):return hashlib.sha256(x).hexdigest()
def enc(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
def capture(p,limit=8*1024*1024):
    need(p.is_absolute()and p.resolve(strict=True)==p,"exact absolute path")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        t=os.fstat(fd);need(stat.S_ISREG(t.st_mode)and t.st_nlink==1 and t.st_size<=limit,"bounded singly linked regular file")
        with os.fdopen(os.dup(fd),"rb")as f:r=f.read(limit+1)
        sig=lambda z:(z.st_dev,z.st_ino,z.st_mode,z.st_size,z.st_nlink,z.st_mtime_ns,z.st_ctime_ns)
        need(len(r)==t.st_size and sig(t)==sig(os.fstat(fd))==sig(p.lstat())and p.resolve()==p,"input changed")
        return r,sig(t)
    finally:os.close(fd)
def read(raw):
    def pairs(rows):
        d={}
        for k,v in rows:need(k not in d,"duplicate JSON");d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError("invalid JSON constant")))
def path(f,row):return "$/defs/"+f+"/"+"/".join(str(x).replace("~","~0").replace("/","~1")for x in row["path"])
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("bind","bind-sha256","locator","pin","checked-ir","checked-ir-sha256","witness-dir","witness-sha256","source-receipt-sha256","ir-receipt-sha256","expect-cause","output"):p.add_argument("--"+k,required=True)
    a=p.parse_args()
    try:
        b,l,pf,ip,wd,out=(Path(getattr(a,k))for k in("bind","locator","pin","checked_ir","witness_dir","output"))
        need(wd.is_absolute()and wd.resolve()==wd and wd.is_dir()and out.is_absolute()and out.resolve()==out and out.parent.is_dir()and not os.path.lexists(out)and not any(out.is_relative_to(z)for z in(l.parent,b.parent.parent,wd)),"new external evidence directory")
        db=l.parent/"program.sqlite";policy=l.parent/"policy.json";wal=l.parent/"program.sqlite-wal";limits={db:64*1024*1024,wal:0}
        items=[b,l,pf,ip,db,policy,wd/"result.json",wd/"source.stdout",wd/"ir.stdout",wd/"args.json"]
        if os.path.lexists(wal):items.append(wal)
        caps={z:capture(z,limits.get(z,8*1024*1024))for z in items};j=lambda z:read(caps[z][0])
        need(sha(caps[b][0])==a.bind_sha256=="0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd","exact verified current CLI")
        for z,expected in [(ip,a.checked_ir_sha256),(wd/"result.json",a.witness_sha256),(wd/"source.stdout",a.source_receipt_sha256),(wd/"ir.stdout",a.ir_receipt_sha256)]:
            need(sha(caps[z][0])==expected,"explicit checked/evidence digest differs")
        pin=j(pf);loc=j(l);w=j(wd/"result.json");ir=j(ip);old=j(wd/"source.stdout");ind=j(wd/"ir.stdout");args=j(wd/"args.json");ih=a.checked_ir_sha256
        need(loc["store_id"]==pin["store_id"]and w["program"]==pin and w["actual_source_ir_agreement"]is True and w["database_write"]is False and w["approval_granted"]is False and w["committed"]is False and args==w["selected"]["args"]and sha(caps[policy][0])==loc["policy_raw_sha256"],"same current graph, exact explicit prior test-only evidence")
        need(ir["schema"]==5 and ir["imports"]==ir["constraints"]==ir["atomic_regions"]==[]and all(f["effect_mask"]==0 and not f["requires_atomic"]and not f["may_pause"]for f in ir["functions"]),"exact pure checked schema5 scope")
        root=ir["functions"][ir["entry"]];a0=w["source_call_anchor"];callee=a0["callee"];target=next(f for f in ir["functions"]if f["id"]==callee)
        need(a0["caller"]==root["id"]and a0["boundary"]=="LOCKED_LIBRARY"and root["code"][a0["checked_pc"]]["op"]=="call"and root["code"][a0["checked_pc"]]["a"]==target["index"],"explicit checked root call identity")
        def watch():need(all(capture(z,limits.get(z,8*1024*1024))==v for z,v in caps.items())and(wal in caps or not os.path.lexists(wal)),"captured program or evidence changed")
        out.mkdir(mode=0o700);seq=0
        def call(cmd,name,allow=False):
            nonlocal seq
            watch();seq+=1;r=subprocess.run(list(map(str,cmd)),capture_output=True,env=ENV,timeout=120);watch()
            (out/f"{seq:02d}-{name}.stdout").write_bytes(r.stdout);(out/f"{seq:02d}-{name}.stderr").write_bytes(r.stderr);z=read(r.stdout)
            if r.returncode or z.get("ok")is not True:
                if allow:return None,{"code":z.get("code"),"error":z.get("error")}
                raise ValueError("original "+name+" refused: "+str(z.get("code")))
            need(z["program"]==pin,"actual same current Pin");return z,None
        base=[b,"project","source-local"]
        opts=["--locator",l,"--local-pin",pf]
        ck,_=call([*base,"check",*opts],"check")
        need(ck["core"]["checked_ir_sha256"]==ih and ck["core"]["entry"]==root["id"],"fresh original current checked IR")
        # Revalidate prior actual complete event pair through exact original
        # lifecycle verifier, not an invented reconstruction.
        d=b.parent;rt=d.parent;fp=d/"source_local_flow.py";caps[fp]=capture(fp)
        need(sha(caps[fp][0])=="4314ef4c10a90c087ee4b161fa04e91c01dc4b2c73f2a433061266a994031c04","exact original flow adapter")
        sys.path[:0]=[str(rt/"bind-flat-authority-next/src"),str(rt/"bind-object-model-v30-next"),str(rt/"bind-object-model-unify"),str(d)]
        import source_local_flow
        rows={d/k:capture(d/k)for k in source_local_flow.PINS};caps.update(rows);life=source_local_flow.load(d,rows,sha)[1]
        t={"rev":pin["revision"],"ir":ir,"root":root["id"],"h":ih}
        for v,kind in ((old,"bundle_source"),(ind,"checked_ir_only")):
            need(v["ok"]is True and v["status"]=="returned" and v["source_kind"]==kind and v["checked_ir_sha256"]==ih and v["revision"]==pin["revision"] and v["entry"]==root["id"] and v["effect_mask"]==0 and not v["requires_atomic"]and not v["may_pause"]and v["independent_transport_verified"]is True,"exact actual pure receipt")
        need(old["source_sha256"]==ck["core"]["source_sha256"] and ind["checked_ir_raw_sha256"]==ih and old["value"]==ind["value"] and old["steps"]==ind["steps"] and {k:v for k,v in old["trace"].items()if k!="program"}=={k:v for k,v in ind["trace"].items()if k!="program"},"actual Source/IR exact same event pair")
        aa,rr=life(t,old,16384);need(life(t,ind,16384)==(aa,rr),"original complete lifecycle pair")
        activations=[v for v in aa.values()if v["definition"]==callee and v["callsite"]["pc"]==a0["checked_pc"]and v["callsite"]["path"]==a0["source_path"]and v["parent_context"]==1]
        need(len(activations)==1,"one actual cause activation at source call")
        ac=activations[0];ret=rr[ac["context"]];matches=[v for v in old["trace"]["events"]if v["kind"]=="match"and v["definition"]==root["id"]and v["path"]==w["actual"]["root_match_path"]and v["pc"]==w["actual"]["root_match_pc"]]
        need(len(matches)==1 and ret["seq"]<matches[0]["seq"]and ret["value"]["kind"]=="sum"and ret["value"]["case"]=="Error"and ret["value"]["payload"]["kind"]=="sum","actual returned cause before root match")
        match=matches[0];cause=ret["value"]["payload"]["case"]
        need(cause==w["actual"]["cause"]and ret["path"]==w["actual"]["source_return_path"]and ret["pc"]==w["actual"]["source_return_pc"]and match["case"]==w["actual"]["outer_case"]and old["value"]==w["actual"]["root_value"],"exact actual witness fields")
        def query(r,name,allow=False):
            req=out/f"request-{seq+1}.json";req.write_bytes(enc({"max_bytes":32768,**r}))
            return call([*base,"query",*opts,"--request-file",req],name,allow)
        def node(n):
            z,_=query({"relation":"node","node_id":n},"node");return z["node"]
        callnode=node(a0["node_id"]);need(callnode["node_sha"]==a0["node_sha256"]and callnode["definition_id"]==root["id"]and path(root["id"],callnode)==a0["source_path"]and callnode["value"]["op"]=="call"and callnode["value"]["target"]==callee,"actual stable root call and fingerprint")
        def anchor(f,pth):
            cursor=0
            for _ in range(4):
                z,err=query({"relation":"node-list","definition_id":f,"cursor":cursor},"locate-path",True)
                if err:return {"status":"UNKNOWN_ORIGINAL_QUERY_REFUSED","definition_id":f,"source_path":pth,"original":err}
                hits=[r for r in z["nodes"]if r["kind"]=="stmt"and path(f,r)==pth]
                need(len(hits)<=1,"ambiguous current source statement")
                if hits:
                    v=hits[0];return {"status":"VERIFIED_CURRENT_STATIC","definition_id":f,"source_path":pth,"node_id":v["node_id"],"node_sha256":v["node_sha"]}
                if z["next_cursor"]is None:return {"status":"UNKNOWN_NOT_FOUND","definition_id":f,"source_path":pth}
                need(z["next_cursor"]>cursor,"non-progressing current node page");cursor=z["next_cursor"]
            return {"status":"UNKNOWN_PAGE_LIMIT","definition_id":f,"source_path":pth}
        source=anchor(callee,ret["path"]);consumer=anchor(root["id"],match["path"])
        def edit_scope(n):
            z,err=query({"relation":"standard-development-options","node_id":n},"edit-options",True)
            if err:return {"original":err,"app_owned":None}
            return {"node_id":z["node_id"],"node_sha256":z["node_sha"],"app_owned":z["app_owned"],"reason":z.get("reason"),"replace_expression_template_available":"replace_expression"in z}
        callscope=edit_scope(callnode["node_id"])
        sourcescope=edit_scope(source["node_id"])if source.get("node_id")else{"app_owned":False,"reason":"locked boundary; exact source node unavailable"}
        consumerscope=edit_scope(consumer["node_id"])if consumer.get("node_id")else{"app_owned":None,"reason":"current stable match anchor unknown"}
        need(a.expect_cause in ("MissingDigits","InvalidDigit","Overflow"),"explicit independent typed expected cause")
        # Same value or an editable call is not proof of repair. This helper
        # does not construct a patch or change roots, locked code, or goal.
        verdict="MATCH"if cause==a.expect_cause else"CONFLICT"
        report={"ok":True,"program":pin,"checked_ir_sha256":ih,"status":verdict,"explicit_independent_expected_cause":a.expect_cause,"actual_cause":cause,"actual_root_value":old["value"],"numeric_expected_matches":old["value"]==w["selected"]["expected_root"],"path":[{"kind":"APP_CALL","node_id":callnode["node_id"],"node_sha256":callnode["node_sha"],"definition_id":root["id"],"path":a0["source_path"],"activation_seq":ac["seq"],"edit_scope":callscope},{"kind":"LOCKED_RETURN",**source,"actual_cause":cause,"return_seq":ret["seq"],"checked_pc":ret["pc"],"edit_scope":sourcescope},{"kind":"APP_ROOT_MATCH",**consumer,"actual_outer_case":match["case"],"match_seq":match["seq"],"checked_pc":match["pc"],"edit_scope":consumerscope}],"source_payload_complete":ret["value"].get("payload_complete",False),"observed_pair_revalidated":True,"repair_candidate":None,"recommendation":"Review independent expected cause first. The locked library is not app-owned; if the independent requirement is deliberate, review the app call/adapter or root error handling, not a blind root-value or locked-source edit.","approval_granted":False,"committed":False,"database_write":False,"all_inputs_proved":False}
        watch();(out/"location.json").write_bytes(enc(report));print(enc(report).decode());return 0
    except Exception as e:
        print(enc({"ok":False,"status":"UNKNOWN_OR_REFUSED","reason":str(e),"approval_granted":False,"committed":False}).decode());return 2
if __name__=="__main__":raise SystemExit(main())
