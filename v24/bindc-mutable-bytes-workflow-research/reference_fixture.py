import json,hashlib,pathlib,struct
P=pathlib.Path(__file__).resolve().parent
raw=(P/'expected.json').read_bytes();assert hashlib.sha256(raw).hexdigest()=='db601881349391b26e53ec98bcacd20e13ccd9e834417085b73de3644f6461ac'
cases=json.loads(raw);assert len(cases)==18
inputs=bytearray();outputs=bytearray()
for row in cases:
    i=bytes(row['args']['raw_bytes']);v=row['expected'];o=bytes(v['cleaned']);assert v['original_size']==len(i)<=4096 and v['cleaned_size']==len(o)<=len(i)
    inputs+=struct.pack('<I',len(i))+i
    outputs+=struct.pack('<II',len(i),len(o))+o
for n,data in [('reference-input.bin',inputs),('reference-expected.bin',outputs)]:
    with (P/n).open('xb')as f:f.write(data)
