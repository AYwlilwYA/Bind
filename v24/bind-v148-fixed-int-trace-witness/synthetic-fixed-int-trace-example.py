import pathlib,json,hashlib
D=pathlib.Path(__file__).parent;write=lambda n,o:(D/n).write_text(json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':')))
P='Example.FixedWitness';ROOT=P+'@1::run';T=lambda n:{'kind':'int','bits':n,'signed':True};cases=[]
# Independent formula and process expectations frozen before source generation.
for w in (32,64):
 for i,(a,b,on)in enumerate([(3,5,False),(3,5,True),(-8,7,True),(3,3,True)]):
  cases.append({'id':f'w{w}-{i}','entry':ROOT,'args':{'a':a,'b':b,'enabled':on,'width':w},'expected':2*(a+b)if on else a})
policy={'schema':'bind-approved-flat-workspace-v1','revision':1,'ordinary_rule_pins':None,'provenance':'explicit independent synthetic fixed integer process witness under local test scope; not production approval','cases':cases};write('policy.json',policy)
goal={'schema':'independent-synthetic-process-test-v1','cases':[{**x,'expected_pair_return':x['expected'],'closed_child_roles':['left','right']if x['args']['enabled']else[],'child_expected':[{'input':x['args'][k],'return':2*x['args'][k]}for k in ('a','b')]if x['args']['enabled']else[],'forbidden_target_ops':[]if x['args']['enabled']else[{'op':'int_binary','operator':'mul'}]}for x in cases],'scope':'explicit synthetic independent test contract, not GoalStore or production approval'};write('independent-goal.json',goal)
# Generate ordinary canonical source. Stable port allocation is fresh.
serial=1
def ports(fields):
 global serial
 r={}
 for name,t in fields:r[f'port:{serial}']={'name':name,'abi_name':name,'type':t};serial+=1
 return r
def ref(p):return {'op':'ref','id':p}
def con(v,w):return {'op':'const_int','type':T(w),'bits_hex':f'{v%(1<<w):0{w//4}x}'}
def cast(v,w):return {'op':'cast_int','value':v,'to':T(w),'mode':'checked'}
def mul(v,w):return {'op':'int_binary','operator':'mul','overflow':'checked','args':[v,con(2,w)]}
def call(name,ps,vs):return {'op':'call','target':P+'@1::'+name,'args':[{'port_id':p,'value':v}for p,v in zip(ps,vs)]}
def f(ps,t,body):return {'ports':ps,'port_display_order':list(ps),'returns':t,'body':body}
def end(x):return {'op':'end','value':x}
def bind(k,v):return {'op':'bind','target':k,'value':v}
def boolnot(x):return {'op':'prim','name':'not','args':[x]}
defs={};pairports={}
for w in (32,64):
 s=ports([('x',T(w))]);defs[f'prepare{w}']=f(s,T(w),[end(mul(ref(next(iter(s))),w))])
 p=ports([('a',T(w)),('b',T(w)),('enabled','bool')]);a,b,on=p
 defs[f'pair{w}']=f(p,T(w),[{'op':'activate','mode':'once','cond':boolnot(ref(on)),'body':[end(ref(a))]},bind('left',call(f'prepare{w}',s,[ref(a)])),bind('right',call(f'prepare{w}',s,[ref(b)])),end({'op':'int_binary','operator':'add','overflow':'checked','args':[ref('left'),ref('right')]})]);pairports[w]=p
r=ports([('a','i64'),('b','i64'),('enabled','bool'),('width','i64')]);a,b,on,w=r
def pair(w):return cast(call(f'pair{w}',pairports[w],[cast(ref(a),w),cast(ref(b),w),ref(on)]),64)
defs['run']=f(r,'i64',[{'op':'activate','mode':'once','cond':{'op':'prim','name':'eq','args':[ref(w),{'op':'const','value':32}]},'body':[end(pair(32))]},end(pair(64))])
src={'schema':'bind-standard-bundle-v0.1','entry':{'package':P,'version':'1','def':'run'},'packages':[{'id':P,'version':'1','exports':['run'],'modules':{'main':{'defs':defs}}}],'types':{},'role_scope':[],'port_encoding':'direct-static-v1','invoke_encoding':'named-callable-compat-v1','next_port_serial':serial,'retired_fields':{},'retired_ports':{}}
write('source.json',src)
