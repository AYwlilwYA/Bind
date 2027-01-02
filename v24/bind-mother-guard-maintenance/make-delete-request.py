#!/usr/bin/env python3
"""Generate only this reviewed existing graph deletion from actual current query results."""
import argparse,json,hashlib
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('definition',type=Path);p.add_argument('nodes',type=Path);p.add_argument('block',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
def read(q):return json.loads(q.read_bytes())
def sha(q):return hashlib.sha256(json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
d,n,b=map(read,(a.definition,a.nodes,a.block));assert all(x['ok']for x in (d,n,b))and d['program']==n['program']==b['program']
assert d['program']['source_sha256']=='af55692ccc4ec292504addcc8e9273066247a7b44a184a70a7b464f5a5847621'
f=d['source_object'];loop=f['body'][19];first,work,second=loop['body'][1:4]
assert first==second and first['op']=='activate'and first['mode']=='once' and first['cond']=={'op':'prim','name':'not','args':[{'op':'prim','name':'get','args':[{'op':'ref','id':'z'},{'op':'const','value':'ok'}]}]} and first['body']==[{'op':'end','value':{'op':'ref','id':'z'}}]
assert work=={'op':'bind','target':'port:164','value':{'op':'prim','name':'get','args':[{'op':'ref','id':'z'},{'op':'const','value':'work'}]}}
selected={}
for item in n['nodes']:
 q=tuple(item['path'])
 if q in (('body',19,'body'),('body',19,'body',1),('body',19,'body',2),('body',19,'body',3)):
  assert q not in selected;selected[q]=item
assert len(selected)==4 and b['definition_id']=='Bind.Compiler.Front@1::check.prim' and b['path']==['body',19,'body'] and b['block_id']==selected[('body',19,'body')]['node_id']
assert b['block_sha256']==sha(loop['body'])
r1,r2,r3=[selected[('body',19,'body',i)]for i in (1,2,3)]
assert r1['node_sha']==r3['node_sha']==sha(first) and r2['node_sha']==sha(work)
assert [b['statements'][i]['statement_id']for i in (1,2,3)]==[r1['node_id'],r2['node_id'],r3['node_id']]
request={'op':'standard_statement_delete_v1','block_id':b['block_id'],'old_block_sha':b['block_sha256'],'statement_node_id':r3['node_id'],'old_statement_sha':r3['node_sha']}
with a.output.open('x')as f:json.dump(request,f,sort_keys=True,separators=(',',':'));f.write('\n')
