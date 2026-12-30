"""Independent RFC7396 text-subset reference; no Bind execution."""
import json
def enc(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def parse(t):
 def obj(pairs):
  out={}
  for k,v in pairs:
   if k in out:raise ValueError('duplicate')
   out[k]=v
  return out
 def integer(s):
  v=int(s)
  if not -(2**63)<=v<2**63:raise ValueError('i64')
  return v
 def bad(s):raise ValueError('number')
 return json.loads(t,object_pairs_hook=obj,parse_int=integer,parse_float=bad,parse_constant=bad)
class Bound(Exception):pass
def error(k,d=0,n=0):return {'case':'Error','value':{'kind':k,'depth':d,'member':n}}
def apply(target_text,patch_text):
 if len(target_text.encode())>16384:return error('target_bytes')
 if len(patch_text.encode())>16384:return error('patch_bytes')
 try:target=parse(target_text)
 except ValueError:return error('target_decode')
 try:patch=parse(patch_text)
 except ValueError:return error('patch_decode')
 count=0
 def merge(t,p,d):
  nonlocal count
  if type(p)is not dict:return p
  if d>16:raise Bound('depth',d,count)
  out=dict(t)if type(t)is dict else {}
  for key in sorted(p):
   if count>=256:raise Bound('members',d,count)
   count+=1
   v=p[key]
   if v is None:out.pop(key,None)
   else:out[key]=merge(out.get(key),v,d+1)
  return out
 try:result=enc(merge(target,patch,1))
 except Bound as e:return error(*e.args)
 if len(result.encode())>16384:return error('output_bytes',0,count)
 return {'case':'Ok','value':{'json':result,'visited':count}}
def projection(text):
 d=json.loads(text)
 def one(path):
  x=d
  for i,k in enumerate(path.split('/')[1:]):
   e=None
   if type(x)is dict:
    if k in x:x=x[k]
    else:e='missing_field'
   elif type(x)is list:
    if k!='0':e='index_syntax'
    elif x:x=x[0]
    else:e='missing_index'
   else:e='not_container'
   if e:return {'case':'Error','value':{'kind':e,'step':i,'token':k}}
  kind={type(None):'null',bool:'bool',int:'i64',str:'text',list:'array',dict:'object'}[type(x)]
  return {'case':'Ok','value':{'kind':kind,'json':enc(x)}}
 return [one(p)for p in ['/service/host','/service/port','/service/enabled','/storage/mode','/features/0']]
def review(**args):
 r=apply(**args)
 if r['case']=='Error':return r
 return {'case':'Ok','value':{**r['value'],'fields':projection(r['value']['json'])}}
