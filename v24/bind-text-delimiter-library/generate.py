#!/usr/bin/env python3
"""Generate original pure bounded literal text splitter graph on stdout."""
import json,sys
RET={'sum':{'Error':{'record':{'kind':'text','actual':'i64','limit':'i64','at':'i64'}},'Ok':{'list':'text'}}}
def c(x):return {'op':'const','value':x}
def r(x):return {'op':'ref','id':x}
def p(name,*args):return {'op':'prim','name':name,'args':list(args)}
def bind(name,value):return {'op':'bind','target':name,'value':value}
def activate(cond,yes,no=(),mode='once'):return {'op':'activate','mode':mode,'cond':cond,'body':list(yes),'else':list(no)}
def end(case,value):return {'op':'end','value':{'op':'variant','type':RET,'case':case,'value':value}}
def error(kind,actual,limit,at=c(-1)):
 return end('Error',{'op':'record','fields':{'kind':c(kind),'actual':actual,'limit':limit,'at':at}})
def reject(cond,kind,actual,limit,at=c(-1)):return activate(cond,[error(kind,actual,limit,at)])
text=r('text');delimiter=r('delimiter'); n=r('n');m=r('m');cap=r('max_fields'); i=r('i');cursor=r('cursor');out=r('out');next_fields=r('next_fields')
body=[
 bind('n',p('len',text)),bind('m',p('len',delimiter)),
 reject(p('gt',n,c(1024)),'TextLimit',n,c(1024)),
 reject(p('gt',m,c(128)),'DelimiterLimit',m,c(128)),
 reject(p('eq',m,c(0)),'EmptyDelimiter',m,c(1)),
 reject(p('lt',cap,c(1)),'InvalidFieldLimit',cap,c(1)),
 reject(p('gt',cap,c(1024)),'InvalidFieldLimit',cap,c(1024)),
 bind('i',c(0)),bind('cursor',c(0)),bind('out',c([])),
 activate(p('le',p('add',i,m),n),[
  activate(p('eq',p('slice',text,i,p('add',i,m)),delimiter),[
   # Each matched delimiter adds a completed field AND leaves a final field.
   bind('next_fields',p('add',p('len',out),c(2))),
   reject(p('gt',next_fields,cap),'FieldLimit',next_fields,cap,i),
   bind('out',p('append',out,p('slice',text,cursor,i))),
   bind('cursor',p('add',i,m)),bind('i',cursor),
  ],[bind('i',p('add',i,c(1)))])
 ],mode='keep'),
 end('Ok',p('append',out,p('slice',text,cursor,n)))
]
library={'id':'Bind.Text.Delimiter','version':'1','exports':['split'],'modules':{'delimiter':{'defs':{'split':{'params':{'text':'text','delimiter':'text','max_fields':'i64'},'returns':RET,'body':body}}}}}
sys.stdout.buffer.write(json.dumps(library,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode())
