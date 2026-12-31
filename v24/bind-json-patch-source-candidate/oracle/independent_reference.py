# Independent synthetic reference; does NOT execute Bind source.
import json,copy,re
from pathlib import Path
D=Path(__file__).parent
def dump(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'))
def sized(x):return len(x.encode('utf-8'))
def pairs(xs):
 d={}
 for k,v in xs:
  if k in d:raise ValueError('duplicate')
  d[k]=v
 return d
def integer(x):
 v=int(x)
 if not -(2**63)<=v<2**63:raise ValueError('i64')
 return v
def bad(s):raise ValueError(s)
def parse(s):return json.loads(s,object_pairs_hook=pairs,parse_int=integer,parse_float=bad,parse_constant=bad)
class Fault(Exception):
 def __init__(self,kind,step=-1,token=''):self.kind,self.step,self.token=kind,step,token
def tokens(p):
 # Independent Unicode-character iteration models the exact public byte limits,
 # including per-character UTF-8 byte count and error order before final count.
 if sized(p)>1024:raise Fault('pointer_bytes',0)
 if not p:return []
 if not p.startswith('/'):raise Fault('pointer_prefix',0)
 out=[]; current=[]; used=0; i=1
 while i<len(p):
  ch=p[i]
  if ch=='/':
   if len(out)>=16:raise Fault('token_count',len(out))
   out.append(''.join(current));current=[];used=0
  else:
   if ch=='~':
    i+=1
    if i==len(p) or p[i] not in '01':raise Fault('escape',len(out))
    ch={'0':'~','1':'/'}[p[i]]
   if used+sized(ch)>256:raise Fault('token_bytes',len(out))
   current.append(ch);used+=sized(ch)
  i+=1
 if len(out)>=16:raise Fault('token_count',len(out))
 return out+[''.join(current)]
def apply(raw,patch):
 i=-1
 try:
  if sized(raw)>16384:raise Fault('target_bytes')
  if sized(patch)>16384:raise Fault('patch_bytes')
  try:doc=parse(raw)
  except ValueError:raise Fault('target_decode')
  try:ops=parse(patch)
  except ValueError:raise Fault('patch_decode')
  if type(ops)!=list:raise Fault('patch_shape')
  if len(ops)>32:raise Fault('operation_limit')
  for i,o in enumerate(ops):
   if type(o)!=dict or type(o.get('op'))!=str or type(o.get('path'))!=str:raise Fault('operation_shape')
   a=o['op']
   if a not in ('add','remove','replace','test'):raise Fault('unsupported_operation')
   if set(o)!=({'op','path'} if a=='remove' else {'op','path','value'}):raise Fault('operation_shape')
   ts=tokens(o['path'])
   if not ts:
    if a=='remove':raise Fault('root_remove',0)
    if a=='test':
     if dump(doc)!=dump(o['value']):raise Fault('test_failed',0)
    else:doc=copy.deepcopy(o['value'])
   else:
    parent=doc
    for j,t in enumerate(ts):
     last=j==len(ts)-1; ins=last and a=='add'
     if type(parent)==dict:
      if len(parent)>256 or (ins and t not in parent and len(parent)==256):raise Fault('object_limit',j,t)
      if ins:parent[t]=copy.deepcopy(o['value']);break
      if t not in parent:raise Fault('missing_member',j,t)
      k=t
     elif type(parent)==list:
      if len(parent)>1024:raise Fault('array_limit',j,t)
      if t=='-' and ins:k=len(parent)
      else:
       if not re.fullmatch(r'0|[1-9][0-9]*',t):raise Fault('index_syntax',j,t)
       k=int(t)
       if k>2147483647:raise Fault('index_range',j,t)
      if k>len(parent) or (not ins and k==len(parent)):raise Fault('missing_index',j,t)
      if ins:
       if len(parent)==1024:raise Fault('array_limit',j,t)
       parent.insert(k,copy.deepcopy(o['value']));break
     else:raise Fault('scalar_parent',j,t)
     if not last:parent=parent[k];continue
     if a=='remove':del parent[k]
     elif a=='replace':parent[k]=copy.deepcopy(o['value'])
     elif a=='test' and dump(parent[k])!=dump(o['value']):raise Fault('test_failed',j+1)
   if sized(dump(doc))>16384:raise Fault('output_bytes')
  if sized(dump(doc))>16384:i=-1;raise Fault('output_bytes')
  return {'Ok':{'json':dump(doc),'operations':len(ops)}}
 except Fault as f:return {'Error':{'kind':f.kind,'operation':i,'step':f.step,'token':f.token}}
def op(a,p,v=None):return dict(op=a,path=p,**({} if a=='remove' else {'value':v}))
def main():
 import argparse
 p=argparse.ArgumentParser(description="Independent JSON Patch subset reference; does not execute Bind")
 p.add_argument("fixtures",nargs="+",type=Path)
 args=p.parse_args()
 total=0
 for path in args.fixtures:
  for row in json.loads(path.read_bytes()):
   result=apply(row["target_text"],row["patch_text"])
   assert result==row["expected"],(row["name"],result,row["expected"])
   total+=1
 print("Independent reference fixtures matched:",total)
if __name__=="__main__":main()
