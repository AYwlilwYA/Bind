"""Independent Python reference for bounded JSON Pointer text queries. No Bind execution."""
import json,re
def v(k,x):return {'case':k,'value':x}
def ok(x):return v('Ok',x)
def err(k,s,token=''):return v('Error',{'kind':k,'step':s,'token':token})
def tokens(pointer):
 b=pointer.encode()
 if len(b)>1024:return err('pointer_bytes',0)
 if not b:return ok([])
 if not b.startswith(b'/'):return err('pointer_prefix',0)
 out=[]
 for i,raw in enumerate(b[1:].split(b'/')):
  decoded=[];pos=0
  while pos<len(raw):
   m=re.match(b'~[01]|[^~]',raw[pos:]);
   if not m:return err('escape',i)
   part=m.group();pos+=len(part);decoded.append({b'~1':b'/',b'~0':b'~'}.get(part,part))
   if len(decoded)>256:return err('token_bytes',i)
  token=b''.join(decoded)
  if i>=16:return err('token_count',i)
  out.append(token.decode())
 return ok(out)
def parse(text):
 def obj(pairs):
  d={}
  for k,v in pairs:
   if k in d:raise ValueError('duplicate')
   d[k]=v
  return d
 def integer(x):
  p=int(x)
  if not -(2**63)<=p<2**63:raise ValueError('i64')
  return p
 def bad(x):raise ValueError('unsupported number')
 return json.loads(text,object_pairs_hook=obj,parse_int=integer,parse_float=bad,parse_constant=bad)
def kind(x):
 if x is None:return 'null'
 if type(x)is bool:return 'bool'
 if type(x)is int:return 'i64'
 if type(x)is str:return 'text'
 if type(x)is list:return 'array'
 if type(x)is dict:return 'object'
 raise ValueError('unsupported')
def select_value(doc,pointer):
 t=tokens(pointer)
 if t['case']=='Error':return t
 x=doc
 for i,k in enumerate(t['value']):
  if type(x)is dict:
   if k not in x:return err('missing_field',i,k)
   x=x[k]
  elif type(x)is list:
   if not re.fullmatch('0|[1-9][0-9]*',k):return err('index_syntax',i,k)
   j=int(k)
   if j>2147483647:return err('index_range',i,k)
   if j>=len(x):return err('missing_index',i,k)
   x=x[j]
  else:return err('not_container',i,k)
 return ok({'kind':kind(x),'json':json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))})
def select(text,pointer):
 if len(text.encode())>16384:return err('document_bytes',0)
 try:d=parse(text)
 except (ValueError,UnicodeError):return err('decode',0)
 return select_value(d,pointer)
def select_many(text,pointers):
 if len(text.encode())>16384:return err('document_bytes',0)
 if len(pointers)>32:return err('query_count',0)
 try:d=parse(text)
 except (ValueError,UnicodeError):return err('decode',0)
 return ok([select_value(d,p)for p in pointers])
def project(text):
 paths=['/service/host','/service/port','/service/enabled','/storage/mode','/features/0'];kinds=['text','i64','bool','text','text'];r=select_many(text,paths)
 if r['case']=='Error':return r
 return ok([{'pointer':p,'expected_kind':k,'actual':a,'matches':a['case']=='Ok'and a['value']['kind']==k}for p,k,a in zip(paths,kinds,r['value'])])
