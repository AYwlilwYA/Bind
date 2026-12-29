import json,itertools,subprocess,sys
from pathlib import Path
rows=list(itertools.product(range(3),range(3),(-3,0,2),(-2,3),(-1,3),(False,True)))
# Overflow in range-source computation and loop operation.
rows.extend([(0,2,(1<<63)-1,2,3,True),(1,2,(1<<63)-1,2,3,True),(2,2,(1<<63)-1,2,3,True),(1,2,(1<<62),1,0,True),(1,1,-(1<<63),1,0,False),(0,2,-(1<<63),1,0,True),(0,0,(1<<63)-1,2,3,True),(1,0,(1<<63)-1,2,3,True),(2,0,(1<<63)-1,2,3,True)])
data=json.dumps([[str(v)if type(v)is int else v for v in row]for row in rows])
out=[]
for n in sys.argv[1:]:
 p=subprocess.run(['node',str(Path(__file__).with_name('runner.mjs')),n],input=data,text=True,capture_output=True,check=True);assert not p.stderr,p.stderr
 x=json.loads(p.stdout);assert len(x)==len(rows)
 out.append(x)
assert all(y==out[0]for y in out)
print(json.dumps([{'args':dict(zip(('kind','mode','units','rate','limit','active'),row)),**({'ok':True,'value':int(v['value'])}if v['ok']else {'ok':False,'code':v['code']})}for row,v in zip(rows,out[0])],sort_keys=True))
