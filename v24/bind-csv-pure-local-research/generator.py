#!/usr/bin/env python3
"""Additive pure CSV dependencies. No toolchain/old package mutations or approval."""
import copy,hashlib,json,pathlib,sys
P=pathlib.Path
C=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
H=lambda b:hashlib.sha256(b).hexdigest()
def digest(x):return H(C(x))
def produce(std,stream,batch):
 assert digest(std)=='0e2c2add94c217565bd6d29af1b2d7380b558c4f107f7fb78ae292b960a161d9'
 assert digest(stream)=='4abac997f092441280ae0606636393ae13aff6f4589453923bc1cd5446deb981'
 assert digest(batch)=='4a3e6d8ca32ecb5a2932a019252dbcb5e4b4482e2e7cd15a1c9c2466c0551e0e'
 funcs={}
 funcs['bytes.from_text']=copy.deepcopy(std['modules']['bytes']['defs']['bytes.from_text'])
 funcs['bytes.decode_utf8']=copy.deepcopy(std['modules']['typed_daily']['defs']['bytes.decode_utf8'])
 assert [digest(funcs[k])for k in ('bytes.from_text','bytes.decode_utf8')]==['180df13a42b7d52497ed5565cc7ab3d20b2f10ced74e3c30a33ee3c44ea0948e','7cd2d4412bad596170894ca1e7b8f161b2d9ef5db94eeeb6a0b71a9ac74dc3f1']
 pure={'id':'Bind.Bytes.Pure','version':'1','exports':['bytes.from_text','bytes.decode_utf8'],'modules':{'bytes':{'defs':funcs}}}
 # Only rewrite known semantic call target coordinate. Constant payloads are
 # opaque. Independent full recursive structural diff is verified by counts
 # and inverse: the old package must be reproduced byte-for-canonical-byte.
 def rewrite(doc,oldroot,newroot,defs,expected,oldver='1',newver='2'):
  b=copy.deepcopy(doc);assert b['version']==oldver;b['version']=newver;counts={n:0 for n in defs}
  def walk(x):
   if type(x)is dict:
    if x.get('op') in ('const','const_int'):return
    if x.get('op')=='call' and type(x.get('target'))is dict:
     t=x['target']
     if (t['package'],t['version'])==oldroot:
      assert t['def'] in counts;counts[t['def']]+=1;t.update(package=newroot[0],version=newroot[1])
    for v in x.values():walk(v)
   elif type(x)is list:
    for v in x:walk(v)
  walk(b);assert counts==expected;return b
 stream2=rewrite(stream,('Bind.Std','9'),('Bind.Bytes.Pure','1'),list(funcs),{'bytes.from_text':2,'bytes.decode_utf8':3})
 batch2=rewrite(batch,('Bind.CSV.Stream.Portable','1'),('Bind.CSV.Stream.Portable','2'),['start','feed','finish'],{'start':1,'feed':1,'finish':1})
 assert rewrite(stream2,('Bind.Bytes.Pure','1'),('Bind.Std','9'),list(funcs),{'bytes.from_text':2,'bytes.decode_utf8':3},'2','1')==stream
 assert rewrite(batch2,('Bind.CSV.Stream.Portable','2'),('Bind.CSV.Stream.Portable','1'),['start','feed','finish'],{'start':1,'feed':1,'finish':1},'2','1')==batch
 return [pure,stream2,batch2]
if __name__=='__main__':
 assert len(sys.argv)==5
 std,stream,batch=[json.loads(P(x).read_bytes())for x in sys.argv[1:4]]
 out=P(sys.argv[4]);assert not out.exists();out.mkdir(mode=0o700)
 for j in produce(std,stream,batch):
  b=C(j);q=out/(j['id']+'@'+j['version']+'.json')
  with q.open('xb')as f:f.write(b)
  print(q.name,len(b),H(b))
