"""Detached example: one real Mixed.count typed literal, not an origin or acceptance."""
import pathlib,json,sys
P=pathlib.Path;BASE,ORIGIN,OUT=map(P,sys.argv[1:]);s=json.loads(BASE.read_text());o=json.loads(ORIGIN.read_text())
f=next(p['defs']['adjust']for p in s['packages']if 'adjust'in p['defs'])
k=next(f['id']for f in o['struct']['fields']if f['name']=='count'and f['scalar']=='int')
p=f['body'][1]['else'][0]['value']['args'][2]['fields'][k]
assert p=={'op':'const_int','bits_hex':'7fffffff','type':{'bits':32,'kind':'int','signed':True}}
p['bits_hex']='7ffffffb'
assert not OUT.exists()and OUT.parent.is_dir()and OUT.resolve()!=BASE.resolve()
with OUT.open('x')as q:json.dump(s,q,sort_keys=True,separators=(',',':'))
