"""Real loopback HTTP editor integration using scratch project copy.
No fake backend, and no rendering-engine claim."""
import json,pathlib,re,socket,sqlite3,subprocess,tempfile,urllib.request,urllib.error
ROOT=pathlib.Path(__file__).resolve().parents[1];rows=[]
def mark(case,**kw):rows.append({"case":case,**kw});print("PASS",case,flush=True)
def clone(s,d):
    a=sqlite3.connect(s.as_uri()+"?mode=ro",uri=True);b=sqlite3.connect(d);a.backup(b);a.close();b.close()
with tempfile.TemporaryDirectory(dir=ROOT,prefix="editor-http-") as d:
 d=pathlib.Path(d);demo=d/"demo.sqlite";master=d/"master.sqlite";clone(ROOT/"editor-demo.sqlite",demo);clone(ROOT/"editor-master.sqlite",master)
 with socket.socket() as s:s.bind(("127.0.0.1",0));port=s.getsockname()[1]
 url=f"http://127.0.0.1:{port}"
 service=subprocess.Popen(["python3",str(ROOT/"editor/backend.py"),"--port",str(port),"--demo",str(demo),"--master",str(master)],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 try:
  assert service.stdout.readline().strip()==url
  page=urllib.request.urlopen(url).read().decode();token=re.search(r'name="bind-session" content="([^"]+)"',page).group(1)
  def request(path,body=None,headers=None):
   h={"X-Bind-Session":token,"Origin":url}
   if headers:h.update(headers)
   if body is not None:h["Content-Type"]="application/json"
   rq=urllib.request.Request(url+path,data=json.dumps(body).encode() if body is not None else None,headers=h)
   try:
    with urllib.request.urlopen(rq,timeout=60) as r:return r.status,json.loads(r.read())
   except urllib.error.HTTPError as e:return e.code,json.loads(e.read())
  def get(path,project="demo"):
   code,r=request(path+("&" if "?" in path else "?")+"project="+project);assert code==200 and r["ok"],r;return r["result"]
  def post(path,body,project="demo"):
   return request(path,{"project":project,**body})
  def query(did):return get("/api/definition?def="+did)
  def edit(action,ok=True,expected=None):
   h=get("/api/tree")["head"]["head"] if expected is None else expected
   code,r=post("/api/edit",{"expect":h,"action":action})
   if ok:assert code==200 and r["ok"],r;return r["result"]
   assert code==400 and not r["ok"],r;assert get("/api/tree")["head"]["head"]==h;return r
  def anchor(did,kind,path):
   return next(x["id"] for x in query(did)["objects"] if x["kind"]==kind and x["selector"].get("path")==path)
  def execute(did,args={}):
   code,r=post("/api/run",{"entry":did,"args":args});assert code==200 and r["ok"] and r["result"]["execution"]["ok"],r;return r["result"]["execution"]["value"]
  assert request("/api/tree?project=demo",headers={"X-Bind-Session":"invalid"})[0]==403
  assert request("/api/edit",{"project":"demo","expect":2,"action":{}},headers={"Origin":"http://evil.invalid"})[0]==403
  mark("real local token/same-origin rejection")
  assert get("/api/catalog")["canonical"]["add"]["display"]["zh"]["label"]=="加法"
  assert execute("main",{"source":5})==15;mark("real source+typed builtin catalog+execution",value=15)
  a=anchor("sum_to","operation",["body",0]);b=anchor("sum_to","operation",["body",1])
  r=edit({"op":"move","anchor":a,"to_index":1});assert r["business"]["passed"]==6 and anchor("sum_to","operation",["body",1])==a and anchor("sum_to","operation",["body",0])==b
  assert execute("main",{"source":5})==15;mark("HTTP drag semantic reorder with retained stable IDs")
  head=get("/api/tree")["head"]["head"];code,r=post("/api/note/add",{"expect":head,"anchor":a,"text":"HTTP实测便签"});assert code==200
  note=r["result"]["notes"][0]["note_id"];h=r["result"]["head"]
  code,r=post("/api/note/edit",{"expect":h,"note_id":note,"text":"修改文本"});assert code==200
  code,r=post("/api/note/delete",{"expect":r["result"]["head"],"note_id":note});assert code==200
  assert all(n["id"]!=note for n in get("/api/notes?anchor="+a)["notes"]);mark("HTTP real note add/edit/delete")
  call=anchor("main","call",["body",1,"value"])
  r=edit({"op":"connect","anchor":call,"port":"right","value":{"op":"const","value":1}},False)
  assert r["code"]=="E_BUSINESS" and r["details"]["results"][-1]["actual"]==16 and execute("main",{"source":5})==15
  mark("HTTP business rejection preserves previous source/value")
  r=edit({"op":"disconnect","anchor":call,"port":"right"},False);assert r["code"]=="E_SOURCE" and any(x["missing"]==["right"] for x in r["details"]["impact"]["unaligned_ports"])
  mark("HTTP disconnected port rejects and reports exact missing port")
  literal=anchor("probe","value",["body",0,"value","value"]);assert execute("probe",{"tag":1})==2
  r=edit({"op":"constant","anchor":literal,"value":3});assert execute("probe",{"tag":1})==3
  mark("HTTP legitimate constant change executes new value",before=2,after=3)
  r=edit({"op":"signature","def":"probe","params":{},"returns":"i64","propagate_remove":True})
  assert r["impact"]["unaligned_ports"]==[] and execute("display_probe")==3
  mark("HTTP explicit signature+disconnect transaction")
  edit({"op":"new_definition","id":"new_func","definition":{"params":{},"returns":"i64","body":[{"op":"end","value":{"op":"const","value":4}}]}})
  assert execute("new_func")==4
  edit({"op":"insert","def":"main","block":["body"],"index":0,"statement":{"op":"bind","target":"new_slot","value":{"op":"const","value":9}}})
  inserted=anchor("main","operation",["body",0]);edit({"op":"delete","anchor":inserted})
  assert execute("main",{"source":5})==15;mark("HTTP definition/add/delete actual operations")
  head=get("/api/tree")["head"]["head"]
  code,r=post("/api/edit",{"expect":head-1,"action":{"op":"constant","anchor":literal,"value":4}})
  assert code==400 and r["code"]=="E_STALE" and get("/api/tree")["head"]["head"]==head;mark("HTTP stale CAS rejection")
  source=json.loads(get("/api/source")["source"]);assert source["defs"]["probe"]["params"]=={} and "new_func" in source["defs"] and "notes" not in source
  mark("HTTP same authoritative program bytes projection")
  tree=get("/api/tree","master");assert sum(len(m["definitions"]) for m in tree["modules"])==49
  main=get("/api/definition?def=compile","master");calls=[o for o in main["objects"] if o["kind"]=="call" and o["sample"].get("target")=="check"];assert len(calls)==1
  check=get("/api/definition?def=check","master");assert check["id"]=="check"
  r=post("/api/edit",{"expect":tree["head"]["head"],"action":{}},project="master")[1];assert r["code"]=="E_READONLY";mark("HTTP actual 49-definition navigation + semantic lock")
 finally:
  service.terminate();service.wait(timeout=10)
(ROOT/"evidence/editor-http-results.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n")
print("Passed",len(rows),"actual HTTP integration groups")
