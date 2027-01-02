#!/usr/bin/env python3
"""Run exact locked bundles on real attested current Core; no workspace approval.
Reads the actual prior explicit V37 lock receipts only to attest exact source
identity; every current checker, translation, and runtime is executed afresh.
"""
import gzip,hashlib,json,os,subprocess,sys
from pathlib import Path
CORE,LIB,EXPECTED,PRIOR,OUT=map(Path,sys.argv[1:]);assert not OUT.exists();OUT.mkdir(mode=0o700)
tmp=OUT/"scratch";tmp.mkdir()
H=lambda b:hashlib.sha256(b).hexdigest()
C=lambda x:json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
J=lambda p:json.loads(p.read_bytes())
m=J(PRIOR/"summary.json");assert m["ok"] and m["cases"]==105
expected=J(EXPECTED)
locks={}
with gzip.open(PRIOR/"entry-receipts.jsonl.gz","rt")as f:
 for line in f:
  d=json.loads(line)
  if d["key"].endswith("/package-lock"):
   r=json.loads(d["stdout"]);assert r["ok"] and d["rc"]==0
   locks[d["key"].removesuffix("/package-lock")]=r["lock"]
results={};mismatch=[];contexts=[]
def run(log,name,argv):
 a=list(map(str,argv));z=subprocess.run(a,capture_output=True,timeout=180,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
 log.write(C({"key":name,"argv":a,"rc":z.returncode,"stdout":z.stdout.decode(),"stdout_sha256":H(z.stdout),"stderr":z.stderr.decode()})+b"\n");log.flush()
 x=json.loads(z.stdout);assert z.returncode==0 and x["ok"] and not z.stderr,(name,x)
 return x
with gzip.open(OUT/"original-current-receipts.jsonl.gz","xb")as receipts,gzip.open(OUT/"current-runs.jsonl.gz","xb")as log:
 for ctx in m["contexts"]:
  group,entry,version=ctx["group"],ctx["entry"],ctx["version"];prefix=f"{group}/{entry}/{version}";lock=locks[prefix]
  app=J(LIB/(ctx["coordinate"]+".json"));packages=[app]
  for r in lock["packages"]:
   p=J(LIB/(r["id"]+"@"+r["version"]+".json"));assert H(C(p))==r["sha256"];packages.append(p)
  bundle={"schema":"bind-bundle-v1","entry":{"package":app["id"],"version":app["version"],"def":entry},"packages":packages}
  src=tmp/"source.json";src.write_bytes(C(bundle));sh=H(src.read_bytes());assert sh==ctx["source_sha256"]
  base=[src,"--expect-source-sha",sh,"--revision",1]
  s=run(receipts,prefix+"/source-check",[CORE,"check",*base]);t=run(receipts,prefix+"/translate",[CORE,"translate",*base])
  ir=tmp/"checked-ir.json";ir.write_bytes(C(t["ir"]));ih=H(ir.read_bytes())
  q=run(receipts,prefix+"/independent-check-ir",[CORE,"check-ir",ir,"--expect-ir-sha",ih,"--revision",1])
  assert s["source_sha256"]==t["source_sha256"]==sh and q["source_sha256"]is None and q["checked_ir_raw_sha256"]==ih
  assert s["checked_ir_sha256"]==t["checked_ir_sha256"]==q["checked_ir_sha256"]==ih and s["effect_mask"]==q["effect_mask"]==0 and s["independent_transport_verified"] and q["independent_transport_verified"] and not s["may_pause"]and not s["requires_atomic"]
  contexts.append({"entry":entry,"group":group,"version":version,"coordinate":ctx["coordinate"],"source_sha256":sh,"checked_ir_sha256":ih})
  for case in expected:
   if (case["group"],case["entry"])!=(group,entry):continue
   args=tmp/"args.json";args.write_bytes(C(case["args"]));key=prefix+"/"+case["id"]
   x=run(log,key+"/source",[CORE,"run",*base,"--args-file",args,"--budget",50000000])
   y=run(log,key+"/ir",[CORE,"run-ir",ir,"--expect-ir-sha",ih,"--revision",1,"--args-file",args,"--budget",50000000])
   assert x["value"]==y["value"] and x["steps"]==y["steps"] and x["checked_ir_sha256"]==y["checked_ir_sha256"]==ih
   if x["value"]!=case["expected"]:mismatch.append({"key":key,"actual":x["value"],"expected":case["expected"]})
   results.setdefault((group,entry,case["id"]),{})[version]={"value":x["value"],"steps":x["steps"]}
  physical=sum(p.stat().st_blocks*512 for p in OUT.parent.parent.rglob("*")if p.is_file())
  assert physical<11*1024*1024 and os.statvfs(OUT.parent.parent).f_bavail*os.statvfs(OUT.parent.parent).f_frsize>=1568*1024*1024 and os.statvfs("/tmp").f_bavail*os.statvfs("/tmp").f_frsize>=1568*1024*1024
rows=[]
for (g,e,n),x in results.items():
 assert set(x)=={"old","new"} and x["old"]["value"]==x["new"]["value"]
 rows.append({"group":g,"entry":e,"id":n,"old_steps":x["old"]["steps"],"new_steps":x["new"]["steps"]})
for p in tmp.iterdir():p.unlink()
tmp.rmdir()
(OUT/"summary.json").write_bytes(C({"ok":not mismatch,"core_sha256":H(CORE.read_bytes()),"contexts":contexts,"cases":len(rows),"actual_source_runs":2*len(rows),"actual_ir_runs":2*len(rows),"mismatches":mismatch,"results":rows,"scope":"current attested Core selected-entry actual direct run, not original mixed whole workspace admission"}))
assert not mismatch,mismatch
