"""Read-only branch exploration within already authenticated source-local Project.
Never opens a second Store, accepts a new Pin, or changes local engine authority.
"""
from pathlib import Path
import importlib,os
from experiments.object_view import need,sha,canon
# Original pure model, checked branch helpers and lifecycle exact identities.
PINS={
 'ordinary_project_branch.py':'9f5e0677f7da157d9a741930caafe2d12f92064c7c3b5c6ee1f09b5190d51839',
 'project_policy_transition_review.py':'73a1db0f9c4f5db375a83d1acce3420d2095655d856f4d0d428639fe0ae9648a',
 'standard_ordinary_flow_query.py':'e05585b958830faa1058cb5a11661103db4839be6f389c95f9b6d6cab6e2a73b',
 'standard_ordinary_goal_diagnose.py':'7cf80885038bd8d7734a1b77a9b2fcb4d582f6901f1c2d21a2022b7367948965',
 'standard_ordinary_goal_scope.py':'7bd3fd6a95f71eeef5f737cf5a98b46693ccbe29b32962a9e2d245c07f2bac97',
 'standard_direct_context_observer.py':'c23834c23dfb2f6660315957b0b192a490d293aec2eb134761011976188584b5',
 'goal_direct_context.py':'e0091d8e3018e66575bdcc37e3e5843abb42d18d861efd899f2f354b451011be',
 'standard_local_closed_observed_flow.py':'c0b0947fa03d39b7f5bd4c906dffa8a6e2ffeae12960a5b7c5311e3f2a19a9bd',
 'observed_alignment.py':'2281e48a98bb41386515ca44c2decb76f11946c89b603242f33a7d08b8969661',
 'branch_witness.py':'0161d9b83e5cbbc4de04e126e2a56ac4234d3827c715944e65f6b971e21ab4dd',
 'call_flow_evidence.py':'14733febac403e748ebbed71499412bc2f2366e786f5fd74b2d40d319c150abf',
}
def load(here,captured,digest):
 need(all(p in captured and digest(captured[p][0])==h for n,h in PINS.items()for p in (here/n,)),'E_ENGINE','exact captured original local branch components')
 modules={}
 for n,h in PINS.items():
  m=importlib.import_module(n[:-3]);p=here/n
  need(Path(m.__file__).absolute()==p and p.resolve()==p and digest(p.read_bytes())==h,'E_ENGINE','exact imported local branch component '+n);modules[n[:-3]]=m
 b=modules['ordinary_project_branch'];obs=modules['standard_direct_context_observer'];ctx,life,outline=obs.components()
 need(all(m is modules[m.__name__]for m in (ctx,life,outline)),'E_ENGINE','exact original local trace verifier identities')
 return b,obs,ctx,life,outline,modules['branch_witness'],modules['standard_ordinary_flow_query']
def prepare(profile,snap,out,obs,ctx,watch):
 # LocalEngine was authenticated by the existing locator, attestation and
 # original Project. Never call the formal-only fixed-core admission path.
 engine=profile.engine;engine.verify_pins();core=engine.core;g=snap['gate'];rev=snap['revision'];src=snap['source']
 need(g['pins']==engine.pins==snap['engine_pins'] and g['spec_sha']==profile.policy.hash==snap['approved_spec_sha'] and g['program_sha']==sha(src)and engine.core_sha==engine.pins['core_sha256'] and obs.raw(core)==engine.core_sha,'E_PIN','authentic source-local checked source, original policy and attested core')
 transport=engine.lower(src);s=sha(transport);h=g['checked']['checked_ir_sha256']
 need(s==g['transport_source_sha256'],'E_PIN','exact original local Gate transport')
 out.mkdir(mode=0o700);sp=obs.save(out/'transport.json',transport)
 def run(name,argv):
  watch();z=obs.command(out,name,argv);watch();engine.verify_pins();return z
 base=[sp,'--expect-source-sha',s,'--revision',rev]
 ck=run('source-check',[core,'check',*base]);tr=run('source-translate',[core,'translate',*base])
 need(ck==g['checked']and tr is not None and sha(tr)==g['projection']['actual_translate_receipt_sha256']and tr['checked_ir_sha256']==h and tr['source_sha256']==s and tr['resolved_graph_sha256']==ck['resolved_graph_sha256'],'E_PIN','actual original local Gate static receipt differs')
 ir=tr['ir'];need(sha(ir)==h and ir['schema']==1,'E_SCOPE','exact checked plain acyclic scalar schema1 only')
 ip=obs.save(out/'checked-ir.json',ir)
 ic=run('independent-check-ir',[core,'check-ir',ip,'--expect-ir-sha',h,'--revision',rev])
 need(ic is not None and ic['source_kind']=='checked_ir_only'and ic['checked_ir_raw_sha256']==ic['checked_ir_sha256']==ic['input_raw_sha256']==h and ic['source_sha256']is None and ic['entry']==ck['entry']and ic['revision']==rev and ic['ports']==ck['ports']and ic['returns']==ck['returns']and ic['exits']==ck['exits']and ic['independent_transport_verified'] is True,'E_PIN','actual independently checked exact local IR differs')
 catalog=ctx.bind_catalog(None,{'source':src,'gate':g,'relation_report':{'identity_registry':snap['relation_report']['identity_registry']}},ir);obs.save(out/'catalog.json',catalog);watch()
 return {'catalog':catalog,'ir':ir,'sp':sp,'ip':ip,'s':s,'h':h,'core':core,'rev':rev,'check':ck,'resolved':ck['resolved_graph_sha256']}
def observe(a,profile,snap,pin,req,raw_request_sha,out,parent_id,modules,watch0):
 b,obs,ctx,life,outline,model,flow=modules
 need(type(a.searches)is int and 0<=a.searches<=1 and type(a.trace_limit)is int and 1<=a.trace_limit<=640,'E_INPUT','explicit 0 or 1 search and 1..640 trace bound')
 need(req is not None or a.searches==0,'E_INPUT','no search in static branch catalog')
 watch0();need(b.dirid(out.parent)==parent_id and not os.path.lexists(out),'E_OUTPUT','new exact local evidence directory')
 out.mkdir(mode=0o700);out_id=b.dirid(out)
 def watch():
  watch0();profile.engine.verify_pins();need(b.dirid(out)==out_id and b.dirid(out.parent)==parent_id,'E_STALE','private branch evidence directory changed')
 t=prepare(profile,snap,out/'checked',obs,ctx,watch)
 report=b.observe_catalog(t,snap,pin,profile.policy.doc,req,raw_request_sha,a,out,watch,model,life,outline,obs,
      {'local_core_sha256':profile.engine.core_sha,'local_build_attestation_sha256':profile.engine.pins['local_source_attestation'],
       'official_equivalence_claimed':False,'host_granted':False,'native_admitted':False,'source_local_read_only':True})
 report['schema']='bind.source-local-branch-v1'
 watch();obs.save(out/'branch-report.json',report);watch()
 return report
