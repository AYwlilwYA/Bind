"""Read-only common foreign-library ABI receipt; never grants provider execution."""
import argparse,hashlib,json,subprocess,sys,tempfile,re
from pathlib import Path
from normalize_translation_candidate import candidate,NORMATIVE_SHA
import library_lock
H=lambda b:hashlib.sha256(b).hexdigest()
can=library_lock.canonical
def need(c,m):
 if not c:raise ValueError(m)
def read(p):return library_lock.parse(Path(p).read_bytes())
def pinned_file(path,sha):
 p=Path(path);need(p.is_file()and H(p.read_bytes())==sha,'actual local artifact pin differs: '+str(p));return p
def verify(binding,expected,app,entry,lock,libdir,cli,cpp_policy=None):
 b=read(binding);need(H(Path(binding).read_bytes())==expected,'exact independently reviewed binding manifest pin required')
 need(cpp_policy is None or b['schema']=='bind-cpp-library-binding-metadata-v1','--cpp-policy applies only to exact reviewed C++ bindings')
 if b['schema']=='bind-c-header-binding-evidence-v1':
  id,version=b['package'],b['version'];abi=b['target'];kind='c';need(b['runtime_grants_default']==[],'default grants must be empty')
  artifacts={k:{'sha256':b[k]['sha256'],'actual_path':str(pinned_file(b[k]['path'],b[k]['sha256']))}for k in ('header','archive','compiler')}
  for path,sha in b['header_dependency_sha256'].items():pinned_file(path,sha)
  for name,sha in b['generated_file_sha256'].items():
   need(Path(name).name==name,'generated file basename required');pinned_file(Path(binding).parent/name,sha)
  rows=[{'operation':o['operation'],'symbol':o['symbol'],'foreign_abi':o['physical_declaration'],'typed_import':o['typed_callable'],'port_mapping':o['ports'],'result_range':o['result_range'],'effect':o['effect'],'resources':o['resources'],'required_grant':o['grant']}for o in b['operations']]
 elif b['schema']=='bind-jvm-managed-binding-v1':
  id,version=b['coordinate']['id'],b['coordinate']['version'];abi='jvm21';kind='java';need(b['default_grants']==[],'default grants must be empty')
  artifacts={k:{'sha256':v['sha256'],'actual_path':str(pinned_file(v['path'],v['sha256']))}for k,v in b['jdk'].items()}
  # Worker executes only when an existing trusted provider is separately
  # approved. Here we attest the exact frozen worker and JDK modules.
  worker=Path(binding).parent/'BindJvmObjectWorker.class';need(worker.is_file(),'prepared worker required')
  wsrc=Path(binding).parent/'BindJvmObjectWorker.java'
  need(b['worker_sha256']==H(worker.read_bytes()),'exact generated worker binary differs')
  real={}
  for cls in sorted({o['class']for o in b['operations']}):
   need(re.fullmatch(r'java(?:\.[A-Za-z_$][A-Za-z0-9_$]*)+',cls),'approved JDK boot class name required')
   q=subprocess.run([artifacts['java']['actual_path'],'-m','jdk.jdeps/com.sun.tools.javap.Main','-s','-public',cls],capture_output=True,timeout=30)
   need(q.returncode==0,'actual official javap failed')
   real[cls]=q.stdout.decode();artifacts['javap:'+cls]={'sha256':H(q.stdout)}
  for o in b['operations']:
   if o['close']:
    need(o['jvm_method']=='<release>' and o['descriptor'] is None and o['declaration']=='host release capability','provider-controlled lifecycle release is not a foreign method')
   else:
    lines=[v.strip()for v in real[o['class']].splitlines()]
    need(any(lines[i]==o['declaration']+';' and lines[i+1]=='descriptor: '+o['descriptor']for i in range(len(lines)-1)),'actual JDK method/descriptor differs: '+o['operation'])

  rows=[{'operation':o['operation'],'symbol':{'class':o['class'],'method':o['jvm_method'],'descriptor':o['descriptor']},'foreign_abi':o['declaration'],'typed_import':o['typed_import'],'port_mapping':o['native_ports'],'result_type':o['native_result'],'effect':o['effect'],'resource':o['resource'],'required_grant':o['grant']}for o in b['operations']]
 elif b['schema']=='bind-cpp-library-binding-metadata-v1':
  need(H((Path(__file__).resolve().parent/'cpp_library_binding.py').read_bytes())=='e2d2d3bcb5c360ca0d2c61c64501f0818ebc5d5dfea4873fca3b72c1b469f19d','exact C++ semantic ABI recheck component differs')
  from cpp_library_binding import recheck
  id,version,abi,artifacts,rows=recheck(binding,b,cpp_policy,libdir);kind='cpp'
 else:raise ValueError('unsupported existing trusted binding schema')
 need(len(rows)==len({r['operation']for r in rows})and all(r['effect']=='external'and r['required_grant'] and r['typed_import']['abi']=='bind-c-v1' and r['typed_import']['package']==id and r['typed_import']['version']==version for r in rows),'exact distinct provider signatures and explicit external grant required')
 appobj=read(app);lockobj=read(lock);bundle,proof=library_lock.assemble(appobj,entry,lockobj,libdir)
 p=[p for p in bundle['packages']if p['id']==id and p['version']==version];need(len(p)==1,'exact bound library not present in actual locked package closure');p=p[0]
 imports=[v for v in p.get('imports',{}).values()]+[v for m in p.get('modules',{}).values()for v in m.get('imports',{}).values()]
 need(sorted(can(x)for x in imports)==sorted(can(r['typed_import'])for r in rows),'actual locked library import signatures differ from foreign manifest')
 defs={**p.get('defs',{}),**{k:v for m in p.get('modules',{}).values()for k,v in m.get('defs',{}).items()}}
 imp={**p.get('imports',{}),**{k:v for m in p.get('modules',{}).values()for k,v in m.get('imports',{}).items()}}
 for row in rows:
  name=row['operation'];d=defs[name];signature=row['typed_import'];need(name in p['exports'] and d['params']==signature['params']and d['returns']==signature['returns'] and len(d['body'])==1 and d['body'][0]['op']=='end','actual exported callable type differs')
  call=d['body'][0]['value'];need(call['op']=='call'and imp[call['target']]==signature and len(call['args'])==len(signature['params'])and {a['port']:a['value']for a in call['args']}=={k:{'op':'ref','id':k}for k in signature['params']},'actual wrapper does not preserve typed callable port mapping')
  if 'ordered_bind_ports'in row:need([a['port']for a in call['args']]==row['ordered_bind_ports'],'actual ordered C ABI wrapper ports differ')
  row['qualified_callable_DefID']=id+'@'+version+'::'+name
 std,mig=candidate(appobj,expected_source_sha256=H(can(appobj)),entry=entry,locked_bundle=bundle,source_origin_sha=H(can(b)))
 locked_direct_attempt=None
 if kind=='cpp':
  from direct_translation_candidate import mod
  from standard_locked_import import formation
  from library_lock import LibraryError
  direct=mod()
  try:
   ds,dp=formation(appobj,entry,lockobj,libdir,direct)
   locked_direct_attempt={'ok':True,'actual_locked_formation_source_sha256':direct.sha(ds),'actual_locked_provenance_sha256':direct.sha(dp),'business_accepted':False,'workspace_created':False}
   std=ds;mig['candidate_source_sha256']=direct.sha(ds)
  except (direct.Error,LibraryError)as e:
   locked_direct_attempt={'ok':False,'code':getattr(e,'code','E_LIBRARY_LOCK'),'error':str(e),'business_accepted':False,'workspace_created':False,'published':False}
 with tempfile.TemporaryDirectory(prefix='bind-standard-library-inspect-')as td:
  p=Path(td)/'source.json';p.write_bytes(can(std));q=subprocess.run([str(cli),'check','--standard','bind-0.1','--source',str(p)],capture_output=True,timeout=120);ck=json.loads(q.stdout)
 need(type(ck.get('ok'))is bool,'invalid actual standard preflight receipt')
 if ck['ok']:need(ck['program']['source_sha256']==mig['candidate_source_sha256']and ck['business_accepted']is False and ck['workspace_created']is False,'actual standard source receipt identity differs')
 return {'ok':True,'status':'foreign_binding_exact_inspected_not_granted','standard':'bind-0.1','normative_sha256':NORMATIVE_SHA,'language':kind,'foreign_abi':abi,'package':{'id':id,'version':version},'binding_manifest_raw_sha256':expected,'actual_local_artifact_pins':artifacts,'actual_package_lock':proof,'operations':rows,'candidate_source_sha256':mig['candidate_source_sha256'],'standard_preflight':ck,'actual_standard_locked_formation':locked_direct_attempt,'standard_executable_admitted':False,'business_accepted':False,'grants_authorized':False,'candidate_published':False,'authority':'read-only binding evidence; no loader, host grant, new semantics or workspace'}
def main():
 p=argparse.ArgumentParser();p.add_argument('--binding',type=Path,required=True);p.add_argument('--expect-binding-sha256',required=True);p.add_argument('--application',type=Path,required=True);p.add_argument('--entry',required=True);p.add_argument('--library-lock',type=Path,required=True);p.add_argument('--library-dir',type=Path,required=True);p.add_argument('--cpp-policy',type=Path,help='Exact separately provided reviewed C++ metadata policy; no grant');a=p.parse_args()
 try: r=verify(a.binding,a.expect_binding_sha256,a.application,a.entry,a.library_lock,a.library_dir,Path(__file__).resolve().parent/'bind',a.cpp_policy);print(can(r).decode());return 0
 except (ValueError,OSError,KeyError,TypeError,subprocess.TimeoutExpired)as e:print(can({'ok':False,'code':'E_BINDING','error':str(e),'grants_authorized':False,'candidate_published':False}).decode());return 1
if __name__=='__main__':raise SystemExit(main())
