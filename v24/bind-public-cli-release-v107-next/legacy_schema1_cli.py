"""Explicit historical pure schema1 compatibility; no strict-source migration.

The historical pinned compiler produces the derived transport, and the current
pinned independent loader checks it. No authority store, implicit fallback,
host grants, runtime mode selection, native codegen or source rewriting.
"""
import hashlib,json,os,re,stat,subprocess,tempfile
from pathlib import Path
PROFILE='legacy-pure-schema1-explicit-v1'
OLD='bind-native-v19-gc-resource-runtime-kit/shared/bind-core'
OLD_SHA='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
CURRENT='bind-v37-flow-fix/bind-core-flow-fix'
CURRENT_SHA='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
MAX=16*1024*1024
OUT_MAX=64*1024*1024
HASH=re.compile(r'[0-9a-f]{64}\Z')
SCALARS={'any','unit','i64','bool','text'}
# Historical ordinary pure data operations only. Not arbitrary schema1
# native/SDK/closure/resource/scheduler support.
OPS={'const','load','bind','unbind','dup','pop','list','record','prim','call','jump','jump_false','end'}
PRIMS={'add','sub','mul','div','mod','lt','le','gt','ge','eq','ne','and','or','not','select',
       'len','get','append','remove','put','drop_key','keys','has','slice','concat','is_list',
       'is_record','is_i64','is_bool','is_text','is_unit','i64_text','text_i64','text_bytes',
       'bytes_text','json_text','text_json','join_text'}
def register(subs):
 q=subs.add_parser('import-legacy-schema1',help='explicitly verify exact historical pure schema1 source/wire pins; no strict source admission')
 q.add_argument('--source',type=Path,required=True);q.add_argument('--source-sha256',required=True,help='trusted exact raw historical source bytes')
 q.add_argument('--expected-wire-sha256',required=True,help='known historical canonical checked wire SHA; no guessing')
 q.add_argument('--output',type=Path,required=True);q.add_argument('--receipt',type=Path,help='new receipt file (default OUTPUT.receipt.json)')
 r=subs.add_parser('run-legacy-schema1',help='run explicitly pinned historical pure schema1 checked wire on current core')
 r.add_argument('--ir',type=Path,required=True);r.add_argument('--ir-sha256',required=True)
 r.add_argument('--source',type=Path,required=True,help='exact historical originating source, rechecked to prevent loose wire-only admission')
 r.add_argument('--source-sha256',required=True)
 r.add_argument('--entry',help='exact historical wire definition ID')
 a=r.add_mutually_exclusive_group();a.add_argument('--args');a.add_argument('--args-file',type=Path)
 r.add_argument('--budget',type=int,default=1000000);r.add_argument('--max-frames',type=int)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(path,need):
 fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK|os.O_NOFOLLOW)
 try:
  st=os.fstat(fd);need(stat.S_ISREG(st.st_mode) and st.st_size<=MAX,'E_RESOURCE','expected bounded regular legacy file (no symlinks)')
  with os.fdopen(fd,'rb',closefd=False) as f:b=f.read(MAX+1)
  need(len(b)<=MAX,'E_RESOURCE','legacy file exceeds 16 MiB');return b
 finally:os.close(fd)
def pinned(root,relative,digest,need):
 p=root/relative
 need(p.resolve().is_relative_to(root.resolve()) and p.is_file() and sha(p.read_bytes())==digest,'E_ENGINE','exact historical/current component differs: '+relative)
 return p
def valid_sha(s,need):
 need(isinstance(s,str) and HASH.fullmatch(s) is not None,'E_PIN','expected lowercase SHA256')
def type_scope(t,depth=0):
 if depth>128:return False
 if isinstance(t,str):return t in SCALARS
 if not isinstance(t,dict) or len(t)!=1:return False
 if 'list' in t:return type_scope(t['list'],depth+1)
 if 'record' in t:return isinstance(t['record'],dict) and all(isinstance(k,str) and k and type_scope(v,depth+1)for k,v in t['record'].items())
 return False
def scope(ir,need):
 # Projection only. This does not reject/accept the actual transport on
 # behalf of the current independent loader.
 need(isinstance(ir,dict) and type(ir.get('schema')) is int and ir['schema']==1 and ir.get('imports')==[] and isinstance(ir.get('functions'),list),
      'E_TARGET_UNSUPPORTED','legacy compatibility admits only pure ordinary schema1 with zero foreign imports')
 for f in ir['functions']:
  need(isinstance(f,dict) and f.get('effect_mask')==0 and f.get('may_pause') is False and f.get('requires_atomic') is False and f.get('type_params')==[] and f.get('exits')==['value'] and
       type_scope(f.get('returns')) and isinstance(f.get('ports'),list) and all(isinstance(p,dict) and type_scope(p.get('type'))for p in f['ports']),
       'E_TARGET_UNSUPPORTED','legacy compatibility excludes protected types, resource/closure effects, multi-exit or scheduler: '+str(f.get('id') if isinstance(f,dict) else '<invalid>'))
  need(isinstance(f.get('code'),list),'E_INPUT','legacy function code list required')
  for row in f['code']:
   need(isinstance(row,dict) and row.get('op') in OPS and (row.get('op')!='prim' or row.get('primitive') in PRIMS),
        'E_TARGET_UNSUPPORTED','legacy compatibility only ordinary pure data code')
def legacy_shape_boundary(source,diagnostic,need):
 # The historical lane is not a catch-all for strict errors. An ordinary
 # strict rejection is accepted only for an explicit direct record-shape
 # transformation of an inferred local in an all-Any dynamic function.
 # No source rewriting, no change to the strict checker.
 need(diagnostic.get('code')=='E_TYPE','E_TYPE','strict source failure is not a legacy record shape boundary')
 path=diagnostic.get('path','')
 need(isinstance(path,str) and path.startswith('$/defs/'),'E_TYPE','strict diagnostic has no ordinary definition path')
 parts=[x.replace('~1','/').replace('~0','~') for x in path.split('/')[2:]]
 need(len(parts)>=3 and parts[1]=='body','E_TYPE','strict failure is not at an ordinary bind statement')
 identity=parts[0];definition=None
 need(isinstance(source,dict),'E_TYPE','legacy source must be ordinary object')
 if source.get('schema')==1:definition=source.get('defs',{}).get(identity)
 elif source.get('schema')=='bind-bundle-v1':
  for pkg in source.get('packages',[]):
   prefix=str(pkg.get('id'))+'@'+str(pkg.get('version'))+'::'
   if not identity.startswith(prefix):continue
   key=identity[len(prefix):]
   candidates=[pkg.get('defs',{})]+[m.get('defs',{}) for m in pkg.get('modules',{}).values()]
   matches=[d[key]for d in candidates if key in d]
   if len(matches)==1:definition=matches[0]
 need(isinstance(definition,dict) and definition.get('returns')=='any' and isinstance(definition.get('params'),dict) and
      all(t=='any'for t in definition['params'].values()) and not definition.get('type_params') and 'exits' not in definition,
      'E_TYPE','legacy record shape boundary must have an explicitly all-Any ordinary signature')
 node=definition
 try:
  for step in parts[1:]:node=node[int(step)] if isinstance(node,list) else node[step]
 except (KeyError,ValueError,IndexError,TypeError):
  need(False,'E_TYPE','strict diagnostic cannot resolve to historical source statement')
 need(isinstance(node,dict) and node.get('op')=='bind' and isinstance(node.get('target'),str) and node['target'] not in definition['params'],
      'E_TYPE','legacy record shape boundary is not an inferred local rebind')
 value=node.get('value');need(isinstance(value,dict) and value.get('op')=='prim' and value.get('name') in ('put','drop_key'),
      'E_TYPE','legacy dynamic shape boundary requires explicit put/drop_key')
 args=value.get('args');need(isinstance(args,list) and len(args)==(3 if value['name']=='put' else 2) and
      args[0]=={'op':'ref','id':node['target']} and isinstance(args[1],dict) and args[1].get('op')=='const' and isinstance(args[1].get('value'),str) and args[1]['value'],
      'E_TYPE','legacy shape operation must transform same local with exact key')
 # The actual checked diagnostic must describe exactly one field insertion
 # or removal, not a changed role, generic, typed-exit or arbitrary type.
 text=diagnostic.get('message','');need(isinstance(text,str) and text.startswith('expected '),'E_TYPE','missing exact record diagnostic')
 try:
  dec=json.JSONDecoder();old,n=dec.raw_decode(text[len('expected '):]);tail=text[len('expected ')+n:]
  if not tail.startswith(', got '):raise ValueError('diagnostic')
  new,n2=dec.raw_decode(tail[len(', got '):])
  if tail[len(', got ')+n2:]:raise ValueError('diagnostic tail')
 except (ValueError,TypeError):need(False,'E_TYPE','strict diagnostic is not the expected pair of record descriptors')
 need(type_scope(old) and type_scope(new) and isinstance(old,dict) and 'record'in old and isinstance(new,dict) and 'record'in new,
      'E_TYPE','legacy shape boundary requires ordinary non-protected record descriptors')
 before,after=old['record'],new['record'];key=args[1]['value']
 if value['name']=='put':
  valid=key not in before and key in after and {k:v for k,v in after.items()if k!=key}==before
 else:
  valid=key in before and key not in after and {k:v for k,v in before.items()if k!=key}==after
 need(valid,'E_TYPE','legacy boundary must be exactly one known field addition/removal; no field/type mismatch laundering')
 return {'kind':'inferred_local_shape_change_to_dynamic_legacy_value','definition':identity,'path':path,'local':node['target'],'operation':value['name'],'key':key,'before':old,'after':new,'warning':'historical source semantics only; not proof of current strict typing for remaining source'}
def process(argv,parse,need):
 try:r=subprocess.run(list(map(str,argv)),capture_output=True,timeout=120,env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C','TZ':'UTC'})
 except subprocess.TimeoutExpired:
  need(False,'E_TIMEOUT','legacy compiler or independent checker timed out')
 need(len(r.stdout)<=OUT_MAX and len(r.stderr)<=OUT_MAX,'E_RESOURCE','legacy compiler/checker output bound')
 try:d=parse(r.stdout)
 except (ValueError,UnicodeError):
  need(False,'E_ENGINE','historical compiler/current checker returned invalid JSON')
 need(isinstance(d,dict),'E_ENGINE','legacy compiler/checker receipt is not object')
 return d,r.returncode
def check_current(current,wire,digest,entry,parse,need):
 cmd=[current,'check-ir',wire,'--expect-ir-sha',digest]
 if entry:cmd+=['--entry',entry]
 d,rc=process(cmd,parse,need)
 need(rc==0 and d.get('ok') is True and d.get('independent_transport_verified') is True and
      d.get('checked_ir_raw_sha256')==digest and d.get('checked_ir_sha256')==digest and d.get('input_schema')==1 and
      d.get('effect_mask')==0,'E_IR','current independent loader did not verify exact pure historical wire: '+str(d.get('message',d.get('code'))))
 return d
def historical_transport(root,current,source,source_sha,wire_sha,work,parse,canon,need):
 valid_sha(source_sha,need);valid_sha(wire_sha,need)
 old=pinned(root,OLD,OLD_SHA,need)
 raw=read(source,need);need(sha(raw)==source_sha,'E_PIN','historical source raw SHA differs')
 src=work/'source.json';src.write_bytes(raw)
 strict,strict_rc=process([current,'translate',src],parse,need)
 boundary=None if strict_rc==0 and strict.get('ok') is True else legacy_shape_boundary(parse(raw),strict,need)
 historical,rc=process([old,'translate',src],parse,need)
 need(rc==0 and historical.get('ok') is True and historical.get('checked_ir_serializable') is True and historical.get('independent_transport_verified') is True and
      historical.get('input_raw_sha256')==source_sha,'E_INPUT','historical source did not translate with exact pinned compiler: '+str(historical.get('message',historical.get('code'))))
 ir=historical.get('ir');scope(ir,need);data=canon(ir);digest=sha(data)
 need(len(data)<=MAX and digest==wire_sha and historical.get('checked_ir_sha256')==digest,
      'E_PIN','historical canonical wire differs from caller historical pin')
 return data,ir,historical,{'ok':strict_rc==0 and strict.get('ok')is True,'code':strict.get('code'),'message':strict.get('message'),'path':strict.get('path')},boundary
def invoke(args,root,parse,canon,publish_files,need):
 current=pinned(root,CURRENT,CURRENT_SHA,need)
 meta={'id':PROFILE,'historical_source_semantics':True,'strict_current_source_admission':False,'workspace_authority':'none','host_grants':[],'native_codegen':False,'current_core_sha256':CURRENT_SHA}
 with tempfile.TemporaryDirectory(prefix='bind-legacy-schema1-')as td:
  work=Path(td);wire=work/'wire.json'
  if args.command=='import-legacy-schema1':
   data,ir,historical,strict,boundary=historical_transport(root,current,args.source,args.source_sha256,args.expected_wire_sha256,work,parse,canon,need)
   digest=sha(data)
   wire.write_bytes(data)
   checked=check_current(current,wire,digest,None,parse,need)
   result={'ok':True,'profile':meta,'source_raw_sha256':args.source_sha256,'historical_source_sha256':historical.get('source_sha256'),
           'historical_core_sha256':OLD_SHA,'historical_checked_ir_sha256':digest,'checked_ir_raw_sha256':digest,
           'checked_ir_bytes':len(data),'functions':len(ir['functions']),'current_independent_check':checked,
           'strict_current_source':strict,
           'legacy_shape_boundary':boundary,
           'output':str(args.output),'receipt':str(args.receipt or Path(str(args.output)+'.receipt.json'))}
   # Immutable derived files, no store update or source migration. Existing
   # publisher never overwrites an existing destination.
   receipt=args.receipt or Path(str(args.output)+'.receipt.json')
   need(args.output.absolute()!=receipt.absolute(),'E_OUTPUT','wire and receipt must have different paths')
   publish_files([(args.output,data),(receipt,canon(result)+b'\n')]);return result,0
  valid_sha(args.ir_sha256,need);raw=read(args.ir,need);need(sha(raw)==args.ir_sha256,'E_PIN','legacy wire raw SHA differs')
  ir=parse(raw);scope(ir,need);need(canon(ir)==raw,'E_PIN','legacy wire must be exact canonical transport bytes')
  data,_,historical,strict,boundary=historical_transport(root,current,args.source,args.source_sha256,args.ir_sha256,work,parse,canon,need)
  need(data==raw,'E_PIN','legacy wire differs from historical originating source')
  wire.write_bytes(raw);checked=check_current(current,wire,args.ir_sha256,args.entry,parse,need)
  need(type(args.budget)is int and 1<=args.budget<=100000000,'E_INPUT','legacy run budget must be 1..100000000')
  cmd=[current,'run-ir',wire,'--expect-ir-sha',args.ir_sha256,'--budget',str(args.budget)]
  if args.entry:cmd+=['--entry',args.entry]
  if args.max_frames is not None:
   need(1<=args.max_frames<=65536,'E_INPUT','invalid max frames');cmd+=['--max-frames',str(args.max_frames)]
  if args.args_file:
   a=read(args.args_file,need);parse(a);a_path=work/'args.json';a_path.write_bytes(a);cmd+=['--args-file',a_path]
  elif args.args is not None:
   parse(args.args);need(len(args.args.encode())<=MAX,'E_RESOURCE','args bound');a_path=work/'args.json';a_path.write_text(args.args);cmd+=['--args-file',a_path]
  result,rc=process(cmd,parse,need)
  need(result.get('checked_ir_sha256')==args.ir_sha256 and result.get('checked_ir_raw_sha256')==args.ir_sha256 and result.get('independent_transport_verified') is True,
       'E_IR','current run did not retain independent historical transport identity')
  return {'ok':rc==0 and result.get('ok')is True,'profile':meta,'core':result,'current_independent_check':checked,'checked_ir_sha256':args.ir_sha256,'source_raw_sha256':args.source_sha256,'historical_core_sha256':OLD_SHA,'strict_current_source':strict,'legacy_shape_boundary':boundary,**({'code':result.get('code'),'error':result.get('message')}if rc else {})},rc
