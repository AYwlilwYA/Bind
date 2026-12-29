"""Approval precondition for ordinary checked constraint objects.
No new authority or checker. Takes *actual admitted* flat schema1/source
constraint metadata from the existing public core. Computes a rule closure
pin independently of the observed implementation closure. Approved version is
external trusted immutable input; deriving a proposed pin never approves it.
The actual commit boundary metadata will use the same mechanism once checker
and runtime admit it; this current helper proof deliberately does not invent a
checked transaction receipt or silently authorize unobserved cells.
"""
from __future__ import annotations
import copy,sys,json,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parents[1];ROOT=HERE.parent
from authority import Error,need,canon,sha,file_sha
CLI=ROOT/'bind-public-cli-next/bind';CORE=ROOT/'bind-unified-value-next/build-runtime/bind-core'
CORE_SHA='917349c29e1d98747fc2e628c1f2a7b7772d593728b7c18a4dc735ce8a41d073'
# Reuse the actual existing validated checked constraint projection. No second
# parser, type/effect inference, transitive dependency scanner or evaluator.
sys.path.insert(0,str(ROOT/'bind-object-model-unify'))
sys.path.insert(0,str(CLI.parent))
from constraint_view import rows_from_checked
from experiments.object_view import Error as ViewError

def actual_check(source,*,cli=CLI,core=CORE,core_sha256=CORE_SHA,cli_sha256=None):
 """Trusted host-selected public check, candidate detached, source not edited.
 The core executable pin is explicit; CLI pin comes from trusted deployment.
 Direct external file view is read-only and not a workspace ProgramPin approval.
 """
 cli=Path(cli);core=Path(core);need(cli_sha256 is not None and file_sha(cli)==cli_sha256 and file_sha(core)==core_sha256,'E_ENGINE','trusted actual checker identity changed')
 with tempfile.TemporaryDirectory(dir=HERE)as d:
  f=Path(d)/'candidate.bind.json';f.write_bytes(canon(source));r=subprocess.run([str(cli),'check','--source',str(f),'--core',str(core),'--core-sha256',core_sha256],capture_output=True,timeout=20);x=json.loads(r.stdout)
 need(file_sha(cli)==cli_sha256 and file_sha(core)==core_sha256,'E_ENGINE','trusted actual checker changed');need(r.returncode==0 and x.get('ok')is True and x.get('core',{}).get('ok')is True,'E_ADMISSION',str(x)[:500]);need(x['engine']['sha256']==core_sha256 and x['program']['source_sha256']==sha(source) and x['core']['source_sha256']==sha(source),'E_PIN','actual check belongs to another source or core');return x

def interface(defn):
 return {'params':copy.deepcopy(defn['params']),'returns':copy.deepcopy(defn['returns']),'type_params':copy.deepcopy(defn.get('type_params',[])),'exits':copy.deepcopy(defn.get('exits',['value']))}

def dep_manifest(source,ids):
 need(isinstance(ids,list) and len(set(ids))==len(ids) and all(isinstance(k,str)and k in source['defs']for k in ids),'E_PIN','actual checker definition closure missing')
 return [{'def_id':k,'content_sha256':sha(source['defs'][k])}for k in sorted(ids)]

def projection(source,checked):
 """Input checked must come from actual trusted admission. Old flat profile
 only, explicit refusal of unimplemented commit/type/resource/projection
 schema. Future commit rows must carry actual AtomicID, exact observations,
 possible static write scope and host cell authority schema pin; never infer
 them from a raw declaration or effect bit alone.
 """
 need(source.get('schema')==1 and set(source)<= {'schema','entry','defs','constraints'},'E_PENDING','unsupported source edition/type/resource closure in approval projection')
 need(checked['program']['source_sha256']==sha(source) and checked['core']['source_sha256']==sha(source)and checked['ok'],'E_PIN','checked source identity differs')
 cs=source.get('constraints',{});need(isinstance(cs,dict),'E_SCHEMA','invalid constraints')
 if not cs:return {'source_sha256':sha(source),'engine_sha256':checked['engine']['sha256'],'rows':{}}
 need(all(c['boundary']in ('enter','return')for c in cs.values()),'E_PENDING','commit requires actual checked AtomicID/cell observation/allowed-write proof; not admitted by this legacy projection')
 try:rows=rows_from_checked(source,checked['core'],sha(source))
 except ViewError as e:raise Error(e.code,str(e))from e
 result={}
 for r in rows:
  id=r['id'];rel=cs[id];target=source['defs'][r['target']];pred=source['defs'][r['predicate']];pdeps=dep_manifest(source,r['predicate_dependencies']);tdeps=dep_manifest(source,r['target_dependencies'])
  need(pred['returns']=='bool','E_PIN','predicate is not ordinary Bool')
  # Current source has no standalone global type/role/resource declarations;
  # exact Def hashes include all local type syntax. Later shared admission
  # must provide canonical dependent type/resource/role/layout closure, not
  # claim these Def-only pins cover it.
  observation={'target':r['target'],'boundary':r['boundary'],'interface':interface(target),'predicate_interface':interface(pred),'checked_bindings':r['bindings']}
  rule={'constraint_id':id,'constraint_revision':r['constraint_revision'],'binding_sha256':sha(rel),'observation_interface_sha256':sha(observation),'predicate_closure_sha256':sha(pdeps),'semantics':{'source_schema':source['schema'],'core_sha256':checked['engine']['sha256'],'admission_profile':checked['core']['admission_profile']}}
  result[id]={'rule':rule,'rule_sha256':sha(rule),'predicate_dependencies':pdeps,'observed_implementation_dependencies':tdeps,'observed_implementation_sha256':sha(tdeps),'observation':observation,'grade':'actual_checked_source_pure_definition_closure_not_business_approval'}
 return {'source_sha256':sha(source),'engine_sha256':checked['engine']['sha256'],'checked_receipt_sha256':sha(checked),'rows':result}

def compare_approved(approved,external_approved_sha256,candidate):
 """Independent immutable approved versions are mandatory preconditions. The
 candidate cannot choose the external expected digest or remove a required ID.
 Implementations may change under approved rule pin; normative pin changes
 require reconfirmation. No automatic approval API and no external effects.
 """
 need(sha(approved)==external_approved_sha256 and approved.get('schema')=='bind-approved-constraint-pins-v1','E_POLICY','independent approved manifest pin mismatch')
 out=[];required=approved['rules'];need(isinstance(required,dict)and bool(required),'E_POLICY','empty approved rule set')
 for id,old in sorted(required.items()):
  new=candidate['rows'].get(id);reasons=[]
  if new is None:reasons=['required_constraint_missing']
  else:
   need(sha(old['rule'])==old['rule_sha256']and sha(new['rule'])==new['rule_sha256'],'E_PIN','rule pin digest invalid')
   reasons=[k for k in ('constraint_revision','binding_sha256','observation_interface_sha256','predicate_closure_sha256','semantics')if old['rule'][k]!=new['rule'][k]]
  if reasons:status='needs_reapproval'
  elif old['observed_implementation_sha256']!=new['observed_implementation_sha256']:status='retest_same_approved_rule'
  else:status='unchanged_rule_recheck_new_program_pin'
  out.append({'constraint_id':id,'approved_manifest_sha256':external_approved_sha256,'status':status,'changed_approved_components':reasons,'original_rule_sha256':old['rule_sha256'],'candidate_rule_sha256':new['rule_sha256']if new else None,'predicate_dependencies':new['predicate_dependencies']if new else []})
 for id in sorted(set(candidate['rows'])-set(required)):out.append({'constraint_id':id,'status':'local_unapproved_rule','approved_manifest_sha256':external_approved_sha256})
 return {'schema':'bind-constraint-approval-impact-v1','approved_manifest_sha256':external_approved_sha256,'candidate_source_sha256':candidate['source_sha256'],'rows':out,'pending_approval':any(x['status']=='needs_reapproval'for x in out),'admission':'approval_pin_check_not_runtime_constraint_success'}

def require_approved(report):
 if report['pending_approval']:
  e=Error('E_RECONFIRM','independently approved constraint relation or semantic rule closure changed');e.evidence=report;raise e
 return True

def before_publish_approved_constraints(*,base_pin,candidate_source,candidate_bindings,gate,approved_document,external_approved_sha256):
 """Single authority publication precondition, called by trusted candidate
 engine/Project.commit AFTER actual admission and before sealing/CAS.

 `candidate_source`/`candidate_bindings` are server-built canonical source and
 semantic relationship table, NOT request-supplied proof. `gate` is the actual
 existing candidate engine receipt. `approved_document` is the old immutable
 approved row verified against external host pin, NEVER candidate source.

 Legacy projects with no ordinary predicate bindings/approved rules preserve
 exact existing snapshot behavior. Active protected/source constraints fail
 closed until their actual admission/enforcement metadata is supplied. The
 legacy frozen bundle linker does not yet have the source/origin projection
 needed for guarded constraints; reject, not pretend stripping bindings works.
 This hook never commits, authorizes approvals, or supplies a predicate verdict.
 """
 need(sha(approved_document)==external_approved_sha256,'E_POLICY','independent approved document changed')
 need(set(base_pin)=={'store_id','revision','snapshot_sha256','source_sha256','source_schema'} and isinstance(base_pin['store_id'],str) and bool(base_pin['store_id']) and type(base_pin['revision'])is int and base_pin['revision']>0 and all(isinstance(base_pin[k],str)and len(base_pin[k])==64 for k in ('snapshot_sha256','source_sha256')),'E_PIN','real base authority ProgramPin required')
 need(isinstance(candidate_bindings,dict),'E_SCHEMA','authoritative constraint relation table required')
 manifest=approved_document.get('ordinary_rule_pins')
 source_bindings=candidate_source.get('constraints',{})
 if not candidate_bindings and not source_bindings and manifest is None:return None
 need(gate.get('program_sha')==sha(candidate_source),'E_PIN','candidate gate/source pin mismatch')
 # A source relation may be stored next to legacy bundle in the same snapshot;
 # until actual linker origin+guard-aware admission arrives, no false success.
 need(candidate_source.get('schema')==1 and candidate_bindings==source_bindings,'E_PENDING','actual flat guarded source/origin admission not integrated for this source edition')
 actual=gate.get('ordinary_constraints')
 need(isinstance(actual,dict)and actual.get('schema')=='bind-constraint-candidate-admission-v1' and actual.get('source_sha256')==sha(candidate_source) and actual.get('binding_sha256')==sha(candidate_bindings),'E_PENDING','actual guarded candidate check/enforcement metadata missing')
 # This field must be emitted by the trusted execution-admission pipeline,
 # not source. Current frozen bundle Engine.verify cannot make that assertion.
 need(actual.get('runtime_admission')=='same_program_constraint_aware_runtime_and_required_execution_passed','E_PENDING','no actual constraint-aware execution admission')
 p=projection(candidate_source,actual['checked']) # commit profile unknown => E_PENDING
 if manifest is not None:
  report=compare_approved(manifest,sha(manifest),p);require_approved(report)
 else:
  report={'schema':'bind-constraint-approval-impact-v1','rows':[{'constraint_id':id,'status':'local_unapproved_rule'}for id in sorted(p['rows'])],'pending_approval':False,'admission':'local constraints are not independently approved'}
 # Do NOT put future snapshot_sha inside snapshot. ProgramPin of candidate
 # can be emitted by the already existing outer publication only after seal.
 return {'schema':'bind-constraint-prepublication-v1','base_program':base_pin,'candidate_source_sha256':sha(candidate_source),'constraint_binding_sha256':sha(candidate_bindings),'independent_approved_document_sha256':external_approved_sha256,'checked_receipt_sha256':p['checked_receipt_sha256'],'rule_projection_sha256':sha(p),'impact':report,'scope':'approval precondition; execution/gates and existing CAS still required'}
