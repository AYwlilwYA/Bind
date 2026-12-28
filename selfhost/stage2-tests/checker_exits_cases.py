"""Next-wave independent multi-exit checker proof; frozen wave1 is untouched."""
import json
import subprocess
import tempfile
from pathlib import Path
import unittest
from checker_cases import C,R,P,E,Call,B,End,F,G,act,stable

ROOT=Path(__file__).resolve().parents[1]
BIN=ROOT/"build/bind"
DRAFT=ROOT/"compiler/wave2-drafts/checker_exits.json"

def cases():
    choose=F({"x":"i64"},"i64",act("once",P("lt",R("x"),C(0)),[End(C(0),reason="bad")]),End(R("x"),reason="ok"),exits=["bad","ok"])
    return {
        "multi_exit_call":(G(F({},"text",End(P("get",Call("choose",E("x",C(9))),C("reason")))),choose=choose),None),
        "single_nonvalue":(G(F({},"text",End(P("get",Call("f"),C("reason")))),f=F({},"unit",End(C(None),reason="done"),exits=["done"])),None),
        "value_default":(stable(),None),
        "legacy_scan_exact":(json.loads((ROOT.parent/"bind-vr-frozen-1241/examples/legacy_scan.json").read_text()),None),
        "wrong_wrapped_type":(G(F({},"i64",End(Call("f"))),f=F({},"i64",End(C(1),reason="ok"),exits=["ok"])),"E_TYPE"),
        "missing_default_reason":(G(F({},"unit",End(C(None)),exits=["ok"])),"E_END"),
        "duplicate_reason":(G(F({},"unit",End(C(None),reason="ok"),exits=["ok","ok"])),"E_SCHEMA"),
        "undeclared_reason":(G(F({},"unit",End(C(None),reason="bad"),exits=["ok"])),"E_END"),
        "wrong_payload_type":(G(F({},"i64",End(C("bad"),reason="ok"),exits=["ok"])),"E_TYPE"),
    }

class ExitDraft(unittest.TestCase):
    def test_exact_exit_behavior(self):
        with tempfile.TemporaryDirectory(dir=ROOT/"stage2-evidence") as d:
            source=Path(d)/"src.json";args=Path(d)/"args.json"
            for name,(g,expected) in cases().items():
                with self.subTest(name=name):
                    source.write_text(json.dumps(g,ensure_ascii=False),encoding="utf-8")
                    args.write_text(json.dumps({"source":g},ensure_ascii=False),encoding="utf-8")
                    proc=subprocess.run([str(BIN),"run",str(DRAFT),"--args-file",str(args),"--budget","100000000"],
                                        capture_output=True,text=True,timeout=90)
                    self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
                    value=json.loads(proc.stdout)["value"]
                    native=subprocess.run([str(BIN),"check",str(source)],capture_output=True,text=True,timeout=30)
                    ref=json.loads(native.stdout)
                    if expected is None:
                        self.assertEqual(value,{"ok":True});self.assertTrue(ref["ok"])
                    else:
                        self.assertFalse(value["ok"]);self.assertEqual(value["code"],expected,value)
                        self.assertFalse(ref["ok"]);self.assertEqual(value["code"],ref["code"]);self.assertEqual(value["path"],ref["path"])

if __name__=="__main__":unittest.main()
