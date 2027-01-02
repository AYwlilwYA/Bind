#!/usr/bin/env python3
"""Bounded public-source availability list, actual V180 plans own dependency discovery.
No install, dynamic code from packages, Store, business acceptance or version upgrade.
"""
import argparse,hashlib,json,os,pathlib,re,stat,subprocess,sys
P=pathlib.Path
CLI_SHA='cdc317f9364e17fe116a9aa1e29c08a57143822f360d78b4129f1cfe2d621574'
SCHEMA='bind-public-source-candidate-list-v1'
SCOPE='explicit reviewed public source candidates only; actual V180 planner owns dependency closure, static checks and review; no installed catalogue/authority'
MAX_MANIFEST=65536;MAX_COUNT=64;MAX_PACKAGE=512*1024;MAX_TOTAL=1024*1024;MAX_TEXT=128*1024
H=lambda b:hashlib.sha256(b).hexdigest()
C=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
SHA=re.compile(r'[0-9a-f]{64}\Z');GIT=re.compile(r'[0-9a-f]{40}\Z')
COORD=re.compile(r'[A-Za-z][A-Za-z0-9_.-]{0,127}@[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z')
class Refusal(ValueError):
 def __init__(self,code,message,**detail):self.code=code;self.detail=detail;super().__init__(message)
def need(ok,code,message):
 if not ok:raise Refusal(code,message)
def parse(b):
 def pairs(xs):
  d={}
  for k,v in xs:need(k not in d,'E_MANIFEST','duplicate JSON key');d[k]=v
  return d
 def finite(v):raise Refusal('E_MANIFEST','nonfinite JSON prohibited')
 return json.loads(b,object_pairs_hook=pairs,parse_constant=finite)
def path(p):
 p=P(p).absolute();need(p.resolve()==p,'E_PATH','exact path (no symlinks): '+str(p));return p
def capture(p,limit):
 p=path(p);fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
 try:
  st=os.fstat(fd);need(stat.S_ISREG(st.st_mode)and st.st_size<=limit,'E_RESOURCE','bounded regular file required: '+str(p))
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(limit+1)
  after=os.fstat(fd);now=p.stat(follow_symlinks=False)
  ident=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns,x.st_mode)
  need(len(b)<=limit and ident(st)==ident(after)==ident(now),'E_STALE','captured file changed: '+str(p))
  return b
 finally:os.close(fd)
def put(p,b):
 with p.open('xb')as f:f.write(b)
def git(repo,*argv):
 # No fetch/checkout/hooks/filters; only fixed commit tree or blob reads.
 env={k:v for k,v in os.environ.items()if not k.startswith('GIT_')}
 env.update(GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0',GIT_OPTIONAL_LOCKS='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null',GIT_CONFIG_COUNT='0',LC_ALL='C')
 p=subprocess.run(['/usr/bin/git','-C',str(repo),*argv],env=env,capture_output=True,timeout=30)
 need(p.returncode==0,'E_PUBLIC','exact local Git object missing or unreadable; do not fetch automatically')
 need(len(p.stdout)<=MAX_PACKAGE+1024,'E_RESOURCE','bounded public Git object')
 return p.stdout
def coord(x):return type(x)is str and COORD.fullmatch(x)and x.split('@')[1].lower()not in ('latest','head','stable')
def catalog(a):
 repo=path(a.repo);need(repo.is_dir(),'E_PATH','exact local public Git checkout directory')
 m=path(a.manifest);b=capture(m,MAX_MANIFEST);need(type(a.manifest_sha256)is str and SHA.fullmatch(a.manifest_sha256)and H(b)==a.manifest_sha256,'E_PIN','explicit reviewed manifest raw digest differs')
 d=parse(b);need(type(d)is dict and set(d)=={'schema','commit','tree','rows','scope'}and d['schema']==SCHEMA and d['scope']==SCOPE and type(d['commit'])is str and GIT.fullmatch(d['commit'])and type(d['tree'])is str and GIT.fullmatch(d['tree']),'E_MANIFEST','exact bounded public candidate schema')
 need(type(d['rows'])is list and 1<=len(d['rows'])<=MAX_COUNT,'E_RESOURCE','bounded candidate count')
 seen=set();paths=set();total=0
 for r in d['rows']:
  need(type(r)is dict and set(r)=={'coordinate','path','blob_sha1','bytes','raw_sha256','canonical_sha256','exports'}and coord(r['coordinate']),'E_MANIFEST','exact candidate coordinate row')
  k=r['coordinate'];need(k not in seen,'E_CONFLICT','duplicate candidate coordinate: '+k);seen.add(k)
  p=r['path'];need(type(p)is str and p.startswith('v24/')and len(p)<=512 and not any(x in ('','.','..')for x in p.split('/'))and '\\'not in p and re.fullmatch(r'[A-Za-z0-9_.@/-]+',p) and p.split('/')[-1]==k+'.json' and p not in paths,'E_PATH','invalid or duplicate candidate relative source path');paths.add(p)
  need(type(r['bytes'])is int and 0<r['bytes']<=MAX_PACKAGE and type(r['blob_sha1'])is str and GIT.fullmatch(r['blob_sha1'])and all(type(r[h])is str and SHA.fullmatch(r[h])for h in ('raw_sha256','canonical_sha256')),'E_MANIFEST','exact candidate digests')
  need(type(r['exports'])is list and all(type(x)is str and bool(x)and len(x)<=128 for x in r['exports'])and r['exports']==sorted(set(r['exports'])),'E_MANIFEST','bounded exact declared export facts')
  total+=r['bytes'];need(total<=MAX_TOTAL,'E_RESOURCE','bounded total candidate bytes')
 need([r['coordinate']for r in d['rows']]==sorted(seen),'E_MANIFEST','canonical coordinate order')
 need(git(repo,'rev-parse',d['commit']+'^{tree}').decode().strip()==d['tree'],'E_PIN','explicit public commit/tree mismatch')
 payload={}
 for r in d['rows']:
  p=r['path'];record=git(repo,'ls-tree','-z',d['commit'],'--',p)
  expected=('100644 blob '+r['blob_sha1']+'\t'+p+'\0').encode()
  need(record==expected,'E_PIN','exact public tree member/mode differs: '+p)
  size=git(repo,'cat-file','-s',r['blob_sha1']).decode().strip()
  need(size.isascii()and size.isdigit()and int(size)==r['bytes'],'E_PIN','exact public blob size differs')
  raw=git(repo,'cat-file','blob',r['blob_sha1'])
  need(len(raw)==r['bytes']and H(raw)==r['raw_sha256']and hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==r['blob_sha1'],'E_PIN','exact public blob identity differs')
  obj=parse(raw);need(type(obj)is dict and type(obj.get('id'))is str and type(obj.get('version'))is str and obj['id']+'@'+obj['version']==r['coordinate'] and H(C(obj))==r['canonical_sha256']and type(obj.get('exports'))is list and sorted(obj['exports'])==r['exports'],'E_PIN','exact public package canonical content/exports differ')
  payload[r['coordinate']]=raw
 need(capture(m,MAX_MANIFEST)==b,'E_STALE','manifest changed during public object verification')
 return repo,m,b,d,payload
def prepare(a,repo,m,mb,d,src):
 cli=path(a.bind);at=path(a.attestation);out=path(a.output)
 cb=capture(cli,2*1024*1024);ab=capture(at,MAX_MANIFEST)
 need(H(cb)==CLI_SHA and os.access(cli,os.X_OK),'E_ENGINE','exact existing public V180 external CLI executable required')
 need(type(a.attestation_sha256)is str and SHA.fullmatch(a.attestation_sha256)and H(ab)==a.attestation_sha256 and at.name=='attestation.json','E_PIN','exact reviewed existing local Core attestation')
 t=path(a.text_source);r=path(a.rules_text);tb=capture(t,MAX_TEXT);rb=capture(r,MAX_TEXT)
 need(t!=r,'E_INPUT','distinct text/rules drafts required')
 # Never write inside the checkout, existing tool or learning tree.
 forbidden={repo,cli.parent.parent,at.parent.parent}
 for p in (cli,at):
  for parent in p.parents:
   if (parent/'learning.json').is_file():forbidden.add(parent)
 need(not any(out.is_relative_to(x)for x in forbidden),'E_OUTPUT','choose new output outside repository/learning/core directories')
 need(not os.path.lexists(out)and out.parent.is_dir(),'E_OUTPUT','fresh absent external output directory required')
 need(all(coord(x)for x in a.require_coordinate) and len(set(a.require_coordinate))==len(a.require_coordinate),'E_INPUT','exact unique required coordinates')
 out.mkdir(mode=0o700);cand=out/'candidates';cand.mkdir();put(out/'main.bind',tb);put(out/'rules.bind',rb)
 for k,b in src.items():put(cand/(k+'.json'),b)
 # Only the original actual no-lock plan chooses the semantic dependency
 # closure. Candidate list is availability data, not a second resolver.
 by={r['coordinate']:r for r in d['rows']}
 protected={m:mb,cli:cb,at:ab,t:tb,r:rb,out/'main.bind':tb,out/'rules.bind':rb}
 protected.update({cand/(k+'.json'):v for k,v in src.items()})
 def watch():
  need(all(capture(p,max(len(v),1))==v for p,v in protected.items()),'E_STALE','review input changed')
 def plan(tag,lib,lock=None):
  watch();dest=out/('candidate-not-accepted'if tag=='discovery'else'accepted');review=out/(tag+'-review.json'if lock is None else'review.json')
  argv=[str(cli),'project','source-local','plan','--text-source',str(out/'main.bind'),'--rules-text',str(out/'rules.bind'),'--library-dir',str(lib),'--attestation',str(at),'--attestation-sha256',a.attestation_sha256,'--review',str(review),'--directory',str(dest),'--package',a.package,'--version',a.version,'--entry',a.entry]
  if lock is not None:argv+=['--library-lock',str(lock)]
  put(out/(tag+'.argv.json'),C(argv))
  env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
  z=subprocess.run(argv,cwd=out,env=env,capture_output=True,timeout=240)
  need(len(z.stdout)<=1024*1024 and len(z.stderr)<=65536,'E_RESOURCE','bounded actual planner receipt')
  put(out/(tag+'.stdout'),z.stdout);put(out/(tag+'.stderr'),z.stderr);put(out/(tag+'.rc'),str(z.returncode).encode())
  x=parse(z.stdout)
  if z.returncode!=0 or not x.get('ok'):
   raise Refusal(x.get('code','E_PLAN'),x.get('error','original plan refused'),phase=tag,original_code=x.get('code'),output=str(out),business_accepted=False,workspace_created=False)
  need(x['approval_granted']is x['business_accepted']is x['workspace_created']is x['official_equivalence_claimed']is x['native_admitted']is False and not dest.exists(),'E_PIN','actual plan scope differs')
  need(H(capture(review,1024*1024))==x['review_sha256'],'E_PIN','actual review bytes differ')
  watch();return x,review
 discovery,dr=plan('discovery',cand)
 need(discovery['lock_source']=='generated_from_exact_local_use_closure','E_PIN','actual no-lock semantic discovery required')
 lock=discovery['complete_lock'];need(type(lock)is dict and set(lock)=={'schema','packages'}and lock['schema']=='bind-library-lock-v1'and type(lock['packages'])is list,'E_PIN','actual original complete lock')
 selected=[]
 for z in lock['packages']:
  need(type(z)is dict and set(z)=={'id','version','sha256'},'E_PIN','actual lock row')
  k=z['id']+'@'+z['version'];need(k in by and k not in selected and z['sha256']==by[k]['canonical_sha256'],'E_PIN','original selected dependency differs from public candidate manifest');selected.append(k)
 need(selected==sorted(selected)and all(k in selected for k in a.require_coordinate),'E_INPUT','required coordinate not in actual complete lock')
 lib=out/'libraries';lib.mkdir()
 for k in selected:put(lib/(k+'.json'),src[k]);protected[lib/(k+'.json')]=src[k]
 lp=out/'lock.json';put(lp,C(lock));protected[lp]=C(lock)
 final,review=plan('explicit',lib,lp)
 keys=('source_sha256','policy_sha256','entry','checked','policy','complete_lock','locked_provenance_sha256','engine_pins_sha256','local_core_sha256','attestation_sha256','cli_sha256','independent_rules_readable')
 need(final['lock_source']=='explicit_existing'and all(final[k]==discovery[k]for k in keys),'E_PIN','explicit lock actual original plan differs from discovery')
 result={'ok':True,'schema':'bind-public-source-prepared-project-v1','source_commit':d['commit'],'manifest_sha256':H(mb),'selected_coordinates':selected,'unused_candidates':sorted(set(by)-set(selected)),'complete_lock':lock,'lock_raw_sha256':H(C(lock)),'library_dir':str(lib),'review_file':str(review),'review_sha256':final['review_sha256'],'destination':str(out/'accepted'),'source_sha256':final['source_sha256'],'policy_sha256':final['policy_sha256'],'checked_ir_sha256':final['checked']['checked_ir_sha256'],'exact_plan_comparison_fields':list(keys),'business_accepted':False,'approval_granted':False,'workspace_created':False,'runtime_execution':False,'official_install':False,'note':'Review the final explicit review only. Candidate discovery is not approval. Never auto-execute any returned start command.'}
 put(out/'prepared.json',C(result));return result
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--repo',type=P,required=True);p.add_argument('--manifest',type=P,required=True);p.add_argument('--manifest-sha256',required=True)
 s=p.add_subparsers(dest='action',required=True);f=s.add_parser('find');f.add_argument('query')
 q=s.add_parser('prepare')
 for n in ('bind','attestation','text-source','rules-text','output'):q.add_argument('--'+n,type=P,required=True)
 q.add_argument('--attestation-sha256',required=True);q.add_argument('--package',default='App.Local');q.add_argument('--version',default='1');q.add_argument('--entry',default='main');q.add_argument('--require-coordinate',action='append',default=[])
 a=p.parse_args()
 try:
  repo,m,mb,d,src=catalog(a)
  if a.action=='find':
   query=a.query.casefold();need(0<len(query)<=128,'E_INPUT','bounded query')
   result={'ok':True,'scope':'verified explicit public source metadata only; not installed, dependency/entry admission requires original plan','matches':[r for r in d['rows']if query in ' '.join([r['coordinate'],*r['exports']]).casefold()],'approval_granted':False,'workspace_created':False}
  else:result=prepare(a,repo,m,mb,d,src)
  print(json.dumps(result,sort_keys=True,ensure_ascii=False));return 0
 except Refusal as e:
  print(json.dumps({'ok':False,'code':e.code,'error':str(e),**e.detail},sort_keys=True,ensure_ascii=False));return 2
 except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError,RecursionError)as e:
  print(json.dumps({'ok':False,'code':'E_INPUT','error':str(e)},sort_keys=True,ensure_ascii=False));return 2
if __name__=='__main__':raise SystemExit(main())
