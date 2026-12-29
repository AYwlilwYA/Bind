import itertools,json,subprocess,sys
rows=list(itertools.product(range(3),range(2),(-3,0,2),(-2,3),(-1,3),(False,True)))
rows.extend([(0,1,(1<<63)-1,2,3,True),(1,0,(1<<63)-1,1,3,True),(2,1,-(1<<63),-1,3,True),(1,1,(1<<32),1,3,True),(0,0,-(1<<63),1,0,True),(2,0,-(1<<63),1,0,True),(0,1,2,3,-(1<<63),False),(1,0,0,(1<<63)-1,0,False),(2,1,(1<<63)-1,1,(1<<63)-1,True)])
data=''.join(' '.join(str(x).lower()for x in row)+'\n'for row in rows);out=[]
for path in sys.argv[1:]:
 p=subprocess.run(['/usr/bin/java','-cp',path,'Runner'],input=data,capture_output=True,text=True,check=True);assert not p.stderr,p.stderr
 a=[]
 for x in p.stdout.splitlines():
  k,v=x.split();assert k in ('V','E')
  a.append({'ok':True,'value':int(v)}if k=='V'else{'ok':False,'code':v})
 assert len(a)==len(rows);out.append(a)
assert all(x==out[0]for x in out)
print(json.dumps([{'args':{'p'+str(i):v for i,v in enumerate(row)},**r}for row,r in zip(rows,out[0])],sort_keys=True))
