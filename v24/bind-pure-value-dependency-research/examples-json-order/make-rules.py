#!/usr/bin/env python3
"""Independent contract oracle for synthetic order amendment. No Bind execution."""
import json,runpy,sys
from pathlib import Path
R=Path(sys.argv[1]);OUT=Path(sys.argv[2])
merge=runpy.run_path(str(R/"v24/bind-v108-stdlib-json-merge-patch/oracle/independent_reference.py"))
pointer=runpy.run_path(str(R/"v24/bind-v107-stdlib-json-pointer/oracle/independent_reference.py"))
def err(s):return {"case":"Error","value":s}
def expect(document,patch,p):
 r=merge["apply"](document,patch)
 if r["case"]!="Ok":return err("MergeError")
 revised=r["value"]["json"]; obj=json.loads(revised)
 if not isinstance(obj,dict)or type(obj.get("quantity"))is not int or not 1<=obj["quantity"]<=100 or not all(type(obj.get(k))is str and 1<=len(obj[k].encode())<=128 for k in ("unit_price","discount")):return err("InvalidOrder")
 x=pointer["select"](revised,p)
 if x["case"]!="Ok":return err("PointerError")
 return {"case":"Ok","value":{"document":revised,"selected_json":x["value"]["json"],"selected_kind":x["value"]["kind"]}}
base='{"unit_price":"19.95","quantity":3,"discount":"0.100","metadata":{"keep":"中🙂","drop":true,"delivery/address":{"city":"西安"}},"tags":["A","B"]}'
cases=[
 ("quantity_patch",base,'{"quantity":5}',"/quantity"),
 ("nested_remove",base,'{"metadata":{"drop":null}}',"/metadata"),
 ("escaped_field",base,'{"metadata":{"delivery/address":{"city":"北京"}}}',"/metadata/delivery~1address/city"),
 ("array_projection",base,'{"tags":["X","Y","Z"]}',"/tags/2"),
 ("root_projection",base,'{}',""),
 ("new_price",base,'{"unit_price":"5.00"}',"/unit_price"),
 ("selected_null",base,'{"metadata":{"flag":[null]}}',"/metadata/flag/0"),
 ("root_replacement",base,'[]',"/quantity"),
 ("invalid_quantity",base,'{"quantity":101}',"/quantity"),
 ("zero_quantity",base,'{"quantity":0}',"/quantity"),
 ("wrong_type",base,'{"quantity":"2"}',"/quantity"),
 ("missing_price",base,'{"unit_price":null}',"/quantity"),
 ("empty_text",base,'{"discount":""}',"/quantity"),
 ("missing_path",base,'{}',"/bad"),
 ("bad_index",base,'{}',"/tags/01"),
 ("bad_escape",base,'{}',"/metadata/~2"),
 ("invalid_patch",base,'{"quantity":}',"/quantity"),
 ("invalid_document",'{"quantity":}',"{}","/quantity"),
 ("duplicate_keys",base,'{"quantity":1,"quantity":2}',"/quantity"),
]
with OUT.open("x",encoding="utf-8")as f:
 for name,doc,patch,p in cases:f.write("case("+repr(name)+", document="+repr(doc)+", patch="+repr(patch)+", pointer="+repr(p)+", expected="+repr(expect(doc,patch,p))+")\n")
