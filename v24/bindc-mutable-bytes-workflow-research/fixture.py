import pathlib,json,re
P=pathlib.Path(__file__).resolve().parent
# Independent specification: strip horizontal space/tab and replace each
# maximal interior horizontal-space run with one ASCII space. Other bytes unchanged.
rows=[b'',b' ',b'\t',b' \t ',b'a',b'  a',b'a  ',b'a\tb',b'a \t b',b' \tA b\tC\t ',b'\0\t\xff',b'\r\n\tZ',b'\xe4\xb8\xad \t \xe6\x96\x87',bytes(range(256)),b'A'*4096,b' \t'*2048,b'a\t'*2048,b' '+b'x'*4094+b' ']
assert len(rows)==len(set(rows))==18
cases=[]
for raw in rows:
    cleaned=re.sub(br'[ \t]+',b' ',raw.strip(b' \t'))
    cases.append({'args':{'raw_bytes':list(raw)},'expected':{'original_size':len(raw),'cleaned_size':len(cleaned),'cleaned':list(cleaned)}})
neg=[{'args':{'raw_bytes':[-1]},'code':'E_FFI_BOUNDS'},{'args':{'raw_bytes':[256]},'code':'E_FFI_BOUNDS'},{'args':{'raw_bytes':[0]*4097},'code':'E_FFI_BOUNDS'}]
for name,v in [('expected.json',cases),('negative.json',neg)]:
    with (P/name).open('x')as f:json.dump(v,f,sort_keys=True,separators=(',',':'))
