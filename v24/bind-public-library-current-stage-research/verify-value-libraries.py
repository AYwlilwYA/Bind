#!/usr/bin/env python3
"""Reproduce bounded pure package calls; no project Store or host grants."""
import argparse,hashlib,json,os,pathlib,struct,subprocess
P=pathlib.Path
HERE=P(__file__).resolve().parent
COMMIT='401da1b00f09f21f789875e1c3caff0dc2ec19f9'
CLI={'0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd','a680df673e565d88096972354b107337245e82ea9e074cb38e16d0b4f7d814d2'}
CORE='5799c3b6dd7eceedf05dccba62e07274b53b18f45157607bb8a62f3d87613a01'
UNICODE={'v24/v15-standard-library/stdlib/Bind.Std@9.json':'5e5892f2fb0796284a59fe86fa95af7b5a9bd55972ba03e3310e7425e7e39d32','v24/bind-v102-unicode-scalar/library/Bind.Unicode.Scalar@1.json':'a95bbd4763a5a2ad2f5f79d89a07d2fe32cc23ca767cac2b03977c95cd464c31','v24/bind-v102-unicode-scalar/scalar.lock.json':'1826a1e08f208c8e1cddf9d8d0adae356405fdb422902177fa26a175ee011fce'}
MANIFEST='5e86e5513796fe2eea128ef417deee81453a2e51d5246972b7515f6b21eceedc'
H=lambda b:hashlib.sha256(b).hexdigest()
def need(ok,why):
 if not ok:raise ValueError(why)
def exact(p):
 p=P(p).absolute();need(p.resolve()==p and p.is_file(),'exact regular nonsymlink path required');return p
def main():
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
 for k in ['repo','bind','core','unicode-library']:p.add_argument('--'+k,required=True)
 a=p.parse_args();repo=P(a.repo).absolute();need(repo.resolve()==repo,'exact repository path required')
 b=exact(a.bind);c=exact(a.core);need(H(b.read_bytes())in CLI and H(c.read_bytes())==CORE,'exact verified 521/522 source CLI and local core required')
 env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0','GIT_TERMINAL_PROMPT':'0'}
 def git(path):return subprocess.check_output(['/usr/bin/git','-C',str(repo),'show',COMMIT+':'+path],env=env,timeout=30)
 m=(HERE/'catalog-extended-values.json').read_bytes();need(H(m)==MANIFEST,'reviewed candidate manifest differs')
 rows={r['path']:r for r in json.loads(m)['rows']}
 empty=exact(HERE/'empty.lock.json');need(json.loads(empty.read_bytes())=={'packages':[],'schema':'bind-library-lock-v1'},'exact empty dependency lock')
 u=P(a.unicode_library).absolute();need(u.resolve()==u and u.is_dir(),'exact Unicode library directory')
 for path,sha in UNICODE.items():
  raw=git(path);need(H(raw)==sha and exact(u/P(path).name).read_bytes()==raw,'Unicode staged source/lock differs from exact public Git')
 results=[]
 def run(package,entry,args,expected,lock):
  z=subprocess.run([str(b),'run','--package',str(package),'--package-entry',entry,'--library-dir',str(package.parent),'--library-lock',str(lock),'--core',str(c),'--core-sha256',CORE,'--args',json.dumps(args,ensure_ascii=False)],env=env,capture_output=True,timeout=120)
  r=json.loads(z.stdout);v=r.get('core',{})
  need(z.returncode==0 and r.get('ok')is True and v.get('value')==expected and v.get('effect_mask')==0 and v.get('independent_transport_verified')is True,f'{entry} disagrees: {r}')
  results.append({'entry':entry,'expected':expected,'actual':v['value'],'checked_ir_sha256':v['checked_ir_sha256'],'effect_mask':v['effect_mask']})
 for rel,entry,args,expected in json.loads((HERE/'cases.json').read_bytes()):
  rel='v24/'+rel;raw=git(rel);need(H(raw)==rows[rel]['raw_sha256'] and exact(repo/rel).read_bytes()==raw,'exact reviewed pure library differs')
  if entry=='i64_to_f64_bits':need(expected['bits_hex']==struct.pack('>d',float(args['value'])).hex(),'reference changed')
  run(repo/rel,entry,args,expected,empty)
 for entry,args,expected in json.loads((HERE/'unicode-cases.json').read_bytes()):
  run(u/'Bind.Unicode.Scalar@1.json',entry,args,expected,u/'scalar.lock.json')
 print(json.dumps({'ok':True,'cases':len(results),'results':results,'store_created':False,'approval_granted':False,'independent_ir_second_run':False},ensure_ascii=False))
if __name__=='__main__':main()
