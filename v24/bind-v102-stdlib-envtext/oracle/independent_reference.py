"""Independent bytes/regex implementation of the explicit literal subset; no dotenv or shell execution."""
import re
def ok(v):return {'case':'Ok','value':v}
def err(k,l,c):return {'case':'Error','value':{'kind':k,'line':l,'column':c}}
def parse(text):
 b=text.encode()
 if len(b)>16384:return err('input_limit',1,1)
 rows=[]; seen=set(); lines=[]; i=0; n=1; start=0
 while i<len(b):
  if b[i]==13:
   if i+1>=len(b) or b[i+1]!=10:return err('line_end',n,i-start+1)
   line=b[start:i];i+=1
  elif b[i]==10:line=b[start:i]
  else:
   if i-start>=2048:return err('line_limit',n,2049)
   i+=1;continue
  result=line_parse(line,n,rows,seen)
  if result:return result
  i+=1;n+=1;start=i
 result=line_parse(b[start:],n,rows,seen)
 return result or ok(rows)
def line_parse(line,n,rows,seen):
 if not line or line.startswith(b'#'):return
 key,sep,val=line.partition(b'=')
 for i,c in enumerate(key):
  if not re.fullmatch(b'[A-Z_]' if i==0 else b'[A-Z_0-9]',bytes([c])):return err('key',n,i+1)
  if i>=64:return err('key_limit',n,i+1)
 if not sep:return err('separator',n,len(line)+1)
 if not key:return err('key',n,1)
 for i,c in enumerate(val,len(key)+2):
  if c<32 or c==127 or c in b'\"\'$`\\':return err('value_character',n,i)
 name=key.decode()
 if name in seen:return err('duplicate',n,1)
 if len(rows)>=128:return err('entries_limit',n,1)
 seen.add(name);rows.append({'key':name,'value':val.decode(),'line':n})
def settings(text):
 x=parse(text)
 if x['case']=='Error':return x
 for r in x['value']:
  if r['key'] not in {'HOST','PORT','WORKERS'}:return err('unknown_key',r['line'],1)
 kv={r['key']:r['value'] for r in x['value']}
 host=kv.get('HOST','localhost')
 if not 1<=len(host)<=255:return err('HOST',0,0)
 out={'host':host}
 for key,default,maxn in [('PORT','8080',65535),('WORKERS','4',256)]:
  v=kv.get(key,default)
  if not re.fullmatch('[0-9]{1,5}',v) or not 1<=int(v)<=maxn:return err(key,0,0)
  out[key.lower()]=int(v)
 return ok(out)
