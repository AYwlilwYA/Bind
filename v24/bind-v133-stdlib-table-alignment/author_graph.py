"""Deterministic typed ordinary graph authoring; no interpreter or policy implementation."""
from pathlib import Path
import json,hashlib,shutil,sys
P=Path(__file__).resolve().parent;K=Path(sys.argv[1]).resolve()
def raw(path,h):
 b=path.read_bytes();assert hashlib.sha256(b).hexdigest()==h;return json.loads(b)
KI=K/'bind-v112-stdlib-table-key-integrity/library/Bind.Table.KeyIntegrity@1.json'
Q=raw(KI,'45f028580274b39a0a68e81d7f7427c7996e4af80b28a4e656d0369c209eafcc')['modules']['integrity']['defs']['check']
CC=K/'bind-v111-stdlib-csv-contract/library/Bind.CSV.Contract@1.json'
C=raw(CC,'20462f571e23aad9d693fe95ab28b3e60aaf286ca488fdd7c334a5748fdd5a36')
V=next(m['defs']['validate'] for m in C['modules'].values() if 'validate' in m['defs'])
L=lambda t:{'list':t}
R=lambda **kw:{'record':kw}
S=lambda **kw:{'sum':kw}
row=Q['params']['primary']; checkres=Q['returns']; elem=R(kind='text',key=L('text'),left_row='i64',right_row='i64'); diag=R(before=checkres,after=checkres); result=S(Error=diag,Ok=L(elem))
def c(v):return {'op':'const','value':v}
def r(n):return {'op':'ref','id':n}
def p(name,*args):return {'op':'prim','name':name,'args':list(args)}
def g(x,i):return p('get',x,c(i) if isinstance(i,(int,str)) else i)
def rec(**kw):return {'op':'record','fields':kw}
def call(target,**kw):return {'op':'call','target':target,'args':[{'port':k,'value':v}for k,v in kw.items()]}
def ext(pkg,func):return {'package':pkg,'version':'1','def':func}
def b(t,v):return {'op':'bind','target':t,'value':v}
def end(v):return {'op':'end','value':v}
def variant(t,case,val):return {'op':'variant','type':t,'case':case,'value':val}
def act(cond,body,otherwise=None,mode='once'):return {'op':'activate','mode':mode,'cond':cond,'body':body,'else':otherwise or []}
def match(v,**cases):return {'op':'match','value':v,'cases':{k:{'bind':n,'body':body}for k,(n,body)in cases.items()}}
def f(params,returns,body):return dict(params=params,returns=returns,body=body)
def package(id,module,defs,export):return dict(id=id,version='1',exports=[export],modules={module:{'defs':defs}})
def emit(path,x):path.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
def canonical(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def inc(i):return b(i,p('add',r(i),c(1)))
def indexloop(rows,body):return [b('i',c(0)),act(p('lt',r('i'),p('len',r(rows))),[b('item',g(r(rows),r('i'))),*body,inc('i')],mode='keep')]
def key(n):return g(r(n),'key')
def rid(n):return g(r(n),'row')
def find(rows,keyval):return call('find_row',rows=r(rows),key=keyval)
defs={}
defs['valid']=f({'checked':checkres},'bool',[match(r('checked'),Error=('e',[end(c(False))]),Ok=('v',[end(g(r('v'),'valid'))]))])
defs['find_row']=f({'rows':row,'key':L('text')},'i64',[*indexloop('rows',[act(p('eq',key('item'),r('key')),[end(rid('item'))])]),end(c(0))])
def entry(kind,left,right):return rec(kind=c(kind),key=key('item'),left_row=left,right_row=right)
defs['align']=f({'before':row,'after':row,'width':'i64'},result,[
 b('before_check',call(ext('Bind.Table.KeyIntegrity','check'),primary=r('before'),references=c([]),width=r('width'))),
 b('after_check',call(ext('Bind.Table.KeyIntegrity','check'),primary=r('after'),references=c([]),width=r('width'))),
 act(p('not',p('and',call('valid',checked=r('before_check')),call('valid',checked=r('after_check')))),[end(variant(result,'Error',rec(before=r('before_check'),after=r('after_check'))))]),
 b('out',c([])),
 *indexloop('before',[b('right_id',find('after',key('item'))),act(p('eq',r('right_id'),c(0)),[b('out',p('append',r('out'),entry('LeftOnly',rid('item'),r('right_id'))))],[b('out',p('append',r('out'),entry('Matched',rid('item'),r('right_id'))))])]),
 *indexloop('after',[act(p('eq',find('before',key('item')),c(0)),[b('out',p('append',r('out'),entry('RightOnly',c(0),rid('item'))))])]),
 end(variant(result,'Ok',r('out')))])
lib=package('Bind.Table.Alignment','alignment',defs,'align'); LP=P/'library/Bind.Table.Alignment@1.json';emit(LP,lib)
# Stock example: CSV Contract does all parsing/column validation. Consume exact typed cells and retain row IDs.
report=V['returns']['sum']['Ok']; error=V['returns']['sum']['Error'];cell=report['record']['cells']['list']['record']['cell']
err=S(Contract=R(side='text',detail=error),InvalidCells=R(side='text',issue_count='i64'),CellInvariant=R(side='text',row='i64',column='i64'),Alignment=diag)
snapshot=R(keys=row,quantities=L('i64')); parsed=S(Error=err,Ok=snapshot)
stockrow=R(**elem['record'],before_quantity='i64',after_quantity='i64',delta='i64',quantity_changed='bool');stockres=S(Error=err,Ok=L(stockrow))
fields=[dict(name=n,kind=t,allow_empty=False,minimum=lo,maximum=hi,allowed=[]) for n,t,lo,hi in [('warehouse','text',0,0),('sku','text',0,0),('quantity','i64',0,1000000000)]]
def errret(t,case,val):return end(variant(t,'Error',variant(err,case,val)))
def sideerr(case,**kw):return errret(parsed,case,rec(side=r('side'),**kw))
def getcell(i):return g(g(g(r('report'),'cells'),p('add',r('at'),c(i))),'cell')
def cell_extract(i,case,target):
 return match(getcell(i),**{k:(f'v{i}_{k}',[b(target,r(f'v{i}_{k}'))] if k==case else [sideerr('CellInvariant',row=p('add',r('i'),c(1)),column=c(i))])for k in cell['sum']})
parsebody=[
 match(call(ext('Bind.CSV.Contract','validate'),bytes=r('bytes'),fields=c(fields)),Error=('failure',[sideerr('Contract',detail=r('failure'))]),Ok=('checked',[b('report',r('checked'))])),
 act(p('not',g(r('report'),'valid')),[sideerr('InvalidCells',issue_count=g(r('report'),'issue_count'))]),
 b('keys',c([])),b('quantities',c([])),b('i',c(0)),
 act(p('lt',r('i'),g(r('report'),'row_count')),[
  b('at',p('mul',r('i'),c(3))),* [cell_extract(i,case,target) for i,case,target in [(0,'Text','warehouse'),(1,'Text','sku'),(2,'I64','quantity')]],
  b('keys',p('append',r('keys'),rec(row=p('add',r('i'),c(1)),key=p('append',p('append',c([]),r('warehouse')),r('sku'))))),
  b('quantities',p('append',r('quantities'),r('quantity'))),inc('i')],mode='keep'),
 end(variant(parsed,'Ok',rec(keys=r('keys'),quantities=r('quantities'))))]
appdefs={'parse_snapshot':f({'bytes':L('i64'),'side':'text'},parsed,parsebody)}
def select_quantity(listname,rowname):return act(p('gt',r(rowname),c(0)),[b(listname,g(g(r('before_data' if rowname=='left_id' else 'after_data'),'quantities'),p('sub',r(rowname),c(1))))])
appdefs['reconcile']=f({'before_bytes':L('i64'),'after_bytes':L('i64')},stockres,[
 match(call('parse_snapshot',bytes=r('before_bytes'),side=c('before')),Error=('e1',[end(variant(stockres,'Error',r('e1')))]),Ok=('d1',[b('before_data',r('d1'))])),
 match(call('parse_snapshot',bytes=r('after_bytes'),side=c('after')),Error=('e2',[end(variant(stockres,'Error',r('e2')))]),Ok=('d2',[b('after_data',r('d2'))])),
 match(call(ext('Bind.Table.Alignment','align'),before=g(r('before_data'),'keys'),after=g(r('after_data'),'keys'),width=c(2)),Error=('ae',[errret(stockres,'Alignment',r('ae'))]),Ok=('aligned',[b('rows',r('aligned'))])),
 b('out',c([])),
 *indexloop('rows',[b('left_id',g(r('item'),'left_row')),b('right_id',g(r('item'),'right_row')),b('before_q',c(0)),b('after_q',c(0)),select_quantity('before_q','left_id'),select_quantity('after_q','right_id'),
 b('out',p('append',r('out'),rec(**{k:g(r('item'),k) for k in elem['record']},before_quantity=r('before_q'),after_quantity=r('after_q'),delta=p('sub',r('after_q'),r('before_q')),quantity_changed=p('and',p('and',p('gt',r('left_id'),c(0)),p('gt',r('right_id'),c(0))),p('not',p('eq',r('before_q'),r('after_q'))))))) ]),
 end(variant(stockres,'Ok',r('out')))])
app=package('Example.StockSnapshotReconciliation','reconcile',appdefs,'reconcile');emit(P/'examples/Example.StockSnapshotReconciliation@1.json',app)
deps=[(KI,'45f028580274b39a0a68e81d7f7427c7996e4af80b28a4e656d0369c209eafcc'),(CC,'20462f571e23aad9d693fe95ab28b3e60aaf286ca488fdd7c334a5748fdd5a36'),(K/'bind-v109-stdlib-csv-header/library/Bind.CSV.Header@1.json','7f95ca4de9195e26890c41745d4a3fc5512b1074c59f46c75d1e947097db8626'),(K/'v15-standard-library/stdlib/Bind.Std@9.json','5e5892f2fb0796284a59fe86fa95af7b5a9bd55972ba03e3310e7425e7e39d32')]
def lock(d):return {'schema':'bind-library-lock-v1','packages':sorted([dict(id=x['id'],version=x['version'],sha256=canonical(x)) for x in d],key=lambda x:(x['id'],x['version']))}
data=[raw(p,h)for p,h in deps]
# exact dependencies staged in private test libdir (do not publish copies).
directory=P/'proof/libs';directory.mkdir(exist_ok=True)
for path,h in deps+[(LP,hashlib.sha256(LP.read_bytes()).hexdigest())]:
 dest=directory/path.name
 if dest.exists():assert dest.read_bytes()==path.read_bytes()
 else:shutil.copy2(path,dest)
emit(P/'library/Alignment.lock.json',lock(data[:1]))
emit(P/'examples/Stock.lock.json',lock(data+[lib]))
print('library canonical',canonical(lib),'app canonical',canonical(app))
