#!/usr/bin/env python3
"""Bind learning entry: exact public V180 cumulative unified source and genuine local compiler.
No formal install, authority fabrication, host grant, or automatic rule approval.
Run from a complete public clone: python3 -I -S -B learn.py --directory DIR setup
"""
import argparse,copy,hashlib,json,os,pathlib,re,shutil,stat,subprocess,sys,tempfile
P=pathlib.Path
COMMIT='61bbfedbc34303156fb592cf34b28336afa37c0c'
TREE='285425104f93f55761a5f6ac6aa5f485bf05a637'
FINAL_AGG='470d487cec811f3ec7ad3a4343a77985c0f94d730f62543bc2dc4e29ab3ec2e7'
CLI='cdc317f9364e17fe116a9aa1e29c08a57143822f360d78b4129f1cfe2d621574'
INPUTS='374457c92d398ad8accf878bcebd2e0ad9c4c4e7f6ce3e3e36815e2e20f36ef5'
VM='bd41344809ce74628cb87319178e90313224ff88eaf6986d9d8d595d3df6ac99'
ACTIVE='bind-public-cli-release-v169-next'
PROJECTORS={
 'v24/bind-v168-public-source-learning/projector.py':'a29314222e518df36609851f88dd0bf5e9e53b5207b7d4bc28345f29437cbf01',
 'v24/bind-v168-public-source-learning/overlay-chain.json':'a9dcadada9876109624bf40a3caeb81a1fa497be43650ba0090ddbf889135caf',
 'v24/bind-v169-local-signature-recipe/projector.py':'a5960689a39641012b821b76d2142d023f40480e268cdf195c6d61f4800227db',
 'v24/bind-v169-local-signature-recipe/overlay-chain.json':'2d19a167077946eeaf94f8378590492a619ad8ba14ae02cd3d0bd7dbaa818258',
 'v24/bind-v172-multifile-typed-locals/projector.py':'4b7a8af9cc609c69299e59b5393a256cc4d151c9e95c66055801bd1ac48175bb',
 'v24/bind-v173-unused-formal-retirement/projector.py':'d9774e758c67ea13d3a577510f7cc1ba2aea0830f86e4ecab00f3d80314e40fc',
 'v24/bind-v174-explicit-site-signature/projector.py':'6b58c085c7fcd0d4a1369cee0a1c233db86c6287d7a4459b96aca64fc32d81e8',
 'v24/bind-v176-source-local-branch/projector.py':'bd4758498cc2c039e78249e8fa6171e4d683be745e586fd1568ecff62d6a1d2a',
 'v24/bind-v177-package-source-receive/project-current-source.py':'7de9a7f942f1440a6e234029ae0edfdde1b7fb127349419760374757bb07ca10',
 'v24/bind-v178-unified-source-local/projector.py':'e802c99cf81fa70ca8294ec20d89e3068ee54bee7bf3229c03bd3465d9fa18be',
 'v24/bind-v179-source-local-finite-relation/project-current-source.py':'9bfc2924234762f0bb5337bfbba262d4cdc6fc6be50045e603aff787e2f658aa',
 'v24/bind-v180-source-local-flow-reference/project-current-source.py':'ff3d0985fab9d403a3fdafd25070db94be24a2d8b0cf0181fda4d20f1f9ed3b5'}
# V175 is a side branch; V178 includes its verified exact semantic overlay.
COMPILER={'v': 168, 'projector': 'v24/bind-v168-public-source-learning/projector.py', 'commit': '0bc9ecde8f9fa150777bafb88f74cb9d36c9885e', 'tree': '08270b58b76cc99df4cccab329fb2489840b4bf4', 'count': 512, 'bytes': 7891136, 'aggregate': '32d28b91310bf7a6f4b48db765baa48574f9c672f9447bd31d35450a354d984c', 'cli': '4eb89b10fa0d2d2e3c816e5c6ff9c4491e09a88470b935d19b61ffd252251f18', 'receipt': 'source-learning-projection.json', 'receipt_sha': 'f769212139653d044ac2fc2a277a71eeb99b1d4d5c0f6eafcc14d17d462fc8f2', 'schema': 'bind-public-current-source-local-projection-v168-v1'}
STAGES=[
 {'v': 169, 'projector': 'v24/bind-v169-local-signature-recipe/projector.py', 'commit': 'a7e65d4df0a6d734ffd6e89b112a8c5c44445412', 'tree': '9f64a221e0efade29846ebfe5a5764e000a942d1', 'count': 512, 'bytes': 7897119, 'aggregate': '00b210bbbd6bc635dc8530dad980336bb8c291a7e2575ba44cf027fea992f074', 'cli': '80e5fa65da6fe61e603565fc215d360b43af7ddd821caf0f918f7bf33fc58f88', 'receipt': 'source-learning-projection.json', 'receipt_sha': '6c4b8ffaa4b0b3a87f4680d172d4ba34be2c2b1589697be5ee9d71b048f88d9e', 'schema': 'bind-public-current-source-local-projection-v169-v1'},
 {'v': 172, 'projector': 'v24/bind-v172-multifile-typed-locals/projector.py', 'commit': '63f65a20fd6628565c36c6f118768e1e6154996b', 'tree': 'eca49c0a057e84dab2389e8c334ce35a5347e4a5', 'count': 513, 'bytes': 7913077, 'aggregate': '9631134479bbcff60fe221eb2f54a486226943565fa3f948f9a2141277a3b8ef', 'cli': '47d037b909f723308601a63b76ed40348acaa5939cfe8116c6b72f87866be0b2', 'receipt': 'source-learning-v172.json', 'receipt_sha': '9b823ba21b25eedd9391e656c1046adbab4b75d13533afcba471d0df940a028f', 'schema': 'bind-public-v172-typed-local-overlay-v1'},
 {'v': 173, 'projector': 'v24/bind-v173-unused-formal-retirement/projector.py', 'commit': '4d67759e22c24405c7f4b86de4848ae1c203f72e', 'tree': '0f22356e416495850da65cc01fffb3534468863c', 'count': 513, 'bytes': 7923163, 'aggregate': 'e80f4096602f5a5f418ebc6d38ef0502e6e56e1a9be80b85c9bfc34c12f08981', 'cli': 'db810f1837687b72ce8f25418807be215f1e00cac22950abc0e39a77851602a6', 'receipt': 'source-learning-v173.json', 'receipt_sha': '6e45b5ec41f05bae0397c82938a994262f3ab0e8cda008d1c6e2c129541de630', 'schema': 'bind-public-v173-private-unused-formal-overlay-v1'},
 {'v': 174, 'projector': 'v24/bind-v174-explicit-site-signature/projector.py', 'commit': '45e5c869934c1ebff923bf63c5974f76ccad6be9', 'tree': '7afcb4bebf60c26da625409160833bf088572e06', 'count': 513, 'bytes': 7934150, 'aggregate': '1ec5c7055e13fbce47bce872bb773e83c4f407ba704f6490856753c8e82b559d', 'cli': '60a771008909faf62e84a1ac2a72af83cc5f06b249a53e9308acf683a69b1419', 'receipt': 'source-learning-v174.json', 'receipt_sha': 'de5c73e804b99a93f505d9d63a8758cb6e8ce2a34c84e4aa784d6a8e85e5aedb', 'schema': 'bind-public-v174-explicit-site-signature-overlay-v1'},
 {'v': 176, 'projector': 'v24/bind-v176-source-local-branch/projector.py', 'commit': 'eaa3010c5a048e99808cc727da87e0105c509f4e', 'tree': '1a376be9f978157ea4851f3d0a10f16075fe5821', 'count': 514, 'bytes': 7947862, 'aggregate': 'b96781ee79d7ab78df58664c0108af548612990863a5c4c82e80608d25d47185', 'cli': 'e7487f5febce35afe003205714b0335e43dfc1a3c0f507a42797cd4909703684', 'receipt': 'source-learning-v176.json', 'receipt_sha': 'e5fbb241e58f8da4a2b63a7a4e519fbbcec986b881fe9d70af6ae13996e8fc2a', 'schema': 'bind-public-v176-source-local-branch-overlay-v1'},
 {'v': 177, 'projector': 'v24/bind-v177-package-source-receive/project-current-source.py', 'commit': '975dd98230c815c4807e2910b07dd006ed7e8751', 'tree': 'fd55e955f3ac30aebaa4bf75548cdeb363f984b4', 'count': 515, 'bytes': 7954264, 'aggregate': 'bf4f73c5df0397d938180af477537971e3424504ab69968a0456c7a39bc12ce2', 'cli': 'b3266dc83a189c4cf4ff35f133acc5d2beccf38e08040e4c8d2a5cbb7431c760', 'receipt': 'source-learning-v177.json', 'receipt_sha': '090e59fa0d15bc41fcb3c208173b0f46cba4556757ef71c55a38a6d3839de224', 'schema': 'bind-public-v177-package-source-receive-overlay-v1'},
 {'v': 178, 'projector': 'v24/bind-v178-unified-source-local/projector.py', 'commit': 'cd41da9816d1105ad9183d88aa2b7d6a711685a1', 'tree': 'ba53435771cbea2c1f527ecc636f71f5adbd32b7', 'count': 515, 'bytes': 7962210, 'aggregate': '549c512ce6fbbdb607fdf88f4c3abc4f5ad4a91ec766d6b11e8a892fa0652063', 'cli': '4f7f12c4df0555d16e104d60d124f7a9041517ffa72f08a47bd54f1dfc64d7d8', 'receipt': 'source-learning-v178.json', 'receipt_sha': '380f5689b9c213fb8ca6948d2340f0f6aa5ce43a6809991c1e1cfac269572c9b', 'schema': 'bind-public-v178-unified-source-local-overlay-v1'},
 {'v': 179, 'projector': 'v24/bind-v179-source-local-finite-relation/project-current-source.py', 'commit': '7974aa942373e3f7d02bccff80080fc026f23675', 'tree': '902362b188515f08e4bce530ebfc0f66b643ce17', 'count': 516, 'bytes': 7973681, 'aggregate': '708fb9deb0a5986edf23bc4c6cd36e8c27cb30c6a9d6fca5276bb938a1f73959', 'cli': '38edc241cc108ad4bb3069bb00c26f2b636ddd9b3c7f8ca31340f6fe477248fe', 'receipt': 'source-learning-v179.json', 'receipt_sha': '12b735ad88c8373687ef14ffa127911c3cf5443559c78df767c19c5633d88acb', 'schema': 'bind-public-v179-source-local-finite-relation-overlay-v1'},
 {'v': 180, 'projector': 'v24/bind-v180-source-local-flow-reference/project-current-source.py', 'commit': '61bbfedbc34303156fb592cf34b28336afa37c0c', 'tree': '285425104f93f55761a5f6ac6aa5f485bf05a637', 'count': 517, 'bytes': 7989002, 'aggregate': '470d487cec811f3ec7ad3a4343a77985c0f94d730f62543bc2dc4e29ab3ec2e7', 'cli': 'cdc317f9364e17fe116a9aa1e29c08a57143822f360d78b4129f1cfe2d621574', 'receipt': 'source-learning-v180.json', 'receipt_sha': '9f5bf56b2427a9260bfe0745c7c4e4104b8dc7f8ac08d019a288af901b43107f', 'schema': 'bind-public-v180-source-local-flow-reference-overlay-v1'}
]
RENAME_ANCESTOR=('a1284d90dc2ce4c8b31ab65446d4b445e23376ea','f1c4fbabd886a2993836bd71aa28f4938b220044')
LIBS={'Bind.Data.Index@1.json':'298133fa76d3f65a1f49274ba3070fc72e15643ca2154e68b2708d3625b5a2ab','Bind.Data.MapPatch@1.json':'0b677499f68f45bd5860cacd927eaea0786d23917b674327895db2b337da5ab9'}
LESSONS={
 'hello':('Learn.Hello','def main(message: text) -> text:\n    return message\n','case("greeting", message="Hello, Bind!", expected="Hello, Bind!")\ncase("empty", message="", expected="")\n'),
 'sum':('Learn.Sum','def main(a: i64, b: i64) -> i64:\n    return a + b\n','case("two_plus_three", a=2, b=3, expected=5)\ncase("negative_plus", a=-4, b=7, expected=3)\ncase("zero", a=0, b=0, expected=0)\n'),
 'edit':('Learn.Edit','def main(a: i64, b: i64) -> i64:\n    return a + b + 0 * 17\n','case("two_plus_three", a=2, b=3, expected=5)\ncase("negative_plus", a=-4, b=7, expected=3)\ncase("zero", a=0, b=0, expected=0)\n')}
ENV={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','GIT_NO_LAZY_FETCH':'1','GIT_NO_REPLACE_OBJECTS':'1','GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0','GIT_CONFIG_NOSYSTEM':'1'}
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
 need(root.is_dir()and root.resolve()==root,'E_INPUT','exact source directory')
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
def chain_digest():return H(C({'compiler':COMPILER,'stages':STAGES,'rename_ancestor':RENAME_ANCESTOR,'projectors':PROJECTORS}))
def verify_projectors(repo):
 g=repo/'.git'
 need(repo.resolve()==repo and g.is_dir()and g.resolve()==g and (g/'objects').is_dir()and (g/'objects').resolve()==g/'objects'and not(g/'shallow').exists()and not list((g/'objects/pack').glob('*.promisor')),'E_GIT','complete ordinary Git clone, not ZIP, shallow, partial or symbolic object tree')
 q=subprocess.run(['git','-C',str(repo),'config','--local','--get-regexp','^(extensions[.]partialclone|remote[.].*[.]promisor)$'],env=ENV,capture_output=True,timeout=30)
 need(q.returncode==1 and not q.stdout,'E_GIT','partial clone not admitted')
 need(STAGES[-1]['commit']==COMMIT and STAGES[-1]['tree']==TREE and STAGES[-1]['aggregate']==FINAL_AGG and STAGES[-1]['cli']==CLI,'E_PIN','exact final published source stage')
 for commit,tree in [(z['commit'],z['tree'])for z in [COMPILER,*STAGES]]+[RENAME_ANCESTOR]:
  need(git(repo,'rev-parse',commit+'^{commit}').decode().strip()==commit and git(repo,'rev-parse',commit+'^{tree}').decode().strip()==tree,'E_PIN','exact public source commit/tree absent')
  git(repo,'merge-base','--is-ancestor',commit,COMMIT)
 for name,h in PROJECTORS.items():
  raw=git(repo,'show',COMMIT+':'+name)
  need(H(raw)==h and cap(repo/name,1024*1024)==raw,'E_PIN','exact public projector working bytes: '+name)
def projector(repo,name,args):
 verify_projectors(repo)
 raw=git(repo,'show',COMMIT+':'+name)
 need(H(raw)==PROJECTORS[name] and cap(repo/name,1024*1024)==raw,'E_PIN','exact Git-pinned projector bytes')
 # Execute the captured immutable Git payload. Preserve __file__, argv
 # and the user's terminal for the original chain/compiler checks.
 runner="import sys;raw=sys.argv[1];sys.argv=sys.argv[2:];f=sys.argv[0];exec(compile(raw,f,'exec'),{'__name__':'__main__','__file__':f,'__package__':None})"
 p=subprocess.run([sys.executable,'-I','-S','-B','-c',runner,raw.decode('utf8'),str(repo/name),*map(str,args)],env=ENV,timeout=1800,capture_output=True)
 need(p.returncode==0,'E_SETUP','public source projector refused: '+p.stderr[-1500:].decode('utf8','replace')+'; retain new directory')
 verify_projectors(repo)
 return p.stdout
def stage_dir(root,s):
 return root/('base'if s['v']==169 else 'tool'if s['v']==180 else '.projections/v'+str(s['v']))
def stage_receipt(d,s,prior=None):
 raw=cap(d/s['receipt'],65536)
 need(H(raw)==s['receipt_sha'],'E_PIN','exact published projection receipt V'+str(s['v']))
 z=parse(raw);base=s['v'] in (168,169)
 need(z.get('schema')==s['schema'] and z.get('source_files')==s['count'] and z.get('source_aggregate_sha256')==s['aggregate'] and z.get('cli_sha256')==s['cli'] and z.get('public_libraries')==LIBS,'E_PIN','exact review source identity V'+str(s['v']))
 need(z.get('current_public_commit'if base else'overlay_public_commit')==s['commit'] and z.get('current_public_tree'if base else'overlay_public_tree')==s['tree'] and z.get('builder_inputs'if base else'core_builder_inputs_unchanged')==97,'E_PIN','exact public projection anchor and 97 builder inputs')
 need(all(z.get(k)is False for k in ('authority_granted','host_granted','installation_verified','official_equivalence_claimed','native_target_admitted'if base else'native_admitted')),'E_PIN','source projection is not formal install or authority')
 if not base:need(prior is not None and z.get('source_local_only')is True and z.get('base_public_commit')==prior['commit'],'E_PIN','exact published predecessor')
 return z
def verify_stage(d,s,prior=None,active=ACTIVE):
 stage_receipt(d,s,prior)
 aggregate(d/'source',s['count'],s['bytes'],s['aggregate'])
 cli=d/'source'/active/'bind'
 need(H(cap(cli))==s['cli'] and os.access(cli,os.X_OK),'E_PIN','exact projected CLI V'+str(s['v']))
 for n,h in LIBS.items():need(H(cap(d/'work/libraries'/n))==h,'E_PIN','exact public library V'+str(s['v']))
 return cli
def builder_inputs(root,cli):
 need(root.is_dir()and root.resolve()==root,'E_PIN','exact original compiler builder directory')
 dpath=cli.parent/'SOURCE-CORE-INPUTS.json';raw=cap(dpath,128*1024);need(H(raw)==INPUTS,'E_PIN','exact original builder declaration')
 d=parse(raw);rows=d['files'];need(type(rows)is list and len(rows)==97,'E_PIN','97 original reviewed builder inputs')
 actual={};
 for r in rows:
  name=r['path'];need(type(name)is str and P(name).as_posix()==name and not P(name).is_absolute() and all(z not in ('.','..')for z in P(name).parts)and name not in actual,'E_PIN','exact unique builder path')
  p=root/name;b=cap(p);need(len(b)==r['bytes'] and H(b)==r['sha256'],'E_PIN','original builder member differs: '+name);actual[name]=r['sha256']
 physical=set()
 for p in root.rglob('*'):
  need(not p.is_symlink()and p.resolve()==p,'E_PIN','exact original builder path')
  if p.is_file():physical.add(p.relative_to(root).as_posix())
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
def tool_paths(cli,at,ah,lib):
 # Read-only export of paths from the already verified actual local tool.
 return {'bind_executable':str(cli),'attestation':str(at),'attestation_sha256':ah,'library_dir':str(lib),'public_commit':COMMIT,'source_aggregate':FINAL_AGG,'official_install':False,'authority_granted':False}
def setup(a,root):
 repo=P(a.checkout).absolute();need(root.parent.resolve()==root.parent and not os.path.lexists(root)and not root.is_relative_to(repo)and not repo.is_relative_to(root),'E_OUTPUT','new exact learning directory outside clone; keep old learning projects, do not migrate')
 need(sys.platform=='linux'and os.uname().machine=='x86_64','E_PLATFORM','Linux x86-64 or suitable WSL required')
 verify_projectors(repo)
 if a.existing_attestation is None:
  need(a.existing_attestation_sha256 is None and shutil.disk_usage(root.parent).free>=2*1024**3 and sys.stdin.isatty(),'E_RESOURCE','fresh original core build requires an interactive terminal and at least 2 GiB free; or explicit own existing attestation')
 else:
  need(sh(a.existing_attestation_sha256),'E_PIN','explicit trusted own existing attestation SHA from your actual build receipt')
  at=P(a.existing_attestation).absolute();attest(at,a.existing_attestation_sha256)
  need(shutil.disk_usage(root.parent).free>=256*1024**2,'E_RESOURCE','source-only projection requires at least 256 MiB free; no new build')
 root.mkdir(mode=0o700);(root/'.projections').mkdir(mode=0o700);base=root/'base';final=root/'tool'
 if a.existing_attestation is None:
  # Real original public V168 builder; retain original 2 GiB and TTY checks.
  projector(repo,COMPILER['projector'],['--checkout',repo,'--directory',root/'compiler','--cc',P(a.cc).resolve(strict=True),'--cxx',P(a.cxx).resolve(strict=True)])
  ccli=verify_stage(root/'compiler',COMPILER,active='bind-public-cli-release-v168-next');builder_inputs(root/'compiler/builder',ccli)
  at=root/'compiler/work/local-core/attestation.json';ah=H(cap(at,65536));attest(at,ah)
 else:ah=a.existing_attestation_sha256
 previous=None
 for s in STAGES:
  d=stage_dir(root,s);need(shutil.disk_usage(root.parent).free>=256*1024**2,'E_RESOURCE','source-only projection requires 256 MiB remaining; retain independent output')
  args=['--checkout',repo,'--directory',d]
  if previous is None:args+=['--materialize-only']
  else:args+=['--base-projection',stage_dir(root,previous),'--overlay-commit',s['commit']]
  projector(repo,s['projector'],args)
  cli=verify_stage(d,s,previous);previous=s
 need(previous==STAGES[-1]and cli==final/'source'/ACTIVE/'bind','E_PIN','exact final unified learning source')
 builder_inputs(base/'builder',cli)
 if a.existing_attestation is None:builder_inputs(root/'compiler/builder',cli)
 core=attest(at,ah)
 put(root/'learning.json',{'schema':'bind-public-learning-local-v2','attestation':str(at),'attestation_sha256':ah,'source_aggregate':FINAL_AGG,'public_commit':COMMIT,'public_tree':TREE,'chain_sha256':chain_digest(),'final_source_receipt_sha256':STAGES[-1]['receipt_sha'],'core_sha256':core['core_sha256'],'fresh_core_built':a.existing_attestation is None,'official_install':False})
 return {'ok':True,'message':'Learning tools ready. No project approved. Next: new hello.','directory':str(root),'fresh_core_built':a.existing_attestation is None,**tool_paths(cli,at,ah,final/'work/libraries')}
def loaded(root):
 r=obj(root/'learning.json')
 fields={'schema','attestation','attestation_sha256','source_aggregate','public_commit','public_tree','chain_sha256','final_source_receipt_sha256','core_sha256','fresh_core_built','official_install'}
 need(set(r)==fields and r.get('schema')=='bind-public-learning-local-v2' and r.get('public_commit')==COMMIT and r.get('public_tree')==TREE and r.get('source_aggregate')==FINAL_AGG and r.get('chain_sha256')==chain_digest() and r.get('final_source_receipt_sha256')==STAGES[-1]['receipt_sha'] and r.get('official_install')is False and type(r.get('fresh_core_built'))is bool,'E_PIN','exact local learning descriptor for this public source; keep old installations and use their pinned learning entry')
 # Every stage source was fully verified at setup. Runtime reads only
 # the final fully checked source, exact prior receipts and original builder.
 previous=None
 for s in STAGES:
  stage_receipt(stage_dir(root,s),s,previous);previous=s
 final=root/'tool';cli=verify_stage(final,STAGES[-1],STAGES[-2])
 builder_inputs(root/'base/builder',cli);at=P(r['attestation']);ah=r['attestation_sha256'];d=attest(at,ah);need(d['core_sha256']==r['core_sha256'],'E_PIN','original local core differs')
 if r['fresh_core_built']:
  need(at==root/'compiler/work/local-core/attestation.json','E_PIN','exact own fresh compiler path')
  ccli=verify_stage(root/'compiler',COMPILER,active='bind-public-cli-release-v168-next');builder_inputs(root/'compiler/builder',ccli)
 return cli,at,ah,final/'work/libraries'
def main(a,root):
 if a.action=='setup':return setup(a,root),0
 cli,at,ah,lib=loaded(root)
 if a.action=='tool-info':return {'ok':True,**tool_paths(cli,at,ah,lib)},0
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
  if rc:return x,rc
  need(x.get('locator')==str(loc) and x.get('pin')==str(project/'pin.json'),'E_PIN','actual accepted local locator and Pin paths differ')
  return done(x,rc,{'ok':True,'program':x.get('program'),'gate_cases':len(x.get('gate',{}).get('cases',[])),'locator':x['locator'],'pin':x['pin'],'official_install':False})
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
 s.add_parser('tool-info',help='Verified read-only local tool and original attestation paths; no workspace or approval')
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
