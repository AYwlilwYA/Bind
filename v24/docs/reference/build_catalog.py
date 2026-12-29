"""Generate the machine-readable reference from exact released definitions.
No external imports/network, no execution of source packages.
"""
from pathlib import Path
import argparse,hashlib,json,re
ap=argparse.ArgumentParser();ap.add_argument('--release',required=True,type=Path);ap.add_argument('--output',required=True,type=Path);a=ap.parse_args();root=a.release.resolve();out=a.output
canon=lambda x:json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
sha=lambda x:hashlib.sha256(x).hexdigest()
source='bind-v26-invariant-join/src/frontend.cpp';loader='bind-v26-invariant-join/src/load_v5.cpp'
S=(root/source).read_text();assert sha((root/source).read_bytes())=='2f9e48f8f4894135b7e587787e22e4e9cac0c16482165efae4a43982e3148569'
registry=S[S.index('const auto& signatures()'):S.index('struct Lower')]
entries=re.findall(r'\{"([^"]+)",\{Prim::(\w+),',registry)
# Every entry has a concrete contract, not an inferred description from its name.
# signature notation uses T/A as metavariables; JSON syntax keys below are exact.
P={
'Add':('i64,i64 -> i64','checked signed addition','E_OVERFLOW',[],True),
'Sub':('i64,i64 -> i64','checked signed subtraction','E_OVERFLOW',[],True),
'Mul':('i64,i64 -> i64','checked signed multiplication','E_OVERFLOW',[],True),
'Div':('i64,i64 -> i64','integer division toward zero, checked','E_DIV_ZERO E_OVERFLOW',[],True),
'Mod':('i64,i64 -> i64','signed integer remainder, checked','E_DIV_ZERO',[],True),
'Lt':('i64,i64 -> bool','less than','',[],False),'Le':('i64,i64 -> bool','less or equal','',[],False),'Gt':('i64,i64 -> bool','greater than','',[],False),'Ge':('i64,i64 -> bool','greater or equal','',[],False),
'Eq':('compatible values -> bool','value equality; known incompatible types reject','',[],False),'Ne':('compatible values -> bool','value inequality; known incompatible types reject','',[],False),
'And':('bool,bool -> bool','short circuit; RHS only when left=true','',[],False),'Or':('bool,bool -> bool','short circuit; RHS only when left=false','',[],False),
'Not':('bool -> bool','negation','',[],False),'Select':('bool,T,T -> T','evaluate all three ordered operands before selecting; not lazy if','',[],False),
'Len':('list<T>|record|Map<T>|text -> i64','count elements/fields or Unicode scalar values, not UTF8 bytes','',[],False),
'Get':('list<T>,i64 -> T; record,text -> field type when literal known; Map<T>,text -> T','read existing index/key; list index zero based','E_BOUNDS E_REF',[],True),
'Append':('list<T>,T -> list<T>','immutable append; complete element witness preserved','E_RESOURCE',[],False),
'Remove':('list<T>,i64 -> list<T>','immutable removal at existing zero-based index','E_BOUNDS',[],True),
'Concat':('text,text -> text','concatenate UTF8 text','E_RESOURCE',[],False),
'IsList':('any -> bool','runtime value kind test: list','',[],False),'IsRecord':('any -> bool','runtime value kind test: record; distinct from Map','',[],False),
'Alloc':('T -> cell<T>','allocate a managed data cell, not a raw C pointer','E_RESOURCE',['heap'],False),
'Read':('cell<T> -> T','read a managed cell','E_REF',['heap'],False),
'Write':('cell<T>,T -> bool','replace managed cell value and return true','E_REF',['heap'],False),
'ContextId':('() -> context','runtime activation context token, not ordinary i64 authority','',['context'],False),
'GroupNew':('i64,i64 -> group','create scheduler group(active_limit positive i64, pending_capacity nonnegative i64); each <=1000000','E_RESOURCE',['activation'],False),
'GroupClose':('group -> bool','close scheduler group','',['activation'],False),
'GroupCancel':('group,task -> bool','request cancellation of owned member task in group; foreign group task rejected','',['activation'],False),
'Now':('() -> i64','virtual scheduler clock, not wall clock','',['clock'],False),
'CellRead':('text -> any','read explicit scheduler CellStore key; no static per-key schema','',['state_read'],False),
'CellWrite':('text,any -> bool','write explicit scheduler CellStore key; requires atomic context','E_ATOMIC',['state_write'],False),
'Keys':('record|Map<T> -> list<text>','keys in canonical sorted key order','E_RESOURCE',[],False),
'Has':('record|Map<T>,text -> bool','whether key exists','',[],False),
'Put':('record,text,T -> record (precise literal field in alternate); Map<T>,text,T -> Map<T>; list<T>,i64,T -> list<T>','copy/update returns new value; record may add field, Map keeps exact element witness, list replaces existing index','E_BOUNDS E_RESOURCE',[],True),
'DropKey':('record|Map<T>,text -> same collection (record static type may be any)','copy/remove key; absent key returns unchanged value','',[],False),
'IsI64':('any -> bool','runtime i64 kind test; not all fixed integer widths','',[],False),
'IsBool':('any -> bool','runtime bool kind test','',[],False),'IsText':('any -> bool','runtime text kind test','',[],False),'IsUnit':('any -> bool','runtime unit kind test','',[],False),'IsRef':('any -> bool','runtime managed reference kind test, no grant','',[],False),
'Slice':('list<T>|text,i64,i64 -> same type','zero-based half-open [start,end); text indices are Unicode scalar values','E_BOUNDS',[],True),
'I64Text':('i64 -> text','decimal formatting','',[],False),'TextI64':('text -> i64','strict full decimal parse; no whitespace coercion','E_TYPE E_OVERFLOW',[],True),
'TextBytes':('text -> list<i64>','UTF8 octets 0..255','E_RESOURCE',[],False),'BytesText':('list<i64> -> text','validate range 0..255 and strict UTF8','E_BOUNDS E_SCHEMA E_TYPE',[],True),
'JsonText':('any -> text','serialize supported value as canonical JSON; live authority/resources are not arbitrary JSON','E_TYPE E_RESOURCE',[],False),
'TextJson':('text -> any','parse existing integer JSON format; dynamic boundary, not arbitrary floats','E_SCHEMA E_OVERFLOW',[],True),
'JoinText':('list<text>,text -> text','join with separator between elements','E_RESOURCE',[],False),
}
assert set(v for _,v in entries)==set(P)
declared={}
def ctype(x):
 x=x.strip()
 if x in ('Any','I64','Bool','Text','Unit'):return x.lower()
 if x.startswith('Json("') and x.endswith('")'):return x[6:-2]
 if x.startswith('list_t(')and x.endswith(')'):return {'list':ctype(x[7:-1])}
 if x.startswith('cell_t(')and x.endswith(')'):return {'cell':ctype(x[7:-1])}
 raise ValueError('Unknown registered type token '+x)
for n,key,args,result in re.findall(r'\{"([^"]+)",\{Prim::(\w+),\{([^}]*)\},([^}]*)\}\}',registry):
    declared[n]={'params':[ctype(x)for x in args.split(',')if x.strip()],'returns':ctype(result)}
assert set(declared)==set(n for n,_ in entries)
zh={'Add':'加法','Sub':'减法','Mul':'乘法','Div':'整数除法','Mod':'取余','Lt':'小于','Le':'小于等于','Gt':'大于','Ge':'大于等于','Eq':'相等','Ne':'不等','And':'短路与','Or':'短路或','Not':'逻辑非','Select':'急切值选择','Len':'长度','Get':'读取字段或下标','Append':'追加元素','Remove':'移除下标','Concat':'文本连接','IsList':'列表类型检测','IsRecord':'对象类型检测','Alloc':'创建受控内存单元','Read':'读取内存单元','Write':'写入内存单元','ContextId':'上下文令牌','GroupNew':'创建任务组','GroupClose':'关闭任务组','GroupCancel':'取消组内任务','Now':'虚拟时间','CellRead':'读取共享状态','CellWrite':'写入共享状态','Keys':'字段键集合','Has':'字段存在','Put':'不可变字段更新','DropKey':'删除字段','IsI64':'i64检测','IsBool':'布尔检测','IsText':'文本检测','IsUnit':'unit检测','IsRef':'引用检测','Slice':'切片','I64Text':'整数转文本','TextI64':'文本转整数','TextBytes':'UTF8文本转字节','BytesText':'UTF8字节转文本','JsonText':'值转JSON文本','TextJson':'解析JSON文本','JoinText':'列表文本拼接'}
prims={}
for name,key in entries:
 sig,sem,errs,fx,attempt=P[key]
 ordering='lazy_rhs'if key in ('And','Or')else'left_to_right_eager'
 prims[name]={'category':'builtin_value_primitive','implementation_id':key,'aliases':[n for n,k in entries if k==key and n!=name],
   'zh_label':zh[key],'signature':sig,'declared_signature':declared[name],'arity':len(declared[name]['params']),'syntax':{'op':'prim','name':name,'args':'ordered_expression_array'},'semantics':sem,'effects':fx,'evaluation_order':ordering,
   'typical_errors':{'static':['E_TYPE','E_PORT','E_SCHEMA'],'runtime_or_static_specific':errs.split()},'attempt_eligible':attempt,
   'profiles':{'default_core':'source_checked; actual independent transport depends on program','invariant_core':'same primitive; stronger type join rule',
               'v27_native_pure':'candidate in pure value scope, actual per-program checked IR gate required'if not fx else'unsupported'},
   'source':source+'#signatures; Lower::primitive','runtime_source':'bind-v19-checkpoints/Bind-V19-Owned-GC-Java-Native-Resource-Merged-Source-Preflight.zip!v19-owned-managed-gc-merged/source/src/value_ops.cpp#apply_primitive',
   'unknown':'not an exhaustive error list or guarantee of every type/backend composition'}
def op(cat,req,opt,sem,order,fx,errs,profile,examples=()):
 return {'category':cat,'required_fields':['op',*req.split()] if req else ['op'],'optional_fields':opt.split(),'semantics':sem,'evaluation_order':order,'effects':fx,'typical_errors':errs.split(),'profiles':profile,'example_tests':list(examples),'source':source+'#Lower::'+('expr_impl'if cat=='expression'else'block')}
pure={'default_core':'source_checked','invariant_core':'source_checked; exact role join','v27_native_pure':'admitted only after actual independent checked IR and pure restrictions'}
limited={'default_core':'source_checked within existing profile','invariant_core':'source_checked within existing profile; composition not guaranteed','v27_native_pure':'unsupported'}
ops={
'const':op('expression','value','','JSON literal: null/unit, bool, signed i64, UTF8 text, array, ordinary record; no raw machine-pointer','none',[],'E_TYPE E_SCHEMA',pure,['add','text_len']),
'ref':op('expression','id','','load currently bound lexical name/PortID','once',[],'E_REF',pure,['stable_call','loop']),
'list':op('expression','items','','ordered immutable sequence literal; empty is definite empty in invariant flow','items left to right',[],'E_TYPE E_RESOURCE',pure,['known_empty','get_bounds']),
'record':op('expression','fields','type','product fields; optional explicit type {map:T} constructs homogeneous map, not same as product','fields in canonical sorted key order',[],'E_TYPE E_SCHEMA',pure,['nested_generic']),
'variant':op('expression','type case value','','construct one case of explicit finite sum, typed payload','value once',[],'E_MATCH E_TYPE',pure,['match','common_sum']),
'prim':op('expression','name args','','registered primitive (check primitives map), no arbitrary dynamic function name','see primitive entry',[],'E_REF E_PORT E_TYPE',pure,['add']),
'call':op('expression','target args','','stable DefID; args ordered [{port:PortID,value:expr}]; ports must bind exactly once; imported DefID requires explicit capability','edge array order, not parameter name/display order',['inferred_from_callee'],'E_PORT E_REF E_TYPE E_CAPABILITY',{'default_core':'local+explicit admitted host','invariant_core':'local+explicit admitted host; selected safety boundaries','v27_native_pure':'local direct checked pure only'},['stable_call','generic']),
'closure':op('expression','target captures','','partial application using ordered stable captured ports; captures may not be imported/guarded target','capture edge order',['heap'],'E_TYPE E_PORT E_UNSUPPORTED E_CONSTRAINT_UNSUPPORTED',limited,['closure_basic']),
'invoke':op('expression','value args','','invoke closure using remaining stable ports; dynamic Any lacks precise target guarantees','callable first, then edge order',['dynamic','inferred_from_callee'],'E_TYPE E_PORT',limited,['closure_basic']),
'attempt':op('expression','value','','only one admitted pure prim; returns Result {sum:{Ok:T,Error:Failure}}; args evaluated outside recovery; no catching arbitrary calls, budget, capability, rules','operand edge order',[],'E_UNSUPPORTED E_TYPE E_BUDGET E_ATOMIC',pure,['attempt_div']),
'const_int':op('expression','type bits_hex','','exact int descriptor and lowercase fixed-width hex bit pattern','none',[],'E_TYPE',pure,['u64_wrap']),
'cast_int':op('expression','to mode value','','explicit integer cast; mode checked or wrap','value once',[],'E_TYPE E_OVERFLOW E_SCHEMA',pure),
'int_binary':op('expression','operator overflow args','','add/sub/mul/div/mod; identical exact width/sign; checked or wrap explicit','left to right',[],'E_TYPE E_OVERFLOW E_DIV_ZERO',pure,['u64_wrap']),
'bit_binary':op('expression','operator args','','and/or/xor exact integer width/sign','left to right',[],'E_TYPE E_OP',pure),
'bit_unary':op('expression','operator args','','not exact integer; one operand','once',[],'E_TYPE E_OP',pure),
'shift':op('expression','operator count_policy args','','shl/lshr/ashr; count exact u32, count_policy checked; ashr signed only','left to right',[],'E_TYPE E_BOUNDS E_SCHEMA',pure,['shift_bounds']),
'int_compare':op('expression','operator args','','eq/ne/lt/le/gt/ge exact matching integer descriptors','left to right',[],'E_TYPE E_OP',pure),
'bind':op('activation','target value','','create/update lexical local; special value:null unbinds, use const(null) to bind unit; assignment type compatible','value once before replacing local',[],'E_TYPE E_REF',pure,['loop']),
'activate':op('activation','mode cond body','else','once=if/else; keep=while cond true; else block after false; explicit bool','condition before body, loop each iteration',[],'E_TYPE E_SCHEMA',pure,['loop']),
'match':op('activation','value cases','','exact exhaustive declared case map; each arm {body:[...],bind?:fresh_local}; optional scoped payload','subject once, only selected arm',[],'E_MATCH E_REF E_TYPE',pure,['match','missing_case']),
'end':op('activation','value','reason target','return from current activation/frame; target defaults current, reason defaults value, declared exits only','value once',[],'E_END E_TYPE E_ATOMIC',pure),
'emit':op('activation','event value','target','emit event with value; optional target context; reserved callback origin cannot be emitted by ordinary Bind','value then target',['activation'],'E_CAPABILITY E_TYPE',limited),
'wait':op('activation','event target','timeout','wait for event, bind result record {status:text,value:any}; optional i64 timeout','timeout evaluated first',['activation'],'E_CAPABILITY E_TYPE E_WAITING',limited),
'spawn':op('activation','group target args','bind','spawn direct DefID in scheduler group; optional task token binding; constrained subject restrictions','group then explicit ordered args',['activation','inferred_from_callee'],'E_PORT E_TYPE E_CONSTRAINT_UNSUPPORTED',limited),
'join':op('activation','group target','','wait for group, bind list<any> results','group once',['activation'],'E_TYPE E_WAITING',limited),
'atomic':op('activation','body','id','scheduler CellStore transaction region; no nesting, no end/unsupported effects inside, stable region ID required for guarded commit proof','ordered body; replay possible on transaction conflict',['atomic','state_read','state_write'],'E_ATOMIC E_CONSTRAINT',limited),
}
# Correct ambiguous effect: direct local calls/primitive wrappers are not inherently pure.
ops['prim']['effects']=['lookup_primitive_effects'];ops['attempt']['effects']=['value_domain_only']
# Types and current compatibility proof ceiling.
types={
 'i64':{'json':'i64','meaning':'signed 64-bit integer; checked legacy arithmetic'},
 'bool':{'json':'bool','meaning':'boolean, no numeric truthiness'},
 'text':{'json':'text','meaning':'UTF8 text; len/slice by Unicode scalars'},
 'unit':{'json':'unit','meaning':'value null, no data'},
 'any':{'json':'any','meaning':'explicit dynamic boundary; runtime checks still apply; not proof of nominal role or authority'},
 'fixed_int':{'json':{'kind':'int','bits':32,'signed':True},'variants':{'bits':[8,16,32,64],'signed':[True,False]},'meaning':'exact width/sign; i64 normalized to legacy type; explicit casts and bits_hex; no implicit narrowing'},
 'list':{'json':{'list':'i64'},'meaning':'immutable sequence of element type; exact known empty distinct from unknown list<any> on invariant core'},
 'record':{'json':{'record':{'a':'i64','b':'text'}},'meaning':'structural product with exact stable fields; ordinary product Value'},
 'map':{'json':{'map':'i64'},'meaning':'homogeneous text-keyed value; complete witness, distinct from ordinary Record, typed inspection {type,entries}'},
 'sum':{'json':{'sum':{'Ok':'i64','Error':'text'}},'meaning':'explicit nonempty tagged union witness; variant/match, invariant descriptor; distinct role encodings may use single-case sum'},
 'cell':{'json':{'cell':'i64'},'meaning':'managed reference, not raw address; heap scoped'},
 'closure':{'json':{'closure':{'params':{'x':'i64'},'returns':'i64'}},'meaning':'callable with remaining stable named ports; optional target and type_params; not generic native composition guarantee'},
 'resource':{'json':{'resource':'BindC.Counter'},'meaning':'opaque version-pinned host handle; registration, grants and lifecycle required'},
 'context':{'json':'context','meaning':'local scheduler context token, not a freely forgeable numeric capability'},
 'group':{'json':'group','meaning':'local scheduler group token'},
 'task':{'json':'task','meaning':'local scheduler task token'},
 'type_parameter':{'json':'T','meaning':'lexically declared type_params:[T], inferred from actual named edges; cannot guess unresolved witness'},
 'unsupported_nominal_descriptor':{'json':{'kind':'nominal','id':'Money'},'meaning':'not implemented in shared Value core; use explicit distinct sum role witness when appropriate','status':'unsupported'},
 'unsupported_pointer_descriptor':{'json':{'kind':'ptr'},'meaning':'ordinary shared Value executor has no arbitrary raw pointer/address layout; C translator may expose bounded views/declarations only','status':'unsupported'},
}
for k,x in types.items():
 x.setdefault('status','source_admitted_bounded_profile')
 x['source']=source+'#valid_type, normalize_source_type, source_type'
 x['profiles']={'default_core':'supported descriptor with runtime checks unless status=unsupported','invariant_core':'same descriptors plus stronger join/known-empty/product rules','v27_native_pure':'pure admitted finite scalar/product/list/sum/map and generic direct function only, exact checked IR gate' if k in ('i64','bool','text','unit','any','fixed_int','list','record','map','sum','type_parameter')else'not admitted'}
# Library exports mechanically extracted from existing exact authorized package bytes.
package_files=[
 ('v19-stdlib-json/generated/Bind.Std@9.json','standard_library'),
 ('bind-v25-stdlib-percent/generated/Bind.Percent@1.json','ordinary_library'),
 ('bind-stdlib-math-v1/Bind.Math@1.json','ordinary_library_float_alternate'),
 ('bind-stdlib-math-v2/Bind.Math@2.json','ordinary_library_float_alternate'),
 ('v15-standard-library/stdlib/Bind.IO@2.json','host_library'),
 ('v15-standard-library/stdlib/Bind.DB.Typed@1.json','host_library'),
 ('bind-selfhost-v2/stdlib/Bind.Native@1.json','host_library'),
 ('bind-selfhost-v2/stdlib/Bind.Cpp@1.json','host_library')]
libraries={}
def walk(x):
 if isinstance(x,dict):
  if x.get('op')=='const':return
  if 'op'in x:yield x
  for v in x.values():yield from walk(v)
 elif isinstance(x,list):
  for v in x:yield from walk(v)
for file,kind in package_files:
 raw=(root/file).read_bytes();pkg=json.loads(raw);defs={**pkg.get('defs',{})};imports={};loc={k:'defs'for k in defs}
 for mod,obj in pkg['modules'].items():
  for k,d in obj.get('defs',{}).items():defs[k]=d;loc[k]='modules/'+mod+'/defs'
  imports.update(obj.get('imports',{}))
 def effects(name,stack):
  if not isinstance(name,str):return {'external_package_call_requires_exact_lock'}
  if name in imports:return {'host_capability:'+imports[name]['package']+'@'+imports[name]['version']+'::'+imports[name]['operation']}
  if name not in defs:return {'external_or_unresolved_call'}
  if name in stack:return {'recursive_call'}
  fx=set()
  for n in walk(defs[name]['body']):
   o=n.get('op')
   if o=='prim':fx.update(prims.get(n['name'],{}).get('effects',['unknown_primitive']))
   if o=='call':fx|=effects(n['target'],stack|{name})
   if o=='closure':fx.add('heap')
   if o=='invoke':fx.add('dynamic_callback_effect_unknown')
   if o in ('emit','wait','spawn','join'):fx.add('activation')
   if o=='atomic':fx.add('atomic')
  return fx
 ex={}
 for n in pkg['exports']:
  v=defs[n]
  ex[n]={'definition_id':pkg['id']+'@'+pkg['version']+'::'+n,'params':v['params'],'returns':v['returns'],'type_params':v.get('type_params',[]),'exits':v.get('exits',['value']),
     'source_json_pointer':'/'+loc[n]+'/'+n,'effect_hint':sorted(effects(n,set())),'effect_authority':'description of actual static source dependencies only; core checked effect_mask and host grants authoritative'}
 libraries[pkg['id']+'@'+pkg['version']]={'category':kind,'source':file,'raw_sha256':sha(raw),'canonical_sha256':sha(canon(pkg)),'exports':ex,'imports':imports,
   'usage':'bind run --package APP.json --package-entry DefID --library-lock LOCK.json --library-dir DIR; lock exact coordinates',
   'unknown':'this catalog is not a claim each export or all composition profiles were run; old exact versions coexist'}
descriptions={
'list.fold_until':'left-to-right accumulator callback(acc,item)->{stop:bool,value:A}; stop before next callback',
'list.fold':'left-to-right callback(acc,item)->A, every visited item once',
'list.map':'apply typed mapper(item)->U in list order; no mapper call when empty',
'list.filter':'retain items satisfying typed predicate, order preserved',
'list.find':'zero-or-one element list<T>, stops after first match; not an actual tagged Option',
'list.sort_by':'stable insertion sort with user-provided lawful comparator; not general linear-time sort',
'list.partition_results':'partition explicit Result<T,E> into ok and errors lists',
'map.lookup':'typed homogeneous Map lookup returns explicit Some(T) or None(unit), not missing-key trap',
'map.diff':'typed map comparison returns added/removed/modified rows with before/after Some/None and counts',
'map.diff_by':'map.diff with supplied typed comparator; callback effects still checked',
'option.none':'legacy ordinary record {present:false,value:any}, not finite tagged Sum',
'option.some':'legacy ordinary record {present:true,value:any}, not finite tagged Sum',
'option.or':'legacy record Option fallback',
'sum.option.map':'map explicit finite Sum None/Some using callback',
'sum.result.map':'map explicit finite Sum Ok/Error using callback',
'result.ok':'legacy library result constructor; use actual signature, not assumed built-in Result syntax',
'result.error':'legacy library result constructor; use actual signature, not assumed built-in Result syntax',
'result.is_ok':'library result inspection; type as declared',
'base64.encode':'strict padded standard Base64; input bytes and explicit bound; emits canonical representation',
'base64.decode':'strict padded standard Base64; rejects noncanonical final unused bits, whitespace and URL alphabet',
'json.try_decode':'typed recoverable integer JSON parse, valid null is Ok(null)',
'json.try_decode_utf8':'strict UTF8 validation followed by typed JSON parse',
'json.decode_lines':'bounded line-by-line parse, preserves failures and continues; final LF suffix is not another record',
'csv.parse_utf8':'bounded UTF8 CSV parsing, explicit malformed-input variants and byte offsets',
'text.parse_i64':'strict typed decimal parsing with InvalidDigit, MissingDigits, Overflow',
'bytes.decode_utf8':'typed byte-range and UTF8 validation',
'percent.encode_bytes':'single URL component encoding, uppercase %HH; bounded bytes, no HTTP or whole URL parser',
'percent.encode_text':'UTF8 encode then component encode; no URL fetching',
'percent.decode_bytes':'literal unreserved ASCII or complete %HH; rejects plus/raw reserved/non-ASCII; no form decoding',
'percent.decode_text':'component decode then strict UTF8 validation; distinguish malformed escape and invalid UTF8',
'file.input':'open explicitly granted input resource, no implicit path access',
'file.output':'open explicitly granted output resource',
'file.read':'read granted stream handle with bounds',
'file.write':'write granted output stream; host effect',
'file.close':'explicit resource release',
'time.wall_ms':'host wall clock; requires explicit capability',
'time.monotonic_ms':'host monotonic clock; requires explicit capability',
'time.now_virtual':'scheduler virtual time primitive wrapper, not wall clock',
'random.os_bytes':'host randomness, requires explicit capability',
'open':'DB typed profile: actual synchronous SQLite memory provider, not arbitrary production remote database',
'execute':'DB typed profile: explicit typed SQL provider operation; host grant required',
'query':'DB typed profile: explicit typed query, host grant required',
'close':'explicit resource release'}
grant_names={'Bind.Native@1':'builtin-c','Bind.Cpp@1':'stdlib-cpp','Bind.IO@2':'stdlib-local','Bind.DB.Typed@1':'sqlite-memory'}
for coordinate,l in libraries.items():
 l['host_capability_profile']=grant_names.get(coordinate)
 l['grant_rule']='explicit runtime grant required for host operations; package import and lock do not grant permission; profile-specific restrictions still apply'
 for k,v in l['exports'].items():
  if k in descriptions:v['semantics']=descriptions[k]
  else:v['semantics_status']='exact signature available; no additional behavior inferred solely from name'
profiles={
'default':{'core_path':'bind-native-v19-gc-resource-runtime-kit/shared/bind-core','sha256':'5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73','role':'default existing V19 VM/checked IR and historical matched Linux AMD64 direct kit','limits':'not all high-level compositions verified; cannot assume schema5 closure or Float native; legacy dynamic rules'},
'product_alternate_v25':{'core_path':'bind-v25-product-type/bind-core-record-product-final','sha256':'e54523a44e8ecdb712c60a74c501f434b73e3352eb79432cd215bd27093e0a66','role':'precise literal record put type transformation, interpreter alternate; discover actual path by hash if release name differs','limits':'do not use for native without matched kit'},
'invariant_alternate_v26':{'core_path':'bind-v26-invariant-join/bind-core-invariant-join-exact','sha256':'6ae0b530a80da3f3430b6d68617c186e6ff4de1cef54ceb513ae597a8dda1515','role':'precise record put + strict complete Sum/Map/generic join, proven empty-list flow evidence','limits':'nonempty unresolved list<any> not guessed; native requires explicit matched V27 kit'},
'invariant_native_v27':{'core_sha256':'6ae0b530a80da3f3430b6d68617c186e6ff4de1cef54ceb513ae597a8dda1515','kit_path':'bind-native-v27-type-next/kit/manifest.json','kit_sha256':'6644ba475020235e865419d449a807059273c0d5f22f0f5c104d62d6d4fef1f6','role':'Linux AMD64 PIE direct code, unchanged driver/ABI, actual newly matched frontend and IR loader','limits':'only pure ordinary checked source/IR; no external host/heap/dynamic closure/guard/scheduler/Float expansion; 13 ELF 19 cases verified'},
'float_alternate_v21':{'sha256':'a0b35098d663d88e1c872d4cccd1ab5214c3b6f08bb4588c4386f9cba5f4be4f','role':'Float32/64 interpreted typed profile, explicit core pin; exact checked source/IR verified in V21','limits':'not default, no verified direct Float native; no claim composition with every new type rule'},
'c_target_v26':{'role':'generate GNU C11 LP64 target from checked Bind, exact eight integer widths and Bool','limits':'unsupported constructs fail; no general C++/host/constraints/complex aggregate claim'},
'js_target_v26':{'role':'generate JS closed typed value target, including Sum/Result/Map and UTF8','limits':'no general generic functions, arbitrary external resources, full async/float'},
'translation_v26':{'role':'C/Python restricted input translation with mature AST; Bind object then sole authority; C declaration inspection for CFn','limits':'not full arbitrary C/C++/Python, no callable external function-pointer activation by mere declaration, Linux complete kernel not translated, Android ecosystem incomplete'},
'project_studio_v26':{'role':'exact object/revision/DefID/PortID, business rule two-stage preview/actual commit CAS, read-only evidence/diagram, notes, explicit derived ports','limits':'detached finite goal evidence not proof universal correctness; GUI browser actual visual acceptance not established; dynamic/unsafe migration rejected'},
}
# Resolve exact optional profile paths from the actual release by SHA (no guessing).
for k in ('product_alternate_v25','float_alternate_v21'):
 h=profiles[k]['sha256']
 candidates=[p for p in root.glob('*/bind-core-record-product-final')if p.is_file()]+list(root.glob('bind-float-interpreted-runtime-kit/shared/bind-core'))
 for p in candidates:
  if sha(p.read_bytes())==h:profiles[k]['core_path']=str(p.relative_to(root));break
catalog={'schema':'bind-language-capabilities-v1','reference_revision':'V26 language + V27 exact pure native candidate','locale':'zh-CN/plain technical English identifiers','authority':'actual source/IR and immutable release evidence, not a language design wish list; no runtime grants','source_pins':{source:sha((root/source).read_bytes()),loader:sha((root/loader).read_bytes())},'profiles':profiles,
 'lookup':{'primitive':'primitives[name]','activation_or_expression':'operations[op]','type':'types[name]','library_function':'libraries[package@version].exports[DefID local name]','example':'example_manifest.json.tests[id]'},
 'source_document':{'flat_schema':1,'required':['schema','entry','defs'],'optional':['imports','constraints'],'definition_required':['params','returns','body'],'definition_optional':['type_params','exits'],'identity':'DefID is key in defs, port ID key in params; source edge is ordered {port,value}; do not encode argument by display ordinal','example_path':'examples/add.json','storage':'JSON graph is executable source projection; ProgramPin exact snapshot/identity registry in Project controls edits; generated C/JS/native is derived, not second authority','canonical':'keys sorted for identity and field evaluation, arrays preserve order; exact sha256 canonical JSON; no duplicate keys, no unbounded floats in integer profile'},
 'types':types,'operations':ops,'primitives':prims,'libraries':libraries,
 'language_rules':[{'id':'one_definition','rule':'one stable DefID/PortID, references do not duplicate body; direct call linked exact target; scope changes through Project gates'},
 {'id':'ordered_edges','rule':'ordered args array is actual evaluation order; display order and ABI layout separate; and/or short-circuit, select eager, match selects one arm'},
 {'id':'type_witness','rule':'complete Sum/Map invariant and roles via explicit distinct sum witnesses; invariant alternate refuses known incompatible or unknown witness join including different lexical generic variables; direct exact empty list evidence is not arbitrary Any'},
 {'id':'immutable_values','rule':'record/list/map put/append/drop/remove/slice returns new ordinary value; bind changes lexical slot; cell/CellStore mutation separately explicit'},
 {'id':'small_commit','rule':'preview may check syntax/type but does not certify business behavior; actual independent policy Gate plus exact candidate token and CAS required; unknown intent never guessed'},
 {'id':'effects','rule':'host resources and scheduler tokens are not ordinary integers, explicit imports+grant and exact supported ABI only. Native pure alternate does not enlarge old capabilities.'}],
 'not_supported_or_unverified':['general raw pointer memory layout and arbitrary C/C++ conversion','native Float and all closure/SDK combinations','true nominal descriptor kind=nominal; role encodings use distinct explicit sum witnesses','arbitrary dynamic target propagation or general automatic repair','all Android SDK/JNI/device toolchain','arbitrary external provider recovery/real service durability','full production standard library/ecosystem','whole Linux kernel conversion/boot','human-readable text grammar independent from object source; display is editing projection, valid executable form here is JSON'],
 'example_manifest':'example_manifest.json','checker':'selfcheck.py'}
# Separate interpreter-only Float extension; do not claim it belongs to default
# or combine it with V27 invariant native proof.
fs='bind-public-cli-release-v26-next/evidence/v21/components/float-core/Bind-V21-Float-Common-Core-Source-Only-Preflight.zip'
fp={'source_archive':fs,'archive_sha256':sha((root/fs).read_bytes()),'source_member':'source/src/frontend.cpp#typed_float_expr','profile':'float_alternate_v21'}
catalog['extension_operations']={}
zhops={'const':'常量','ref':'变量引用','list':'列表构造','record':'产品或映射构造','variant':'联合类型构造','prim':'内建值运算','call':'稳定函数调用','closure':'部分应用闭包','invoke':'动态调用','attempt':'可恢复运算','const_int':'定宽常量','cast_int':'整数显式转换','int_binary':'定宽整数运算','bit_binary':'位运算','bit_unary':'逐位取反','shift':'移位','int_compare':'整数比较','bind':'定义或更新变量','activate':'分支或循环','match':'穷尽分支匹配','end':'返回','emit':'发送事件','wait':'等待事件','spawn':'创建任务','join':'等待任务组','atomic':'原子事务'}
for name,z in catalog['operations'].items():z['zh_label']=zhops[name]
for name,z in catalog['primitives'].items():
 if set(z['effects'])&{'activation','clock','state_read','state_write'}:
  z['runtime_source']='bind-v19-checkpoints/Bind-V19-Owned-GC-Java-Native-Resource-Merged-Source-Preflight.zip!v19-owned-managed-gc-merged/source/src/scheduler.cpp#handle'

for name,keys,rule in [
 ('const_float',['type','bits_hex'],'exact {kind:float,bits:32|64}, lowercase fixed-length IEEE bits'),
 ('float_binary',['operator','args'],'add/sub/mul/div; both exact identical float width; RNE, IEEE Inf/NaN behavior; canonical arithmetic NaN'),
 ('float_unary',['operator','args'],'neg; one exact float operand'),
 ('float_compare',['operator','args'],'eq/ne/lt/le/gt/ge numeric comparison; NaN comparison rules; ordinary prim eq is a separate value representation equality'),
 ('cast_numeric',['to','mode','value'],'rne int/float→float; trunc_checked float→integer; bitcast identical-width float↔unsigned integer only')]:
 catalog['extension_operations'][name]={**fp,'category':'expression','required_fields':['op',*keys],'optional_fields':[],'semantics':rule,'evaluation_order':'ordered values once','effects':[],'typical_errors':['E_TYPE','E_OP','E_PORT','E_OVERFLOW'],'profiles':{'float_alternate_v21':'verified bounded interpreter','default_core':'unsupported','invariant_native_v27':'unsupported'}}
catalog['extension_types']={'float':{**fp,'json':{'kind':'float','bits':32},'variants':[32,64],'meaning':'IEEE-754 exact bit representation, not JSON decimal; explicit alternate interpreted only'}}
catalog['source_document']['other_schemas']={'2':'fixed32 i32/u32/bool only, no generic/import/constraint, no ordinary collections','3':'readonly layout requires separate compiler adapter; shared Value core refuses','bind-bundle-v1':'exact package graph/entry plus imported versions resolved by ordinary package resolver, no implicit host grant'}
catalog['source_document']['bundle_package_syntax']={'required':['id','version','exports','modules'],'module_contains':['defs','imports'],'call_target':{'package':'Bind.Percent','version':'1','def':'percent.decode_bytes'},'local_target':'local_definition_id','lock':{'schema':'bind-library-lock-v1','packages':[{'id':'Bind.Std','version':'9','sha256':'0e2c2add94c217565bd6d29af1b2d7380b558c4f107f7fb78ae292b960a161d9'}]},'example':'bind-v25-stdlib-percent/generated/PercentApp@1.json'}
catalog['source_document']['import_descriptor']={'required_fields':['package','version','operation','abi','params','returns'],'abi':'bind-c-v1','grant':'explicit host runtime authorization; declarations and package locks alone do not grant capabilities'}
catalog['source_document']['constraint_syntax']={'required_fields':['revision','target','boundary','predicate','bindings'],'optional_fields':['atomic'],'predicate_return':'bool','boundary_values':['enter','return','commit'],'binding':{'port':'predicate_port_id','observe':{'kind':'input','port':'target_port_id'}},'observations':{'input':{'fields':['kind','port'],'boundaries':['enter','return']},'result':{'fields':['kind','exit'],'exit':'value','boundaries':['return']},'before':{'fields':['kind','cell'],'boundaries':['commit']},'tentative':{'fields':['kind','cell'],'boundaries':['commit']}},'commit':'requires explicit atomic ID; actual snapshot/tentative cells, not fabricated future outputs','predicate':'ordinary typed Bool function, all stable ports once; source checked restrictions and separately approved policy still apply'}
catalog['source_document']['constraint_reference']={'example':'bind-public-cli-release-v26-next/evidence/v24/components/signature-studio/examples/guarded-network.bind.json','rule':'independent approved policy + exact source definition/port observations; enter/return and supported commit boundaries; no arbitrary unbounded external effects or auto policy edits'}
catalog['lookup']['extension_operation']='extension_operations[op]; profile required'
out.write_text(json.dumps(catalog,indent=2,ensure_ascii=False)+'\n')
print('catalog primitives',len(prims),'ops',len(ops),'types',len(types),'library exports',sum(len(x['exports'])for x in libraries.values()))
