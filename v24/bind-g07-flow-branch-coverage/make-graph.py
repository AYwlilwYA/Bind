#!/usr/bin/env python3
"""Own scalar graph creation via original readable parser and direct allocator."""
import hashlib,json,os,runpy,sys
from pathlib import Path
def require(v,msg):
    if not v:raise ValueError(msg)
def main():
    require(len(sys.argv) in (6,8),"usage: make-graph.py TRUSTED_BIND CLI_SHA MODULE_MANIFEST RULES NEW_OUTPUT_DIRECTORY [PACKAGE ENTRY]")
    cli=Path(sys.argv[1]);expected=sys.argv[2];manifest=Path(sys.argv[3]);rules=Path(sys.argv[4]);out=Path(sys.argv[5]).absolute()
    package,entry=sys.argv[6:] if len(sys.argv)==8 else ("App.FulfillmentPaths","main")
    require(cli.is_absolute() and cli.resolve()==cli and cli.is_file() and cli.stat().st_nlink==1 and hashlib.sha256(cli.read_bytes()).hexdigest()==expected,"trusted actual CLI identity/SHA required")
    require(not os.path.lexists(out) and out.parent.is_dir() and out.resolve()==out and not out.is_relative_to(cli.parent.parent),"new external output directory required")
    sys.dont_write_bytecode=True;os.environ["PYTHONDONTWRITEBYTECODE"]="1"
    # Original CLI import path/flat authority loader; no main invocation.
    sys.path.insert(0,str(cli.parent))
    env=runpy.run_path(str(cli),run_name="bind_draft_authoring")
    env["get_flat_project"]("standard-0.1-workbench-direct-large-locked")
    import project_text_bootstrap as t
    import project_multifile_text as m
    import standard_direct_large as d
    require(all(Path(x.__file__).resolve().parent==cli.parent for x in (t,m,d)),"exact original authoring modules")
    mp,mi,mf,mapping,merged,ids,typed=m.read_modules(manifest,t)
    require(not typed,"explicit pure scalar authored modules only")
    app,params,orders=t.source_draft(merged,package,"1",entry,None,None,allow_operator_helpers=False)
    flat=app["modules"]["main"]["defs"]
    require(set(flat)=={f for fs in mapping.values() for f in fs} and len(flat)<=8,"exact authored bounded module definitions")
    # Original module placement only; no call or body reconstruction.
    app={**app,"modules":{name:{"defs":{f:flat[f]for f in fs}}for name,fs in mapping.items()}}
    wire={"schema":d.SCHEMA,"entry":{"package":package,"version":"1","def":entry},"packages":[app],"types":{},"role_scope":[]}
    _,ds=d.up.views(wire);pr=d.tp.initial(d.bn.port_view(ds))
    for name,order in orders.items():
        fq=package+"@1::"+name;slots=d.slots(pr,fq);pr["display"][fq]=[slots[n]for n in order]
    d.tp.verify(d.bn.port_view(ds),pr);src=d.direct_from_wire(wire,pr);back,actual,_=d.wire_from_direct(src)
    require(t.canon(back)==t.canon(wire) and t.canon(actual)==t.canon(pr),"original allocator inverse must match")
    _,raw=t.capture(rules)
    policy=t.rules_draft(raw,package+"@1::"+entry,params)
    out.mkdir(mode=0o700)
    for p,obj in ((out/"initial-graph.json",src),(out/"independent-rules.json",policy)):
        with p.open("xb") as f:f.write(t.canon(obj))
    print(json.dumps({"ok":True,"source_sha256":hashlib.sha256(t.canon(src)).hexdigest(),"policy_sha256":hashlib.sha256(t.canon(policy)).hexdigest(),"definitions":len(flat),"modules":len(mapping),"original_inverse_exact":True,"approval_granted":False}))
if __name__=="__main__":main()
