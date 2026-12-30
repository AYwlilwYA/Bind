"""Independent reference: Python CSV validation, SQLite relational allocation and alignment."""
import csv, io, sqlite3, re, json, pathlib, hashlib
P=pathlib.Path(__file__).parent
def err(stage,code):return {'case':'Error','value':{'stage':stage,'code':code}}
def ok(value):return {'case':'Ok','value':value}
def parse(raw,side):
    cols=['warehouse','sku','quantity'] if side!='orders' else ['order','warehouse','sku','quantity']
    try:
        if len(raw)>16384: return err(side,'CONTRACT')
        doc=list(csv.reader(io.StringIO(raw.decode('utf-8-sig'),newline=''),strict=True))
        if not doc or len(set(doc[0]))!=len(doc[0]) or not set(cols)<=set(doc[0]) or len(doc)-1>128 or any(len(x)!=len(doc[0]) for x in doc[1:]):return err(side,'CONTRACT')
    except (UnicodeError,csv.Error):return err(side,'CONTRACT')
    rows=[]
    for i,line in enumerate(doc[1:],1):
        d=dict(zip(doc[0],line)); q=d['quantity']
        if any(not d[k] for k in cols[:-1]) or not re.fullmatch(r'0|[1-9][0-9]*',q) or len(q)>10 or not ((1 if side=='orders' else 0)<=int(q)<=10**9):return err(side,'CELLS')
        rows.append((i,*[d[k] for k in cols[:-1]],int(q)))
    if any(len(x.encode())>128 for row in rows for x in row[1:-1]):return err(side,'KEY')
    return rows
def evaluate(args,target=5,cap=20):
    tables=[]
    for side in ('before','after','orders'):
        x=parse(bytes(args[side+'_bytes']),side)
        if type(x)is dict:return x
        tables.append(x)
    with sqlite3.connect(':memory:') as db:
        db.execute('create table b(row int,w text,s text,q int)')
        db.execute('create table a(row int,w text,s text,q int)')
        db.execute('create table o(row int,id text,w text,s text,q int)')
        for t,rows in zip(('b','a','o'),tables):db.executemany('insert into '+t+' values ('+','.join('?' for _ in range(5 if t=='o' else 4))+')',rows)
        if any(db.execute('select 1 from '+t+' group by w,s having count(*)>1').fetchone() for t in ('b','a')):return err('stock','STOCK_KEYS')
        if db.execute('select 1 from o group by id having count(*)>1').fetchone():return err('orders','ORDER_KEYS')
        if db.execute('select 1 from o left join a using(w,s) where a.row is null').fetchone():return err('orders','REFERENCES')
        order_rows=db.execute('''with demand as (select o.*,a.q stock,min(o.q,?) demand from o join a using(w,s)),
        prior as (select *,coalesce(sum(demand) over(partition by w,s order by row rows between unbounded preceding and 1 preceding),0) prior from demand)
        select row,id,w,s,q,min(demand,max(0,stock-prior)) from prior order by row''',(cap,)).fetchall()
        db.execute('create table reserved(w text,s text,q int)')
        db.executemany('insert into reserved values (?,?,?)',[(w,s,n) for _,_,w,s,_,n in order_rows])
        stock_rows=db.execute('''with aligned as (
        select 0 seq,b.row rank,case when a.row is null then 'LeftOnly' else 'Matched' end kind,b.w,b.s,b.row l,coalesce(a.row,0) r,b.q before,coalesce(a.q,0) after from b left join a using(w,s)
        union all select 1,a.row,'RightOnly',a.w,a.s,0,a.row,0,a.q from a left join b using(w,s) where b.row is null),
        alloc as (select w,s,sum(q) q from reserved group by w,s)
        select kind,aligned.w,aligned.s,l,r,before,after,coalesce(alloc.q,0),after-coalesce(alloc.q,0),
        case when r=0 then 0 else max(0,?-after+coalesce(alloc.q,0)) end from aligned left join alloc using(w,s) order by seq,rank''',(target,)).fetchall()
    orders=[dict(order=id,key=[w,s],row=i,requested=q,reserved=n,shortage=q-n) for i,id,w,s,q,n in order_rows]
    stocks=[dict(kind=k,key=[w,s],left_row=l,right_row=r,before=b,after=a,delta=a-b,reserved=n,remaining=rem,replenish=rep) for k,w,s,l,r,b,a,n,rem,rep in stock_rows]
    totals={k:sum(row[k] for row in (orders if k in ('requested','reserved','shortage') else stocks)) for k in ('before','after','requested','reserved','shortage','replenish')}
    return ok(dict(orders=orders,stocks=stocks,totals=totals))
def csvbytes(header,rows,bom=False):
    out=io.StringIO(newline=''); w=csv.writer(out,lineterminator='\r\n');w.writerow(header);w.writerows(rows)
    return list(out.getvalue().encode('utf-8-sig' if bom else 'utf-8'))
def args(b,a,o):
    return {'before_bytes':csvbytes(['warehouse','sku','quantity'],b),'after_bytes':csvbytes(['warehouse','sku','quantity'],a),'orders_bytes':csvbytes(['order','warehouse','sku','quantity'],o)}
def generate():
    base=args([('A','x',10),('A','old',4)],[('A','x',25),('B','新',3)],[('o1','A','x',30),('o2','A','x',10),('o3','B','新',2)])
    medium=args([('W'+str(i%4),'SKU'+str(i),100+i) for i in range(96)],[('W'+str(i%4),'SKU'+str(i),i%41) for i in range(16,144)], [('O'+str(j),'W'+str((16+j%80)%4),'SKU'+str(16+j%80),1+(j*7)%37) for j in range(128)])
    cases=[('small',base),('medium',medium),('empty',args([],[],[])),('removed',args([('A','x',1)],[],[])),('zero-stock',args([], [('A','x',0)],[('o','A','x',1)])),('duplicate-before',args([('A','x',1),('A','x',2)],[],[])),('duplicate-after',args([], [('A','x',1),('A','x',2)],[])),('duplicate-order',args([], [('A','x',2)],[('o','A','x',1),('o','A','x',2)])),('missing-order',args([], [('A','x',2)],[('o','A','missing',1)])),('bad-quantity',args([], [('A','x',-1)],[])),('bad-order-quantity',args([], [('A','x',2)],[('o','A','x',0)])),('long-key',args([('A','x'*129,1)],[],[])),('composite-collision',args([], [('a|b','c',1),('a','b|c',2)],[('o','a','b|c',1)])),('priority-reversed',args([], [('A','x',5)],[('later','A','x',4),('earlier','A','x',4)])),('max-qty',args([], [('A','x',10**9)],[('o','A','x',10**9)])),('target-boundary',args([], [('A','x',6)],[])),('cap-boundary',args([], [('A','x',100)],[('o','A','x',19)]))]
    bad=args([],[],[]);bad['after_bytes']=list(b'warehouse,sku,quantity\r\nA,x\r\n');cases.append(('bad-width',bad))
    rows=[]
    for n,a in cases:rows.append(dict(id=n,args=a,expected=evaluate(a)))
    future={v:[dict(id=n,args=a,expected=evaluate(a,*p)) for n,a in cases] for v,p in [('A',(8,20)),('B',(8,15))]}
    for n,obj in [('cases-v1.json',rows),('future-independent.json',future)]: (P/n).write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
    print([(r['id'],r['expected']['case'],r['expected']['value'].get('totals',r['expected']['value'])) for r in rows])
if __name__=='__main__':generate()
