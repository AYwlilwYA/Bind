#!/usr/bin/env python3
"""Detached original file-source formation, no Store or new provider authority."""
import argparse,hashlib,json,os,pathlib,runpy,subprocess,sys
P=pathlib.Path;HERE=P(__file__).resolve().parent
H=lambda b:hashlib.sha256(b).hexdigest()
C=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
COMMIT='799993fc2a7b0e4a8db1aa7a124a3395cdcb146f'
CORESHA='36a0de9e4ff40702cd2afd43e318e5a865fa9275f35ea5429c674a7d81c14247'
CLISHA='0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd'
PATHS=['v24/bind-v43-stdlib-input/library/Bind.IO.InputCursor@1.json','v24/bind-csv-pure-local-research/Bind.Bytes.Pure@1.json','v24/bind-text-partition-library/Bind.Text.Partition@1.json','v24/bind-text-delimiter-library/Bind.Text.Delimiter@1.json']
def main():
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
 for k in ('repo','bind','core','directory'):p.add_argument('--'+k,required=True)
 a=p.parse_args();repo=P(a.repo).absolute();cli=P(a.bind).resolve();core=P(a.core).resolve();dest=P(a.directory).absolute()
 if repo.resolve()!=repo or dest.exists() or dest.is_relative_to(repo) or H(cli.read_bytes())!=CLISHA or H(core.read_bytes())!=CORESHA:raise ValueError('exact real measured CLI/core and fresh detached directory required')
 os.environ['PYTHONDONTWRITEBYTECODE']='1';dest.mkdir(mode=0o700);lib=dest/'library';lib.mkdir()
 lock=json.loads((HERE/'small.lock.json').read_bytes());rows={(x['id'],x['version']):x['sha256']for x in lock['packages']}
 for rel in PATHS:
  raw=subprocess.check_output(['git','-C',str(repo),'show',COMMIT+':'+rel],timeout=30);x=json.loads(raw)
  if H(C(x))!=rows[(x['id'],x['version'])]:raise ValueError('exact public dependency differs')
  (lib/P(rel).name).write_bytes(raw)
 sys.path.insert(0,str(cli.parent));m=runpy.run_path(str(cli),run_name='original_file_loader');m['get_flat_project'](edit_profile='standard-0.1-workbench-direct-file-locked')
 import project_text_bootstrap as T,library_lock as L,standard_file_source as F
 if L.pin(lib,sorted(x['id']+'@'+x['version']for x in lock['packages']))!=lock:raise ValueError('original computed lock differs')
 app,_,_=T.source_draft((HERE/'file-text-fields.bind').read_bytes(),'Local.FileTextFields','1','parse_file',lock,lib,allow_operator_helpers=False)
 graph,proof=F.formation(app,'parse_file',lock,lib);raw=C(F.lower(graph));bundle=dest/'bundle.json';bundle.write_bytes(raw);src=H(raw)
 inp=dest/'input.txt';inp.write_bytes('名称=中,🙂,'.encode());args=dest/'args.json';args.write_bytes(b'{}')
 def run(tag,argv,expect=True):
  z=subprocess.run([str(core),*map(str,argv)],capture_output=True,timeout=90);(dest/(tag+'.stdout')).write_bytes(z.stdout);(dest/(tag+'.stderr')).write_bytes(z.stderr);r=json.loads(z.stdout)
  if (z.returncode==0 and r.get('ok')is True)!=expect:raise ValueError('actual original result differs: '+str(r))
  return r
 ck=run('check',['check',bundle,'--expect-source-sha',src,'--revision','1'])
 tr=run('translate',['translate',bundle,'--expect-source-sha',src,'--revision','1'])
 x=run('source',['run',bundle,'--expect-source-sha',src,'--revision','1','--args-file',args,'--budget','15000000','--allow-host','stdlib-readonly','--stdlib-input',inp])
 bad=run('denied',['run',bundle,'--expect-source-sha',src,'--revision','1','--args-file',args,'--budget','15000000'],False)
 expected={'case':'Ok','value':{'key':'名称','values':['中','🙂','']}}
 if x['value']!=expected or bad.get('code')!='E_FFI_DENIED' or x['checked_ir_sha256']!=tr['checked_ir_sha256'] or ck['effect_mask']!=64 or not ck['independent_transport_verified']:raise ValueError('independent expected result or effect/lock verification differs')
 print(json.dumps({'ok':True,'value':x['value'],'checked_ir_sha256':ck['checked_ir_sha256'],'missing_grant':bad['code'],'store_created':False,'ordinary_file_wrapper_registered':False,'separate_ir_run':False},ensure_ascii=False))
if __name__=='__main__':main()
