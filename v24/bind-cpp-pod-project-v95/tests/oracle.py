import sys,itertools,subprocess,json
orig,rev=sys.argv[1:]
rows=[]
for mode,a,b,c,rate,limit,active in itertools.product(range(3),[-2,0,3],[-1,2],[-3,1],[-2,2],[0,4],[False,True]):
 if (a+b+c+mode)%3==0 or mode==1 and active:
  args=[mode,a,b,c,rate,limit,int(active)]
  result=[]
  for exe in (orig,rev):
   p=subprocess.run([exe,*map(str,args)],capture_output=True,text=True,timeout=10);assert p.returncode==0 and not p.stderr,(args,p.stderr);result.append(int(p.stdout))
  assert result[0]==result[1],(args,result)
  rows.append(dict(ok=True,args={'p'+str(i):(bool(v)if i==6 else v)for i,v in enumerate(args)},value=result[0]))
print(json.dumps(rows,sort_keys=True))
