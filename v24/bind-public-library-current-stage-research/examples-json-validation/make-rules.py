#!/usr/bin/env python3
"""Independent predeclared configuration-update rule fixtures.
Python JSON only supplies expected outputs, never executes the Bind graph.
"""
from pathlib import Path
import json,sys
fixtures=[
 ("normal",'{"name":"service","port":8080,"debug":false}',8443),
 ("preserve_nested",'{"name":"web","port":443,"routes":["a","b"],"limits":{"workers":8}}',8080),
 ("same_port",'{"name":"dev","port":3000}',3000),
 ("minimum_port",'{"name":"tiny","port":80}',1),
 ("maximum_port",'{"name":"large","port":8080}',65535),
 ("missing_port",'{"name":"service"}',8080),
 ("wrong_port_type",'{"name":"service","port":"80"}',8080),
 ("old_port_low",'{"name":"service","port":0}',8080),
 ("old_port_high",'{"name":"service","port":65536}',8080),
 ("empty_name",'{"name":"","port":80}',8000),
 ("long_name",'{"name":"'+"x"*129+'","port":80}',8080),
 ("wrong_name_type",'{"name":123,"port":80}',8080),
 ("null_name",'{"name":null,"port":80}',8080),
 ("malformed",'{"name":"svc","port":}',8080),
 ("array_root",'[1,2,3]',8080),
 ("new_port_low",'{"name":"svc","port":80}',0),
 ("new_port_high",'{"name":"svc","port":80}',65536),
 ("port_priority",'{"broken":}',0),
 ("unicode_preserve",'{"note":"中文🙂","name":"服务","port":80}',443),
]
def expected(document,p):
 if not 1<=p<=65535:return {"case":"Error","value":"NewPortRange"}
 try:d=json.loads(document)
 except json.JSONDecodeError:return {"case":"Error","value":"RuleError"}
 if not isinstance(d,dict) or type(d.get("port"))is not int or not 1<=d["port"]<=65535 or type(d.get("name"))is not str or not 1<=len(d["name"].encode("utf-8"))<=128:
  return {"case":"Error","value":"InvalidConfig"}
 old=d["port"]; d["port"]=p
 return {"case":"Ok","value":{"old_port":old,"new_port":p,"document":json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(",",":"))}}
with Path(sys.argv[1]).open("x",encoding="utf-8") as f:
 for name,document,p in fixtures:
  f.write("case("+repr(name)+", document="+repr(document)+", proposed_port="+repr(p)+", expected="+repr(expected(document,p))+")\n")
