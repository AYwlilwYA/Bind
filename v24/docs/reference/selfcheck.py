"""Validate catalog pins/registry and public CLI examples; no source edits."""
from pathlib import Path
import argparse,json,hashlib,subprocess,re,os,tempfile
P=Path(__file__).resolve().parent
ap=argparse.ArgumentParser()
ap.add_argument('--release',required=True,type=Path);ap.add_argument('--bind',required=True,type=Path)
ap.add_argument('--output',required=True,type=Path,help='new evidence directory')
ap.add_argument('--native',action='store_true',help='requires installed V27 exact native kit')
a=ap.parse_args();root=a.release.absolute();cli=a.bind.absolute();out=a.output.absolute();out.mkdir()
os.environ['PYTHONDONTWRITEBYTECODE']='1'
cat=json.loads((P/'capabilities.json').read_text());tests=json.loads((P/'example_manifest.json').read_text())['tests']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
canon=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def value_ok(expected,actual,subset=False):
 if subset and isinstance(expected,dict):return isinstance(actual,dict)and all(k in actual and value_ok(v,actual[k],True)for k,v in expected.items())
 return canon(expected)==canon(actual)
def command(name,cmd):
 r=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=120,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
 (out/(name+'.json')).write_bytes(r.stdout);(out/(name+'.stderr')).write_bytes(r.stderr)
 return r.returncode,json.loads(r.stdout)
# Exact authoritative registry pins, ordinary library version bytes/signatures.
for file,h in cat['source_pins'].items():assert sha(root/file)==h,(file,'source digest')
s=(root/'bind-v26-invariant-join/src/frontend.cpp').read_text();reg=s[s.index('const auto& signatures()'):s.index('struct Lower')]
names={n:k for n,k in re.findall(r'\{"([^"]+)",\{Prim::(\w+),',reg)}
assert set(names)==set(cat['primitives']) and all(cat['primitives'][k]['implementation_id']==v for k,v in names.items())
declared_arity={n:len([x for x in args.split(',')if x.strip()])for n,_,args,_ in re.findall(r'\{"([^"]+)",\{Prim::(\w+),\{([^}]*)\},([^}]*)\}\}',reg)}
assert declared_arity=={n:x['arity']for n,x in cat['primitives'].items()}
for x in cat['extension_operations'].values():assert sha(root/x['source_archive'])==x['archive_sha256']

for coordinate,p in cat['libraries'].items():
 raw=(root/p['source']).read_bytes();assert hashlib.sha256(raw).hexdigest()==p['raw_sha256']
 pkg=json.loads(raw);assert hashlib.sha256(canon(pkg)).hexdigest()==p['canonical_sha256'] and coordinate==pkg['id']+'@'+pkg['version']
 defs={**pkg.get('defs',{})}
 for mod in pkg['modules'].values():defs.update(mod.get('defs',{}))
 assert set(p['exports'])==set(pkg['exports'])
 for n,sig in p['exports'].items():
  actual=defs[n];assert sig['params']==actual['params'] and sig['returns']==actual['returns'] and sig['type_params']==actual.get('type_params',[])
for n,p in cat['profiles'].items():
 if 'core_path'in p:assert sha(root/p['core_path'])==p['sha256'],(n,'profile pin')
if a.native:
 p=cat['profiles']['invariant_native_v27'];assert sha(root/p['kit_path'])==p['kit_sha256']
rows={};failed=[]
for id,t in tests.items():
 try:
  prof=cat['profiles'][t['profile']];core=root/prof['core_path'];h=prof['sha256'];src=P/t['source'];args=canon(t['args']).decode();opt=t['options']
  code,x=command(id+'-public',[cli,'run','--source',src,'--core',core,'--core-sha256',h,'--args',args,*opt])
  actual=x.get('core',x);expect_error=t['expected_error']
  row={'profile':t['profile'],'status':'ok','public_exit':code,'actual_value':actual.get('value'),'actual_steps':actual.get('steps')}
  if expect_error:
   assert code!=0 and (x.get('code')or actual.get('code'))==expect_error,(id,'wrong error',x)
   row['actual_error']=expect_error
  else:
   subset='expected_value_subset'in t;expect=t.get('expected_value_subset',t.get('expected_value'))
   assert code==0 and x['ok'] and value_ok(expect,actual['value'],subset),(id,'wrong value',x)
  if t['independent_ir']:
   code,z=command(id+'-translate',[core,'translate',src]);assert code==0 and z['ok'] and z['checked_ir_serializable'] and z['independent_transport_verified']
   ir=z['ir'];iph=hashlib.sha256(canon(ir)).hexdigest();assert iph==z['checked_ir_sha256'];ip=out/(id+'-checked.ir.json');ip.write_bytes(canon(ir))
   code,check=command(id+'-ir-check',[core,'check-ir',ip,'--expect-ir-sha',iph,'--revision','1']);assert code==0 and check['ok']
   code,r=command(id+'-ir-run',[core,'run-ir',ip,'--expect-ir-sha',iph,'--revision','1','--args',args,*opt])
   assert code==0 and r['ok'] and canon(actual['value'])==canon(r['value']) and actual['steps']==r['steps']
   row['checked_ir_sha256']=iph
  if a.native and t['native']:
   binary=out/(id+'.elf')
   code,r=command(id+'-native-compile',[cli,'compile','--source',src,'--core',core,'--core-sha256',h,'--target','x86_64','--emit','shared-native-executable','--output',binary]);assert code==0 and r['ok']
   code,z=command(id+'-native-run',[binary,'--args',args]);assert code==0 and z['mode']=='native_direct_shared_activation' and z['native_regions']>0 and z['steps']==actual['steps'] and canon(z['value'])==canon(actual['value'])
   assert z['checked_ir_sha256']==row['checked_ir_sha256'];row['actual_native_regions']=z['native_regions']
  rows[id]=row
 except Exception as e:
  failed.append(id);rows[id]={'status':'failed','error':str(e)}
  print('FAIL',id,str(e)[:600])
summary={'schema':'bind-reference-selfcheck-v1','verified_registry_names':len(names),'verified_libraries':len(cat['libraries']),'verified_exports':sum(len(x['exports'])for x in cat['libraries'].values()),'public_examples':len(tests),'pass':len(tests)-len(failed),'failed':failed,'native_tests_enabled':a.native,'examples':rows}
(out/'SUMMARY.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False));print(json.dumps({k:v for k,v in summary.items()if k!='examples'},ensure_ascii=False));raise SystemExit(bool(failed))
