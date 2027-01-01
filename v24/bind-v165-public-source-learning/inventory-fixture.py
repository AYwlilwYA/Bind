#!/usr/bin/env python3
"""Generate only synthetic typed inventory inputs; no compiler or approval execution."""
import copy, hashlib, sys
from pathlib import Path

R='Record(sku=text, stock=i64, revision=i64, status=text)'
C='Record(index=i64, sku=text, change=i64)'
source="""def record_with_stock(row: @R@, qty: i64) -> @R@:
    next_row = put(row, "stock", qty)
    return put(next_row, "revision", get(row, "revision") + 1)

def main(rows: list[@R@], catalog: map[@R@], changes: list[@C@]) -> Record(original_rows=list[@R@], original_catalog=map[@R@], rows=list[@R@], catalog=map[@R@]):
    next_rows = rows
    next_catalog = catalog
    pos = 0
    while pos < len(changes):
        change = get(changes, pos)
        idx = get(change, "index")
        key = get(change, "sku")
        before = get(next_rows, idx)
        updated = record_with_stock(before, get(before, "stock") + get(change, "change"))
        next_rows = put(next_rows, idx, updated)
        next_catalog = put(next_catalog, key, updated)
        pos = pos + 1
    return {"original_rows": rows, "original_catalog": catalog, "rows": next_rows, "catalog": next_catalog}
""".replace('@R@',R).replace('@C@',C)
record_type={'record':{'sku':'text','stock':'i64','revision':'i64','status':'text'}}
def mt(d):return {'type':{'map':record_type},'entries':d}
def fixture(n,indices):
 rows=[{'sku':'SKU-%04d'%i,'stock':1000+i,'revision':i%7,'status':'active' if i%2 else 'held'} for i in range(n)]
 table={x['sku']:copy.deepcopy(x)for x in rows}
 changes=[{'index':i,'sku':rows[i]['sku'],'change':-((j%7)+1)}for j,i in enumerate(indices)]
 new=copy.deepcopy(rows);catalog=copy.deepcopy(table)
 for c in changes:
  i=c['index'];assert new[i]['sku']==c['sku']
  new[i]['stock']+=c['change'];new[i]['revision']+=1;catalog[c['sku']]=copy.deepcopy(new[i])
 args={'rows':rows,'catalog':table,'changes':changes}
 expected={'original_rows':rows,'original_catalog':mt(table),'rows':new,'catalog':mt(catalog)}
 return args,expected
cases=[('small',*fixture(6,[1,4,1])),('warehouse',*fixture(256,list(range(0,256,4)))),('empty-update',*fixture(4,[]))]

# These hashes identify only the public-shareable synthetic text inputs from the
# independently checked V165 test. No Store, binaries, authority or receipts.
EXPECTED_SHA256 = {
    "main.bind": "47e017f2c97d421d72deca8f114b1c87b5416d7cdbedce2a400749acd0a867a9",
    "rules.bind": "91abc12aeeb28436ab13479e424bb4d999f403c9acf2b2b5779d72862d0d9b7f",
    "small.args.bind": "7f2438fb6719807170d3f52bf45603ecd7693dd954142c978589bd53ca086f24",
    "warehouse.args.bind": "1228a48e8d0e19036a9d720d640a7ca2e5b36290558ab0ff5667344f05d0a854",
    "empty-update.args.bind": "24050f8e75e148e5950fb55bc3f45507685dbdb5177c4510658045a8288b2f36",
}
def make_inputs():
    files = {"main.bind": source}
    files["rules.bind"] = "".join(
        "case("+repr(n)+", "+", ".join(k+"="+repr(v) for k,v in args.items())
        +", expected="+repr(expected)+")\n"
        for n,args,expected in cases
    )
    for name,args,_ in cases:
        files[name+".args.bind"] = (
            "args("+", ".join(k+"="+repr(v) for k,v in args.items())+")\n"
        )
    result = {name:value.encode("utf-8") for name,value in files.items()}
    assert {n:hashlib.sha256(v).hexdigest() for n,v in result.items()} == EXPECTED_SHA256
    return result

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -B inventory-fixture.py NEW_DIRECTORY")
    out = Path(sys.argv[1]).absolute()
    files = make_inputs()
    # New dedicated exercise directory only. Do not overwrite an old exercise.
    out.mkdir(mode=0o700)
    for name,data in files.items():
        with (out/name).open("xb") as f:
            f.write(data)
    (out/"empty-libraries").mkdir(mode=0o700)
    print("Synthetic inputs created; no program accepted or executed.")
