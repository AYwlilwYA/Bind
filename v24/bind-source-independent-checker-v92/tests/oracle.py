"""Independent finite business oracle, no Bind or generated source imports."""
import itertools,json
M=(1<<63)-1;m=-(1<<63)
class Trap(Exception):pass
def checked(x):
 if not m<=x<=M:raise Trap('E_OVERFLOW')
 return x
def add(a,b):return checked(a+b)
def sub(a,b):return checked(a-b)
def mul(a,b):return checked(a*b)
def trunc(a,b):
 if b==0:raise Trap('E_DIV_ZERO')
 return (-1 if (a<0)!=(b<0)else 1)*(abs(a)//abs(b))
def div(a,b):return checked(trunc(a,b))
def mod(a,b):return checked(a-trunc(a,b)*b)
def triangle(n):return sum(range(1,max(n,0)+1))
def eligible(q,unit,priority):return q>0 and (unit>=0 or priority)
def risk(q,cap):return q>cap
def check_div_if(enabled,n,d):return enabled and div(n,d)>0
def quote(q,unit,divisor,priority):
 raw=mul(q,unit);net=sub(raw,3)if q>=6 else raw;tax=div(net,divisor);fee=add(q,5)if priority else q
 return sub(add(net,tax),fee)
def report(mode,q,unit,divisor,priority):
 if mode==-1:
  fee=div(q,divisor);net=add(unit,1);return sub(net,fee)
 if mode==-2:
  net=add(unit,1);fee=div(q,divisor);return sub(net,fee)
 if mode==-3:
  alt=div(q,divisor);return 7 if priority else alt
 if mode==-4:return int(check_div_if(priority,q,divisor))
 if mode==-5:return mod(q,divisor)
 if mode==-6:return int(risk(q,unit))
 if not eligible(q,unit,priority):return 0
 return add(quote(q,unit,divisor,priority),triangle(min(q,10)))
spec={'report':('Biz.Report@1::report',report),'quote':('Biz.Price@1::quote',quote),'eligible':('Biz.Policy@1::eligible',eligible),'triangle':('Biz.Math@1::triangle',triangle),'risk':('Biz.Policy@1::risk',risk),'checkDivide':('Biz.Policy@1::check_div_if',check_div_if)}
# Explicit external Java stable ABI order independently asserted against manifest.
orders={'report':['divisor','mode','priority','q','unit'],'quote':['divisor','priority','q','unit'],'eligible':['priority','q','unit'],'triangle':['n'],'risk':['cap','q'],'checkDivide':['d','enabled','n']}
cases=[]
def case(alias,**a):
 f,fn=spec[alias];row={'id':str(len(cases)),'alias':alias,'entry':f,'args':a}
 try:row.update(ok=True,value=fn(**a))
 except Trap as e:row.update(ok=False,code=str(e))
 cases.append(row)
for q,unit,d,priority in itertools.product([0,1,6,12],[-1,0,7],[1,3],[False,True]):case('report',mode=0,q=q,unit=unit,divisor=d,priority=priority)
for mode,(q,unit,d,priority) in itertools.product([-1,-2,-3,-4,-5,-6],[(2,M,0,True),(2,M,1,False),(2,4,0,False),(2,4,1,True),(m,4,-1,True),(M,4,3,True)]):case('report',mode=mode,q=q,unit=unit,divisor=d,priority=priority)
for q,unit,d,p in itertools.product([0,2,8],[-2,7],[-3,1],[False,True]):case('quote',q=q,unit=unit,divisor=d,priority=p)
for q,unit,d,p in [(M,2,1,False),(M,0,1,True),(3,7,0,False),(2,m,1,False),(m,1,-1,False)]:case('quote',q=q,unit=unit,divisor=d,priority=p)
for q,u,p in itertools.product([-1,0,5],[-1,0,4],[False,True]):case('eligible',q=q,unit=u,priority=p)
for n in [-10,0,1,2,5,10,100,1000]:case('triangle',n=n)
for q,c in itertools.product([-1,0,5],[-2,0,4]):case('risk',q=q,cap=c)
for n,d,b in itertools.product([m,0,2],[-1,0,2],[False,True]):case('checkDivide',n=n,d=d,enabled=b)
print(json.dumps(cases,sort_keys=True))
