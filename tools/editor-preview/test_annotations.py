import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from annotation_store import Store,NoteError,canonical,digest,index_graph,selector_key,render_map
ROOT=Path(__file__).parent.resolve();CHECKER=ROOT/"tooling/bind-seed"
def C(x):return {"op":"const","value":x}
def R(x):return {"op":"ref","id":x}
def B(x,v):return {"op":"bind","target":x,"value":v}
def E(v):return {"op":"end","value":v}
def P(n,*args):return {"op":"prim","name":n,"args":list(args)}
def fn(params,body):return {"params":params,"returns":"i64","body":body}
def graph():
    return {"schema":1,"entry":"main","defs":{
      "main":fn({"n":"i64"},[B("x",C(1)),B("x",C(1)),
        B("y",{"op":"call","target":"plus","args":[{"port":"a","value":R("x")},{"port":"b","value":R("n")}]}),
        {"op":"activate","mode":"once","cond":P("gt",R("x"),C(0)),"body":[B("y",P("add",R("y"),C(1)))],"else":[]},E(R("y"))]),
      "plus":fn({"a":"i64","b":"i64"},[E(P("add",R("a"),R("b")))]),
      "spare":fn({"v":"i64"},[E(R("v"))])
    }}
def select(kind,did="main",**kw):return {"kind":kind,"def":did,**kw}
class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT);self.addCleanup(self.temp.cleanup);self.dir=Path(self.temp.name)
        self.path=self.dir/"db.sqlite";self.g=graph();self.raw=canonical(self.g)+b"\n"
        self.s=Store.init(self.path,self.raw,"test-app","测试",{"主模块":["main"],"工具":["plus","spare"]},CHECKER);self.addCleanup(self.s.close)
    def expect(self,code,fn):
        before=self.s.head()
        with self.assertRaises(NoteError) as caught:fn()
        self.assertEqual(caught.exception.code,code);self.assertEqual(self.s.head(),before)
    def add(self,target,text):
        return self.s.add_many([{"target":target,"text":text}],self.s.head()["head"])["notes"][0]
    def test_multi_notes_and_query_types(self):
        anchor=self.s.get_anchor(select("call",path=["body",2,"value"]))
        a=self.add(anchor["id"],"调用同一个 plus");b=self.add(anchor["id"],"<script>只是一张便签</script>")
        self.assertNotEqual(a["note_id"],b["note_id"]);self.assertEqual(a["anchor_id"],b["anchor_id"])
        self.assertEqual(len(self.s.query(target=anchor["id"])),2)
        self.s.edit(a["note_id"],"调用说明改过",self.s.head()["head"])
        self.s.edit(b["note_id"],None,self.s.head()["head"],True)
        self.assertEqual([x["text"] for x in self.s.query(target=anchor["id"])],["调用说明改过"])
        self.assertEqual(len(self.s.query(target=anchor["id"],include_deleted=True)),2)
        self.add(select("definition","plus"),"加法工具");self.add(select("port","plus",port="a"),"左数")
        self.add(select("variable",slot="x"),"槽x，不是运行实例")
        self.add(select("condition",path=["body",3,"cond"]),"条件判断")
        self.add(select("operation",path=["body",0]),"<script>literal note</script>")
        self.add(select("value",path=["body",0,"value","value"]),"常量 1")
        self.add(select("data_edge",path=["body",2,"value","args",0]),"稳定a连接")
        self.add({"kind":"application","id":"test-app"},"项目说明")
        self.add({"kind":"module","id":"工具"},"模块说明")
        self.assertEqual(self.s.source()[0],self.raw);self.assertEqual(self.s.head()["program_rev"],1)
        self.expect("E_TARGET",lambda:self.add(select("operation",path=["body",999]),"无"))
        map_=self.s.graph_map();html=render_map(map_).decode()
        self.assertIn("&lt;script&gt;literal note&lt;/script&gt;",html);self.assertNotIn("<script>literal note</script>",html)
        self.assertIn("加法（",html);self.assertIn("打开调用定义",html)
    def test_exact_duplicate_move(self):
        a=self.s.get_anchor(select("operation",path=["body",0]));b=self.s.get_anchor(select("operation",path=["body",1]))
        self.assertEqual(a["evidence"],b["evidence"]);self.assertNotEqual(a["id"],b["id"])
        na=self.add(a["id"],"第一张相同节点的对象");nb=self.add(b["id"],"第二张相同节点的对象")
        child=self.s.get_anchor(select("value",path=["body",0,"value","value"]))
        self.add(child["id"],"第一节点内部常量")
        prev=self.s.head()["semantic_sha"]
        r=self.s.move(a["id"],1,self.s.head()["head"],CHECKER)
        self.assertEqual(r["semantic_sha"],prev);self.assertEqual(self.s.source()[0],self.raw)
        self.assertEqual(self.s.get_anchor(a["id"])["selector"]["path"],["body",1])
        self.assertEqual(self.s.get_anchor(b["id"])["selector"]["path"],["body",0])
        self.assertEqual(self.s.get_anchor(child["id"])["selector"]["path"],["body",1,"value","value"])
        self.assertEqual(self.s.query(target=a["id"])[0]["id"],na["note_id"])
        self.assertEqual(self.s.query(target=b["id"])[0]["id"],nb["note_id"])
        self.assertEqual(r["orphaned"],0)
    def test_replacement_orphan_and_explicit_migration(self):
        first=self.s.get_anchor(select("operation",path=["body",0]))
        second=self.s.get_anchor(select("operation",path=["body",1]))
        self.add(first["id"],"第一");self.add(second["id"],"第二")
        new=graph();new["defs"]["main"]["body"].insert(0,B("z",C(7)))
        raw=canonical(new)+b"\n";target=select("operation",path=["body",1]);new_e=index_graph(new)[selector_key(target)]
        good={"anchor_id":first["id"],"old_sha":first["evidence"],"target":target,"new_sha":new_e.evidence,"allow_changed":False}
        bad=dict(good,old_sha="0"*64)
        self.expect("E_MIGRATION",lambda:self.s.replace(raw,self.s.head()["head"],CHECKER,[bad]))
        collision=dict(good,anchor_id=second["id"],old_sha=second["evidence"])
        self.expect("E_MIGRATION",lambda:self.s.replace(raw,self.s.head()["head"],CHECKER,[good,collision]))
        self.s.replace(raw,self.s.head()["head"],CHECKER,[good])
        self.assertEqual(self.s.get_anchor(first["id"])["selector"],target)
        self.assertEqual(self.s.get_anchor(second["id"])["status"],"orphan")
        active=self.s.get_anchor(select("operation",path=["body",2]))
        self.assertNotEqual(active["id"],second["id"]);self.assertEqual(self.s.query(target=active["id"]),[])
        self.expect("E_ORPHAN",lambda:self.add(second["id"],"不能自动贴回"))
        # Changing source object content requires declared old/new evidence
        # and explicit allow_changed; wrong path or accidental equality refused.
        old=self.s.get_anchor(first["id"])
        changed=copy.deepcopy(new);changed["defs"]["main"]["body"][1]["value"]=C(5)
        target_e=index_graph(changed)[selector_key(target)]
        mapping={"anchor_id":old["id"],"old_sha":old["evidence"],"target":target,"new_sha":target_e.evidence,"allow_changed":False}
        self.expect("E_MIGRATION",lambda:self.s.replace(canonical(changed),self.s.head()["head"],CHECKER,[mapping]))
        mapping["allow_changed"]=True;self.s.replace(canonical(changed),self.s.head()["head"],CHECKER,[mapping])
        self.assertEqual(self.s.get_anchor(first["id"])["evidence"],target_e.evidence)
    def test_delete_reuse_and_invalid_source(self):
        a=self.add(select("definition","spare"),"旧spare")
        port=self.add(select("port","spare",port="v"),"旧参数")
        new=graph();del new["defs"]["spare"];self.s.replace(canonical(new),self.s.head()["head"],CHECKER)
        self.assertEqual(self.s.get_anchor(a["anchor_id"])["status"],"orphan")
        self.s.replace(self.raw,self.s.head()["head"],CHECKER)
        self.assertNotEqual(self.s.get_anchor(select("definition","spare"))["id"],a["anchor_id"])
        self.assertNotEqual(self.s.get_anchor(select("port","spare",port="v"))["id"],port["anchor_id"])
        self.assertEqual(self.s.query(target=a["anchor_id"])[0]["status"],"orphan")
        invalid=graph();invalid["defs"]["main"]["body"][-1]=E(R("no-such"))
        old=self.s.source()[0]
        self.expect("E_SOURCE",lambda:self.s.replace(canonical(invalid),self.s.head()["head"],CHECKER))
        self.assertEqual(self.s.source()[0],old)
    def test_local_slot_reuse_and_call_reorder(self):
        old=self.add(select("variable",slot="x"),"旧槽")
        # Remove x entirely in a valid source revision, then reuse textual ID.
        minimal=graph();minimal["defs"]["main"]["body"]=[E(R("n"))]
        self.s.replace(canonical(minimal),self.s.head()["head"],CHECKER)
        self.assertEqual(self.s.get_anchor(old["anchor_id"])["status"],"orphan")
        self.s.replace(self.raw,self.s.head()["head"],CHECKER)
        self.assertNotEqual(self.s.get_anchor(select("variable",slot="x"))["id"],old["anchor_id"])
        edge_a=self.add(select("data_edge",path=["body",2,"value","args",0]),"a边")
        edge_b=self.add(select("data_edge",path=["body",2,"value","args",1]),"b边")
        self.s.move(edge_a["anchor_id"],1,self.s.head()["head"],CHECKER)
        self.assertEqual(self.s.get_anchor(edge_a["anchor_id"])["selector"]["path"][-1],1)
        self.assertEqual(self.s.get_anchor(edge_b["anchor_id"])["selector"]["path"][-1],0)
        self.assertEqual(self.s.source()[1]["defs"]["main"]["body"][2]["value"]["args"][1]["port"],"a")
    def test_two_process_cas(self):
        h=self.s.head()["head"];target=canonical(select("definition","main")).decode()
        cmd=[sys.executable,str(ROOT/"annotation_store.py"),"add",str(self.path),"--expect",str(h),"--target",target,"--text"]
        a=subprocess.Popen(cmd+["A"],stdout=subprocess.PIPE,text=True)
        b=subprocess.Popen(cmd+["B"],stdout=subprocess.PIPE,text=True)
        values=[json.loads(x.communicate(timeout=30)[0]) for x in (a,b)]
        self.assertEqual(sorted(v["ok"] for v in values),[False,True])
        self.assertEqual(next(x for x in values if not x["ok"])["code"],"E_STALE")
        self.assertEqual(self.s.head()["head"],h+1);self.assertEqual(len(self.s.query(defid="main")),1)
        self.assertEqual(self.s.source()[0],self.raw)
if __name__=="__main__":unittest.main()
