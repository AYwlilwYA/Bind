#!/usr/bin/env python3
"""Bind learning entry: exact public V172 source and genuine local compiler.
No formal install, authority fabrication, host grant, or automatic rule approval.
Run from a complete public clone: python3 -I -S -B learn.py --directory DIR setup
"""
import argparse,copy,hashlib,json,os,pathlib,re,shutil,stat,subprocess,sys,tempfile
P=pathlib.Path
COMMIT='63f65a20fd6628565c36c6f118768e1e6154996b'
TREE='eca49c0a057e84dab2389e8c334ce35a5347e4a5'
BASE_AGG='00b210bbbd6bc635dc8530dad980336bb8c291a7e2575ba44cf027fea992f074'
FINAL_AGG='9631134479bbcff60fe221eb2f54a486226943565fa3f948f9a2141277a3b8ef'
CLI='47d037b909f723308601a63b76ed40348acaa5939cfe8116c6b72f87866be0b2'
INPUTS='374457c92d398ad8accf878bcebd2e0ad9c4c4e7f6ce3e3e36815e2e20f36ef5'
VM='bd41344809ce74628cb87319178e90313224ff88eaf6986d9d8d595d3df6ac99'
ACTIVE='bind-public-cli-release-v169-next'
PROJECTORS={
 'v24/bind-v168-public-source-learning/projector.py':'a29314222e518df36609851f88dd0bf5e9e53b5207b7d4bc28345f29437cbf01',
 'v24/bind-v168-public-source-learning/overlay-chain.json':'a9dcadada9876109624bf40a3caeb81a1fa497be43650ba0090ddbf889135caf',
 'v24/bind-v169-local-signature-recipe/projector.py':'a5960689a39641012b821b76d2142d023f40480e268cdf195c6d61f4800227db',
 'v24/bind-v169-local-signature-recipe/overlay-chain.json':'2d19a167077946eeaf94f8378590492a619ad8ba14ae02cd3d0bd7dbaa818258',
 'v24/bind-v172-multifile-typed-locals/projector.py':'4b7a8af9cc609c69299e59b5393a256cc4d151c9e95c66055801bd1ac48175bb'}
LIBS={'Bind.Data.Index@1.json':'298133fa76d3f65a1f49274ba3070fc72e15643ca2154e68b2708d3625b5a2ab','Bind.Data.MapPatch@1.json':'0b677499f68f45bd5860cacd927eaea0786d23917b674327895db2b337da5ab9'}
LESSONS={
 'hello':('Learn.Hello','def main(message: text) -> text:\n    return message\n','case("greeting", message="Hello, Bind!", expected="Hello, Bind!")\ncase("empty", message="", expected="")\n'),
 'sum':('Learn.Sum','def main(a: i64, b: i64) -> i64:\n    return a + b\n','case("two_plus_three", a=2, b=3, expected=5)\ncase("negative_plus", a=-4, b=7, expected=3)\ncase("zero", a=0, b=0, expected=0)\n'),
 'edit':('Learn.Edit','def main(a: i64, b: i64) -> i64:\n    return a + b + 0 * 17\n','case("two_plus_three", a=2, b=3, expected=5)\ncase("negative_plus", a=-4, b=7, expected=3)\ncase("zero", a=0, b=0, expected=0)\n')}
ENV={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','GIT_NO_LAZY_FETCH':'1','GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0','GIT_CONFIG_NOSYSTEM':'1'}
class Refusal(Exception):
 def __init__(self,code,msg):super().__init__(msg);self.code=code
def need(ok,c,m):
 if not ok:raise Refusal(c,m)
def H(b):return hashlib.sha256(b).hexdigest()
def C(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sh(x):return type(x)is str and re.fullmatch('[0-9a-f]{64}',x)is not None
def identity(z):return(z.st_dev,z.st_ino,z.st_mode,z.st_size,z.st_mtime_ns,z.st_ctime_ns,z.st_nlink)
def cap(p,limit=64*1024*1024):
 p=P(p).absolute();need(p.resolve()==p,'E_INPUT','exact path required: '+str(p))
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and 0<a.st_size<=limit,'E_INPUT','bounded single-link regular file required')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(limit+1)
  need(len(b)==a.st_size and identity(a)==identity(os.fstat(fd))==identity(p.lstat())and p.resolve()==p,'E_STALE','file changed during read')
  return b
 finally:os.close(fd)
def parse(b):
 def pairs(xs):
  d={}
  for k,v in xs:need(k not in d,'E_INPUT','duplicate JSON field');d[k]=v
  return d
 return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda _:need(False,'E_INPUT','nonfinite JSON'))
def obj(p):return parse(cap(p,8*1024*1024))
def write(p,b):
 need(p.parent.resolve()==p.parent and not os.path.lexists(p),'E_OUTPUT','fresh exact output required: '+str(p))
 with p.open('xb')as f:f.write(b);f.flush();os.fsync(f.fileno())
def put(p,x):write(p,C(x)+b'\n')
def aggregate(root,count,size,expected):
 rows={};total=0
 for p in root.rglob('*'):
  need(p.resolve()==p and not p.is_symlink(),'E_INPUT','exact source path')
  if p.is_dir():continue
  b=cap(p);total+=len(b);mode=oct(stat.S_IMODE(p.stat().st_mode));need(mode in ('0o644','0o755'),'E_PIN','source mode')
  rows[p.relative_to(root).as_posix()]=[H(b),mode]
 need(len(rows)==count and total==size and H(C(rows))==expected,'E_PIN','exact projected source inventory differs; do not reuse modified/cached projection')
 return rows
def git(repo,*argv):
 p=subprocess.run(['git','-C',str(repo),*argv],capture_output=True,env=ENV,timeout=60)
 need(p.returncode==0 and len(p.stdout)<=8*1024*1024,'E_GIT','public Git object missing or differs')
 return p.stdout
def verify_projectors(repo):
 need(repo.resolve()==repo and (repo/'.git').is_dir()and (repo/'.git').resolve()==repo/'.git'and not (repo/'.git/shallow').exists(),'E_GIT','complete ordinary Git clone, not ZIP or shallow clone')
 need(git(repo,'rev-parse',COMMIT+'^{commit}').decode().strip()==COMMIT and git(repo,'rev-parse',COMMIT+'^{tree}').decode().strip()==TREE,'E_PIN','exact public source commit/tree absent')
 for name,h in PROJECTORS.items():
  raw=git(repo,'show',COMMIT+':'+name)
  need(H(raw)==h and cap(repo/name,1024*1024)==raw,'E_PIN','exact public projector working bytes: '+name)
def projector(repo,name,args):
 verify_projectors(repo)
 # Only the exact locally verified Git-pinned public code is executed.
 p=subprocess.run([sys.executable,'-I','-S','-B',str(repo/name),*map(str,args)],env=ENV,timeout=1800,capture_output=True)
 need(p.returncode==0,'E_SETUP','public source projector refused: '+p.stderr[-1500:].decode('utf8','replace')+'; retain new directory')
 verify_projectors(repo)
 return p.stdout
def builder_inputs(root,cli):
 dpath=cli.parent/'SOURCE-CORE-INPUTS.json';raw=cap(dpath,128*1024);need(H(raw)==INPUTS,'E_PIN','exact original builder declaration')
 d=parse(raw);rows=d['files'];need(type(rows)is list and len(rows)==97,'E_PIN','97 original reviewed builder inputs')
 actual={};
 for r in rows:
  name=r['path'];need(type(name)is str and P(name).as_posix()==name and not P(name).is_absolute() and all(z not in ('.','..')for z in P(name).parts)and name not in actual,'E_PIN','exact unique builder path')
  p=root/name;b=cap(p);need(len(b)==r['bytes'] and H(b)==r['sha256'],'E_PIN','original builder member differs: '+name);actual[name]=r['sha256']
 physical={p.relative_to(root).as_posix()for p in root.rglob('*')if p.is_file()}
 need(physical==set(actual),'E_PIN','unexpected builder member')
 return actual
def attest(att,expected):
 # Original CLI plan makes the definitive original LocalProfile checks.
 # This preliminary check never executes a caller-provided core.
 need(sh(expected)and att.name=='attestation.json','E_PIN','explicit trusted local attestation digest required')
 b=cap(att,65536);need(H(b)==expected,'E_PIN','local attestation differs')
 d=parse(b);need(d.get('schema')=='bind-local-source-core-attestation-v1' and d.get('language_standard')=='bind-0.1'and d.get('source_inputs_sha256')==INPUTS and all(d.get(k)is False for k in ('official_equivalence_claimed','authority_granted','native_target_admitted')),'E_PIN','exact local source attestation, no official/host/native grant')
 core=cap(att.parent/'bind-core');proof=cap(att.parent/'compatibility.json',65536);vm=cap(att.parent/'vm.cpp')
 need(H(core)==d['core_sha256']and len(core)==d['core_bytes']and H(proof)==d['compatibility_sha256']and H(vm)==d['vm_source_sha256']==VM and os.access(att.parent/'bind-core',os.X_OK)and core[:7]==b'\x7fELF\x02\x01\x01'and int.from_bytes(core[18:20],'little')==62,'E_PIN','actual local core or compatibility proof differs')
 q=parse(proof);need(q.get('missing_target_refused')is True and q.get('not_all_inputs_proved')is True and [(z['input'],z['value'])for z in q['pairs']]==[(-12,-21),(0,3),(17,37)],'E_PIN','original finite compatibility receipt')
 return d
def setup(a,root):
 repo=P(a.checkout).absolute();need(root.parent.resolve()==root.parent and not os.path.lexists(root)and not root.is_relative_to(repo)and not repo.is_relative_to(root),'E_OUTPUT','new exact learning directory outside clone')
 need(sys.platform=='linux'and os.uname().machine=='x86_64','E_PLATFORM','Linux x86-64 or suitable WSL required')
 verify_projectors(repo)
 if a.existing_attestation is None:
  need(a.existing_attestation_sha256 is None and shutil.disk_usage(root.parent).free>=2*1024**3 and sys.stdin.isatty(),'E_RESOURCE','fresh original core build requires an interactive terminal and at least 2 GiB free; or explicit own existing attestation')
 else:
  need(sh(a.existing_attestation_sha256),'E_PIN','explicit trusted own existing attestation SHA from your actual build receipt')
  at=P(a.existing_attestation).absolute();attest(at,a.existing_attestation_sha256)
 root.mkdir(mode=0o700);base=root/'base';final=root/'tool'
 if a.existing_attestation is None:
  # Real original public V168 builder; no new compiler or toolchain claim.
  projector(repo,'v24/bind-v168-public-source-learning/projector.py',['--checkout',repo,'--directory',root/'compiler','--cc',P(a.cc).resolve(strict=True),'--cxx',P(a.cxx).resolve(strict=True)])
  at=root/'compiler/work/local-core/attestation.json';ah=H(cap(at,65536));attest(at,ah)
 else:ah=a.existing_attestation_sha256
 projector(repo,'v24/bind-v169-local-signature-recipe/projector.py',['--checkout',repo,'--directory',base,'--materialize-only'])
 aggregate(base/'source',512,7897119,BASE_AGG)
 projector(repo,'v24/bind-v172-multifile-typed-locals/projector.py',['--checkout',repo,'--base-projection',base,'--overlay-commit',COMMIT,'--directory',final])
 cli=final/'source'/ACTIVE/'bind';aggregate(final/'source',513,7913077,FINAL_AGG)
 need(H(cap(cli))==CLI and os.access(cli,os.X_OK),'E_PIN','exact current CLI')
 builder_inputs(base/'builder',cli)
 if a.existing_attestation is None:builder_inputs(root/'compiler/builder',cli)
 core=attest(at,ah)
 for n,h in LIBS.items():need(H(cap(final/'work/libraries'/n))==h,'E_PIN','exact public library')
 put(root/'learning.json',{'schema':'bind-public-learning-local-v1','attestation':str(at),'attestation_sha256':ah,'source_aggregate':FINAL_AGG,'public_commit':COMMIT,'core_sha256':core['core_sha256'],'fresh_core_built':a.existing_attestation is None,'official_install':False})
 return {'ok':True,'message':'Learning tools ready. No project approved. Next: new hello.','directory':str(root),'fresh_core_built':a.existing_attestation is None,'official_install':False}
def loaded(root):
 r=obj(root/'learning.json');need(r.get('schema')=='bind-public-learning-local-v1'and r.get('public_commit')==COMMIT and r.get('source_aggregate')==FINAL_AGG and r.get('official_install')is False,'E_PIN','exact local learning descriptor')
 final=root/'tool';cli=final/'source'/ACTIVE/'bind';aggregate(final/'source',513,7913077,FINAL_AGG)
 need(H(cap(cli))==CLI and os.access(cli,os.X_OK),'E_PIN','exact current CLI')
 builder_inputs(root/'base/builder',cli);at=P(r['attestation']);ah=r['attestation_sha256'];d=attest(at,ah);need(d['core_sha256']==r['core_sha256'],'E_PIN','original local core differs')
 lib=final/'work/libraries'
 for n,h in LIBS.items():need(H(cap(lib/n))==h,'E_PIN','exact public library')
 return cli,at,ah,lib
def main(a,root):
 if a.action=='setup':return setup(a,root),0
 cli,at,ah,lib=loaded(root)
 package,program,rules=LESSONS[a.lesson];d=root/a.lesson;project=d/'project';review=d/'review.json';loc=project/'locator.json'
 def call(*args):
  z=subprocess.run([str(cli),'project','source-local',*map(str,args)],capture_output=True,timeout=300,env=ENV)
  try:x=parse(z.stdout)
  except ValueError:raise Refusal('E_CLI','actual CLI failed: '+z.stderr[-500:].decode('utf8','replace'))
  need(type(x)is dict and (z.returncode==0)==(x.get('ok')is True),'E_CLI','actual CLI result differs')
  return x,z.returncode
 def done(x,rc,small):return (x if a.raw or rc else small),rc
 if a.action=='new':
  need(not os.path.lexists(d),'E_OUTPUT','exercise already exists; never replace it');d.mkdir(mode=0o700);write(d/'main.bind',program.encode());write(d/'rules.bind',rules.encode())
  return {'ok':True,'source':str(d/'main.bind'),'program':program,'rules':rules,'message':'You may edit the draft before plan. No approval.'},0
 if a.action=='plan':
  x,rc=call('plan','--text-source',d/'main.bind','--rules-text',d/'rules.bind','--library-dir',lib,'--attestation',at,'--attestation-sha256',ah,'--package',package,'--entry','main','--review',review,'--directory',project)
  if rc:return x,rc
  return done(x,rc,{'ok':True,'rules':obj(review)['policy']['cases'],'review':str(review),'message':'Read independent rules. Only then accept explicitly.','approval_granted':False})
 if a.action=='accept':
  need(a.accept_reviewed_rules,'E_INPUT','read the rules; explicit --accept-reviewed-rules required')
  x,rc=call('start','--review',review,'--review-sha256',H(cap(review,8*1024*1024)),'--accept-reviewed-rules','--directory',project)
  return done(x,rc,{'ok':True,'program':x.get('program'),'gate_cases':len(x.get('gate',{}).get('cases',[])),'pin':str(project/'pin.json'),'official_install':False})
 pin=P(a.pin).absolute()if a.pin else project/'pin.json';need(pin.resolve()==pin and pin.is_relative_to(d),'E_PIN','explicit current lesson Pin required')
 def invoke(action,*args):return call(action,'--locator',loc,'--local-pin',pin,*args)
 def query(req,t):
  f=t/('q-'+str(len(list(t.iterdir())))+'.json');put(f,req);x,rc=invoke('query','--request-file',f)
  if rc:raise Refusal(x.get('code','E_QUERY'),x.get('error','query refused'))
  return x
 with tempfile.TemporaryDirectory(prefix='.learn-request-',dir=d)as td:
  t=P(td)
  if a.action=='run':
   if a.lesson=='hello':
    need(a.a is None and a.b is None,'E_INPUT','hello takes one message');args={'message':a.message if a.message is not None else 'Hello, Bind!'}
   else:
    need(a.message is None and a.a is not None and a.b is not None and all(-2**63<=z<2**63 for z in (a.a,a.b)),'E_INPUT','sum requires two i64 inputs --a and --b');args={'a':a.a,'b':a.b}
   f=t/'args.json';put(f,args);x,rc=invoke('run','--args-file',f);return done(x,rc,{'ok':True,'value':x.get('core',{}).get('value'),'program':x.get('program')})
  rootid=package+'@1::main'
  if a.action=='graph':
   f=query({'relation':'standard-definition','definition_id':rootid},t);n=query({'relation':'node-list','definition_id':rootid},t)
   return {'ok':True,'definition_id':rootid,'ports':f['source_object']['ports'],'nodes':[{'id':z['node_id'],'kind':z['kind']}for z in n['nodes']],'next_cursor':n['next_cursor'],'program':f['program']},0
  need(a.lesson=='edit','E_SCOPE','small example edit available for the separate edit lesson only')
  req=d/(a.kind+'-request.json');pre=d/(a.kind+'-preview.json');nextpin=d/(a.kind+'-next-pin.json')
  if a.action=='edit-preview':
   n=query({'relation':'node-list','definition_id':rootid},t);need(n['next_cursor']is None,'E_SCOPE','bounded simple exercise only')
   matches=[];old_value=0 if a.kind=='wrong' else 17
   for z in n['nodes']:
    if z['kind']!='expr':continue
    q=query({'relation':'node','node_id':z['node_id']},t)['node']
    if q['value']=={'op':'const','value':old_value}:matches.append(q)
   need(len(matches)==1,'E_SCOPE','one actual expected scalar constant required')
   q=matches[0];r={'op':'standard_replace_leaf_v1','node_id':q['node_id'],'old_node_sha':q['node_sha']}
   v={'op':'const','value':1 if a.kind=='wrong' else 18}
   r['value']=v;put(req,r);x,rc=invoke('preview','--request-file',req)
   if rc:return x,rc
   put(pre,x)
   return done(x,rc,{'ok':True,'node_id':q['node_id'],'preview_status':x['preview']['status'],'message':'Preview checks type; only original Gate decides commit.'})
  need(a.accept_example_edit,'E_INPUT','explicit --accept-example-edit required')
  p=obj(pre);x,rc=invoke('commit','--request-file',req,'--preview-token',p['preview']['preview_token'],'--next-pin',nextpin)
  return done(x,rc,{'ok':True,'program':x.get('program'),'gate_cases':len(x.get('gate',{}).get('cases',[])),'pin':str(nextpin)})
def entry():
 p=argparse.ArgumentParser();p.add_argument('--directory',required=True,type=P);p.add_argument('--raw',action='store_true');s=p.add_subparsers(dest='action',required=True)
 a=s.add_parser('setup');a.add_argument('--checkout',type=P,default=P(__file__).resolve().parent);a.add_argument('--cc',default='/usr/bin/gcc');a.add_argument('--cxx',default='/usr/bin/g++');a.add_argument('--existing-attestation',type=P);a.add_argument('--existing-attestation-sha256')
 for name in ('new','plan','accept','run','graph','edit-preview','edit-commit'):
  a=s.add_parser(name);a.add_argument('lesson',choices=LESSONS)
  if name=='accept':a.add_argument('--accept-reviewed-rules',action='store_true')
  if name in ('run','graph','edit-preview','edit-commit'):a.add_argument('--pin',type=P)
  if name=='run':a.add_argument('--a',type=int);a.add_argument('--b',type=int);a.add_argument('--message')
  if name.startswith('edit-'):a.add_argument('--kind',choices=('wrong','neutral'),required=True)
  if name=='edit-commit':a.add_argument('--accept-example-edit',action='store_true')
 a=p.parse_args()
 try:
  need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and not sys.flags.optimize,'E_INPUT','run python3 -I -S -B');root=a.directory.absolute();need(root.parent.resolve()==root.parent,'E_OUTPUT','exact learning parent')
  x,rc=main(a,root)
 except (Refusal,ValueError,OSError,KeyError,TypeError,subprocess.TimeoutExpired)as e:x,rc={'ok':False,'code':getattr(e,'code','E_LEARN'),'error':str(e)},2
 print(json.dumps(x,ensure_ascii=False,indent=2));return rc
if __name__=='__main__':raise SystemExit(entry())
