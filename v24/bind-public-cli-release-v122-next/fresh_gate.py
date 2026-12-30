"""Standalone fresh candidate dual-batch Gate computation (not a writer).

Actual original prepare and original full Gate semantics with existing
V138 detached AuditEngine and existing V137 independent source/IR runner.
No old result or prepared candidate input supplied. No Project creation,
approval or CAS. Caller tests may compare actual result afterward.
"""
import copy
import hashlib,importlib,pathlib,stat,time
from project_policy_transition_review import capture,canon,sha,need
CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
DRIVER='5907caab71ad222debd12704d1874d90ca7ca71f622f457cacc0a0295ec7720f'
AUDIT='715e30399fd9fe2865300dfab7302d4f3d8cbda1ed5a6a8fea49963296e87a79'
# Existing exact modules (including direct pure source inverse imports).
COMPONENTS={
 'project_batch_gate':AUDIT,
 'direct_translation_candidate':'1378c7c0149a4f1781533c9b468ab185611653cff2f4728b3a9b7745dd8dc769',
 'normalize_translation_candidate':'b3f3f75e4a2f5e8dbadacc9f0335735098c647c2abf20fc6efaa1ed014c28dd9',
 'standard_direct_large':'2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08',
 'standard_large_project':'8313dd3fe0b03535e23ed60cfecf8d9e7e023bb624f6d8be8a1fe4fd667644ae',
 'standard_bundle_nodes':'64d4dac83c8a11438666f7174a74e1655f1946e088c3319b3ccf0e2e06dde9f9',
 'standard_semantic_nodes':'4fb2c2ad4e7f5f5d18c95469705245e2a4f24524fd0f3b2fb4e96d2c5098e4c8',
 'standard_graph_move':'78dee46c59695f84357e0f16b302e08522b10c11cd0fd780e2adc92da300c433',
 'project_policy_transition_review':'73a1db0f9c4f5db375a83d1acce3420d2095655d856f4d0d428639fe0ae9648a',
 'typed_bundle_profile':'3214767dae7849b7681659bda7ac974a562a55f523d66a630f51f50c33beaf94',
 'standard_pure_transport':'8e8d5f959965af26a1fe03d1a9872adaacb769e13717694b40ff5c9093904e86',
}
def hexdigest(b):return hashlib.sha256(b).hexdigest()
def issha(x):return type(x)is str and len(x)==64 and all(c in '0123456789abcdef'for c in x)
def captures(paths,core,driver):
    """Exact explicit absolute installed paths, no guessing provider."""
    need(type(paths)is dict and set(paths)==set(COMPONENTS),'E_ENGINE','all exact named original adapter components required')
    watched={}
    for p,digest,mode in [(pathlib.Path(paths[m]),h,0o644)for m,h in COMPONENTS.items()]+[(core,CORE,0o755),(driver,DRIVER,0o755)]:
        need(p not in watched,'E_ENGINE','distinct exact component paths required')
        r=capture(p);need(hexdigest(r[0])==digest and stat.S_IMODE(r[1][2])==mode,'E_ENGINE','exact batch dependency bytes/mode required');watched[p]=r
    need(len({v[1][:2]for v in watched.values()})==len(watched),'E_ENGINE','distinct actual component inodes required')
    return watched
def ensure(watched):
    need(all(capture(p)==r for p,r in watched.items()),'E_STALE','exact detached batch implementation identity changed')
def compute(graph,original,source,revision,policy,core,driver,paths):
    """Actual fresh complete original Gate and evidence from new candidate.

    This function has no old snapshot/result, no precomputed Gate or
    caller-supplied prepared check. It performs actual original prepare
    once itself. No approval created; caller-supplied policy MUST already
    be explicitly independently approved for eventual external authority.
    This pure test function never publishes authority, even on success.
    """
    need(type(revision)is int and revision>=1,'E_INPUT','explicit exact prospective revision required')
    watched=captures(paths,core,driver)
    for n in COMPONENTS:
        m=importlib.import_module(n)
        need(pathlib.Path(m.__file__).absolute()==pathlib.Path(paths[n]),'E_ENGINE','exact actual imported original component path differs')
    ensure(watched)
    batch=importlib.import_module('project_batch_gate')
    flat=importlib.import_module('flat_profile')
    real_graph=importlib.import_module('standard_graph_move')
    need(graph is real_graph and type(original)is graph.Engine and type(policy)is flat.FlatPolicy and original.policy is policy and original.core==core and original.core_sha==CORE,'E_ENGINE','exact original ordinary graph engine and policy identity required')
    need(batch.DRIVER_SHA==DRIVER and batch.CORE_SHA==CORE,'E_ENGINE','exact original checked core and actual batch driver required')
    original.verify_pins();policy.verify()
    source_raw=canon(source);policy_raw=canon(policy.doc);pins_raw=canon(original.pins)
    candidate=copy.deepcopy(source)
    need(canon(candidate)==source_raw and sha(policy.doc)==policy.hash,'E_PIN','exact fresh canonical source and policy document required')
    # Additional every-original-component raw+mode+inode watch. If exact path
    # already watched, verify same installed bytes rather than alias.
    for name,p in original.components.items():
        p=pathlib.Path(p);r=capture(p)
        need(hexdigest(r[0])==original.pins[name],'E_ENGINE','exact original semantic dependency differs')
        if p in watched:need(watched[p]==r,'E_STALE','original dependency identity changed')
        else:watched[p]=r
    need(len({r[1][:2]for r in watched.values()})==len(watched),'E_ENGINE','distinct actual semantic component inodes required')
    def current():
        original.verify_pins();policy.verify();ensure(watched)
        need(canon(source)==source_raw and canon(candidate)==source_raw and canon(policy.doc)==policy_raw and canon(original.pins)==pins_raw,'E_STALE','fresh source, independent policy or original semantic pins changed')
    current()
    # Scope admission via original V138 exact pure source inverse, same
    # original finite policy. These checks do not infer any new permission.
    batch.pure_source(candidate);cases=batch.pure_policy(policy)
    need(type(cases)is list and 0<len(cases)<=256,'E_POLICY','complete original independently approved finite rules required')
    try:
        st=time.perf_counter();prepared=original.prepare(candidate,revision);prep_seconds=time.perf_counter()-st
        need(prepared['source_sha256']==sha(candidate)and prepared['revision']==revision and prepared['check']['revision']==revision and prepared['check']['checked_ir_sha256']==prepared['projection']['checked_ir_sha256']and prepared['check']['resolved_graph_sha256']==prepared['projection']['resolved_graph_sha256'],'E_PIN','fresh original actual prepared candidate differs')
        prepared_raw=canon(prepared)
        current()
        # This existing AuditEngine is a detached computation worker ONLY;
        # not attached to any Project/Profile database writer, no old Gate.
        engine=batch.AuditEngine(policy,core,CORE,driver)
        need(type(engine)is batch.AuditEngine and engine.pins==original.pins and engine.policy is policy,'E_ENGINE','same original semantic engine pins required')
        st=time.perf_counter();gate=engine.verify(candidate,prepared);verify_seconds=time.perf_counter()-st
        evidence=engine.last_batch
        current()
        need(canon(prepared)==prepared_raw and engine._batch_replay is None and gate['status']=='tested'and gate['program_sha']==sha(candidate)and gate['spec_sha']==policy.hash and gate['pins']==original.pins and gate['checked']==prepared['check']and gate['observed_guards']==[] and len(gate['cases'])==len(cases),'E_PIN','complete fresh original Gate required')
        need(evidence['schema']=='bind-explicit-batch-gate-evidence-v1'and evidence['case_count']==len(cases)and evidence['revision']==revision and evidence['checked_ir_sha256']==gate['checked']['checked_ir_sha256']and evidence['source_transport_sha256']==gate['checked']['source_sha256']and evidence['fresh_vm_each_case'] is True and evidence['actual_gate_sha256']==sha(gate),'E_PIN','complete fresh source and independently checked IR execution required')
        manifest={'schema':'bind-pure-case-batch-v1','cases':[{k:c[k]for k in ('id','entry','args')}for c in cases]}
        need(evidence['batch_raw_sha256']==sha(manifest),'E_PIN','exact complete ordered independent case manifest')
        for row,case in zip(gate['cases'],cases):
            run=row['actual']
            need(type(row)is dict and set(row)=={'id','entry','args_sha256','expected_sha256','actual_sha256','actual'}and row['id']==case['id']and row['entry']==case['entry']and row['args_sha256']==sha(case['args'])and row['expected_sha256']==sha(case['expected'])and row['actual_sha256']==sha(run['value'])==sha(case['expected'])and canon(run['value'])==canon(case['expected'])and run['ok'] is True and run['status']=='returned'and run['revision']==revision and run['checked_ir_sha256']==gate['checked']['checked_ir_sha256']and run['resolved_graph_sha256']==gate['checked']['resolved_graph_sha256'],'E_PIN','all original ordered independent exact typed cases consumed')
        need(type(evidence['runs'])is dict and set(evidence['runs'])=={'source','ir'},'E_PIN','both actual fresh execution paths required')
        for mode in ('source','ir'):
            r=evidence['runs'][mode]
            need(issha(r['output_sha256'])and type(r['case_count'])is int and r['case_count']==len(cases)and type(r['output_bytes'])is int and 0<r['output_bytes']<=16*1024*1024,'E_PIN','complete actual batch output digest and count')
        # Deterministic evidence separate from unchanged original Gate. No
        # timing or unverified external results in canonical proof.
        proof={'schema':'bind-epoch-fresh-pure-batch-evidence-v1','adapter_sha256':AUDIT,'driver_sha256':DRIVER,'core_sha256':CORE,'engine_pins_sha256':sha(original.pins),'source_sha256':sha(candidate),'source_transport_sha256':evidence['source_transport_sha256'],'policy_sha256':policy.hash,'revision':revision,'resolved_graph_sha256':gate['checked']['resolved_graph_sha256'],'checked_ir_sha256':evidence['checked_ir_sha256'],'case_count':len(cases),'batch_raw_sha256':evidence['batch_raw_sha256'],'source_batch_output_sha256':evidence['runs']['source']['output_sha256'],'ir_batch_output_sha256':evidence['runs']['ir']['output_sha256'],'actual_original_gate_sha256':sha(gate),'fresh_vm_each_case':True,'both_actual':True}
        current()
        return {'prepared':prepared,'gate':gate,'proof':proof,'actual_prepare_seconds':prep_seconds,'actual_verify_seconds':verify_seconds,'actual_batch':evidence,'authority_write':False,'new_approval_granted':False}
    finally:
        # A transport/validation/typed trap or wrong expected result is
        # never fallback/retry/acceptance. Dependency and raw source/policy
        # guards remain required even while unwinding an actual error.
        current()
