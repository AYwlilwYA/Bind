#!/usr/bin/env python3
"""One graph-first, read-only intent observation command, using existing bindlang."""
import argparse, hashlib, json, os, stat, subprocess, sys
from pathlib import Path
ENV={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"}
HELPERS={
"intent":("bind-intent-text/intent-text.py","a57b3be1497eb42a79e7617383dde7a1dee334608554ef25b04e7743df70f55a"),
"reference":("bind-g06-flow-collaboration/make-reference.py","830599af94ce067429c274da4a2f1d5a67760061855389cac34e6ebe6a0cb809"),
"search":("bind-g07-root-witness/path-search.py","edab71ac381b140db399bb97768726aec919eece19b577c95f48dfd0fe6b37d2"),
"root":("bind-g07-root-witness/root-witness.py","a5af0d655d67979f7735992634b2f74ded301332c44114df6f43ca58311ede65"),
"support":("bind-g07-root-witness/schema5-observe.py","5befde5231140cadb4f45a77d464196e64721302383c5d898c496a31371fcdce")}
MODEL=("prior-local","prior-root","checked-ir","local-model","closure")
def req(x,m):
    if not x:raise ValueError(m)
def sha(r):return hashlib.sha256(r).hexdigest()
def sig(x):return (x.st_dev,x.st_ino,x.st_mode,x.st_size,x.st_nlink,x.st_mtime_ns,x.st_ctime_ns)
def capture(p,limit=8*1024*1024):
    req(p.is_absolute()and p.resolve(strict=True)==p,"exact absolute regular path required")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        a=os.fstat(fd);req(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and a.st_size<=limit,"bounded singly linked regular file")
        with os.fdopen(os.dup(fd),"rb")as f:r=f.read(limit+1)
        req(len(r)==a.st_size and sig(a)==sig(os.fstat(fd))==sig(p.lstat())and p.resolve()==p,"input changed")
        return r,sig(a)
    finally:os.close(fd)
def pairs(x):
    d={}
    for k,v in x:req(k not in d,"duplicate JSON field");d[k]=v
    return d
def read(raw):return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError("invalid constant")))
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=False)
def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    sub=p.add_subparsers(dest="mode",required=True)
    m=sub.add_parser("model-context",help="capture paths/digests of previously verified actual model evidence (not approval)")
    for k in MODEL:m.add_argument("--"+k,type=Path,required=True)
    m.add_argument("--output",type=Path,required=True)
    o=sub.add_parser("observe",help="readable goal → original graph evidence; never submits")
    for k in ("context","intent","output"):o.add_argument("--"+k,type=Path,required=True)
    o.add_argument("--model-context",type=Path,help="required only for search; previously captured explicit model paths")
    o.add_argument("--trace-limit",type=int,default=16384)
    a=p.parse_args()
    try:
        if a.mode=="model-context":
            rows={k:{"path":str(getattr(a,k.replace("-","_"))),"sha256":sha(capture(getattr(a,k.replace("-","_")))[0])}for k in MODEL}
            out=a.output;req(out.is_absolute()and out.resolve()==out and out.parent.is_dir()and not os.path.lexists(out),"new model context output")
            with out.open("x")as f:f.write(enc({"schema":"bind-goal-model-context-v1","inputs":rows})+"\n")
            print(enc({"ok":True,"output":str(out),"approval_granted":False}));return 0
        req(1<=a.trace_limit<=16384,"bounded trace")
        # Same original graph-first context. No implicit locator/Pin discovery.
        context=capture(a.context,65536);c=read(context[0])
        req(type(c)is dict and set(c)=={"schema","repo","learning","locator","pin"} and c["schema"]=="bindlang-source-local-context-v1","explicit project context with locator and current Pin")
        repo=Path(c["repo"]);locator=Path(c["locator"]);pinpath=Path(c["pin"]);learning=Path(c["learning"])
        req(all(p.is_absolute()and p.resolve()==p for p in(repo,locator,pinpath,learning)),"exact context paths")
        launcher=repo/"bindlang";v24=Path(__file__).resolve().parents[1]
        inputs={"context":(a.context,context),"intent":(a.intent,capture(a.intent,65536)),"locator":(locator,capture(locator,65536)),"pin":(pinpath,capture(pinpath,65536)),"launcher":(launcher,capture(launcher,1024*1024))}
        req(sha(inputs["launcher"][1][0])=="9fb0b4860516c3d90063e8192085a8574e36d358aee50079fb6cadb53b358c62","exact existing unified launcher; no fallback")
        for k in ("program.sqlite","policy.json"):
            q=locator.parent/k;inputs["store-"+k]=(q,capture(q,64*1024*1024))
        wal=locator.parent/"program.sqlite-wal"
        if os.path.lexists(wal):
            req(wal.lstat().st_size==0,"nonempty WAL not admitted for this observation entry")
            inputs["store-wal"]=(wal,capture(wal,0))
        for k,(rel,dig)in HELPERS.items():
            q=v24/rel;cap=capture(q,1024*1024);req(sha(cap[0])==dig,"reviewed helper identity differs: "+k);inputs["helper-"+k]=(q,cap)
        out=a.output;req(out.is_absolute()and out.resolve()==out and out.parent.is_dir()and not os.path.lexists(out)and not any(out.is_relative_to(p)for p in (locator.parent,repo,v24,learning)),"new external evidence directory")
        if a.model_context:
            cap=capture(a.model_context,65536);inputs["model-context"]=(a.model_context,cap);m=read(cap[0])
            req(type(m)is dict and set(m)=={"schema","inputs"}and m["schema"]=="bind-goal-model-context-v1"and set(m["inputs"])==set(MODEL),"exact model context schema")
            for k,z in m["inputs"].items():
                req(type(z)is dict and set(z)=={"path","sha256"},"explicit model evidence path and SHA")
                q=Path(z["path"]);cap=capture(q);req(sha(cap[0])==z["sha256"],"model evidence changed: "+k);inputs[k]=(q,cap)
        def watch():
            req(all(capture(q,64*1024*1024 if k.startswith("store-")and k!="store-wal"else 0 if k=="store-wal"else 8*1024*1024)==cap for k,(q,cap)in inputs.items())and ("store-wal"in inputs or not os.path.lexists(wal)),"captured project/evidence changed")
        watch();out.mkdir(mode=0o700)
        trace=[]
        def call(name,argv,expect_json=True):
            watch()
            r=subprocess.run(list(map(str,argv)),capture_output=True,env=ENV,timeout=300)
            watch()
            (out/(name+".stdout")).write_bytes(r.stdout);(out/(name+".stderr")).write_bytes(r.stderr)
            req(len(r.stdout)<=8*1024*1024 and len(r.stderr)<=1024*1024,"bounded command receipt")
            trace.append({"step":name,"returncode":r.returncode,"stdout_sha256":sha(r.stdout),"stderr_sha256":sha(r.stderr)})
            if r.returncode!=0:
                try:detail=read(r.stdout)
                except (ValueError,UnicodeError):detail={"error":r.stderr.decode("utf-8","replace")[:2048]}
                return None,detail
            if expect_json:
                z=read(r.stdout);req(type(z)is dict and z.get("ok")is True,"actual command did not confirm success");return z,None
            return True,None
        def finish(status,detail,rc=0):
            z={"ok":rc==0,"schema":"bind-goal-observation-entry-v1","status":status,"program":read(inputs["pin"][1][0]),"detail":detail,"steps":trace,"approval_granted":False,"committed":False,"database_write":False}
            (out/"goal-result.json").write_text(enc(z)+"\n");print(enc(z));return rc
        common=[sys.executable,"-B",launcher,"--context",a.context]
        info,err=call("tool-info",[*common,"tool-info"])
        if err is not None:return finish("REFUSED",err,2)
        req(info["official_install"]is False and info["authority_granted"]is False and info["source_aggregate"]=="09323715f697dce7248789717c8419b815e7865ce937f5d059abb259f8370345","exact currently validated 521 source-local toolset; no fallback")
        outintent=out/"intent.json"
        z,err=call("parse",[sys.executable,"-B",v24/HELPERS["intent"][0],a.intent,outintent])
        if err is not None:return finish("REFUSED",err,2)
        doc=read(capture(outintent)[0])
        if doc["schema"]=="bind-independent-fulfillment-intent-v1":
            req(not a.model_context,"flow intent does not use search model context")
            cat,err=call("catalog",[*common,"flow","catalog","--output",out/"catalog"])
            if err is not None:return finish("REFUSED",err,2)
            req(cat["program"]==read(inputs["pin"][1][0]) and cat["status"]=="STATIC_CATALOG_ONLY","original current checked catalog")
            ref=out/"reference.json";static=out/"static.json"
            _,err=call("bind-reference",[sys.executable,"-B",v24/HELPERS["reference"][0],out/"catalog.stdout",outintent,ref,static],False)
            if err is not None:return finish("REFUSED",err,2)
            bound=capture(ref)
            flow,err=call("observe",[*common,"flow","observe","--request-file",ref,"--request-sha256",sha(bound[0]),"--output",out/"flow","--trace-limit",a.trace_limit])
            if err is not None:return finish("REFUSED",err,2)
            req(capture(ref)==bound and flow["program"]==cat["program"] and flow["catalog"]["checked_ir_sha256"]==cat["catalog"]["checked_ir_sha256"],"same actual current graph/reference")
            st=read(capture(static)[0]);req(flow["status"]in("MATCH","CONFLICT","UNKNOWN")and st["status"]in("MATCH","CONFLICT","UNKNOWN")and st["program"]==cat["program"],"explicit original flow/static status");return finish("UNKNOWN"if "UNKNOWN"in(flow["status"],st["status"])else"CONFLICT"if "CONFLICT"in(flow["status"],st["status"])else"MATCH",{"flow_status":flow["status"],"static_status":st["status"],"actual_cases":len(flow["actual_cases"]),"report":str(out/"observe.stdout"),"reference":str(ref),"static_report":str(static)})
        req(doc["schema"]=="bind-finite-root-path-search-intent-v1"and a.model_context,"explicit search model context required")
        b=Path(info["bind_executable"]);att=Path(info["attestation"]);at=read(capture(att)[0]);core=att.parent/"bind-core"
        bd=sha(capture(b)[0]);cd=sha(capture(core)[0])
        req(bd=="0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd"and cd==at["core_sha256"]and sha(capture(att)[0])==info["attestation_sha256"],"exact actual attested selected source tool")
        args=[sys.executable,"-B",v24/HELPERS["search"][0],"--helper",v24/HELPERS["root"][0],"--helper-sha256",HELPERS["root"][1],"--bind",b,"--bind-sha256",bd,"--core",core,"--core-sha256",cd,"--locator",locator,"--pin",pinpath,"--intent",outintent,"--intent-sha256",sha(capture(outintent)[0]),"--output",out/"search","--trace-limit",a.trace_limit]
        for k in MODEL:args += ["--"+k,inputs[k][0],"--"+k+"-sha256",sha(inputs[k][1][0])]
        z,err=call("search",args)
        if err is not None:return finish("REFUSED",err,2)
        req(z["status"]in ("OBSERVED_CONFLICT","OBSERVED_MATCH","UNKNOWN","UNKNOWN_NO_NEW_CANDIDATE") and (z["status"]=="UNKNOWN_NO_NEW_CANDIDATE"or z["program"]==read(inputs["pin"][1][0])),"known bounded current-Pin search observation status")
        return finish(z["status"],{"actual_test_count":z["actual_test_count"],"prediction_confirmed":z.get("prediction_confirmed",False),"report":str(out/"search.stdout")})
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError)as e:
        print(enc({"ok":False,"status":"REFUSED","reason":str(e),"approval_granted":False,"committed":False}));return 2
if __name__=="__main__":raise SystemExit(main())
