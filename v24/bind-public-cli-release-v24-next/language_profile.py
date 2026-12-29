"""Explicit, narrow beginner/AI selector for exact V30 pure advanced core+kit.

No workspace migration, provider capability, fallback, or new language engine.
The normal public check/run/compile pipeline owns actual transport and output.
"""
from __future__ import annotations
import copy
PROFILE='pure-advanced-v30'
CORE_PATH='bind-v30-unified-core/bind-core-unified'
CORE_SHA='626cea87e5b4e6993f08cc2ea5333e09c0e456908c582dc85ceea7b965cef72c'
HELPER_PATH='bind-native-v30-unified-next/shared_native_compile.py'
HELPER_SHA='3e6a10623945ca7d4eeacbc22f8d3c746ef3abf4564e8ce46d6dcdfac8680146'
KIT_PATH='bind-native-v30-unified-next/kit/manifest.json'
KIT_SHA='79e46c96346e64bb70e3134d6c901d83f71103fb62ed816044b3c27f5923d8fd'
PERSISTENT_PROFILE='pure-persistent-v31'
PROFILES={PROFILE:(CORE_PATH,CORE_SHA,HELPER_PATH,HELPER_SHA,KIT_PATH,KIT_SHA),
          PERSISTENT_PROFILE:('bind-v31-persistent-map/bind-core-persistent-map','cba78d0a71328c3b036f55ec5f647837f3e7ffa0106c34f4de973444561e5c0e',
          'bind-native-v31-persistent-map-next/shared_native_compile.py','804ad27e1be7645240d9d824e82052709d0f54cec7c736fb47c827c938ea36e6',
          'bind-native-v31-persistent-map-next/kit/manifest.json','9ae661cd892f3596b72cdb4cc8bb02cb98cbbcba1dabd27238c72ac591274ef4'),
          'pure-collections-v32':('bind-v32-persistent-collections/bind-core-persistent-collections','83e4f4ec51eb9be8456561c6fe7731907ff6a025ddbbc64ba7ca24f31ca71969',
          'bind-native-v32-persistent-collections-next/shared_native_compile.py','bbb2e71ad443e8241266e59f52013ebc4c413160e6a62d65a6c1053b8a885c8f',
          'bind-native-v32-persistent-collections-next/kit/manifest.json','3187a0572f23c4e6a0b2e1c45be129694af916763b6f3326197ebfe5444bf732'),
          'pure-typed-exits-v33':('bind-v33-typed-exits/bind-core-typed-exits','6f6735d00c0423e9ef81f1e1a275c0e05e773a4ffa88be1cff62bdbc8bdc89d3',
          'bind-native-v33-typed-exits-next/shared_native_compile.py','f1d1c47866811669a8cb1676dcfeb3e5108a6bf5341211e472a337fd9c838bd9',
          'bind-native-v33-typed-exits-next/kit/manifest.json','961e2d053769a20dc05c4ca6871a9c48ce473eef4f763d0d0f451efd73ae631f')}

def configure(args,root,rawsha,need):
    selected=getattr(args,'language_profile',None)
    if not selected:
        # Retain old target requirement and default object output; only the
        # explicit named profile gets the convenience default native target.
        if args.command=='compile':
            need(args.target is not None,'E_INPUT','--target required without --language-profile')
            if args.emit is None:args.emit='object'
        return
    need(selected in PROFILES and args.command in ('check','run','compile'),'E_SCOPE','unknown named language profile')
    need(args.source is not None and args.workspace is None and not getattr(args,'package',None) and not args.historical and not args.root and not args.checked_evidence,'E_TARGET_UNSUPPORTED','pure-advanced-v30 is ordinary source only; no workspace/package/checked-IR authority override')
    need(not args.core_explicit and args.core_sha256 is None,'E_INPUT','choose named language profile OR explicit core/hash, never both')
    if args.command=='run':
        need(args.mode=='interpreted' and not args.scheduler and not args.allow_host and not getattr(args,'refine_roles',False) and not any(getattr(args,k,None) is not None for k in ('stdlib_input','stdlib_output','heap_objects','quantum','until','max_turns','trace_limit','cells','post','cancel','evidence_dir','approved_target','approved_target_sha256','target_case','target_occurrence','causal_evidence','causal_evidence_sha256','branch_evidence','branch_evidence_sha256')),'E_TARGET_UNSUPPORTED','named advanced pure execution uses ordinary synchronous interpreted values; no host/state/scheduler/trace profiles')
    if args.command=='compile':
        need(args.target in (None,'amd64','x86_64')and args.emit in (None,'shared-native-executable')and args.executable_fuel is None and args.native_max_frames is None and not args.native_resource_report,'E_TARGET_UNSUPPORTED','named advanced native supports only exact shared Linux AMD64 executable; no i386/legacy object/standalone ABI')
        if args.target is None:args.target='x86_64'
        if args.emit is None:args.emit='shared-native-executable'
    root=root.resolve()
    core_path,core_sha,helper_path,helper_sha,kit_path,kit_sha=PROFILES[selected]
    for path,digest in ((core_path,core_sha),(helper_path,helper_sha),(kit_path,kit_sha)):
        f=root/path
        need(f.resolve().is_relative_to(root)and f.is_file()and rawsha(f)==digest,'E_ENGINE','named profile exact component missing/differs: '+path)
    args.core=root/core_path;args.core_sha256=core_sha;args.core_explicit=True

def preflight(args,program,source,ws,work,invoke_core,need):
    # The caller already read one source object. Reuse precisely that object
    # and normal public checker before run/compile, not another file lookup.
    need(ws is None and type(source.get('schema'))is int and source['schema']==1 and not source.get('constraints'),'E_TARGET_UNSUPPORTED','named pure profile requires ordinary schema1 source without declared business guards')
    check=copy.copy(args);check.command='check'
    if not hasattr(check,'entry'):check.entry=None
    checked,rc=invoke_core(check,program,source,None,work)
    selected=args.language_profile
    _,core_sha,_,helper_sha,_,kit_sha=PROFILES[selected]
    meta={'id':selected,'core_sha256':core_sha,'native_kit_sha256':kit_sha,'native_helper_sha256':helper_sha,'scope':'ordinary_pure_synchronous_source_no_host_no_workspace_override'}
    checked['language_profile']=meta
    if rc or not checked['ok']:return checked,rc or 1
    c=checked['core']
    need(checked['engine']['sha256']==core_sha and checked['program']==program,'E_PIN','named profile actual checked source/core differs')
    need(c.get('effect_mask')==0 and c.get('requires_atomic')is False and c.get('may_pause')is False,'E_TARGET_UNSUPPORTED','selected entry does not have exact pure synchronous effect evidence')
    need(c.get('independent_transport_verified')is True and c.get('checked_ir_serializable')is True and isinstance(c.get('checked_ir_sha256'),str),'E_TARGET_UNSUPPORTED','selected entry lacks independently verified checked IR')
    args.language_profile_ir_sha256=c['checked_ir_sha256']
    meta['checked_ir_sha256']=args.language_profile_ir_sha256
    return checked,0

def require_ir(args,actual,need):
    if getattr(args,'language_profile',None):
        need(actual.get('checked_ir_sha256')==getattr(args,'language_profile_ir_sha256',None),'E_PIN','named profile checked IR changed before native publication or execution result')

def attach(args,result,meta,need):
    if not getattr(args,'language_profile',None):return result
    result['language_profile']=meta
    if result.get('ok'):
        need(result['engine']['sha256']==meta['core_sha256'],'E_PIN','named profile result core differs')
        require_ir(args,result.get('core',result),need)
    return result
