import itertools,json,sys
from pathlib import Path
p=Path(sys.argv[1]);sys.path.insert(0,str(p.resolve()))
from bind_checked_py import BindTrap
from report import report
def rows():
 for kind,mode,units,threshold,factor,denominator in itertools.product(range(3),range(3),(-3,0,3),(-1,1),(1,3),(0,2)):
  yield dict(zip(('kind','mode','units','threshold','factor','denominator','gate','item'),(kind,mode,units,threshold,factor,denominator,1,7)))
 for row in [(0,0,4,-2,2,0,0,7),(0,0,4,-2,2,0,1,7),(0,1,0,0,1,0,1,9),(0,1,2,0,1,0,1,9),(0,2,3,-3,1,0,1,9),(0,2,(1<<63)-1,0,2,1,1,3),(0,2,(1<<63)-1,(1<<63)-1,2,0,1,3),(0,1,-(1<<63),0,1,-1,1,3),(0,1,-(1<<63),-(1<<63),1,-1,1,3),(0,1,1,0,1,1,0,3),(1,2,1,1,1,0,0,3),(2,2,2,0,1,0,0,5),(2,2,2,-1,1,1,1,(1<<63)-1)]:
  yield dict(zip(('kind','mode','units','threshold','factor','denominator','gate','item'),row))
out=[]
for args in rows():
 try:r={'ok':True,'value':report(**args)}
 except BindTrap as e:r={'ok':False,'code':e.code,'host_exception':'BindTrap'}
 out.append({'args':args,**r})
print(json.dumps(out,sort_keys=True))
