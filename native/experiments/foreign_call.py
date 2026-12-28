"""Tiny, deliberately non-general C/C++ source-call migration.

The local SDK bundle and rule file are the only interface authority: import
coordinates/port IDs are validated against the actual exported Bind
definition. No C evaluation or guessing of parameter/call order is performed.
The emitted graph is then checked/linked by the real native compiler. This is
not a C parser, C++ overload resolver, macro expander, or runtime interpreter.
"""
import argparse
import copy
import json
from pathlib import Path
import re

IDENT=r"[A-Za-z_][A-Za-z_0-9]*"
ARG_RE=re.compile(rf"(?:{IDENT}|-?(?:0|[1-9][0-9]*))\Z")
CALL_RE=re.compile(rf"\s*({IDENT})\s*\(([^()]*)\)\s*;?\s*\Z")
STREAM_RE=re.compile(rf"\s*({IDENT})\s*((?:<<\s*(?:{IDENT}|-?(?:0|[1-9][0-9]*))\s*)+)\s*;?\s*\Z")
def exact(x,keys,label):
    if not isinstance(x,dict) or set(x)!=set(keys): raise ValueError(f"invalid {label}")
    return x

def convert(source,bundle,sdk,variables=None,language="c"):
    """Support a declared direct call or C++ ordered buffered stream subset."""
    variables={} if variables is None else variables
    if not isinstance(sdk,dict) or set(sdk) not in ({"schema","calls"},{"schema","calls","streams"}):
        raise ValueError("invalid SDK declaration")
    if sdk["schema"]!="bind-foreign-call-v1" or not isinstance(sdk["calls"],dict):
        raise ValueError("unsupported SDK declaration")
    if language not in ("c","cpp"): raise ValueError("language must be c or cpp")
    if not isinstance(variables,dict) or any(not re.fullmatch(IDENT,k) or v!="i64" for k,v in variables.items()):
        raise ValueError("mini subset accepts named i64 immutable variables")

    def definition_of(target):
        exact(target,("package","version","def"),"stable export reference")
        packages=[p for p in bundle["packages"] if p["id"]==target["package"] and p["version"]==target["version"]]
        if len(packages)!=1: raise ValueError("declared SDK package version missing or ambiguous")
        package=packages[0]
        if target["def"] not in package["exports"] or target["def"] not in package["defs"]:
            raise ValueError("SDK must reference a real exported definition")
        return package["defs"][target["def"]]

    def argument(v):
        if not ARG_RE.fullmatch(v):
            raise ValueError("argument not pure mini-subset i64 literal/variable; C/C++ evaluation order is not inferred")
        if re.fullmatch(IDENT,v):
            if v not in variables: raise ValueError(f"undeclared immutable variable: {v}")
            return {"op":"ref","id":v}
        n=int(v)
        if not -(1<<63)<=n<(1<<63): raise ValueError("integer outside exact i64")
        return {"op":"const","value":n}

    m=CALL_RE.fullmatch(source)
    stream=STREAM_RE.fullmatch(source)
    if m:
        name,raw=m.groups()
        rule=sdk["calls"].get(name)
        exact(rule,("languages","target","source_parameters","ports"),f"declared call {name}")
        if language not in rule["languages"]: raise ValueError("call not declared for the requested language")
        target=rule["target"];definition=definition_of(target)
        source_params=rule["source_parameters"];ports=rule["ports"]
        if (not isinstance(source_params,list) or not isinstance(ports,list) or
            len(set(source_params))!=len(source_params) or len(set(ports))!=len(ports) or
            len(source_params)!=len(ports) or not all(re.fullmatch(IDENT,p) for p in source_params) or
            set(ports)!=set(definition["params"]) or any(definition["params"][p]!="i64" for p in ports)):
            raise ValueError("SDK declaration does not match exact stable ports/types of exported Bind definition")
        values=[] if not raw.strip() else [x.strip() for x in raw.split(",")]
        if len(values)!=len(ports): raise ValueError("source arity does not match declared interface")
        result={"op":"call","target":copy.deepcopy(target),
                "args":[{"port":port,"value":argument(v)} for port,v in zip(ports,values)]}
        returns=definition["returns"]
    elif stream and language=="cpp":
        name,raw=stream.groups()
        rule=sdk.get("streams",{}).get(name)
        exact(rule,("target","stream_port","value_port","profile"),"declared stream")
        if rule["profile"]!="ordered-i64-buffer":raise ValueError("unsupported stream profile")
        target=rule["target"];definition=definition_of(target)
        sp,vp=rule["stream_port"],rule["value_port"]
        returns={"list":"i64"}
        if sp==vp or definition["params"]!={sp:returns,vp:"i64"} or definition["returns"]!=returns:
            raise ValueError("stream rule does not match actual exported interface")
        # This mock adapter captures inserted values as a list; it is NOT a
        # standard std::ostream formatting, locale, flushing or I/O guarantee.
        # Nested call first in ordered edge list ensures previous insertion
        # completes before invoking the next one.
        result={"op":"list","items":[]}
        for v in raw.split("<<")[1:]:
            result={"op":"call","target":copy.deepcopy(target),"args":[
                {"port":sp,"value":result},{"port":vp,"value":argument(v.strip())}]}
    else:
        raise ValueError("only a declared direct call or ordered mini C++ stream is supported; effectful/compound arguments are rejected")
    if any(p["id"]=="foreign-mini-app" for p in bundle["packages"]):
        raise ValueError("reserved package ID in SDK")
    entry={"package":"foreign-mini-app","version":"1","def":"main"}
    app={"id":entry["package"],"version":entry["version"],"exports":["main"],"defs":{
        "main":{"params":variables,"returns":returns,"body":[{"op":"end","value":result}]}}}
    return {"schema":"bind-bundle-v1","entry":entry,"packages":copy.deepcopy(bundle["packages"])+[app]}

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("source",help="path to a single miniature C or C++ direct call")
    a.add_argument("--bundle",required=True);a.add_argument("--sdk",required=True)
    a.add_argument("--variables",default="{}");a.add_argument("--language",choices=["c","cpp"],default="c")
    a.add_argument("--output",required=True)
    args=a.parse_args()
    converted=convert(Path(args.source).read_text(),json.loads(Path(args.bundle).read_text()),
                      json.loads(Path(args.sdk).read_text()),json.loads(args.variables),args.language)
    with open(args.output,"x") as f:json.dump(converted,f,ensure_ascii=False,sort_keys=True,separators=(",",":"));f.write("\n")

if __name__=="__main__": main()
