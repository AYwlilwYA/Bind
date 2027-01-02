#!/usr/bin/env python3
"""Author an existing Bind C manifest from a reviewed, bounded source set.
Never runs commands from a compilation database, and never translates or approves code.
"""
from __future__ import annotations
import argparse,hashlib,json,os,re,stat,tempfile,sys
from pathlib import Path
C=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
H=lambda b:hashlib.sha256(b).hexdigest()
MAX_DB=1024*1024
COMPILERS=('gcc','gcc-14','/usr/bin/gcc','/usr/bin/gcc-14','cc','/usr/bin/cc')
class Refusal(ValueError):
 def __init__(self,code,msg):super().__init__(msg);self.code=code
def need(ok,code,msg):
 if not ok:raise Refusal(code,msg)
def decode(raw):
 def pairs(xs):
  d={}
  for k,v in xs:
   need(k not in d,'E_INPUT','duplicate JSON member: '+k);d[k]=v
  return d
 def bad(x):raise Refusal('E_INPUT','nonfinite JSON is not admitted')
 try:return json.loads(raw,object_pairs_hook=pairs,parse_constant=bad)
 except Refusal:raise
 except (ValueError,UnicodeError)as e:raise Refusal('E_INPUT','invalid compilation database JSON')from e
def anchors(p):
 result=[]
 for d in reversed(p.parents):
  s=d.lstat();need(stat.S_ISDIR(s.st_mode),'E_PIN','non-directory or symlink parent')
  result.append((str(d),s.st_dev,s.st_ino,s.st_mode))
 return result
def stamp(s):return(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)
def capture(p,cap):
 try:
  p=Path(p).absolute();need(p.resolve()==p,'E_PIN','exact regular input path without symlink or traversal')
  a=anchors(p);fd=os.open(p,os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK|os.O_NOFOLLOW)
  try:
   init=os.fstat(fd);need(stat.S_ISREG(init.st_mode)and init.st_nlink==1 and init.st_size<=cap,'E_RESOURCE','bounded single-link regular file required: '+p.name)
   with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(cap+1)
   need(len(b)<=cap and stamp(os.fstat(fd))==stamp(init)and stamp(p.lstat())==stamp(init)and anchors(p)==a,'E_STALE','input changed while reading: '+p.name)
  finally:os.close(fd)
  return (p,cap,b,stamp(init),a)
 except OSError as e:raise Refusal('E_PIN','cannot read exact input: '+str(e))from e
def name(s,ext,limit=48):
 need(isinstance(s,str)and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,'+str(limit-1)+r'}'+re.escape(ext),s),'E_INPUT','simple adjacent '+ext+' filename required')
 return s
def known_path(root,s,expected):
 need(isinstance(s,str)and '\x00'not in s and len(s)<=4096,'E_FLAGS','bounded exact path token')
 q=Path(s);need('..'not in q.parts,'E_FLAGS','no path traversal in compilation record')
 p=q if q.is_absolute()else root/q
 return p==root/expected
def db_rows(raw,root,units,compiler):
 x=decode(raw);need(isinstance(x,list)and len(x)==len(units),'E_INPUT','database must contain exactly the reviewed translation units (filter unreviewed rows first)')
 seen={}
 for r in x:
  need(isinstance(r,dict)and set(r)<= {'directory','file','arguments','command','output'}and {'directory','file','arguments'}<=set(r)and 'command'not in r,'E_FLAGS','only explicit arguments arrays; command shell strings are not parsed or executed')
  need(isinstance(r['directory'],str)and Path(r['directory']).is_absolute()and Path(r['directory'])==root,'E_FLAGS','compilation row must use the reviewed common source directory')
  choices=[u for u in units if known_path(root,r['file'],u)]
  need(len(choices)==1 and choices[0]not in seen,'E_INPUT','exact one row per selected unit')
  u=choices[0];out=Path(u).with_suffix('.o').name
  av=r['arguments'];need(isinstance(av,list)and 1<len(av)<=32 and all(isinstance(t,str)and len(t)<=4096 and '\x00'not in t for t in av)and av[0]==compiler,'E_FLAGS','exact reviewed compiler token and bounded argument array')
  flags=set();i=1
  while i<len(av):
   t=av[i];i+=1
   if t in ('-std=c11','-c','-m64','-fsigned-char','-I.','-pedantic-errors'):
    k='-I.'if t=='-I.'else t
   elif t=='-I':
    need(i<len(av)and av[i]=='.','E_FLAGS','only exact local include directory is admitted');i+=1;k='-I.'
   elif t=='-o':
    need(i<len(av)and known_path(root,av[i],out),'E_FLAGS','only adjacent same-stem object output');i+=1;k='-o'
   elif known_path(root,t,u):k='source'
   else:raise Refusal('E_FLAGS','unreviewed compiler argument: '+t[:160])
   need(k not in flags,'E_FLAGS','duplicate compiler argument: '+k);flags.add(k)
  need({'-std=c11','-c','-o','source'}<=flags,'E_FLAGS','explicit C11 compile-only source and object output required')
  if 'output'in r:need(known_path(root,r['output'],out),'E_FLAGS','database output differs from argument output')
  seen[u]={'reviewed_flags':sorted(flags),'compiler_token':compiler}
 need(set(seen)==set(units),'E_INPUT','database and reviewed source units differ')
 return seen
def prepare(a):
 root=Path(a.directory).absolute()
 need(root.resolve()==root and root.is_dir(),'E_PIN','exact flat source directory without symlink')
 need(a.source_dialect=='c11'and a.source_abi=='lp64-signed-char','E_FOREIGN_DIALECT','explicit C11 and LP64 signed-char required; no guessing')
 layout=a.layout;lim=47 if layout=='structured'else 48
 hd=name(a.header,'.h',lim);units=[name(u,'.c',lim)for u in a.unit]
 if layout=='structured':need(all(n[0].isalpha()for n in [hd,*units]),'E_INPUT','structured adapter requires letter-leading member names')
 need(len(set(units))==len(units)and (1<=len(units)<=11 if layout=='structured'else 2<=len(units)<=8),'E_RESOURCE','explicit unique bounded translation unit list')
 need(a.entry_unit in units and isinstance(a.entry_symbol,str)and re.fullmatch('[A-Za-z_][A-Za-z_0-9]{0,47}',a.entry_symbol),'E_INPUT','explicit reviewed entry unit and C symbol required')
 if layout=='structured':
  need(a.entry_symbol[0].isalpha(),'E_INPUT','structured adapter requires letter-leading C entry symbol')
  need(a.project_id is None,'E_INPUT','structured original manifest has no project ID field')
 else:need(isinstance(a.project_id,str)and re.fullmatch('[A-Za-z0-9_.-]{1,80}',a.project_id),'E_INPUT','explicit embedded project ID required')
 captures=[capture(root/hd,128*1024)]+[capture(root/u,128*1024)for u in units]
 members={q[0].name:H(q[2])for q in captures}
 need(sum(len(x[2])for x in captures)<=(524288 if layout=='structured'else 256*1024),'E_RESOURCE','source closure exceeds original adapter capacity')
 db=None
 if a.compile_db is not None:
  need(a.compiler_token in COMPILERS and not a.reviewed_default_flags,'E_FLAGS','database requires exact reviewed compiler token; manual default-flags review is not a substitute')
  q=capture(a.compile_db,MAX_DB);need(q[0]not in {p[0]for p in captures},'E_INPUT','database is not a source member')
  db={'sha256':H(q[2]),'rows':db_rows(q[2],root,units,a.compiler_token)}
  captures.append(q)
 else:need(a.compiler_token is None and a.reviewed_default_flags,'E_FLAGS','without a database, explicitly review that no extra compilation flags are required')
 if layout=='structured':manifest={'schema':'bind-c-structured-switch-project-v1','header':hd,'files':members}
 else:manifest={'schema':'bind-c-embedded-array-project-v1','project':a.project_id,'header':{'path':hd,'sha256':members[hd]},'units':[{'path':u,'sha256':members[u]}for u in units],'entry':{'unit':a.entry_unit,'symbol':a.entry_symbol}}
 return {'root':root,'captures':captures,'manifest':manifest,'entry':{'unit':a.entry_unit,'symbol':a.entry_symbol},'database':db,'reviewed_default_flags':a.reviewed_default_flags,'source_dialect':a.source_dialect,'source_abi':a.source_abi}
def verify(p):
 for q in p['captures']:need(capture(q[0],q[1])==q,'E_STALE','reviewed input identity or bytes changed: '+q[0].name)
def publish(plan,output):
 root=plan['root'];output=Path(output).absolute()
 need(output.parent==root and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9.-]{0,79}\.json',output.name)and not os.path.lexists(output),'E_OUTPUT','new adjacent manifest .json required; no overwrite')
 need(output not in {r[0]for r in plan['captures']},'E_OUTPUT','output may not be an input')
 verify(plan);data=C(plan['manifest']);fd,temp=tempfile.mkstemp(prefix='.bind-manifest-',dir=root);p=Path(temp);linked=False
 try:
  with os.fdopen(fd,'wb')as f:f.write(data);f.flush();os.fsync(f.fileno());st=os.fstat(f.fileno())
  verify(plan);need(not os.path.lexists(output),'E_OUTPUT','new manifest output already exists')
  need(stamp(p.lstat())==stamp(st),'E_STALE','manifest staging file changed')
  os.link(p,output,follow_symlinks=False);linked=True
  q=p.lstat();need(q.st_dev==st.st_dev and q.st_ino==st.st_ino,'E_STALE','manifest staging identity changed after link')
  p.unlink()
  out=capture(output,len(data));need(out[2]==data and out[3][:2]==(st.st_dev,st.st_ino),'E_STALE','published manifest identity or bytes changed')
  # Recheck after link; a race here is an uncertain result, never an
  # ordinary success or an assertion that nothing was published.
  verify(plan)
  return {'ok':True,'published':True,'manifest_sha256':H(data),'manifest_schema':plan['manifest']['schema'],'output':str(output),'entry':plan['entry'],'source_dialect':plan['source_dialect'],'source_abi':plan['source_abi'],'compilation_database':plan['database'],'reviewed_default_flags':plan['reviewed_default_flags'],'compiler_commands_executed':False,'translated':False,'business_accepted':False,'workspace_created':False,'scope':'source-set manifest authoring only; actual original Bind AST adapter must validate'}
 except (OSError,Refusal)as e:
  if linked:return {'ok':False,'code':'E_STALE','error':'manifest publication was attempted, input/publication identity could not be reconfirmed: '+str(e),'published':True,'usable':False,'compiler_commands_executed':False,'business_accepted':False,'workspace_created':False}
  if isinstance(e,Refusal):raise
  raise Refusal('E_OUTPUT','manifest publication refused: '+str(e))from e
 finally:
  # Only our own newly-created staging leaf is removed. Never traverse or
  # delete source files or a user destination.
  try:
   q=p.lstat()
   if q.st_dev==st.st_dev and q.st_ino==st.st_ino:p.unlink()
  except (OSError,UnboundLocalError):pass
def parser():
 a=argparse.ArgumentParser(description=__doc__)
 a.add_argument('--directory',type=Path,required=True)
 a.add_argument('--layout',required=True,choices=('structured','embedded-array'))
 a.add_argument('--header',required=True);a.add_argument('--unit',required=True,action='append')
 a.add_argument('--entry-unit',required=True);a.add_argument('--entry-symbol',required=True)
 a.add_argument('--project-id')
 a.add_argument('--source-dialect',required=True);a.add_argument('--source-abi',required=True)
 a.add_argument('--compile-db',type=Path);a.add_argument('--compiler-token',choices=COMPILERS)
 a.add_argument('--reviewed-default-flags',action='store_true',help='manual list only: affirm no additional compiler flags are required; never use to sidestep rejected database flags')
 a.add_argument('--output',required=True,type=Path)
 return a
def main():
 a=parser().parse_args()
 try:r=publish(prepare(a),a.output)
 except Refusal as e:r={'ok':False,'code':e.code,'error':str(e),'published':False,'compiler_commands_executed':False,'business_accepted':False,'workspace_created':False}
 print(C(r).decode());return 0 if r['ok']else 1
if __name__=='__main__':sys.exit(main())

