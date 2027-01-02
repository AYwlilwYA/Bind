#!/usr/bin/env python3
"""Verified, independent source-only learner; explicit genuine current base required."""
import argparse,hashlib,json,os,pathlib,shutil,subprocess,sys,types
P=pathlib.Path
ANCHOR='243b4ef967f247abf620f1a9934e7e8c0e89570d'
TREE='af67ab2dfeaf84d816200ddcc23803a2d9361954'
SCHEMA='bind-public-source-toolset-local-v1'
TOOLSET='current-flow'
BASE='09323715f697dce7248789717c8419b815e7865ce937f5d059abb259f8370345'
AGG='be34f2f07e225e22a5bac4aca766687506801201baeb949d7c54433092aa2ec3'
CLI='a680df673e565d88096972354b107337245e82ea9e074cb38e16d0b4f7d814d2'
ENTRY='v24/bind-current-flow-merge/'
OLD='v24/bind-current-learning/learn-current.py'
LOCKS={OLD:'e174be73974f736edb131cbb611145906be5880e3d9d35ec8a6a92d712700468',
 ENTRY+'project-current-source.py':'165db9094d37f623e0f4d826e76949e8aff53b4705a4b1e3a878ea369728e4fd',
 ENTRY+'project-wal-studio.py':'97683f7eb56a61adef1d41d1e73cf9f342470c27a4e94a6ca152e7a5b3c657c7',
 ENTRY+'SOURCE-MAP.json':'0e450160463e139c79354bd32a8b6ab069335806e07199510c6a5220d67948fa',
 ENTRY+'WAL-STUDIO-MAP.json':'06f8a512eb0956c371f8afea0f1419b5dc7af528d75870a14646f16be20defae'}
ENV={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','GIT_NO_LAZY_FETCH':'1','GIT_NO_REPLACE_OBJECTS':'1','GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0','GIT_CONFIG_NOSYSTEM':'1'}
RUNNER="import sys;raw=sys.argv[1];sys.argv=sys.argv[2:];exec(compile(raw,sys.argv[0],'exec'),{'__name__':'__main__','__file__':sys.argv[0],'__package__':None})"
def H(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
 if not ok:raise ValueError(msg)
def path(s):
 p=P(s);need(p.is_absolute() and p.resolve()==p,'explicit exact absolute path required');return p
def separate(a,b):need(not a.is_relative_to(b) and not b.is_relative_to(a),'new independent root required')
def public(repo):
 # Execute only the exact original published learner verifier bytes.
 p=repo/OLD;need(p.resolve()==p and p.is_file() and p.stat().st_size<1024*1024,'exact legacy resolver')
 raw=p.read_bytes();need(H(raw)==LOCKS[OLD],'original current learner differs')
 v=types.ModuleType('previous_current');v.__file__=str(p);exec(compile(raw,str(p),'exec'),v.__dict__)
 m,_=v.public(repo)
 need(m.git(repo,'rev-parse',ANCHOR+'^{commit}').decode().strip()==ANCHOR and m.git(repo,'rev-parse',ANCHOR+'^{tree}').decode().strip()==TREE,'exact published source release')
 m.git(repo,'merge-base','--is-ancestor',v.ANCHOR,ANCHOR)
 data={}
 def member(n,h):
  b=m.git(repo,'show',ANCHOR+':'+n);need(H(b)==h and m.cap(repo/n,1024*1024)==b,'exact published member '+n);data[n]=b
 for n,h in LOCKS.items():member(n,h)
 sm=m.parse(data[ENTRY+'SOURCE-MAP.json']);wm=m.parse(data[ENTRY+'WAL-STUDIO-MAP.json'])
 need(sm['base_aggregate']==BASE and sm['new_aggregate']==AGG and sm['new_files']==522 and sm['source_bytes']==8050977 and wm['cli_sha256']==CLI,'exact fixed successor map')
 for r in sm['source_overlay'].values():member(r['source'] if r['source'].startswith('v24/')else ENTRY+r['source'],r['sha256'])
 for r in wm['files'].values():member(r['source'] if r['source'].startswith('v24/')else ENTRY+r['source'],r['new_sha256'])
 return m,v,data,sm,wm
def execute(repo,data,name,args):
 r=subprocess.run([sys.executable,'-I','-S','-B','-c',RUNNER,data[name].decode(),str(repo/name),*map(str,args)],env=ENV,capture_output=True,timeout=180)
 need(r.returncode==0,'original public tool refused: '+r.stdout[-1000:].decode(errors='replace')+' '+r.stderr[-600:].decode(errors='replace'))
 return r.stdout
def previous(m,data,repo,base):
 d=m.obj(base/'learning-current.json');need(d.get('schema')=='bind-public-combined-learning-local-v1' and d.get('repo')==str(repo),'explicit actual 521 learning root required')
 x=m.parse(execute(repo,data,OLD,['--directory',base,'tool-info']))
 need(x.get('ok')is True and x['public_commit']=='e74da824a14642047a4e4a0b4311345570f8056b' and x['source_aggregate']==BASE and x['official_install']is False and x['authority_granted']is False,'actual predecessor verified')
 need(path(x['bind_executable'])==base/'tool/source'/m.ACTIVE/'bind' and path(x['library_dir'])==base/'tool/work/libraries','actual predecessor paths')
 legacy=path(x['legacy_learning']);core=m.attest(path(x['attestation']),x['attestation_sha256']);need(d['core_sha256']==core['core_sha256'],'actual original core identity')
 need(m.obj(base/'learning-current.json')==d,'base descriptor changed')
 return x,core,legacy
def expected_receipt(m,root,info):
 return {'ok':True,'source_files':522,'source_aggregate':AGG,'bind_executable':str(root/'tool/source'/m.ACTIVE/'bind'),'library_dir':str(root/'tool/work/libraries'),'attestation':info['attestation'],'attestation_sha256':info['attestation_sha256'],'source_local_studio':info['source_local_studio'],'default_wrapper_upgraded':False,'official_install':False,'authority_granted':False,'scope':'independent source-only candidate; current wrapper unchanged'}
def resolve(m,data,sm,wm,repo,root,base):
 info,core,legacy=previous(m,data,repo,base)
 separate(root,base);separate(root,legacy);separate(root,repo)
 r=m.cap(root/'projection-receipt.json',65536);need(m.parse(r)==expected_receipt(m,root,info),'actual original projection stdout differs')
 x=m.parse(execute(repo,data,ENTRY+'project-current-source.py',['--repo',repo,'--base-learning',base,'--verify-source',root/'tool/source']))
 need(x=={'ok':True,'source_files':522,'source_aggregate':AGG,'existing_source_verified':str(root/'tool/source'),'actual_old_learner_verified':True,'new_projection_created':False,'default_wrapper_upgraded':False,'official_install':False,'authority_granted':False},'actual original source verifier refused')
 cli=root/'tool/source'/m.ACTIVE/'bind';need(H(m.cap(cli))==CLI and os.access(cli,os.X_OK),'exact new CLI')
 m.builder_inputs(legacy/'base/builder',cli)
 ld=root/'tool/work/libraries';need(ld.resolve()==ld and {q.name for q in ld.iterdir()}==set(m.LIBS),'two original libraries only')
 for n,h in m.LIBS.items():need(H(m.cap(ld/n))==h,'actual original library')
 sr=m.cap(root/'studio-receipt.json',65536);need(m.parse(sr)=={'ok':True,'files':7,'cli_sha256':CLI,'default_updated':False,'authority_granted':False,'scope':'source-local readonly addon only'},'actual Studio projector stdout differs')
 studio=root/'studio';need(studio.resolve()==studio and {q.name for q in studio.iterdir()}==set(wm['files']),'exact seven projected Studio files')
 for n,row in wm['files'].items():
  p=studio/n;b=m.cap(p);need(H(b)==row['new_sha256'] and len(b)==row['bytes'] and oct(p.stat().st_mode&0o777)==row['mode'],'exact projected Studio asset')
 return {'schema':SCHEMA,'toolset':TOOLSET,'repo':str(repo),'base_learning':str(base),'legacy_learning':str(legacy),'protected_learning_roots':[str(base),str(legacy)],'public_anchor_commit':ANCHOR,'public_anchor_tree':TREE,'source_aggregate':AGG,'cli_sha256':CLI,'base_descriptor_sha256':H(m.cap(base/'learning-current.json',65536)),'base_source_receipt_sha256':H(m.cap(base/'tool/source-learning-v183-combined.json',65536)),'projection_receipt_sha256':H(r),'studio_receipt_sha256':H(sr),'attestation':info['attestation'],'attestation_sha256':info['attestation_sha256'],'core_sha256':core['core_sha256'],'official_install':False}
def result(d,root,repo):
 return {'ok':True,'toolset':TOOLSET,'bind_executable':str(root/'tool/source/bind-public-cli-release-v169-next/bind'),'library_dir':str(root/'tool/work/libraries'),'attestation':d['attestation'],'attestation_sha256':d['attestation_sha256'],'public_commit':ANCHOR,'source_aggregate':AGG,'official_install':False,'authority_granted':False,'graph_guide':str(repo/'v24/bind-graph-guide/graph-guide.py'),'source_local_studio':str(root/'studio/source_local_studio.py'),'legacy_learning':d['legacy_learning'],'protected_learning_roots':d['protected_learning_roots']}
def main(a):
 root=path(str(a.directory.absolute()))
 if a.action=='setup':
  repo,base=map(lambda x:path(str(x.absolute())),(a.checkout,a.base_learning))
  need(not os.path.lexists(root) and root.parent.is_dir(),'fresh output root only')
  separate(root,repo);separate(root,base)
  m,v,data,sm,wm=public(repo);_,_,legacy=previous(m,data,repo,base);separate(root,legacy)
  need(shutil.disk_usage(root.parent).free>=256*1024**2,'required source-only disk floor')
  root.mkdir(mode=0o700)
  raw=execute(repo,data,ENTRY+'project-current-source.py',['--repo',repo,'--base-learning',base,'--directory',root/'tool'])
  m.write(root/'projection-receipt.json',raw)
  raw=execute(repo,data,ENTRY+'project-wal-studio.py',['--repo',repo,'--directory',root/'studio'])
  m.write(root/'studio-receipt.json',raw)
  d=resolve(m,data,sm,wm,repo,root,base);m.put(root/'learning-current.json',d)
  return result(d,root,repo)
 p=root/'learning-current.json';need(p.resolve()==p and p.is_file() and p.stat().st_size<=65536,'actual current descriptor required')
 d=json.loads(p.read_bytes());need(d.get('schema')==SCHEMA and d.get('toolset')==TOOLSET,'exact registered descriptor only')
 repo,base=map(path,(d['repo'],d['base_learning']));m,v,data,sm,wm=public(repo);need(m.obj(p)==d,'exact descriptor')
 expected=resolve(m,data,sm,wm,repo,root,base);need(d==expected,'actual source, receipt, core or base identity changed')
 return result(d,root,repo)
def entry():
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False);p.add_argument('--directory',type=P,required=True);s=p.add_subparsers(dest='action',required=True);a=s.add_parser('setup');a.add_argument('--checkout',type=P,required=True);a.add_argument('--base-learning',type=P,required=True);s.add_parser('tool-info')
 try:
  a=p.parse_args();need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and not sys.flags.optimize,'run python3 -I -S -B');x=main(a);rc=0
 except Exception as e:x={'ok':False,'code':getattr(e,'code','E_CURRENT_LEARN'),'error':str(e)};rc=2
 print(json.dumps(x,ensure_ascii=False,indent=2));return rc
if __name__=='__main__':raise SystemExit(entry())
