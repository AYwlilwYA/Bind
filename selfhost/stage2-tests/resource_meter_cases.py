"""Independent next-wave resource meter regression, not compiler semantics."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
BIN=ROOT/"build/bind"
METER=ROOT/"compiler/resource_meter.json"

def metric(x):
    if isinstance(x,str):return 1,8+len(x.encode("utf-8"))
    if isinstance(x,list):
        sizes=[metric(v) for v in x]
        return 1+sum(n for n,_ in sizes),8+sum(b for _,b in sizes)
    if isinstance(x,dict):
        sizes=[metric(v) for v in x.values()]
        return 1+len(x)+sum(n for n,_ in sizes),8+sum(8+len(k.encode("utf-8")) for k in x)+sum(b for _,b in sizes)
    return 1,8

class ResourceMeter(unittest.TestCase):
    def run_meter(self,source,entry="measure_type"):
        with tempfile.TemporaryDirectory(dir=ROOT/"stage2-evidence") as d:
            path=Path(d)/"args.json"
            path.write_text(json.dumps({"source":source},ensure_ascii=False),encoding="utf-8")
            p=subprocess.run([str(BIN),"run",str(METER),"--entry",entry,"--budget","100000000","--args-file",str(path)],text=True,capture_output=True,timeout=120)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            result=json.loads(p.stdout);self.assertTrue(result["ok"],result)
            return result["value"]
    def test_exact_utf8_metric(self):
        source={"record":{"foo":"i64","é":{"list":"text"}}}
        n,b=metric(source);self.assertEqual(self.run_meter(source),{"ok":True,"nodes":n,"bytes":b})
    def test_resource_preflight(self):
        for source in ({"record":{f"k{i}":"i64" for i in range(9000)}},"中"*400000):
            r=self.run_meter(source);self.assertFalse(r["ok"],r);self.assertEqual(r["code"],"E_RESOURCE",r)
    def test_normal_and_one_step_projection(self):
        source={"type":{"record":{"x":"T","ys":{"list":"T"}}},"substitutions":{"T":{"record":{"data":"text"}}}}
        projected={"record":{"x":{"record":{"data":"text"}},"ys":{"list":{"record":{"data":"text"}}}}}
        n,b=metric(projected)
        self.assertEqual(self.run_meter(source,"project_type"),{"ok":True,"nodes":n,"bytes":b})
        # A mapped T is measured as U once, not recursively mapped U->i64.
        n,b=metric("U")
        self.assertEqual(self.run_meter({"type":"T","substitutions":{"T":"U","U":"i64"}},"project_type"),{"ok":True,"nodes":n,"bytes":b})
    def test_project_before_exponential_expansion(self):
        source={"type":{"record":{f"field{i}":"T" for i in range(64)}},"substitutions":{"T":{"record":{f"key{i}":"i64" for i in range(512)}}}}
        # The test supplies one compact T plus repeated positions. It does
        # not materialize the projected structure.
        r=self.run_meter(source,"project_type")
        self.assertFalse(r["ok"],r);self.assertEqual(r["code"],"E_RESOURCE",r)

if __name__=="__main__":unittest.main()
