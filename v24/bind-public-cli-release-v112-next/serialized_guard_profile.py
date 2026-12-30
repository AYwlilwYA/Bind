"""Opt-in ordinary serializable guarded source authority on exact V19.
New engine/projection semantics require explicitly independently approved
rule pins; old in-memory guard approval must not be reused automatically.
"""
from __future__ import annotations
import copy,subprocess,tempfile,json,importlib.util
from pathlib import Path
from flat_profile import FlatEngine,FlatProfile,source_profile,approval,pin,sha,canon,need,Error,file_sha
PROFILE='serialized-guard-v1'
ROOT=Path(__file__).resolve().parent.parent
CORE=ROOT/'bind-native-v19-gc-resource-runtime-kit/shared/bind-core'
CORE_SHA='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
PROJECTION=ROOT/'bind-v5-constraint-projection-next/constraint_view_v5.py'
PROJECTION_SHA='1638820bafa5d6df6c5453428afe71617dcd0030009bf7ad34fc4540ccf671fd'

def projection(source,check,translated,core_sha,include_public=False):
    need(core_sha==CORE_SHA and file_sha(PROJECTION)==PROJECTION_SHA,'E_ENGINE','exact V19 schema5 guard projection required')
    spec=importlib.util.spec_from_file_location('_bind_serialized_guard_projector',PROJECTION);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    rows,proof=mod.project_file(source,check,translated,sha(source),core_sha)
    need(file_sha(PROJECTION)==PROJECTION_SHA,'E_ENGINE','schema5 guard projection changed')
    out={};cs=source['constraints']
    for r in rows:
        i=r['id'];rel=cs[i];t=source['defs'][r['target']];pred=source['defs'][r['predicate']]
        pd=approval.dep_manifest(source,r['predicate_dependencies']);td=approval.dep_manifest(source,r['target_dependencies'])
        need(pred['returns']=='bool','E_PIN','ordinary Bool predicate required')
        obs={'target':r['target'],'boundary':r['boundary'],'interface':approval.interface(t),'predicate_interface':approval.interface(pred),'checked_bindings':r['bindings']}
        rule={'constraint_id':i,'constraint_revision':r['constraint_revision'],'binding_sha256':sha(rel),'observation_interface_sha256':sha(obs),'predicate_closure_sha256':sha(pd),'semantics':{'source_schema':source['schema'],'core_sha256':core_sha,'admission_profile':check['admission_profile']}}
        out[i]={'rule':rule,'rule_sha256':sha(rule),'predicate_dependencies':pd,'observed_implementation_dependencies':td,'observed_implementation_sha256':sha(td),'observation':obs,'grade':'actual_checked_source_pure_definition_closure_not_business_approval'}
    checked={'ok':True,'program':{'source_sha256':sha(source)},'engine':{'sha256':core_sha},'core':check}
    need(set(out)==set(cs),'E_PIN','actual serialized guard relation coverage differs')
    result={'source_sha256':sha(source),'engine_sha256':core_sha,'checked_receipt_sha256':sha(checked),'rows':out,'serialized_guard_proof':proof}
    return (result,rows) if include_public else result

def translate(core,source,rev):
    need(file_sha(core)==CORE_SHA,'E_ENGINE','actual V19 core mismatch')
    with tempfile.TemporaryDirectory(prefix='serialized-guard-')as tmp:
        p=Path(tmp)/'source.json';p.write_bytes(canon(source))
        try:x=subprocess.run([str(core),'translate',str(p),'--expect-source-sha',sha(source),'--revision',str(rev)],capture_output=True,timeout=30)
        except subprocess.TimeoutExpired as e:raise Error('E_TIMEOUT','actual schema5 guard translation deadline')from e
    need(file_sha(core)==CORE_SHA and len(x.stdout)<=64*1024**2,'E_ENGINE','actual guard translation pin/size differs')
    z=json.loads(x.stdout);need(x.returncode==0 and z.get('ok')is True and z.get('revision')==rev and z.get('source_sha256')==sha(source),'E_PIN','same actual guard source/revision translation required');return z

class SerializedGuardEngine(FlatEngine):
    def __init__(self,policy,core,core_sha):
        need(core_sha==CORE_SHA,'E_ENGINE','explicit exact V19 serializable guard core required')
        need(policy.doc['ordinary_rule_pins'] is not None,'E_POLICY','explicit independent new serialized-guard rule manifest required')
        super().__init__(policy,core,core_sha)
        extra={'serialized_guard_profile':Path(__file__).resolve(),'serialized_guard_wire_projection':PROJECTION.resolve()}
        self.components.update(extra);self.pins.update({k:file_sha(v)for k,v in extra.items()});self.verify_pins()
        need(self.pins['serialized_guard_wire_projection']==PROJECTION_SHA,'E_ENGINE','guard wire projector pin differs')
    def prepare(self,source,revision):
        bindings=source_profile(source);need(bool(bindings),'E_SCOPE','explicit actual ordinary declared guard source required')
        # Real source checker plus lossless independently verified translate.
        # Existing FlatEngine.verify still executes every old configured case
        # and compares all actual runtime guard receipts against exact source.
        check=self.call(source,revision,'check');tr=translate(self.core,source,revision);self.verify_pins()
        proj,rows=projection(source,check,tr,self.core_sha,include_public=True);impact=self.policy.impact(proj)
        return {'check':check,'projection':proj,'impact':impact,'revision':revision,'source_sha256':sha(source),'public_rows':rows}

class SerializedGuardProfile(FlatProfile):
    def __init__(self,policy,core=CORE,core_sha=CORE_SHA):
        self.policy=policy;self.engine=SerializedGuardEngine(policy,core,core_sha)
    def initialize(self,source):
        g,r=super().initialize(source);return g,{**r,'editor_profile':PROFILE}
    def verify_snapshot(self,s):
        super().verify_snapshot(s);need(s['relation_report'].get('editor_profile')==PROFILE,'E_STORE','explicit serialized guard profile required')
        proof=s['gate']['projection']['serialized_guard_proof'];need(proof['checked_ir_sha256']==s['gate']['checked']['checked_ir_sha256'] and proof['source_sha256']==sha(s['source']) and s['gate']['observed_guards']==sorted(s['source']['constraints']),'E_PIN','actual serialized guard evidence differs')
    def plan(self,old,req):
        b,p,r=super().plan(old,req);r['editor_profile']=PROFILE;r['preview_token']=None if p['impact']['pending_approval']else sha({k:v for k,v in r.items()if k!='preview_token'})
        return b,p,r
    def validate(self,old,b,prepared,report):
        # New explicit wire-aware counterpart to frozen prepublication hook.
        # Every actual check/translation, approved rule digest, native/VM
        # observation binding remains exact; old in-memory projection unused.
        gate=self.engine.verify(b,prepared);self.policy.verify();actual=gate['ordinary_constraints'];proj=prepared['projection']
        need(gate['status']=='tested'and gate['program_sha']==sha(b) and gate['spec_sha']==self.policy.hash and gate['projection']==proj and gate['observed_guards']==sorted(b['constraints']),'E_GATE','actual serialized guard candidate Gate differs')
        need(actual['schema']=='bind-constraint-candidate-admission-v1' and actual['source_sha256']==sha(b)and actual['binding_sha256']==sha(b['constraints']) and actual['runtime_admission']=='same_program_constraint_aware_runtime_and_required_execution_passed'and sha(actual['checked'])==proj['checked_receipt_sha256'],'E_PIN','actual enforcement/approval admission receipt differs')
        proof=proj['serialized_guard_proof'];need(proof['checked_ir_sha256']==gate['checked']['checked_ir_sha256']and proof['source_sha256']==sha(b)and proof['core_sha256']==CORE_SHA and proof['independent_transport_verified'] is True,'E_PIN','actual checked guard wire proof differs')
        manifest=self.policy.doc['ordinary_rule_pins'];impact=approval.compare_approved(manifest,sha(manifest),proj);approval.require_approved(impact)
        seal={'schema':'bind-constraint-serialized-prepublication-v1','base_program':pin(old),'candidate_source_sha256':sha(b),'constraint_binding_sha256':sha(b['constraints']),'independent_approved_document_sha256':self.policy.hash,'checked_receipt_sha256':proj['checked_receipt_sha256'],'rule_projection_sha256':sha(proj),'impact':impact,'scope':'actual serializable source check, independent wire projection, original runtime obligations and CAS; no business approval inferred'}
        return gate,{**report,'state':'all_configured_gates_tested','prepublication':seal}

def propose(source,core,expected_sha):
    """Only proposed pins, never an approved policy or authority mutation."""
    need(expected_sha==CORE_SHA and file_sha(core)==CORE_SHA,'E_ENGINE','exact V19 core required')
    bindings=source_profile(source);need(bool(bindings),'E_SCOPE','ordinary declared guard source required')
    with tempfile.TemporaryDirectory(prefix='guard-proposal-')as d:
        p=Path(d)/'source.json';p.write_bytes(canon(source))
        q=subprocess.run([str(core),'check',str(p),'--expect-source-sha',sha(source),'--revision','1'],capture_output=True,timeout=30)
    need(file_sha(core)==CORE_SHA and q.returncode==0,'E_ENGINE','actual guard check failed/changed')
    x=json.loads(q.stdout);need(x.get('effect_mask')==0 and x.get('requires_atomic')is False,'E_SCOPE','only ordinary pure declared guards')
    z=projection(source,x,translate(core,source,1),expected_sha)
    return {'ok':True,'status':'proposed_not_approved','projection':z,'proposed_rules':z['rows'],'notice':'Independent owner must approve exact new rule semantics and positive case policy externally; no migration or grant.'}
