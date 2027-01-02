#!/usr/bin/env python3
"""Produce additive pure CSV batch library. No installation or authority."""
import json,pathlib,sys,hashlib
P=pathlib.Path
C=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
H=lambda b:hashlib.sha256(b).hexdigest()
def produce(stream):
    assert H(C(stream))=='4abac997f092441280ae0606636393ae13aff6f4589453923bc1cd5446deb981'
    defs=stream['modules']['stream']['defs']; assert defs['feed']['returns']==defs['finish']['returns']
    step=defs['feed']['returns']; original=step['sum']['Error']; rows=step['sum']['Ok']['record']['rows']
    error={'sum':{'ChunkCount':{'record':{'actual':'i64','limit':'i64'}},'TotalBytes':{'record':{'chunk':'i64','actual':'i64','limit':'i64'}},'Rows':{'record':{'chunk':'i64','actual':'i64','limit':'i64'}},'Stream':{'record':{'chunk':'i64','phase':'text','error':original}}}}
    result={'sum':{'Error':error,'Ok':rows}}
    def c(v):return {'op':'const','value':v}
    def r(n):return {'op':'ref','id':n}
    def p(n,*a):return {'op':'prim','name':n,'args':list(a)}
    def b(n,v):return {'op':'bind','target':n,'value':v}
    def rec(**fields):return {'op':'record','fields':fields}
    def end(v):return {'op':'end','value':v}
    def variant(tp,case,v):return {'op':'variant','type':tp,'case':case,'value':v}
    def guard(cond,body):return {'op':'activate','mode':'once','cond':cond,'body':body,'else':[]}
    def loop(cond,body):return {'op':'activate','mode':'keep','cond':cond,'body':body,'else':[]}
    def call(n,**args):return {'op':'call','target':{'package':'Bind.CSV.Stream.Portable','version':'1','def':n},'args':[{'port':k,'value':v}for k,v in args.items()]}
    def get(x,k):return p('get',r(x),c(k))
    def inc(n):return b(n,p('add',r(n),c(1)))
    def fail(kind,**v):return end(variant(result,'Error',variant(error,kind,rec(**v))))
    def match(v,phase):
        return {'op':'match','value':v,'cases':{
          'Error':{'bind':'problem','body':[fail('Stream',chunk=r('i'),phase=c(phase),error=r('problem'))]},
          'Ok':{'bind':'batch','body':[
          b('state',get('batch','state')),b('new',get('batch','rows')),
          b('nr',p('add',p('len',r('all')),p('len',r('new')))),
          guard(p('gt',r('nr'),c(1024)),[fail('Rows',chunk=r('i'),actual=r('nr'),limit=c(1024))]),
          b('j',c(0)),loop(p('lt',r('j'),p('len',r('new'))),[b('all',p('append',r('all'),p('get',r('new'),r('j')))),inc('j')])
          ]}}}
    body=[b('n',p('len',r('chunks'))),guard(p('gt',r('n'),c(128)),[fail('ChunkCount',actual=r('n'),limit=c(128))]),
      b('state',call('start')),b('all',{'op':'call','target':'empty_rows','args':[]}),b('total',c(0)),b('i',c(0)),
      loop(p('lt',r('i'),r('n')),[b('chunk',p('get',r('chunks'),r('i'))),b('size',p('len',r('chunk'))),
        # Cap checks happen before feeding this chunk. The input list length
        # is bounded by core transport, and previous total <=32768.
        b('total',p('add',r('total'),r('size'))),
        guard(p('gt',r('total'),c(32768)),[fail('TotalBytes',chunk=r('i'),actual=r('total'),limit=c(32768))]),
        match(call('feed',bytes=r('chunk'),state=r('state')),'feed'),inc('i')]),
      match(call('finish',state=r('state')),'finish'),end(variant(result,'Ok',r('all')))]
    lib={'id':'Bind.CSV.Batch.Portable','version':'1','exports':['parse'],'modules':{'batch':{'defs':{
         'empty_rows':{'params':{},'returns':rows,'body':[end(c([]))]},
         'parse':{'params':{'chunks':{'list':{'list':'i64'}}},'returns':result,'body':body}
    }}}}
    return C(lib)
if __name__=='__main__':
    assert len(sys.argv)==3
    out=P(sys.argv[2]);assert not out.exists()
    raw=produce(json.loads(P(sys.argv[1]).read_bytes()))
    with out.open('xb') as f:f.write(raw)
    print(H(raw),len(raw))
