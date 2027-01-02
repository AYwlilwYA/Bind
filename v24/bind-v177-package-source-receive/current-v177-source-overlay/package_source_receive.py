"""Explicit pure source reception and fresh local checked archive; original install unchanged."""
from pathlib import Path
from types import SimpleNamespace
import hashlib,os,subprocess,sys,tempfile
import library_lock as L
import package_distribution as D

def register(subs):
 p=subs.add_parser('package-source-receive',help='Recheck exact source archive using reviewed local Core; produce new local archive and distinct origin receipt, not installation')
 p.add_argument('--archive',type=Path,required=True)
 p.add_argument('--archive-sha256',required=True)
 p.add_argument('--attestation',type=Path,required=True)
 p.add_argument('--attestation-sha256',required=True)
 p.add_argument('--output',type=Path,required=True)
 p.add_argument('--receipt',type=Path,required=True)

def invoke(a,*,root,cli,get_flat_project,need,publish_files):
 root=Path(root).resolve();cli=Path(cli).resolve()
 # Same actual attestation loader and known static check; no claim of old
 # producer authority or equivalent machine code. Never select core from archive.
 exact={'source_local_locked.py':'874e319637bd6705273df9684c06b203b9d0adf434728cf45327c0ac4cd4c9f8',
        'source_core_build.py':'79d783401d9fefd4dca8d6dda2c3e823edb119bc0b2e598a0365ccd82d7cbfa6',
        'SOURCE-CORE-INPUTS.json':'374457c92d398ad8accf878bcebd2e0ad9c4c4e7f6ce3e3e36815e2e20f36ef5'}
 raw=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
 for name,h in exact.items():
  p=cli.parent/name;need(p.is_file() and p.resolve()==p and raw(p)==h,'E_ENGINE','exact original local source attestation components')
 get_flat_project('standard-0.1-workbench-direct-large-locked')
 import source_local_locked as local
 need(Path(local.__file__).resolve()==cli.parent/'source_local_locked.py','E_ENGINE','exact original local attestation loader')
 att,core,proof,vm,info=local.load_attestation(a.attestation,a.attestation_sha256)
 targets=[p.absolute()for p in (a.output,a.receipt)]
 need(len(set(targets))==2 and all(p.parent.is_dir()and p.parent.resolve()==p.parent and not os.path.lexists(p) and not p.is_relative_to(root)and not p.is_relative_to(att.parent)for p in targets),'E_OUTPUT','two distinct new external archive/receipt files required')
 origin=a.archive.absolute();need(origin.resolve()==origin and origin.is_file(),'E_INPUT','explicit ordinary origin archive file')
 data=D.read_archive(origin);L.need(D.digest(a.archive_sha256)and D.rawsha(data)==a.archive_sha256,'archive raw SHA differs from trusted pin')
 doc=L.parse(data);L.need(L.canonical(doc)+b'\n'==data,'archive not canonical deterministic format')
 ak,found=D.validate(doc)
 with tempfile.TemporaryDirectory(prefix='bind-source-receive-') as t:
  t=Path(t);lib=t/'packages';lib.mkdir();D.scratch_materialize(lib,found);D.verify_closure(doc,ak,found,lib)
  _,ev=L.assemble(found[ak]['source'],doc['application']['entry'],doc['lock'],lib)
  lf=t/'lock.json';lf.write_bytes(L.canonical(doc['lock'])+b'\n')
  arg=SimpleNamespace(core=core,core_sha256=info['core_sha256'])
  current=D.checked_metadata(arg,cli,lib,ak,doc['application']['entry'],lf,ev)
  # Original checked_metadata does not expose effect mask. A second static
  # original check gates this *pure closed source-only* route; no VM call.
  cmd=[sys.executable,str(cli),'check','--package',str(lib/D.filename(ak)),'--package-entry',doc['application']['entry'],'--library-dir',str(lib),'--library-lock',str(lf),'--core',str(core),'--core-sha256',info['core_sha256']]
  z=subprocess.run(cmd,capture_output=True,timeout=180)
  r=L.parse(z.stdout);need(z.returncode==0 and r.get('ok')is True,'E_LIBRARY_LOCK','fresh pure selected entry check refused')
  c=r['core'];need(r['library_input']==ev and r['engine']['sha256']==current['core_sha256']==info['core_sha256']and c['checked_ir_sha256']==current['checked_ir_sha256']and c['effect_mask']==0 and c['may_pause']is False and c['requires_atomic']is False and c['independent_transport_verified']is True,'E_SCOPE','exact pure closed selected entry required')
  # All original declared references and members, licenses, entry identities
  # byte/canonical preserved. No old receipt rewritten. New archive carries
  # only actual current independently checked build, not claimed old check.
  new={**doc,'checked_build':current};D.validate(new)
  payload=L.canonical(new)+b'\n';L.need(len(payload)<=D.MAX_BYTES,'new source reception archive exceeds bound')
  old_sha=a.archive_sha256;new_sha=D.rawsha(payload)
  receipt={'schema':'bind-pure-package-source-reception-v1','origin_archive_sha256':old_sha,'origin_checked_build_declared_not_replayed':doc['checked_build'],'origin_producer_signature_verified':False,'new_local_archive_sha256':new_sha,'new_local_checked_build':current,'exact_application':doc['application'],'exact_lock':doc['lock'],'exact_members':[{'id':p['id'],'version':p['version'],'sha256':p['sha256']}for p in doc['packages']],'license_declarations_unchanged':doc['licenses'],'local_attestation_sha256':a.attestation_sha256,'local_core_sha256':info['core_sha256'],'official_equivalence_claimed':False,'authority_granted':False,'business_approval':False,'runtime_execution':False,'native_admitted':False,'installed':False,'scope':'exact source snapshot + fresh original local pure static check; no old build replay, publisher signature, project migration or installation'}
  need(D.rawsha(D.read_archive(origin))==old_sha,'E_PIN','origin archive changed')
  att2,core2,proof2,vm2,info2=local.load_attestation(att,a.attestation_sha256)
  need((att2,core2,proof2,vm2,info2)==(att,core,proof,vm,info),'E_PIN','local attestation/source/core changed')
  publish_files([(targets[0],payload),(targets[1],L.canonical(receipt)+b'\n')])
 return {'ok':True,'archive':str(targets[0]),'receipt':str(targets[1]),**receipt},0
