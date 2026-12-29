import sys,json,itertools
sys.path.insert(0,sys.argv[1]);from report import report
from bind_checked_py import BindTrap
rows=[]
def case(mode,selector,first,second,third,rate,enabled):
 args=dict(mode=mode,selector=selector,first=first,second=second,third=third,rate=rate,enabled=enabled)
 try:r=dict(ok=True,value=report(**args))
 except BindTrap as e:r=dict(ok=False,code=e.code)
 except KeyError:r=dict(ok=False,code='E_BOUNDS') # explicit boundary mapping for raw Python missing dict key, no in-language catch in this admitted scope
 rows.append(dict(args=args,**r))
for mode,selector,first,second,third,rate,enabled in itertools.product(range(7),range(4),[1,3],[2,-1],[4],[-1,0,2],[False,True]):
 if (first+selector+rate)%3==0 or (mode in (0,2) and first==1):case(mode,selector,first,second,third,rate,enabled)
for mode in range(7):
 for a,b,c,r in [(2**63-1,0,0,2),(-2**63,0,0,-1),(0,0,-2**63,-1),(2**63-1,1,1,1),(1,2**63-1,1,1),(1,1,1,0)]:
  case(mode,0,a,b,c,r,True)
print(json.dumps(rows,sort_keys=True))
