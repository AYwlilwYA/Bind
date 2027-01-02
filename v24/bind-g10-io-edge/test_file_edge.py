#!/usr/bin/env python3
"""V186 actual file route: novel mixed LF/minimal-quote input + UTF-8 codepoint crossing 4096 chunk, and malformed input/permission controls.
Only synthetic fixture approval. No kit or external business paths touched.
"""
import csv,io,json,hashlib,os,subprocess,sys
from pathlib import Path
os.environ['PYTHONDONTWRITEBYTECODE']='1'
B=Path(sys.argv[1]).resolve(); D=Path(sys.argv[2]).absolute(); R=B.parent.parent
assert D.parent.resolve()==D.parent and not D.exists() and not D.is_relative_to(R)
D.mkdir(mode=0o700); ev=D/'evidence';ev.mkdir()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(x):return hashlib.sha256(canon(x)).hexdigest()
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(label,cmd,ok=True):
 p=subprocess.run([str(x) for x in cmd],capture_output=True,timeout=900)
 (ev/(label+'.stdout')).write_bytes(p.stdout);(ev/(label+'.stderr')).write_bytes(p.stderr)
 try:x=json.loads(p.stdout)
 except Exception:raise RuntimeError(label+' no JSON, rc='+str(p.returncode))
 assert (p.returncode==0)==ok and x.get('ok') is ok,(label,p.returncode,x.get('code'),x.get('error'))
 return x
def cli(label,*a,ok=True):return run(label,[B,*a],ok)
def read(p):return json.loads(p.read_bytes())
def write(p,x):p.write_bytes(canon(x)+b'\n')
# Developer-authored readable Bind draft, no graph JSON or manual lock.
seed=D/'draft';seed.mkdir();app=D/'warehouse'
stype={'sum':{'Error':'text','Ok':{'record':{'bytes':'i64','kept':'i64','read':'i64','total':'i64'}}}}
ty=repr(stype)
source="""use("Bind.Config.Input@1::read_text", "read_csv")
use("Example.InventoryCSV@1::decode_table", "decode_csv")
use("Example.InventoryCSV@1::encode_table", "encode_csv")
use("Bind.IO.OutputCursor@1::write_text", "write_csv")

def failed(reason:text) -> Type(@TYPE@):
    return variant(@TYPE@, "Error", reason)

def filter(minimum:i64) -> Type(@TYPE@):
    if minimum < 0 or minimum > 1000000:
        return failed("threshold")
    match read_csv(chunk_size=4096, limit=65536):
        case Exit("Error", read_error):
            return failed("input")
        case Exit("Ok", raw_text):
            match decode_csv(bytes=primitive("text_bytes", raw_text), limit=65536):
                case Exit("Error", decode_error):
                    return failed("csv")
                case Exit("Ok", rows):
                    if len(rows) > 1024:
                        return failed("count")
                    seen = typed_record({"map":"bool"}, {})
                    selected = literal([])
                    total = 0
                    idx = 0
                    while idx < len(rows):
                        rec = get(rows, idx)
                        sku = get(rec, "id")
                        qty = get(rec, "quantity")
                        if sku == "" or len(primitive("text_bytes", sku)) > 128:
                            return failed("id")
                        if qty < 0 or qty > 1000000:
                            return failed("quantity")
                        if has(seen, sku):
                            return failed("duplicate")
                        seen = put(seen, sku, True)
                        if get(rec, "active") and qty >= minimum:
                            selected = append(selected, rec)
                            total = total + qty
                        idx = idx + 1
                    match encode_csv(rows=selected, limit=65536):
                        case Exit("Error", encode_error):
                            return failed("csv")
                        case Exit("Ok", csv_text):
                            written = write_csv(text=csv_text)
                            return variant(@TYPE@, "Ok", {"bytes":written,"kept":len(selected),"read":len(rows),"total":total})
""".replace("@TYPE@",ty)
sp=seed/'filter.bind';sp.write_text(source)
# Independent expected model and CSV fixtures; source never consulted.
header=['active','id','note','quantity','status']
def encode(rows):
 s=io.StringIO(newline='');w=csv.DictWriter(s,header,quoting=csv.QUOTE_ALL,lineterminator='\r\n');w.writeheader();w.writerows(rows);return s.getvalue().encode()
def oracle(raw,minimum):
 rows=list(csv.DictReader(io.StringIO(raw.decode('utf8'),newline='')))
 picked=[r for r in rows if r['active']=='true' and int(r['quantity'])>=minimum]
 out=encode(picked);return {'case':'Ok','value':{'read':len(rows),'kept':len(picked),'total':sum(int(r['quantity']) for r in picked),'bytes':len(out)}},out
fixture_rows=[dict(active='true',id='A',note='仓库,"批次"',quantity='8',status='Ready'),dict(active='false',id='B',note='held',quantity='10',status='Hold'),dict(active='true',id='C',note='small',quantity='2',status='Shipped')]
finite=seed/'normal.csv';finite.write_bytes(encode(fixture_rows));dup=seed/'duplicate.csv';dup.write_bytes(encode(fixture_rows+[fixture_rows[0]]))
v,b=oracle(finite.read_bytes(),3);(seed/'normal.expected.csv').write_bytes(b)
v2,b2=oracle(finite.read_bytes(),100);
assert v['value']['read']==3 and v['value']['kept']==1 and v['value']['total']==8 and v2['value']['read']==3 and v2['value']['kept']==0 and v2['value']['total']==0
assert b'\r\n' in finite.read_bytes() and b'\\r\\n' not in finite.read_bytes()
(seed/'empty.expected.csv').write_bytes(b2)
rules=seed/'independent.bind';rules.write_text(
 f'case("normal", minimum=3, expected={v!r}, input_file="normal.csv", output_file="normal.expected.csv", budget=50000000)\n'
 f'case("empty", minimum=100, expected={v2!r}, input_file="normal.csv", output_file="empty.expected.csv", budget=50000000)\n'
 'case("duplicate", minimum=3, expected={"case":"Error","value":"duplicate"}, input_file="duplicate.csv", output_file=None, budget=50000000)\n'
 'case("invalid-threshold", minimum=-1, expected={"case":"Error","value":"threshold"}, input_file="normal.csv", output_file=None, budget=50000000)\n')
# Independent fixed schema contract already installed; reviewed separately,
# exact candidate application entry deliberately retains example coordinate.
template=R/'bind-v88-file-recipe/demo/property-template.json'
assert rules.read_bytes().count(b'\n')==4 and b'\\n' not in rules.read_bytes()
opts=['--text-source',sp,'--rules-text',rules,'--property-template',template,'--package','Example.InventoryFilterFile','--entry','filter']
review=cli('review','project','file','review-text',*opts)
assert review['approval_granted'] is False and review['workspace_created'] is False and review['runtime_grant_created'] is False
assert len(review['library_lock']['packages'])==5 and len(review['policy']['cases'])==4
cli('bad-review','project','file','start-text',*opts,'--directory',app,'--approved-review-sha256','0'*64,'--approved-spec-sha256',review['policy_sha256'],ok=False)
assert not app.exists()
start=cli('start','project','file','start-text',*opts,'--directory',app,'--approved-review-sha256',review['review_sha256'],'--approved-spec-sha256',review['policy_sha256'])
assert not start['host_granted'] and not start['property_contract_approved'] and start['original_gate_case_count']==4
pin=app/'pin.json'; pp=read(pin); original=hashfile(pin)
contract=app/'property-contract.draft.json';doc=read(contract)
assert doc['program']==pp==start['program'] and sha(doc)==start['property_contract_draft_sha256']
cases=cli('cases','project','file','cases','--directory',app)
assert len(cases['cases'])==4 and cases['grant_required_per_run']=='stdlib-stream'
def live(label,ip,op,*opts,ok=True,grant='stdlib-stream'):
 return cli(label,'project','file','run','--directory',app,'--grant',grant,'--input',ip,'--output',op,*opts,ok=ok)
fo=D/'finite-output.csv'
x=live('finite',finite,fo,'--case','normal')
assert x['result']==v and fo.read_bytes()==b
# Genuine novel independent CSV export in LF, with noncanonical (minimal) quoting,
# mixed Chinese text, doubled quotes, embedded multiline quoted value, and a
# UTF-8 codepoint deliberately straddling the cursor chunk boundary.
def encode_input(rows):
 s=io.StringIO(newline='');w=csv.DictWriter(s,header,quoting=csv.QUOTE_MINIMAL,lineterminator='\n');w.writeheader();w.writerows(rows);return s.getvalue().encode()
rows=[
 dict(active='true',id='EDGE1',note='x',quantity='8',status='Ready'),
 dict(active='true',id='EDGE2',note='批次“东”, "A"\n第二行',quantity='19',status='Shipped'),
 dict(active='false',id='EDGE3',note='locked',quantity='999',status='Hold'),
 dict(active='true',id='EDGE4',note='',quantity='4',status='Ready'),
]
# align a 3-byte UTF8 rune exactly at byte 4095: split at byte 4096
raw=encode_input(rows[:1]); off=raw.index(b'EDGE1,')+len(b'EDGE1,')
rows[0]['note']='x'*(4095-off)+'界'
raw=encode_input(rows)
assert raw.index('界'.encode())==4095
new=D/'edge-input.csv';new.write_bytes(raw);nh=hashfile(new);out=D/'normalized.csv';minimum=8
expect,obytes=oracle(raw,minimum)
assert expect['value']['kept']==2 and expect['value']['total']==27 and b'\r\n' in obytes
args=['--minimum',minimum,'--approved-contract-sha256',sha(doc)]
x=live('novel-edge',new,out,*args)
assert x['program']==pp and x['value']==expect and out.read_bytes()==obytes and x['status']=='PUBLISHED_AFTER_INDEPENDENT_PROPERTY_CHECK'
assert x['original_gate_cases']==4 and x['actual_native_regions']>0 and hashfile(new)==nh
# Strictly private synthetic malformed files; independent oracle must reject
# before publication, preserving both the accepted graph and all source bytes.
badcases={
 'invalid-utf8':raw.replace('界'.encode(),b'\xff\x80x',1),
 'malformed-quote':b'active,id,note,quantity,status\ntrue,BAD,"unterminated,8,Ready\n',
 'missing-column':b'active,id,note,quantity,status\ntrue,BAD,abc,8\n',
 'capacity':b'x'*65537,
}
for label,bad in badcases.items():
 ip=D/(label+'.input');ip.write_bytes(bad);old=hashfile(ip);op=D/(label+'.output')
 x=live(label,ip,op,*args,ok=False);assert not op.exists() and hashfile(ip)==old
# Wrong independently approved token and existing file refusal.
for label,op,extra in [
 ('wrong-contract',D/'wrong-contract.csv',['--minimum',minimum,'--approved-contract-sha256','0'*64]),
 ('existing-output',out,args)]:
 old=hashfile(op) if op.exists() else None
 x=live(label,new,op,*extra,ok=False)
 assert (hashfile(op) if op.exists() else None)==old
# No grant: original CLI denies parsing and writes nothing. Do not bypass.
op=D/'no-grant.csv'
p=subprocess.run([str(x) for x in [B,'project','file','run','--directory',app,'--input',new,'--output',op,*args]],capture_output=True,timeout=900)
(ev/'no-grant.stdout').write_bytes(p.stdout);(ev/'no-grant.stderr').write_bytes(p.stderr)
assert p.returncode and not op.exists()
refusal=json.loads(p.stdout)
assert refusal['ok'] is False and refusal['code']=='E_INPUT' and '--grant' in refusal['error']
assert hashfile(pin)==original and hashfile(new)==nh
print(json.dumps({'ok':True,'gate_cases':4,'novel_rows':len(rows),'input_bytes':len(raw),'split_offset':4095,'verified_value':expect,'output_sha256':hashfile(out),'exact_pin':pp,'negative_controls':7,'scope':'Exact existing V186 installed CSV stream path, distinct new real file with mixed LF/minimal quote/UTF8 chunk crossing; not generic file access'},ensure_ascii=False))
