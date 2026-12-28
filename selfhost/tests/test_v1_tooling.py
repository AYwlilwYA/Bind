"""Actual CLI, ELF, transport, and miniature source-alias integration."""
import copy
import json
import os
import random
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
BIN=ROOT/"build/bind"
EX=ROOT/"examples"
REF=Path(os.environ.get("BIND_VR_REFERENCE",str(ROOT.parent/"bind-vr-frozen-1241")))
class ToolingV1(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.dir=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def call(self,*args,ok=True):
        r=subprocess.run(list(map(str,args)),cwd=ROOT,text=True,capture_output=True,timeout=240)
        self.assertEqual(r.returncode,0 if ok else 1,(r.stdout,r.stderr))
        data=json.loads(r.stdout)
        self.assertEqual(data["ok"],ok,data)
        return data
    def file(self,name,value):
        p=self.dir/name;p.write_text(json.dumps(value,separators=(",",":")));return p
    def convert(self,source,variables,language="c",bundle=None,rules=None,ok=True):
        path=self.dir/f"source-{len(list(self.dir.iterdir()))}.txt";path.write_text(source)
        out=path.with_suffix(".json")
        r=subprocess.run([sys.executable,ROOT/"experiments/foreign_call.py",path,
             "--bundle",bundle or EX/"foreign_sdk_bundle.json","--sdk",rules or EX/"foreign_sdk_rules.json",
             "--variables",json.dumps(variables),"--language",language,"--output",out],cwd=ROOT,text=True,capture_output=True,timeout=60)
        self.assertEqual(r.returncode,0 if ok else 1,(r.stdout,r.stderr))
        self.assertEqual(out.exists(),ok)
        return out
    def test_source_call_3_ports_links_once_and_calls_real_c_profile(self):
        graph=self.convert("app(a, 7, c);",{"a":"i64","c":"i64"})
        linked=self.call(BIN,"link",graph)["graph"]
        self.assertEqual(linked["entry"],"foreign-mini-app@1::main")
        main=linked["defs"][linked["entry"]]["body"][0]["value"]
        self.assertEqual(main["target"],"bindc-mini@1::app")
        self.assertEqual([x["port"] for x in main["args"]],["left","middle","right"])
        self.assertEqual(set(linked["defs"]),{"foreign-mini-app@1::main","bindc-mini@1::app","bindc-native-mini@1::Add"})
        self.assertEqual(len(linked["imports"]),1)
        self.call(BIN,"snapshot",graph,ok=False)
        self.call(BIN,"bind",graph,"--path",'["defs"]',"--value","null","--expect","1",ok=False)
        actual=next(iter(linked["imports"].values()))
        self.assertEqual((actual["package"],actual["version"],actual["operation"]),("BindC","1","i64_add"))
        args='{"a":9,"c":5}'
        self.call(BIN,"run",graph,"--args",args,ok=False)
        vm=self.call(BIN,"run",graph,"--args",args,"--allow-host","builtin-c")
        self.assertEqual(vm["value"],58)
        elf=self.dir/"native-call"
        self.call(BIN,"compile",graph,elf,"--scheduler")
        self.assertEqual(elf.read_bytes()[:4],b"\x7fELF")
        self.call(elf,"--args",args,ok=False)
        native=self.call(elf,"--args",args,"--allow-host","builtin-c")
        self.assertEqual(native["value"],vm["value"])
        rules=json.loads((EX/"foreign_sdk_rules.json").read_text())
        rules["calls"]["app"]["ports"]=["right","middle","left"]
        changed=self.convert("app(a, 7, c);",{"a":"i64","c":"i64"},rules=self.file("changed-rules.json",rules))
        self.assertEqual(self.call(BIN,"run",changed,"--args",args,"--allow-host","builtin-c")["value"],26)
    def test_cpp_ordered_mock_stream_and_ambiguous_effects_rejected(self):
        graph=self.convert("cout << a << b << -3;",{"a":"i64","b":"i64"},"cpp")
        linked=self.call(BIN,"link",graph)["graph"]
        self.assertEqual(set(linked["defs"]),{"foreign-mini-app@1::main","bindcpp-buffer-mini@1::Stream.put"})
        current=linked["defs"][linked["entry"]]["body"][0]["value"]
        order=[]
        for _ in range(3):
            self.assertEqual(current["target"],"bindcpp-buffer-mini@1::Stream.put")
            self.assertEqual([x["port"] for x in current["args"]],["stream","value"])
            order.append(current["args"][1]["value"])
            current=current["args"][0]["value"]
        self.assertEqual(order,[{"op":"const","value":-3},{"op":"ref","id":"b"},{"op":"ref","id":"a"}])
        self.assertEqual(self.call(BIN,"run",graph,"--args",'{"a":7,"b":2}')["value"],[7,2,-3])
        for source in ("app(a++,7,c);","app(f(a),7,c);","app(a+1,7,c);","other(a,7,c);","app(a,7,c,8);"):
            self.convert(source,{"a":"i64","c":"i64"},"c",ok=False)
        self.convert("cout << a++ << b;",{"a":"i64","b":"i64"},"cpp",ok=False)
    def test_exact_snapshot_reopen_bind_unbind_and_tamper_reject(self):
        graph=REF/"examples/legacy_closures.json"
        base=self.call(BIN,"snapshot",graph)["snapshot"]
        self.assertEqual(base["revision"],1)
        path=self.file("base.json",base)
        self.assertEqual(self.call(BIN,"run",path)["value"],{"before":16,"after":26})
        source=base["graph"]
        slots=[]
        def scan(x,p):
            if isinstance(x,dict):
                if x.get("op")=="const" and x.get("value")==20:slots.append(p+["value"])
                for k,v in x.items():scan(v,p+[k])
            elif isinstance(x,list):
                for i,v in enumerate(x):scan(v,p+[i])
        scan(source["defs"]["Demo"],["defs","Demo"])
        self.assertEqual(len(slots),1,slots)
        bind_args=["--path",json.dumps(slots[0]),"--value","30","--expect","1"]
        edited=self.call(BIN,"bind",path,*bind_args)["snapshot"]
        self.assertEqual(edited["revision"],2)
        self.assertEqual(edited["store_id"],base["store_id"])
        target=self.file("edit.json",edited)
        self.assertEqual(self.call(BIN,"run",target)["value"],{"before":16,"after":36})
        self.call(BIN,"bind",target,*bind_args,ok=False)
        self.call(BIN,"run",target,"--revision","1",ok=False)
        restored=self.call(BIN,"bind",target,"--path",json.dumps(slots[0]),"--value","null","--expect","2")["snapshot"]
        self.assertEqual(restored["revision"],3)
        self.assertEqual(restored["content_hash"],base["content_hash"])
        self.assertEqual(self.call(BIN,"run",self.file("unbind.json",restored))["value"],{"before":16,"after":26})
        tampered=copy.deepcopy(edited);tampered["transport_hash"]="0"*64
        self.call(BIN,"run",self.file("tampered.json",tampered),ok=False)
    def test_legacy_key_order_and_bad_connections(self):
        base=json.loads((REF/"examples/legacy_combined.json").read_text())
        rng=random.Random(20261228)
        def shuffle(value):
            if isinstance(value,dict):
                items=list(value.items());rng.shuffle(items)
                return {k:shuffle(v) for k,v in items}
            if isinstance(value,list):return [shuffle(x) for x in value]
            return value
        cases=[
            ([["more","skip",{"fault":"bad"}],[],["more","found"],{"fault":"bad"}],"ok","found"),
            ([["more",{"fault":"read failed"}]],"error",{"fault":"read failed"}),
            ([[],["more"]],"ok","not-found"),
            ([{"fault":"row read"}],"error",{"fault":"row read"})]
        path=self.dir/"shuffled.json"
        for _ in range(200):
            path.write_text(json.dumps(shuffle(base),separators=(",",":")))
            self.assertEqual(self.call(BIN,"run",path,"--entry","Demo")["value"],{"before":16,"after":26})
            for rows,reason,value in cases:
                actual=self.call(BIN,"run",path,"--entry","Scan","--args",json.dumps({"input":rows}))
                self.assertEqual(actual["value"],{"reason":reason,"value":value})
        # Original independent scan edit location: change only one error
        # exit to handler and keep a distinct valid found case unchanged.
        where=["defs","Scan","body",1,"body",3,"body",2,"else",0,"else",0]
        raw=base
        for part in where:raw=raw[part]
        self.assertEqual((raw["op"],raw["reason"]),("end","error"))
        original=self.file("scan-base.json",base)
        edited=self.call(BIN,"bind",original,"--path",json.dumps(where),"--value",json.dumps({
             "op":"end","reason":"ok","value":{"op":"const","value":"from-handler"}}),"--expect","1")["snapshot"]
        candidate=self.file("scan-edit.json",edited)
        for rows,expected in (([[{"fault":"bad cell"}]],"from-handler"),([["found"]],"found")):
            self.assertEqual(self.call(BIN,"run",candidate,"--entry","Scan","--args",json.dumps({"input":rows}))["value"],
                             {"reason":"ok","value":expected})
        changes=[]
        def bad(path,value=None,delete=False):
            g=copy.deepcopy(base);item=g
            for part in path[:-1]:item=item[part]
            if delete:del item[path[-1]]
            else:item[path[-1]]=value
            changes.append(g)
        make=["defs","Demo","body",0,"value"]
        const=lambda x:{"op":"const","value":x}
        bad(make+["target"],"no-such-definition")
        bad(make+["target"],delete=True)
        bad(make+["args"],[])
        bad(make+["args",0,"port"],"not-a-port")
        bad(make+["args"],[{"port":"initial","value":const(10)},{"port":"initial","value":const(20)}])
        bad(["defs","Demo","body",1,"value","name"],"nonexistent-primitive")
        bad(["defs","Demo","body",1,"value","args"],[])
        bad(["defs","Demo","body",1,"value","args",0,"id"],"missing-local")
        bad(["defs","Scan","body",1,"mode"],"unknown")
        bad(["defs","Scan","body",2,"reason"],"not-an-exit")
        bad(["defs","Demo","body",5,"target"],"another-context")
        bad(["defs","Demo","body",0],{"op":"atomic","body":[{"op":"wait","event":"e","target":"v"}]})
        bad(["defs","Demo","body",0],{"op":"join","group":const("fake-group"),"target":"v"})
        bad(["defs","Demo","body",0],{"op":"bind","target":"v","value":{"op":"prim","name":"cell_write","args":[const("shared"),const(1)]}})
        for g in changes:
            path.write_text(json.dumps(g,separators=(",",":")))
            self.call(BIN,"check",path,ok=False)
if __name__=="__main__":unittest.main()
