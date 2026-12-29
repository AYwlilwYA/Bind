"""Existing trusted C++ libclang resource binding -> common read-only ABI receipt.
No provider execution, grants, arbitrary library loading or new language rules.
"""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
H=lambda v:hashlib.sha256(v).hexdigest()
PINS={'clang_meta.py':'48e73315a01c91d9784a01d1e4214d7207b354f3157f8e45c3052858d41a4697','generate.py':'d5e52096fe148534dcd6dd658b87613bfe9c7a8cb3b3ead5558dc7b2db46d614','metadata/bind_c_abi.h':'27166496c4e894fa9acd13a2fc02a0b45c3b3d324f48b082b6db2d5e73cb0704'}
CORE='13b72ba959568bf030c5326ee8fcf4bf116b6e06956867f276ebf6f890813da8'
def need(c,msg):
 if not c:raise ValueError(msg)
def pinned(path,h):
 p=Path(path);need(p.is_file()and H(p.read_bytes())==h,'exact installed reviewed artifact differs: '+str(p));return p
def recheck(binding,b,policy,libdir):
 here=Path(__file__).resolve().parent;root=here.parent;comp=root/'bind-cpp-library-standard-v54'
 need(policy is not None and Path(policy).is_file()and not Path(policy).is_symlink(),'explicit independently reviewed C++ policy file required')
 pr=Path(policy).read_bytes();need(H(pr)==b['policy_sha256'],'C++ policy raw pin differs')
 p=json.loads(pr)
 need(p['package']=='Bind.Cpp.Objects'and p['version']=='14-abi1'and p['abi']=='linux-amd64-libstdcxx14-cxx11-abi1'and p['default_grants']==[]and p['effect']=='external'and b['default_grants']==[],'exact reviewed C++ declaration policy, no self-grant')
 need(b.get('actual_libclang_ast_parse')is True and b.get('actual_cpp_machine_build')is False and b.get('actual_bind_vm_registration')is False,'expected existing metadata-only declaration contract')
 def verify_tools():
  for n,h in PINS.items():pinned(comp/n,h)
 verify_tools()
 # Exact trusted generator owns official libclang parse and refuses arbitrary
 # class/type/overload/borrow shapes. Snapshot the explicit policy bytes.
 with tempfile.TemporaryDirectory(prefix='bind-compat-cpp-abi-')as td:
  w=Path(td);pol=w/'policy.json';pol.write_bytes(pr);out=w/'generated'
  z=subprocess.run([sys.executable,str(comp/'generate.py'),str(pol),str(out)],capture_output=True,timeout=120)
  need(z.returncode==0,'actual pinned libclang declaration/generator refused: '+z.stderr.decode(errors='replace')[-450:])
  need((out/'binding.json').read_bytes()==Path(binding).read_bytes(),'actual regenerated libclang ABI manifest differs')
  package=p['package']+'@'+p['version']+'.json';need((out/package).read_bytes()==(Path(libdir)/package).read_bytes(),'actual regenerated ordinary package differs from installed locked library')
  files={f.name:H(f.read_bytes())for f in out.iterdir()if f.is_file()}
 verify_tools();need(Path(policy).read_bytes()==pr and H(Path(binding).read_bytes())==files['binding.json'],'reviewed policy/manifest changed during real recheck')
 stdlib=b['stdlib'];libclang=b['libclang']
 artifacts={'libclang':{'actual_path':str(pinned(libclang['path'],libclang['sha256'])),'sha256':libclang['sha256']},'libstdc++':{'actual_path':str(pinned(stdlib['libstdcxx_path'],stdlib['libstdcxx_sha256'])),'sha256':stdlib['libstdcxx_sha256']},'g++':{'actual_path':str(pinned('/usr/bin/x86_64-linux-gnu-g++-14',stdlib['gpp_driver_sha256'])),'sha256':stdlib['gpp_driver_sha256']},'actual_regenerated_files':files,'actual_header_closure_count':len(b['actual_header_pins']),'actual_selected_declaration_count':len(b['actual_public_methods']),'actual_regeneration_stdout_sha256':H(z.stdout)}
 core=root/'bind-cpp-objects-runtime-kit/shared/bind-core'
 artifacts['existing_separate_source_only_runtime']={'actual_path':str(pinned(core,CORE)),'sha256':CORE,'executed_by_inspector':False,'native_or_standard_host_admission_claimed':False}
 rows=[];grant_by={v:k for k,v in b['grant_table'].items()};need(len(grant_by)==len(b['grant_table'])==len(b['operations']),'unique operation/grant mapping')
 for op in b['operations']:
  name=op['id'];res=p['resources'][op['class_index']];alias=res['alias']
  need(op['resource'] in ('Cpp.String','Cpp.ByteVector')and set(op['port_order'])==set(op['params'])and len(op['port_order'])==len(op['params']),'exact physical bridge port order and reviewed resource')
  extra={}
  if op['kind'] in ('open','close'):
   key=('ctor_'if op['kind']=='open'else'dtor_')+alias;need(name==res[op['kind']],'exact reviewed lifetime operation')
   actual=b['actual_public_methods'][key];need(actual['kind']==('CXXConstructor'if op['kind']=='open'else'CXXDestructor'),'actual compiler lifetime declaration')
   extra={'lifetime_policy':'opaque typed resource constructor/destructor; no raw address is a Bind value'}
  else:
   need(op['kind']=='method','ordinary reviewed C++ operation required')
   key='pick_'+alias+'_'+op['method'];actual=b['actual_public_methods'][key];mapped=b['generated_adapter_actual_selections'][key]
   need(actual['usr']==mapped['usr']and actual['type']['canonical']==mapped['type']['canonical']and actual['owner_usr']==mapped['owner_usr']and actual['mangling']==mapped['mangling'],'actual generated adapter selected wrong method ABI')
   # Pointer + explicit length derives from same verified input port in the
   # existing generator policy. A copied output span uses same owner const
   # size; no borrowed C++ pointer/reference is exposed as raw Bind value.
   extra={'result_projection':op['result'],'growth':op['growth'],'foreign_argument_mapping':op['arguments']}
   if op['result']=='copy_span':
    x=b['actual_public_methods']['pick_'+alias+'_size'];need(x['owner_usr']==actual['owner_usr']and x['const'],'exact same-owner copied span size operation')
    extra['same_owner_size_declaration']=x
  sig={'abi':'bind-c-v1','package':p['package'],'version':p['version'],'operation':name,'params':op['params'],'returns':op['returns']}
  rows.append({'operation':name,'symbol':{'mangling':actual['mangling'],'usr':actual['usr'],'owner_usr':actual['owner_usr']},'foreign_abi':actual,'typed_import':sig,'port_mapping':op['port_order'],'ordered_bind_ports':op['port_order'],'resource':op['resource'],'effect':'external','required_grant':grant_by[name],**extra})
 return p['package'],p['version'],p['abi'],artifacts,rows
