"""Independent finite-size CSV selection contract. Not the Bind implementation.
No execution, file I/O, permission granting or program/source reconstruction.
"""
import csv,io,re

def fail(message):raise ValueError(message)
def need(ok,message):
 if not ok:fail(message)
def exact(x,keys):need(type(x)is dict and set(x)==set(keys),'exact contract fields required')
def validate_contract(d):
 exact(d,['schema','program','previous_approved_spec_sha256','validator_sha256','entry','grant','input_limit','output_limit','row_limit','runtime_budget','columns','unique_key','filter','result'])
 need(d['schema']=='bind-independent-csv-selection-contract-v1'and d['grant']=='stdlib-stream','unsupported independent contract shape')
 need(all(type(d[k])is int and 0<d[k]<=limit for k,limit in [('input_limit',65536),('output_limit',65536),('row_limit',1024),('runtime_budget',50000000)]),'bounded exact contract resource limits')
 cols=d['columns'];need(type(cols)is list and 1<=len(cols)<=32,'bounded explicit columns');names=[];kinds={}
 for col in cols:
  need(type(col)is dict and type(col.get('name'))is str and col['name'] and '\x00'not in col['name'] and len(col['name'].encode('utf8'))<=128,'valid explicit column name')
  n=col['name'];need(n not in names,'duplicate column');names.append(n);kinds[n]=col['kind']
  if col['kind']=='text':exact(col,['name','kind','min_bytes','max_bytes']);need(type(col['min_bytes'])is int and type(col['max_bytes'])is int and 0<=col['min_bytes']<=col['max_bytes']<=65536,'bounded text')
  elif col['kind']=='i64':exact(col,['name','kind','min','max']);need(type(col['min'])is int and type(col['max'])is int and -(2**63)<=col['min']<=col['max']<=2**63-1,'exact signed integer range')
  elif col['kind']=='bool':exact(col,['name','kind'])
  elif col['kind']=='enum':
   exact(col,['name','kind','values']);v=col['values'];need(type(v)is list and 1<=len(v)<=64 and all(type(z)is str and z and '\x00'not in z for z in v)and len(set(v))==len(v),'explicit distinct enum values')
  else:fail('unsupported column kind')
 need(kinds.get(d['unique_key'])=='text','explicit unique text key column')
 f=d['filter'];exact(f,['flag_column','flag_value','quantity_column','argument','argument_min','argument_max']);need(kinds.get(f['flag_column'])=='bool'and type(f['flag_value'])is bool and kinds.get(f['quantity_column'])=='i64'and f['argument']=='minimum','explicit bool + i64 filter shape');need(type(f['argument_min'])is int and type(f['argument_max'])is int and -(2**63)<=f['argument_min']<=f['argument_max']<=2**63-1,'bounded external minimum argument')
 need(d['result']=={'read':'row_count','kept':'selected_count','total':'selected_quantity_sum','bytes':'output_utf8_bytes','order':'input_order','wire':'quoted_csv_crlf'},'unsupported output/summary property')
 return names

def oracle(doc,raw,minimum):
 names=validate_contract(doc);need(type(raw)is bytes and len(raw)<=doc['input_limit'],'input byte limit');need(type(minimum)is int and doc['filter']['argument_min']<=minimum<=doc['filter']['argument_max'],'argument outside independently approved domain')
 try:text=raw.decode('utf8',errors='strict')
 except UnicodeDecodeError:fail('invalid UTF-8 input')
 need('\x00'not in text,'NUL in input')
 try:records=list(csv.reader(io.StringIO(text,newline=''),strict=True))
 except csv.Error as exc:fail('invalid CSV: '+str(exc))
 need(records and records[0]==names,'header differs from approved schema');data=records[1:];need(len(data)<=doc['row_limit'],'row count limit')
 keys=set();selected=[];total=0;f=doc['filter']
 for i,row in enumerate(data):
  need(len(row)==len(names),f'row {i+1}: wrong column count');typed={}
  for col,s in zip(doc['columns'],row):
   n=col['name'];kind=col['kind'];prefix=f'row {i+1}, column {n}: '
   if kind=='text':need(col['min_bytes']<=len(s.encode('utf8'))<=col['max_bytes'],prefix+'text byte range');typed[n]=s
   elif kind=='bool':need(s in ('true','false'),prefix+'boolean must be true/false');typed[n]=s=='true'
   elif kind=='enum':need(s in col['values'],prefix+'unknown enum');typed[n]=s
   else:
    need(len(s)<=20 and re.fullmatch(r'0|-?[1-9][0-9]*',s) is not None,prefix+'noncanonical i64');q=int(s);need(col['min']<=q<=col['max'],prefix+'i64 outside approved range');typed[n]=q
  k=typed[doc['unique_key']];need(k not in keys,f'row {i+1}: duplicate unique key');keys.add(k)
  if typed[f['flag_column']]==f['flag_value'] and typed[f['quantity_column']]>=minimum:
   selected.append(row);total+=typed[f['quantity_column']];need(-(2**63)<=total<=2**63-1,'summary i64 overflow')
 out=io.StringIO(newline='');csv.writer(out,quoting=csv.QUOTE_ALL,lineterminator='\r\n').writerows([names,*selected]);encoded=out.getvalue().encode('utf8');need(len(encoded)<=doc['output_limit'],'expected output byte limit')
 return {'case':'Ok','value':{'read':len(data),'kept':len(selected),'total':total,'bytes':len(encoded)}},encoded
