"""Independent composite text key integrity and explicit CSV composition."""
from contract_reference import validate
def v(k,x):return {'case':k,'value':x}
def error(kind,side='',position=-1,row=-1,column=-1):return v('Error',dict(kind=kind,side=side,position=position,row=row,column=column))
def check(primary,references,width):
 if not 1<=width<=4:return error('width')
 for side,rows in [('primary',primary),('reference',references)]:
  if len(rows)>128:return error('row_count',side)
  seen=set()
  for i,r in enumerate(rows):
   if r['row']<=0:return error('row_id',side,i,r['row'])
   if r['row']in seen:return error('duplicate_row_id',side,i,r['row'])
   seen.add(r['row'])
   if len(r['key'])!=width:return error('key_width',side,i,r['row'])
   for j,k in enumerate(r['key']):
    if not 1<=len(k.encode())<=128:return error('key_component',side,i,r['row'],j)
 groups={};index=[];issues=[]
 for r in primary:
  k=tuple(r['key']);groups.setdefault(k,[]).append(r['row'])
 positions={k:i for i,k in enumerate(groups)}
 for k,m in groups.items():index.append(dict(key=list(k),rows=m))
 first=set()
 for r in primary:
  k=tuple(r['key'])
  if k in first:issues.append(dict(kind='duplicate_primary',row=r['row'],key=r['key'],match_count=len(groups[k]),index_group=positions[k]))
  first.add(k)
 for r in references:
  k=tuple(r['key']);m=groups.get(k,[])
  if len(m)!=1:issues.append(dict(kind='ambiguous_reference'if m else'missing_reference',row=r['row'],key=r['key'],match_count=len(m),index_group=positions.get(k,-1)))
 return v('Ok',dict(index=index,issues=issues,valid=not issues))
def review(catalog_bytes,orders_bytes):
 def f(n,k='text',lo=0,hi=0):return dict(name=n,kind=k,allow_empty=False,minimum=lo,maximum=hi,allowed=[])
 data=[]
 for side,b,fields in [('catalog',catalog_bytes,[f('warehouse'),f('sku'),f('available','bool')]),('orders',orders_bytes,[f('warehouse'),f('sku'),f('quantity','i64',1,1000000000)])]:
  r=validate(b,fields)
  if r['case']=='Error':return v('Error',v('Contract',dict(side=side,detail=r['value'])))
  value=r['value']
  if not value['valid']:return v('Error',v('InvalidCells',dict(side=side,issue_count=value['issue_count'])))
  rows=[]
  for i in range(value['row_count']):
   keys=[]
   for j in range(2):
    cell=value['cells'][i*3+j]['cell']
    if cell['case']!='Text':return v('Error',v('KeyCell',dict(side=side,row=i+1,column=j)))
    keys.append(cell['value'])
   rows.append(dict(row=i+1,key=keys))
  data.append(rows)
 r=check(data[0],data[1],2)
 return v('Error',v('Integrity',r['value']))if r['case']=='Error'else r
