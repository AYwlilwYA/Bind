import itertools,json,sys
from pathlib import Path
from importlib import import_module
p=Path(sys.argv[1]);sys.path.insert(0,str(p.resolve()))
from bind_checked_py import BindTrap
from report import report
def rows():
 # 7 operation kinds x empty/one/multi x negative/out-of-bounds/positive and extreme i64.
 for kind,mode,pos in itertools.product(range(7),range(3),(-4,-3,-2,-1,0,1,2,3)):
  yield {'kind':kind,'mode':mode,'units':2,'rate':3,'position':pos,'scale':1,'enabled':bool((mode+pos)%2)}
 for kind,pos in itertools.product(range(7),(-(1<<63),(1<<63)-1)):
  yield {'kind':kind,'mode':2,'units':1,'rate':2,'position':pos,'scale':1,'enabled':True}
 # Competing traps: list source before index computation. Also false short circuit.
 for kind,mode,units,rate,pos,scale,enabled in [(0,2,(1<<63)-1,2,-1,0,True),(0,2,2,3,-1,0,True),(0,0,(1<<63)-1,2,-1,0,True),(4,2,2,3,-1,0,True),(5,1,(1<<63)-1,1,-1,1,True),(5,2,1,2,3,1,True),(6,0,1,2,-4,1,False),(6,2,1,2,(1<<63)-1,1,False),(0,1,2,3,-3,2,True),(0,2,2,3,-3,-2,True),(4,2,2,3,-5,2,True),(6,2,1,2,-3,1,True)]:
  yield dict(zip(('kind','mode','units','rate','position','scale','enabled'),(kind,mode,units,rate,pos,scale,enabled)))
out=[]
for args in rows():
 try:r={'ok':True,'value':report(**args)}
 except IndexError:r={'ok':False,'code':'E_BOUNDS','host_exception':'IndexError'}
 except BindTrap as e:r={'ok':False,'code':e.code,'host_exception':'BindTrap'}
 out.append({'args':args,**r})
print(json.dumps(out,sort_keys=True))
