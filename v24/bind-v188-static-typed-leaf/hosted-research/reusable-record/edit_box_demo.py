"""One detached example edit for the new Box fixture; reverse does not consume this origin."""
import pathlib,sys,json,copy
P=pathlib.Path;BASE,ORIGIN,OUT=map(P,sys.argv[1:])
s=json.loads(BASE.read_text());o=json.loads(ORIGIN.read_text());n=copy.deepcopy(s)
k=next(f['id']for f in o['struct']['fields']if f['name']=='units')
f=next(p['defs']['adjust']for p in n['packages']if 'adjust'in p['defs'])
fields=f['body'][1]['value']['args'][2]['fields'];old=fields[k];assert old=={'op':'ref','id':'port:3'}
fields[k]={'op':'prim','name':'add','args':[old,{'op':'const','value':4}]}
assert not OUT.exists()and OUT.parent.is_dir()and OUT.resolve()!=BASE.resolve()
with OUT.open('x')as q:json.dump(n,q,sort_keys=True,separators=(',',':'))
