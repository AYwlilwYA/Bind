#!/usr/bin/env python3
"""Independent Python merge/structure and exact Fraction invoice expectations."""
import json,re,runpy,sys
from fractions import Fraction
from pathlib import Path
R=Path(sys.argv[1]);OUT=Path(sys.argv[2]);merge=runpy.run_path(str(R/"v24/bind-v108-stdlib-json-merge-patch/oracle/independent_reference.py"))
MAX=2**63-1;MIN=-(2**63)
def err(s):return {"case":"Error","value":s}
def parse(s,scale):
 if not re.fullmatch(r"-?[0-9]+(?:\.[0-9]{1,"+str(scale)+r"})?",s):return None
 f=Fraction(s)*10**scale
 return f.numerator if f.denominator==1 and MIN<=f.numerator<=MAX else None
def expect(doc,patch):
 result=merge["apply"](doc,patch)
 if result["case"]!="Ok":return err("MergeError")
 revised=result["value"]["json"]; obj=json.loads(revised)
 if not isinstance(obj,dict)or type(obj.get("quantity"))is not int or not 1<=obj["quantity"]<=100 or not all(type(obj.get(k))is str and 1<=len(obj[k].encode())<=128 for k in ("unit_price","discount")):return err("InvalidInvoice")
 price=parse(obj["unit_price"],2)
 if price is None:return err("PriceError")
 if price<0:return err("NegativePrice")
 rate=parse(obj["discount"],3)
 if rate is None:return err("DiscountError")
 if not 0<=rate<=1000:return err("DiscountRange")
 subtotal=price*obj["quantity"]
 if not MIN<=subtotal<=MAX:return err("SubtotalError")
 # Independent rational HalfEven rounding, no binary float.
 discount=round(Fraction(subtotal*rate,1000)); total=subtotal-discount
 return {"case":"Ok","value":{"document":revised,"total":f"{total//100}.{total%100:02d}"}}
base='{"unit_price":"19.95","quantity":3,"discount":"0.100","metadata":{"keep":"中🙂","drop":true}}'
cases=[
 ("normal_patch",base,'{"quantity":5}'),
 ("remove_nested",base,'{"metadata":{"drop":null},"discount":"0.000"}'),
 ("replacement",base,'{"unit_price":"5.00","quantity":4,"discount":"0.500"}'),
 ("half_even_down",'{"unit_price":"0.05","quantity":1,"discount":"0.100"}','{}'),
 ("half_even_up",'{"unit_price":"0.15","quantity":1,"discount":"0.100"}','{}'),
 ("zero_price",base,'{"unit_price":"0.00"}'),
 ("all_discount",base,'{"discount":"1.000"}'),
 ("invalid_quantity",base,'{"quantity":0}'),
 ("remove_price",base,'{"unit_price":null}'),
 ("array_replaces",base,'[]'),
 ("price_precision",base,'{"unit_price":"0.001"}'),
 ("negative_price",base,'{"unit_price":"-0.01"}'),
 ("discount_invalid",base,'{"discount":"0.0001"}'),
 ("discount_over",base,'{"discount":"1.001"}'),
 ("bad_patch",base,'{"quantity":}'),
 ("bad_document",'{"quantity":}','{}'),
 ("subtotal_overflow",'{"unit_price":"92233720368547758.07","quantity":2,"discount":"0.000"}','{}'),
 ("duplicate_keys",base,'{"quantity":1,"quantity":2}'),
]
with OUT.open("x",encoding="utf-8")as f:
 for name,doc,patch in cases:f.write("case("+repr(name)+", document="+repr(doc)+", patch="+repr(patch)+", expected="+repr(expect(doc,patch))+")\n")
