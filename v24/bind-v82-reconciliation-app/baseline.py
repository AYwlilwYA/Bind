"""Independent ordinary Python reference; no Bind graph or receipt dependence."""
import csv,io,re,datetime,decimal,collections,math
from decimal import Decimal,ROUND_HALF_EVEN
I=re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,31}\Z")
N=re.compile(r"(?:0|[1-9][0-9]*)(?:\.[0-9]+)?\Z")
OH=['po','sku','due','weight_kg','unit_price'];RH=['receipt','date','po','sku','weight_kg','unit_price','note']
OUT=['kind','po','sku','status','ordered_grams','received_grams','receipt_count','actual_cents','expected_cents','variance_cents','receipt']
class Reject(Exception):
 def __init__(self,stage,code,batch=0,row=0):self.value={'stage':stage,'code':code,'batch':batch,'row':row}
def fail(stage,code,batch=0,row=0):raise Reject(stage,code,batch,row)
def table(raw,header,stage,batch):
 try:
  if len(raw)>32768 or any(type(q)is not int or not 0<=q<=255 for q in raw):raise ValueError()
  t=bytes(raw).decode('utf8')
  if '\0'in t:raise ValueError()
  rows=list(csv.reader(io.StringIO(t,newline=''),strict=True))
 except (ValueError,UnicodeError,csv.Error):fail(stage,'CSV',batch)
 if not rows or rows[0]!=header:fail(stage,'HEADER',batch)
 return rows[1:]
def ident(s):return I.fullmatch(s)is not None
def day(s):
 if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',s):raise ValueError()
 d=datetime.date.fromisoformat(s)
 if not 1970<=d.year<=9999:raise ValueError()
 return d
def scaled(s,scale):
 if not N.fullmatch(s) or ('.'in s and len(s.split('.')[1])>scale):raise ValueError()
 x=int(Decimal(s).scaleb(scale))
 if not 0<=x<=1000000000:raise ValueError()
 return x
def money(g,c):
 # arbitrary precision decimal arithmetic, independently specified HalfEven to cents
 return int((Decimal(g)*Decimal(c)/1000).quantize(Decimal(1),rounding=ROUND_HALF_EVEN))
def rank(vals,bp):
 if not vals:return 0
 return sorted(vals)[max(1,(bp*len(vals)+9999)//10000)-1]
def baseline(args):
 try:
  y,m=args['year'],args['month'];batches=args['receipt_batches']
  if not 1970<=y<=9999 or not 1<=m<=12:fail('period','PERIOD')
  if not 1<=len(batches)<=4:fail('receipts','BATCH_COUNT')
  orders=table(args['orders'],OH,'orders',0);po={}
  if len(orders)>32:fail('orders','ROW_COUNT')
  for row,f in enumerate(orders,1):
   bad=lambda code:fail('orders',code,0,row)
   if len(f)!=5:bad('COLUMN_COUNT')
   pid,sku,due,w,c=f
   if not ident(pid)or not ident(sku):bad('IDENTIFIER')
   try:d=day(due);assert (d.year,d.month)<=(y,m)
   except (ValueError,AssertionError):bad('DATE')
   try:g=scaled(w,3);assert g>0
   except (ValueError,AssertionError):bad('WEIGHT')
   try:price=scaled(c,2)
   except ValueError:bad('PRICE')
   if pid in po:bad('DUPLICATE')
   po[pid]={'sku':sku,'due':d,'ordered':g,'price':price}
  seen=set();rs=[];n=0
  for bi,raw in enumerate(batches,1):
   rows=table(raw,RH,'receipts',bi);n+=len(rows)
   if n>64:fail('receipts','ROW_COUNT',bi)
   for row,f in enumerate(rows,1):
    bad=lambda code:fail('receipts',code,bi,row)
    if len(f)!=7:bad('COLUMN_COUNT')
    rid,date,pid,sku,w,c,note=f
    if not ident(pid)or not ident(rid)or not ident(sku):bad('IDENTIFIER')
    try:d=day(date);assert (d.year,d.month)==(y,m)
    except (ValueError,AssertionError):bad('DATE')
    if len(note.encode('utf8'))>128:bad('NOTE')
    try:g=scaled(w,3);assert g>0
    except (ValueError,AssertionError):bad('WEIGHT')
    try:price=scaled(c,2)
    except ValueError:bad('PRICE')
    if rid in seen:bad('DUPLICATE')
    seen.add(rid);rs.append((rid,d,pid,sku,g,price))
  acc=collections.defaultdict(lambda:[0,0,0,0]);issues=[];delays=[];unmatched=0
  for rid,d,pid,sku,g,price in rs:
   o=po.get(pid);code=None
   if o is None:code='UNKNOWN_PO';unmatched+=1
   elif o['sku']!=sku:code='SKU_MISMATCH';unmatched+=1
   else:
    a=acc[pid];a[0]+=g;a[1]+=1;a[2]+=money(g,price);a[3]+=money(g,o['price']);delays.append(max(0,(d-o['due']).days))
    if price!=o['price']:code='PRICE_MISMATCH'
   if code:issues.append({'receipt':rid,'po':pid,'sku':sku,'code':code})
  out=[]
  for pid,o in sorted(po.items()):
   g,n,actual,expect=acc[pid];w=o['ordered'];status='OPEN'if not g else 'PARTIAL'if g<w else 'EXACT'if g==w else 'OVER'
   out.append({'po':pid,'sku':o['sku'],'status':status,'ordered_grams':w,'received_grams':g,'receipt_count':n,'actual_cents':actual,'expected_cents':expect,'variance_cents':actual-expect})
  issues.sort(key=lambda v:v['receipt'])
  stream=io.StringIO(newline='');wr=csv.writer(stream,quoting=csv.QUOTE_ALL,lineterminator='\r\n');wr.writerow(OUT)
  for v in out:wr.writerow(['order',*(v[k]for k in OUT[1:-1]),''])
  for v in issues:wr.writerow(['issue',v['po'],v['sku'],v['code'],*(['']*6),v['receipt']])
  return {'case':'Ok','value':{'orders':out,'issues':issues,'matched_count':len(delays),'unmatched_count':unmatched,'late_count':sum(x>0 for x in delays),'p50_days':rank(delays,5000),'p95_days':rank(delays,9500),'total_actual_cents':sum(r['actual_cents']for r in out),'total_expected_cents':sum(r['expected_cents']for r in out),'csv':list(stream.getvalue().encode())}}
 except Reject as e:return {'case':'Error','value':e.value}
