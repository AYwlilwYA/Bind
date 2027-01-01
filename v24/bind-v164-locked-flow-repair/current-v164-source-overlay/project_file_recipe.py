"""One ordinary `bind project file` entry for explicit local recipes.
Original package-lock, init, Gate/CAS, file provider and versioned independent property tools remain authoritative.
"""
from pathlib import Path
import hashlib,importlib.util,json,os,shutil,subprocess,sys,tempfile
SCHEMA='bind-file-project-recipe-v1';TOOLS='bind-v87-property-file/source';HELPER_SHA='f8d027ac5f2dc5bd22344655174953f33d732bc4cfd737ff0551223d70ec4d12';VALIDATOR_SHA='4e7fa3fb94a5372c95fc79051a6c76e25c84b61b089ed938615f080734a8d619';DRIVER_SHA='a21c3a45f30b4bd9ba56e91a7be2db4a1d35af541a3cfca4484e1fd7ffd81834'
def text_adapter():
 p=Path(__file__).resolve().parent/'project_file_text.py';need(p.is_file()and p.resolve()==p and rawhash(p)=='8080f486c36ff1b01b009b2b00f3751ba597def39bb0cb88081200c5b8ce2b01','E_ENGINE','exact readable file drafting adapter required')
 import project_file_text
 need(Path(project_file_text.__file__).absolute()==p,'E_ENGINE','exact dispatched file drafting adapter')
 return project_file_text
def register(q):
 p=q.add_parser('file',help='Explicit local approved file project: review/start/cases/run/compile/diagnose');s=p.add_subparsers(dest='file_action',required=True)
 text_adapter().register(s)
 a=s.add_parser('review',help='Read recipe and independent rule/contract identities; no writes and no approval');a.add_argument('--recipe',type=Path,required=True)
 a=s.add_parser('start',help='Fresh exact locked file Project and unapproved property contract draft');a.add_argument('--recipe',type=Path,required=True);a.add_argument('--directory',type=Path,required=True);a.add_argument('--approved-recipe-sha256',required=True);a.add_argument('--approved-spec-sha256',required=True)
 for cmd,help in [('cases','List independently approved finite cases and draft status; no grants'),('run','Run explicitly selected finite case or separately approved bounded property contract'),('compile','Original accepted Project compile and independent Gate; no live grant')]:
  a=s.add_parser(cmd,help=help);a.add_argument('--directory',type=Path,default=Path('.'));a.add_argument('--pin',type=Path)
  if cmd=='run':
   mode=a.add_mutually_exclusive_group(required=True);mode.add_argument('--case');mode.add_argument('--minimum',type=int);a.add_argument('--contract',type=Path);a.add_argument('--approved-contract-sha256');a.add_argument('--grant',required=True,choices=('stdlib-stream',));a.add_argument('--input',type=Path,required=True);a.add_argument('--output',type=Path,required=True)
  elif cmd=='compile':a.add_argument('--output',type=Path,required=True);a.add_argument('--manifest',type=Path)
 a=s.add_parser('diagnose',help='Explicit approved finite case in private lifecycle candidate; never live business publication')
 a.add_argument('--directory',type=Path,default=Path('.'));a.add_argument('--pin',type=Path);a.add_argument('--case',required=True);a.add_argument('--grant',required=True,choices=('stdlib-stream',));a.add_argument('--input',type=Path,required=True);a.add_argument('--evidence',type=Path,required=True)
 a=s.add_parser('diagnose-edit',help='Compare explicit static i64 leaf preview with original selected independent file case; no commit or live output')
 a.add_argument('--directory',type=Path,default=Path('.'));a.add_argument('--pin',type=Path);a.add_argument('--case',required=True);a.add_argument('--grant',required=True,choices=('stdlib-stream',));a.add_argument('--input',type=Path,required=True);a.add_argument('--node-id',required=True);a.add_argument('--value-i64',type=int,required=True);a.add_argument('--evidence',type=Path,required=True)
def fail(code,error,detail=None):
 e=ValueError(error);e.code=code;e.detail=detail;raise e
def need(ok,code,message):
 if not ok:fail(code,message)
def rawhash(p):
 with Path(p).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(x):return hashlib.sha256(canon(x)).hexdigest()
def read(p):
 p=Path(p);need(p.is_file()and not p.is_symlink()and p.stat().st_size<=64*1024*1024,'E_INPUT','bounded regular JSON object required')
 def pairs(x):
  d={}
  for k,v in x:need(k not in d,'E_INPUT','duplicate JSON field');d[k]=v
  return d
 return json.loads(p.read_bytes(),object_pairs_hook=pairs,parse_constant=lambda x:fail('E_INPUT','nonfinite JSON'))
def write(p,x):
 with Path(p).open('xb')as f:f.write(canon(x)+b'\n');f.flush();os.fsync(f.fileno())
def exact(x,keys):need(type(x)is dict and set(x)==set(keys),'E_RECIPE','exact recipe fields required')
def tool_paths(root,cli):
 # Both direct component pins and installed pack manifest pins: an arbitrary
 # validator path or command cannot be specified in a recipe.
 m=read(cli.parent/'PACK-MANIFEST.json');out={}
 for n,h in [('approved_file.py',HELPER_SHA),('csv_contract.py',VALIDATOR_SHA),('property_file.py',DRIVER_SHA)]:
  p=root/TOOLS/n;rel=str(p.relative_to(root));need(p.is_file() and not p.is_symlink()and p.resolve()==p and m['files'].get(rel,{}).get('sha256')==h and rawhash(p)==h,'E_ENGINE','exact installed verified file workflow component required: '+n);out[n]=p
 return out
def load(p,n):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def invoke_tool(entry,*args,timeout=300):
 try:r=subprocess.run([str(entry),*map(str,args)],capture_output=True,text=True,timeout=timeout)
 except subprocess.TimeoutExpired:fail('E_RESOURCE','existing command timed out; original state may already have changed; inspect explicit project/pin before retry')
 try:d=json.loads(r.stdout)
 except ValueError:fail('E_ENGINE','existing command returned no JSON',r.stderr[-1000:])
 if r.returncode or not d.get('ok'):fail(d.get('code','E_ENGINE'),d.get('error','original command refused'),d)
 return d
def component(base,row):
 exact(row,('path','sha256'));r=Path(row['path']);need(not r.is_absolute()and r.parts and all(i not in ('','.','..')for i in r.parts),'E_RECIPE','local relative recipe component only');p=base/r;need(p.is_file()and p.resolve()==p and p.stat().st_size<=64*1024*1024 and rawhash(p)==row['sha256'],'E_PIN','exact local recipe component differs: '+str(r));return p

def details(recipe,V):
 path=Path(recipe).absolute();need(path.is_file()and not path.is_symlink()and path.resolve()==path,'E_RECIPE','explicit regular recipe path required');base=path.parent;d=read(path);exact(d,('schema','entry','application','library_lock','libraries','policy','property_template','grant'));need(d['schema']==SCHEMA and d['grant']=='stdlib-stream'and type(d['entry'])is str and d['entry']and '::'not in d['entry'],'E_RECIPE','supported exact ordinary stream file recipe required')
 app=component(base,d['application']);lock=component(base,d['library_lock']);policy=component(base,d['policy']);template=component(base,d['property_template']);a=read(app);l=read(lock);po=read(policy);t=read(template)
 need(po.get('schema')=='bind-approved-flat-workspace-v1'and po.get('execution',{}).get('schema')=='bind-standard-file-io-scope-v1' and po['execution'].get('grant')==d['grant'],'E_POLICY','original independently supplied file-only policy required')
 need(l.get('schema')=='bind-library-lock-v1' and type(l.get('packages'))is list and 0<len(l['packages'])<=256 and type(d['libraries'])is list and 0<len(d['libraries'])<=256,'E_RECIPE','bounded exact local package lock required');by={}
 for row in d['libraries']:
  x=component(base,row);z=read(x);key=(z['id'],z['version']);need(key not in by and x.name==key[0]+'@'+key[1]+'.json','E_RECIPE','unique exact package coordinates required');by[key]=(x,sha(z))
 expected={(r['id'],r['version']):r['sha256']for r in l['packages']};need(len(expected)==len(l['packages']) and {k:h for k,(x,h)in by.items()}==expected,'E_LIBRARY_LOCK','recipe library set/content differs from exact supplied lock')
 need(isinstance(t,dict)and 'program'not in t and 'previous_approved_spec_sha256'not in t and t.get('validator_sha256')==VALIDATOR_SHA,'E_POLICY','independent contract template without invented program identity required');dummy={**t,'program':{},'previous_approved_spec_sha256':sha(po)}
 try:V.validate_contract(dummy)
 except ValueError as e:fail('E_POLICY','independent contract template refused: '+str(e))
 root=a['id']+'@'+a['version']+'::'+d['entry'];need(t['entry']==root and t['grant']==d['grant'] and all(c['entry']==root for c in po['cases']),'E_POLICY','all original cases and additional property template use the exact same selected application root')
 return d,app,lock,policy,template,by,po,t

def review(d,po,t):return {'ok':True,'schema':SCHEMA,'recipe_sha256':sha(d),'original_policy_sha256':sha(po),'property_template_sha256':sha(t),'original_case_count':len(po['cases']),'property_template':t,'entry':d['entry'],'required_explicit_per_run_grant':d['grant'],'review_only':True,'approval_granted':False,'created_files':False,'native_or_host_execution':False,'property_template_status':'unapproved until bound to accepted ProgramPin and explicitly approved exact contract digest'}
def copy_verified(source,dest,expected):
 with Path(dest).open('xb')as q:q.write(Path(source).read_bytes());q.flush();os.fsync(q.fileno())
 need(rawhash(dest)==expected,'E_STALE','recipe component changed during exact new-project preparation')
def start(args,root,cli,V):
 d,app,lock,policy,template,by,po,t=details(args.recipe,V);need(sha(d)==args.approved_recipe_sha256 and sha(po)==args.approved_spec_sha256,'E_POLICY','explicit recipe and original independent policy digests required');dest=args.directory.absolute();need(dest.parent.is_dir()and dest.parent.resolve()==dest.parent and not dest.is_relative_to(root)and not os.path.lexists(dest),'E_OUTPUT','new local project directory outside installed kit required')
 from project_quickstart import exclusive_publish
 stage=Path(tempfile.mkdtemp(prefix='.bind-file-recipe-',dir=dest.parent));published=False
 try:
  lib=stage/'library';lib.mkdir();copy_verified(app,stage/'app.json',d['application']['sha256']);copy_verified(policy,stage/'policy.json',d['policy']['sha256']);copy_verified(template,stage/'property-template.json',d['property_template']['sha256']);copy_verified(lock,stage/'expected.lock.json',d['library_lock']['sha256']);write(stage/'recipe.json',d)
  for k,(p,h)in by.items():
   row=next(x for x in d['libraries']if x['path']==str(p.relative_to(args.recipe.absolute().parent)));copy_verified(p,lib/p.name,row['sha256'])
  lock_receipt=invoke_tool(cli,'package-lock','--package',stage/'app.json','--package-entry',d['entry'],'--library-dir',lib,'--output',stage/'library.lock.json');need(read(stage/'library.lock.json')==read(stage/'expected.lock.json') and lock_receipt['checked_library_input']['grant_source']=='none_from_library_lock' and lock_receipt['business_approval']is False,'E_LIBRARY_LOCK','actual package resolution differs from approved exact lock');write(stage/'lock.receipt.json',lock_receipt)
  # Existing exclusive same-directory rename; original init needs final DB locator.
  try:exclusive_publish(stage,dest);published=True
  except OSError as e:fail('E_OUTPUT','new project directory publication refused: '+str(e))
 finally:
  if not published and stage.is_dir():shutil.rmtree(stage)
 # No new host grant or endpoint at creation. Actual original file-only Gate
 # runs independently approved synthetic fixtures in private directories.
 x=None
 try:
  x=invoke_tool(cli,'init','--standard','bind-0.1','--package',dest/'app.json','--package-entry',d['entry'],'--library-dir',dest/'library','--library-lock',dest/'library.lock.json','--workspace',dest/'workspace.json','--database',dest/'program.sqlite','--policy',dest/'policy.json','--approved-spec-sha256',args.approved_spec_sha256);write(dest/'init.receipt.json',x);write(dest/'pin.json',x['program']);need(x['gate']['spec_sha']==args.approved_spec_sha256 and x['standard']['implementation_scope'].startswith('exact locked synchronous file-only'),'E_GATE','original accepted file Gate differs')
  c={**t,'program':x['program'],'previous_approved_spec_sha256':args.approved_spec_sha256};V.validate_contract(c);write(dest/'property-contract.draft.json',c)
  r={'schema':'bind-file-project-recipe-receipt-v1','program':x['program'],'recipe_sha256':sha(d),'original_policy_sha256':args.approved_spec_sha256,'original_gate_case_count':len(x['gate']['cases']),'property_contract_draft_sha256':sha(c),'property_contract_approved':False,'host_granted':False};write(dest/'project.receipt.json',r)
 except (ValueError,OSError,KeyError)as e:
  err={'prepared_directory':str(dest),'original_init_accepted':True if x is not None else 'unknown_not_verified','accepted_program':x.get('program')if x else None,'cause':getattr(e,'code','E_OUTPUT'),'detail':str(e)}
  try:write(dest/'start.error.json',err)
  except OSError:pass
  fail('E_PROJECT_POST_INIT'if x is not None else getattr(e,'code','E_INIT'),'project directory preserved; inspect actual accepted status before retry',err)
 return {'ok':True,**r,'directory':str(dest),'workspace':str(dest/'workspace.json'),'pin_file':str(dest/'pin.json'),'contract_draft':str(dest/'property-contract.draft.json'),'next':'Review independent property draft and explicitly supply its approved canonical digest per run; no automatic approval or host grant.'}
def invoke(args,root,cli,*,Workspace=None,exact_config=None,read_json=None,get_flat_project=None):
 try:
  root=Path(root).resolve();cli=Path(cli).resolve();tools=tool_paths(root,cli);A=load(tools['approved_file.py'],'bind_approved_file_v86');V=load(tools['csv_contract.py'],'bind_csv_contract_v87');A.verified_bind(cli)
  if args.file_action in ('review-text','start-text'):
   try:return text_adapter().run(args,root,cli,V,sys.modules[__name__],get_flat_project)
   except Exception as e:
    if not getattr(e,'code',None):raise
    fail(e.code,str(e),getattr(e,'detail',None))
  if args.file_action=='review':d,app,lock,policy,template,by,po,t=details(args.recipe,V);return review(d,po,t),0
  if args.file_action=='start':return start(args,root,cli,V),0
  if args.file_action=='diagnose':
   p=cli.parent/'project_file_lifecycle.py'
   need(p.is_file()and p.resolve()==p and rawhash(p)=='54dbf1053663b5b8ef749d9b3cb4fea4e5c9ec533d5de9280935fcde72d26de4','E_ENGINE','exact file lifecycle workflow adapter differs')
   import project_file_lifecycle
   return project_file_lifecycle.invoke(args,root,cli,A,Workspace=Workspace,exact_config=exact_config,read_json=read_json),0
  if args.file_action=='diagnose-edit':
   p=cli.parent/'project_file_lifecycle_edit.py'
   need(p.is_file()and p.resolve()==p and rawhash(p)=='6f2b33e663cb6f501b7b58e75dc45adcd955b66ae6fa21c0df86fd99bfce7d28','E_ENGINE','exact file lifecycle edit comparison adapter differs')
   import project_file_lifecycle_edit
   return project_file_lifecycle_edit.invoke(args,root,cli,A,Workspace=Workspace,exact_config=exact_config,read_json=read_json),0
  d=args.directory.resolve();need(d.is_dir()and not d.is_relative_to(root),'E_INPUT','ordinary project directory outside installed kit required');ws=d/'workspace.json';pin=args.pin or d/'pin.json'
  # Each delegated approved-file/property driver independently verifies the
  # exact accepted file Pin, policy and required grant before its own run.
  # Repeating that full query here adds no authority or execution guarantee.
  # The direct compile route still needs its original explicit file-scope guard.
  if args.file_action in ('run','compile'):
   need(not args.output.resolve().is_relative_to(root) and not (args.file_action=='compile' and args.manifest is not None and args.manifest.resolve().is_relative_to(root)),'E_OUTPUT','live or native output must be outside the installed kit')
  if args.file_action=='compile':
   A.accepted(cli,ws,pin)
   o=['compile','--standard','bind-0.1','--workspace',ws,'--pin',pin,'--output',args.output]
   if args.manifest:o+=['--manifest',args.manifest]
   return invoke_tool(cli,*o),0
  opts=['--bind',cli,'--workspace',ws,'--pin',pin]
  if args.file_action=='cases':
   x=invoke_tool(sys.executable,tools['approved_file.py'],*opts,'cases');c=d/'property-contract.draft.json'
   if c.is_file():
    z=read(c);x['property_contract_draft']={'path':str(c),'sha256':sha(z),'currently_bound_program_matches':z.get('program')==x['program'],'approved':False,'scope':'candidate digest only; separate explicit approval required'}
   return x,0
  if args.case is not None:
   need(args.contract is None and args.approved_contract_sha256 is None,'E_INPUT','finite case and property contract invocation are distinct');return invoke_tool(sys.executable,tools['approved_file.py'],*opts,'run','--case',args.case,'--grant',args.grant,'--input',args.input,'--output',args.output),0
  need(args.approved_contract_sha256,'E_POLICY','explicit independently approved exact contract SHA required for varying-file invocation');contract=args.contract or d/'property-contract.draft.json';return invoke_tool(sys.executable,tools['property_file.py'],*opts,'--contract',contract,'--approved-contract-sha256',args.approved_contract_sha256,'--grant',args.grant,'--input',args.input,'--output',args.output,'--minimum',args.minimum),0
 except (ValueError,OSError,KeyError,TypeError)as e:return {'ok':False,'code':getattr(e,'code','E_INPUT'),'error':str(e),'detail':getattr(e,'detail',None)},2
