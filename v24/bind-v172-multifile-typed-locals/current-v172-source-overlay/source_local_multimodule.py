"""Local attested multi-module text review (peripheral, no new authority).
Uses exact existing module draft semantics and original source-local start.
"""
import ast,copy,hashlib,importlib,json,os,re,shlex,tempfile
from pathlib import Path
from types import SimpleNamespace
SCHEMA='bind-local-source-module-review-v1'
PINS={
 'project_multifile_text':'90a0f52cf478c1ab5a5b45cd313a8ddc8bda195effb761052101eb95dae26565',
 'project_text_bootstrap':'12ff10582e045901f77ab816aa12f597761ca8746fb14a409b44561d45d52103',
 'text_projection':'56715ea957217f40624fdba927c42cdca2b9e19fad4e0e6a2fe97a699cc84bd7',
 'library_lock':'79dcd6a149814b855eb46c9e5e814bd1f61d165296469449f70014a28274459b',
 'package_resolution':'38781a7ec112a9452c6c0af4eea642f323f4765f9c9a474f776efb865be62b4c',
 'standard_direct_large':'2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08',
 'standard_locked_import':'c19bc2ba0e3bb6c943b57aece4a1692dc287c3545c491e390d4c88f6453cb213',
 'source_local_locked':'874e319637bd6705273df9684c06b203b9d0adf434728cf45327c0ac4cd4c9f8',
 'source_core_build':'79d783401d9fefd4dca8d6dda2c3e823edb119bc0b2e598a0365ccd82d7cbfa6',
 'project_policy_transition_review':'73a1db0f9c4f5db375a83d1acce3420d2095655d856f4d0d428639fe0ae9648a'}
INPUTS_SHA='374457c92d398ad8accf878bcebd2e0ad9c4c4e7f6ce3e3e36815e2e20f36ef5'
def invoke(a,*,root,cli,get_flat_project,read_json,pin_validate,need,publish_files):
 root=Path(root).resolve();cli=Path(cli).resolve();here=cli.parent
 try:
  def sha(b):return hashlib.sha256(b).hexdigest()
  def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
  def digest(x):return sha(canon(x))
  def issha(x):return type(x)is str and re.fullmatch('[0-9a-f]{64}',x) is not None
  def path(p):return Path(p).absolute()
  def outside(p):return p.resolve()==p and not p.is_relative_to(root)
  # Precheck exact public source components, not an installed manifest.
  def exact_component(p,h,limit=16*1024*1024):
   need(p.is_file() and p.resolve()==p and 0<p.stat().st_size<=limit and p.stat().st_nlink==1 and sha(p.read_bytes())==h,'E_ENGINE','exact local module source '+p.name)
  for n,h in PINS.items():exact_component(here/(n+'.py'),h)
  exact_component(here/'SOURCE-CORE-INPUTS.json',INPUTS_SHA,65536)
  Policy,_,_,_,_=get_flat_project('standard-0.1-workbench-direct-large-locked')
  mods={}
  for n,h in PINS.items():
   p=here/(n+'.py');m=importlib.import_module(n);need(Path(m.__file__).resolve()==p,'E_ENGINE','exact dispatched local component '+n);exact_component(p,h);mods[n]=m
  M=mods['project_multifile_text'];T=mods['project_text_bootstrap'];L=mods['library_lock'];PR=mods['package_resolution'];Local=mods['source_local_locked'].LocalProfile;C=mods['project_policy_transition_review']
  import source_local_workspace as W
  need(Path(W.__file__).resolve()==here/'source_local_workspace.py','E_ENGINE','same exact original local dispatcher')
  exact_component(here/'SOURCE-CORE-INPUTS.json',INPUTS_SHA,65536)
  def cap(p,limit=M.LIMIT,external=True):
   q,b,i=M.capture(p,limit)
   need(i['file_identity'][6]==1 and (not external or outside(q)),'E_INPUT','distinct canonical source-local file outside checkout')
   # Bind the original exact source-local capture/parse helper as well as
   # the existing multi-file anchored capture; both must read same bytes/inode.
   original,ident=C.capture(q,limit)
   need(original==b and list(ident)==i['file_identity'][:6],'E_STALE','original and module capture identities differ')
   return q,b,i
  component={}
  for n in [*PINS,'source_local_workspace','source_local_text',Path(__file__).stem]:
   p,b,i=cap(here/(n+'.py'),16*M.LIMIT,False)
   if n in PINS:
    need(i['raw_sha256']==sha(b)==PINS[n] and Path(mods[n].__file__).resolve()==p,'E_ENGINE','captured pinned local component differs '+n)
   component[n]=i
  p,b,i=cap(here/'SOURCE-CORE-INPUTS.json',65536,False);need(i['raw_sha256']==sha(b)==INPUTS_SHA,'E_ENGINE','captured original compiler input declaration differs');component['SOURCE-CORE-INPUTS.json']=i
  p,b,i=cap(cli,16*M.LIMIT,False);component['cli']=i
  def out(p):
   q=path(p);need(outside(q) and q.parent.is_dir() and not os.path.lexists(q) and not M.reserved(q),'E_OUTPUT','fresh explicit output outside checkout')
   return q,M.directory(q.parent)
  def watch_output(q,di):need(M.directory(q.parent)==di and outside(q),'E_STALE','reviewed output parent changed')
  def verify_rows(rows):
   for name,(i,limit,external) in rows.items():need(cap(i['path'],limit,external)[2]==i,'E_STALE','reviewed local input changed '+name)
  def add(rows,name,i,limit=M.LIMIT,external=True):
   need(name not in rows and all(i['file_identity'][:2]!=z[0]['file_identity'][:2]for z in rows.values()),'E_INPUT','distinct reviewed input identities')
   rows[name]=(i,limit,external)
  def derive(paths,options,att,attsha,dest,di,td):
   need(issha(attsha),'E_PIN','explicit trusted local builder attestation digest')
   mp,mi,mf,mapping,merged,ids,typed=M.read_modules(paths['manifest'],T)
   need(outside(mp) and all(outside(Path(x['capture']['path']))for x in mf),'E_INPUT','module inputs outside source checkout')
   rp,rraw,ri=cap(paths['rules_text']);ld=path(paths['library_dir'])
   need(outside(ld)and ld.is_dir()and not M.reserved(ld),'E_LIBRARY_LOCK','explicit local library-dir, no installed catalogue fallback')
   ld_id=M.directory(ld)
   at,ab,ai=cap(att,65536);need(at.name=='attestation.json'and sha(ab)==attsha,'E_PIN','exact local attestation bytes')
   rows={}
   for n,i in [('manifest',mi),('rules',ri),*[(('module:'+x['module']),x['capture'])for x in mf]]:
    need(i['file_identity'][6]==1,'E_INPUT','single-link exact module/rule source');add(rows,'draft:'+n,i)
   # Current local compiler inputs must remain exact before prepare and Gate.
   add(rows,'attestation',ai,65536)
   for n,limit in [('compatibility.json',65536),('vm.cpp',8*M.LIMIT),('bind-core',64*M.LIMIT)]:
    _,_,i=cap(at.parent/n,limit);add(rows,n,i,limit)
   for n,i in component.items():add(rows,'component:'+n,i,65536 if n=='SOURCE-CORE-INPUTS.json' else 16*M.LIMIT,False)
   roots=set()
   for n in T.parse(merged).body:
    if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='use':
     x=n.value;need(len(x.args) in (2,3) and not x.keywords,'E_TEXT','exact use syntax')
     target=T.text.literal(x.args[0]);need(type(target)is str and target.count('::')==1 and target.split('::')[0].count('@')==1,'E_TEXT','exact qualified use coordinate')
     roots.add(L.coord(*target.split('::')[0].split('@')))
   # First admitted scope is real explicit nonempty pure local library closure.
   need(bool(roots),'E_SCOPE','module text pilot requires at least one explicit local library use')
   appkey=L.coord(options['package'],options['version']);closure={}
   fd=os.open(ld,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
   try:
    for k in sorted(roots):
     pkg=L.read_package(fd,*k);lock,refs=PR.discover(pkg,ld)
     for row in [{'id':k[0],'version':k[1],'sha256':L.digest(pkg)},*L.validate_lock(lock)]:
      key=(row['id'],row['version']);need(key!=appkey and (key not in closure or closure[key]==row),'E_LIBRARY_LOCK','local closure collision')
      closure[key]=row;need(len(closure)<=L.MAX_PACKAGES,'E_RESOURCE','local package bound')
   finally:os.close(fd)
   lock={'schema':'bind-library-lock-v1','packages':[closure[k]for k in sorted(closure)]};L.validate_lock(lock)
   explicit=paths.get('library_lock')
   if explicit:
    lp,lb,li=cap(explicit);need(not M.reserved(lp) and L.parse(lb)==lock,'E_LIBRARY_LOCK','explicit lock differs from exact declared local closure');add(rows,'explicit-lock',li)
   else:
    lp=td/'derived.lock.json';lp.write_bytes(canon(lock)+b'\n')
   # Capture every library before formation and compare original actual lock.
   for row in lock['packages']:
    n=row['id']+'@'+row['version']+'.json';_,b,i=cap(ld/n)
    obj=L.parse(b);need(L.digest(obj)==row['sha256'] and not obj.get('imports') and not any(x.get('imports')for x in obj.get('modules',{}).values()),'E_SCOPE','exact pure local library, no provider')
    add(rows,'library:'+n,i)
   need(sum(z[0]['file_identity'][3]for n,z in rows.items()if n.startswith('library:'))<=8*M.LIMIT,'E_RESOURCE','bounded local library closure')
   # Actual original parser/placement/locked formation; never installed().
   d=M.derive({'manifest':mp,'rules_text':rp,'library_dir':ld,'library_lock':lp},options,mods,td)
   need(d['inputs']['manifest']==mi and d['inputs']['module_files']==mf and d['inputs']['rules_text']==ri and d['lock']==lock and d['module_mapping']==mapping,'E_STALE','same actual module capture and lock')
   actual_lock,_=PR.discover(d['app'],ld);need(actual_lock==lock,'E_LIBRARY_LOCK','unused or extra declared local library closure')
   need(d['proof']['grant_source']=='none_from_library_lock' and d['proof']['ordinary_input']['grant_source']=='none_from_library_lock','E_SCOPE','library lock grants nothing')
   def watch():
    verify_rows(rows);M.verify_inputs(d);need(M.directory(ld)==ld_id,'E_STALE','local library directory changed');watch_output(dest,di)
   watch()
   policy=Policy(d['rules'],d['policy_sha256']);profile=Local(policy,at,attsha);pre=profile.engine.prepare(d['source'],1);c=pre['check']
   need(c['effect_mask']==0 and c['independent_transport_verified'] is True and c['requires_atomic'] is False and c['may_pause'] is False,'E_SCOPE','actual local pure checked core')
   watch()
   inp=copy.deepcopy(d['inputs'])
   if explicit is None:inp.pop('library_lock') # generated private identity not part of separate review
   summary={'schema':SCHEMA,'options':options,'inputs':inp,'module_mapping':mapping,'lock_source':'explicit_existing'if explicit else 'generated_from_exact_local_use_closure','complete_lock':lock,'source_sha256':d['source_sha256'],'policy_sha256':d['policy_sha256'],'policy':d['rules'],'entry':d['entry'],'independent_rules_readable':'\n'.join(x['id']+': '+repr(x['args'])+' → '+repr(x['expected'])for x in d['rules']['cases']),'locked_provenance_sha256':digest(d['proof']),'checked':{k:c[k]for k in ('entry','source_sha256','source_kind','source_schema','revision','resolved_graph_sha256','checked_ir_sha256','effect_mask','requires_atomic','may_pause','independent_transport_verified')},'attestation':str(at),'attestation_sha256':attsha,'local_core_sha256':profile.engine.core_sha,'engine_pins_sha256':digest(profile.engine.pins),'cli_sha256':sha(cli.read_bytes()),'component_inputs':component,'captured_inputs':{k:z[0]for k,z in rows.items()},'destination':str(dest),'destination_parent_identity':di,'approval_granted':False,'business_accepted':False,'workspace_created':False,'official_equivalence_claimed':False,'native_admitted':False,'host_granted':False}
   return summary,d,rows,watch
  if a.source_local_action=='plan':
   need(a.module_manifest and a.text_source is None and a.library_dir is not None,'E_INPUT','explicit module manifest and local library-dir only')
   dest,di=out(a.directory);rv,ri=out(a.review);need(dest!=rv,'E_OUTPUT','distinct project and review')
   paths={'manifest':a.module_manifest,'rules_text':a.rules_text,'library_dir':a.library_dir}
   if a.library_lock is not None:paths['library_lock']=a.library_lock
   with tempfile.TemporaryDirectory(prefix='bind-local-module-plan-')as td:
    r,d,rows,watch=derive(paths,{'package':a.package,'version':a.version,'entry':a.entry},a.attestation,a.attestation_sha256,dest,di,Path(td))
    need(rv not in {Path(z[0]['path'])for z in rows.values()},'E_OUTPUT','review must not alias captured input')
    watch();watch_output(rv,ri);b=canon(r)+b'\n';need(len(b)<=8*M.LIMIT,'E_RESOURCE','bounded local module review receipt');publish_files([(rv,b)])
    watch();watch_output(rv,ri);need(cap(rv,8*M.LIMIT)[1]==b,'E_PIN','actual exact published local module review');token=sha(b)
   cmd=' '.join(shlex.quote(x)for x in [str(cli),'project','source-local','start','--module-review','--review',str(rv),'--accept-reviewed-rules','--review-sha256',token,'--directory',str(dest)])
   return {**r,'ok':True,'review_file':str(rv),'review_sha256':token,'start_command':cmd},0
  need(a.source_local_action=='start' and a.module_review and a.review and a.accept_reviewed_rules and issha(a.review_sha256) and all(getattr(a,k,None)is None for k in ('attestation','attestation_sha256','package','entry','library_dir','library_lock','policy','approved_spec_sha256')),'E_INPUT','explicit new reviewed local module start only')
  rp,rb,rr=cap(a.review,8*M.LIMIT);need(sha(rb)==a.review_sha256,'E_PIN','exact reviewed module digest');old=C.parse(rb)
  need(cap(rp,8*M.LIMIT)[2]==rr and old.get('schema')==SCHEMA and old.get('approval_granted')is False and old.get('business_accepted')is False and old.get('workspace_created')is False and old.get('cli_sha256')==sha(cli.read_bytes()),'E_PIN','exact previous local module/CLI review')
  dest,di=out(a.directory);need(str(dest)==old['destination'] and di==old['destination_parent_identity'],'E_OUTPUT','same reviewed fresh destination')
  inp=old['inputs'];paths={'manifest':Path(inp['manifest']['path']),'rules_text':Path(inp['rules_text']['path']),'library_dir':Path(inp['library_dir'])}
  if 'library_lock'in inp:paths['library_lock']=Path(inp['library_lock']['path'])
  with tempfile.TemporaryDirectory(prefix='bind-local-module-start-')as td:
   td=Path(td);r,d,rows,watch=derive(paths,old['options'],old['attestation'],old['attestation_sha256'],dest,di,td)
   need(canon(r)==canon(old) and cap(rp,8*M.LIMIT)[2]==rr,'E_STALE','exact original module/rules/lock/core review changed')
   add(rows,'review',rr,8*M.LIMIT)
   app=td/'app.json';policy=td/'policy.json';lock=td/'start.lock.json'
   for p,x in ((app,d['app']),(policy,d['rules']),(lock,d['lock'])):p.write_bytes(canon(x)+b'\n')
   b=SimpleNamespace(source_local_action='start',review=None,review_sha256=None,accept_reviewed_rules=False,attestation=Path(r['attestation']),attestation_sha256=r['attestation_sha256'],package=app,entry=d['options']['entry'],library_dir=d['library_dir'],library_lock=lock,policy=policy,approved_spec_sha256=d['policy_sha256'],directory=dest)
   watch()
   e={'check_inputs':watch,'source_sha256':d['source_sha256'],'policy_sha256':d['policy_sha256'],'checked_ir_sha256':r['checked']['checked_ir_sha256'],'engine_pins_sha256':r['engine_pins_sha256'],'locked_provenance_sha256':r['locked_provenance_sha256']}
   x,rc=W.invoke(b,root=root,cli=cli,get_flat_project=get_flat_project,read_json=read_json,pin_validate=pin_validate,need=need,publish_files=publish_files,reviewed=e)
   return {**x,'review_file':str(rp),'review_sha256':a.review_sha256,'module_mapping':r['module_mapping'],'text_is_historical_draft':True,'complete_lock':r['complete_lock'],'local_build_attestation_sha256':r['attestation_sha256']},rc
 except Exception as e:
  return {'ok':False,'code':getattr(e,'code','E_INPUT'),'error':str(e)},2
