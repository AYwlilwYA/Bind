#!/usr/bin/env python3
"""Project an independent exact read-only WAL Studio addon. No learner/default modification."""
import argparse,hashlib,json,pathlib,os,stat,subprocess
P=pathlib.Path;HERE=P(__file__).resolve().parent;MAP_SHA='06f8a512eb0956c371f8afea0f1419b5dc7af528d75870a14646f16be20defae'
H=lambda b:hashlib.sha256(b).hexdigest()
def need(x,msg):
 if not x:raise SystemExit('E_PIN: '+msg)
def cap(p):
 s=p.lstat();need(p.resolve()==p and stat.S_ISREG(s.st_mode)and s.st_nlink==1 and 0<s.st_size<=1024*1024,'exact bounded regular single-link source')
 b=p.read_bytes();t=p.lstat();k=lambda z:(z.st_dev,z.st_ino,z.st_size,z.st_mode,z.st_mtime_ns,z.st_ctime_ns,z.st_nlink)
 need(k(s)==k(t)and len(b)==s.st_size,'source changed');return b,oct(stat.S_IMODE(s.st_mode))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=P,required=True);p.add_argument('--directory',type=P,required=True);a=p.parse_args()
 repo,out=a.repo.absolute(),a.directory.absolute();need(repo.resolve()==repo and out.parent.resolve()==out.parent and not os.path.lexists(out),'exact new output')
 need(not out.is_relative_to(repo)and not repo.is_relative_to(out)and not out.is_relative_to(HERE)and not HERE.is_relative_to(out),'separate new output')
 b,_=cap(HERE/'WAL-STUDIO-MAP.json');need(H(b)==MAP_SHA,'exact source map');m=json.loads(b)
 env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_NO_REPLACE_OBJECTS':'1','GIT_OPTIONAL_LOCKS':'0','GIT_CONFIG_NOSYSTEM':'1','GIT_TERMINAL_PROMPT':'0'}
 def git(*args):
  z=subprocess.run(['git','-C',str(repo),*args],env=env,capture_output=True,timeout=30);need(z.returncode==0,'exact public anchor required');return z.stdout
 c=m['public_anchor_commit'];need(git('rev-parse',c+'^{commit}').decode().strip()==c and git('rev-parse',c+'^{tree}').decode().strip()==m['public_anchor_tree'],'exact public commit/tree');git('merge-base','--is-ancestor',c,'HEAD')
 src={}
 for n,r in m['files'].items():
  old='v24/bind-v181-source-local-flow-studio/'+n;ob,om=cap(repo/old);need(H(ob)==r['old_sha256']and git('show',c+':'+old)==ob,'exact original public addon file')
  q=repo/r['source'] if r['source'].startswith('v24/')else HERE/r['source'];b,mode=cap(q)
  need(H(b)==r['new_sha256']and mode==r['mode']and len(b)==r['bytes'],'exact candidate file')
  src[n]=b
 need(src['source_local_studio.py'].count(m['files']['source_local_flow_panel.py']['new_sha256'].encode())==1,'exact panel pin chain')
 need(src['source_local_flow_panel.py'].count(m['cli_sha256'].encode())==1 and src['source_local_flow_panel.py'].count(m['wal_guard_sha256'].encode())==1,'exact current CLI/WAL pins')
 out.mkdir(mode=0o700)
 for n,b in src.items():
  q=out/n
  with q.open('xb')as f:f.write(b)
  q.chmod(int(m['files'][n]['mode'],8));need(H(q.read_bytes())==m['files'][n]['new_sha256'],'exact projected bytes')
 print(json.dumps({'ok':True,'files':len(src),'cli_sha256':m['cli_sha256'],'default_updated':False,'authority_granted':False,'scope':'source-local readonly addon only'}))
if __name__=='__main__':main()
