#!/usr/bin/env python3
"""Generate four versioned graph sources from exactly the reviewed public graph definitions.
No execution logic is implemented here; restore the two changed values to compare originals.
"""
import copy,hashlib,json,sys
from pathlib import Path
ROOT,OUT=map(Path,sys.argv[1:]);C=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode();H=lambda b:hashlib.sha256(b).hexdigest()
STDPATH='v24/v15-standard-library/stdlib/Bind.Std@9.json'
PURE='Bind.Std.Pure.Values'
stdraw=(ROOT/STDPATH).read_bytes()
assert H(stdraw)=='5e5892f2fb0796284a59fe86fa95af7b5a9bd55972ba03e3310e7425e7e39d32'
std=json.loads(stdraw)
helpers={('json','json.encode'):'2c2831945c712ae819383a60c28ac85eeb4acd2aa67b373be422e68ef8fd1fd8',('typed_daily','text.parse_i64'):'d082734b4c7a5ad66b23afa406c8d95698303f0f728bfd785dfae5307da9f345'}
pure={'id':PURE,'version':'1','exports':['json.encode','text.parse_i64'],'modules':{}}
for (m,n),sha in helpers.items():
 f=std['modules'][m]['defs'][n];assert H(C(f))==sha
 pure['modules'][m]={'defs':{n:copy.deepcopy(f)}}
plans=[
 ('v24/bind-v107-stdlib-json-pointer/library/Bind.JSON.Pointer@1.json','2',['modules','pointer','defs','select_value','body',4,'value','value','fields','json','target'],'json.encode','fcfff4bf4597abd1e1e84cad6712026a36cd70adb3fd05b3eadba9ff37f16f1a'),
 ('v24/bind-v108-stdlib-json-merge-patch/library/Bind.JSON.MergePatch@1.json','2',['modules','merge_patch','defs','apply','body',5,'value','target'],'json.encode','8a43c26c15d7c0dda343cd43be39e2ec4a8ce58a74d45630427dab697d5e2d76'),
 ('v24/bind-v100-decimal-arithmetic/library/Bind.Decimal.Fixed@2.json','3',['modules','decimal','defs','parse','body',14,'value','target'],'text.parse_i64','bcb550572fabd34046ec41a381f82a0b902183b17ec6e358d2bf739f35c6cd08'),
]
def write(p,sha):
 raw=C(p);assert H(raw)==sha
 with (OUT/(p['id']+'@'+p['version']+'.json')).open('xb')as f:f.write(raw)
write(pure,'5817ec0b946a4f2397a30ea478849e61c84828c5587ad32e62fc2507594e755c')
for rel,version,path,name,sha in plans:
 raw=(ROOT/rel).read_bytes()
 expected_raw={
  "v24/bind-v107-stdlib-json-pointer/library/Bind.JSON.Pointer@1.json":"e3516e43e5de27a809ede689cb3ddbf9b673d97c4b786b31bdc37eccc65b6ef0",
  "v24/bind-v108-stdlib-json-merge-patch/library/Bind.JSON.MergePatch@1.json":"c36e5ecef3b563f006ae04839c4e70b6a674c80ed7927a0463005b11ca848b99",
  "v24/bind-v100-decimal-arithmetic/library/Bind.Decimal.Fixed@2.json":"9fc2bd3d80a8a0ceb5156fa1bee3182900ff9738badd15bef7b7d818c0ef6b77",
 }
 assert H(raw)==expected_raw[rel]
 original=json.loads(raw);new=copy.deepcopy(original);new['version']=version
 x=new
 for part in path[:-1]:x=x[part]
 before={'package':'Bind.Std','version':'9','def':name}
 assert x[path[-1]]==before
 x[path[-1]]={'package':PURE,'version':'1','def':name}
 restored=copy.deepcopy(new);restored['version']=original['version'];x=restored
 for part in path[:-1]:x=x[part]
 x[path[-1]]=before
 assert restored==original
 write(new,sha)
