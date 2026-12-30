from pathlib import Path
import json
p=Path(__file__).parent
# Independently authored reflected CRC-32 polynomial model. Pure integer
# calculations only in preparation, no imported zlib/binascii runtime here.
def crc32(seed,data):
 c=seed^0xffffffff
 for b in data:
  c^=b
  for _ in range(8):c=(c>>1)^(0xedb88320 if c&1 else 0)
 return c^0xffffffff
r=bytes((i*73+19)&255 for i in range(1024))
patterns=[
 ('both-empty',b'',0,0,0,0),
 ('one-first',b'\x00',0,1,1,0),
 ('one-second',b'\xff',0,0,0,1),
 ('same-pointer',b'\x00\xff\x01',0,3,0,3),
 ('text-split',b'hello bind',0,5,5,5),
 ('text-reversed',b'hello bind',6,4,0,6),
 ('binary-all',bytes(range(256)),0,128,128,128),
 ('overlap',bytes(range(256)),32,160,96,120),
 ('subspan',bytes(range(256)),170,86,12,8),
 ('empty-at-end',bytes(range(256)),256,0,0,256),
 ('different-byte',b'\x00\xff',0,1,1,1),
 ('max-test-buffer-all',r,0,1024,0,1024),
 ('max-test-overlap',r,0,700,259,765),
 ('max-test-disjoint',r,0,512,512,512),
 ('max-test-empty-right',r,0,1024,1024,0)]
seeds=[0,1,0x80000000,0xffffffff]
rows=[]
for name,buf,lo,ll,ro,rl in patterns:
 for seed in seeds:
  left=buf[lo:lo+ll];right=buf[ro:ro+rl]
  assert len(left)==ll and len(right)==rl
  args={'seed':seed,'left_bytes':list(left),'right_bytes':list(right)}
  rows.append({'case':name+'-'+str(seed),'args':args,'base_hex':buf.hex()or'-','lo':lo,'ll':ll,'ro':ro,'rl':rl,'original_expected':crc32(crc32(seed,left),right),'edited_expected':crc32(crc32(seed,left),left)})
(p/'cases.json').write_text(json.dumps(rows,sort_keys=True,separators=(',',':')))
(p/'oracle-input.txt').write_text(''.join(f"{r['args']['seed']} {r['base_hex']} {r['lo']} {r['ll']} {r['ro']} {r['rl']}\n"for r in rows))
print(len(rows),sum(r['original_expected']!=r['edited_expected']for r in rows),'changed')
