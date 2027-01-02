#!/usr/bin/env python3
"""Use exact branch anchors from a current real catalog; no program output determines expectations."""
import json,sys
from pathlib import Path
if len(sys.argv)!=3:raise SystemExit('usage: make-request.py CATALOG_JSON NEW_REQUEST_JSON')
catalog=json.loads(Path(sys.argv[1]).read_bytes())
assert catalog['ok']and catalog['status']=='STATIC_CATALOG_ONLY'
def anchor(name,path):
 f='App.MediumPaths@1::'+name
 [a]=[x for x in catalog['catalog']['branches']if x['definition_id']==f and x['source_path']=='$/defs/'+f+'/body/'+path]
 return a
by={'member':anchor('membership','0'),'impossible':anchor('membership','0/body/0'),'remote':anchor('shipping','0'),'bulk':anchor('bulk','0'),'coupon':anchor('coupon_credit','0'),'tax':anchor('tax','0')}
cases=[(1,1,1,False,106),(3,2,2,True,312),(2,2,1,False,199),(1,1,2,True,119)]
refs=[]
for q,t,z,c,value in cases:
 expected={'member':[t==2],'impossible':[False]if t==2 else[],'remote':[z==2],'bulk':[q>=2],'coupon':[c],'tax':[q>=2]}
 refs.append({'args':{'qty':q,'tier':t,'zone':z,'coupon':c},'expected_value':value,'branches':[{'anchor':by[k],'expected':v}for k,v in expected.items()]})
request={'schema':'bind.ordinary-branch-request-v1','domain':{'qty':{'min':1,'max':3},'tier':{'min':1,'max':2},'zone':{'min':1,'max':2},'coupon':{'values':[False,True]}},'references':refs,'target':{'mode':'unobserved_complete_branch_path'}}
with Path(sys.argv[2]).open('x')as f:json.dump(request,f,sort_keys=True,separators=(',',':'));f.write('\n')
