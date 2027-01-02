#!/usr/bin/env python3
"""Project a validated existing current learning tool into an independent source-only candidate. No new descriptor adopted by original wrapper."""
import argparse,hashlib,json,os,pathlib,stat,subprocess,sys
P=pathlib.Path;HERE=P(__file__).resolve().parent
MAP_SHA='0e450160463e139c79354bd32a8b6ab069335806e07199510c6a5220d67948fa'
LEARN_SHA='e174be73974f736edb131cbb611145906be5880e3d9d35ec8a6a92d712700468'
LIBS={'Bind.Data.Index@1.json':'298133fa76d3f65a1f49274ba3070fc72e15643ca2154e68b2708d3625b5a2ab','Bind.Data.MapPatch@1.json':'0b677499f68f45bd5860cacd927eaea0786d23917b674327895db2b337da5ab9'}
ENV={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','GIT_NO_LAZY_FETCH':'1','GIT_NO_REPLACE_OBJECTS':'1','GIT_OPTIONAL_LOCKS':'0','GIT_CONFIG_NOSYSTEM':'1','GIT_TERMINAL_PROMPT':'0'}
RUNNER="import sys;raw=sys.argv[1];sys.argv=sys.argv[2:];exec(compile(raw,sys.argv[0],'exec'),{'__name__':'__main__','__file__':sys.argv[0],'__package__':None})"
def need(x,msg):
 if not x:raise ValueError(msg)
def H(b):return hashlib.sha256(b).hexdigest()
def C(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def cap(p):
 st=p.lstat();need(p.resolve()==p and stat.S_ISREG(st.st_mode)and st.st_nlink==1 and 0<st.st_size<=8*1024*1024,'exact regular bounded singleton')
 b=p.read_bytes();t=p.lstat();key=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mode,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)
 need(key(st)==key(t)and len(b)==st.st_size,'changed while captured');mode=oct(stat.S_IMODE(st.st_mode));need(mode in ('0o644','0o755'),'exact source mode');return b,mode
def inv(root):
 m={}
 for p in root.rglob('*'):
  need(p.resolve()==p and not p.is_symlink(),'no symlink')
  if p.is_dir():continue
  b,mode=cap(p);m[str(p.relative_to(root))]={'sha256':H(b),'mode':mode,'bytes':len(b)}
 return m
def agg(m):return H(C({k:[v['sha256'],v['mode']]for k,v in m.items()}))
def git(repo,*args):
 z=subprocess.run(['git','-C',str(repo),*args],env=ENV,capture_output=True,timeout=30);need(z.returncode==0,'exact public Git anchor unavailable');return z.stdout
def old_info(repo,base):
 path=repo/'v24/bind-current-learning/learn-current.py';b,_=cap(path);need(H(b)==LEARN_SHA,'exact original current resolver')
 raw,_=cap(base/'learning-current.json');need(json.loads(raw)['repo']==str(repo),'actual original learning root belongs to selected checkout')
 p=subprocess.run([sys.executable,'-I','-S','-B','-c',RUNNER,b.decode(),str(path),'--directory',str(base),'tool-info'],env=ENV,capture_output=True,timeout=180)
 need(p.returncode==0,'original current resolver refused: '+p.stdout[-500:].decode(errors='replace'));x=json.loads(p.stdout)
 need(x['ok']and x['official_install']is False and x['authority_granted']is False and x['source_aggregate']=='09323715f697dce7248789717c8419b815e7865ce937f5d059abb259f8370345'and x['bind_executable']==str(base/'tool/source/bind-public-cli-release-v169-next/bind')and x['library_dir']==str(base/'tool/work/libraries'),'actual original verified tool-info')
 need(cap(base/'learning-current.json')[0]==raw and cap(path)[0]==b,'old resolver or descriptor changed')
 return x
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=P,required=True);p.add_argument('--base-learning',type=P,required=True);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--directory',type=P);g.add_argument('--verify-source',type=P);a=p.parse_args()
 need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,'use python -I -S -B')
 repo,base=map(lambda q:q.absolute(),(a.repo,a.base_learning));out=(a.directory or a.verify_source).absolute()
 need(repo.resolve()==repo and base.resolve()==base and out.parent.resolve()==out.parent,'exact source roots')
 if a.directory:need(not os.path.lexists(out),'exact new output path')
 else:need(out.resolve()==out and out.is_dir(),'exact already independently created source root')
 for q in (repo,base,HERE):need(not out.is_relative_to(q)and not q.is_relative_to(out),'separate output root')
 mb,_=cap(HERE/'SOURCE-MAP.json');need(H(mb)==MAP_SHA,'exact reviewed map');m=json.loads(mb)
 anchor=m['public_anchor_commit'];need(git(repo,'rev-parse',anchor+'^{commit}').decode().strip()==anchor and git(repo,'rev-parse',anchor+'^{tree}').decode().strip()==m['public_anchor_tree'],'exact public source anchor');git(repo,'merge-base','--is-ancestor',anchor,'HEAD')
 info=old_info(repo,base);src=base/'tool/source';old=inv(src);need(len(old)==m['base_files']==521 and agg(old)==m['base_aggregate'],'exact original current public source inventory')
 new=dict(old);over={}
 for k,r in m['source_overlay'].items():
  need((old.get(k)or {}).get('sha256')==r['old_sha256'],'exact replaced source')
  from_repo=r['source'].startswith('v24/')
  b,mode=cap(repo/r['source']if from_repo else HERE/r['source'])
  if from_repo:need(git(repo,'show',anchor+':'+r['source'])==b,'exact already published reused code')
  need(H(b)==r['sha256']and mode==r['mode']and len(b)==r['bytes'],'exact overlay component')
  over[k]=b;new[k]={n:r[n]for n in ('sha256','mode','bytes')}
 need(len(new)==m['new_files']==522 and agg(new)==m['new_aggregate'] and sum(x['bytes']for x in new.values())==m['source_bytes'],'exact new combined aggregate')
 lib={}
 for n,h in LIBS.items():
  b,mode=cap(P(info['library_dir'])/n);need(H(b)==h and mode=='0o644','actual original library bytes');lib[n]=b
 if a.verify_source:
  need(inv(out)==new and inv(src)==old and old_info(repo,base)==info,'actual existing independently projected inventory or old source differs')
  active=out/'bind-public-cli-release-v169-next'
  for e in m['component_edges']:need(H((active/e['target']).read_bytes())==e['sha256'] and (active/e['owner']).read_text().count(e['sha256'])==e['count'],'exact component guard edge')
  print(json.dumps({'ok':True,'source_files':522,'source_aggregate':agg(new),'existing_source_verified':str(out),'actual_old_learner_verified':True,'new_projection_created':False,'default_wrapper_upgraded':False,'official_install':False,'authority_granted':False},sort_keys=True));return
 out.mkdir(mode=0o700);d=out/'source';d.mkdir()
 for k,r in sorted(new.items()):
  b=over[k]if k in over else cap(src/k)[0];need(H(b)==r['sha256'],'source changed before copy');q=d/k;q.parent.mkdir(parents=True,exist_ok=True)
  with q.open('xb')as f:f.write(b)
  q.chmod(int(r['mode'],8))
 ld=out/'work/libraries';ld.mkdir(parents=True)
 for n,b in lib.items():
  with(ld/n).open('xb')as f:f.write(b)
 need(inv(d)==new and inv(src)==old and old_info(repo,base)==info,'original or new projection changed')
 active=d/'bind-public-cli-release-v169-next'
 for e in m['component_edges']:need(H((active/e['target']).read_bytes())==e['sha256'] and (active/e['owner']).read_text().count(e['sha256'])==e['count'],'exact component guard edge')
 print(json.dumps({'ok':True,'source_files':522,'source_aggregate':agg(new),'bind_executable':str(active/'bind'),'library_dir':str(ld),'attestation':info['attestation'],'attestation_sha256':info['attestation_sha256'],'source_local_studio':info['source_local_studio'],'default_wrapper_upgraded':False,'official_install':False,'authority_granted':False,'scope':'independent source-only candidate; current wrapper unchanged'},ensure_ascii=False,sort_keys=True))
if __name__=='__main__':
 try:main()
 except Exception as e:print(json.dumps({'ok':False,'code':'E_CURRENT_PROJECTION','error':str(e)},ensure_ascii=False));raise SystemExit(2)
