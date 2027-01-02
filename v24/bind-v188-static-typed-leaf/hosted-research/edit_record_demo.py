"""One detached field-expression edit of the genuine prior research graph; never a Store/Pin."""
import pathlib,sys,json,hashlib,copy
P=pathlib.Path;BASE,O,OUT=map(P,sys.argv[1:])
can=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode();H=lambda x:hashlib.sha256(can(x)).hexdigest()
b=json.loads(BASE.read_text());o=json.loads(O.read_text());assert o['research_candidate']=='pure-signed-long-record'and o['formal_standard_registered'] is False and o['standard_preflight']['program']['source_sha256']==H(b)
x=copy.deepcopy(b);k=next(f['id']for f in o['struct']['fields']if f['name']=='amount');d=next(p['defs']['set_amount']for p in x['packages']if 'set_amount'in p['defs'])
node=d['body'][1];assert node['op']=='bind'and node['value']['op']=='prim'and node['value']['name']=='put'
fields=node['value']['args'][2]['fields'];assert set(fields)=={f['id']for f in o['struct']['fields']}and fields[k]=={'op':'ref','id':'port:3'}
old=fields[k];fields[k]={'op':'prim','name':'add','args':[old,{'op':'const','value':3}]}
assert not OUT.exists()and OUT.parent.is_dir()and OUT.resolve()!=BASE.resolve()
with OUT.open('xb')as f:f.write(can(x))
assert {a:b[a]for a in ('entry','next_port_serial','retired_fields','retired_ports','port_encoding')}=={a:x[a]for a in ('entry','next_port_serial','retired_fields','retired_ports','port_encoding')}
print(json.dumps({'base_sha256':H(b),'new_sha256':H(x),'field_id':k,'old_value':old,'new_value':fields[k],'one_detached_expression_change':True,'business_accepted':False},sort_keys=True))
