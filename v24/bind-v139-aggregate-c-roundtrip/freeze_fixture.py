"""Own source fixture and independent integer reference, no candidate execution."""
import json,hashlib
from pathlib import Path
def write(p,x):Path(p).open('xb').write(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode())
u8={'kind':'int','bits':8,'signed':False}; ba={'list':u8}
ref=lambda x:{'op':'ref','id':x}
get=lambda n,*xs:{'op':'prim','name':n,'args':list(xs)}
bind=lambda name,x:{'op':'bind','target':name,'value':x}
record=lambda **x:{'op':'record','fields':x}
defid='Update'; pkg='AggregateExample'
fn=dict(params={'bytes':ba,'index':'i64','amount':u8},returns={'record':{'changed':u8,'bytes':ba}},body=[
 bind('prior',get('get',ref('bytes'),ref('index'))),
 bind('changed',{'op':'int_binary','operator':'add','overflow':'checked','args':[ref('prior'),ref('amount')]}),
 bind('updated',get('put',ref('bytes'),ref('index'),ref('changed'))),
 {'op':'end','value':record(changed=ref('changed'),bytes=ref('updated'))}])
wire=dict(schema='bind-standard-bundle-v0.1',entry={'package':pkg,'version':'1','def':defid},packages=[dict(id=pkg,version='1',exports=[defid],defs={defid:fn})],types={},role_scope=[])
write('wire.json',wire)
cases=[]
def expected(a,i,d,sign):
 if not 0<=i<len(a):return {'trap':'E_BOUNDS'}
 z=a[i]+sign*d
 if not 0<=z<=255:return {'trap':'E_OVERFLOW'}
 return {'value':{'changed':z,'bytes':a[:i]+[z]+a[i+1:]}}
for a in [[],[0],[255],[1,127,254],[0,255,128,42]]:
 for i in sorted(set([-1,0,len(a)//2,len(a)-1,len(a)])):
  for d in [0,1,127,255]:
   cases.append(dict(id=f'case{len(cases):03d}',input={'bytes':a,'index':i,'amount':d},original=expected(a,i,d,1),edited=expected(a,i,d,-1)))
# capacity endpoints, and signed index extremes. Full expected values, not digest-only.
for a,i,d in [([k%256 for k in range(16385)],16384,1),([k%256 for k in range(16385)],16384,255),([255]*16385,16385,255),([1],-(1<<63),255),([255],(1<<63)-1,255)]:
 cases.append(dict(id=f'case{len(cases):03d}',input={'bytes':a,'index':i,'amount':d},original=expected(a,i,d,1),edited=expected(a,i,d,-1)))
assert len({json.dumps(c['input'],sort_keys=True) for c in cases})==len(cases)
write('FROZEN-EXPECTED.json',cases)
print(len(cases),sum(x['original']!=x['edited']for x in cases))
