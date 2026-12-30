"""Only transport explicitly selected local CSV bytes; does not parse or approve."""
import argparse,json,pathlib,stat,os
p=argparse.ArgumentParser();p.add_argument('before',type=pathlib.Path);p.add_argument('after',type=pathlib.Path);p.add_argument('new_output',type=pathlib.Path);a=p.parse_args()
def capture(q):
 q=q.absolute()
 if q.resolve()!=q:raise ValueError('explicit regular non-symlink path required')
 fd=os.open(q,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
 try:
  s=os.fstat(fd)
  if not stat.S_ISREG(s.st_mode) or s.st_size>16384:raise ValueError('CSV input must be regular <=16384 bytes')
  with os.fdopen(fd,'rb',closefd=False) as f:b=f.read(16385)
  t=os.fstat(fd);u=q.stat()
  ident=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_size,x.st_ctime_ns,x.st_mtime_ns)
  if len(b)!=s.st_size or ident(s)!=ident(t) or ident(s)!=ident(u):raise ValueError('CSV changed during capture')
  return list(b)
 finally:os.close(fd)
data={'before_bytes':capture(a.before),'after_bytes':capture(a.after)}
out=a.new_output.absolute()
if out.parent.resolve()!=out.parent:raise ValueError('explicit regular parent required')
with out.open('x',encoding='utf8') as f:json.dump(data,f,separators=(',',':'));f.write('\n')
