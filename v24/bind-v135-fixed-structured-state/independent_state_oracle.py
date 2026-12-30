"""Independent BDB1 field-state expectation, not a converter.
No SQLite/provider execution. Frozen before any target graph or C oracle.
"""
import copy,json,pathlib,hashlib,random
P=pathlib.Path
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def cell(i):
 return dict(tag=(31+i)%256,bits=(0xA1B2C3D4E5F60708+i)&((1<<64)-1),bytes={'region':0 if i%3==0 else 2,'offset':0 if i%3==0 else i},size=900+i)
def initial():return {'n':99,'values':[cell(i)for i in range(32)]}
def state_oracle(kind,present,data,size,init):
 s=copy.deepcopy(init)
 def ret(ok,reason):return {'status':int(ok),'state':s,'diagnostic_model_only':reason}
 if kind!=3 or not present or size<6 or size>16384 or data[:4]!=b'BDB1':return ret(False,'header')
 count=int.from_bytes(data[4:6],'little')
 if count>32:return ret(False,'count')
 s['n']=count;pos=6
 for i in range(count):
  if pos>=size:return ret(False,'missing-tag')
  x=s['values'][i];tag=data[pos];pos+=1;x['tag']=tag
  if tag==0:continue
  if tag==1:
   if size-pos<8:return ret(False,'short-integer')
   x['bits']=int.from_bytes(data[pos:pos+8],'little');pos+=8;continue
  if tag not in (2,3) or size-pos<4:return ret(False,'tag-or-length')
  length=int.from_bytes(data[pos:pos+4],'little');pos+=4
  if length>size-pos:return ret(False,'short-payload')
  x['bytes']={'region':1,'offset':pos};x['size']=length;content=data[pos:pos+length];pos+=length
  if tag==2:
   try:content.decode('utf8','strict')
   except UnicodeDecodeError:return ret(False,'utf8-after-pointer-and-size-write')
 return ret(pos==size,'success' if pos==size else 'trailing-after-all-writes')
def frame(*entries,count=None):
 return b'BDB1'+(len(entries)if count is None else count).to_bytes(2,'little')+b''.join(entries)
def integer(x):return b'\x01'+x.to_bytes(8,'little')
def payload(tag,b):return bytes([tag])+len(b).to_bytes(4,'little')+b
def cases():
 out=[];seen=set()
 def add(label,b,kind=3,present=True,size=None):
  size=len(b)if size is None else size
  assert not present or size==len(b)
  key=(kind,present,b,size)
  if key in seen:return
  seen.add(key);i=initial();r=state_oracle(kind,present,b,size,i);out.append(dict(id=f'{len(out):03d}-{label}',kind=kind,present=present,data_hex=b.hex(),size=size,initial=i,expected=r))
 add('zero',frame());add('wrong-kind',frame(),2);add('null-with-nonzero-size',b'',present=False,size=17);add('null-zero',b'',present=False)
 for n in range(6):add('short-header',b'BDB1\x01\x00'[:n])
 add('bad-magic',b'BAD1\0\0');add('over-count',frame(count=33))
 all_types=frame(b'\x00',integer(0),integer((1<<64)-1),payload(2,'你好🙂'.encode()),payload(3,b'\x80\x00'),payload(2,b''),payload(3,b''))
 for i in range(len(all_types)+1):add('every-prefix',all_types[:i])
 add('trailing',all_types+b'\x00')
 for b in (b'\x80',b'\xc0\x80',b'\xed\xa0\x80',b'\xf4\x90\x80\x80',b'\xe2\x82',b'\xf0\x9f\x92\xa9'):
  add('utf8-boundary',frame(b'\x00',payload(2,b)))
 add('unknown-tag',frame(b'\x04'));add('unknown-tag-after-write',frame(integer(8),b'\xff'))
 add('bad-declared-length',frame(b'\x03\xff\xff\xff\xff'))
 add('32-null',frame(*([b'\x00']*32)));add('32-various',frame(*([b'\x00',integer(1),payload(3,b'\x00'),payload(2,b'abc')]*8)))
 add('max-blob',frame(payload(3,b'x'*(16384-11))));add('oversize',frame(payload(3,b'x'*(16385-11))))
 add('max-small-utf8',frame(payload(2,b'a'*4096)))
 rng=random.Random(271828)
 for n in range(24):
  es=[]
  for j in range(rng.randrange(1,12)):
   k=rng.randrange(4)
   es.append(b'\0'if k==0 else integer(rng.getrandbits(64))if k==1 else payload(k,bytes(rng.randrange(32,127)if k==2 else rng.randrange(256)for _ in range(rng.randrange(0,16)))))
  b=frame(*es);add('mixed-valid',b)
  add('mixed-prefix',b[:rng.randrange(0,len(b))])
 return out
if __name__=='__main__':
 out=cases();pathlib.Path('FROZEN-INDEPENDENT-EXPECTED.json').open('xb').write(can(out))
 from collections import Counter
 print(len(out),Counter(x['expected']['diagnostic_model_only']for x in out))
