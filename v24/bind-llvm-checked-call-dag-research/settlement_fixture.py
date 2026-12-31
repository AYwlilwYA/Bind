"""Prospective authored inventory settlement graph and independent Python reference.
Execute only in a fresh authorized scratch directory, before any Bind checker/runtime.
"""
import json,pathlib,sys,itertools
D=pathlib.Path(sys.argv[1]);assert D.is_dir()
i32={'kind':'int','bits':32,'signed':True};u64={'kind':'int','bits':64,'signed':False}
def C(x,t=i32):
 w=t['bits'];return {'op':'const_int','type':t,'bits_hex':format(x&((1<<w)-1),f'0{w//4}x')}
def R(x):return {'op':'ref','id':x}
def A(op,x,y):
 return {'op':'int_binary','operator':op,'overflow':'checked','args':[x,y]}
def cmp(op,x,y):return {'op':'int_compare','operator':op,'args':[x,y]}
def B(k,v):return {'op':'bind','target':k,'value':v}
def E(v):return {'op':'end','value':v}
def call(name,**p):return {'op':'call','target':name,'args':[{'port':k,'value':v}for k,v in p.items()]}
def once(cond,body):return {'op':'activate','mode':'once','cond':cond,'body':body}
def F(params,body,out=i32):return {'params':params,'returns':out,'body':body}
defs={
 'extended_price':F({'quantity':i32,'unit':i32},[E(A('mul',R('quantity'),R('unit')))]),
 'net_amount':F({'subtotal':i32,'rebate':i32},[E(A('sub',R('subtotal'),R('rebate')))]),
 'nonnegative':F({'amount':i32},[B('result',R('amount')),once(cmp('lt',R('result'),C(0)),[B('result',C(0))]),E(R('result'))]),
 'item_charge':F({'quantity':i32,'unit':i32,'rebate':i32},[
  B('gross',call('extended_price',unit=R('unit'),quantity=R('quantity'))),
  B('net',call('net_amount',subtotal=R('gross'),rebate=R('rebate'))),
  E(call('nonnegative',amount=R('net')))]),
 'settlement':F({'count':u64,'first':i32,'unit':i32,'rebate':i32},[
  B('i',C(0,u64)),B('quantity',R('first')),B('total',C(0)),
  {'op':'activate','mode':'keep','cond':cmp('lt',R('i'),R('count')),'body':[
   B('charge',call('item_charge',unit=R('unit'),quantity=R('quantity'),rebate=R('rebate'))),
   B('total',A('add',R('total'),R('charge'))),
   B('i',A('add',R('i'),C(1,u64))),
   once(cmp('lt',R('i'),R('count')),[B('quantity',A('add',R('quantity'),C(1)))])]},
  E(R('total'))])}
graph={'schema':1,'entry':'settlement','defs':defs}
# Independent specification uses arithmetic, no graph evaluator, no compiler.
LO,HI=-(1<<31),(1<<31)-1
def fit(x,stage):
 if not LO<=x<=HI: raise OverflowError(stage)
 return x
def reference(n,first,unit,rebate):
 total=0;q=first
 try:
  for j in range(n):
   gross=fit(q*unit,'product')
   net=fit(gross-rebate,'rebate')
   total=fit(total+max(net,0),'total')
   if j+1<n:q=fit(q+1,'quantity')
  return {'ok':True,'value':{'type':i32,'bits_hex':format(total&0xffffffff,'08x')}}
 except OverflowError as e:return {'ok':False,'code':'E_OVERFLOW','stage':str(e)}
small=list(itertools.product((0,1,2,3,5),(-3,0,7),(-2,0,3),(-2,0,2)))
edges=[(1,HI,2,0),(1,LO,-1,0),(1,HI,1,-1),(1,LO,1,1),(2,HI,1,0),(2,HI,0,0),(2,0,HI,0),(3,0,HI,0),(2,1,HI,0),(2,LO,0,0),(2,1,800000000,0),(1,HI,1,HI),(0,HI,HI,LO),(1,LO,0,LO)]
large=[(100000,-50000,1,0),(100000,-50000,-1,0),(100000,-50000,1,300),(10000,-10000,2,-5)]
cases=[]
for n,first,unit,rebate in sorted(set(small+edges+large)):
 args={'count':{'type':u64,'bits_hex':format(n,'016x')},**{k:{'type':i32,'bits_hex':format(v&0xffffffff,'08x')}for k,v in [('first',first),('unit',unit),('rebate',rebate)]}}
 cases.append({'args':args,'mathematical_input':[n,first,unit,rebate],'expected':reference(n,first,unit,rebate)})
def save(name,obj):
 with (D/name).open('xb')as f:f.write(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode())
save('source.json',graph);save('independent-cases.json',cases)
