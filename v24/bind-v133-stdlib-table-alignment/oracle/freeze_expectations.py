"""Independent requirements: tuple keys and Python CSV only, no Bind program imports."""
import csv,io,json,hashlib,pathlib
P=pathlib.Path(__file__).resolve().parents[1]/'examples'
def write(n,x): (P/n).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
def v(c,z):return {'case':c,'value':z}
def check(rows,width):
 def err(kind,i=-1,r=-1,c=-1,side='primary'):return v('Error',dict(kind=kind,side=side,position=i,row=r,column=c))
 if not 1<=width<=4:return err('width',side='')
 if len(rows)>128:return err('row_count')
 groups={};ids=set()
 for i,x in enumerate(rows):
  r=x['row'];k=x['key']
  if r<=0:return err('row_id',i,r)
  if r in ids:return err('duplicate_row_id',i,r)
  ids.add(r)
  if len(k)!=width:return err('key_width',i,r)
  for j,s in enumerate(k):
   if not 1<=len(s.encode('utf8'))<=128:return err('key_component',i,r,j)
  groups.setdefault(tuple(k),[]).append(r)
 idx=[dict(key=list(k),rows=r) for k,r in groups.items()]; positions={k:i for i,k in enumerate(groups)};seen=set();issues=[]
 for r in rows:
  k=tuple(r['key'])
  if k in seen:issues.append(dict(kind='duplicate_primary',row=r['row'],key=r['key'],match_count=len(groups[k]),index_group=positions[k]))
  seen.add(k)
 return v('Ok',dict(index=idx,issues=issues,valid=not issues))
def align(before,after,width):
 b,a=check(before,width),check(after,width)
 if not all(z['case']=='Ok' and z['value']['valid'] for z in [b,a]):return v('Error',dict(before=b,after=a))
 bi={tuple(r['key']):r['row'] for r in before};ai={tuple(r['key']):r['row'] for r in after}
 rows=[dict(kind='Matched' if k in ai else 'LeftOnly',key=list(k),left_row=b,right_row=ai.get(k,0)) for k,b in bi.items()]
 rows += [dict(kind='RightOnly',key=list(k),left_row=0,right_row=a) for k,a in ai.items() if k not in bi]
 return v('Ok',rows)
def row(i,*k):return {'row':i,'key':list(k)}
cases=[]
def case(id,b,a,w=2):cases.append(dict(id=id,args=dict(before=b,after=a,width=w),expected=align(b,a,w)))
case('empty',[],[])
case('left-only',[row(9,'a','b')],[])
case('right-only',[],[row(8,'a','b')])
case('mixed-order',[row(9,'a','b'),row(1,'c','d'),row(7,'e','f')],[row(8,'e','f'),row(1,'x','y'),row(6,'a','b')])
case('separator-collision',[row(1,'a|b','c')],[row(1,'a','b|c')])
case('unicode-exact',[row(1,'é','sku'),row(2,'仓',' sku')],[row(1,'e\u0301','sku'),row(2,'仓','sku')])
case('case-sensitive',[row(1,'A','x')],[row(2,'a','x')])
case('width1',[row(4,'k')],[row(8,'k')],1)
case('width4',[row(4,'a','b','c','d')],[row(8,'a','b','c','d')],4)
case('width0',[],[],0);case('width5',[],[],5)
case('duplicate-before',[row(1,'a','b'),row(2,'a','b')],[row(1,'a','b')])
case('duplicate-after',[row(1,'a','b')],[row(1,'a','b'),row(2,'a','b')])
case('duplicate-both',[row(3,'a','b'),row(4,'a','b'),row(5,'a','b')],[row(8,'a','b'),row(9,'a','b')])
case('invalid-before',[row(0,'a','b')],[row(1,'a','b')])
case('invalid-after',[row(1,'a','b')],[row(-1,'a','b')])
case('both-structural',[row(1,'x')],[row(1,'','b')])
case('mixed-structural-dup',[row(1,'x')],[row(1,'a','b'),row(2,'a','b')])
case('row-id-duplicate',[row(1,'a','b'),row(1,'c','d')],[])
case('row-i64-max',[row(9223372036854775807,'a','b')],[row(9223372036854775806,'a','b')])
case('component-128',[row(1,'é'*64,'x')],[])
case('component-129',[],[row(1,'a'*129,'x')])
case('128-each',[row(i+1,'w',str(i)) for i in range(128)],[row(i+1,'w',str(127-i)) for i in range(128)])
case('129-before',[row(i+1,'w',str(i)) for i in range(129)],[])
case('129-after',[],[row(i+1,'w',str(i)) for i in range(129)])
case('max-duplicate-both',[row(i+1,'w','x') for i in range(128)],[row(i+1,'w','y') for i in range(128)])
write('alignment-cases.json',cases)
def csvbytes(rows):
 s=io.StringIO(newline='');w=csv.writer(s,lineterminator='\r\n');w.writerow(['warehouse','sku','quantity']);w.writerows(rows);return s.getvalue().encode('utf8')
def stock(b,a):
 def parse(raw):
  reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig'),newline=''))
  assert reader.fieldnames==['warehouse','sku','quantity']; keys=[];qty=[]
  for i,r in enumerate(reader):
   q=int(r['quantity']);assert str(q)==r['quantity'] and 0<=q<=1000000000
   keys.append(row(i+1,r['warehouse'],r['sku']));qty.append(q)
  return keys,qty
 br,bq=parse(b);ar,aq=parse(a);x=align(br,ar,2)
 if x['case']=='Error':return v('Error',v('Alignment',x['value']))
 out=[]
 for z in x['value']:
  l,r=z['left_row'],z['right_row'];before=bq[l-1] if l else 0;after=aq[r-1] if r else 0
  out.append(dict(**z,before_quantity=before,after_quantity=after,delta=after-before,quantity_changed=bool(l and r and before!=after)))
 return v('Ok',out)
old=[('仓库'+str(i%8),'SKU-'+str(i),i*7%503) for i in range(96)]
new=[(old[i][0],old[i][1],old[i][2]+(3 if i%5==0 else 0)) for i in range(95,-1,-1) if i%6!=0]
new += [('New|WH','SKU,'+str(i),i%79) for i in range(48)]
assert len(old)==96 and len(new)==128
b,a=csvbytes(old),csvbytes(new);(P/'before.csv').write_bytes(b);(P/'after.csv').write_bytes(a)
app=[]
def ap(id,b,a,e=None):
 b=csvbytes(b) if isinstance(b,list) else b;a=csvbytes(a) if isinstance(a,list) else a
 app.append(dict(id=id,args=dict(before_bytes=list(b),after_bytes=list(a)),expected=stock(b,a) if e is None else e))
ap('medium',b,a)
ap('empty',[],[])
ap('unicode-quoted',[('a|b','c',0),('仓','é',1)],[('a','b|c',2),('仓','é',4),('仓','e\u0301',1)])
ap('duplicate-both',[('a','b',2),('a','b',3)],[('x','y',0),('x','y',2)])
ap('unchanged',[('a','b',0)],[('a','b',0)])
ap('bad-before-quantity',b'warehouse,sku,quantity\r\na,b,-1\r\n',[],v('Error',v('InvalidCells',dict(side='before',issue_count=1))))
ap('bad-after-canonical',[],b'warehouse,sku,quantity\r\na,b,01\r\n',v('Error',v('InvalidCells',dict(side='after',issue_count=1))))
ap('bad-after-empty',[],b'warehouse,sku,quantity\r\na,,1\r\n',v('Error',v('InvalidCells',dict(side='after',issue_count=1))))
write('stock-cases.json',app)
print('frozen',len(cases),len(app))
