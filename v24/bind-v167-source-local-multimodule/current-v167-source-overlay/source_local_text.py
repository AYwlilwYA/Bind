"""Cold text review with the original locally built locked Project. No installed core."""
from pathlib import Path
import ast,hashlib,json,os,shlex,tempfile
from types import SimpleNamespace
SCHEMA='bind-local-source-cold-text-review-v1'
BOOTSTRAP_SHA='12ff10582e045901f77ab816aa12f597761ca8746fb14a409b44561d45d52103'
CAPTURE_SHA='73a1db0f9c4f5db375a83d1acce3420d2095655d856f4d0d428639fe0ae9648a'
def register(s):
 a=s.add_parser('plan',help='Read-only local-core cold text and independent rules review; no Store or approval')
 src=a.add_mutually_exclusive_group(required=True)
 src.add_argument('--text-source',type=Path,help='One original local Bind text draft')
 src.add_argument('--module-manifest',type=Path,help='Explicit local module(name, relative.bind) declarations; no installed catalogue')
 for n in ('rules-text','attestation','review','directory'):
  a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--library-dir',type=Path,help='Optional for text with exact use declarations from the authenticated current installed catalogue; required for explicit local sources, an explicit lock, or no-use local text.')
 a.add_argument('--attestation-sha256',required=True,help='Exact trusted local builder token, copy from actual build receipt')
 a.add_argument('--library-lock',type=Path,help='Optional existing exact lock, never changed; requires explicit --library-dir. Omit both for exact use in the authenticated current installed catalogue; otherwise discover the explicit local source closure.')
 a.add_argument('--package',default='App.Local');a.add_argument('--version',default='1');a.add_argument('--entry',default='main')
def start_options(a):
 # Manual and reviewed modes are distinguished and strictly checked at invoke.
 a.add_argument('--review',type=Path);a.add_argument('--review-sha256')
 a.add_argument('--accept-reviewed-rules',action='store_true')
 a.add_argument('--module-review',action='store_true',help='Explicit reviewed source-local module start; no migration')
def invoke(a,*,root,cli,get_flat_project,read_json,pin_validate,need,publish_files):
 from source_core_build import raw,canonical,digest,exact_file
 import re
 import library_lock as L
 try:
  for n,h in (('project_text_bootstrap.py',BOOTSTRAP_SHA),('project_policy_transition_review.py',CAPTURE_SHA)):
   p=cli.parent/n;need(p.is_file()and p.resolve()==p and raw(p)==h,'E_ENGINE','exact original text/capture adapter differs: '+n)
  Policy,_,_,_,_=get_flat_project('standard-0.1-workbench-direct-large-locked')
  import project_text_bootstrap as t
  from project_policy_transition_review import capture,parse
  from source_local_locked import LocalProfile
  import package_resolution
  import source_local_workspace
  issha=lambda x:type(x)is str and re.fullmatch('[0-9a-f]{64}',x)is not None
  sha_bytes=lambda b:hashlib.sha256(b).hexdigest()
  def reserved(p):
   return p is not None and any(n.startswith('.bind-catalog-review-') for n in Path(p).absolute().parts)
  def catalogue():
   import project_quickstart as q
   p=cli.parent/'project_catalog_text_bootstrap.py'
   need(p.is_file() and p.resolve()==p and raw(p)=='526a3514190ec5fcda7131a0397bb7e2efa33b2410c7914fa0bb5815fe0903e1','E_ENGINE','exact installed catalogue staging adapter')
   import project_catalog_text_bootstrap as cat
   need(Path(cat.__file__).absolute()==p,'E_ENGINE','exact dispatched installed catalogue adapter')
   result,rc=q.locate(root,cli)
   need(rc==0 and result.get('ok') is True,result.get('code','E_INSTALL'),result.get('error','authenticated current catalogue required; use explicit local library-dir'))
   need(not Path.cwd().is_relative_to(root),'E_SCOPE','ordinary project directory outside installation')
   return cat,q,result
  def local_capture(att,attsha):
   # Only provenance for the new installed-catalogue path, not local authority.
   # Original LocalProfile still validates exact descriptor/core and executes.
   at=exact_file(att);need(issha(attsha),'E_PIN','review trusted local builder digest')
   bounds={'attestation.json':65536,'compatibility.json':65536,'vm.cpp':8*1024*1024,'bind-core':64*1024*1024}
   need(at.name=='attestation.json','E_PIN','exact original local attestation filename')
   watched={exact_file(at.parent/n):(capture(exact_file(at.parent/n),limit),limit) for n,limit in bounds.items()}
   need(sha_bytes(watched[at][0][0])==attsha,'E_PIN','exact reviewed local builder descriptor differs')
   need(len({v[0][1][:2]for v in watched.values()})==len(watched),'E_INPUT','distinct exact local build inputs required')
   def watch():need(all(capture(p,limit)==z for p,(z,limit) in watched.items()),'E_STALE','local build changed during automatic catalogue review')
   return {'attestation_sha256':attsha,'files':[{'path':str(p),'raw_sha256':sha_bytes(z[0]),'identity':list(z[1])} for p,(z,_) in sorted(watched.items())]},watch
  def no_output(p):
   p=Path(p).absolute()
   need(not p.is_relative_to(root),'E_OUTPUT','output is inside the source checkout; choose a path outside it: '+str(p))
   need(p.parent.is_dir() and p.parent.resolve()==p.parent,'E_OUTPUT','output parent is missing, not an ordinary directory, or not an exact path: '+str(p.parent))
   need(not os.path.lexists(p),'E_OUTPUT','output already exists; no overwrite: '+str(p))
   return p
  def capture_many(paths):
   out={}
   for q in paths:
    p=exact_file(q);v=capture(p)
    need(p not in out and all(z[1][:2]!=v[1][:2] for z in out.values()),'E_INPUT','distinct exact local review inputs required')
    out[p]=v
   return out
  def same(rows):
   need(all(capture(p)==v for p,v in rows.items()),'E_STALE','original text, rule, library, build, review or CLI changed')
  def discover(text,libdir,appkey):
   # Existing V150 syntax/literal reader identifies exact use coordinates;
   # original semantic resolver discovers ALL supplied definition references.
   coords=set()
   for n in t.parse(text).body:
    if isinstance(n,ast.Expr)and isinstance(n.value,ast.Call)and isinstance(n.value.func,ast.Name)and n.value.func.id=='use':
     x=n.value;need(len(x.args)in (2,3)and not x.keywords,'E_TEXT','exact use(name,alias, optional_explicit_type_arguments)')
     target,alias=map(t.text.literal,x.args[:2]);t.word(alias)
     if len(x.args)==3:need(type(t.text.literal(x.args[2]))is dict,'E_TYPE','explicit type argument mapping')
     need(type(target)is str and target.count('::')==1 and target.split('::')[0].count('@')==1,'E_TEXT','exact qualified use coordinate')
     c,member=target.split('::');need(bool(member),'E_REFERENCE','exact exported definition required');coords.add(L.coord(*c.split('@')))
   out={};fd=os.open(libdir,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
   try:
    for k in sorted(coords):
     pkg=L.read_package(fd,*k);r={'id':k[0],'version':k[1],'sha256':L.digest(pkg)}
     lock,_=package_resolution.discover(pkg,libdir)
     for row in [r,*L.validate_lock(lock)]:
      key=(row['id'],row['version'])
      need(key!=appkey and (key not in out or out[key]==row),'E_LIBRARY_LOCK','exact dependency conflict or application shadow')
      out[key]=row
      need(len(out)<=L.MAX_PACKAGES,'E_RESOURCE','exact lock package bound')
   finally:os.close(fd)
   lock={'schema':'bind-library-lock-v1','packages':[out[k]for k in sorted(out)]};L.validate_lock(lock);return lock
  def derive_review(paths,options,att,attsha,dest,td):
   sp=exact_file(paths['source_text']);rp=exact_file(paths['rules_text']);ld=Path(paths['library_dir']).absolute()
   need(ld.resolve()==ld and ld.is_dir(),'E_LIBRARY_LOCK','explicit exact local library directory')
   at=exact_file(att);need(issha(attsha),'E_PIN','review trusted local builder digest')
   explicit=exact_file(paths['library_lock'])if 'library_lock'in paths else None
   rows=capture_many([sp,rp,at,at.parent/'compatibility.json',at.parent/'vm.cpp',cli,*([explicit]if explicit else [])])
   if explicit:lock=L.parse(rows[explicit][0]);L.validate_lock(lock)
   else:lock=discover(rows[sp][0],ld,L.coord(options['package'],options['version']))
   # Preserve every selected exact original dependency, including existing
   # explicit lock extras. No copy to an alternate installed package registry.
   for r in lock['packages']:
    name=r['id']+'@'+r['version']+'.json';p=exact_file(ld/name);cap=capture_many([p])
    need(p not in rows and all(v[1][:2]!=z[1][:2]for v in cap.values()for z in rows.values()),'E_INPUT','distinct exact local library member')
    need(L.digest(L.parse(cap[p][0]))==r['sha256'],'E_LIBRARY_LOCK','exact original lock row differs')
    rows.update(cap)
   generated=td/'generated.lock.json';generated.write_bytes(canonical(lock)+b'\n')
   d=t.derive({'source_text':sp,'rules_text':rp,'library_dir':ld,'library_lock':explicit or generated},options)
   need(d['lock']==lock and d['proof'] is not None and len(d['library_bytes'])==len(lock['packages']),'E_PIN','original exact locked formation differs')
   same(rows)
   policy=Policy(d['rules'],d['policy_sha256']);profile=LocalProfile(policy,at,attsha)
   pre=profile.engine.prepare(d['source'],1);c=pre['check'];need(c['effect_mask']==0 and c['independent_transport_verified'] is True and c['requires_atomic'] is False and c['may_pause'] is False,'E_SCOPE','actual local original pure independent checked IR required')
   same(rows)
   # The generated temporary lock name/identity is not a user input. Only
   # normalize those fields; retain V150 actual source/rules/library identities.
   inputs=dict(d['inputs'])
   if explicit is None:
    for k in ('library_lock','library_lock_raw_sha256','library_lock_identity'):inputs.pop(k,None)
   checked={k:c[k] for k in ('entry','source_sha256','source_kind','source_schema','revision','resolved_graph_sha256','checked_ir_sha256','effect_mask','requires_atomic','may_pause','independent_transport_verified')}
   r={'schema':SCHEMA,'options':options,'inputs':inputs,'complete_lock':lock,'lock_source':'explicit_existing'if explicit else 'generated_from_exact_local_use_closure','source_sha256':d['source_sha256'],'policy_sha256':d['policy_sha256'],'policy':d['rules'],'entry':d['entry'],'independent_rules_readable':'\n'.join(x['id']+': '+repr(x['args'])+' → '+repr(x['expected'])for x in d['rules']['cases']),'locked_provenance_sha256':digest(d['proof']),'checked':checked,'attestation':str(at),'attestation_sha256':attsha,'local_core_sha256':profile.engine.core_sha,'engine_pins_sha256':digest(profile.engine.pins),'cli_sha256':raw(cli),'destination':str(dest),'approval_granted':False,'business_accepted':False,'workspace_created':False,'official_equivalence_claimed':False,'native_admitted':False}
   return r,d,rows
  if a.source_local_action=='plan':
   dest=no_output(a.directory);review=no_output(a.review);need(dest!=review,'E_OUTPUT','separate reviewed new project and review output')
   options={'package':a.package,'version':a.version,'entry':a.entry}
   def original_plan(lib,lp,origin=None,prepublish=lambda:None):
    paths={'source_text':a.text_source,'rules_text':a.rules_text,'library_dir':lib}
    if lp is not None:paths['library_lock']=lp
    with tempfile.TemporaryDirectory(prefix='bind-local-text-plan-')as td:
     r,d,rows=derive_review(paths,options,a.attestation,a.attestation_sha256,dest,Path(td));same(rows)
    if origin is not None:
     inp=r['inputs'];proof=d['proof']['ordinary_input']
     need(all(inp[k]==origin[k] for k in ('source_text','source_text_raw_sha256','source_text_identity','rules_text','rules_text_raw_sha256','rules_text_identity')) and inp['library_lock_raw_sha256']==origin['lock_raw_sha256'] and proof['application_sha256']==origin['actual_selected_application_sha256'] and proof['lock_sha256']==origin['lock_sha256'],'E_STALE','original local review differs from generated catalogue inputs')
     prepublish()
    b=canonical(r)+b'\n';publish_files([(review,b)]);need(raw(review)==sha_bytes(b),'E_PIN','published exact local review token');token=sha_bytes(b)
    cmd=' '.join(shlex.quote(x) for x in [str(cli),'project','source-local','start','--review',str(review),'--accept-reviewed-rules','--review-sha256',token,'--directory',str(dest)])
    return {**r,'ok':True,'review_file':str(review),'review_sha256':token,'start_command':cmd,'next':'Review the entire independent rule list. Copy the generated start command only if the rules are genuinely approved; no authority or runtime created by this plan.'},0
   if a.library_dir is not None:
    need(not reserved(a.library_dir) and not reserved(a.library_lock),'E_PIN','reserved catalogue stage belongs to its original reviewed route')
    return original_plan(a.library_dir,a.library_lock)
   need(a.library_lock is None,'E_INPUT','explicit lock requires explicit library-dir')
   need(any(isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='use' for n in t.parse(capture(exact_file(a.text_source))[0]).body),'E_INPUT','local no-use text still requires explicit library-dir; automatic catalogue requires exact use')
   cat,q,result=catalogue()
   need(not reserved(review) and not reserved(dest),'E_OUTPUT','new review and destination must not be inside reserved dependency stage')
   def automatic_plan(lib,lp,origin,prepublish):
    try:return original_plan(lib,lp,origin,prepublish)
    except Exception as e:return {'ok':False,'code':getattr(e,'code','E_INPUT'),'error':str(e)},2
   return cat.stage_plan(result,review,options,a.text_source,a.rules_text,automatic_plan,lambda x,o:None,q.fail,local_capture=lambda:local_capture(a.attestation,a.attestation_sha256))
  need(a.review is not None and a.accept_reviewed_rules and issha(a.review_sha256) and all(getattr(a,k,None)is None for k in ('attestation','attestation_sha256','package','entry','library_dir','library_lock','policy','approved_spec_sha256')),'E_INPUT','choose exact reviewed-text start or manual locked start; do not mix')
  rp=exact_file(a.review);rr=capture(rp);need(sha_bytes(rr[0])==a.review_sha256,'E_PIN','explicit exact review token differs')
  old=parse(rr[0]);need(type(old)is dict and old.get('schema')==SCHEMA and old.get('approval_granted')is False and old.get('business_accepted')is False and old.get('workspace_created')is False and old.get('cli_sha256')==raw(cli),'E_PIN','exact prior local review/CLI required')
  dest=no_output(a.directory);need(str(dest)==old['destination'],'E_OUTPUT','reviewed destination differs; plan again')
  inp=old['inputs'];paths={k:Path(inp[k])for k in ('source_text','rules_text','library_dir','library_lock')if k in inp}
  from contextlib import ExitStack
  with ExitStack() as stack:
   guard=lambda:None
   if any(reserved(p)for k,p in paths.items()if k in ('library_dir','library_lock')):
    need('library_lock' in paths,'E_PIN','reserved stage must retain original explicit generated lock')
    cat,q,result=catalogue()
    _,review_raw,review_identity=t.capture_ident(rp)
    need(review_raw==rr[0],'E_STALE','original local review changed')
    guard=stack.enter_context(cat.stage_start_guard(result,rp,review_raw,review_identity,old,local_capture=lambda:local_capture(old['attestation'],old['attestation_sha256'])))
    guard()
   td=stack.enter_context(tempfile.TemporaryDirectory(prefix='bind-local-text-start-'))
   td=Path(td);r,d,rows=derive_review(paths,old['options'],old['attestation'],old['attestation_sha256'],dest,td)
   need(canonical(r)==canonical(old) and capture(rp)==rr,'E_STALE','reviewed original text, independent rules, lock, actual checked IR or local source engine changed')
   need(rp not in rows and all(v[1][:2]!=rr[1][:2]for v in rows.values()),'E_INPUT','review file must be distinct from exact original inputs');rows[rp]=rr
   # Original source-local start owns DB/Gate, exact formation and all
   # recovery publication. New in-memory guard extends its original
   # policy/initial snapshot checks to the user-authored source and rules.
   app=td/'app.json';policy=td/'policy.json';lock=td/'start.lock.json'
   app.write_bytes(canonical(d['app'])+b'\n');policy.write_bytes(canonical(d['rules'])+b'\n');lock.write_bytes(canonical(d['lock'])+b'\n')
   b=SimpleNamespace(source_local_action='start',review=None,review_sha256=None,accept_reviewed_rules=False,attestation=Path(r['attestation']),attestation_sha256=r['attestation_sha256'],package=app,entry=d['options']['entry'],library_dir=d['library_dir'],library_lock=lock,policy=policy,approved_spec_sha256=d['policy_sha256'],directory=dest)
   def check_inputs():
    same(rows);guard()
   expected={'check_inputs':check_inputs,'source_sha256':d['source_sha256'],'policy_sha256':d['policy_sha256'],'checked_ir_sha256':r['checked']['checked_ir_sha256'],'engine_pins_sha256':r['engine_pins_sha256'],'locked_provenance_sha256':r['locked_provenance_sha256']}
   check_inputs()
   x,rc=source_local_workspace.invoke(b,root=root,cli=cli,get_flat_project=get_flat_project,read_json=read_json,pin_validate=pin_validate,need=need,publish_files=publish_files,reviewed=expected)
   return {**x,'review_file':str(rp),'review_sha256':a.review_sha256,'text_is_historical_draft':True,'complete_lock':r['complete_lock'],'local_build_attestation_sha256':r['attestation_sha256']},rc
 except Exception as e:
  # Original typed text/lock/engine refusal remains explicit. Once actual
  # local start begins its own late-publication recovery result is returned.
  return {'ok':False,'code':getattr(e,'code','E_INPUT'),'error':str(e)},2
