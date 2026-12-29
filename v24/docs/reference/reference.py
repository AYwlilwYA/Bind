"""Query the frozen reference without reading compiler code."""
from pathlib import Path
import argparse,json,sys
P=Path(__file__).resolve().parent
C=json.loads((P/'capabilities.json').read_text())
E=json.loads((P/'example_manifest.json').read_text())['tests']
p=argparse.ArgumentParser(description='Bind language reference; JSON query results')
p.add_argument('category',choices=['primitive','operation','type','extension-operation','extension-type','profile','library','example','syntax','rules','unknown','search'])
p.add_argument('keys',nargs='*');a=p.parse_args();k=a.keys
tables={'primitive':'primitives','operation':'operations','type':'types','extension-operation':'extension_operations','extension-type':'extension_types','profile':'profiles','library':'libraries'}
try:
 if a.category in tables:
  t=C[tables[a.category]]
  if not k:result=sorted(t)
  else:
   result=t[k[0]]
   if a.category=='library'and len(k)>1:result=result['exports'][k[1]]
 elif a.category=='example':
  result=sorted(E)if not k else {**E[k[0]],'source_object':json.loads((P/E[k[0]]['source']).read_text())}
 elif a.category=='syntax':result=C['source_document']
 elif a.category=='rules':result=C['language_rules']
 elif a.category=='unknown':result=C['not_supported_or_unverified']
 else:
  target=' '.join(k).casefold()
  if not target:raise KeyError('search term required')
  result=[]
  for cate,table in tables.items():
   for id,v in C[table].items():
    if cate=='library':
     for n,x in v['exports'].items():
      if target in (id+' '+n+' '+json.dumps(x,ensure_ascii=False)).casefold():result.append({'category':cate,'package':id,'name':n})
    elif target in (id+' '+json.dumps(v,ensure_ascii=False)).casefold():result.append({'category':cate,'name':id})
  result=result[:100]
except KeyError as e:
 print(json.dumps({'ok':False,'code':'REFERENCE_NOT_FOUND','query':k,'message':str(e)},ensure_ascii=False));sys.exit(1)
print(json.dumps(result,indent=2,ensure_ascii=False))
