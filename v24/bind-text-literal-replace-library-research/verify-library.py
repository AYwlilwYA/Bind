#!/usr/bin/env python3
"""Independent tests of the new package through real original Core source and IR.

No replacement implementation in the test is used to execute the library.
The Python reference uses str.find/count/replace independently.
"""
import hashlib,json,os,random,subprocess,sys
from pathlib import Path
B,CORE,PKG,OUT=map(Path,sys.argv[1:])
assert not OUT.exists() and OUT.parent.is_dir()
OUT.mkdir(mode=0o700)
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
def h(raw):return hashlib.sha256(raw).hexdigest()
def raw(p):return h(p.read_bytes())
def J(p):return json.loads(p.read_bytes())
def run(name,argv,ok=True):
    args=[str(x)for x in argv]
    q=subprocess.run(args,capture_output=True,timeout=180,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
    (OUT/(name+".argv.json")).write_bytes(canon(args));(OUT/(name+".stdout")).write_bytes(q.stdout);(OUT/(name+".stderr")).write_bytes(q.stderr);(OUT/(name+".rc")).write_text(str(q.returncode))
    result=json.loads(q.stdout)
    assert (q.returncode==0)==ok and result["ok"] is ok and not q.stderr,(name,result)
    return result
def error(kind,at,actual,limit):return {"case":"Error","value":{"kind":kind,"at":at,"actual":actual,"limit":limit}}
def oracle(text,needle,replacement,max_matches,max_output_scalars):
    for v,cap,kind in ((text,1024,"TextLimit"),(needle,128,"NeedleLimit"),(replacement,1024,"ReplacementLimit")):
        if len(v)>cap:return error(kind,-1,len(v),cap)
    if not needle:return error("EmptyNeedle",-1,0,1)
    for v,cap,kind in ((max_matches,1024,"InvalidMatchLimit"),(max_output_scalars,4096,"InvalidOutputLimit")):
        if v<0:return error(kind,-1,v,0)
        if v>cap:return error(kind,-1,v,cap)
    at=0;count=0; pieces=[]
    for _ in range(text.count(needle)):
        match=text.find(needle,at);assert match>=at
        count+=1
        if count>max_matches:return error("MatchLimit",match,count,max_matches)
        pieces.extend((text[at:match],replacement)); at=match+len(needle)
        size=sum(len(x)for x in pieces)
        if size>max_output_scalars:return error("OutputLimit",match,size,max_output_scalars)
    value=text.replace(needle,replacement);assert value=="".join(pieces)+text[at:]
    if len(value)>max_output_scalars:return error("OutputLimit",len(text),len(value),max_output_scalars)
    return {"case":"Ok","value":{"text":value,"count":count}}
def a(t,n,r,m=1024,o=4096):
    return dict(text=t,needle=n,replacement=r,max_matches=m,max_output_scalars=o)
cases=[
 ("max_needle",a("🙂"*128,"🙂"*128,"中")),
 ("long_needle",a("🙂"*129,"🙂"*129,"中")),
 ("needle_longer_than_input",a("A","AA","b")),
 ("embedded_nul",a("A\0B\0","\0","Z")),
 ("unicode_max_scalar",a("\U0010ffff中\U0010ffff","\U0010ffff","🙂")),
 ("line_break",a("A\r\nB\r\n","\r\n","\n")),
 ("backslash_literal",a("x\\1y\\1","\\1","$0")),
 ("non_overlap",a("ABABA","ABA","X")),
 ("no_recursive",a("X","X","XX")),
 ("empty_needle",a("x","","")),
 ("long_input",a("x"*1025,"x","a")),
 ("long_replacement",a("x","x","中"*1025)),
 ("negative_match",a("x","x","",-(2**63),0)),
 ("excess_match",a("x","x","",2**63-1,0)),
 ("negative_output",a("x","x","",0,-1)),
 ("excess_output",a("x","x","",1,4097)),
 ("limit_matches",a("xx","x","z",1,100)),
 ("limit_output_match",a("xx","x","🙂🙂",2,3)),
 ("limit_output_tail",a("xABC","x","",1,2)),
 ("zero_output",a("xx","x","",2,0)),
 ("max_matches",a("x"*1024,"x","",1024,0)),
 ("max_output",a("xxxx","x","🙂"*1024,4,4096)),
 ("max_output_minus_one",a("xxxx","x","🙂"*1024,4,4095)),
 ("no_match_zero",a("x","z","",0,1)),
]
rnd=random.Random(20270102)
alphabet="aab中é\u0301🙂\u200d\0"
for i in range(48):
    t="".join(rnd.choice(alphabet)for _ in range(rnd.randrange(0,32)))
    n="".join(rnd.choice(alphabet)for _ in range(rnd.randrange(1,4)))
    if i%3==0 and t:n=t[rnd.randrange(len(t)):]
    r="".join(rnd.choice(alphabet)for _ in range(rnd.randrange(0,5)))
    cases.append((f"random_{i:02d}",a(t,n,r,rnd.randrange(0,10),rnd.randrange(0,45))))
package=J(PKG)
bundle={"schema":"bind-bundle-v1","entry":{"package":package["id"],"version":package["version"],"def":"replace_all"},"packages":[package]}
source=OUT/"transport.json";source.write_bytes(canon(bundle));sh=raw(source)
lock=OUT/"library.lock.json"
run("package-lock",[B,"package-lock","--package",PKG,"--package-entry","replace_all","--library-dir",PKG.parent,"--output",lock])
ordinary=[B,"check","--package",PKG,"--package-entry","replace_all","--library-dir",PKG.parent,"--library-lock",lock,"--language-profile","pure-typed-exits-v37"]
cli_check=run("ordinary-check",ordinary)
base=[source,"--expect-source-sha",sh,"--revision",1]
c=run("source-check",[CORE,"check",*base]); t=run("source-translate",[CORE,"translate",*base])
assert cli_check["engine"]["sha256"]==raw(CORE) and cli_check["library_input"]["derived_bundle_sha256"]==sh==c["source_sha256"]==t["source_sha256"] and cli_check["core"]["checked_ir_sha256"]==c["checked_ir_sha256"]==t["checked_ir_sha256"]
ir=OUT/"checked-ir.json";ir.write_bytes(canon(t["ir"]));ih=raw(ir)
q=run("independent-check-ir",[CORE,"check-ir",ir,"--expect-ir-sha",ih,"--revision",1])
assert q["source_sha256"] is None and q["checked_ir_raw_sha256"]==ih==c["checked_ir_sha256"] and c["effect_mask"]==q["effect_mask"]==0 and c["independent_transport_verified"] and q["independent_transport_verified"]
results=[]
for name,args in cases:
    p=OUT/(name+".args.json");p.write_bytes(canon(args));expected=oracle(**args)
    x=run(name+"-source",[CORE,"run",*base,"--args-file",p,"--budget",5000000])
    y=run(name+"-ir",[CORE,"run-ir",ir,"--expect-ir-sha",ih,"--revision",1,"--args-file",p,"--budget",5000000])
    assert x["value"]==y["value"]==expected and x["steps"]==y["steps"] and x["checked_ir_sha256"]==y["checked_ir_sha256"]==ih and x["effect_mask"]==y["effect_mask"]==0
    results.append({"id":name,"case":expected["case"],"steps":x["steps"],"expected_sha256":h(canon(expected))})
# Ordinary CLI through the actual package and pinned lock for both needle edges.
for n,args in cases[:2]:
    path=OUT/(n+".args.json")
    cmd=ordinary.copy();cmd[1]="run"; z=run(n+"-ordinary",[*cmd,"--args-file",path])
    assert z["core"]["value"]==oracle(**args)
p=OUT/"invalid-type.args.json";p.write_bytes(canon({**a("x","x","x"),"max_matches":"2"}))
bad=run("invalid-type",[CORE,"run",*base,"--args-file",p],False);assert bad["code"]=="E_TYPE"
p=OUT/"max_matches.args.json";bad=run("insufficient-budget",[CORE,"run",*base,"--args-file",p,"--budget",1],False);assert bad["code"]=="E_BUDGET"
assert not any(x.get("value")is not None for x in (bad,))
(OUT/"summary.json").write_bytes(canon({"ok":True,"cases":len(cases),"source_runs":len(results),"independent_ir_runs":len(results),"ordinary_needle_boundary_runs":2,"original_core_refusals":{"wrong_type":"E_TYPE","budget":"E_BUDGET"},"package_sha256":raw(PKG),"core_sha256":raw(CORE),"checked_ir_sha256":ih,"results":results}))
