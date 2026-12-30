import itertools,json,subprocess,sys
rows=list(itertools.product((-1,0,1,2,5,8),(-4,0,3,25),(-3,0,7),(-2,0,1,5)))
data=''.join(' '.join(map(str,r))+'\n' for r in rows)
out=[]
for path in sys.argv[1:]:
 p=subprocess.run([path],input=data,text=True,capture_output=True,check=True)
 assert not p.stderr,p.stderr
 out.append([int(x)for x in p.stdout.splitlines()])
assert all(a==out[0] for a in out)and len(out[0])==len(rows)
print(json.dumps([{'args':{'p'+str(i):v for i,v in enumerate(row)},'ok':True,'value':x} for row,x in zip(rows,out[0])],sort_keys=True))
