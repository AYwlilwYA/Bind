"""Independent finite URI reference subset, no networking or Bind execution."""
import re
from urllib.parse import urlsplit
def v(k,x):return {'case':k,'value':x}
def error(k,i=-1):return v('Error',dict(kind=k,offset=i))
class Refusal(Exception):pass
def refusal(k,i=-1):raise Refusal(k,i)
def old_parse(raw,phase):
 # Independent strict absolute ASCII HTTP(S) grammar; retains exact raw path/query/fragment.
 if any(ord(c)<33 or ord(c)>126 for c in raw):refusal(phase)
 m=re.fullmatch(r'(https?)://([^/?#]+)([^?#]*)(?:\?([^#]*))?(?:#([^#]*))?',raw,re.IGNORECASE)
 if not m:refusal(phase)
 scheme,authority,path,query,frag=m.groups();scheme=scheme.lower()
 if authority.count(':')>1 or '@'in authority:refusal(phase)
 host,sep,port=authority.partition(':')
 if not re.fullmatch(r'[A-Za-z0-9.-]+',host)or not all(re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?',part)for part in host.split('.')):refusal(phase)
 if sep and (not re.fullmatch(r'[1-9][0-9]*',port)or not 1<=int(port)<=65535):refusal(phase)
 if path and path[0]!='/':refusal(phase)
 for part,question in [(path,False),(query,True),(frag,True)]:
  if part is None:continue
  pattern=r"(?:[A-Za-z0-9_.~!$&'()*+,;=:@/\-]"+r'|\?'*question+r'|%[0-9A-Fa-f]{2})*'
  if not re.fullmatch(pattern,part):refusal(phase)
 return scheme,authority,path,query,frag
def percent_safe(raw):
 for m in re.finditer(r'%([0-9A-Fa-f]{2})',raw):
  v0=int(m.group(1),16)
  if v0<32 or v0 in (127,92):refusal('percent_control_or_backslash',m.start())
def normalize(path):
 if not path:return ''
 if not path.startswith('/'):refusal('path_not_absolute',0)
 if path=='/':return '/'
 parts=path[1:].split('/');out=[];trailing=False;start=1;count=0
 for j,seg in enumerate(parts):
  if not seg:
   if j==len(parts)-1:trailing=True;break
   refusal('double_slash',start)
  if len(seg.encode())>512:refusal('segment_bytes',start)
  count+=1
  if count>64:refusal('segments',start)
  if re.sub(r'%2[eE]','.',seg)in ('.','..')and '%'in seg:refusal('encoded_dot_segment',start)
  if seg=='.':trailing=True
  elif seg=='..':
   if not out:refusal('above_root',start)
   out.pop();trailing=True
  else:out.append(seg);trailing=False
  start+=len(seg)+1
 return '/'+'/'.join(out)+('/' if out and trailing else '')
def resolve(base,reference):
 try:
  if len(base.encode())>4096:refusal('base_bytes')
  if len(reference.encode())>4096:refusal('reference_bytes')
  scheme,authority,path,bq,bf=old_parse(base,'base_url');percent_safe(base)
  if normalize(path)!=path:refusal('base_path_not_canonical')
  if reference.startswith('//'):refusal('authority_reference',0)
  refpath=re.split(r'[?#]',reference,1)[0]
  first=refpath.split('/',1)[0]
  if ':'in first:refusal('scheme_reference',first.index(':'))
  _,_,_,q,f=old_parse(('http://bind.invalid'if refpath.startswith('/')else'http://bind.invalid/')+reference,'reference_url');percent_safe(reference)
  if refpath:
   path=normalize(refpath if refpath.startswith('/')else (path.rsplit('/',1)[0]+'/' if '/'in path else '/')+refpath)
  elif not reference.startswith('?'):q=bq
  out=scheme+'://'+authority+path+('?' + q if q is not None else '')+('#'+f if f is not None else '')
  if len(out.encode())>4096:refusal('output_url_or_bytes')
  return v('Ok',out)
 except Refusal as e:return error(*e.args)
def review(base,references):
 if len(references)>32:return error('reference_count')
 if len(base.encode())>4096:return error('base_bytes')
 total=len(base.encode())*len(references)
 for i,r in enumerate(references):
  total+=len(r.encode())
  if total>16384:return error('batch_bytes',i)
 items=[dict(reference=r,result=resolve(base,r))for r in references]
 n=sum(x['result']['case']=='Ok'for x in items)
 return v('Ok',dict(items=items,resolved_count=n,refused_count=len(items)-n))
