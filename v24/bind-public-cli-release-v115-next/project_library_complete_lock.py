"""Read-only ordinary package closure diagnostics. Existing lock/formation/check remain authoritative."""
from pathlib import Path
import contextlib,io,json,os,stat,sys,tempfile

def preview(a,w,H,root,cli):
 from project_library_workflow import need,fail,rawhash
 L=w.resolver.L
 need(a.coordinate is None and a.package is not None and a.library_lock is not None,'E_INPUT','use either an installed coordinate or --package APP --library-lock OLD with --entry')
 # Snapshot only the explicitly supplied detached package and lock. No workspace access.
 app=H.read(a.package);old=H.read(a.library_lock);entry=H.local_entry(app,a.entry);appkey=L.package_coordinate(app)
 need(isinstance(app.get('modules'),dict),'E_SCOPE','ordinary module package required')
 rows=L.validate_lock(old);oldmap={(r['id'],r['version']):r for r in rows}
 need(appkey not in oldmap,'E_LIBRARY_LOCK','application coordinate must not be in original dependency lock')
 originals={Path(p):rawhash(p) for p in (a.package,a.library_lock)}
 need(H.read(a.package)==app and H.read(a.library_lock)==old,'E_PIN','input package or lock changed during snapshot')
 with tempfile.TemporaryDirectory(prefix='bind-complete-lock-preview-') as td:
  t=Path(td);lib=t/'library';af=t/'app.json';H.write(af,app)
  seeds=sorted(set(oldmap)|{dest for dest,_,_ in w.resolver.sites(app) if dest!=appkey})
  # Original catalogue validates all declared source dependencies and raw/canonical identities.
  if seeds:
   with contextlib.redirect_stdout(io.StringIO()):w.cat.stage(w.catalog,w.rows,root,lib,['@'.join(k) for k in seeds],False)
  else:lib.mkdir()
  # Recheck the old exact rows rather than silently replacing stale locks.
  bundle,_=L.assemble(app,entry,old,lib)
  todo=list(bundle['packages']);seen={L.package_coordinate(p):p for p in todo}
  refs=[];missing={};total=sum(len(L.canonical(p)) for p in todo)
  fd=os.open(lib,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
  try:
   for pkg in todo:
    owner=L.package_coordinate(pkg)
    for dest,path,definition in w.resolver.sites(pkg):
     need(len(refs)<w.resolver.MAX_SITES,'E_LIBRARY_LOCK','semantic reference limit exceeded')
     site={'from':'@'.join(owner),'to':'@'.join(dest),'def':definition,'locator':path}
     refs.append(site)
     if dest!=appkey and dest not in oldmap:
      missing.setdefault(dest,[]).append(site)
     if dest in seen:continue
     need(len(seen)<=L.MAX_PACKAGES,'E_LIBRARY_LOCK','package limit exceeded')
     p=L.read_package(fd,*dest);row=w.rows.get('@'.join(dest))
     need(row is not None and L.digest(p)==row['canonical_sha256'],'E_LIBRARY_LOCK','unverified exact closure coordinate')
     total+=len(L.canonical(p));need(total<=L.MAX_BYTES,'E_LIBRARY_LOCK','combined package bytes exceed limit')
     seen[dest]=p;todo.append(p)
  finally:os.close(fd)
  additions=[{'id':k[0],'version':k[1],'sha256':L.digest(seen[k])} for k in sorted(missing)]
  complete={'schema':'bind-library-lock-v1','packages':sorted([*rows,*additions],key=lambda r:(r['id'],r['version']))}
  L.validate_lock(complete)
  # The original direct locked formation checks all supplied definitions, not only a reachable entry.
  # Use actual pinned CLI loader, not an alternative checker or manufactured accepted marker.
  for name in ('standard_locked_import.py','standard_direct_large.py'):
   p=cli.parent/name;rel=str(p.relative_to(root));m=w.standard_core_manifest['files'].get(rel,{})
   need(p.is_file() and p.resolve()==p and rawhash(p)==m.get('sha256'),'E_ENGINE','exact ordinary formation module required')
  main=sys.modules['__main__']
  need(Path(getattr(main,'__file__','')).resolve()==cli and callable(getattr(main,'get_flat_project',None)),'E_ENGINE','actual ordinary CLI loader required')
  main.get_flat_project('standard-0.1-workbench-direct-large')
  import standard_direct_large as direct,standard_locked_import as locked
  try:
   source,metadata=locked.formation(app,entry,complete,lib,direct)
   locked.validate(source,metadata,direct,initial=True)
  except direct.Error as e:
   # Preserve the original typed refusal as ordinary command JSON, never
   # recover by removing a definition or bypassing formation.
   fail(e.code,str(e))
  # Original selected-entry checked IR on the complete exact lock.
  lf=t/'complete.lock.json';H.write(lf,complete)
  checked=w.cli('check','--package',af,'--package-entry',entry,'--library-dir',lib,'--library-lock',lf,*w.typed_flags())
  core=checked['core'];ev=checked['library_input']
  need(checked['engine']['sha256']==w.prepared_core['sha256'] and core['effect_mask']==0 and not core.get('may_pause') and not core.get('requires_atomic') and core['independent_transport_verified'] is True and ev['lock_sha256']==L.digest(complete) and ev['application_sha256']==L.digest(app),'E_SCOPE','exact pure independent selected-entry check required')
  need(all(rawhash(p)==h for p,h in originals.items()),'E_PIN','input changed during preview')
  # One deterministic witness per required package, with total actual references.
  diagnostics=[{'required_exact_row':r,'reference_count':len(missing[(r['id'],r['version'])]),'first_reference':missing[(r['id'],r['version'])][0]} for r in additions]
  return {'ok':True,'schema':'bind-ordinary-complete-lock-preview-v1','entry':entry,'application_sha256':L.digest(app),'original_lock_sha256':L.digest(old),'complete_lock_sha256':L.digest(complete),'complete_lock':complete,'missing':diagnostics,'old_rows_preserved':len(rows),'all_supplied_definition_reference_count':len(refs),'checked_ir_sha256':core['checked_ir_sha256'],'ordinary_formation_checked':True,'authority_granted':False,'business_approval':False,'runtime_execution':False,'input_modified':False,'scope':'detached preview, exact installed catalogue only; no lock write or existing project change; no Gate/approval'}
