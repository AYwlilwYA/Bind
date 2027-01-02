#!/usr/bin/env python3
"""Pure public fresh-draft normalization reproducibility. No Bind/runtime execution."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--checkout',required=True,type=Path)
a=p.parse_args();here=Path(__file__).resolve().parent
H=lambda b:hashlib.sha256(b).hexdigest()
module=here/'normalize-return-variant.py'
assert H(module.read_bytes())=='07bfb1cf44e158b26c70791a7380c1e9d733c6bdcc5ef23735c21739dfc57161'
spec=importlib.util.spec_from_file_location('return_variant_authoring',module)
n=importlib.util.module_from_spec(spec);spec.loader.exec_module(n)
compact=(here/'examples/main.compact.bind').read_bytes()
original=(a.checkout.resolve(strict=True)/'v24/bind-map-patch-plan-library-research/examples/main.bind').read_bytes()
expanded,rows=n.normalize(compact)
assert expanded==original and len(rows)==4 and len(compact)==2011 and len(expanded)==5371
assert n.normalize(original)==(original,[])
x=b'def main(a: i64) -> Type({"sum":{"Ok":"i64","Error":"text"}}):\r\n    return variant( # preserved opening comment\r\n        ("Ok"), a) # tail comment\r\n'
y,spans=n.normalize(x)
for r in reversed(spans):
 q=r['output_byte_offset'];y=y[:q]+y[q+r['inserted_bytes']:]
assert y==x
head=b'def main(a: i64) -> Type({"sum":{"Ok":"i64","Error":"text"}}):\n'
controls=[
 (head+b'    return variant("unknown",a)\n','E_TYPE'),
 (head+b'    return variant(a,a)\n','E_TYPE'),
 (head+b'    x=variant("Ok",a)\n    return x\n','E_SCOPE'),
 (head+b'    return variant("Ok",variant("Error",a))\n','E_SCOPE'),
 (b'def main(a: i64) -> i64:\n    return variant("Ok",a)\n','E_SCOPE')]
for s,code in controls:
 try:n.normalize(s)
 except n.Refusal as e:assert e.code==code
 else:raise AssertionError('unexpected normalized construct')
print(json.dumps({'ok':True,'scope':'pure authoring byte transformation only; no original checker or runtime invoked','compact_author_bytes':len(compact),'expanded_original_bytes':len(expanded),'exact_public_original_sha256':H(expanded),'exact_insertions':len(rows),'old_three_argument_passthrough':True,'comments_preserved':True,'rejected_controls':len(controls)},indent=2))
