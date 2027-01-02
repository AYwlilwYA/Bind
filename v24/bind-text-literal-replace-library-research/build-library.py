#!/usr/bin/env python3
"""Generate the original Bind graph package (no runtime implementation in Python)."""
import json
import sys
from pathlib import Path

ERROR = {"record":{"kind":"text","at":"i64","actual":"i64","limit":"i64"}}
SUCCESS = {"record":{"text":"text","count":"i64"}}
RESULT = {"sum":{"Error":ERROR,"Ok":SUCCESS}}

def r(id): return {"op":"ref","id":id}
def c(value): return {"op":"const","value":value}
def p(name,*args): return {"op":"prim","name":name,"args":list(args)}
def b(target,value): return {"op":"bind","target":target,"value":value}
def ret(value): return {"op":"end","value":value}
def when(cond,*body,otherwise=()): return {"op":"activate","mode":"once","cond":cond,"body":list(body),"else":list(otherwise)}
def keep(cond,*body): return {"op":"activate","mode":"keep","cond":cond,"body":list(body),"else":[]}
def record(**fields): return {"op":"record","fields":fields}
def variant(case,value): return {"op":"variant","type":RESULT,"case":case,"value":value}
def fail(kind,at,actual,limit):
    return ret(variant("Error",record(kind=c(kind),at=at,actual=actual,limit=limit)))
def check_count(name,limit,message):
    return when(p("gt",r(name),c(limit)),fail(message,c(-1),r(name),c(limit)))
def range_limit(name,limit,message):
    return [
        when(p("lt",r(name),c(0)),fail(message,c(-1),r(name),c(0))),
        when(p("gt",r(name),c(limit)),fail(message,c(-1),r(name),c(limit))),
    ]

# These are existing Core len/slice/concat of Unicode scalar-indexed text,
# and ordinary typed graph arithmetic/branch/loop. No imports or provider.
body=[
    b("n",p("len",r("text"))),
    b("m",p("len",r("needle"))),
    b("repn",p("len",r("replacement"))),
    check_count("n",1024,"TextLimit"),
    check_count("m",128,"NeedleLimit"),
    check_count("repn",1024,"ReplacementLimit"),
    when(p("eq",r("m"),c(0)),fail("EmptyNeedle",c(-1),c(0),c(1))),
    *range_limit("max_matches",1024,"InvalidMatchLimit"),
    *range_limit("max_output_scalars",4096,"InvalidOutputLimit"),
    b("i",c(0)), b("cursor",c(0)), b("count",c(0)), b("outn",c(0)), b("out",c("")),
    keep(p("le",p("add",r("i"),r("m")),r("n")),
        when(p("eq",p("slice",r("text"),r("i"),p("add",r("i"),r("m"))),r("needle")),
            b("next_count",p("add",r("count"),c(1))),
            when(p("gt",r("next_count"),r("max_matches")),
                fail("MatchLimit",r("i"),r("next_count"),r("max_matches"))),
            b("next_outn",p("add",p("add",r("outn"),p("sub",r("i"),r("cursor"))),r("repn"))),
            when(p("gt",r("next_outn"),r("max_output_scalars")),
                fail("OutputLimit",r("i"),r("next_outn"),r("max_output_scalars"))),
            # Only construct output after checking its exact scalar length.
            b("out",p("concat",p("concat",r("out"),p("slice",r("text"),r("cursor"),r("i"))),r("replacement"))),
            b("outn",r("next_outn")),
            b("count",r("next_count")),
            b("cursor",p("add",r("i"),r("m"))), b("i",r("cursor")),
            otherwise=(b("i",p("add",r("i"),c(1))),))),
    b("finaln",p("add",r("outn"),p("sub",r("n"),r("cursor")))),
    when(p("gt",r("finaln"),r("max_output_scalars")),
        fail("OutputLimit",r("n"),r("finaln"),r("max_output_scalars"))),
    ret(variant("Ok",record(text=p("concat",r("out"),p("slice",r("text"),r("cursor"),r("n"))),count=r("count")))),
]
package={"id":"Bind.Text.Literal","version":"1","exports":["replace_all"],"modules":{"literal":{"defs":{"replace_all":{
    "params":{"text":"text","needle":"text","replacement":"text","max_matches":"i64","max_output_scalars":"i64"},
    "returns":RESULT,"body":body,
}}}}}
if __name__=="__main__":
    dest=Path(sys.argv[1])
    with dest.open("x",encoding="utf-8") as f:
        json.dump(package,f,ensure_ascii=False,sort_keys=True,separators=(",",":"))
        f.write("\n")
