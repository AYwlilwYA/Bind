#!/usr/bin/env python3
"""Independent fixed test data. It never reads a Bind execution result."""
from fractions import Fraction
from pathlib import Path
import json,runpy,sys
R=Path(sys.argv[1]); OUT=Path(sys.argv[2]);cases=[]
MIN=-(2**63);MAX=2**63-1
def ok(x):return {"case":"Ok","value":x}
def err(k,x):return {"case":"Error","value":{"case":k,"value":x}}
def fixed(u,s):return {"units":u,"scale":s}
def mode(x):return {"case":x,"value":None}
def add(group,entry,name,args,expected):cases.append({"group":group,"entry":entry,"id":name,"args":args,"expected":expected})
def encode(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(",",":"))
# Both helper independent oracles.
for i,x in enumerate([None,True,False,MIN,MAX,"中🙂\n\"\\",{"z":[2,True,None],"a":"你好"},{"a":{"b":[0,-1]}}]):
 add("values","json.encode",f"json_{i}",{"value":x},encode(x))
def integer(s):
 b=s.encode();neg=b.startswith(b"-");i=int(neg)
 if i==len(b):return err("MissingDigits",None)
 v=0
 for j in range(i,len(b)):
  if not 48<=b[j]<=57:return err("InvalidDigit",{"byte":b[j],"offset":j})
  v=v*10+b[j]-48
  if v>(2**63 if neg else MAX):return err("Overflow",{"offset":j})
 return ok(-v if neg else v)
for i,s in enumerate(["","-","+1"," 1","0","-0","00012","-9223372036854775808","9223372036854775807","9223372036854775808","-9223372036854775809","12x","1中","９","-01","99999999999999999999999999"]):
 add("values","text.parse_i64",f"i64_{i}",{"value":s},integer(s))
# Original published independent Python reference for JSON semantics, not Bind.
pointer=runpy.run_path(str(R/"v24/bind-v107-stdlib-json-pointer/oracle/independent_reference.py"))
merge=runpy.run_path(str(R/"v24/bind-v108-stdlib-json-merge-patch/oracle/independent_reference.py"))
for i,p in enumerate(["","/","/a~1b/~0x","/中","no","/bad~2","/"+"/".join(["x"]*17),"/"+"x"*257,"/"+"x"*1024]):
 add("pointer","tokens",f"tokens_{i}",{"pointer":p},pointer["tokens"](p))
for i,(s,p) in enumerate([('{"a/b":{"~x":[0,true,null]}}','/a~1b/~0x/1'),('{"中":"🙂"}','/中'),('{"x":[1,2]}','/x/01'),('{"x":[1]}','/x/2147483648'),('{"x":1}','/x/a'),('{"x":1}','/missing'),('{"x":}','/x'),('{"x":1,"x":2}','/x'),('{"x":[1]}','/x/2'),('{"x":1}','')]):
 add("pointer","select",f"select_{i}",{"text":s,"pointer":p},pointer["select"](s,p))
for i,(s,p) in enumerate([('{"x":[1,2],"y":true}',['/x/0','/y','/missing']),('{"x":1}',[]),('{"x":1}',["/x"]*33),('bad',['/x'])]):
 add("pointer","select_many",f"many_{i}",{"text":s,"pointers":p},pointer["select_many"](s,p))
for i,(t,p) in enumerate([('{"a":1,"b":2}','{"a":5,"b":null}'),('{"nested":{"a":1,"b":2}}','{"nested":{"b":null,"c":3}}'),('{"a":[1,2]}','{"a":[3]}'),('[1,2]','{"a":1}'),('{"a":1}','null'),('{"a":1}','{"a":1,"a":2}'),('bad','{}'),('{}','bad'),('{}',json.dumps({str(i):i for i in range(257)})),('{}','{"a":'*17+'1'+'}'*17)]):
 add("merge","apply",f"merge_{i}",{"target_text":t,"patch_text":p},merge["apply"](t,p))
# Independent rational reference; error schemas fixed from published contracts.
def scale_error(s):return err("Scale",s)
def legacy_both(op,l,r):
 if not 0<=l["scale"]<=18:return scale_error(l["scale"])
 if not 0<=r["scale"]<=18:return scale_error(r["scale"])
 if l["scale"]!=r["scale"]:return err("ScaleMismatch",{"left":l["scale"],"right":r["scale"]})
 a,b=l["units"],r["units"]
 if op=="compare":return ok((a>b)-(a<b))
 v=a+b if op=="add"else a-b
 return ok(fixed(v,l["scale"])) if MIN<=v<=MAX else err("Overflow",{"operation":op})
def rounded(value,m):
 sign=-1 if value<0 else 1; p=abs(value.numerator);q=value.denominator;n,r=divmod(p,q)
 if m=="Exact"and r:return None
 if m in ("HalfAway","HalfEven") and (2*r>q or (2*r==q and (m=="HalfAway"or n%2))):n+=1
 return sign*n
def binary(op,l,r,s,m):
 for k,v in (("left",l["scale"]),("right",r["scale"]),("output",s)):
  if not 0<=v<=18:return err("Scale",{"operand":k,"value":v})
 x=Fraction(l["units"],10**l["scale"]);y=Fraction(r["units"],10**r["scale"])
 if op=="divide_decimal"and not y:return err("DivisionByZero",None)
 q=(x*y if op=="multiply_decimal"else x/y)*10**s
 z=rounded(q,m)
 if z is None:return err("Inexact",{"left":l,"right":r,"scale":s,"operation":op})
 return ok(fixed(z,s))if MIN<=z<=MAX else err("Overflow",{"scale":s,"operation":op})
# Parse expectations are independent explicit signed decimal boundary facts.
for i,(text,s,expect) in enumerate([
 ("19.95",2,ok(fixed(1995,2))),("-0.10",2,ok(fixed(-10,2))),("12",3,ok(fixed(12000,3))),
 ("9223372036854775807",0,ok(fixed(MAX,0))),("-9223372036854775808",0,ok(fixed(MIN,0))),
 ("9223372036854775808",0,err("Overflow",{"operation":"parse"})),
 ("0.001",2,err("Precision",{"offset":4,"scale":2})),("",2,err("Syntax",{"offset":0,"reason":"missing integer digits"})),
 ("1.",2,err("Syntax",{"offset":2,"reason":"missing fraction digits"})),("1.2",19,err("Scale",19))]):
 add("decimal","parse",f"parse_{i}",{"text":text,"scale":s},expect)
for i,(v,out) in enumerate([(fixed(1995,2),"19.95"),(fixed(-1,2),"-0.01"),(fixed(MIN,0),str(MIN)),(fixed(0,3),"0.000")]):
 add("decimal","format",f"format_{i}",{"value":v},ok(out))
add("decimal","format","format_invalid",{"value":fixed(1,19)},err("Scale",19))
for op,rows in [('add',[(fixed(123,2),fixed(77,2)),(fixed(MAX,0),fixed(1,0)),(fixed(1,2),fixed(1,3))]),('subtract',[(fixed(200,2),fixed(51,2)),(fixed(MIN,0),fixed(1,0)),(fixed(1,-1),fixed(0,0))]),('compare',[(fixed(-1,2),fixed(0,2)),(fixed(1,2),fixed(1,2)),(fixed(2,2),fixed(1,2)),(fixed(1,2),fixed(1,3))])]:
 for i,(l,r) in enumerate(rows):add("decimal",op,f"{op}_{i}",{"left":l,"right":r},legacy_both(op,l,r))
for i,(v,f) in enumerate([(fixed(1995,2),5),(fixed(-7,3),0),(fixed(MAX,0),2),(fixed(MIN,0),-1)]):
 z=v["units"]*f;add("decimal","multiply_integer",f"mul_int_{i}",{"value":v,"factor":f},ok(fixed(z,v["scale"]))if MIN<=z<=MAX else err("Overflow",{"operation":"multiply_integer"}))
for i,(v,s,m) in enumerate([(fixed(125,2),1,"HalfEven"),(fixed(-125,2),1,"HalfAway"),(fixed(129,2),1,"TowardZero"),(fixed(129,2),1,"Exact"),(fixed(1,1),3,"Exact"),(fixed(MAX,0),1,"Exact")]):
 z=rounded(Fraction(v["units"]*10**s,10**v["scale"]),m)
 expect=err("Inexact",{"from_scale":v["scale"],"to_scale":s,"units":v["units"]})if z is None else ok(fixed(z,s))if MIN<=z<=MAX else err("Overflow",{"operation":"rescale"})
 add("decimal","rescale",f"rescale_{i}",{"value":v,"scale":s,"mode":mode(m)},expect)
for op,rows in [
 ("multiply_decimal",[(fixed(125,2),fixed(1999,2),2,"HalfEven"),(fixed(-125,2),fixed(1,0),1,"HalfAway"),(fixed(125,2),fixed(1,0),1,"Exact"),(fixed(MIN,18),fixed(MIN,18),0,"HalfEven"),(fixed(MAX,0),fixed(2,0),0,"Exact"),(fixed(1,-1),fixed(1,0),0,"Exact")]),
 ("divide_decimal",[(fixed(1,0),fixed(3,0),2,"HalfEven"),(fixed(1,0),fixed(8,0),2,"HalfEven"),(fixed(-1,0),fixed(8,0),2,"HalfAway"),(fixed(2,0),fixed(3,0),2,"TowardZero"),(fixed(1,0),fixed(3,0),2,"Exact"),(fixed(1,0),fixed(0,0),2,"Exact"),(fixed(MIN,0),fixed(-1,0),0,"Exact")])]:
 for i,(l,r,s,m) in enumerate(rows):add("decimal",op,f"{op}_{i}",{"left":l,"right":r,"scale":s,"mode":mode(m)},binary(op,l,r,s,m))
with OUT.open("x",encoding="utf-8")as f:json.dump(cases,f,ensure_ascii=False,sort_keys=True,separators=(",",":"));f.write("\n")
print(len(cases),len({(x["group"],x["entry"])for x in cases}))
