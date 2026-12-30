"""Actual editable scalar C projection of the selected GCC source-set graph.

Separate from the executable hosted C target. The map is layout, identity,
representation and shape evidence only. All function bodies are parsed from
the current C through the existing reviewed width AST mapper, never restored
from any saved executable graph. Literal edits only in this narrow route.
"""
from __future__ import annotations
import copy,hashlib,importlib.util,json,os,re,subprocess,sys,tempfile
from pathlib import Path
import direct_translation_candidate as direct
from normalize_translation_candidate import NORMATIVE_SHA,Refusal
SC='bind-standard-editable-c-projection-v0.1'
ABI='lp64-signed-char'
I64={'kind':'int','bits':64,'signed':True}
PINS={'bind-c-width-bidir-next/bridge.py':'ad2e6ef9ccef71a519dd43cedcb33da322a736c2bfb176e5b5e8f69e66751f17',
'bind-c-width-bidir-next/c_integer_promotion.py':'b3d875927005af8d4a6f352834e2da7f5dd0249bd420a41278c9d1a92c2a159d',
'bind-c-width-bidir-next/bind_checked_width.h':'2fa94fa78cbd341fdffeb09f49e61e7499808a05023dea3ae7386b74c23d35fc',
'bind-selfhost-v2/experiments/c-bidir/bridge.py':'9e95d8192e807fac3a721426c2249bdc735a06b1fb1073e3c6ac690ca12d19bd',
'bind-c-gcc14-reachable-ssa-v114/derive_c.py':'188aae338de2b7265bf484c49e1468472b2eda069882a9c1facfef8d931441ef',
'bind-c-gcc14-reachable-ssa-v114/ssa_bridge.py':'7cdaf8a70375536dbe6cc2a965c2150c928bf6246db3e0e4759724b2592651b3'}
GCC=Path('/usr/bin/x86_64-linux-gnu-gcc-14')
CC1=Path('/usr/libexec/gcc/x86_64-linux-gnu/14/cc1')
GCC_SHA='a23ecab8ff08f09ad8c80602c2c5df7f49e09c25905cb8975902e101bf72635f'
CC1_SHA='02675980109a4a5496cddf67d5286de57942759edc830deaa525e36f9a2a0291'
def h(b):return hashlib.sha256(b).hexdigest()
class Reject(ValueError):pass
def req(ok,msg):
 if not ok:raise Reject(msg)
def canon(x):return direct.mod().canon(x)
def sha(x):return h(canon(x))
def verify(root):
 req(all((root/k).is_file()and h((root/k).read_bytes())==v for k,v in PINS.items()),'exact reviewed width AST/identity/helper/flatten components required')
 req(GCC.is_file()and CC1.is_file()and h(GCC.read_bytes())==GCC_SHA and h(CC1.read_bytes())==CC1_SHA,'exact official local GCC14 installation required')
def module(p,n):
 spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);sys.modules[n]=m;spec.loader.exec_module(m);return m
def deps(root):
 verify(root)
 bridge=module(root/'bind-c-width-bidir-next/bridge.py','_v115_width_ast')
 bridge.configure(root)
 p=root/'bind-c-gcc14-reachable-ssa-v114';sys.path.insert(0,str(p))
 try:
  derive=module(p/'derive_c.py','_v115_scalar_flatten')
  req(Path(sys.modules['ssa_bridge'].__file__).resolve()==(p/'ssa_bridge.py').resolve(),'exact selected SSA helper module identity')
 finally:sys.path.remove(str(p))
 return bridge,derive

def walk(x,path=()):
 if isinstance(x,list):
  for i,y in enumerate(x):yield from walk(y,path+(i,))
 elif isinstance(x,dict):
  yield path,x
  for k,y in x.items():yield from walk(y,path+(k,))
def at(x,path):
 req(isinstance(path,list)and len(path)<=256 and all((type(k)is int and k>=0)or isinstance(k,str)for k in path),'bounded representation path')
 for k in path:
  req((isinstance(x,list)and type(k)is int and k<len(x))or(isinstance(x,dict)and isinstance(k,str)and k in x),'representation path no longer identifies a node')
  x=x[k]
 req(isinstance(x,dict),'representation node expected');return x
def normalize(flat):
 g=copy.deepcopy(flat);rows=[]
 for path,x in walk(g):
  op=x.get('op')
  # Only the exact two legacy spellings needed by V114's state machine are
  # normalized. Other legacy numeric primitives remain explicit refusals.
  if op=='prim' and x.get('name')=='eq' and any(isinstance(y,dict)and y.get('op')=='const'and type(y.get('value'))is int for y in x.get('args',[])):
   req(set(x)=={'op','name','args'}and len(x['args'])==2,'exact legacy equality')
   rows.append({'path':list(path),'encoding':'legacy-i64-eq'});x['op']='int_compare';x['operator']=x.pop('name')
  elif op=='const' and type(x.get('value'))is int:
   req(set(x)=={'op','value'}and -(1<<63)<=x['value']<(1<<63),'exact legacy i64 constant')
   rows.append({'path':list(path),'encoding':'legacy-i64-const'});v=x['value'];x.clear();x.update(op='const_int',type=I64.copy(),bits_hex=format(v%(1<<64),'016x'))
 return g,rows
def denormalize(flat,rows):
 req(isinstance(rows,list)and len(rows)<=32768,'bounded representation-only map')
 g=copy.deepcopy(flat);seen=set()
 for r in rows:
  req(isinstance(r,dict)and set(r)=={'path','encoding'}and r['encoding']in ('legacy-i64-eq','legacy-i64-const'),'known legacy representation map row')
  x=at(g,r['path']);key=tuple(r['path']);req(key not in seen,'duplicate representation path');seen.add(key)
  if r['encoding']=='legacy-i64-eq':
   req(set(x)=={'op','operator','args'}and x['op']=='int_compare'and x['operator']=='eq'and len(x['args'])==2,'legacy equality changed shape')
   x['op']='prim';x['name']=x.pop('operator')
  else:
   req(set(x)=={'op','type','bits_hex'}and x['op']=='const_int'and x['type']==I64 and isinstance(x['bits_hex'],str)and re.fullmatch('[0-9a-f]{16}',x['bits_hex']),'legacy scalar shape differs')
   n=int(x['bits_hex'],16);v=n-(1<<64)if n>=1<<63 else n;x.clear();x.update(op='const',value=v)
 return g
def shape(flat):
 # Legacy constants used as CFG state labels and all other expression/control
 # structure remain locked by digest; explicitly typed scalar literal bits only
 # may be edited. No original literal values are stored in this metadata.
 g=copy.deepcopy(flat)
 for _,x in walk(g):
  if x.get('op')=='const_int':x['bits_hex']='<editable-same-type-literal>'
 return sha(g)
def layout(w):
 req(w['types']=={} and w['role_scope']==[],'ordinary pure scalar project only')
 out=[]
 for p in w['packages']:
  req(set(p)=={'id','version','exports','defs'},'package-level definitions only, no module/library envelope dropped')
  out.append({'id':p['id'],'version':p['version'],'exports':copy.deepcopy(p['exports']),'definitions':sorted(p['defs'])})
 return {'entry':copy.deepcopy(w['entry']),'packages':out}
def unflatten(flat,l):
 req(isinstance(l,dict)and set(l)=={'entry','packages'} and isinstance(l['packages'],list),'exact projected package layout')
 d=direct.mod();owner={};packages=[]
 for p in l['packages']:
  req(isinstance(p,dict)and set(p)=={'id','version','exports','definitions'},'exact package identity-only layout')
  definitions={}
  for n in p['definitions']:
   f=p['id']+'@'+p['version']+'::'+n;req(f in flat['defs']and f not in owner,'exact stable definition coverage');owner[f]=True
   x=copy.deepcopy(flat['defs'][f])
   for _,node in walk(x):
    if node.get('op')=='call':
     dst=node.get('target');req(isinstance(dst,str)and dst in flat['defs'],'actual parsed static target must be exact original definition')
     node['target']=d.wire_target(f,dst)
   definitions[n]=x
  packages.append({'id':p['id'],'version':p['version'],'exports':copy.deepcopy(p['exports']),'defs':definitions})
 req(set(owner)==set(flat['defs']),'all original definitions regenerated from C')
 e=l['entry'];req(flat['entry']==e['package']+'@'+e['version']+'::'+e['def'],'exact original entry identity')
 return {'schema':'bind-standard-bundle-v0.1','entry':copy.deepcopy(e),'packages':packages,'types':{},'role_scope':[]}

def gcc_syntax(text,helper):
 # Existing width AST bridge has already admitted the precise source grammar,
 # directives and helper ABI. This is fresh compiler syntax/ABI validation only.
 with tempfile.TemporaryDirectory(prefix='bind-editable-c-')as td:
  t=Path(td);(t/'program.c').write_bytes(text);(t/'bind_checked_width.h').write_bytes(helper)
  env={'PATH':'/usr/bin:/bin','HOME':str(t),'TMPDIR':str(t),'LC_ALL':'C','LANG':'C'}
  cmd=[str(GCC),'-std=gnu11','-fsyntax-only','-fsigned-char',str(t/'program.c')]
  r=subprocess.run(cmd,cwd=t,env=env,capture_output=True,timeout=30)
  req(r.returncode==0,'actual official GCC syntax/ABI refused current C: '+r.stderr.decode(errors='replace')[-400:])
  return {'actual_gcc14_syntax_ok':True,'gcc_sha256':GCC_SHA,'cc1_sha256':CC1_SHA,'executed_c':False}
def mapping_check(m):
 req(isinstance(m,dict)and set(m)=={'schema','standard','normative_sha256','source_sha256','projection_raw_sha256','layout','registry','labels','legacy_representations','shape_sha256','width_map','helper_sha256','components'} and m['schema']==SC and m['standard']=='bind-0.1' and m['normative_sha256']==NORMATIVE_SHA and m['helper_sha256']==PINS['bind-c-width-bidir-next/bind_checked_width.h'] and m['components']==PINS,'exact editable C projection metadata')
 req(all(isinstance(m[k],str)and re.fullmatch('[0-9a-f]{64}',m[k])for k in ('source_sha256','projection_raw_sha256','shape_sha256')),'exact projection hashes')
def parse_projection(text,m,bridge,helper):
 mapping_check(m);req(h(helper)==m['helper_sha256'],'exact reviewed width helper bytes required')
 # The only body authority at this point is actual current C text.
 try:parsed,wm,notes=bridge.import_c(text.decode('utf-8'),ABI,m['width_map'])
 except bridge.BridgeError as e:raise Reject('actual width AST rejected current C: '+str(e))from e
 original=denormalize(parsed,m['legacy_representations'])
 req(shape(original)==m['shape_sha256'],'editable projection permits typed literal changes only; structure/legacy encoding/identity changed')
 w=unflatten(original,m['layout']);d=direct.mod()
 source=d.direct_from_wire(w,m['registry'],m['labels'],{})
 ww,rr,ll=d.wire_from_direct(source);req(canon(ww)==canon(w) and canon(rr)==canon(m['registry']) and canon(ll)==canon(m['labels']),'exact restored graph/registry inverse differs')
 if h(text)==m['projection_raw_sha256']:req(sha(source)==m['source_sha256'],'unchanged actual C projection does not regenerate exact original authority')
 return source,wm,notes
def export_projection(source,root,bridge,derive,helper):
 w,r,l=direct.decode(source)
 req(source.get('retired_fields')=={},'role fields outside editable scalar projection')
 transport=direct.checked_transport_for_target(source)
 qualified,_=direct.qualify_target_transport(transport);flat=derive.convert(qualified)
 normalized,enc=normalize(flat)
 try:text,wm=bridge.export_c(normalized,ABI)
 except bridge.BridgeError as e:raise Reject('actual width AST export refused: '+str(e))from e
 b=text.encode('utf-8')
 m={'schema':SC,'standard':'bind-0.1','normative_sha256':NORMATIVE_SHA,'source_sha256':sha(source),'projection_raw_sha256':h(b),'layout':layout(w),'registry':r,'labels':l,'legacy_representations':enc,'shape_sha256':shape(flat),'width_map':wm,'helper_sha256':h(helper),'components':PINS}
 actual,_,_=parse_projection(b,m,bridge,helper)
 req(canon(actual)==canon(source),'actual AST-generated entire canonical source differs')
 return b,m

def invoke(a,*,root,bounded,need,canon,parse,preflight,publish_files):
 try:
  req(a.source_abi==ABI and a.source_dialect=='gnu11','exact GNU C11 signed-char LP64')
  req(not any(getattr(a,k,None)for k in ('standard_base_source','identity_map','target_package','target_version','entry','cpp_namespace','cpp_entry_symbol','java_namespace','java_entry_name','java_entry_descriptor','java_managed_selection','c_callback_namespace','c_struct_namespace')),'no alternate authority/entry/identity override')
  bridge,derive=deps(root);helper=(root/'bind-c-width-bidir-next/bind_checked_width.h').read_bytes()
  raw=bounded(a.source);req(a.expect_input_sha256 is None or a.expect_input_sha256==h(raw),'exact raw input pin differs')
  req(a.source.is_file() and not a.source.is_symlink(),'regular projection input required')
  out=a.output.absolute();req(out.parent.is_dir() and not os.path.lexists(out),'new output only')
  with tempfile.TemporaryDirectory(prefix='bind-editable-standard-')as td:
   w=Path(td)
   if a.from_language=='bind' and a.to_language=='c':
    req(not a.map and not a.expect_map_sha256,'current canonical graph, no prior map for export')
    source=parse(raw);ck=preflight(a.source.absolute(),source,parse,canon,need,root)
    if not ck['ok']:return ck,1
    b,m=export_projection(source,root,bridge,derive,helper)
    official=gcc_syntax(b,helper)
    fresh,_,_=parse_projection(b,m,bridge,helper);q=w/'reimport.json';q.write_bytes(canon(fresh));ck2=preflight(q,fresh,parse,canon,need,root)
    req(ck2.get('ok') and ck2['core']['checked_ir_sha256']==ck['core']['checked_ir_sha256'] and canon(fresh)==canon(source),'actual independent standard AST reimport differs')
    rec={'schema':SC,'status':'editable_c_projection_exact_actual_ast_reimport','standard_preflight':ck,'actual_reimport_check':ck2,'actual_gcc':official,'source_unchanged':True,'projection_map_sha256':h(canon(m)),'business_accepted':False,'workspace_created':False,'authority':'derived editable C text plus identity metadata only'}
    files=[(out/'program.c',b),(out/'bind_checked_width.h',helper),(out/'projection-map.json',canon(m)+b'\n'),(out/'projection-receipt.json',canon(rec)+b'\n')]
    verify(root);req(bounded(a.source)==raw,'canonical source changed')
    out.mkdir(mode=0o700)
    try:publish_files(files)
    except BaseException:
     try:out.rmdir()
     except OSError:pass
     raise
    return {'ok':True,'published':True,'status':rec['status'],'program':ck['program'],'checked_ir_sha256':ck['core']['checked_ir_sha256'],'identity_map_sha256':rec['projection_map_sha256'],'actual_ast_reimport_exact':True,'business_accepted':False,'workspace_created':False,'artifacts':[{'path':str(p),'sha256':h(v)}for p,v in files]},0
   req(a.from_language=='c' and a.to_language=='bind' and a.map and a.map.is_file()and not a.map.is_symlink() and a.expect_map_sha256,'editable C import requires explicit exact prior representation/identity map')
   mr=bounded(a.map);m=parse(mr);req(h(canon(m))==a.expect_map_sha256,'exact prior map SHA differs')
   hp=a.source.absolute().parent/'bind_checked_width.h';req(hp.is_file()and not hp.is_symlink()and bounded(hp)==helper,'exact reviewed adjacent helper required')
   source,wm,notes=parse_projection(raw,m,bridge,helper);official=gcc_syntax(raw,helper)
   q=w/'candidate.json';q.write_bytes(canon(source));ck=preflight(q,source,parse,canon,need,root)
   if not ck['ok']:return ck,1
   nextmap={**m,'source_sha256':h(canon(source)),'projection_raw_sha256':h(raw),'width_map':wm}
   rec={'schema':SC,'status':'actual_edited_c_ast_standard_candidate','original_source_sha256':m['source_sha256'],'source_changed':nextmap['source_sha256']!=m['source_sha256'],'actual_gcc':official,'actual_AST_parser_notes':notes,'standard_preflight':ck,'old_map_sha256':a.expect_map_sha256,'new_map_sha256':h(canon(nextmap)),'business_accepted':False,'workspace_created':False,'authority':'current C AST candidate only; no project commit'}
   mp=Path(str(out)+'.projection-map.json');rp=Path(str(out)+'.projection-receipt.json');req(not any(os.path.lexists(p)for p in (mp,rp)),'new projection artifacts only')
   files=[(out,canon(source)+b'\n'),(mp,canon(nextmap)+b'\n'),(rp,canon(rec)+b'\n')]
   verify(root);req(bounded(a.source)==raw and bounded(a.map)==mr and bounded(hp)==helper,'actual projection source/map/helper changed')
   publish_files(files)
   return {'ok':True,'published':True,'status':rec['status'],'program':ck['program'],'checked_ir_sha256':ck['core']['checked_ir_sha256'],'source_changed':rec['source_changed'],'identity_map_sha256':rec['new_map_sha256'],'business_accepted':False,'workspace_created':False,'artifacts':[{'path':str(p),'sha256':h(v)}for p,v in files]},0
 except (Reject,Refusal,ValueError,KeyError,TypeError,OSError,subprocess.TimeoutExpired)as e:
  return {'ok':False,'code':'E_EDITABLE_C_PROJECTION','error':str(e),'published':False},1
