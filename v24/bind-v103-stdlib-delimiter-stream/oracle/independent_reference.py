"""Independent explicit framing oracle using Python bytes.find/endswith, no runtime provider."""
def ok(v):return {'case':'Ok','value':v}
def err(k,o,a,l):return {'case':'Error','value':{'kind':k,'offset':o,'actual':a,'limit':l}}
def start(delimiter,max_record):
 if not 1<=len(delimiter)<=8:return err('delimiter_length',0,len(delimiter),8)
 if not 0<=max_record<=1024:return err('record_limit',0,max_record,1024)
 for i,x in enumerate(delimiter):
  if not 0<=x<=255:return err('delimiter_byte',i,x,255)
 return ok({'delimiter':delimiter,'max_record':max_record,'total':0,'pending':[]})
def valid(state):
 d=state['delimiter'];m=state['max_record'];total=state['total'];p=state['pending'];x=start(d,m)
 if x['case']=='Error':return x
 if not 0<=total<=16384:return err('state_total',0,total,16384)
 bound=m+len(d)-1
 if len(p)>min(total,bound):return err('state_pending',total,len(p),min(total,bound))
 for i,v in enumerate(p):
  if not 0<=v<=255:return err('state_byte',i,v,255)
 if bytes(p).find(bytes(d))>=0:return err('state_delimiter',total,len(p),bound)
 return ok(None)
def feed(state,bytes):
 x=valid(state)
 if x['case']=='Error':return x
 import builtins
 d=builtins.bytes(state['delimiter']);m=state['max_record'];total=state['total'];p=builtins.bytes(state['pending']);bound=m+len(d)-1
 if len(bytes)>1024:return err('chunk_limit',total,len(bytes),1024)
 if total+len(bytes)>16384:return err('total_limit',total,total+len(bytes),16384)
 records=[]
 for i,v in enumerate(bytes):
  if not 0<=v<=255:return err('byte',total+i,v,255)
  p+=builtins.bytes([v])
  if p.endswith(d):
   n=len(p)-len(d)
   if n>m:return err('record_limit',total+i,n,m)
   records.append(list(p[:-len(d)]));p=b''
  if len(p)>bound:return err('record_limit',total+i,len(p)-len(d)+1,m)
 return ok({'state':{'delimiter':list(d),'max_record':m,'total':total+len(bytes),'pending':list(p)},'records':records})
def finish(state):
 x=valid(state)
 if x['case']=='Error':return x
 if state['pending']:return err('incomplete',state['total'],len(state['pending']),state['max_record'])
 return ok(None)
def decode_chunks(delimiter,max_record,chunks):
 x=start(delimiter,max_record)
 if x['case']=='Error':return x
 if len(chunks)>64:return err('chunks_limit',0,len(chunks),64)
 s=x['value'];out=[]
 for c in chunks:
  x=feed(s,c)
  if x['case']=='Error':return x
  s=x['value']['state'];out.extend(x['value']['records'])
 x=finish(s)
 return x if x['case']=='Error' else ok(out)
def decode(chunks):
 x=decode_chunks([255,0,255],3,chunks)
 if x['case']=='Error':return x
 out=[]
 for i,r in enumerate(x['value']):
  if len(r)!=3:return err('sample_length',i,len(r),3)
  if not 1<=r[0]<=254:return err('sample_sensor',i,r[0],254)
  out.append({'sensor':r[0],'reading':int.from_bytes(bytes(r[1:]),'big')})
 return ok(out)
