"""Independent CSV contract reference; no Bind execution."""
import re
from header_reference import project,v
def schema(k,i):return v('Error',v('Schema',dict(kind=k,field=i)))
def bad(k,t):return v('Error',dict(kind=k,text=t))
def validate(bytes,fields):
 if not 1<=len(fields)<=16:return schema('field_count',-1)
 names=[]
 for i,f in enumerate(fields):
  n=f['name'];k=f['kind'];lo=f['minimum'];hi=f['maximum'];allowed=f['allowed']
  if not 1<=len(n.encode())<=128:return schema('name',i)
  if n in names:return schema('duplicate_name',i)
  names.append(n)
  if k not in ('text','i64','bool','enum'):return schema('kind',i)
  if k=='i64':
   if lo>hi:return schema('range',i)
  elif lo!=0 or hi!=0:return schema('unused_range',i)
  if k=='enum':
   if not 1<=len(allowed)<=32:return schema('enum_count',i)
   seen=set()
   for x in allowed:
    if not 1<=len(x.encode())<=128:return schema('enum_value',i)
    if x in seen:return schema('duplicate_enum',i)
    seen.add(x)
  elif allowed:return schema('unused_enum',i)
 r=project(bytes,names)
 if r['case']=='Error':return v('Error',v('Header',r['value']))
 rows=r['value']['rows']
 if len(rows)>128:return v('Error',v('Rows',dict(actual=len(rows),limit=128)))
 def cell(f,t):
  if t=='':return v('Missing',None)if f['allow_empty']else bad('required',t)
  k=f['kind']
  if k=='text':return v('Text',t)
  if k=='bool':return v('Bool',t=='true')if t in ('true','false')else bad('bool',t)
  if k=='enum':return v('Enum',t)if t in f['allowed']else bad('enum',t)
  if not re.fullmatch('0|-?[1-9][0-9]*',t):return bad('i64',t)
  # avoid Python huge integer parsing cap; any >19 decimal digits outside i64.
  if len(t.lstrip('-'))>19:return bad('i64',t)
  n=int(t)
  if not -(2**63)<=n<2**63:return bad('i64',t)
  if not f['minimum']<=n<=f['maximum']:return bad('range',t)
  return v('I64',n)
 out=[[cell(f,t)for f,t in zip(fields,row)]for row in rows];issues=sum(x['case']=='Error'for row in out for x in row)
 return v('Ok',dict(columns=names,cells=[dict(row=i+1,column=j,cell=x)for i,row in enumerate(out)for j,x in enumerate(row)],row_count=len(out),issue_count=issues,valid=issues==0))
