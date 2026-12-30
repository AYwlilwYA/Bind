"""Supplemental independent cases frozen before their first actual execution.
For strict malformed CSV error details use the original independent reference,
not any output of the new Bind implementation.
"""
import sys,json,pathlib,hashlib
P=pathlib.Path(__file__).resolve().parents[1];K=pathlib.Path(sys.argv[1]).resolve();sys.path.insert(0,str(K/'bind-v111-stdlib-csv-contract/oracle'));from independent_reference import validate
fields=[dict(name=n,kind=k,allow_empty=False,minimum=lo,maximum=hi,allowed=[])for n,k,lo,hi in [('warehouse','text',0,0),('sku','text',0,0),('quantity','i64',0,1000000000)]]
v=lambda c,x:dict(case=c,value=x)
empty=b'warehouse,sku,quantity\r\n';rows=[]
def bad(id,side,raw):
 d=validate(list(raw),fields);assert d['case']=='Error';b,a=(raw,empty)if side=='before'else(empty,raw);rows.append(dict(id=id,args=dict(before_bytes=list(b),after_bytes=list(a)),expected=v('Error',v('Contract',dict(side=side,detail=d['value'])))))
bad('missing-header','before',b'warehouse,wrong,quantity\r\na,b,1\r\n')
bad('duplicate-header','after',b'warehouse,sku,sku,quantity\r\na,b,c,1\r\n')
bad('row-width','before',b'warehouse,sku,quantity\r\na,b\r\n')
bad('unterminated-quote','after',b'warehouse,sku,quantity\r\na,"b,1\r\n')
bad('invalid-utf8','before',b'warehouse,sku,quantity\r\na,\xff,1\r\n')
bad('129-data-rows','after',empty+b''.join(f'w,k{i},0\r\n'.encode()for i in range(129)))
b=b'\xef\xbb\xbfquantity,sku,extra,warehouse\r\n7,k,x,w\r\n';a=b'warehouse,sku,quantity\r\nw,k,9\r\n'
rows.append(dict(id='bom-reordered-extra',args=dict(before_bytes=list(b),after_bytes=list(a)),expected=v('Ok',[dict(kind='Matched',key=['w','k'],left_row=1,right_row=1,before_quantity=7,after_quantity=9,delta=2,quantity_changed=True)])))
out=P/'examples/stock-supplement-cases.json';out.write_text(json.dumps(rows,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n');print(hashlib.sha256(out.read_bytes()).hexdigest())
