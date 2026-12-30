"""Independent expectation, no translator or original C outputs. Safe declared domain: present buffers exactly sized, <=4096 bytes each, opaque pointer presence only, fixed valid three arg objects and writable disjoint Params32. Diagnostic stage is model-only."""
import copy,json,random,hashlib,pathlib,collections
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def h(x):return hashlib.sha256(can(x)).hexdigest()
def meta(data=b'',kind=3,present=True,size=None):
 return {'kind':kind,'present':present,'data_hex':data.hex(),'size':len(data) if size is None else size}
def initialized(k):
 return {'n':(99+k*3)%257,'values':[{'tag':(31+i+k)%256,'bits':(0xA1B2C3D4E5F60708+i+257*k)%2**64,
  'bytes':{'region':0 if (i+k)%3==0 else 2,'offset':0 if (i+k)%3==0 else (i+k)%128},'size':900+i+k} for i in range(32)]}
def independent(a):
 s=copy.deepcopy(a['initial'])
 def ret(v,phase):return {'status':int(v),'state':s,'diagnostic_model_only':phase}
 if not (a['args_present'] and a['n']==3 and a['result_present'] and a['result']['kind']==a['expected_kind'] and a['result']['data_present'] and a['result']['size']==0 and not a['result']['handle_present'] and a['handle']['kind']==5 and a['handle']['present']):return ret(False,'frame-before-sql')
 q=a['sql'];sql=bytes.fromhex(q['data_hex'])
 if q['kind']!=3 or not q['present'] or not 0<q['size']<=8192 or 0 in sql:return ret(False,'sql-before-params')
 try:sql.decode('utf-8','strict')
 except UnicodeDecodeError:return ret(False,'sql-utf8-before-params')
 q=a['params'];b=bytes.fromhex(q['data_hex'])
 if q['kind']!=3 or not q['present'] or q['size']<6 or q['size']>16384 or b[:4]!=b'BDB1':return ret(False,'params-header')
 count=int.from_bytes(b[4:6],'little')
 if count>32:return ret(False,'params-count')
 s['n']=count;pos=6
 for i in range(count):
  if pos==len(b):return ret(False,'params-missing-tag')
  x=s['values'][i];tag=b[pos];pos+=1;x['tag']=tag
  if tag==0:continue
  if tag==1:
   if len(b)-pos<8:return ret(False,'params-short-integer')
   x['bits']=int.from_bytes(b[pos:pos+8],'little');pos+=8;continue
  if tag not in (2,3) or len(b)-pos<4:return ret(False,'params-tag-or-length')
  length=int.from_bytes(b[pos:pos+4],'little');pos+=4
  if length>len(b)-pos:return ret(False,'params-short-payload')
  x['bytes']={'region':1,'offset':pos};x['size']=length;content=b[pos:pos+length];pos+=length
  if tag==2:
   try:content.decode('utf-8','strict')
   except UnicodeDecodeError:return ret(False,'params-utf8-after-descriptor-write')
 return ret(pos==len(b),'success'if pos==len(b)else'params-trailing-after-writes')
def frame(*entries,count=None):return b'BDB1'+(len(entries)if count is None else count).to_bytes(2,'little')+b''.join(entries)
def integer(x):return b'\1'+x.to_bytes(8,'little')
def payload(tag,b):return bytes([tag])+len(b).to_bytes(4,'little')+b
def cases():
 out=[];seen=set()
 bad=frame(b'\0',payload(2,b'\xed\xa0\x80'))
 good=frame(b'\0',integer(0xfedcba9876543210),payload(2,'中文'.encode()),payload(3,b'\0\xff'),payload(2,b''))
 def add(label,sql=b'SELECT 1',params=good,**overrides):
  a={'args_present':True,'n':3,'result_present':True,'expected_kind':3,'result':{'kind':3,'data_present':True,'size':0,'handle_present':False},
     'handle':{'kind':5,'present':True},'sql':meta(sql) if type(sql)is bytes else copy.deepcopy(sql),'params':meta(params) if type(params)is bytes else copy.deepcopy(params)}
  for k,v in overrides.items():
   if k in ('result','handle'):a[k].update(v)
   else:a[k]=v
  for k in ('sql','params'):
   v=a[k];n=len(bytes.fromhex(v['data_hex']));assert n<=4096 and 0<=v['size']<=4096 and (not v['present'] or n==v['size'])
  key=h(a)
  if key in seen:return
  seen.add(key);a['initial']=initialized(len(out)%11)
  z=independent(a);out.append({'id':f'{len(out):03d}-{label}','inputs':a,'expected':z})
 # Frame refusals combined with params that would partially change state if incorrectly called.
 for kw in [dict(args_present=False),dict(n=0),dict(n=2),dict(n=4),dict(result_present=False),dict(result={'kind':4}),dict(result={'data_present':False}),dict(result={'size':1}),dict(result={'handle_present':True}),dict(handle={'kind':3}),dict(handle={'present':False})]:
  add('frame-before-dangerous-params',params=bad,**kw)
 add('struct-result-kind',expected_kind=4,result={'kind':4})
 add('sql-null',params=bad,sql=meta(b'',present=False,size=7))
 add('sql-wrong-kind',params=bad,sql=meta(b'SELECT 1',kind=2))
 for b in (b'',b'\0',b'X\0Y',b'\x80',b'\xc0\x80',b'\xe2\x82',b'\xed\xa0\x80',b'\xf4\x90\x80\x80',b'\xf5\x80\x80\x80',b'a'*4096,b'a'*4095+b'\0',b'\x7f',b'\xc2\x80',b'\xe0\xa0\x80',b'\xf4\x8f\xbf\xbf',b'\xef\xbb\xbf'):
  add('sql-boundary',b,bad)
  add('sql-boundary-good-param',b,good)
 add('params-null',params=meta(b'',present=False,size=6))
 add('params-wrong-kind',params=meta(good,kind=2))
 for n in range(len(good)+1):add('params-every-prefix',params=good[:n])
 for b in (b'BAD1\0\0',frame(count=33),frame(),frame(b'\xff'),frame(b'\0',b'\xff'),frame(b'\1\1'),frame(b'\3\xff\xff\xff\xff'),frame(b'\0',payload(3,b'\0')),frame(b'\0',payload(3,b'x'*(4096-12))),frame(*([b'\0']*32)),frame(payload(2,b'')),frame(payload(3,b'')),good+b'\0'):
  add('params-shape',params=b)
 for b in (b'\x80',b'\xc0\x80',b'\xed\xa0\x80',b'\xf4\x90\x80\x80',b'\xe2\x82',b'\xf0\x9f\x92\xa9'):
  add('params-utf8',params=frame(integer(8),payload(2,b)))
 rng=random.Random(377135)
 while len(out)<165:
  es=[]
  for i in range(rng.randrange(1,13)):
   k=rng.randrange(4);es.append(b'\0'if k==0 else integer(rng.getrandbits(64))if k==1 else payload(k,bytes(rng.randrange(32,127)if k==2 else rng.randrange(256)for _ in range(rng.randrange(0,15)))))
  b=frame(*es); sql=('SELECT '+str(rng.randrange(2**16))).encode()
  add('random-valid',sql,b);add('random-prefix',sql,b[:rng.randrange(len(b))])
 assert len(out)>=165
 return out
if __name__=='__main__':
 x=cases();pathlib.Path('FROZEN-EXPECTED.json').open('xb').write(can(x))
 counts=collections.Counter(r['expected']['diagnostic_model_only'] for r in x)
 summary={'cases':len(x),'success':sum(r['expected']['status']for r in x),'failure':sum(not r['expected']['status']for r in x),'partial_state_failures':sum(not r['expected']['status']and r['inputs']['initial']!=r['expected']['state']for r in x),'distinct_initial_states':len({h(r['inputs']['initial'])for r in x}),'diagnostic_model_only':dict(counts),'domain_max_byte_length':4096,'no_C_or_Bind_execution_or_importer_inputs':True}
 pathlib.Path('MODEL-SUMMARY.json').open('xb').write(can(summary));print(summary)
