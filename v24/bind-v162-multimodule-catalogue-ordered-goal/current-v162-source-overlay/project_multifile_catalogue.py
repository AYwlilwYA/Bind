"""Catalogue-backed ordinary multi-file review. Temporary exact closure only.
The existing module parser, actual installed catalogue resolver, independent
rule review, locked formation, original Gate and accepted project own semantics.
The review holds stable installed-source/lock hashes, never scratch paths.
"""
from pathlib import Path
import contextlib,io,os,sys
CATALOGUE_PIN='526a3514190ec5fcda7131a0397bb7e2efa33b2410c7914fa0bb5815fe0903e1'
def derive(paths,options,mods,stage,result,q,base):
 old=mods['project_text_bootstrap'];L=mods['library_lock'];d=mods['standard_direct_large'];locked=mods['standard_locked_import']
 need=base.need;canon=base.canon;sha=base.sha
 need(set(paths)=={'manifest','rules_text'} and set(options)=={'package','version','entry'},'E_INPUT','exact catalogue module manifest and independent rules')
 root=Path(result['root']).resolve();here=Path(result['current_cli']).parent
 cp=q.verified_pack_file(root,result['current_cli'],str((here/'project_catalog_text_bootstrap.py').relative_to(root)))
 need(sha(cp.read_bytes())==CATALOGUE_PIN,'E_ENGINE','exact original catalogue resolver required')
 import project_catalog_text_bootstrap as catalog
 need(Path(catalog.__file__).resolve()==cp,'E_ENGINE','exact dispatched installed catalogue resolver')
 root,entry,w,component,installed_recheck,facts,midentity=catalog.capture_setup(result)
 for p in (Path(__file__).absolute(),Path(base.__file__).absolute()):
  need(p.parent==entry.parent,'E_ENGINE','exact current catalogue module component')
  component(p)
 installed_recheck()
 mp,mi,files,mapping,merged,ids,typed_aliases=base.read_modules(paths['manifest'],old)
 rp,rraw,ri=base.capture(paths['rules_text']);base.ascii_ast(rraw,old)
 need(tuple(ri['file_identity'][:2])not in ids,'E_INPUT','independent rules must be distinct from module sources')
 declared=catalog.uses(merged,options['package'],options['version'])
 need(options['package']+'@'+options['version'] not in w.rows,'E_LIBRARY_LOCK','application coordinate collides with installed catalogue')
 roots=sorted({v['coordinate']for v in declared.values()});closure={}
 def add(k):
  if k in closure:return
  need(len(closure)<128 and k in w.rows,'E_LIBRARY_LOCK','unknown/bounded exact installed catalogue coordinate: '+k)
  r=w.rows[k];need(r['scope']=='pure' and r['modules_package'] is True and not r['declared_provider_references'] and not r['declared_provider_import_modules'],'E_SCOPE','ordinary catalogue only exact pure libraries, no providers')
  p=root/r['source_path'];b,z=component(p,r['raw_sha256'],base.LIMIT);obj=L.parse(b)
  need('@'.join(L.package_coordinate(obj))==k and L.digest(obj)==r['canonical_sha256'],'E_LIBRARY_LOCK','exact catalogue coordinate/source differs: '+k)
  deps=sorted({'@'.join(coord)for coord,_,_ in w.resolver.sites(obj)if '@'.join(coord)!=k})
  need(deps==r['direct_source_package_references'] and not any(m.get('imports')for m in obj['modules'].values()),'E_LIBRARY_LOCK','actual installed source closure/provider differs: '+k)
  closure[k]={'coordinate':k,'path':r['source_path'],'canonical_sha256':r['canonical_sha256'],'raw_sha256':r['raw_sha256'],'source_identity':z['identity'],'bytes':z['bytes'],'mode':z['mode'],'dependencies':deps}
  for dep in deps:add(dep)
 for k in roots:add(k)
 for v in declared.values():
  exp=[e for e in w.rows[v['coordinate']]['exports']if e.get('name')==v['export']]
  need(len(exp)==1 and exp[0].get('declared_definition_found')is True,'E_LINK','exact declared catalogue export required')
  if exp[0].get('type_params'):
   need('type_arguments'in v,'E_SCOPE','multi-file generic use requires exact closed type arguments')
   old.explicit_closed_signature(exp[0],v['type_arguments'])
  else:need('type_arguments'not in v,'E_TYPE','explicit type arguments require a generic export')
 need(sum(z['bytes']for z in closure.values())<=8*base.LIMIT,'E_RESOURCE','bounded staged exact library closure')
 installed_recheck();libdir=stage/'libraries'
 with contextlib.redirect_stdout(io.StringIO()):w.cat.stage(w.catalog,w.rows,root,libdir,roots,False)
 need(set(p.name for p in libdir.iterdir())=={k+'.json'for k in closure},'E_LIBRARY_LOCK','original staged files differ from exact closure')
 lib_id=base.directory(libdir);library_bytes={};stage_inputs={}
 for k,z in sorted(closure.items()):
  p,b,i=base.capture(libdir/(k+'.json'))
  need(sha(b)==z['raw_sha256'] and L.digest(L.parse(b))==z['canonical_sha256'],'E_PIN','actual staged library differs')
  library_bytes[p.name]=b;stage_inputs[p]=i
 lock=L.pin(libdir,sorted(closure))
 # The unchanged original text parser remains the sole source parser.
 app,params,_=old.source_draft(merged,options['package'],options['version'],options['entry'],lock,libdir,allow_operator_helpers=bool(typed_aliases))
 flat=app['modules']['main']['defs'];expected={f for fs in mapping.values()for f in fs}
 if typed_aliases:need(not set(flat)-expected,'E_SCOPE','multi-file implicit syntax helpers remain unsupported; explicit generic adapters only')
 need(set(flat)==expected,'E_DIFF','exact original parser and declared module membership differ')
 need(app['exports']==[options['entry']] and not typed_aliases&set(app['exports']),'E_DIFF','only authored root exported; generic adapters private')
 app={**app,'modules':{m:{'defs':{f:flat[f]for f in fs}}for m,fs in mapping.items()}}
 rootid=options['package']+'@'+options['version']+'::'+options['entry'];rules=old.rules_draft(rraw,rootid,params)
 ap=stage/'package.json';lp=stage/'library.lock.json';ap.write_bytes(L.canonical(app)+b'\n')
 lockreceipt=w.cli('package-lock','--package',ap,'--package-entry',options['entry'],'--library-dir',libdir,'--output',lp,*w.typed_flags())
 need(lockreceipt['lock']==lock and L.parse(lp.read_bytes())==lock and lockreceipt['lock_sha256']==L.digest(lock) and lockreceipt['application_sha256']==L.digest(app) and lockreceipt['business_approval'] is False and lockreceipt['runtime_execution'] is False and lockreceipt['checked_library_input']['grant_source']=='none_from_library_lock','E_LIBRARY_LOCK','declared catalogue closure differs from actual selected-entry lock; remove unused or stale use declarations')
 for p in (ap,lp):stage_inputs[p]=base.capture(p,8*base.LIMIT if p==ap else base.LIMIT)[2]
 src,proof=locked.formation(app,options['entry'],lock,libdir,d)
 wire,_,_=d.wire_from_direct(src);orig,definitions=d.up.views(wire)
 for name,fs in mapping.items():
  for f in fs:
   k=options['package']+'@'+options['version']+'::'+f
   need(k in definitions and orig[k]['module']==name and orig[k]['definition']==f,'E_DIFF','exact actual global DefID and module placement differ')
 # Stable review evidence contains no dependency scratch paths/identities.
 # Re-derive from actual authenticated installed catalogue on each start.
 inputs={'manifest':mi,'module_files':files,'rules_text':ri,
  'catalogue_origin':{'schema':'bind-module-catalogue-origin-v1','manifest_sha256':w.manifest_sha,'original_cli_sha256':w.cli_sha,'declared_uses':declared,'root_coordinates':roots,'packages':[closure[k]for k in sorted(closure)],'lock':lock,'lock_sha256':L.digest(lock),'lock_raw_sha256':sha(lp.read_bytes()),'actual_selected_application_sha256':L.digest(app),'installed_components':facts(),'authority_granted':False,'business_approval':False,'runtime_execution':False}}
 def guard():
  installed_recheck()
  for r in [mi,ri,*[x['capture']for x in files]]:
   need(base.capture(r['path'])[2]==r,'E_STALE','exact reviewed module or rules changed')
  need(base.directory(libdir)==lib_id and set(p.name for p in libdir.iterdir())==set(library_bytes),'E_STALE','actual temporary catalogue library directory changed')
  for p,i in stage_inputs.items():
   need(base.capture(p,8*base.LIMIT if p==ap else base.LIMIT)[2]==i,'E_STALE','exact actual catalogue staging changed')
 guard()
 return {'inputs':inputs,'options':options,'source':src,'app':app,'lock':lock,'library_dir':libdir,'library_bytes':library_bytes,'proof':proof,'rules':rules,'entry':rootid,'source_sha256':sha(canon(src)),'policy_sha256':sha(canon(rules)),'module_mapping':mapping,'catalogue_guard':guard}
