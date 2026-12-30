"""Explicit local-source development on original locked direct graph and original Gate/CAS.

Never used by the official workspace loader. No historical runtime pin rewrite.
"""
from pathlib import Path
import hashlib,json,os,sys
from source_core_build import INPUTS_SHA,SCHEMA,raw,exact_file,canonical,digest,elf
import standard_locked_project as locked
import standard_direct_large as direct
import standard_large_project as up
import standard_pure_transport as pure
import typed_bundle_profile as tb
import standard_locked_import as locks
import library_lock as ll
from flat_profile import FlatEngine,file_sha,need

# Exact original component class chain. These are source/helper hashes, not
# private approvals, selected business fixtures or binary identity.
EXPECTED={
 'approval_projection':'5d1199fc3d98d792d3d652d84ea38a9977c9adab3eb313a460b5cf546a2ce17c',
 'constraint_metadata':'d2f29d213c5d30abb0b7cab70e1ee6386616d06ba04481438388b0e09ae767b2',
 'direct_port_project':'2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08',
 'locked_direct_project':'bfb2f9a0907f3fa77e043e1e068c33dfefd40c3952e6e456a039df54d394c14d',
 'locked_library_loader':'79dcd6a149814b855eb46c9e5e814bd1f61d165296469449f70014a28274459b',
 'locked_ordinary_import':'c19bc2ba0e3bb6c943b57aece4a1692dc287c3545c491e390d4c88f6453cb213',
 'profile_adapter':'ac79f4650d95bccec609c90bd89d10d7b4afe37db6f7bbc3277c443273e65137',
 'project_cas':'c5d28742efef77624942a6c10c791b1588b9f2be536bc94711af8d71677a09ae',
 'standard_legacy_bundle_nodes':'8de28cebade8c805ca6f050ab1b527b96a6248c7c82133c9da6ada846ade1714',
 'standard_pure_transport':'8e8d5f959965af26a1fe03d1a9872adaacb769e13717694b40ff5c9093904e86',
 'standard_semantic_nodes':'4fb2c2ad4e7f5f5d18c95469705245e2a4f24524fd0f3b2fb4e96d2c5098e4c8',
 'typed_bundle_locator':'9f1cbc7d029493edec53f93208052bc21d947b7399b9a1d794f3eea8f8881b4c',
 'typed_bundle_profile':'3214767dae7849b7681659bda7ac974a562a55f523d66a630f51f50c33beaf94',
 'typed_bundle_semantic_view':'9709ee35dbdf40c98eff0481c73d9d3cd27a6ec255b8e92c9c917fc127aa7681',
 'unified_node_allocator':'3236523acac5eb729739e24f84de1733ef043185e14b6b08adf470c49b223944',
 'unified_port_allocator':'7b3aa4c71125b225d577a47a5f9c58fa9881561deca42df910bdc56e8d84dd1c',
 'unified_project_profile':'8313dd3fe0b03535e23ed60cfecf8d9e7e023bb624f6d8be8a1fe4fd667644ae',
 'unified_role_lifecycle':'cd05e9abb8970b5590a3a755a9cf4c72959a43d0a37939c9ef550c5cebd9a18a',
 'unified_role_lower':'b2a14ae15eaca126976d65270cf8c1b687cf0f83075db08fba07cbed28ac4ee1',
 'unified_role_projection':'2e8d856efa3629e8bffa6a7fc68651320766f648a357f9e017a8ff940c0eea50',
 'unified_typed_bundle_node':'64d4dac83c8a11438666f7174a74e1655f1946e088c3319b3ccf0e2e06dde9f9',
}
def load_attestation(path,expected):
 # Trust boundary: explicit developer-reviewed raw local descriptor digest,
 # not an unforgeable signature. Only our real builder can establish the
 # actual rebuild by running the recipe. A stranger claiming this JSON is
 # not a trusted producer; never auto-discover or grant it authority.
 import re
 issha=lambda x:type(x)is str and re.fullmatch(r'[0-9a-f]{64}',x)is not None
 p=exact_file(path);need(p.name=='attestation.json' and issha(expected) and raw(p)==expected and p.stat().st_size<=65536,'E_PIN','explicit exact reviewed trusted local build descriptor SHA required')
 from project_policy_transition_review import parse
 d=parse(p.read_bytes());core=exact_file(p.parent/'bind-core');proof=exact_file(p.parent/'compatibility.json');vm=exact_file(p.parent/'vm.cpp')
 fields={'schema','language_standard','source_inputs_sha256','cc','cxx','recipe','make_sha256','sh_sha256','system_headers_not_independently_locked','core_sha256','core_bytes','compatibility_sha256','vm_source_sha256','official_equivalence_claimed','authority_granted','native_target_admitted','existing_core_exact_reproduced'}
 need(type(d)is dict and set(d)==fields and d['schema']==SCHEMA and d['language_standard']=='bind-0.1' and d['source_inputs_sha256']==INPUTS_SHA and d['recipe']=='original V55 source chain and Makefile build/bind-core with explicit local CC/CXX','E_PIN','exact local source descriptor schema/recipe')
 need(all(issha(d[k])for k in ('make_sha256','sh_sha256','core_sha256','compatibility_sha256','vm_source_sha256'))and type(d['core_bytes'])is int and 0<d['core_bytes']<=64*1024*1024 and type(d['existing_core_exact_reproduced'])is bool and d['system_headers_not_independently_locked']is True and all(d[k]is False for k in ('official_equivalence_claimed','authority_granted','native_target_admitted')),'E_PIN','strict local descriptor field types/scope')
 for n in ('cc','cxx'):
  t=d[n];need(type(t)is dict and set(t)=={'sha256','version','observed_compiler_components'}and issha(t['sha256'])and type(t['version'])is str and 0<len(t['version'])<=512 and type(t['observed_compiler_components'])is dict and set(t['observed_compiler_components'])<={'cc1','cc1plus','as','ld','libz.a'},'E_PIN','strict local toolchain descriptor')
  for z in t['observed_compiler_components'].values():need(type(z)is dict and set(z)=={'sha256','bytes'}and issha(z['sha256'])and type(z['bytes'])is int and z['bytes']>0,'E_PIN','strict observed local toolchain component')
 need(d['core_sha256']==raw(core) and d['core_bytes']==core.stat().st_size and os.access(core,os.X_OK) and d['compatibility_sha256']==raw(proof) and d['vm_source_sha256']==raw(vm)=='bd41344809ce74628cb87319178e90313224ff88eaf6986d9d8d595d3df6ac99','E_PIN','actual core/probe/source bytes differ')
 elf(core);need(proof.stat().st_size<=65536,'E_PIN','bounded compatibility receipt')
 v=parse(proof.read_bytes());need(type(v)is dict and set(v)=={'schema','fixture_sha256','checked_ir_sha256','pairs','missing_target_refused','missing_target_code','not_all_inputs_proved'} and v['schema']=='bind-local-source-core-compatibility-probe-v1' and issha(v['fixture_sha256'])and issha(v['checked_ir_sha256'])and v['missing_target_refused']is True and type(v['missing_target_code'])is str and 0<len(v['missing_target_code'])<=128 and v['not_all_inputs_proved']is True and type(v['pairs'])is list and len(v['pairs'])==3,'E_ENGINE','strict compatibility receipt')
 for row,n in zip(v['pairs'],(-12,0,17)):
  need(type(row)is dict and set(row)=={'input','value','ticks'}and type(row['input'])is int and row['input']==n and type(row['value'])is int and row['value']==2*n+3 and type(row['ticks'])is int and row['ticks']>0,'E_ENGINE','independent local compatibility example mismatch')
 from source_core_build import fixture
 need(v['fixture_sha256']==digest(fixture()),'E_PIN','compatibility fixture identity differs')
 return p,core,proof,vm,d

def require_scope(s):
 wire,_,_=direct.wire_from_direct(s)
 need(wire.get('types')=={} and wire.get('role_scope')==[],'E_SCOPE','source-local development only role-free ordinary locked package')
 tb.eligibility(up.bundle(wire))
 # The original pure transport checks effects and independent checked IR.
 # Restrict direct dynamic callables and advanced source types separately.
 orig,defs=up.views(wire)
 for f in defs.values():
  for _,k,x in up.bn.walk(f):
   if k=='expr':need(x.get('op')not in ('closure','invoke','host_call'),'E_SCOPE','source-local dynamic callable or host operation not admitted')
 return s

class LocalEngine(locked.Engine):
 def __init__(self,policy,attestation,expected):
  p,core,proof,vm,doc=load_attestation(attestation,expected)
  need(policy.doc['ordinary_rule_pins'] is None and 'execution'not in policy.doc,'E_SCOPE','local source pure independent case policy only')
  # Do not call BundleEngine.__init__, which correctly requires official
  # historical core SHA. Retain its exact unchanged methods and every
  # component pin; initialize the original FlatEngine with the explicitly
  # reviewed locally built raw artifact and add distinct component pins.
  FlatEngine.__init__(self,policy,core,doc['core_sha256'])
  extras={'typed_bundle_profile':Path(tb.__file__).resolve(),'typed_bundle_locator':Path(tb.locator.__file__).resolve(),'typed_bundle_semantic_view':Path(tb.semantic.__file__).resolve(),
   'standard_pure_transport':Path(pure.__file__).resolve(),'unified_project_profile':Path(up.__file__).resolve(),'unified_role_lower':Path(up.cr.__file__).resolve(),'unified_role_projection':Path(up.role_projection.__code__.co_filename).resolve(),'unified_role_lifecycle':Path(up.life.__file__).resolve(),'unified_node_allocator':Path(up.tn.__file__).resolve(),'unified_port_allocator':Path(up.tp.__file__).resolve(),'unified_typed_bundle_node':Path(up.bn.__file__).resolve(),'standard_semantic_nodes':Path(up.bn.semantic_nodes.__code__.co_filename).resolve(),'standard_legacy_bundle_nodes':Path(up.bn.legacy.__file__).resolve(),
   'direct_port_project':Path(direct.__file__).resolve(),'locked_direct_project':Path(locked.__file__).resolve(),'locked_ordinary_import':Path(locks.__file__).resolve(),'locked_library_loader':Path(ll.__file__).resolve()}
  self.components.update(extras);self.pins.update({k:file_sha(v)for k,v in extras.items()})
  need({k:v for k,v in self.pins.items()if k!='core_sha256'}==EXPECTED,'E_ENGINE','original locked direct source components differ from exact reviewed identity')
  import source_core_build
  new={'local_source_adapter':Path(__file__).resolve(),'local_source_builder':Path(source_core_build.__file__).resolve(),'local_source_build_inputs':Path(source_core_build.__file__).resolve().parent/'SOURCE-CORE-INPUTS.json','local_source_attestation':p,'local_source_compatibility':proof,'local_source_vm':vm}
  self.components.update(new);self.pins.update({k:file_sha(v)for k,v in new.items()})
  need(self.pins['local_source_attestation']==expected,'E_PIN','local source attestation changed')
  self.verify_pins()
 def prepare(self,s,rev):
  require_scope(s)
  return super().prepare(s,rev)

class LocalProfile(locked.LockedDirectProfile):
 def __init__(self,policy,attestation,expected):
  self.policy=policy;self.engine=LocalEngine(policy,attestation,expected);self.initial_lock_provenance=None;self.before_snapshot=None
 def snapshot(self,source,rev,id,parent,receipt,report):
  s=super().snapshot(source,rev,id,parent,receipt,report)
  if self.before_snapshot is not None:self.before_snapshot(s)
  return s
 def initialize(self,s):
  require_scope(s);return super().initialize(s)
 def verify_snapshot(self,s):
  require_scope(s['source']);return super().verify_snapshot(s)
 def plan(self,s,req):
  need(req.get('op')=='standard_replace_leaf_v1','E_SCOPE','source-local development supports actual ordinary scalar leaf edits only')
  return super().plan(s,req)
