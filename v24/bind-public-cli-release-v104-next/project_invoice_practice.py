"""Narrow exact invoice-practice creation, not a second engine or detached evaluator."""
from pathlib import Path
import tempfile,os,stat,hashlib

PRODUCT='bind-v96-local-closed-data/example/'
SOURCES={
 'app.json':(PRODUCT+'app.json','8676ad9aa0923e6cdb6f385b704491ad98d67238dc23ea49adc710be7b7bde01'),
 'cases.json':(PRODUCT+'cases.json','c4372e5c9dd0422374c4f38782906f3465461faae909ae3921da277d35f8ef0e'),
 'expected.lock.json':(PRODUCT+'expected.lock.json','1826a1e08f208c8e1cddf9d8d0adae356405fdb422902177fa26a175ee011fce'),
 'Bind.Std@9.json':('v15-standard-library/stdlib/Bind.Std@9.json','5e5892f2fb0796284a59fe86fa95af7b5a9bd55972ba03e3310e7425e7e39d32'),
}
APP='8648c8e0159b35e481f4ad304c2ea2c6162746a89458c0655ab343ea9517b3d5'
LOCK='04e4d7d59d2ae7fdbc4b990c7e3bbc4a5e02f8513a99bb3de4a185c2cb36bfac'
IR='aa70bf04824b1464671d9ee9914b141e3e2fa763f83ab7c47baa03a3a917658f'
CLOSED='08425122e9b92a3846c59129105647089ed5943ca4a0000e068526a275023505'
STD='0e2c2add94c217565bd6d29af1b2d7380b558c4f107f7fb78ae292b960a161d9'
ENTRY='Example.InvoiceReport@1::main'

def need(ok,message,code='E_PIN'):
 if not ok:
  e=ValueError(message);e.code=code;raise e
def digest(b):return hashlib.sha256(b).hexdigest()
def exact_sources(w,H,root,cli):
 # Fixed original sample identities, plus actual current formal and scoped
 # rows if the installation is scoped. Never trust filename alone.
 formal=w.standard_core_manifest['files'];scope=None
 p=root/'SCOPED-MANIFEST.json'
 if os.path.lexists(p):
  need(p.is_file()and p.resolve()==p,'regular selected manifest required')
  s=H.read(p);need(s['original_manifest_sha256']==digest((cli.parent/'PACK-MANIFEST.json').read_bytes()),'selected original manifest differs')
  scope=s['files']
 files={}
 for name,(rel,h) in SOURCES.items():
  p=root/rel;r=formal[rel];need(p.is_file()and p.resolve()==p and p.is_relative_to(root),'regular original invoice member required')
  b=p.read_bytes();need(digest(b)==h==r['sha256']and len(b)==r['bytes']and oct(stat.S_IMODE(p.stat().st_mode))==r['mode'],'exact original invoice member differs: '+name)
  if scope is not None:need(scope.get(rel)==r,'exact selected invoice member differs: '+name)
  x=H.read(p);need(digest(p.read_bytes())==h,'invoice member changed during read')
  files[name]=(b,x)
 app=files['app.json'][1];cases=files['cases.json'][1];lock=files['expected.lock.json'][1];std=files['Bind.Std@9.json'][1]
 need(H.sha(H.canonical(app))==APP and H.sha(H.canonical(lock))==LOCK and H.sha(H.canonical(std))==STD,'exact canonical practice identity differs')
 need(len(cases)==6 and len({c['id']for c in cases})==6 and all(c['entry']==ENTRY for c in cases),'exact six synthetic practice cases required')
 need(lock=={'schema':'bind-library-lock-v1','packages':[{'id':'Bind.Std','version':'9','sha256':STD}]}and w.rows['Bind.Std@9']['canonical_sha256']==STD,'actual installed Std9 lock differs')
 return files

def validate_request(a,H,root,files):
 need(a.package is None and a.entry is None and a.args_file is None and a.from_directory is None and not a.archive and not a.archive_sha256 and not a.add and not a.library_upgrades,'Invoice practice cannot combine source/archive/upgrades','E_INPUT')
 dest=Path(a.directory).absolute()
 need(dest.name not in ('','.','..')and dest.parent.is_dir()and dest.parent.resolve()==dest.parent and not dest.resolve().is_relative_to(root)and not os.path.lexists(dest),'choose a new absent directory outside installation','E_OUTPUT')
 need(a.policy is not None and isinstance(a.approved_spec_sha256,str),'review independently supplied six-case policy and explicitly provide its canonical digest','E_INPUT')
 policy=H.read(a.policy)
 need(H.sha(H.canonical(policy))==a.approved_spec_sha256,'approved canonical policy SHA differs; review again','E_POLICY')
 # All six original input cases are explicit, but expectations come only
 # from the separately supplied policy and original Gate (not program output).
 cases=files['cases.json'][1];actual=policy.get('cases',[])
 need(policy.get('schema')=='bind-approved-flat-workspace-v1'and policy.get('revision')==1 and policy.get('ordinary_rule_pins')is None and 'execution'not in policy and isinstance(actual,list)and len(actual)==len(cases)and all(isinstance(c,dict)and set(c)=={'id','entry','args','expected'}for c in actual),'exact six independent practice inputs and no extra execution grant required','E_POLICY')
 need({c['id']:(c['entry'],c['args'])for c in actual}=={c['id']:(c['entry'],c['args'])for c in cases},'independent policy must cover every original invoice practice input','E_POLICY')
 return dest,policy

def preflight(w,H,t,files,policy):
 # Source snapshot only. Actual original lock resolver and independent checker;
 # no detached execution or effect0 admission relaxation.
 for name in ('app.json',):
  (t/name).write_bytes(files[name][0])
 (t/'library').mkdir()
 (t/'library'/'Bind.Std@9.json').write_bytes(files['Bind.Std@9.json'][0])
 H.write(t/'args.json',next(c['args']for c in files['cases.json'][1]if c['id']=='one'))
 H.write(t/'policy.json',policy)
 flags=w.typed_flags()
 lock=w.cli('package-lock','--package',t/'app.json','--package-entry','main','--library-dir',t/'library','--output',t/'library.lock.json',*flags)
 need(lock['lock']==files['expected.lock.json'][1] and lock['lock_sha256']==LOCK and lock['application_sha256']==APP and lock['business_approval']is False and lock['checked_library_input']['grant_source']=='none_from_library_lock','actual original invoice resolver differs','E_LIBRARY_LOCK')
 check=w.cli('check','--package',t/'app.json','--package-entry','main','--library-dir',t/'library','--library-lock',t/'library.lock.json',*flags)
 c=check['core'];li=check['library_input']
 need(check['engine']['sha256']==w.prepared_core['sha256'] and c['entry']==ENTRY and c['effect_mask']==129 and c['may_pause']is True and c['requires_atomic']is False and c['checked_ir_sha256']==IR and c['independent_transport_verified']is True and li['application_sha256']==APP and li['lock_sha256']==LOCK and li['grant_source']=='none_from_library_lock','exact closed-data checked entry differs; no fallback','E_SCOPE')
 H.write(t/'package-lock.receipt.json',lock);H.write(t/'check.receipt.json',check)
 meta={'schema':'bind-invoice-practice-v1','entry':'main','application_sha256':APP,'lock_sha256':LOCK,'prepared_checked_ir_sha256':IR,'grant_source':'none_from_library_lock','detached_execution_performed':False,'business_approval':False,'accepted':False}
 H.write(t/'workflow.json',meta);return meta

def prepare(a,w,H,root,cli):
 files=exact_sources(w,H,root,cli);dest,policy=validate_request(a,H,root,files)
 with tempfile.TemporaryDirectory(prefix='.bind-invoice-',dir=dest.parent)as td:
  t=Path(td)/'project';t.mkdir();meta=preflight(w,H,t,files,policy)
  need(exact_sources(w,H,root,cli)==files,'installed invoice sources changed')
  H.publish_dir(t,dest)
 # Never accept from an existing Store or use preflight as business approval.
 # Preserve exact new directory in failure, and original Gate is the authority.
 x=None
 try:
  need(H.sha(H.canonical(H.read(dest/'app.json')))==APP and H.read(dest/'library.lock.json')==files['expected.lock.json'][1] and H.sha(H.canonical(H.read(dest/'policy.json')))==a.approved_spec_sha256 and H.sha(H.canonical(H.read(dest/'library'/'Bind.Std@9.json')))==STD,'prepared exact project changed before original Gate')
  x=w.cli('init','--standard','bind-0.1','--package',dest/'app.json','--package-entry','main','--library-dir',dest/'library','--library-lock',dest/'library.lock.json','--workspace',dest/'workspace.json','--database',dest/'project.db','--policy',dest/'policy.json','--approved-spec-sha256',a.approved_spec_sha256)
  H.write(dest/'init.receipt.json',x);H.write(dest/'project.pin',x['program'])
  H.write(dest/'accepted-init.json',{'accepted':True,'program':x['program'],'post_run_status':'not_yet_verified'})
  cfg=H.read(dest/'workspace.json');g=x['gate'];p=x['program']
  need(cfg['local_closed_data_engine_sha256']==CLOSED and cfg['writable']is True and x['graph_editing_admitted']is True and x['local_closed_data_engine_sha256']==CLOSED and cfg['core_sha256']==w.prepared_core['sha256'] and cfg['approved_spec_sha256']==a.approved_spec_sha256 and p['revision']==1 and p['store_id']==cfg['store_id'] and g['spec_sha']==a.approved_spec_sha256 and g['checked']['checked_ir_sha256']==IR and g['independent_check']['checked_ir_sha256']==IR and len(g['cases'])==6,'actual original closed Gate/engine/Pin differs','E_GATE')
  expected={c['id']:c for c in policy['cases']}
  for c in g['cases']:
   q=expected[c['id']];h=H.sha(H.canonical(q['expected']))
   need(c['actual_sha256']==c['expected_sha256']==h and c['actual']['value']==c['actual_independent_ir']['value']==q['expected'] and c['actual']['checked_ir_sha256']==c['actual_independent_ir']['checked_ir_sha256']==IR,'actual independent original Gate case differs','E_GATE')
  need({c['id']for c in g['cases']}==set(expected),'original gate case identity differs','E_GATE')
  y=w.cli('run',*w.call_scope(dest),'--args-file',dest/'args.json');H.write(dest/'accepted-run.receipt.json',y)
  need(y['program']==p and y['core']['value']==expected['one']['expected'] and y['core']['checked_ir_sha256']==IR and y['core']['independent_transport_verified']is True,'actual accepted one-case rerun differs','E_GATE')
 except ValueError as ex:
  report={'code':getattr(ex,'code','E_ENGINE'),'message':str(ex),'accepted':x is not None,'program':x['program']if x else None}
  H.write(dest/'acceptance-error.json',report)
  if x is not None:need(False,'Original Gate already accepted this Project; inspect actual Pin, do not recreate or discard','E_POST_RUN')
  raise
 result={**meta,'ok':True,'accepted':True,'detached_only':False,'program':p,'actual_gate_cases':6,'business_approval':'explicit supplied policy; actual original Gate','fresh_independent_policy_required':True,'no_approval_transfer':True,'graph_editing_admitted':True,'graph_editing_scope':'bounded_local_scalar_and_explicit_captured_i64_signature_add_retire','library_upgrade_admitted':False,'native_compiled':False,'host_granted':False,'accepted_run_value':y['core']['value'],'directory':str(dest)}
 H.write(dest/'accepted-workflow.json',result);return result
