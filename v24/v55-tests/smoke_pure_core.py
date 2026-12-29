#!/usr/bin/env python3
"""Independent source-built core smoke; no exact historic-kit pin substitution."""
import hashlib,json,pathlib,subprocess,sys,tempfile
c=pathlib.Path(sys.argv[1]).resolve();R=pathlib.Path(__file__).resolve().parents[1];f=R/'bind-unified-value-core-probe/examples/arithmetic.json'
def call(*a):
 p=subprocess.run([str(c),*map(str,a)],capture_output=True,text=True,check=True);x=json.loads(p.stdout);assert x['ok'],x;return x
x=call('check',f);y=call('run',f,'--args','{"x":41,"y":13}');assert y['value']==28
z=call('translate',f)
with tempfile.TemporaryDirectory(prefix='bind-source-v55-') as t:
 p=pathlib.Path(t)/'ir.json';p.write_text(json.dumps(z['ir'],sort_keys=True,separators=(',',':'),ensure_ascii=False));v=call('check-ir',p);q=call('run-ir',p,'--args','{"x":41,"y":13}');assert q['value']==28 and q['checked_ir_sha256']==y['checked_ir_sha256']
print(json.dumps({'ok':True,'core_sha256':hashlib.sha256(c.read_bytes()).hexdigest(),'checked_source_ir_consistent':True,'actual_value':28,'scope':'independent source build; no installed-kit pin claim'},sort_keys=True))
