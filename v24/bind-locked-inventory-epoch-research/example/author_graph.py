"""Readable deterministic authoring of new Bind graphs only. Never computes expected cases."""
from pathlib import Path
import json,hashlib,sys
P=Path(__file__).resolve().parent
K=Path(sys.argv[1]).resolve()
deps={
'bind-v133-stdlib-table-alignment/library/Bind.Table.Alignment@1.json':'fc3ab488e49d06ef2324a42d383cd2cfbb5993c1bfb5be3c0f3cc144f8193b69',
'bind-v111-stdlib-csv-contract/library/Bind.CSV.Contract@1.json':'20462f571e23aad9d693fe95ab28b3e60aaf286ca488fdd7c334a5748fdd5a36',
'bind-v112-stdlib-table-key-integrity/library/Bind.Table.KeyIntegrity@1.json':'45f028580274b39a0a68e81d7f7427c7996e4af80b28a4e656d0369c209eafcc',
'bind-v109-stdlib-csv-header/library/Bind.CSV.Header@1.json':'7f95ca4de9195e26890c41745d4a3fc5512b1074c59f46c75d1e947097db8626',
'v15-standard-library/stdlib/Bind.Std@9.json':'5e5892f2fb0796284a59fe86fa95af7b5a9bd55972ba03e3310e7425e7e39d32'}
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
libs={}
for path,h in deps.items():
 raw=(K/path).read_bytes();assert sha(raw)==h
 x=json.loads(raw);libs[x['id']]=x
def signature(pkg,fn):return next(m['defs'][fn] for m in libs[pkg]['modules'].values() if fn in m['defs'])
CV=signature('Bind.CSV.Contract','validate');KV=signature('Bind.Table.KeyIntegrity','check');AV=signature('Bind.Table.Alignment','align')
L=lambda t:{'list':t}; R=lambda **kw:{'record':kw}; S=lambda **kw:{'sum':kw}
def c(v):return {'op':'const','value':v}
def r(n):return {'op':'ref','id':n}
def p(n,*a):return {'op':'prim','name':n,'args':list(a)}
def g(x,i):return p('get',x,c(i) if isinstance(i,(int,str)) else i)
def rec(**kw):return {'op':'record','fields':kw}
def call(target,**kw):return {'op':'call','target':target,'args':[{'port':k,'value':v}for k,v in kw.items()]}
def ext(pkg,fn):return {'package':pkg,'version':'1','def':fn}
def b(t,v):return {'op':'bind','target':t,'value':v}
def end(v):return {'op':'end','value':v}
def variant(t,k,v):return {'op':'variant','type':t,'case':k,'value':v}
def act(cond,body,other=None,mode='once'):return {'op':'activate','mode':mode,'cond':cond,'body':body,'else':other or []}
def match(v,**cases):return {'op':'match','value':v,'cases':{k:{'bind':name,'body':body}for k,(name,body)in cases.items()}}
def f(params,returns,body):return dict(params=params,returns=returns,body=body)
def inc(i='i'):return b(i,p('add',r(i),c(1)))
def loop(rows,body):return [b('i',c(0)),act(p('lt',r('i'),p('len',r(rows))),[b('item',g(r(rows),r('i'))),*body,inc()],mode='keep')]
keyrow=KV['params']['primary'];keycheck=KV['returns'];alignrows=AV['returns']['sum']['Ok']
cell=CV['returns']['sum']['Ok']['record']['cells']['list']['record']['cell']
error=R(stage='text',code='text')
parsed=S(Error=error,Ok=R(keys=keyrow,order_keys=keyrow,quantities=L('i64')))
orderrow=R(order='text',key=L('text'),row='i64',requested='i64',reserved='i64',shortage='i64')
stockrow=R(kind='text',key=L('text'),left_row='i64',right_row='i64',before='i64',after='i64',delta='i64',reserved='i64',remaining='i64',replenish='i64')
totals=R(**{x:'i64' for x in ('before','after','requested','reserved','shortage','replenish')})
result=S(Error=error,Ok=R(orders=L(orderrow),stocks=L(stockrow),totals=totals))
def er(t,stage,code):return end(variant(t,'Error',rec(stage=stage,code=c(code))))
def field(n,t,lo=0,hi=0):return dict(name=n,kind=t,allow_empty=False,minimum=lo,maximum=hi,allowed=[])
def fields(order):return ([field('order','text')]if order else [])+[field('warehouse','text'),field('sku','text'),field('quantity','i64',1 if order else 0,10**9)]
def getcell(i):return g(g(g(r('report'),'cells'),p('add',r('at'),c(i))),'cell')
def extract(i,tag,target):
 return match(getcell(i),**{k:(f'v{i}_{k}',[b(target,r(f'v{i}_{k}'))]if k==tag else [er(parsed,r('side'),'CELLS')]) for k in cell['sum']})
def long(n):return p('gt',p('len',p('text_bytes',r(n))),c(128))
def row(n,key):return rec(row=p('add',r(n),c(1)),key=key)
def parser(order):
 n=4 if order else 3; offset=1 if order else 0
 checks=[act(long(k),[er(parsed,r('side'),'KEY')])for k in (['order_id']if order else [])+['warehouse','sku']]
 return f({'bytes':L('i64'),'side':'text'},parsed,[
 match(call(ext('Bind.CSV.Contract','validate'),bytes=r('bytes'),fields=c(fields(order))),Error=('failure',[er(parsed,r('side'),'CONTRACT')]),Ok=('checked',[b('report',r('checked'))])),
 act(p('not',g(r('report'),'valid')),[er(parsed,r('side'),'CELLS')]),
 b('keys',c([])),b('order_keys',c([])),b('quantities',c([])),b('i',c(0)),
 act(p('lt',r('i'),g(r('report'),'row_count')),[b('at',p('mul',r('i'),c(n))),
 *[extract(i,tag,target)for i,tag,target in ([(0,'Text','order_id')]if order else [])+[(offset,'Text','warehouse'),(offset+1,'Text','sku'),(offset+2,'I64','quantity')]],
 *checks,b('keys',p('append',r('keys'),row('i',p('append',p('append',c([]),r('warehouse')),r('sku'))))),
 *([b('order_keys',p('append',r('order_keys'),row('i',p('append',c([]),r('order_id')))))]if order else []),
 b('quantities',p('append',r('quantities'),r('quantity'))),inc()],mode='keep'),
 end(variant(parsed,'Ok',rec(keys=r('keys'),order_keys=r('order_keys'),quantities=r('quantities'))))])
parse={'parse_stock':parser(False),'parse_orders':parser(True)}
keys={
 'valid_keys':f({'checked':keycheck},'bool',[match(r('checked'),Error=('e',[end(c(False))]),Ok=('v',[end(g(r('v'),'valid'))]))]),
 'find_stock':f({'rows':keyrow,'key':L('text')},'i64',[*loop('rows',[act(p('eq',g(r('item'),'key'),r('key')),[end(g(r('item'),'row'))])]),end(c(0))])}
align={'align_snapshots':f({'before':keyrow,'after':keyrow},AV['returns'],[end(call(ext('Bind.Table.Alignment','align'),before=r('before'),after=r('after'),width=c(2)))])}
allocate={
 'shipment_cap':f({'requested':'i64'},'i64',[b('cap',c(20)),act(p('lt',r('requested'),r('cap')),[end(r('requested'))]),end(r('cap'))]),
 'replenish_target':f({'remaining':'i64'},'i64',[b('target',c(5)),act(p('lt',r('remaining'),r('target')),[end(p('sub',r('target'),r('remaining')))]),end(c(0))]),
 'reserved_for_key':f({'orders':L(orderrow),'key':L('text')},'i64',[b('sum',c(0)),*loop('orders',[act(p('eq',g(r('item'),'key'),r('key')),[b('sum',p('add',r('sum'),g(r('item'),'reserved')))])]),end(r('sum'))]),
 'allocate_orders':f({'after':parsed['sum']['Ok'],'orders':parsed['sum']['Ok']},L(orderrow),[
 b('out',c([])),b('rows',g(r('orders'),'keys')),
 *loop('rows',[b('key',g(r('item'),'key')),b('row',g(r('item'),'row')),b('stock_row',call('find_stock',rows=g(r('after'),'keys'),key=r('key'))),
 b('quantity',g(g(r('after'),'quantities'),p('sub',r('stock_row'),c(1)))),
 b('remaining',p('sub',r('quantity'),call('reserved_for_key',orders=r('out'),key=r('key')))),
 b('requested',g(g(r('orders'),'quantities'),r('i'))),b('reserved',call('shipment_cap',requested=r('requested'))),
 act(p('lt',r('remaining'),r('reserved')),[b('reserved',r('remaining'))]),
 b('order_id',g(g(g(g(r('orders'),'order_keys'),r('i')),'key'),0)),
 b('out',p('append',r('out'),rec(order=r('order_id'),key=r('key'),row=r('row'),requested=r('requested'),reserved=r('reserved'),shortage=p('sub',r('requested'),r('reserved')))))]),end(r('out'))])}
def sideq(side,id):return act(p('gt',r(id),c(0)),[b(side+'_q',g(g(r(side),'quantities'),p('sub',r(id),c(1))))])
report={
 'stock_report':f({'rows':alignrows,'before':parsed['sum']['Ok'],'after':parsed['sum']['Ok'],'orders':L(orderrow)},L(stockrow),[
 b('out',c([])),*loop('rows',[b('left_id',g(r('item'),'left_row')),b('right_id',g(r('item'),'right_row')),b('before_q',c(0)),b('after_q',c(0)),sideq('before','left_id'),sideq('after','right_id'),
 b('reserved',call('reserved_for_key',orders=r('orders'),key=g(r('item'),'key'))),b('remaining',p('sub',r('after_q'),r('reserved'))),
 b('replenish',c(0)),act(p('gt',r('right_id'),c(0)),[b('replenish',call('replenish_target',remaining=r('remaining')))]),
 b('out',p('append',r('out'),rec(**{k:g(r('item'),k)for k in ('kind','key','left_row','right_row')},before=r('before_q'),after=r('after_q'),delta=p('sub',r('after_q'),r('before_q')),reserved=r('reserved'),remaining=r('remaining'),replenish=r('replenish'))))]),end(r('out'))]),
 'total_report':f({'stocks':L(stockrow),'orders':L(orderrow)},totals,[
 *[b(k,c(0))for k in totals['record']],
 *loop('stocks',[b(k,p('add',r(k),g(r('item'),k)))for k in ('before','after','replenish')]),
 *loop('orders',[b(k,p('add',r(k),g(r('item'),k)))for k in ('requested','reserved','shortage')]),
 end(rec(**{k:r(k)for k in totals['record']}))])}
def unpack(side,fn):
 return match(call(fn,bytes=r(side+'_bytes'),side=c(side)),Error=(side+'_error',[end(variant(result,'Error',r(side+'_error')))]),Ok=(side+'_value',[b(side,r(side+'_value'))]))
def valid(check):return call('valid_keys',checked=check)
main={'plan':f({k+'_bytes':L('i64') for k in ('before','after','orders')},result,[
 unpack('before','parse_stock'),unpack('after','parse_stock'),unpack('orders','parse_orders'),
 match(call('align_snapshots',before=g(r('before'),'keys'),after=g(r('after'),'keys')),Error=('alignment_error',[er(result,c('stock'),'STOCK_KEYS')]),Ok=('alignment_value',[b('aligned',r('alignment_value'))])),
 act(p('not',valid(call(ext('Bind.Table.KeyIntegrity','check'),primary=g(r('orders'),'order_keys'),references=c([]),width=c(1)))),[er(result,c('orders'),'ORDER_KEYS')]),
 act(p('not',valid(call(ext('Bind.Table.KeyIntegrity','check'),primary=g(r('after'),'keys'),references=g(r('orders'),'keys'),width=c(2)))),[er(result,c('orders'),'REFERENCES')]),
 b('allocated',call('allocate_orders',after=r('after'),orders=r('orders'))),
 b('stock_rows',call('stock_report',rows=r('aligned'),before=r('before'),after=r('after'),orders=r('allocated'))),
 end(variant(result,'Ok',rec(orders=r('allocated'),stocks=r('stock_rows'),totals=call('total_report',stocks=r('stock_rows'),orders=r('allocated')))))])}
app={'id':'Example.InventoryOrderPlanning','version':'1','exports':['plan'],'modules':{name:{'defs':defs}for name,defs in [('parse',parse),('keys',keys),('align',align),('allocate',allocate),('report',report),('main',main)]}}
lock={'schema':'bind-library-lock-v1','packages':sorted([dict(id=q['id'],version=q['version'],sha256=sha(canon(q)))for q in libs.values()],key=lambda q:(q['id'],q['version']))}
assert (K/'bind-v133-stdlib-table-alignment/examples/Stock.lock.json').read_bytes()==canon(lock)+b'\n'
for file,obj in [('Example.InventoryOrderPlanning@1.json',app),('InventoryOrderPlanning.lock.json',lock),('DEPENDENCIES.json',deps)]:
 with (P/file).open('xb')as dest:dest.write(canon(obj)+b'\n')
print('source',sha(canon(app)),'local definitions',sum(len(x['defs'])for x in app['modules'].values()),'lock',sha(canon(lock)))
