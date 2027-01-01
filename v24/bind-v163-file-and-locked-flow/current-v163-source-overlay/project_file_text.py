"""Readable source and independently authored finite file rules for the existing CSV file Project.
Only the exact historical V86 file dependency closure is admitted. No provider, policy or live host grant is inferred from program text.
"""
import ast,hashlib,json,os,stat,sys,tempfile
from pathlib import Path
from types import SimpleNamespace
SCHEMA='bind-file-text-review-v1'
# Each is an already installed, exact original V86 library source. The actual
# original lock and standard_file_source.formation remain authoritative.
SOURCES={'Bind.Std@9':'v15-standard-library/stdlib/Bind.Std@9.json',
 'Bind.IO.InputCursor@1':'bind-v51-stdlib-path/library/Bind.IO.InputCursor@1.json',
 'Bind.IO.OutputCursor@1':'bind-v44-stdlib-output/library/Bind.IO.OutputCursor@1.json',
 'Bind.Config.Input@1':'bind-v58-stdlib-config/library/Bind.Config.Input@1.json',
 'Example.InventoryCSV@1':'bind-v60-stdlib-csv-codec/examples/Example.InventoryCSV@1.json'}
DEPS={'Bind.Config.Input@1':['Bind.IO.InputCursor@1','Bind.Std@9'],'Bind.IO.OutputCursor@1':['Bind.Std@9'],'Example.InventoryCSV@1':['Bind.Std@9'],'Bind.IO.InputCursor@1':[],'Bind.Std@9':[]}
def register(s):
 for n in ('review-text','start-text'):
  p=s.add_parser(n,help='Readable file draft and independent file case fixtures; exact installed CSV/stream scope')
  for k in ('text-source','rules-text','property-template'):p.add_argument('--'+k,type=Path,required=True)
  p.add_argument('--package',required=True);p.add_argument('--version',default='1');p.add_argument('--entry',required=True)
  if n=='start-text':
   p.add_argument('--directory',type=Path,required=True);p.add_argument('--approved-review-sha256',required=True);p.add_argument('--approved-spec-sha256',required=True)
def run(a,root,cli,V,F,get_flat_project):
 from project_quickstart import verified_pack_file
 # Caller has already verified executable; no authority inferred.
 import project_multifile_text as M
 import project_text_bootstrap as T
 import library_lock as L
 import package_resolution as PR
 need=F.need
 installed_manifest=F.read(cli.parent/'PACK-MANIFEST.json')
 watched={}
 def watch(path,limit=1024*1024):
  p,b,i=M.capture(path,limit);need(p not in watched or watched[p]==i,'E_STALE','reviewed file identity changed')
  watched[p]=i;return p,b,i
 def component(rel,limit=8*1024*1024):
  p=verified_pack_file(root,cli,rel);p,b,i=watch(p,limit)
  need(hashlib.sha256(b).hexdigest()==installed_manifest['files'][rel]['sha256'] and oct(stat.S_IMODE(i['file_identity'][2]))==installed_manifest['files'][rel]['mode'],'E_PIN','exact installed component differs')
  return b
 mp,mb,mi=watch(cli.parent/'PACK-MANIFEST.json',64*1024*1024)
 need(F.read(mp)==installed_manifest,'E_STALE','exact installed manifest changed')
 component(str(cli.relative_to(root)))
 component(str((cli.parent/'project_quickstart.py').relative_to(root)))
 # Use the original CLI's shared Flat Project loader, with its exact own
 # paths and no arbitrary source/provider loading. Verify the known imports
 # from the physical selected manifest before that loader executes.
 need(callable(get_flat_project) and Path(get_flat_project.__code__.co_filename).resolve()==cli,'E_ENGINE','exact original CLI Flat Project loader required')
 common={'flat_profile':'bind-flat-authority-next/src/flat_profile.py','relations':'bind-flat-authority-next/src/relations.py',
  'bundle_store':'bind-bundle-authority-probe/bundle_store.py','authority':'bind-program-authority-bridge/src/authority.py',
  'constraint_approval':'bind-program-authority-bridge/src/constraint_approval.py',
  'constraint_view':str((cli.parent/'constraint_view.py').relative_to(root))}
 for rel in common.values():component(rel)
 for n in ('standard_file_source.py','standard_file_project.py','standard_direct_large.py','standard_locked_import.py'):
  component(str((cli.parent/n).relative_to(root)))
 get_flat_project()
 for n,rel in common.items():need(Path(sys.modules[n].__file__).absolute()==root/rel,'E_ENGINE','exact original loaded Flat Project component differs: '+n)
 import standard_file_source as S
 import standard_file_project as P
 for mod in (M,T,L,S,P,PR,sys.modules[__name__],F):
  p=Path(mod.__file__).absolute();component(str(p.relative_to(root)))
 # Direct original parser dependencies and core identity.
 component(P.CORE_REL,64*1024*1024)
 import flat_profile
 for mod in (T.text,flat_profile):
  component(str(Path(mod.__file__).absolute().relative_to(root)))
 sp,sraw,si=watch(a.text_source);rp,rraw,ri=watch(a.rules_text);tp,traw,ti=watch(a.property_template)
 need(len({tuple(x['file_identity'][:2])for x in (si,ri,ti)})==3,'E_INPUT','separate source, rules and property template')
 rootid=a.package+'@'+a.version+'::'+a.entry
 need(a.package+'@'+a.version not in SOURCES,'E_SCOPE','application coordinate cannot replace a file dependency')
 tree=T.parse(sraw);roots=set()
 for n in tree.body:
  if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='use':
   z=n.value;need(len(z.args)==2 and not z.keywords,'E_SCOPE','exact original non-generic file library use')
   target=T.text.literal(z.args[0]);need(type(target)is str and target.count('::')==1,'E_TEXT','explicit exact library coordinate')
   roots.add(target.split('::')[0])
 closure={}
 def add(k):
  if k in closure:return
  need(k in SOURCES,'E_LIBRARY_LOCK','only exact existing CSV/stream dependency closure: '+k)
  b=component(SOURCES[k]);j=L.parse(b);need('@'.join(L.package_coordinate(j))==k,'E_LIBRARY_LOCK','installed library coordinate differs')
  actual=sorted({'@'.join(c)for c,_,_ in PR.sites(j)if '@'.join(c)!=k})
  need(actual==sorted(DEPS[k]),'E_LIBRARY_LOCK','exact original dependency closure differs')
  closure[k]=b
  for x in actual:add(x)
 for k in roots:add(k)
 need('Bind.IO.InputCursor@1'in closure and 'Bind.IO.OutputCursor@1'in closure,'E_SCOPE','existing exact stream read/write carriers required')
 # This transient recipe is not the source authority. User never authors JSON.
 with tempfile.TemporaryDirectory(prefix='bind-file-text-')as td:
  d=Path(td);lib=d/'library';lib.mkdir()
  for k,b in closure.items():(lib/(k+'.json')).write_bytes(b)
  lock=L.pin(lib,sorted(closure))
  app,params,_=T.source_draft(sraw,a.package,a.version,a.entry,lock,lib,allow_operator_helpers=False)
  # Independent readable file-case declarations carry only literal expected
  # values and separate fixture paths relative to the independent rules file.
  cases=T.parse(rraw);env={}
  def fixture(name):
   need(type(name)is str,'E_POLICY','explicit relative independent fixture path')
   f=Path(name);need(not f.is_absolute()and f.parts and all(c not in ('','.','..')for c in f.parts),'E_POLICY','relative fixture path required')
   p,b,i=watch(rp.parent/f,P.LIMIT)
   need(tuple(i['file_identity'][:2])not in {tuple(x['file_identity'][:2])for x in (si,ri,ti)},'E_POLICY','fixture cannot alias program or independent rules/template')
   return b.hex()
  for n in cases.body:
   need(isinstance(n,ast.Expr)and isinstance(n.value,ast.Call)and isinstance(n.value.func,ast.Name)and n.value.func.id=='case'and len(n.value.args)==1,'E_POLICY','independent file case declaration required')
   c=n.value;i=T.text.literal(c.args[0]);need(type(i)is str and i not in env,'E_POLICY','unique independent case')
   names=[x.arg for x in c.keywords];need(None not in names and len(names)==len(set(names)) and {'input_file','output_file','budget'}<=set(names),'E_POLICY','exact independent file fields')
   fields={x.arg:T.text.literal(x.value)for x in c.keywords if x.arg in ('input_file','output_file','budget')}
   e=fields['output_file'];env[i]={'input_hex':fixture(fields['input_file']),'output_hex':None if e is None else fixture(e),'budget':fields['budget']}
   c.keywords=[x for x in c.keywords if x.arg not in fields]
  rules=T.rules_draft(ast.unparse(cases).encode(),rootid,params)
  rules['execution']={'schema':P.SCOPE,'grant':'stdlib-stream','effect_ceiling':64,'cases':env}
  policy_sha=F.sha(rules);P.Policy(rules,policy_sha)
  appfile=d/'app.json';F.write(appfile,app)
  expected=d/'expected.lock.json';F.write(expected,lock)
  actual=F.invoke_tool(cli,'package-lock','--package',appfile,'--package-entry',a.entry,'--library-dir',lib,'--output',d/'actual.lock.json')
  need(F.read(d/'actual.lock.json')==lock and actual['checked_library_input']['grant_source']=='none_from_library_lock' and actual['business_approval'] is False,'E_LIBRARY_LOCK','exact actual package lock differs')
  source,proof=S.formation(app,a.entry,lock,lib);engine=P.Engine(P.Policy(rules,policy_sha),root/P.CORE_REL,P.CORE_SHA,cli)
  checked=engine.prepare(source,1)
  policy=d/'policy.json';F.write(policy,rules);template=d/'property-template.json';template.write_bytes(traw)
  def row(p):return {'path':str(p.relative_to(d)),'sha256':F.rawhash(p)}
  recipe={'schema':F.SCHEMA,'entry':a.entry,'grant':'stdlib-stream','application':row(appfile),'policy':row(policy),'library_lock':row(expected),'property_template':row(template),'libraries':[row(p) for p in sorted(lib.iterdir())]}
  rec=d/'recipe.json';F.write(rec,recipe)
  _,_,_,_,_,_,po,pt=F.details(rec,V)
  summary={'schema':SCHEMA,'source':si,'rules':ri,'property_template_input':ti,
    'options':{'package':a.package,'version':a.version,'entry':a.entry},
    'exact_reviewed_files':[watched[k]for k in sorted(watched)],'recipe_sha256':F.sha(recipe),
    'policy_sha256':policy_sha,'policy':po,'property_template':pt,'library_lock':lock,
    'canonical_source_sha256':F.sha(source),'checked_ir_sha256':checked['check']['checked_ir_sha256'],
    'approval_granted':False,'runtime_grant_created':False,'workspace_created':False}
  def guard():
   for p,i in watched.items():
    need(M.capture(p,64*1024*1024)[2]==i,'E_STALE','exact reviewed file or installed component changed')
  guard()
  token=F.sha(summary)
  if a.file_action=='review-text':return {'ok':True,**summary,'review_sha256':token,'scope':'read-only check/translate; no Gate/business approval or live execution'},0
  need(a.approved_review_sha256==token and a.approved_spec_sha256==policy_sha,'E_POLICY','explicit current review and independent business policy digests required')
  # Original recipe start rechecks actual package-lock and original Gate,
  # then publishes existing Project. Existing uncertain-state preservation.
  args=SimpleNamespace(recipe=rec,directory=a.directory,approved_recipe_sha256=F.sha(recipe),approved_spec_sha256=policy_sha)
  guard()
  return F.start(args,root,cli,V),0
