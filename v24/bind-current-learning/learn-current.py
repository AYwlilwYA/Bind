#!/usr/bin/env python3
"""Opt-in learning tool resolver for exact public combined source. No migration or approval."""
import argparse,ast,os,pathlib,shutil,subprocess,sys,types,json,hashlib
P=pathlib.Path
ANCHOR='e74da824a14642047a4e4a0b4311345570f8056b'
TREE='129184f542cb3f54d30e6f196733787a2ab63b64'
OLD='61bbfedbc34303156fb592cf34b28336afa37c0c'
ADDON='v24/bind-affected-v183-integration/'
STUDIO='v24/bind-v181-source-local-flow-studio/'
GUIDE='v24/bind-graph-guide/graph-guide.py'
SCHEMA='bind-public-combined-learning-local-v1'
STAGES=(
 ('v181','v24/bind-v181-source-local-order-repair/project-current-source.py','493b6d21dfe06e77cfe68ab4c36b7d9b9e210d0d','14488110c09dee59c585e22715189be64410f130',518,8000427,'dc275a456fabff327bbc02961da7ba7eba7e1e6e0d54d19b08c18e9610957dde','a4595a6b74f96d6fa5af6a3f300d24106aae69841f7536b4c00a06a4ac391091','bind-public-v181-source-local-order-repair-overlay-v1'),
 ('v183','v24/bind-v183-source-local-reviewed-order-commit/project-current-source.py','0474351532c8eed6c60bd91d4168f18a005533cc','7b48234a9202e8743a26a18b1bec4725cde59111',520,8019895,'8b6c9105854b21498f94b0a8047b39b6aaba1aa8d0f825613d4cfa003b99566c','92ce8fea2ee766b4704de884f411bcef20690e5d35a48d7e89295507f5e8af68','bind-public-v183-source-local-reviewed-order-commit-overlay-v1'),
 ('v183-combined',ADDON+'project-combined-source.py',None,None,521,8026913,'09323715f697dce7248789717c8419b815e7865ce937f5d059abb259f8370345','0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd','bind-v183-combined-affected-source-projection-v1'))
LOCKS={
 'learn.py':'5a8a2d984046ffc46f9b521d8a77388243e5da8a92419c981045edeb27df8c7b',
 STAGES[0][1]:'6e4d9f44d78294fc4ce924817b6ef08a364e101d1bf24d8520b2005893dcd5a4',
 STAGES[1][1]:'2930d5d2e6315939f6a7432ffdbccd983cc3b54d7b7408a60209b98bb659e7ac',
 STAGES[2][1]:'3f1a9896e651c123b450d4efb05f922a7c4909070958f64b9f556144d312f4e7',
 ADDON+'source-overlay-manifest.json':'706d038a28979e8007024df201ffd3924222e02ea23c8426951f5599c73f20d7',
 GUIDE:'6b55070229a35de1a17edf98d006f1ef4b4f03ce6e90e4f9bdd15ce9efb9e87b',
 STUDIO+'source_local_studio.py':'1453ecb1b916d3cc7c60d5181d50dc138e16eb583f75b14b3ef33129108d828b',
 STUDIO+'source_local_flow_panel.py':'f0e6d4647bb9294d66ed96222e83ec30ae675a7ebb58222561b6a92901a8e524',
 STUDIO+'source_local_graph_clipboard.py':'700b44b4a1fedb38da127f43e6f3754b4ace469e9efd624617109428bc4c0b32',
 STUDIO+'source_local_sticky_notes.py':'37f1acd2eb735ed83049a38566ac4ac3457a1ddc9ac7f541d41d731e12618ed0',
 STUDIO+'studio.css':'d7fd696dd712fd1001d447aa038b80255a536f3a631c7a74708ef48ab5849746',
 STUDIO+'studio.html':'c61efdcc403e467038313406bdf13cbf65487495681921fc627a284f6f9ab8ee',
 STUDIO+'studio.js':'e25967cdb26f8b960683047ae3ff0aca3f3b9374ae84bb7588b98a7951db76fe'}
FLAGS={'source_local_only':True,'official_equivalence_claimed':False,'installation_verified':False,'authority_granted':False,'host_granted':False,'native_admitted':False}
RUNNER="import sys;raw=sys.argv[1];sys.argv=sys.argv[2:];exec(compile(raw,sys.argv[0],'exec'),{'__name__':'__main__','__file__':sys.argv[0],'__package__':None})"
# Bootstrap only the exact public legacy verifier bytes, then use its strict
# capture, Git and original source/core verification routines.
ENV={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','GIT_NO_LAZY_FETCH':'1','GIT_NO_REPLACE_OBJECTS':'1','GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0','GIT_CONFIG_NOSYSTEM':'1'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def exact_path(s):
 need(type(s)is str and P(s).is_absolute() and P(s).resolve()==P(s),'absolute exact path required')
 return P(s)
def separate(a,b):need(not a.is_relative_to(b) and not b.is_relative_to(a),'separate independent directories required')
def public(repo):
 p=repo/'learn.py';need(p.resolve()==p and p.is_file() and p.stat().st_size<1024*1024,'exact public learn.py')
 raw=p.read_bytes();need(sha(raw)==LOCKS['learn.py'],'original V180 learn.py bytes differ')
 m=types.ModuleType('legacy');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__)
 m.verify_projectors(repo)
 for c,t in [(s[2],s[3]) for s in STAGES[:2]]+[(ANCHOR,TREE)]:
  need(m.git(repo,'rev-parse',c+'^{commit}').decode().strip()==c and m.git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact published Git anchor')
 prior=OLD
 for c in (STAGES[0][2],STAGES[1][2],ANCHOR):m.git(repo,'merge-base','--is-ancestor',prior,c);prior=c
 data={}
 def member(n,h):
  raw=m.git(repo,'show',ANCHOR+':'+n)
  need(sha(raw)==h and m.cap(repo/n,1024*1024)==raw,'exact public member '+n)
  data[n]=raw
 for n,h in LOCKS.items():member(n,h)
 rows=m.parse(data[ADDON+'source-overlay-manifest.json'])
 need(type(rows)is list and len(rows)==6,'exact published combined manifest')
 for r in rows:
  name=r['relative_path'].removeprefix(m.ACTIVE+'/');key=ADDON+'source-overlay/'+name
  member(key,r['new_sha256']);raw=data[key]
  need(len(raw)==r['bytes'] and hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==r['git_blob'],'exact overlay Git blob')
 return m,data
def literals(raw):
 return {n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(raw).body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('ROWS','OVERLAY')}
def receipt_identity(m,data,s):
 # Expected metadata, never written as evidence. Actual original projector
 # must run and create its own receipt; then verify all fields independently.
 tag,script,commit,tree,count,size,agg,cli,schema=s
 z={'schema':schema,'source_files':count,'source_aggregate_sha256':agg,'cli_sha256':cli,'core_builder_inputs_unchanged':97,'public_libraries':m.LIBS,**FLAGS}
 if commit:
  q=literals(data[script]);prior=OLD if tag=='v181' else STAGES[0][2]
  rows=[{'source':n,'public_path':q['OVERLAY']+n,'blob':oid,'old_sha256':old,'sha256':h,'bytes':size,'mode':mode} for n,(old,h,size,mode,oid) in q['ROWS'].items()]
  z.update(base_public_commit=prior,overlay_public_commit=commit,overlay_public_tree=tree,overlay_rows=rows)
 else:
  rows=m.parse(data[ADDON+'source-overlay-manifest.json'])
  z.update(source_bytes=size,original_source_aggregate_sha256=STAGES[1][6],source_overlay_manifest_sha256=LOCKS[ADDON+'source-overlay-manifest.json'],overlay_rows=rows,ordinary_readable_run_helper_sha256=sha(data[ADDON+'source-overlay/ordinary_readable_run.py']),studio_sha256=sha(data[ADDON+'source-overlay/studio.py']))
 return z
def stage_path(root,s):return root/('tool' if s[0]=='v183-combined' else '.projections/'+s[0])
def verify_receipt(m,data,s,raw):
 parsed=m.parse(raw)
 need(parsed==receipt_identity(m,data,s),'exact actual projector receipt content '+s[0])
 need(raw==m.C(parsed)+b'\n','exact original canonical receipt bytes')
 return sha(raw)
def check_stage(m,data,root,s,verify_inventory=True):
 d=stage_path(root,s);raw=m.cap(d/('source-learning-'+s[0]+'.json'),65536)
 receipt_sha=verify_receipt(m,data,s,raw)
 cli=d/'source'/m.ACTIVE/'bind'
 if verify_inventory:
  m.aggregate(d/'source',s[4],s[5],s[6])
  need(sha(m.cap(cli))==s[7] and os.access(cli,os.X_OK),'exact executable')
  ld=d/'work/libraries';need(ld.resolve()==ld and set(x.name for x in ld.iterdir())==set(m.LIBS),'exact public library directory')
  for n,h in m.LIBS.items():need(sha(m.cap(ld/n))==h,'exact public library '+n)
 return receipt_sha,cli
def execute(repo,data,name,args):
 p=subprocess.run([sys.executable,'-I','-S','-B','-c',RUNNER,data[name].decode(),str(repo/name),*map(str,args)],env=ENV,capture_output=True,timeout=1800)
 need(p.returncode==0,'original tool refused; new outputs retained: '+p.stderr[-1200:].decode('utf8','replace')+' '+p.stdout[-800:].decode('utf8','replace'))
 return p.stdout
def old_info(m,data,repo,legacy):
 r=m.parse(execute(repo,data,'learn.py',['--directory',legacy,'tool-info']))
 need(r.get('ok')is True and r.get('public_commit')==OLD and r.get('source_aggregate')==m.FINAL_AGG and r.get('official_install') is False and r.get('authority_granted') is False,'actual V180 tool-info')
 need(exact_path(r['bind_executable'])==legacy/'tool/source'/m.ACTIVE/'bind' and exact_path(r['library_dir'])==legacy/'tool/work/libraries','exact original V180 resolver paths')
 att=exact_path(r['attestation']);h=r['attestation_sha256'];core=m.attest(att,h)
 return r,core
def resolve(m,data,repo,root,legacy):
 r,core=old_info(m,data,repo,legacy)
 records={}
 for s in STAGES:
  h,cli=check_stage(m,data,root,s);records[s[0]]=h
 # Final declaration and actual original 97-input builder tree must agree.
 m.builder_inputs(legacy/'base/builder',cli)
 return {'schema':SCHEMA,'repo':str(repo),'legacy_learning':str(legacy),'public_anchor_commit':ANCHOR,'public_anchor_tree':TREE,'source_aggregate':STAGES[-1][6],'cli_sha256':STAGES[-1][7],'receipts':records,'legacy_learning_sha256':sha(m.cap(legacy/'learning.json',65536)),'attestation':r['attestation'],'attestation_sha256':r['attestation_sha256'],'core_sha256':core['core_sha256'],'official_install':False}
def result(d,root,repo):
 return {'ok':True,'bind_executable':str(root/'tool/source/bind-public-cli-release-v169-next/bind'),'library_dir':str(root/'tool/work/libraries'),'attestation':d['attestation'],'attestation_sha256':d['attestation_sha256'],'public_commit':ANCHOR,'source_aggregate':d['source_aggregate'],'official_install':False,'authority_granted':False,'graph_guide':str(repo/GUIDE),'source_local_studio':str(repo/STUDIO/'source_local_studio.py'),'legacy_learning':d['legacy_learning']}
def main(a):
 root=exact_path(str(a.directory.absolute()))
 if a.action=='setup':
  repo=exact_path(str(a.checkout.absolute()));separate(repo,root)
  need(not os.path.lexists(root) and root.parent.is_dir(),'fresh output root only')
  m,data=public(repo)
  need(sys.platform=='linux' and os.uname().machine=='x86_64','Linux x86-64 only')
  need(not a.legacy_learning or not a.existing_attestation,'choose existing V180 root OR fresh legacy setup')
  need(not a.existing_attestation_sha256 or a.existing_attestation,'attestation path required')
  if a.legacy_learning:
   legacy=exact_path(str(a.legacy_learning.absolute()));separate(legacy,root);old_info(m,data,repo,legacy)
  else:
   legacy=root/'legacy-v180'
  need(shutil.disk_usage(root.parent).free>=256*1024**2,'retain 256 MiB minimum for source-only projection')
  root.mkdir(mode=0o700);(root/'.projections').mkdir(mode=0o700)
  if not a.legacy_learning:
   args=['--directory',legacy,'setup','--checkout',repo,'--cc',a.cc,'--cxx',a.cxx]
   if a.existing_attestation:args+=['--existing-attestation',a.existing_attestation,'--existing-attestation-sha256',a.existing_attestation_sha256 or '']
   execute(repo,data,'learn.py',args)
   old_info(m,data,repo,legacy)
  base=legacy/'tool'
  for s in STAGES:
   need(shutil.disk_usage(root.parent).free>=256*1024**2,'source-only capacity floor')
   _,name,commit,*_=s;out=stage_path(root,s)
   args=['--base-projection',base,'--directory',out]
   if commit:args+=['--checkout',repo,'--overlay-commit',commit]
   execute(repo,data,name,args);check_stage(m,data,root,s);base=out
  m,data=public(repo)
  d=resolve(m,data,repo,root,legacy)
  m.put(root/'learning-current.json',d)
  return result(d,root,repo)
 # Descriptor not trusted: raw schema read from bounded local file, then
 # resolve from independently verified public source and actual core.
 p=root/'learning-current.json';need(p.resolve()==p and p.is_file() and p.stat().st_size<=65536,'exact current descriptor required; old V180 uses its own learn.py')
 d=json.loads(p.read_bytes());need(d.get('schema')==SCHEMA,'current descriptor schema only')
 repo=exact_path(d['repo']);legacy=exact_path(d['legacy_learning']);separate(root,repo)
 need(legacy==root/'legacy-v180' or not legacy.is_relative_to(root) and not root.is_relative_to(legacy),'exact legacy root relation')
 m,data=public(repo);need(m.obj(p)==d,'exact descriptor read')
 expected=resolve(m,data,repo,root,legacy);need(d==expected,'actual source, receipt, core or legacy descriptor changed')
 return result(d,root,repo)
def entry():
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False);p.add_argument('--directory',type=P,required=True)
 s=p.add_subparsers(dest='action',required=True);a=s.add_parser('setup');a.add_argument('--checkout',type=P,required=True);a.add_argument('--legacy-learning',type=P);a.add_argument('--cc',default='/usr/bin/gcc');a.add_argument('--cxx',default='/usr/bin/g++');a.add_argument('--existing-attestation',type=P);a.add_argument('--existing-attestation-sha256');s.add_parser('tool-info')
 a=p.parse_args()
 try:
  need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and not sys.flags.optimize,'run python3 -I -S -B');x=main(a);rc=0
 except Exception as e:
  x={'ok':False,'code':getattr(e,'code','E_CURRENT_LEARN'),'error':str(e)};rc=2
 print(json.dumps(x,ensure_ascii=False,indent=2));return rc
if __name__=='__main__':raise SystemExit(entry())
