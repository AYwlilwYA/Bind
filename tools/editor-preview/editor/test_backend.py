import copy,json,sqlite3,tempfile,unittest,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from annotation_store import Store,NoteError
from backend import BusinessGate,apply_edit,native_run,trusted_binary,EditError
CHECK=ROOT/"tooling/bind-seed"
def C(x):return {"op":"const","value":x}
class EditorTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT);self.addCleanup(self.temp.cleanup);self.path=Path(self.temp.name)/"demo.sqlite"
        src=sqlite3.connect((ROOT/"editor-demo.sqlite").as_uri()+"?mode=ro",uri=True);dst=sqlite3.connect(self.path);src.backup(dst);dst.close();src.close()
        self.s=Store(self.path);self.addCleanup(self.s.close);self.gate=BusinessGate(ROOT/"editor/business-contract.json")
    def head(self):return self.s.head()["head"]
    def anchor(self,kind,did,path):return self.s.get_anchor({"kind":kind,"def":did,"path":path})["id"]
    def edit(self,action):return apply_edit(self.s,action,self.head(),CHECK,self.gate)
    def run_entry(self,entry,args={}):
        r=native_run(self.s.source()[0],args,entry,trusted_binary(CHECK,self.s.head()["checker_sha"]),self.path.parent)
        self.assertTrue(r["ok"],r);return r["value"]
    def reject(self,code,action):
        before=self.s.head();raw=self.s.source()[0]
        with self.assertRaises(EditError) as caught:self.edit(action)
        self.assertEqual(caught.exception.code,code)
        self.assertEqual(self.s.head(),before);self.assertEqual(self.s.source()[0],raw)
        return caught.exception.details
    def test_drag_real_move_preserve_notes_and_result(self):
        self.assertEqual(self.run_entry("main",{"source":5}),15)
        a=self.anchor("operation","sum_to",["body",0]);b=self.anchor("operation","sum_to",["body",1])
        note=self.s.query(target=a)[0]["id"]
        r=self.edit({"op":"move","anchor":a,"to_index":1})
        self.assertEqual(r["business"]["passed"],6)
        self.assertEqual(self.s.get_anchor(a)["selector"]["path"],["body",1])
        self.assertEqual(self.s.get_anchor(b)["selector"]["path"],["body",0])
        self.assertEqual(self.s.query(target=a)[0]["id"],note)
        self.assertEqual(self.run_entry("main",{"source":5}),15)
    def test_type_valid_business_reject_and_port_alignment(self):
        literal=self.anchor("value","main",["body",1,"value","args",1,"value","value"])
        details=self.reject("E_BUSINESS",{"op":"constant","anchor":literal,"value":1})
        self.assertFalse(details["results"][-1]["passed"]);self.assertEqual(details["results"][-1]["actual"],16)
        self.assertEqual(self.run_entry("main",{"source":5}),15)
        call=self.anchor("call","main",["body",1,"value"])
        details=self.reject("E_SOURCE",{"op":"disconnect","anchor":call,"port":"right"})
        self.assertTrue(any(x["missing"]==["right"] for x in details["impact"]["unaligned_ports"]))
        details=self.reject("E_SOURCE",{"op":"signature","def":"add","params":{"left":"i64","right":"i64","third":"i64"},"returns":"i64"})
        self.assertTrue(any(x["missing"]==["third"] for x in details["impact"]["unaligned_ports"]))
    def test_connect_and_explicit_signature_disconnect(self):
        c=self.anchor("call","display_probe",["body",0,"value"]);edge=self.anchor("data_edge","display_probe",["body",0,"value","args",0])
        note=self.s.add_many([{"target":edge,"text":"tag 连接说明"}],self.head())["notes"][0]["note_id"]
        r=self.edit({"op":"connect","anchor":c,"port":"tag","value":C(7)})
        self.assertEqual(r["business"]["passed"],6);self.assertEqual(self.s.query(target=edge)[0]["id"],note)
        self.assertEqual(self.run_entry("display_probe"),2)
        r=self.edit({"op":"signature","def":"probe","params":{},"returns":"i64","propagate_remove":True})
        self.assertEqual(r["business"]["passed"],6);self.assertEqual(r["impact"]["unaligned_ports"],[])
        self.assertEqual(self.s.get_anchor(edge)["status"],"orphan")
        self.assertEqual(self.s.source()[1]["defs"]["display_probe"]["body"][0]["value"]["args"],[])
        self.assertEqual(self.run_entry("display_probe"),2)
    def test_constant_actual_result_insert_delete_new_def(self):
        before=self.run_entry("display_probe");literal=self.anchor("value","probe",["body",0,"value","value"])
        r=self.edit({"op":"constant","anchor":literal,"value":3})
        self.assertEqual((before,self.run_entry("display_probe")),(2,3));self.assertEqual(r["business"]["passed"],6)
        self.edit({"op":"insert","def":"main","block":["body"],"index":0,"statement":{"op":"bind","target":"unused","value":C(9)}})
        a=self.anchor("operation","main",["body",0]);self.s.add_many([{"target":a,"text":"新增积木"}],self.head())
        self.edit({"op":"delete","anchor":a});self.assertEqual(self.s.get_anchor(a)["status"],"orphan")
        self.edit({"op":"new_definition","id":"extra","definition":{"params":{},"returns":"i64","body":[{"op":"end","value":C(4)}]}})
        self.assertEqual(self.run_entry("extra"),4);self.assertEqual(self.run_entry("main",{"source":5}),15)
    def test_editor_stale_reject(self):
        h=self.head();a=self.anchor("value","probe",["body",0,"value","value"])
        self.edit({"op":"constant","anchor":a,"value":3})
        with self.assertRaises(NoteError) as caught:apply_edit(self.s,{"op":"constant","anchor":a,"value":4},h,CHECK,self.gate)
        self.assertEqual(caught.exception.code,"E_STALE");self.assertEqual(self.run_entry("display_probe"),3)
if __name__=="__main__":unittest.main()
