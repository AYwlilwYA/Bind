#!/usr/bin/env python3
"""Make explicit example flow reference using actual current catalogue anchors.
Expected roles/counts/order come only from the separate authored intent file.
"""
import json,sys
from pathlib import Path
if len(sys.argv)!=4:raise SystemExit('usage: make-request.py CURRENT_CATALOG_JSON INDEPENDENT_INTENT_JSON NEW_REQUEST_JSON')
cat=json.loads(Path(sys.argv[1]).read_bytes());intent=json.loads(Path(sys.argv[2]).read_bytes())
assert cat['ok'] and cat['status']=='STATIC_CATALOG_ONLY' and not cat['execution_performed']
root='App.Local@1::main'
names={'check_stock':'stock_policy','check_permission':'access_policy','check_audit':'audit_policy','load_stock':'catalog','validate_order':'orders','reserve':'reservation'}
assert set(intent)=={'two_line_reservation','duplicate_catalog','duplicate_order','stock_denied','permission_denied','audit_denied'}
selected={}
for name,module in names.items():
 [row]=[x for x in cat['catalog']['anchors']if x['caller']==root and x['callee']=='App.Local@1::'+name]
 assert row['caller_module']=='app'and row['callee_module']==module and row['boundary']=='APP'
 selected[name]=row
def occurrence(n,count):return {'node_id':selected[n]['node_id'],'node_sha256':selected[n]['node_sha256'],'count':count}
def relation(a,b):return {'from':selected[a]['node_id'],'to':selected[b]['node_id'],'kind':'same_direct_parent_return_before_activation'}
order=['two_line_reservation','duplicate_catalog','duplicate_order','stock_denied','permission_denied','audit_denied']
# Preserve original ordered occurrences to keep the authored example
# reproducible as well as independently readable.
names=list(names)
cases=[{'case_id':cid,'occurrences':[occurrence(n,intent[cid]['counts'][n])for n in names],'relations':[relation(a,b)for a,b in intent[cid]['relations']]}for cid in order]
request={'schema':'bind.standard-locked-call-flow-reference-v1','cases':cases}
with Path(sys.argv[3]).open('x')as f:json.dump(request,f,sort_keys=True,separators=(',',':'));f.write('\n')
