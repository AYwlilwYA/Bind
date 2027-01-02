#!/usr/bin/env python3
"""Original Bind graph generator for bounded signed integer radix parsing."""
import argparse,hashlib,json,pathlib
C=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
RET={'sum':{'Error':{'record':{'kind':'text','index':'i64'}},'Ok':'i64'}}
LOW='0123456789abcdefghijklmnopqrstuvwxyz'; UP='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
MIN=-9223372036854775808
MAX=9223372036854775807
def c(x):return {'op':'const','value':x}
def r(x):return {'op':'ref','id':x}
def p(n,*a):return {'op':'prim','name':n,'args':list(a)}
def b(n,v):return {'op':'bind','target':n,'value':v}
def e(k,v):return {'op':'end','value':{'op':'variant','type':RET,'case':k,'value':v}}
def err(k,i):return e('Error',{'op':'record','fields':{'kind':c(k),'index':i}})
def a(cond,body,other=(),mode='once'):return {'op':'activate','cond':cond,'body':list(body),'else':list(other),'mode':mode}
def reject(cond,k,i):return a(cond,[err(k,i)])
t,rad,n,i,neg,first,lim,cut,acc,d,ch,found=map(r,('text','radix','n','i','neg','first','lim','cut','acc','d','ch','found'))
body=[
 reject(p('or',p('lt',rad,c(2)),p('gt',rad,c(36))),'InvalidRadix',c(-1)),
 b('n',p('len',t)),reject(p('gt',n,c(128)),'TextLimit',c(-1)),
 reject(p('eq',n,c(0)),'EmptyDigits',c(0)),
 b('first',p('slice',t,c(0),c(1))),b('neg',p('eq',first,c('-'))),b('i',c(0)),
 a(p('or',neg,p('eq',first,c('+'))),[b('i',c(1))]),
 reject(p('eq',n,i),'EmptyDigits',i),
 # A nonpositive accumulator can represent the entire signed domain.
 # Checked multiplication must not be attempted before testing its cutoff.
 b('lim',c(-MAX)),a(neg,[b('lim',c(MIN))]),b('cut',p('div',lim,rad)),b('acc',c(0)),
 a(p('lt',i,n),[
  b('ch',p('slice',t,i,p('add',i,c(1)))),b('d',c(0)),b('found',c(False)),
  a(p('and',p('lt',d,rad),p('not',found)),[
    a(p('or',p('eq',ch,p('slice',c(LOW),d,p('add',d,c(1)))),p('eq',ch,p('slice',c(UP),d,p('add',d,c(1))))),[b('found',c(True))],[b('d',p('add',d,c(1)))])
  ],mode='keep'),
  reject(p('not',found),'InvalidDigit',i),
  reject(p('lt',acc,cut),'Overflow',i),
  b('acc',p('mul',acc,rad)),
  reject(p('lt',acc,p('add',lim,d)),'Overflow',i),
  b('acc',p('sub',acc,d)),b('i',p('add',i,c(1)))
 ],mode='keep'),
 a(neg,[e('Ok',acc)]),e('Ok',p('sub',c(0),acc))]
source=C({'id':'Bind.Int.ParseRadix','version':'1','exports':['parse'],'modules':{'radix':{'defs':{'parse':{'params':{'text':'text','radix':'i64'},'returns':RET,'body':body}}}}})
if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('action',choices=['generate']);ap.parse_args();print(source.decode(),end='')
