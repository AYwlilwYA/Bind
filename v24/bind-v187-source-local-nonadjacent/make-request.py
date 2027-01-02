#!/usr/bin/env python3
"""Bind independently authored insurance call-order statements to a real current graph."""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('catalog',type=Path);p.add_argument('intent',type=Path);p.add_argument('output',type=Path);p.add_argument('--ambiguous',action='store_true');a=p.parse_args()
cat=json.loads(a.catalog.read_bytes());intent=json.loads(a.intent.read_bytes())['cases']
assert cat['ok'] and cat['status']=='STATIC_CATALOG_ONLY' and not cat['execution_performed']
names=('check_coverage','check_eligibility','check_compliance','check_risk');sel={}
for n in names:
 [q]=[x for x in cat['catalog']['anchors']if x['caller']=='App.Local@1::main'and x['callee']=='App.Local@1::'+n]
 assert q['caller_module']=='app'and q['boundary']=='APP'
 sel[n]=q
cases=[]
for cid in ('normal','minor','bad-region','multi-denial'):
 x=intent[cid];assert set(x['occurrences'])==set(names)
 rel=x['relations'][:1]if a.ambiguous else x['relations']
 cases.append({'case_id':cid,'occurrences':[{'node_id':sel[n]['node_id'],'node_sha256':sel[n]['node_sha256'],'count':v}for n,v in x['occurrences'].items()], 'relations':[{'from':sel[i]['node_id'],'to':sel[j]['node_id'],'kind':'same_direct_parent_return_before_activation'}for i,j in rel]})
with a.output.open('x')as f:json.dump({'schema':'bind.standard-locked-call-flow-reference-v1','cases':cases},f,sort_keys=True,separators=(',',':'));f.write('\n')
