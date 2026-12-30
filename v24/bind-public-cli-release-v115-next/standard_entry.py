"""Unified public Bind 0.1 entry, no new semantics or second authority.

The frozen standard is normative; this adapter is partial implementation.
No implicit migration or fallback. Existing Project/Engine owns all work.
"""
from pathlib import Path
STANDARD='bind-0.1'
INTERNAL='standard-0.1-workbench'
DIRECT='standard-0.1-workbench-direct'
DIRECT_LARGE='standard-0.1-workbench-direct-large'
ROLE_CONTROL='standard-0.1-workbench-direct-role-control'
MULTI='standard-0.1-workbench-direct-multi-entry'
MULTI_EXPORTED='standard-0.1-workbench-direct-multi-entry-exported'
MULTI_EDIT='standard-0.1-workbench-direct-multi-entry-edit'
STATEMENT='standard-0.1-workbench-direct-statement'
DEFINITION='standard-0.1-workbench-direct-definition'
DEFINITION_MIGRATION='standard-0.1-workbench-direct-definition-migration'
CLIPBOARD='standard-0.1-workbench-direct-clipboard'
CONTROL_CLIPBOARD='standard-0.1-workbench-direct-control-clipboard'
SIGNATURE_LIFECYCLE='standard-0.1-workbench-direct-signature-lifecycle'
GRAPH_MOVE='standard-0.1-workbench-direct-graph-move'
PROJECT_CLIPBOARD='standard-0.1-workbench-direct-project-clipboard'
LOCKED_DIRECT='standard-0.1-workbench-direct-large-locked'
LOCK_REVISION='standard-0.1-workbench-direct-large-lock-revision'
CALLABLE='standard-0.1-workbench-direct-callable'
VIRTUAL='standard-0.1-workbench-direct-virtual'
VIRTUAL_SCOPE='bind-standard-virtual-activation-scope-v1'
CLOSED='standard-0.1-workbench-direct-callable-closed'
CLOSED_SCOPE='bind-standard-closed-callable-vm-scope-v1'
ATOMIC='standard-0.1-workbench-direct-atomic'
ATOMIC_SCOPE='bind-standard-virtual-atomic-scope-v1'
ATOMIC_CORE_REL='bind-v64-atomic-core/bind-core-guarded-bundle'
ATOMIC_CORE_SHA='61fcc6e43a2f897f531426ffac90e32e2f9356c8a7a2c0cbf01969512dcda824'
# File I/O is routed first by the exact file authority's independent public
# entry; it must never enter the pure native dispatch or source preflight.
FILE='standard-0.1-workbench-direct-file-locked'
FILE_SCOPE='bind-standard-file-io-scope-v1'
PAIR_FILE='standard-0.1-workbench-direct-file-pair-locked'
PAIR_PARTITION='standard-0.1-workbench-direct-file-pair-partition-candidate'
PAIR_FILES=(PAIR_FILE,PAIR_PARTITION)
PAIR_SCOPE='bind-standard-file-pair-scope-v1'
RESULT='standard-0.1-workbench-direct-callable-result'
RESULT_CLOSED='standard-0.1-workbench-direct-callable-result-closed'
RESULT_ENCODING='direct-declared-callable-result-v1'
RESULT_LIFECYCLE='standard-0.1-workbench-direct-callable-result-lifecycle'
RESULT_PORT_LIFECYCLE='standard-0.1-workbench-direct-callable-result-port-lifecycle'
DIRECT_IMPLEMENTATIONS=(DIRECT,DIRECT_LARGE,ROLE_CONTROL,MULTI,MULTI_EXPORTED,MULTI_EDIT,STATEMENT,DEFINITION,DEFINITION_MIGRATION,CLIPBOARD,CONTROL_CLIPBOARD,SIGNATURE_LIFECYCLE,GRAPH_MOVE,PROJECT_CLIPBOARD,VIRTUAL,LOCKED_DIRECT,CALLABLE,CLOSED,ATOMIC,RESULT,RESULT_CLOSED,LOCK_REVISION,RESULT_LIFECYCLE,RESULT_PORT_LIFECYCLE)
INTERNALS=(INTERNAL,*DIRECT_IMPLEMENTATIONS)
DIRECT_ENCODING='direct-static-v1'
INVOKE_ENCODING='named-callable-compat-v1'
CALLABLE_ENCODING='direct-declared-callable-v1'
SOURCE_SCHEMA='bind-standard-bundle-v0.1'
NORMATIVE_SHA256='a89f4c878f649afe7d8a2b0b69dcefcc20fb57cb742d03e8f2c5e71884244bd3'
CORE_REL='bind-v37-flow-fix/bind-core-flow-fix'
CORE_SHA='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'

def register_project(q):
    p=q.add_parser('standard',help='Exact current accepted Bind 0.1 capability or detached canonical source compatibility checks; no migration')
    choice=p.add_mutually_exclusive_group(required=True)
    choice.add_argument('--workspace',type=Path)
    choice.add_argument('--source',type=Path,help='Read-only detached canonical source compatibility across bounded exact current check routes')
    p.add_argument('--pin',type=Path,help='Required exact ProgramPin for --workspace, forbidden with --source')
    p.add_argument('--historical',action='store_true')
    p.add_argument('--capabilities-only',action='store_true',help='只读精确标准工程能力；无授权、无迁移')

def source_implementation(source,need):
    need(isinstance(source,dict)and source.get('schema')==SOURCE_SCHEMA,'E_SCOPE','Exact canonical Bind 0.1 source required')
    if 'port_encoding'in source:
        need(source.get('port_encoding')==DIRECT_ENCODING and source.get('invoke_encoding') in (INVOKE_ENCODING,CALLABLE_ENCODING,RESULT_ENCODING),'E_SCHEMA','Unknown/incomplete canonical PortID encoding; no fallback')
        return RESULT if source['invoke_encoding']==RESULT_ENCODING else CALLABLE if source['invoke_encoding']==CALLABLE_ENCODING else DIRECT_LARGE
    need(not any(k in source for k in ('invoke_encoding','retired_ports','retired_fields','next_port_serial')),'E_SCHEMA','Partial direct encoding is not compatibility source')
    return INTERNAL

FLOAT_CORE_SHA='6e49b825ad19fb01936cfb785c0a3c72bed2f60ffd950f208de1e9d9090d45ad'
FLOAT_PROJECT_SHA='f0ca24b11225c4e5632b19e04d9a80bcf916ad11a39d02c858416a7bea1416d1'
def float_module(need):
    import hashlib
    p=Path(__file__).parent/'standard_float_project.py'
    need(p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==FLOAT_PROJECT_SHA,'E_ENGINE','exact ordinary pure Float component')
    import standard_float_project as f
    return f
FLOAT_EDITOR_SHA='e0a089e1f5eb179d330ded4cfcd06149919980d2efaba2a6457f83514fecb97a'
def float_editor_module(need):
    import hashlib
    p=Path(__file__).parent/'standard_float_editor_project.py'
    need(p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==FLOAT_EDITOR_SHA,'E_ENGINE','exact ordinary Float literal editor component')
    import standard_float_editor_project as e
    return e
def standard_core_matches(c):
    return (c.get('core_sha256')==FLOAT_CORE_SHA and c.get('edit_profile')in (DIRECT_LARGE,LOCKED_DIRECT)and ((c.get('writable')is False and c.get('float_editor_sha256') is None)or(c.get('writable')is True and c.get('float_editor_sha256')==FLOAT_EDITOR_SHA)))or c.get('core_sha256')==(ATOMIC_CORE_SHA if c.get('edit_profile')==ATOMIC else CORE_SHA)
LOCAL_CLOSED_EDITOR_SHA='538dce828506d65d040d5f5f193f4150d91f30556da888f76ef441d00ded8aa1'
CLOSED_CAPTURE_SIGNATURE_SHA='346292b3d90a10238ea70562dcdaad0eab908eaa05101269034d349147f07b94'
CLOSED_CAPTURE_RETIREMENT_SHA='08425122e9b92a3846c59129105647089ed5943ca4a0000e068526a275023505'
CLOSED_CAPTURE_RETIREMENT_CLI_SHA='93481a86a9e48b2dbc106af024b93feca1c8a17ddf261e9e5254745fff451b8d'
CLOSED_CAPTURE_SIGNATURE_CLI_SHA='d8d985532357df1f40c44096188fd5f3dd1a3feb4304447eb22a56c338d1f8a2'
def standard_meta(implementation=INTERNAL,*,concrete_data=False,local_closed_data=False,local_closed_editor=False,closed_capture_signature=False,pure_float=False,closed_capture_retirement=False,float_editor=False):
    if float_editor:
        if not pure_float or concrete_data or local_closed_data or local_closed_editor or closed_capture_signature or closed_capture_retirement:raise ValueError('exact Float editor requires exclusive Float capability')
        d=standard_meta(implementation,pure_float=True)
        return {**d,'implementation_scope':'ordinary pure Float32/64 static single-root, actual exact application-owned same-width Float literal bit edit, stable NodeID/PortID and original Gate/CAS, current revision native after all-case Gate','not_yet_conforming':['Float closures/dynamic/host/atomic/scheduler/Map/Sum/nominal-role composition','general expression/signature editing, dependency upgrade, other platforms, all-input proof']}
    if pure_float:
        if concrete_data or local_closed_data or local_closed_editor or closed_capture_signature or closed_capture_retirement or implementation not in (DIRECT_LARGE,LOCKED_DIRECT):raise ValueError('exclusive exact Float implementation')
        return {'id':STANDARD,'normative_sha256':NORMATIVE_SHA256,'status':'partial_implementation_of_frozen_standard','port_encoding':DIRECT_ENCODING,'invoke_encoding':INVOKE_ENCODING,'actual_checked_ir_schemas':[5],'implementation_scope':'ordinary pure Float32/64, ordinary scalar and bounded List/Record/static generic data, exact single-root source and independent IR, native Linux AMD64 only after original all-case Gate; initial readonly','not_yet_conforming':['Float closures/dynamic/host/atomic/scheduler/Map/Sum/nominal-role composition','general editor and dependency upgrade on this authority; other platforms; all-input business proof']}
    if closed_capture_retirement:
        if not closed_capture_signature or not local_closed_editor or not local_closed_data or concrete_data:raise ValueError('exclusive closed retirement implementation')
        d=standard_meta(implementation,local_closed_data=True,local_closed_editor=True,closed_capture_signature=True)
        return {**d,'implementation_scope':'ordinary bounded local closed scalar and signature edits plus explicit by-value i64 captured parameter retirement; actual original source/IR Gate/CAS; exact current schema1 native after fresh original Gate and fixed accepted revision','not_yet_conforming':d['not_yet_conforming']}
    if closed_capture_signature:
        if not local_closed_editor or not local_closed_data or concrete_data:raise ValueError('exclusive closed signature implementation')
        d=standard_meta(implementation,local_closed_data=True,local_closed_editor=True)
        return {**d,'implementation_scope':'ordinary locked concrete local closed data scalar edits and private i64 signature additions with explicit by-value capture at every proved closure, exposed callable interface unchanged; original independent source/IR Gate/CAS; exact current schema1 native after all original cases and fixed revision','not_yet_conforming':d['not_yet_conforming']}
    if local_closed_editor:
        if not local_closed_data or concrete_data:raise ValueError('exclusive exact implementation scope')
        d=standard_meta(implementation,local_closed_data=True)
        return {**d,'implementation_scope':'ordinary locked concrete local closed data; explicit app scalar leaf/limited expression editing with fresh closure proof, independent Gate/CAS; source and independent IR; original concrete schema1 native after actual fresh Gate and fixed accepted revision','not_yet_conforming':d['not_yet_conforming']}
    if concrete_data and local_closed_data:raise ValueError('exclusive exact implementation scope')
    if concrete_data:
        return {**standard_meta(MULTI_EXPORTED),'implementation_scope':'exact concrete exported pure data roots with one canonical source; separate source/independent IR checks and original all-root Gate; explicit schema5 Linux AMD64 --single-image after actual union and native verification; existing leaf/display only','not_yet_conforming':['Any/dynamic/resource root types, default native directory and compile-large-workspace, mixed native schemas, arbitrary host/async, general editor coverage, universal proof']}
    if local_closed_data:
        return {'id':STANDARD,'normative_sha256':NORMATIVE_SHA256,'status':'partial_implementation_of_frozen_standard','port_encoding':DIRECT_ENCODING,'invoke_encoding':INVOKE_ENCODING,'actual_checked_ir_schemas':[1],'implementation_scope':'ordinary locked role-free bounded local closed callable data, rank-1 generics and List/Record, exact concrete external root, actual Heap|Dynamic effect129, original independent check/VM/IR/native gates, read-only graph authority','not_yet_conforming':['arbitrary closure escape, mutable captures, recursion, externally supplied callable, Any and Map/Sum mixed callable schema5','host/state/async/atomic/resource capability composition, other platforms, floating point','general editor and dependency-upgrade support on this authority; all-input business proof']}
    if implementation in PAIR_FILES:
        from standard_pair_entry import metadata
        return metadata(implementation)
    if implementation==ROLE_CONTROL:return {'id':STANDARD,'normative_sha256':NORMATIVE_SHA256,'status':'partial_implementation_of_frozen_standard','port_encoding':DIRECT_ENCODING,'invoke_encoding':INVOKE_ENCODING,'actual_checked_ir_schemas':[5],'implementation_scope':'explicit new complete nominal-role direct-static source, pure once/keep and exact automatic i64/bool local rebinding, one scalar root, stable leaf edit and original independent case Gate/native','not_yet_conforming':['mixed role/ordinary or host/async/atomic/callable scopes, role/container rebinding, structural/signature/role lifecycle edits, old store migration, complete proof of all inputs']}
    if implementation==MULTI_EDIT:return {**standard_meta(MULTI_EXPORTED),'implementation_scope':'all original independently approved exported roots; explicit pure ordinary private signature and same-owner movement, display-only reorder with unchanged actual per-root ABI/IR, original all-root Gate; role-scoped signature/move not admitted'}
    if implementation==MULTI_EXPORTED:return {'id':STANDARD,'normative_sha256':NORMATIVE_SHA256,'status':'partial_implementation_of_frozen_standard','port_encoding':DIRECT_ENCODING,'invoke_encoding':INVOKE_ENCODING,'implementation_scope':'multiple explicit independently approved original exported scalar roots including exact module ownership; one canonical source and Gate, separate actual checked IR and schema1/4/5 native image per root','not_yet_conforming':['mixed schema single image; arbitrary dynamic host/async, general editor coverage, universal proof']}
    if implementation==MULTI:return {'id':STANDARD,'normative_sha256':NORMATIVE_SHA256,'status':'partial_implementation_of_frozen_standard','port_encoding':DIRECT_ENCODING,'invoke_encoding':INVOKE_ENCODING,'implementation_scope':'multiple explicit independently approved original exported scalar roots, one canonical source and Gate, separate derived IR per root','not_yet_conforming':['mixed schema single image; arbitrary dynamic host/async, general editor coverage, universal proof']}
    if implementation==RESULT_PORT_LIFECYCLE:return {'id':STANDARD,'normative_sha256':NORMATIVE_SHA256,'status':'partial_implementation_of_frozen_standard','port_encoding':DIRECT_ENCODING,'invoke_encoding':RESULT_ENCODING,'actual_checked_ir_schemas':[1],'implementation_scope':'explicit independent finite closed callable input/result target scope, generic returned callable and bounded explicit signature add, scalar i64-to-bool retype and neutral-literal deletion with stable tombstones, exact scalar root cases, source and independent IR interpreted only; actual Heap/Dynamic effect flags retained','not_yet_conforming':['arbitrary callable local/data escape or nested interface lifecycle, host/state/scheduler, native dynamic execution, complete proof of all inputs','general editor/toolchain integration']}
    if implementation==RESULT_LIFECYCLE:return {'id':STANDARD,'normative_sha256':NORMATIVE_SHA256,'status':'partial_implementation_of_frozen_standard','port_encoding':DIRECT_ENCODING,'invoke_encoding':RESULT_ENCODING,'actual_checked_ir_schemas':[1],'implementation_scope':'explicit independent finite closed callable input/result target scope, generic returned callable and bounded explicit signature add lifecycle (not delete or retype), exact scalar root cases, source and independent IR interpreted only; actual Heap/Dynamic effect flags retained','not_yet_conforming':['arbitrary callable local/data escape or nested interface lifecycle, host/state/scheduler, native dynamic execution, complete proof of all inputs','general editor/toolchain integration']}
    if implementation==LOCK_REVISION:return {'id':STANDARD,'normative_sha256':NORMATIVE_SHA256,'status':'partial_implementation_of_frozen_standard','port_encoding':DIRECT_ENCODING,'invoke_encoding':INVOKE_ENCODING,'actual_checked_ir_schemas':[5],'implementation_scope':'ordinary pure exact same-API explicit locked dependency revision with independent source/IR/native Gate and stable PortID mapping','not_yet_conforming':['arbitrary interface changes, package additions/removals, different roles/host/virtual/atomic/callable/result combinations and migration of prior engine pins','all-input business proof']}
    if implementation==RESULT_CLOSED:return {'id':STANDARD,'normative_sha256':NORMATIVE_SHA256,'status':'partial_implementation_of_frozen_standard','port_encoding':DIRECT_ENCODING,'invoke_encoding':RESULT_ENCODING,'actual_checked_ir_schemas':[1],'implementation_scope':'explicit independent finite closed callable input/result target scope, generic returned callable, exact scalar root cases, source and independent IR interpreted only; actual Heap/Dynamic effect flags retained','not_yet_conforming':['arbitrary callable local/data escape or nested interface lifecycle, host/state/scheduler, native dynamic execution, complete proof of all inputs','general editor/toolchain integration']}
    if implementation==RESULT:return {'id':STANDARD,'normative_sha256':NORMATIVE_SHA256,'status':'partial_implementation_of_frozen_standard','port_encoding':DIRECT_ENCODING,'invoke_encoding':RESULT_ENCODING,'actual_checked_ir_schemas':[1,4,5],'implementation_scope':'direct declared callable input/result source; ordinary original pure gate only','not_yet_conforming':['reachable dynamic effects require explicit independently approved closed scope; no implicit grant','arbitrary local/data/nested callable interface lifecycle, general state and native integration']}
    if implementation==CLOSED:return {'id':STANDARD,'normative_sha256':NORMATIVE_SHA256,'status':'partial_implementation_of_frozen_standard','port_encoding':DIRECT_ENCODING,'invoke_encoding':CALLABLE_ENCODING,'actual_checked_ir_schemas':[1],'implementation_scope':'explicit independent finite closed callable target scope, exact scalar root cases, source and independently checked IR interpreted only; actual Heap/Dynamic effects retained','not_yet_conforming':['arbitrary callable escape or nested/local interface lifecycle, host/state/scheduler, native dynamic execution, complete proof of all inputs','general editor/toolchain integration']}
    if implementation==ATOMIC:return {'id':STANDARD,'normative_sha256':NORMATIVE_SHA256,'status':'partial_implementation_of_frozen_standard','port_encoding':DIRECT_ENCODING,'invoke_encoding':INVOKE_ENCODING,'actual_checked_ir_schemas':[5],'implementation_scope':'explicit independently approved finite guarded virtual atomic scope, actual direct spawn edges/source/IR, no live state grant','not_yet_conforming':['general role/callable/state composition, arbitrary external state, native execution','full IDE and library integration, proof of all possible inputs']}
    direct=implementation in DIRECT_IMPLEMENTATIONS
    virtual=implementation==VIRTUAL
    callable_direct=implementation==CALLABLE
    return {'id':STANDARD,'normative_sha256':NORMATIVE_SHA256,'status':'partial_implementation_of_frozen_standard','port_encoding':DIRECT_ENCODING if direct else 'historical-name-registry-compatibility','invoke_encoding':CALLABLE_ENCODING if callable_direct else INVOKE_ENCODING if direct else 'historical-name-registry-compatibility','actual_checked_ir_schemas':[1,4,5] if implementation in (DIRECT_LARGE,STATEMENT,DEFINITION,DEFINITION_MIGRATION,CLIPBOARD,CONTROL_CLIPBOARD,SIGNATURE_LIFECYCLE,GRAPH_MOVE,PROJECT_CLIPBOARD,LOCKED_DIRECT,CALLABLE) else [5],
            'implementation_scope':('explicit independently approved exact virtual activation cases with self emit/wait, source+IR actual target observations; no host/live or native activation' if virtual else 'ordinary pure role-free graph clipboard, explicit typed bindings, prior definition/block tools and original independent case Gate' if implementation in (CLIPBOARD,CONTROL_CLIPBOARD,SIGNATURE_LIFECYCLE,GRAPH_MOVE,PROJECT_CLIPBOARD) else 'ordinary pure role-free original private definition exact mapped retirement, prior definition/block tools and original independent case Gate' if implementation==DEFINITION_MIGRATION else 'ordinary pure role-free private definition lifecycle, stable ordered block edits and exact original independent case Gate' if implementation==DEFINITION else 'ordinary synchronous pure checked graph with explicit scoped nominal roles, stable ordered block insertion/deletion and exact original independent case Gate' if implementation==STATEMENT else 'ordinary synchronous pure checked graph with explicit scoped nominal roles and exact original independent case Gate'),
            'not_yet_conforming':[('declared callable interface direct PortIDs implemented as source identity/ordered edges; concrete dynamic runtime targets not guessed; reachable EffectDynamic still excluded from pure Gate/native' if callable_direct else 'direct static edges implemented; dynamic callable interface still named compatibility' if direct else 'direct source PortID edges (compatibility name+registry encoding)'),
                'stable general FieldID/VariantID/RegionID and complete editor coverage',
                ('spawn/join, external posts/cancel/cells, atomic, live host and arbitrary virtual environments, native activation' if virtual else 'combined state/heap/async/atomic/host/resource effects on this accepted source'),
                'full stdlib lock transactions, external ABI, translation, visual/AI index and goal workflow on this authority',
                ('virtual case runtime only; no native activation and no proof of all inputs' if virtual else 'schema4 current scalar carrier has fixed entry/fuel and no native step receipt; complex platforms and proof of all business inputs')]}

def configure_init(args,root,rawsha,need,read_json,get_flat_project=None):
    if getattr(args,'atomic_leaf_batch',False):
        need(getattr(args,'standard',None)==STANDARD and getattr(args,'source',None) is None and all(getattr(args,k,None)is not None for k in ('package','package_entry','library_dir','library_lock')) and args.from_workspace is None and args.from_pin is None and not any(getattr(args,k,False)for k in ('role_control','typed_literal_editor','multi_entry_editor','statement_editor','definition_editor','definition_migration','clipboard_editor','control_clipboard_editor','signature_lifecycle_editor','graph_move_editor','project_clipboard_editor','library_upgrades')),'E_INPUT','explicit fresh ordinary locked atomic leaf batch authoring only; no stacked scope or migration')
        doc=read_json(args.policy);need(isinstance(doc,dict) and 'execution'not in doc and isinstance(doc.get('cases'),list) and len({c.get('entry')for c in doc['cases']if isinstance(c,dict)and isinstance(c.get('entry'),str)})==1,'E_TARGET_UNSUPPORTED','one original independently approved pure root only; no host grant')

    if getattr(args,'typed_literal_editor',False):
        need(getattr(args,'standard',None)==STANDARD and getattr(args,'source',None) is not None and args.from_workspace is None and args.from_pin is None and not any(getattr(args,k,None)for k in ('package','package_entry','library_dir','library_lock','core','core_sha256','editable_package')) and not any(getattr(args,k,False)for k in ('role_control','multi_entry_editor','statement_editor','definition_editor','definition_migration','clipboard_editor','control_clipboard_editor','signature_lifecycle_editor','graph_move_editor','project_clipboard_editor','library_upgrades')),'E_INPUT','explicit new ordinary Bind 0.1 typed literal editing only; no migration, lock or stacked scope')
        need(args.edit_profile=='expression-v1'and args.source_profile=='ordinary-v1','E_INPUT','same exact standard source scope')
        source=read_json(args.source);policy=read_json(args.policy)
        need(source_implementation(source,need)==DIRECT_LARGE and source.get('role_scope')==[] and source.get('types')=={} and isinstance(policy,dict)and 'execution'not in policy and isinstance(policy.get('cases'),list)and len({c.get('entry')for c in policy['cases']if isinstance(c,dict)and isinstance(c.get('entry'),str)})==1,'E_TARGET_UNSUPPORTED','typed literal editor one ordinary independently approved root; no role or execution grant')
    if getattr(args,'role_control',False):
        need(getattr(args,'standard',None)==STANDARD and getattr(args,'source',None) is not None and args.from_workspace is None and args.from_pin is None and not any(getattr(args,k,None) for k in ('package','package_entry','library_dir','library_lock','core','core_sha256','editable_package')) and not any(getattr(args,k,False)for k in ('multi_entry_editor','statement_editor','definition_editor','definition_migration','clipboard_editor','control_clipboard_editor','signature_lifecycle_editor','graph_move_editor','project_clipboard_editor','library_upgrades')),'E_INPUT','explicit new canonical Bind 0.1 role-control scope only; no migration, lock or stacked scope')
        need(args.edit_profile=='expression-v1'and args.source_profile=='ordinary-v1','E_INPUT','exact standard source scope')
        policy=read_json(args.policy);source=read_json(args.source)
        need(source_implementation(source,need)==DIRECT_LARGE and source.get('role_scope')and isinstance(policy,dict)and 'execution'not in policy,'E_SCOPE','exact direct-static complete nominal roles and independent ordinary case policy')
        core=Path(root)/CORE_REL;need(core.is_file()and rawsha(core)==CORE_SHA,'E_ENGINE','exact installed role-control core unavailable')
        args.edit_profile=ROLE_CONTROL;args.core=core;args.core_sha256=CORE_SHA;return
    if getattr(args,'multi_entry_editor',False):
        need(not any(getattr(args,k,False)for k in ('clipboard_editor','control_clipboard_editor','signature_lifecycle_editor','graph_move_editor','project_clipboard_editor','statement_editor','definition_editor','definition_migration','library_upgrades')),'E_INPUT','explicit independent multi-root engineering scope cannot stack older single-root scopes')
        need(getattr(args,'standard',None)==STANDARD and getattr(args,'source',None) is not None and getattr(args,'from_workspace',None)is None
             and all(getattr(args,k,None)is None for k in ('package','package_entry','library_dir','library_lock')),'E_INPUT','explicit new canonical source for multi-root editor only')
        source=read_json(args.source);policy=read_json(args.policy)
        need(source_implementation(source,need)==DIRECT_LARGE and isinstance(policy,dict)and 'execution'not in policy and isinstance(policy.get('cases'),list) and 2<=len({c.get('entry')for c in policy['cases']if isinstance(c,dict)and isinstance(c.get('entry'),str)})<=32,'E_TARGET_UNSUPPORTED','explicit pure static independently approved two to 32 original roots')
    if any(getattr(args,k,False) for k in ('clipboard_editor','control_clipboard_editor','signature_lifecycle_editor','graph_move_editor','project_clipboard_editor')):
        need(sum(bool(getattr(args,k,False))for k in ('clipboard_editor','control_clipboard_editor','signature_lifecycle_editor','graph_move_editor','project_clipboard_editor'))==1 and not any(getattr(args,k,False)for k in ('statement_editor','definition_editor','definition_migration')),'E_INPUT','choose one explicit engineering editing scope; clipboard includes prior tools')
        need(getattr(args,'standard',None)==STANDARD and getattr(args,'source',None) is not None
             and all(getattr(args,k,None)is None for k in ('package','package_entry','library_dir','library_lock'))
             and not getattr(args,'library_upgrades',False),'E_INPUT','graph clipboard requires new canonical pure standard source')
        source=read_json(args.source);policy=read_json(args.policy)
        need(source_implementation(source,need)==DIRECT_LARGE and source.get('role_scope')==[] and isinstance(policy,dict)and 'execution'not in policy,
             'E_TARGET_UNSUPPORTED','graph clipboard only ordinary role-free pure direct source; no copied execution permission')
        need(isinstance(policy.get('cases'),list) and len({c.get('entry') for c in policy['cases'] if isinstance(c,dict) and isinstance(c.get('entry'),str)})<=1,
             'E_TARGET_UNSUPPORTED','graph clipboard requires single independently approved root; multi-entry engineering scopes not stacked')
    if getattr(args,'definition_migration',False):
        need(not getattr(args,'statement_editor',False) and not getattr(args,'definition_editor',False),'E_INPUT','choose one explicit engineering editing scope; original migration includes prior definition and block tools')
        need(getattr(args,'standard',None)==STANDARD and not getattr(args,'library_upgrades',False),'E_INPUT','original definition authoring uses existing Bind 0.1 pure scope, no stacked upgrade')
        policy=read_json(args.policy)
        if getattr(args,'package',None) is not None:
            need(args.source is None and all(getattr(args,k,None)is not None for k in ('package','package_entry','library_dir','library_lock')),'E_INPUT','explicit fresh ordinary fixed-lock definition clone formation only')
            need(isinstance(policy,dict)and 'execution'not in policy and isinstance(policy.get('cases'),list)and len({c.get('entry')for c in policy['cases']if isinstance(c,dict)and isinstance(c.get('entry'),str)})<=1,'E_TARGET_UNSUPPORTED','fixed-lock clone authoring only one ordinary independent root, no host/paired/virtual or other execution scope')
        else:
            need(getattr(args,'source',None) is not None and all(getattr(args,k,None)is None for k in ('package','package_entry','library_dir','library_lock')),'E_INPUT','original definition migration requires new canonical pure standard source')
            source=read_json(args.source)
            need(source_implementation(source,need)==DIRECT_LARGE and source.get('role_scope')==[] and isinstance(policy,dict)and 'execution'not in policy,
                 'E_TARGET_UNSUPPORTED','original definition migration only ordinary role-free pure static source; no execution grants')
    if getattr(args,'definition_editor',False):
        need(not getattr(args,'statement_editor',False),'E_INPUT','choose one explicit editing tool scope; definition editor already includes ordered blocks')
        need(getattr(args,'standard',None)==STANDARD and getattr(args,'source',None) is not None
             and all(getattr(args,k,None)is None for k in ('package','package_entry','library_dir','library_lock'))
             and not getattr(args,'library_upgrades',False),'E_INPUT','definition editor requires new canonical pure standard source')
        source=read_json(args.source);policy=read_json(args.policy)
        need(source_implementation(source,need)==DIRECT_LARGE and source.get('role_scope')==[] and isinstance(policy,dict)and 'execution'not in policy,
             'E_TARGET_UNSUPPORTED','definition editor only ordinary role-free pure direct static source; no other authority or execution grant')
    if getattr(args,'statement_editor',False):
        need(getattr(args,'standard',None)==STANDARD and getattr(args,'source',None) is not None
             and all(getattr(args,k,None)is None for k in ('package','package_entry','library_dir','library_lock'))
             and not getattr(args,'library_upgrades',False),'E_INPUT','explicit --statement-editor requires new canonical pure standard source, not locked or legacy authority')
        source=read_json(args.source);policy=read_json(args.policy)
        need(source_implementation(source,need)==DIRECT_LARGE and isinstance(policy,dict)and 'execution'not in policy,
             'E_TARGET_UNSUPPORTED','statement editor only ordinary pure direct static source; no other execution policy or callable encoding grant')
    if getattr(args,'library_upgrades',False):need(getattr(args,'standard',None)==STANDARD and getattr(args,'package',None) is not None,'E_INPUT','explicit --library-upgrades requires new standard locked package authority, not source/callable encoding or migration')
    fields=(getattr(args,'package',None),getattr(args,'package_entry',None),getattr(args,'library_dir',None),getattr(args,'library_lock',None))
    if any(v is not None for v in fields):
        need(getattr(args,'standard',None)==STANDARD and args.source is None and all(v is not None for v in fields)
             and args.core is None and args.core_sha256 is None and args.source_profile=='ordinary-v1' and args.edit_profile=='expression-v1'
             and not args.editable_package and args.from_workspace is None and args.from_pin is None,
             'E_INPUT','explicit --standard bind-0.1 --package --package-entry --library-dir --library-lock together; no source/core/profile override')
        policy=read_json(args.policy)
        need(isinstance(policy,dict),'E_POLICY','exact independently approved policy required')
        if 'execution' in policy:
            need(not getattr(args,'library_upgrades',False),'E_TARGET_UNSUPPORTED','explicit same-API lock revision cannot combine file/host, virtual, atomic, closed callable or result execution scopes')
            if isinstance(policy['execution'],dict)and policy['execution'].get('schema')==PAIR_SCOPE:
                need(rawsha(Path(__file__).parent/'standard_pair_entry.py')=='eb933d530dc64c83d4a53b096238c8263cd49db20b88c9e83cba65fe379703b0','E_ENGINE','exact pair entry adapter')
                import standard_pair_entry
                return standard_pair_entry.configure_init(args,root,rawsha,need,read_json,get_flat_project)
            need(isinstance(policy['execution'],dict)and policy['execution'].get('schema')==FILE_SCOPE,'E_TARGET_UNSUPPORTED','locked package plus virtual, atomic, callable or unknown execution policy has no verified combined implementation')
            need(get_flat_project is not None,'E_ENGINE','exact direct standard loader required')
            get_flat_project(DIRECT_LARGE)
            import standard_file_entry
            return standard_file_entry.configure_init(args,root,rawsha,need,read_json,get_flat_project)
        core=Path(root)/CORE_REL
        need(core.is_file()and rawsha(core)==CORE_SHA,'E_ENGINE','Exact installed Bind 0.1 implementation core is unavailable; no fallback')
        need(get_flat_project is not None,'E_ENGINE','same existing direct standard source adapter required')
        get_flat_project(DIRECT_LARGE)
        import standard_direct_large as direct
        from standard_locked_import import formation
        a0=rawsha(args.package);l0=rawsha(args.library_lock)
        app=read_json(args.package);lock=read_json(args.library_lock)
        need(rawsha(args.package)==a0 and rawsha(args.library_lock)==l0,'E_STALE','package or lock changed during input read')
        args.locked_source,args.locked_provenance=formation(app,args.package_entry,lock,args.library_dir,direct)
        need(rawsha(args.package)==a0 and rawsha(args.library_lock)==l0,'E_STALE','package or lock changed during exact formation')
        args.edit_profile=LOCK_REVISION if getattr(args,'library_upgrades',False)else LOCKED_DIRECT;args.core=core;args.core_sha256=CORE_SHA
        if float_module(need).select(args,args.locked_source,policy,is_locked=True):
            need(not getattr(args,'atomic_leaf_batch',False),'E_TARGET_UNSUPPORTED','atomic leaf batch does not stack Float editor')
            float_editor_module(need);args.float_editor_sha256=FLOAT_EDITOR_SHA;return
        need(rawsha(Path(__file__).parent/'standard_local_closed_project.py')=='91cd230cd952ee3b99957985c90938ba1dad082a11ac872c744f077beabbe9f4' and rawsha(Path(__file__).parent/'ordinary_closed_proof.py')=='9b6b7c3769a276a87b68e757cd29bac2817a34d14bba07109839cc3321664a3c','E_ENGINE','exact local closed data proof component')
        import standard_local_closed_project as local
        if local.select(args.locked_source,args.locked_provenance,policy,args.approved_spec_sha256,core,CORE_SHA,other_scope=bool(getattr(args,'library_upgrades',False) or getattr(args,'definition_migration',False) or getattr(args,'typed_literal_editor',False))):
            need(rawsha(Path(__file__).parent/'standard_local_closed_editor.py')==LOCAL_CLOSED_EDITOR_SHA,'E_ENGINE','exact current local closed data editor component')
            need(rawsha(Path(__file__).parent/'standard_closed_capture_signature_project.py')==CLOSED_CAPTURE_SIGNATURE_SHA and rawsha(Path(__file__).parent/'closed_capture_signature_cli.py')==CLOSED_CAPTURE_SIGNATURE_CLI_SHA,'E_ENGINE','exact private candidate')
            need(rawsha(Path(__file__).parent/'standard_closed_capture_retirement_project.py')==CLOSED_CAPTURE_RETIREMENT_SHA and rawsha(Path(__file__).parent/'closed_capture_retirement_cli.py')==CLOSED_CAPTURE_RETIREMENT_CLI_SHA,'E_ENGINE','exact private retirement candidate')
            need(not getattr(args,'atomic_leaf_batch',False),'E_TARGET_UNSUPPORTED','atomic leaf batch does not stack closed data editor')
            args.local_closed_data_engine_sha256=CLOSED_CAPTURE_RETIREMENT_SHA
        elif getattr(args,'atomic_leaf_batch',False):
            need(args.edit_profile==LOCKED_DIRECT and args.locked_source['types']=={} and args.locked_source['role_scope']==[],'E_SCOPE','ordinary pure fixed-lock batch authoring only')
            need(rawsha(Path(__file__).parent/'standard_atomic_leaf_batch_project.py')=='aaf2b81fec50d918aa4ed1c6617642d1ff4ecb4ad1aa386bf7f79abf333bb781' and rawsha(Path(__file__).parent/'atomic_leaf_batch.py')=='afc6eca381dfbec08112c355009926f83d9c78458b3382029f9f47bfb1ad33fe','E_ENGINE','exact atomic batch candidate')
            args.atomic_leaf_batch_sha256='aaf2b81fec50d918aa4ed1c6617642d1ff4ecb4ad1aa386bf7f79abf333bb781'
        return
    if not getattr(args,'standard',None):return
    need(args.standard==STANDARD and args.source is not None and args.core is None and args.core_sha256 is None
         and args.source_profile=='ordinary-v1' and args.edit_profile=='expression-v1'
         and not args.editable_package and args.from_workspace is None and args.from_pin is None,
         'E_INPUT','Bind 0.1 new authority requires canonical --source and independent --policy/--approved-spec-sha256; no profile/core override or migration')
    core=Path(root)/CORE_REL
    need(core.is_file() and rawsha(core)==CORE_SHA,'E_ENGINE','Exact installed Bind 0.1 implementation core is unavailable; no fallback')
    implementation=source_implementation(read_json(args.source),need)
    policy=read_json(args.policy)
    if implementation==DIRECT_LARGE:
        get_flat_project(DIRECT_LARGE)
        if float_module(need).select(args,read_json(args.source),policy,is_locked=False):
            args.edit_profile=DIRECT_LARGE;float_editor_module(need);args.float_editor_sha256=FLOAT_EDITOR_SHA;return
    if isinstance(policy,dict)and 'execution'in policy:
        # Only an explicit independent case scope can select this existing
        # virtual implementation. Full actual Policy verifies every goal pin,
        # effect ceiling, environment and approved digest before init.
        execution=policy['execution']
        need(isinstance(execution,dict),'E_POLICY','explicit exact execution scope required')
        scope=execution.get('schema')
        if scope==CLOSED_SCOPE:
            need(implementation in (CALLABLE,RESULT),'E_POLICY','closed callable execution requires direct declared callable source encoding; no fallback')
            implementation=RESULT_PORT_LIFECYCLE if implementation==RESULT else CLOSED
        elif scope in (VIRTUAL_SCOPE,ATOMIC_SCOPE):
            need(implementation in (DIRECT_LARGE,STATEMENT),'E_POLICY','virtual or atomic scope requires direct named compatibility source; no fallback')
            implementation=ATOMIC if scope==ATOMIC_SCOPE else VIRTUAL
            if implementation==ATOMIC:
                core=Path(root)/ATOMIC_CORE_REL
                need(core.is_file()and rawsha(core)==ATOMIC_CORE_SHA,'E_ENGINE','exact guarded standard core unavailable')
        else:
            need(False,'E_POLICY','unsupported execution scope or file scope without explicit locked package; no fallback')
    if getattr(args,'statement_editor',False):
        need(implementation==DIRECT_LARGE,'E_SCOPE','exact pure direct statement editor source')
        implementation=STATEMENT
    if getattr(args,'definition_editor',False):
        need(implementation==DIRECT_LARGE,'E_SCOPE','exact pure direct definition editor source')
        implementation=DEFINITION
    if getattr(args,'definition_migration',False):
        need(implementation==DIRECT_LARGE,'E_SCOPE','exact pure original definition migration source')
        implementation=DEFINITION_MIGRATION
    if any(getattr(args,k,False) for k in ('clipboard_editor','control_clipboard_editor','signature_lifecycle_editor','graph_move_editor','project_clipboard_editor')):
        need(implementation==DIRECT_LARGE,'E_SCOPE','exact pure graph clipboard source')
        implementation=GRAPH_MOVE if getattr(args,'graph_move_editor',False) else SIGNATURE_LIFECYCLE if getattr(args,'signature_lifecycle_editor',False) else PROJECT_CLIPBOARD if getattr(args,'project_clipboard_editor',False) else CONTROL_CLIPBOARD if getattr(args,'control_clipboard_editor',False) else CLIPBOARD
    if isinstance(policy,dict) and 'execution' not in policy and isinstance(policy.get('cases'),list) and len({c.get('entry') for c in policy['cases'] if isinstance(c,dict) and isinstance(c.get('entry'),str)})>1:
        need(implementation==DIRECT_LARGE,'E_SCOPE','multi-entry independently approved roots require ordinary direct standard source; no stacked engineering scope')
        implementation=MULTI_EDIT if getattr(args,'multi_entry_editor',False)else MULTI_EXPORTED
    args.edit_profile=implementation;args.core=core;args.core_sha256=ATOMIC_CORE_SHA if implementation==ATOMIC else CORE_SHA

def asserted_workspace(args,exact_config,need):
    if args.command not in ('query','read','preview','commit','check','run','compile') or not getattr(args,'standard',None):return None
    need(args.standard==STANDARD and getattr(args,'workspace',None) is not None and getattr(args,'pin',None) is not None,
         'E_SCOPE','Bind 0.1 current implementation requires exact accepted canonical workspace and ProgramPin; initialize a new one explicitly')
    c=exact_config(args.workspace)
    need(c.get('kind')=='flat'and c.get('edit_profile') in INTERNALS and standard_core_matches(c),
         'E_SCOPE','This exact workspace is historical/other authority; no silent standard migration')
    need(not getattr(args,'language_profile',None) and not getattr(args,'core_explicit',False) and not getattr(args,'core_sha256',None)
         and not (args.command=='query'and getattr(args,'core',None)),
         'E_INPUT','Bind 0.1 uses the accepted exact authority; no alternate core/profile override')
    return c

def native_dispatch(args,*,Workspace,exact_config,read_json,cli,publish_files,need):
    if args.command!='compile' or not getattr(args,'workspace',None):return None
    c=exact_config(args.workspace)
    if c.get('edit_profile') not in INTERNALS:return None
    need(c.get('edit_profile') not in (VIRTUAL,CLOSED,ATOMIC,RESULT_CLOSED,RESULT_LIFECYCLE,RESULT_PORT_LIFECYCLE),'E_TARGET_UNSUPPORTED','Explicit virtual, closed callable or atomic scope supports independently approved interpreted execution only; no native fallback')
    need(c.get('core_sha256') in (CORE_SHA,FLOAT_CORE_SHA) and args.pin is not None,'E_PIN','Exact accepted Bind 0.1 workspace/core and ProgramPin required')
    need(not args.core_explicit and not args.native_resource_report and all(x is None for x in (args.language_profile,args.core_sha256,args.root,args.checked_evidence,args.executable_fuel,args.native_max_frames))
         and args.target in (None,'x86_64','amd64')and args.emit in (None,'shared-native-executable'),
         'E_TARGET_UNSUPPORTED','Bind 0.1 candidate native scope: exact Linux AMD64 executable and original Gate; no object, override, fallback or separate evidence transport')
    # Existing single accepted-source driver performs a fresh complete Gate,
    # translates the same checked source, compiles real ELF and runs each case.
    if c.get('core_sha256')==FLOAT_CORE_SHA:
        float_module(need)
        workspace=Workspace(c)
        try:
            if c.get('float_editor_sha256')==FLOAT_EDITOR_SHA:
                float_editor_module(need);import standard_float_editor_native as native
            else:import standard_float_native as native
        finally:workspace.close()
        x,rc=native.invoke(args,Workspace=Workspace,exact_config=exact_config,read_json=read_json,cli=cli,publish_files=publish_files)
    elif c.get('local_closed_data_engine_sha256')==CLOSED_CAPTURE_RETIREMENT_SHA:
        workspace=Workspace(c)
        try:import closed_capture_retirement_native
        finally:workspace.close()
        x,rc=closed_capture_retirement_native.invoke(args,Workspace=Workspace,exact_config=exact_config,read_json=read_json,cli=cli,publish_files=publish_files)
    elif c.get('local_closed_data_engine_sha256')==CLOSED_CAPTURE_SIGNATURE_SHA:
        workspace=Workspace(c)
        try:import closed_capture_signature_native
        finally:workspace.close()
        x,rc=closed_capture_signature_native.invoke(args,Workspace=Workspace,exact_config=exact_config,read_json=read_json,cli=cli,publish_files=publish_files)
    elif c.get('local_closed_data_engine_sha256')==LOCAL_CLOSED_EDITOR_SHA:
        workspace=Workspace(c)
        try:import local_closed_editor_native
        finally:workspace.close()
        x,rc=local_closed_editor_native.invoke(args,Workspace=Workspace,exact_config=exact_config,read_json=read_json,cli=cli,publish_files=publish_files)
    elif c.get('local_closed_data_engine_sha256') is not None:
        import hashlib
        need(hashlib.sha256((Path(__file__).parent/'local_closed_native.py').read_bytes()).hexdigest()=='7dc493d42910cc85c0d277afba6dfefaecebf5c4406ef17ac978c5350f0d9ceb','E_ENGINE','exact pinned local closed native adapter')
        workspace=Workspace(c)
        try:import local_closed_native
        finally:workspace.close()
        x,rc=local_closed_native.invoke(args,Workspace=Workspace,exact_config=exact_config,read_json=read_json,cli=cli,publish_files=publish_files)
    elif c['edit_profile']==LOCK_REVISION:
        workspace=Workspace(c)
        try:from standard_upgrade_project import compile_authority
        finally:workspace.close()
        x,rc=compile_authority(args,Workspace=Workspace,exact_config=exact_config,read_json=read_json,publish_files=publish_files)
    else:
        import large_workspace_native
        args.cache=False
        x,rc=large_workspace_native.invoke(args,Workspace,exact_config,read_json,cli,publish_files)
    if not rc and x.get('ok'):
        x['standard']=standard_meta(c['edit_profile'],pure_float=c.get('core_sha256')==FLOAT_CORE_SHA,float_editor=c.get('float_editor_sha256')==FLOAT_EDITOR_SHA,local_closed_data=c.get('local_closed_data_engine_sha256') is not None,local_closed_editor=c.get('local_closed_data_engine_sha256') in (LOCAL_CLOSED_EDITOR_SHA,CLOSED_CAPTURE_SIGNATURE_SHA,CLOSED_CAPTURE_RETIREMENT_SHA),closed_capture_signature=c.get('local_closed_data_engine_sha256') in (CLOSED_CAPTURE_SIGNATURE_SHA,CLOSED_CAPTURE_RETIREMENT_SHA),closed_capture_retirement=c.get('local_closed_data_engine_sha256')==CLOSED_CAPTURE_RETIREMENT_SHA)
    return x,rc

def describe(args,*,Workspace,exact_config,read_json,sha,need):
    c=exact_config(args.workspace)
    need(c.get('kind')=='flat'and c.get('edit_profile') in INTERNALS and standard_core_matches(c),
         'E_SCOPE','Exact Bind 0.1 accepted authority required; historical profile is not automatically standard compliant')
    w=Workspace(c,write=False)
    try:
        if c.get('core_sha256')==FLOAT_CORE_SHA:query=float_module(need).query
        elif c['edit_profile']==RESULT_PORT_LIFECYCLE:from standard_callable_port_lifecycle import query
        elif c['edit_profile']==RESULT_LIFECYCLE:from standard_callable_lifecycle import query
        elif c['edit_profile']==RESULT_CLOSED:from standard_closed_result import query
        elif c['edit_profile']==RESULT:from standard_direct_result import query
        elif c['edit_profile']==CLOSED:from standard_closed_callable import query
        elif c['edit_profile']==ATOMIC:from standard_atomic_direct import query
        elif c['edit_profile']==CALLABLE:from standard_direct_callable import query
        elif c['edit_profile']==VIRTUAL:from standard_direct_virtual import query
        elif c['edit_profile']==LOCK_REVISION:from standard_upgrade_project import query
        elif c['edit_profile']==LOCKED_DIRECT:
            if c.get('local_closed_data_engine_sha256')==CLOSED_CAPTURE_RETIREMENT_SHA:from standard_closed_capture_retirement_project import query
            elif c.get('local_closed_data_engine_sha256')==CLOSED_CAPTURE_SIGNATURE_SHA:from standard_closed_capture_signature_project import query
            elif c.get('local_closed_data_engine_sha256') is not None:from standard_local_closed_project import query
            elif c.get('definition_clone_editor_sha256')=='96d61e15ab4ffe75acc8453c3ebfe7280895e20d4ac6f90906980e187677cd29':from standard_locked_definition_move_project import query
            elif c.get('definition_clone_editor_sha256') is not None:from standard_locked_definition_clone_project import query
            else:from standard_locked_project import query
        elif c['edit_profile']==CLIPBOARD:from standard_clipboard_project import query
        elif c['edit_profile']==CONTROL_CLIPBOARD:from standard_control_clipboard_project import query
        elif c['edit_profile']==SIGNATURE_LIFECYCLE:from standard_signature_lifecycle import query
        elif c['edit_profile']==GRAPH_MOVE:from standard_graph_move import query
        elif c['edit_profile']==PROJECT_CLIPBOARD:from standard_project_clipboard import query
        elif c['edit_profile']==DEFINITION_MIGRATION:
            if c.get('definition_clone_editor_sha256') is not None:from standard_definition_clone_project import query
            else:from standard_existing_definition_project import query
        elif c['edit_profile']==DEFINITION:from standard_definition_project import query
        elif c['edit_profile']==STATEMENT:from standard_statement_project import query
        elif c['edit_profile']==MULTI_EXPORTED:from standard_multi_entry_exported import query
        elif c['edit_profile']==MULTI_EDIT:from standard_multi_edit import query
        elif c['edit_profile']==MULTI:from standard_multi_entry import query
        elif c['edit_profile']==ROLE_CONTROL:from role_control_profile import query
        elif c['edit_profile']==DIRECT_LARGE:
            if c.get('typed_signature_editor_sha256') is not None:from standard_typed_signature_project import query
            else:from standard_direct_large import query
        elif c['edit_profile']==DIRECT:from direct_port_project import query
        else:from unified_project_profile import query
        pin=read_json(args.pin);s=w.read(pin,args.historical)
        q=query(s,{'relation':'standard-project','max_bytes':65536})
        g=s['gate'];w.impl.engine.verify_pins()
        need(q['program']==pin and sha(s['source'])==pin['source_sha256'] and s['source']['schema']==SOURCE_SCHEMA
             and g['program_sha']==pin['source_sha256'] and q['transport_source_sha256']==g['transport_source_sha256']
             and g['checked']['source_sha256']==g['transport_source_sha256']
             and g['spec_sha']==w.impl.policy.hash and g['status']=='tested',
             'E_PIN','Exact current standard source/transport/independent Gate differs')
        from standard_capabilities import current,pack
        if c.get('core_sha256')==FLOAT_CORE_SHA:
            float_impl=float_editor_module(need) if c.get('float_editor_sha256')==FLOAT_EDITOR_SHA else float_module(need)
            capabilities=float_impl.capabilities(args,w,s,pin,q)
        elif c.get('local_closed_data_engine_sha256') is not None:
            if c['local_closed_data_engine_sha256']==CLOSED_CAPTURE_RETIREMENT_SHA:
                import hashlib
                need(hashlib.sha256((Path(__file__).parent/'closed_capture_retirement_cli.py').read_bytes()).hexdigest()==CLOSED_CAPTURE_RETIREMENT_CLI_SHA,'E_ENGINE','exact retirement CLI')
                from closed_capture_retirement_cli import capabilities as local_capabilities
            elif c['local_closed_data_engine_sha256']==CLOSED_CAPTURE_SIGNATURE_SHA:
                import hashlib
                need(hashlib.sha256((Path(__file__).parent/'closed_capture_signature_cli.py').read_bytes()).hexdigest()==CLOSED_CAPTURE_SIGNATURE_CLI_SHA,'E_ENGINE','exact new closed signature CLI')
                from closed_capture_signature_cli import capabilities as local_capabilities
            elif c['local_closed_data_engine_sha256']==LOCAL_CLOSED_EDITOR_SHA:from standard_local_closed_editor import capabilities as local_capabilities
            else:from standard_local_closed_project import capabilities as local_capabilities
            capabilities=local_capabilities(args,w,s,pin,q)
        else:capabilities=current(args,w,s,pin,q,query,sha,need)
        if c.get('atomic_leaf_batch_sha256') is not None:
            from standard_capabilities import ABSENT,GATE
            for row in capabilities['features']:
                if row['id'] in ('native_compile','direct_scalar_native'):
                    row.update(status=ABSENT,note_zh='原子叶批量编辑器的原生兼容性尚未验证；旧工程不变。');row.pop('evidence',None);row.pop('original_route',None);row.pop('required_inputs',None)
            capabilities['atomic_leaf_batch']={'status':GATE,'operation':'standard_replace_leaves_v1','maximum_edits':8,'requires_explicit_original_pin_and_old_node_sha':True,'original_gate_and_cas_required':True,'automatic_merge':False}
        result={'ok':True,'program':pin,'standard':standard_meta(c['edit_profile'],pure_float=c.get('core_sha256')==FLOAT_CORE_SHA,float_editor=c.get('float_editor_sha256')==FLOAT_EDITOR_SHA,local_closed_data=c.get('local_closed_data_engine_sha256') is not None,local_closed_editor=c.get('local_closed_data_engine_sha256') in (LOCAL_CLOSED_EDITOR_SHA,CLOSED_CAPTURE_SIGNATURE_SHA,CLOSED_CAPTURE_RETIREMENT_SHA),closed_capture_signature=c.get('local_closed_data_engine_sha256') in (CLOSED_CAPTURE_SIGNATURE_SHA,CLOSED_CAPTURE_RETIREMENT_SHA),closed_capture_retirement=c.get('local_closed_data_engine_sha256')==CLOSED_CAPTURE_RETIREMENT_SHA,concrete_data=c.get('multi_data_root_sha256') is not None),'capabilities':capabilities,'implementation':{'core_sha256':c['core_sha256'],'internal_adapter':c['edit_profile'],**({'float_editor_sha256':c['float_editor_sha256']}if c.get('float_editor_sha256') is not None else {}),**({'definition_clone_editor_sha256':c['definition_clone_editor_sha256']}if c.get('definition_clone_editor_sha256') is not None else {}),**({'typed_literal_editor_sha256':c['typed_literal_editor_sha256']}if c.get('typed_literal_editor_sha256') is not None else {}),**({'typed_signature_editor_sha256':c['typed_signature_editor_sha256'],'typed_signature_scope':'explicit_static_declared_collection_role_or_existing_generic_ref'}if c.get('typed_signature_editor_sha256') is not None else {}),
            **({'multi_data_root_sha256':c['multi_data_root_sha256'],'multi_data_root_scope':'concrete_data_source_independent_IR_and_explicit_schema5_single_image'}if c.get('multi_data_root_sha256') is not None else {}),**({'local_closed_data_engine_sha256':c['local_closed_data_engine_sha256'],'local_closed_data_scope':('concrete data root, exact captured retirement; exact current native; lock upgrade not admitted'if c['local_closed_data_engine_sha256']==CLOSED_CAPTURE_RETIREMENT_SHA else 'concrete data root, bounded scalar edit and explicit closed capture signature; exact current native; lock upgrading not admitted'if c['local_closed_data_engine_sha256']==CLOSED_CAPTURE_SIGNATURE_SHA else 'concrete data root; bounded local scalar graph editing and exact current native; lock upgrading not admitted'if c['local_closed_data_engine_sha256']==LOCAL_CLOSED_EDITOR_SHA else 'concrete data root; graph editing and lock upgrading not admitted'),'proof_sha256':sha(g['local_closed_data_proof'])}if c.get('local_closed_data_engine_sha256') is not None else {}),'source_schema':SOURCE_SCHEMA,'checked_ir_sha256':g['checked']['checked_ir_sha256'],
            'approved_spec_sha256':g['spec_sha'],'stored_gate_sha256':sha(g),'finite_case_count':len(g['cases']),
            'fresh_execution':False,'scope':'exact accepted source and stored actual Gate; no claim of all inputs',**({'virtual_execution_scope_sha256':g['virtual_execution_scope_sha256'],'state_publish_scope':g['state_publish_scope']}if c['edit_profile'] in (VIRTUAL,ATOMIC) else {}),**({'closed_callable_scope_sha256':g['closed_callable_scope_sha256']}if c['edit_profile'] in (CLOSED,RESULT_CLOSED,RESULT_LIFECYCLE,RESULT_PORT_LIFECYCLE) else {})},
            'project':q,'read_scope':'full canonical metadata/transport validation, not sparse index'}
        if c.get('atomic_leaf_batch_sha256') is not None:result['implementation']['atomic_leaf_batch_sha256']=c['atomic_leaf_batch_sha256']
        return pack(args,result),0
    finally:w.close()

def preflight(args,*,root,cli,read_json,rawsha,sha,canon,file_pin,get_flat_project,need):
    """Read-only canonical source type/check admission, not a business Gate.

    Use the same actual StandardProfile validators and exact existing checker.
    The derived lower transport is bounded and ephemeral; it is never a
    second persisted or editable source.
    """
    if getattr(args,'role_control',False) and args.command=='check':need(getattr(args,'standard',None)==STANDARD and getattr(args,'source',None) is not None,'E_INPUT','--role-control check is explicit new canonical source preflight only')
    if args.command!='check'or not getattr(args,'standard',None)or not getattr(args,'source',None):return None
    import json,os,stat,subprocess,tempfile
    need(args.standard==STANDARD and not args.workspace and not args.package and not args.pin and not args.historical
         and all(getattr(args,k,None)is None for k in ('package_entry','library_lock','library_dir','language_profile','core_sha256','entry','root','checked_evidence'))
         and not args.core_explicit,
         'E_INPUT','Bind 0.1 source preflight validates only exact canonical root, no overrides, no historical/approved workspace claims')
    core=Path(root)/CORE_REL
    need(core.is_file()and rawsha(core)==CORE_SHA,'E_ENGINE','Exact installed Bind 0.1 checker unavailable; no fallback')
    st=args.source.stat();need(stat.S_ISREG(st.st_mode)and st.st_size<=8*1024*1024,'E_RESOURCE','Bounded ordinary canonical source required')
    digest=rawsha(args.source);s=read_json(args.source);need(rawsha(args.source)==digest,'E_STALE','Canonical source changed during read')
    need(not s.get('constraints'),'E_SCOPE','guarded source requires explicit independently approved execution policy and accepted workspace; no implicit state admission')
    implementation=source_implementation(s,need)
    if getattr(args,'role_control',False):
        need(implementation==DIRECT_LARGE and s.get('role_scope'),'E_SCOPE','explicit direct-static role-control source');implementation=ROLE_CONTROL
    get_flat_project(implementation)  # same real loader/import as accepted init
    if implementation==DIRECT_LARGE:
        f=float_module(need)
        if f.mentions(s):
            f.runtime_manifest()
            p=f.prepare_actual(s,f.CORE,1)
            need(rawsha(args.source)==digest and rawsha(f.CORE)==FLOAT_CORE_SHA,'E_STALE','source or exact Float implementation changed during preflight')
            return {'ok':True,'status':'standard_source_checked_not_business_accepted','standard':standard_meta(implementation,pure_float=True),'program':file_pin(s),'transport_program':file_pin(p['transport']),'transport_source_sha256':sha(p['transport']),'engine':{'sha256':FLOAT_CORE_SHA},'core':p['check'],'actual_independent_ir':p['independent'],'business_accepted':False,'workspace_created':False},0
    if implementation==ROLE_CONTROL:
        from role_control_profile import model
        wire,transport,*_=model(s)
    elif implementation==RESULT:
        from standard_large_project import views,locs,lower
        from standard_direct_result import wire_from_direct
        wire,_,_=wire_from_direct(s)
    elif implementation==CALLABLE:
        from standard_large_project import views,locs,lower
        from standard_direct_callable import wire_from_direct
        wire,_,_=wire_from_direct(s)
    elif implementation in (DIRECT_LARGE,STATEMENT):
        from standard_large_project import views,locs,lower
        from standard_direct_large import wire_from_direct
        wire,_,_=wire_from_direct(s)
    elif implementation==DIRECT:
        from unified_project_profile import views,locs,lower
        from direct_port_project import wire_from_direct
        wire,_,_=wire_from_direct(s)
    else:
        from unified_project_profile import views,locs,lower
        wire=s
    from typed_bundle_profile import eligibility
    if implementation!=ROLE_CONTROL:
        orig,defs=views(wire);locs(wire,orig,defs);transport=lower(wire)
    rootdef,_=eligibility(transport);tsha=sha(transport)
    with tempfile.TemporaryDirectory(prefix='bind-standard-preflight-')as d:
        p=Path(d)/'transport.json';p.write_bytes(canon(transport))
        try:
            r=subprocess.run([str(cli),'check','--source',str(p),'--core',str(core),'--core-sha256',CORE_SHA],
                             capture_output=True,timeout=60,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
            x=json.loads(r.stdout)
        except subprocess.TimeoutExpired:
            need(False,'E_RESOURCE','Actual standard preflight checker timed out')
        except (ValueError,OSError):
            need(False,'E_ENGINE','Actual standard checker returned no valid bounded result')
        if r.returncode or not x.get('ok'):
            return {'ok':False,'code':x.get('code',x.get('core',{}).get('code','E_TYPE')),
                    'error':x.get('error',x.get('core',{}).get('message','Actual exact checker refused canonical transport')),
                    'standard':standard_meta(implementation),'program':file_pin(s),'transport_source_sha256':tsha,'business_accepted':False},1
        c=x['core']
        need(x['engine']['sha256']==CORE_SHA and c.get('entry')==rootdef and c.get('source_sha256')==tsha
             and c.get('effect_mask')==0 and c.get('requires_atomic')is False and c.get('may_pause')is False
             and c.get('checked_ir_serializable')is True and c.get('independent_transport_verified')is True
             and isinstance(c.get('checked_ir_sha256'),str),
             'E_TARGET_UNSUPPORTED','Canonical source requires unsupported effects or lacks exact checked transport evidence; no alternate core')
        need(rawsha(args.source)==digest and rawsha(core)==CORE_SHA,'E_STALE','Source or exact implementation changed during preflight')
        return {'ok':True,'status':'standard_source_checked_not_business_accepted','standard':standard_meta(implementation),
                'program':file_pin(s),'transport_program':x['program'],'transport_source_sha256':tsha,'engine':x['engine'],'core':c,
                'business_accepted':False,'workspace_created':False,'next':'Explicit init with original independent approved policy required for run/compile'},0
