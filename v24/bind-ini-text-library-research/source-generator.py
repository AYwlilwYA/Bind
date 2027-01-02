#!/usr/bin/env python3
"""Generate bounded strict sectioned INI pure Bind graph; no filesystem runtime."""
import pathlib,json,hashlib,sys
P=pathlib.Path
C=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
BY={'list':'i64'}; KV={'map':'text'}; CFG={'map':KV}
ERR={'record':{'kind':'text','line':'i64','column':'i64'}}
RET={'sum':{'Ok':CFG,'Error':ERR}}
STATE={'record':{'sections':CFG,'section':'text'}}
STEP={'sum':{'Ok':STATE,'Error':ERR}}
OPT={'sum':{'Some':'text','None':'unit'}}
RANGE={'record':{'lo':'i64','hi':'i64'}}
def c(v):return {'op':'const','value':v}
def r(n):return {'op':'ref','id':n}
def p(n,*a):return {'op':'prim','name':n,'args':list(a)}
def b(n,v):return {'op':'bind','target':n,'value':v}
def rec(**fields):return {'op':'record','fields':fields}
def empty(t):return {'op':'record','fields':{},'type':t}
def end(v):return {'op':'end','value':v}
def variant(tp,case,v):return {'op':'variant','type':tp,'case':case,'value':v}
def guard(cond,body,other=None):return {'op':'activate','mode':'once','cond':cond,'body':body,'else':other or []}
def loop(cond,body):return {'op':'activate','mode':'keep','cond':cond,'body':body,'else':[]}
def call(name,**args):return {'op':'call','target':name,'args':[{'port':k,'value':v}for k,v in args.items()]}
def match(value,okname,okbody,errbody,errname='problem'):return {'op':'match','value':value,'cases':{'Error':{'bind':errname,'body':errbody},'Ok':{'bind':okname,'body':okbody}}}
def inc(n):return b(n,p('add',r(n),c(1)))
def dec(n):return b(n,p('sub',r(n),c(1)))
def get(n,i):return p('get',r(n),i)
def eq(a,b):return p('eq',a,b)
def lt(a,b):return p('lt',a,b)
def gt(a,b):return p('gt',a,b)
def either(*xs):
 if len(xs)==1:return xs[0]
 return p('or',xs[0],either(*xs[1:]))
def both(*xs):
 if len(xs)==1:return xs[0]
 return p('and',xs[0],both(*xs[1:]))
def ws(v):return either(eq(v,c(32)),eq(v,c(9)))
def add(a,b):return p('add',a,b)
def sub(a,b):return p('sub',a,b)
def bad(tp,k,line,col):return end(variant(tp,'Error',rec(kind=c(k),line=line,column=col)))
def perr(k,col=c(1)):return bad(STEP,k,r('number'),col)
def okstate():return end(variant(STEP,'Ok',rec(sections=r('sections'),section=r('section'))))
def span(lo,hi):return p('bytes_text',p('slice',r('raw'),lo,hi))
def isrange(x,l,h):return both(p('ge',x,c(l)),p('le',x,c(h)))
# Trim byte endpoints only; no invalid UTF-8 splits of non-ASCII data.
trim=[
 b('a',r('lo')),b('z',r('hi')),b('go',c(True)),
 loop(both(lt(r('a'),r('z')),r('go')),[guard(ws(get('raw',r('a'))),[inc('a')],[b('go',c(False))])]),
 b('go',c(True)),
 loop(both(lt(r('a'),r('z')),r('go')),[guard(ws(get('raw',sub(r('z'),c(1)))),[dec('z')],[b('go',c(False))])]),
 end(rec(lo=r('a'),hi=r('z')))]
# Explicit ASCII identifier grammar; first char can also be digit.
name=[
 guard(either(eq(p('len',r('bytes')),c(0)),gt(p('len',r('bytes')),c(64))),[end(c(False))]),
 b('i',c(0)),loop(lt(r('i'),p('len',r('bytes'))),[
 b('v',get('bytes',r('i'))),guard(p('not',either(isrange(r('v'),65,90),isrange(r('v'),97,122),isrange(r('v'),48,57),eq(r('v'),c(45)),eq(r('v'),c(95)),eq(r('v'),c(46)))),[end(c(False))]),inc('i')]),end(c(True))]
consume=[
 b('sections',p('get',r('state'),c('sections'))),b('section',p('get',r('state'),c('section'))),
 guard(gt(p('len',r('raw')),c(1024)),[perr('line_limit')]),
 b('i',c(0)),loop(lt(r('i'),p('len',r('raw'))),[
 b('v',get('raw',r('i'))),guard(either(both(lt(r('v'),c(32)),p('ne',r('v'),c(9))),eq(r('v'),c(127))),[perr('control_character',add(r('i'),c(1)))]),inc('i')]),
 b('bounds',call('trim',raw=r('raw'),lo=c(0),hi=p('len',r('raw')))),
 b('lo',p('get',r('bounds'),c('lo'))),b('hi',p('get',r('bounds'),c('hi'))),
 guard(eq(r('lo'),r('hi')),[okstate()]),
 b('first',get('raw',r('lo'))),
 guard(either(eq(r('first'),c(35)),eq(r('first'),c(59))),[okstate()]),
 guard(gt(r('lo'),c(0)),[perr('indentation')]),
 guard(eq(r('first'),c(91)),[
 guard(p('ne',get('raw',sub(r('hi'),c(1))),c(93)),[perr('section_syntax')]),
 guard(lt(r('hi'),c(2)),[perr('section_syntax')]),
 b('idbytes',p('slice',r('raw'),c(1),sub(r('hi'),c(1)))),
 guard(p('not',call('name',bytes=r('idbytes'))),[perr('section_name',c(2))]),
 b('label',p('bytes_text',r('idbytes'))),
 guard(eq(r('label'),c('DEFAULT')),[perr('reserved_section',c(2))]),
 guard(p('has',r('sections'),r('label')),[perr('duplicate_section',c(2))]),
 guard(p('ge',p('len',r('sections')),c(64)),[perr('section_limit')]),
 b('sections',p('put',r('sections'),r('label'),empty(KV))),b('section',r('label')),okstate()
 ]),
 guard(eq(r('section'),c('')),[perr('missing_section')]),
 b('eqpos',c(0)),b('found',c(False)),
 loop(both(lt(r('eqpos'),r('hi')),p('not',r('found'))),[
 guard(eq(get('raw',r('eqpos')),c(61)),[b('found',c(True))],[inc('eqpos')])]),
 guard(p('not',r('found')),[perr('expected_equals')]),
 b('kb',call('trim',raw=r('raw'),lo=c(0),hi=r('eqpos'))),
 b('keybytes',p('slice',r('raw'),p('get',r('kb'),c('lo')),p('get',r('kb'),c('hi')))),
 guard(p('not',call('name',bytes=r('keybytes'))),[perr('key_name')]),
 b('key',p('bytes_text',r('keybytes'))),
 b('options',p('get',r('sections'),r('section'))),
 guard(p('has',r('options'),r('key')),[perr('duplicate_key')]),
 b('vb',call('trim',raw=r('raw'),lo=add(r('eqpos'),c(1)),hi=r('hi'))),
 b('value',span(p('get',r('vb'),c('lo')),p('get',r('vb'),c('hi')))),
 b('sections',p('put',r('sections'),r('section'),p('put',r('options'),r('key'),r('value')))),okstate()
]
parse=[
 b('raw',p('text_bytes',r('text'))),b('n',p('len',r('raw'))),
 guard(gt(r('n'),c(16384)),[bad(RET,'input_limit',c(1),c(1))]),
 guard(p('ge',r('n'),c(3)),[
 guard(both(eq(get('raw',c(0)),c(239)),eq(get('raw',c(1)),c(187)),eq(get('raw',c(2)),c(191))),[bad(RET,'utf8_bom',c(1),c(1))])]),
 b('state',rec(sections=empty(CFG),section=c(''))),
 b('i',c(0)),b('start',c(0)),b('number',c(1)),
 loop(lt(r('i'),r('n')),[
 b('byte',get('raw',r('i'))),
 guard(eq(r('byte'),c(13)),[
 guard(p('ge',add(r('i'),c(1)),r('n')),[bad(RET,'bare_cr',r('number'),add(sub(r('i'),r('start')),c(1)))]),
 guard(p('ne',get('raw',add(r('i'),c(1))),c(10)),[bad(RET,'bare_cr',r('number'),add(sub(r('i'),r('start')),c(1)))])
 ]),
 guard(eq(r('byte'),c(10)),[
 guard(gt(r('number'),c(512)),[bad(RET,'line_count',r('number'),c(1))]),
 b('stop',r('i')),
 guard(gt(r('i'),r('start')),[guard(eq(get('raw',sub(r('i'),c(1))),c(13)),[dec('stop')])]),
 match(call('consume',raw=p('slice',r('raw'),r('start'),r('stop')),number=r('number'),state=r('state')),'next',[b('state',r('next'))],[end(variant(RET,'Error',r('problem')))]),
 b('start',add(r('i'),c(1))),inc('number')
 ]),inc('i')]),
 guard(lt(r('start'),r('n')),[
 guard(gt(r('number'),c(512)),[bad(RET,'line_count',r('number'),c(1))]),
 match(call('consume',raw=p('slice',r('raw'),r('start'),r('n')),number=r('number'),state=r('state')),'last',[b('state',r('last'))],[end(variant(RET,'Error',r('problem')))])
 ]),
 end(variant(RET,'Ok',p('get',r('state'),c('sections'))))]
lookup=[guard(p('has',r('sections'),r('section')),[
 b('options',get('sections',r('section'))),guard(p('has',r('options'),r('key')),[end(variant(OPT,'Some',get('options',r('key'))))])]),end(variant(OPT,'None',c(None)))]
def defn(params,ret,body):return {'params':params,'returns':ret,'body':body}
lib={'id':'Bind.Config.IniText','version':'1','exports':['parse','get'],'modules':{'ini':{'defs':{
 'trim':defn({'raw':BY,'lo':'i64','hi':'i64'},RANGE,trim),
 'name':defn({'bytes':BY},'bool',name),
 'consume':defn({'raw':BY,'number':'i64','state':STATE},STEP,consume),
 'parse':defn({'text':'text'},RET,parse),
 'get':defn({'sections':CFG,'section':'text','key':'text'},OPT,lookup)}}}}
if __name__=='__main__':
 d=P(sys.argv[1]).absolute();assert d.parent.resolve()==d.parent and not d.exists();d.mkdir(mode=0o700);(d/'library').mkdir()
 q=d/'library/Bind.Config.IniText@1.json';q.write_bytes(C(lib));print(hashlib.sha256(q.read_bytes()).hexdigest(),q.stat().st_size)
