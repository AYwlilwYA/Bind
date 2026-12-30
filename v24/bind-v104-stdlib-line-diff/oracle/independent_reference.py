"""Independent shortest line insertion/deletion reference; does not execute Bind or touch files."""
def ok(v):return {'case':'Ok','value':v}
def err(k,i,a,l):return {'case':'Error','value':{'kind':k,'index':i,'actual':a,'limit':l}}
def validate(lines):
 if len(lines)>128:return err('line_count',0,len(lines),128)
 n=0
 for i,x in enumerate(lines):
  z=len(x.encode())
  if z>512:return err('line_bytes',i,z,512)
  n+=z
  if n>16384:return err('total_bytes',i,n,16384)
 return ok(None)
def edit(k,v):return {'case':k,'value':v}
def diff(old,new):
 for xs in (old,new):
  r=validate(xs)
  if r['case']=='Error':return r
 # Independent cost minimization (not the Bind LCS recurrence); deletion preferred in backward tie.
 m,n=len(old),len(new);cost=[[i+j for j in range(n+1)]for i in range(m+1)]
 for i in range(1,m+1):
  for j in range(1,n+1):
   cost[i][j]=cost[i-1][j-1] if old[i-1]==new[j-1] else 1+min(cost[i-1][j],cost[i][j-1])
 i,j=m,n;rev=[]
 while i or j:
  if i and j and old[i-1]==new[j-1]:
   rev.append(edit('Keep',old[i-1]));i-=1;j-=1
  elif i and (not j or cost[i-1][j]<=cost[i][j-1]):
   rev.append(edit('Delete',old[i-1]));i-=1
  else:
   rev.append(edit('Insert',new[j-1]));j-=1
 out=rev[::-1]
 assert sum(x['case']!='Keep'for x in out)==cost[m][n] and apply(old,out)==ok(new)
 return ok(out)
def apply(old,edits):
 z=validate(old)
 if z['case']=='Error':return z
 if len(edits)>256:return err('edit_count',0,len(edits),256)
 i=0;out=[]
 for e in edits:
  k,v=e['case'],e['value']
  if k in {'Keep','Delete'}:
   if i>=len(old):return err('old_exhausted',i,i,len(old))
   if old[i]!=v:return err('old_mismatch',i,i,len(old))
   i+=1
  if k in {'Keep','Insert'}:out.append(v)
 if i!=len(old):return err('old_remaining',i,len(old)-i,0)
 z=validate(out)
 return z if z['case']=='Error' else ok(out)
def review(old,new):
 r=diff(old.split('\n'),new.split('\n'))
 if r['case']=='Error':return r
 e=r['value'];a=apply(old.split('\n'),e)
 if a['case']=='Error':return a
 return ok({'edits':e,'kept':sum(x['case']=='Keep'for x in e),'deleted':sum(x['case']=='Delete'for x in e),'inserted':sum(x['case']=='Insert'for x in e),'reconstructed':'\n'.join(a['value'])})
