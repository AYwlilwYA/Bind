#!/usr/bin/env python3
"""Original Bind 0.1 pure stable grouping of integer IDs."""
import argparse,json
C=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
L={'list':'i64'}; RET={'sum':{'Error':{'record':{'actual':'i64','limit':'i64'}},'Ok':{'record':{'values':L,'counts':L,'first_indices':L,'inverse':L}}}}
def c(x):return {'op':'const','value':x}
def r(x):return {'op':'ref','id':x}
def p(n,*a):return {'op':'prim','name':n,'args':list(a)}
def b(n,v):return {'op':'bind','target':n,'value':v}
def e(k,**fields):return {'op':'end','value':{'op':'variant','type':RET,'case':k,'value':{'op':'record','fields':fields}}}
def a(cond,body,other=(),mode='once'):return {'op':'activate','cond':cond,'body':list(body),'else':list(other),'mode':mode}
items,n,i,v,j,found,values,counts,first,inv=map(r,('items','n','i','v','j','found','values','counts','first','inv'))
body=[b('n',p('len',items)),a(p('gt',n,c(128)),[e('Error',actual=n,limit=c(128))]),
 b('values',c([])),b('counts',c([])),b('first',c([])),b('inv',c([])),b('i',c(0)),
 a(p('lt',i,n),[
  b('v',p('get',items,i)),b('j',c(0)),b('found',c(False)),
  a(p('and',p('lt',j,p('len',values)),p('not',found)),[
    a(p('eq',p('get',values,j),v),[b('found',c(True))],[b('j',p('add',j,c(1)))])
  ],mode='keep'),
  a(found,[b('counts',p('put',counts,j,p('add',p('get',counts,j),c(1))))],[
   b('values',p('append',values,v)),b('counts',p('append',counts,c(1))),b('first',p('append',first,i))
  ]),
  b('inv',p('append',inv,j)),b('i',p('add',i,c(1)))
 ],mode='keep'),
 e('Ok',values=values,counts=counts,first_indices=first,inverse=inv)]
source=C({'id':'Bind.Sequence.UniqueI64','version':'1','exports':['group_stable'],'modules':{'unique':{'defs':{'group_stable':{'params':{'items':L},'returns':RET,'body':body}}}}})
if __name__=='__main__':
 q=argparse.ArgumentParser(description=__doc__);q.add_argument('action',choices=['generate']);q.parse_args();print(source.decode(),end='')
