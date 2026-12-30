"""Independent Python CSV named projection reference, no Bind execution."""
import csv,io,re
def v(k,x):return {'case':k,'value':x}
def shape(kind,row=-1,column=-1,name='',expected=-1,actual=-1):return v('Error',v('Shape',dict(kind=kind,row=row,column=column,name=name,expected=expected,actual=actual)))
def syntax(kind,**payload):return v('Error',v('Syntax',v(kind,payload)))
def invalid_bytes(kind,**payload):return v('Error',v('Syntax',v('InvalidBytes',v(kind,payload))))
def project(bytes,columns):
 if len(bytes)>16384:return shape('bytes',expected=16384,actual=len(bytes))
 if not 1<=len(columns)<=32:return shape('columns',expected=32,actual=len(columns))
 for i,b in enumerate(bytes):
  if not 0<=b<=255:return invalid_bytes('ByteOutOfRange',offset=i,value=b)
 raw=__builtins__['bytes'](bytes) if isinstance(__builtins__,dict)else __builtins__.bytes(bytes)
 try:text=raw.decode('utf8')
 except UnicodeDecodeError as e:return invalid_bytes('InvalidUtf8',offset=e.start)
 # Validate bounded literal RFC4180-like lexical control independently of Python csv.
 # Each token consumes raw bytes; quote syntax offsets are byte offsets.
 start=3 if raw.startswith(b'\xef\xbb\xbf')else 0
 if start:text=text[1:] # exactly one leading UTF-8 BOM, preserve raw offset in lexical errors
 state='start';i=start;opening=-1
 while i<len(raw):
  b=raw[i]
  if b==0:return syntax('NulByte',offset=i)
  if state=='quoted':
   if b==34:state='after'
  elif state=='after' and b==34:state='quoted'
  elif b==44:state='start'
  elif b in (10,13):
   if b==13:
    if i+1>=len(raw)or raw[i+1]!=10:return syntax('BareCR',offset=i)
    i+=1
   state='start'
  elif b==34:
   if state!='start':return syntax('UnexpectedQuote',offset=i)
   state='quoted';opening=i
  elif state=='after':return syntax('AfterQuote',offset=i)
  else:state='plain'
  i+=1
 if state=='quoted':return syntax('UnterminatedQuote',offset=len(raw),opening=opening)
 table=[r if r else [''] for r in csv.reader(io.StringIO(text,newline=''),strict=True)]
 if not table:return shape('missing_header')
 header=table[0];width=len(header)
 if not 1<=width<=64:return shape('header_width',row=0,expected=64,actual=width)
 if len(table)-1>512:return shape('row_count',expected=512,actual=len(table)-1)
 seen=set()
 for i,n in enumerate(header):
  if n=='':return shape('empty_header',row=0,column=i)
  if n in seen:return shape('duplicate_header',row=0,column=i,name=n)
  seen.add(n)
 seen=set();indices=[]
 for i,n in enumerate(columns):
  if n=='':return shape('empty_column',column=i)
  if n in seen:return shape('duplicate_column',column=i,name=n)
  seen.add(n)
  if n not in header:return shape('missing_column',column=i,name=n)
  indices.append(header.index(n))
 out=[]
 for i,row in enumerate(table[1:],1):
  if len(row)!=width:return shape('row_width',row=i,expected=width,actual=len(row))
  out.append([row[j]for j in indices])
 return v('Ok',dict(header=columns,rows=out))
def decode(bytes):
 r=project(bytes,['sku','quantity','active','note'])
 if r['case']=='Error':return r
 out=[]
 for i,(sku,q,active,note)in enumerate(r['value']['rows'],1):
  if not sku:return shape('empty_sku',row=i,name='sku')
  if not re.fullmatch('0|-?[1-9][0-9]*',q):return shape('quantity',row=i,name='quantity')
  q=int(q)
  if not -(2**63)<=q<2**63:return shape('quantity',row=i,name='quantity')
  if active not in ('true','false'):return shape('active',row=i,name='active')
  out.append(dict(sku=sku,quantity=q,active=active=='true',note=note))
 return v('Ok',out)
