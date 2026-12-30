"""Own prefix update and independent integer model, before actual compiler/runtime."""
from pathlib import Path
import json,collections
def write(p,x):Path(p).open('xb').write(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode())
U8={'kind':'int','bits':8,'signed':False}; L={'list':U8}
def ref(x):return {'op':'ref','id':x}
def const(x):return {'op':'const','value':x}
def prim(n,*xs):return {'op':'prim','name':n,'args':list(xs)}
def bind(n,x):return {'op':'bind','target':n,'value':x}
def rec(**xs):return {'op':'record','fields':xs}
def arithmetic(n,*xs):return {'op':'int_binary','operator':n,'overflow':'checked','args':list(xs)}
D='UpdatePrefix';P='AggregateLoopExample'
fn={'params':{'bytes':L,'count':'i64','amount':U8},'returns':{'record':{'processed':'i64','bytes':L}},'body':[
 bind('state',ref('bytes')),bind('i',const(0)),
 {'op':'activate','mode':'keep','cond':prim('lt',ref('i'),ref('count')),'body':[
  bind('prior',prim('get',ref('state'),ref('i'))),
  bind('changed',arithmetic('add',ref('prior'),ref('amount'))),
  bind('state',prim('put',ref('state'),ref('i'),ref('changed'))),
  bind('i',prim('add',ref('i'),const(1)))]},
 {'op':'end','value':rec(processed=ref('i'),bytes=ref('state'))}]}
wire={'schema':'bind-standard-bundle-v0.1','entry':{'package':P,'version':'1','def':D},'packages':[{'id':P,'version':'1','exports':[D],'defs':{D:fn}}],'types':{},'role_scope':[]}
write('wire.json',wire)
def expected(inp,sign):
 a=inp['bytes'][:]; count=inp['count'];amount=inp['amount'];i=0
 # Bounded by actual valid length: trap at n on next attempted access.
 while i<count:
  if i>=len(a):return {'trap':'E_BOUNDS','first_failure_index':i}
  v=a[i]+sign*amount
  if not 0<=v<=255:return {'trap':'E_OVERFLOW','first_failure_index':i}
  a[i]=v;i+=1
 return {'value':{'processed':i,'bytes':a}}
cases=[]
def add(a,c,d):
 x={'bytes':a,'count':c,'amount':d}
 if any(y['input']==x for y in cases):return
 cases.append(dict(id=f'case{len(cases):03d}',input=x,original=expected(x,1),edited=expected(x,-1)))
for a in [[],[0],[255],[0,1,254,255],[127,128,2,253],[10]*16,[128]*64]:
 for c in sorted({-1,0,1,len(a)//2,len(a),len(a)+1}):
  for d in [0,1,127,255]:add(a,c,d)
# Extra trap precedence cases and external max-size prefix only.
for a,c,d in [([1,255],3,1),([254,0],3,1),([128,128],3,1),([255,1],(1<<63)-1,1),([0],-(1<<63),255),([], (1<<63)-1,255),([i%256 for i in range(16385)],0,255),([i%256 for i in range(16385)],1,1),([i%256 for i in range(16385)],2,1)]:
 add(a,c,d)
write('FROZEN-EXPECTED.json',cases)
print(len(cases),{name:dict(collections.Counter(x[name].get('trap','value')for x in cases)) for name in ('original','edited')},sum({k:v for k,v in x['original'].items()if k!='first_failure_index'}!={k:v for k,v in x['edited'].items()if k!='first_failure_index'}for x in cases))
