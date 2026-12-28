"""V1.1 user-facing policy and real C callback CLI integration.

Separate from low-level SDK races and AOT provider object tests. Each command
starts a real independent native process; neither Python nor fixture data
precomputes a successful runtime response.
"""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
BIN=ROOT/"build/bind"
POLICY=["--validator","inventory-capacity-v1"]
GRAPH=ROOT/"examples/validator_inventory.json"
EDIT=["--path",'["defs","reserve","body",0,"value","value"]']
CALLBACK=ROOT/"examples/native_callback.json"
GRANT=["--allow-callback","builtin-c.i64"]

class NativeV11Tooling(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.d=Path(self.temp.name)
    def tearDown(self):self.temp.cleanup()
    def call(self,*args,ok=True,code=None):
        r=subprocess.run(list(map(str,args)),cwd=ROOT,text=True,capture_output=True,timeout=240)
        self.assertEqual(r.returncode,0 if ok else 1,(r.stdout,r.stderr))
        d=json.loads(r.stdout);self.assertIs(d["ok"],ok,d)
        if code is not None:self.assertEqual(d["code"],code,d)
        return d
    def write(self,name,obj):
        path=self.d/name;path.write_text(json.dumps(obj,ensure_ascii=False,separators=(",",":")))
        return path
    def test_protected_snapshot_business_gate_and_cross_process_restore(self):
        source_sha=hashlib.sha256(GRAPH.read_bytes()).hexdigest()
        result=self.call(BIN,"snapshot",GRAPH,*POLICY)
        before=result["snapshot"];receipt=result["validation"]
        self.assertEqual(receipt,before["validator"])
        self.assertEqual(receipt["id"],"inventory-capacity-v1")
        self.assertEqual(receipt["content_hash"],before["content_hash"])
        self.assertEqual(receipt["store_id"],before["store_id"])
        self.assertEqual(receipt["revision"],1)
        self.assertTrue(before["store_id"].startswith("p:"))
        base=self.write("base.json",before);bytes_before=base.read_bytes()
        args=["--args",'{"stock":10,"requested":5}']
        value=self.call(BIN,"run",base,*args,*POLICY,"--expect-store",before["store_id"])
        self.assertEqual(value["value"],{"accepted":True,"available":5,"held":5})
        self.assertEqual(value["validation"],receipt)
        for mode in ("check","translate","snapshot"):
            self.call(BIN,mode,base,ok=False,code="E_VALIDATOR")
            self.assertEqual(self.call(BIN,mode,base,*POLICY)["validation"],receipt)
        self.call(BIN,"run",base,*args,ok=False,code="E_VALIDATOR")
        self.call(BIN,"bind",base,*EDIT,"--value","4","--expect","1",ok=False,code="E_VALIDATOR")
        updated=self.call(BIN,"bind",base,*EDIT,"--value","4","--expect","1",*POLICY)
        new=updated["snapshot"];new_path=self.write("success.json",new)
        self.assertEqual(new["revision"],2)
        self.assertEqual(new["store_id"],before["store_id"])
        self.assertNotEqual(new["content_hash"],before["content_hash"])
        self.assertEqual(new["parent"],1)
        self.assertEqual(updated["validation"],new["validator"])
        self.assertEqual(self.call(BIN,"run",new_path,*args,*POLICY)["value"],
                         {"accepted":False,"available":10,"held":0})
        # Static correctness alone does not enforce independent business rule:
        # cap9 is schema/type-correct and actually accepts 9 in unprotected run.
        unsafe=copy.deepcopy(before["graph"])
        unsafe["defs"]["reserve"]["body"][0]["value"]["value"]=9
        bad=self.write("unprotected-cap9.json",unsafe)
        self.assertTrue(self.call(BIN,"check",bad)["ok"])
        self.assertEqual(self.call(BIN,"run",bad,"--args",'{"stock":10,"requested":9}')["value"],
                         {"accepted":True,"available":1,"held":9})
        self.call(BIN,"snapshot",bad,*POLICY,ok=False,code="E_VALIDATOR_REJECT")
        rejected=self.call(BIN,"bind",base,*EDIT,"--value","9","--expect","1",*POLICY,ok=False,code="E_VALIDATOR_REJECT")
        self.assertNotIn("snapshot",rejected)
        self.assertEqual(base.read_bytes(),bytes_before)
        self.assertEqual(hashlib.sha256(GRAPH.read_bytes()).hexdigest(),source_sha)
        self.assertEqual(self.call(BIN,"run",base,*args,*POLICY)["value"],value["value"])
        self.call(BIN,"bind",new_path,*EDIT,"--value","5","--expect","1",*POLICY,ok=False,code="E_VERSION")
        tamper=copy.deepcopy(new);tamper["validator"]["content_hash"]="0"*64
        self.call(BIN,"run",self.write("tamper.json",tamper),*args,*POLICY,ok=False,code="E_VERSION")
        # Strong negative: drop policy receipt and recalculate the actual
        # canonical transport hash. Same protected identity must still fail.
        def rehash(envelope):
            envelope.pop("transport_hash",None)
            canonical=json.dumps(envelope,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
            envelope["transport_hash"]=hashlib.sha256(canonical).hexdigest()
            return envelope
        stripped=copy.deepcopy(new);stripped.pop("validator")
        self.call(BIN,"run",self.write("same-id-stripped.json",rehash(stripped)),*args,ok=False,code="E_VALIDATOR")
        changed_id=copy.deepcopy(stripped);changed_id["store_id"]="a"*32
        different=self.write("different-unprotected-id.json",rehash(changed_id))
        # Host pins identity externally: changing the entire ID is not same
        # store and cannot be silently accepted as such.
        self.call(BIN,"run",different,*args,"--expect-store",new["store_id"],ok=False,code="E_VERSION")
        self.call(BIN,"snapshot",GRAPH,"--expect-store",new["store_id"],ok=False,code="E_INPUT")
        self.call(BIN,"snapshot",GRAPH,"--validator-timeout-ms","100",ok=False,code="E_INPUT")
        self.call(BIN,"snapshot",GRAPH,"--validator","not-an-authorized-validator",ok=False,code="E_VALIDATOR")
        # Old unprotected snapshot remains a valid legacy envelope.
        old=self.call(BIN,"snapshot",GRAPH)["snapshot"]
        self.assertNotIn("validator",old)
        self.assertEqual(len(old),9)
        adopted=self.call(BIN,"snapshot",self.write("legacy.json",old),*POLICY)["snapshot"]
        self.assertNotEqual(adopted["store_id"],old["store_id"])
        self.assertTrue(adopted["store_id"].startswith("p:"))
        self.assertEqual(adopted["content_hash"],old["content_hash"])
    def test_real_callback_cli_requires_separate_host_grant(self):
        args=["--args",'{"input":7,"timeout":10}']
        self.call(BIN,"check",CALLBACK)
        denied=self.call(BIN,"run",CALLBACK,"--scheduler",*args,ok=False,code="E_FFI_DENIED")
        self.assertIn("last_failure",denied["callback"])
        self.call(BIN,"run",CALLBACK,"--scheduler",*args,"--allow-host","builtin-c",ok=False,code="E_FFI_DENIED")
        row=self.call(BIN,"run",CALLBACK,*args,*GRANT)
        self.assertEqual(row["value"],{"status":"event","value":21})
        self.assertEqual(row["outcome"]["time"],4)
        self.assertEqual(row["callback"]["delivered"],1)
        self.assertTrue(row["callback_provider"]["granted"])
        self.assertEqual(row["callback_provider"]["object_sha256"],hashlib.sha256((ROOT/"build/event_provider.o").read_bytes()).hexdigest())
        # Same graph same authorized real callback through another nested root:
        # child delivery does not satisfy the outer waiting context.
        crossed=self.call(BIN,"run",CALLBACK,"--entry","cross",*args,*GRANT)
        self.assertEqual(crossed["value"],{"inner":{"status":"event","value":21},"outer":{"status":"timeout","value":None}})
        timed=self.call(BIN,"run",CALLBACK,"--args",'{"input":7,"timeout":1}',*GRANT)
        self.assertEqual(timed["value"],{"status":"timeout","value":None})
        fake=self.call(BIN,"run",CALLBACK,*args,*GRANT,"--post",'[{"event":"@callback/builtin-c.i64","value":99}]',ok=False)
        self.assertTrue(fake["code"].startswith("E_"))
if __name__=="__main__":unittest.main()
