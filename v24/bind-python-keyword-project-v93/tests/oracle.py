import sys,json,itertools
sys.path.insert(0,sys.argv[1])
from report import report
from bind_checked_py import BindTrap
rows=[]
def case(mode,units,extra,returns,rate,index,priority):
 args=dict(mode=mode,units=units,extra=extra,returns=returns,rate=rate,index=index,priority=priority)
 try:r=dict(ok=True,value=report(**args))
 except BindTrap as e:r=dict(ok=False,code=e.code)
 rows.append(dict(args=args,**r))
for mode in range(5):
 for units,extra,returns,rate,idx,priority in itertools.product([0,2],[-1,3],[-2,0],[-3,0,2],[-1,1],[False,True]):
  if len(rows)%2==0 or units==2: # intentionally varied, deterministically bounded
   case(mode,units,extra,returns,rate,idx,priority)
for mode in range(5):
 for a,b,c,r,i,p in [(2**63-1,1,0,1,3,True),(-2**63,0,0,-1,0,False),(0,2**63-1,0,0,2,True),(1,1,1,2**63-1,3,False),(4,3,-2,0,-1,True)]:
  case(mode,a,b,c,r,i,p)
print(json.dumps(rows,sort_keys=True))
