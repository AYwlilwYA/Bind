"""Independent pure mathematical oracle; no compiler, emitted C or Bind results."""
import json,collections
from pathlib import Path
def one(a,c,d,sign):
    for i in range(max(0,min(c,len(a)))):
        v=a[i]+sign*d
        if not 0<=v<=255:return {'trap':'E_OVERFLOW','index':i}
        a[i]=v
    if c>len(a):return {'trap':'E_BOUNDS','index':len(a)}
    return {'value':{'bytes':a,'processed':max(c,0)}}
def expected(x,sign):
    a=one(x['bytes'][:],x['count1'],x['amount1'],sign)
    if 'trap'in a:return {**a,'stage':1}
    b=one(a['value']['bytes'][:],x['count2'],x['amount2'],sign)
    return {**b,'stage':2} if 'trap'in b else b
cases=[]
def add(a,c1,d1,c2,d2):
    x=dict(bytes=a,count1=c1,amount1=d1,count2=c2,amount2=d2)
    if any(y['input']==x for y in cases):return
    cases.append(dict(id=f'case{len(cases):03d}',input=x,original=expected(x,1),edited=expected(x,-1)))
for a in [[],[0],[255],[0,1,254,255],[127,128,2,253],[10]*16,[128]*64]:
    n=len(a)
    for c1,c2 in [(-1,1),(0,0),(1,0),(1,1),(1,n+1),(n+1,1),(n,n),(n//2,n),(n, n//2)]:
        for d1,d2 in [(1,1),(0,0)]:add(a,c1,d1,c2,d2)
for a,c1,d1,c2,d2 in [
 ([128,0],1,127,3,1),([128,255],3,0,1,255),([1,255],2,1,3,0),([254,0],1,1,2,1),
 ([255,1],1,0,2,1),([0,255],0,255,2,1),([128,128],1,127,1,1),
 ([127,128],1,1,2,127),([0],-(1<<63),255,1,0),([0],1,0,-(1<<63),255),
 ([],(1<<63)-1,1,0,0),([0],0,0,(1<<63)-1,0),
 ([i%256 for i in range(16385)],0,255,0,255),([i%256 for i in range(16385)],1,1,2,0),
 ([i%256 for i in range(16385)],2,0,1,1)]:add(a,c1,d1,c2,d2)
# Explicit no-output trap diagnostic stage/index not part of normative public result.
assert 120<=len(cases)<=160
norm=lambda x:{k:v for k,v in x.items()if k not in ('stage','index')}
summary=dict(cases=len(cases),changed=sum(norm(x['original'])!=norm(x['edited'])for x in cases))
for k in ('original','edited'):
    summary[k]=dict(collections.Counter(str((x[k]['stage'],x[k]['trap'])) if 'trap'in x[k] else 'value' for x in cases))
for name,obj in [('FROZEN-EXPECTED.json',cases),('FROZEN-MODEL-SUMMARY.json',summary)]:
    Path(name).open('xb').write(json.dumps(obj,sort_keys=True,separators=(',',':')).encode())
print(summary)
