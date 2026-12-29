import itertools,json,subprocess,sys
rows=list(itertools.product((-3,2),(0,3),(-1,4),(-2,3),(0,3),(False,True))) # 64 actual combinations
# plus all-value equality, nested negative branch and differing ordering
rows.extend([(2,2,2,0,2,False),(3,-2,1,0,3,True),(0,0,0,1,1,True),(3,0,-2,-7,-1,False)])
data=''.join(' '.join(str(int(x))for x in row)+'\n'for row in rows)
oracle=[]
for n in sys.argv[1:]:
 p=subprocess.run([n],input=data,text=True,capture_output=True,check=True)
 assert not p.stderr,p.stderr
 values=list(map(int,p.stdout.split()));assert len(values)==len(rows)
 oracle.append(values)
assert all(y==oracle[0]for y in oracle)
print(json.dumps([{'args':{'p'+str(i):v for i,v in enumerate(row)},'ok':True,'value':value}for row,value in zip(rows,oracle[0])]))
