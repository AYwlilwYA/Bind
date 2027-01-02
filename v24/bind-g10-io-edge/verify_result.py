"""Check the local raw positive and refusal receipts without loading the tool."""
import csv, hashlib, io, json, sys
from pathlib import Path
d=Path(sys.argv[1]); ev=d/'evidence'
def read(n):return json.loads((ev/(n+'.stdout')).read_bytes())
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
a=d/'warehouse'; ip=d/'edge-input.csv';op=d/'normalized.csv'
p=json.loads((a/'pin.json').read_bytes())
assert p==read('start')['program']==read('novel-edge')['program']
f=read('novel-edge')
assert f['status']=='PUBLISHED_AFTER_INDEPENDENT_PROPERTY_CHECK' and f['original_gate_cases']==4 and f['actual_native_regions']>0
assert h(ip)==f['input_sha256'] and h(op)==f['published_output_sha256']
raw=ip.read_bytes(); rows=list(csv.DictReader(io.StringIO(raw.decode('utf8'),newline=''),strict=True))
assert raw.index('界'.encode())==4095 and len(raw)==4212 and len(rows)==4
selected=[r for r in rows if r['active']=='true' and int(r['quantity'])>=8]
s=io.StringIO(newline='');w=csv.DictWriter(s,['active','id','note','quantity','status'],quoting=csv.QUOTE_ALL,lineterminator='\r\n');w.writeheader();w.writerows(selected); bb=s.getvalue().encode()
assert bb==op.read_bytes() and len(bb)==4195
assert f['value']=={'case':'Ok','value':{'bytes':len(bb),'kept':len(selected),'read':len(rows),'total':sum(int(r['quantity']) for r in selected)}}
expected={'bad-review':'E_POLICY','invalid-utf8':'E_CONTRACT_INPUT','malformed-quote':'E_CONTRACT_INPUT','missing-column':'E_CONTRACT_INPUT','capacity':'E_RESOURCE','wrong-contract':'E_POLICY','existing-output':'E_OUTPUT','no-grant':'E_INPUT'}
for n,code in expected.items():
 r=read(n);assert r['ok'] is False and r['code']==code
for name in ('invalid-utf8.output','malformed-quote.output','missing-column.output','capacity.output','wrong-contract.csv','no-grant.csv','no-grant-recheck.csv'):
 assert not (d/name).exists()
print(json.dumps({'ok':True,'status':f['status'],'gate_cases':f['original_gate_cases'],'native_regions':f['actual_native_regions'],'input_bytes':len(raw),'split_offset':4095,'output_sha256':h(op),'input_sha256':h(ip),'value':f['value'],'refusal_codes':expected},ensure_ascii=False))
