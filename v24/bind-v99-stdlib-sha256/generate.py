"""Generate ordinary Bind graph source only, not an execution provider."""
import json,pathlib
d=pathlib.Path(__file__).resolve().parent
R=lambda x:{'op':'ref','id':x};C=lambda x:{'op':'const','value':x};P=lambda n,*x:{'op':'prim','name':n,'args':list(x)}
B=lambda t,v:{'op':'bind','target':t,'value':v}
E=lambda x:{'op':'end','value':x}
A=lambda cond,*body,mode='once',otherwise=():{'op':'activate','cond':cond,'body':list(body),'else':list(otherwise),'mode':mode}
W=lambda cond,*body:A(cond,*body,mode='keep')
G=lambda x,k:P('get',x,k if isinstance(k,dict) else C(k))
L=lambda x:P('len',x)
rec=lambda **kw:{'op':'record','fields':kw}
V=lambda t,k,v:{'op':'variant','type':t,'case':k,'value':v}
def match(v,**cases):return {'op':'match','value':v,'cases':{k:{'bind':n,'body':b}for k,(n,b)in cases.items()}}
def bit(op,a,b):return {'op':'bit_binary','operator':op,'args':[a,b]}
def call(n,**kw):return {'op':'call','target':n,'args':[{'port':k,'value':v}for k,v in kw.items()]}
def ext(n,**kw):return {**call(n,**kw),'target':{'package':'Bind.Hash.SHA256','version':'1','def':n}}
def fun(params,returns,*body):return {'params':params,'returns':returns,'body':list(body)}
I='i64';T='text';BY={'list':I};ST={'record':{'words':BY,'tail':BY,'bytes':I}};DG={'record':{'bytes':I,'sha256':BY}}
ERR={'sum':{'Byte':{'record':{'offset':I,'value':I}},'State':{'record':{'field':T,'value':I}},'Limit':{'record':{'kind':T,'actual':I,'limit':I}},'Digest':{'record':{'field':T,'value':I}}}}
VR={'sum':{'Matched':'unit','Mismatch':{'record':{'size_equal':'bool','digest_equal':'bool'}}}}
res=lambda t:{'sum':{'Ok':t,'Error':ERR}}
ok=lambda t,v:E(V(res(t),'Ok',v))
err=lambda t,k,**kw:E(V(res(t),'Error',V(ERR,k,rec(**kw))))
relay=lambda t,v:E(V(res(t),'Error',v))
MAX=65536;CH=1024;MASK=4294967295;MOD=4294967296
IV=[0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19]
K=[0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2]
def add(*xs):
 z=xs[0]
 for x in xs[1:]:z=P('add',z,x)
 return z
def xor(*xs):
 z=xs[0]
 for x in xs[1:]:z=bit('xor',z,x)
 return z
def u32(x):return P('mod',x,C(MOD))
def shr(x,n):return P('div',x,C(1<<n))
def rotr(x,n):return add(shr(x,n),P('mul',P('mod',x,C(1<<n)),C(1<<(32-n))))
def out_range(x,hi):return P('or',P('lt',x,C(0)),P('gt',x,C(hi)))
def loop_inc(name):return B(name,add(R(name),C(1)))
def cmp(a,b):return P('eq',a,b)
def neq(a,b):return P('not',cmp(a,b))
def cat(a,b):return P('append',a,b)
F={}
for name,rots,shift in [('small0',(7,18),3),('small1',(17,19),10),('big0',(2,13,22),None),('big1',(6,11,25),None)]:
 values=[rotr(R('x'),n)for n in rots]
 if shift:values.append(shr(R('x'),shift))
 F[name]=fun({'x':I},I,E(xor(*values)))
F['choose']=fun({'e':I,'f':I,'g':I},I,E(xor(bit('and',R('e'),R('f')),bit('and',xor(R('e'),C(MASK)),R('g')))))
F['majority']=fun({'a':I,'b':I,'c':I},I,E(xor(bit('and',R('a'),R('b')),bit('and',R('a'),R('c')),bit('and',R('b'),R('c')))))
# Actual SHA-256 compression graph, only called with a checked full block.
load=add(*[P('mul',G(R('block'),add(P('mul',R('i'),C(4)),C(j))),C(1<<(8*(3-j))))for j in range(4)])
rounds=[B('j',C(0)),B('w',C([])),B('i',C(0)),
 W(P('lt',R('i'),C(16)),B('w',cat(R('w'),load)),loop_inc('i')),
 W(P('lt',R('i'),C(64)),B('w',cat(R('w'),u32(add(call('small1',x=G(R('w'),P('sub',R('i'),C(2)))),G(R('w'),P('sub',R('i'),C(7))),call('small0',x=G(R('w'),P('sub',R('i'),C(15)))),G(R('w'),P('sub',R('i'),C(16))))))),loop_inc('i')),
 B('k',C(K))]
rounds.extend(B(v,G(R('words'),i))for i,v in enumerate('abcdefgh'))
rounds.append(W(P('lt',R('j'),C(64)),
 B('t1',u32(add(R('h'),call('big1',x=R('e')),call('choose',e=R('e'),f=R('f'),g=R('g')),G(R('k'),R('j')),G(R('w'),R('j'))))),
 B('t2',u32(add(call('big0',x=R('a')),call('majority',a=R('a'),b=R('b'),c=R('c'))))),
 B('h',R('g')),B('g',R('f')),B('f',R('e')),B('e',u32(add(R('d'),R('t1')))),B('d',R('c')),B('c',R('b')),B('b',R('a')),B('a',u32(add(R('t1'),R('t2')))),loop_inc('j')))
rounds.append(B('out',C([])))
rounds.extend(B('out',cat(R('out'),u32(add(G(R('words'),i),R(v)))))for i,v in enumerate('abcdefgh'))
rounds.append(E(R('out')))
F['compress']=fun({'words':BY,'block':BY},BY,*rounds)
F['valid_state']=fun({'state':ST},res('unit'),
 B('words',G(R('state'),'words')),B('tail',G(R('state'),'tail')),B('n',G(R('state'),'bytes')),
 A(out_range(R('n'),MAX),err('unit','State',field=C('bytes'),value=R('n'))),
 A(neq(L(R('words')),C(8)),err('unit','State',field=C('words_length'),value=L(R('words')))),
 A(neq(L(R('tail')),P('mod',R('n'),C(64))),err('unit','State',field=C('tail_length'),value=L(R('tail')))),
 B('i',C(0)),W(P('lt',R('i'),C(8)),B('v',G(R('words'),R('i'))),A(out_range(R('v'),MASK),err('unit','State',field=C('word'),value=R('v'))),loop_inc('i')),
 B('i',C(0)),W(P('lt',R('i'),L(R('tail'))),B('v',G(R('tail'),R('i'))),A(out_range(R('v'),255),err('unit','State',field=C('tail_byte'),value=R('v'))),loop_inc('i')),ok('unit',C(None)))
F['start']=fun({},ST,E(rec(words=C(IV),tail=C([]),bytes=C(0))))
F['update']=fun({'state':ST,'bytes':BY},res(ST),
 match(call('valid_state',state=R('state')),Error=('error',[relay(ST,R('error'))]),Ok=('valid',[])),
 B('n',G(R('state'),'bytes')),B('size',L(R('bytes'))),
 A(P('gt',R('size'),C(CH)),err(ST,'Limit',kind=C('chunk'),actual=R('size'),limit=C(CH))),
 A(P('gt',add(R('size'),R('n')),C(MAX)),err(ST,'Limit',kind=C('total'),actual=add(R('size'),R('n')),limit=C(MAX))),
 B('i',C(0)),W(P('lt',R('i'),R('size')),B('v',G(R('bytes'),R('i'))),A(out_range(R('v'),255),err(ST,'Byte',offset=add(R('n'),R('i')),value=R('v'))),loop_inc('i')),
 B('words',G(R('state'),'words')),B('tail',G(R('state'),'tail')),B('i',C(0)),
 W(P('lt',R('i'),R('size')),B('tail',cat(R('tail'),G(R('bytes'),R('i')))),
 A(cmp(L(R('tail')),C(64)),B('words',call('compress',words=R('words'),block=R('tail'))),B('tail',C([]))),loop_inc('i')),
 ok(ST,rec(words=R('words'),tail=R('tail'),bytes=add(R('n'),R('size')))))
# pad to 56 mod 64, append big endian 64-bit bit length. n <=65536 so upper bytes zero.
pad=[B('tail',cat(G(R('state'),'tail'),C(128))),
 W(neq(P('mod',L(R('tail')),C(64)),C(56)),B('tail',cat(R('tail'),C(0)))),
 B('bits',P('mul',G(R('state'),'bytes'),C(8)))]
pad.extend(B('tail',cat(R('tail'),C(0)))for _ in range(5))
pad.extend(B('tail',cat(R('tail'),P('mod',shr(R('bits'),n),C(256))))for n in (16,8,0))
pad.extend([B('words',G(R('state'),'words')),B('i',C(0)),W(P('lt',R('i'),L(R('tail'))),B('block',C([])),B('j',C(0)),W(P('lt',R('j'),C(64)),B('block',cat(R('block'),G(R('tail'),add(R('i'),R('j'))))),loop_inc('j')),B('words',call('compress',words=R('words'),block=R('block'))),B('i',add(R('i'),C(64)))),B('out',C([])),B('i',C(0))])
pad.append(W(P('lt',R('i'),C(8)),B('v',G(R('words'),R('i'))),*[B('out',cat(R('out'),P('mod',shr(R('v'),n),C(256))))for n in (24,16,8,0)],loop_inc('i')))
F['finish']=fun({'state':ST},res(DG),match(call('valid_state',state=R('state')),Error=('error',[relay(DG,R('error'))]),Ok=('valid',[])),*pad,ok(DG,rec(bytes=G(R('state'),'bytes'),sha256=R('out'))))
F['digest']=fun({'bytes':BY},res(DG),match(call('update',state=call('start'),bytes=R('bytes')),Error=('error',[relay(DG,R('error'))]),Ok=('state',[E(call('finish',state=R('state')))])))
F['verify']=fun({'state':ST,'expected':DG},res(VR),
 B('len_expected',G(R('expected'),'bytes')),B('digest_expected',G(R('expected'),'sha256')),
 A(out_range(R('len_expected'),MAX),err(VR,'Digest',field=C('bytes'),value=R('len_expected'))),
 A(neq(L(R('digest_expected')),C(32)),err(VR,'Digest',field=C('digest_length'),value=L(R('digest_expected')))),
 B('i',C(0)),W(P('lt',R('i'),C(32)),B('v',G(R('digest_expected'),R('i'))),A(out_range(R('v'),255),err(VR,'Digest',field=C('digest_byte'),value=R('v'))),loop_inc('i')),
 match(call('finish',state=R('state')),Error=('error',[relay(VR,R('error'))]),Ok=('actual',[
 B('size_equal',cmp(G(R('actual'),'bytes'),R('len_expected'))),B('digest_equal',cmp(G(R('actual'),'sha256'),R('digest_expected'))),
 A(P('and',R('size_equal'),R('digest_equal')),ok(VR,V(VR,'Matched',C(None)))),
 ok(VR,V(VR,'Mismatch',rec(size_equal=R('size_equal'),digest_equal=R('digest_equal'))))])))
pkg={'id':'Bind.Hash.SHA256','version':'1','exports':['start','update','finish','digest','verify'],'modules':{'sha256':{'defs':F}}}
# A real bounded manifest batch; input bytes only, no path or implicit host I/O.
ART={'record':{'name':T,'chunks':{'list':BY},'expected':DG}}
ROW={'record':{'name':T,'result':res(VR)}}
def limit(t,kind,actual,cap):return err(t,'Limit',kind=C(kind),actual=actual,limit=C(cap))
OF={
 'verify_one':fun({'chunks':{'list':BY},'expected':DG},res(VR),
 A(P('gt',L(R('chunks')),C(64)),limit(VR,'chunks',L(R('chunks')),64)),
 B('state',ext('start')),B('i',C(0)),
 W(P('lt',R('i'),L(R('chunks'))),
 match(ext('update',state=R('state'),bytes=G(R('chunks'),R('i'))),Error=('error',[relay(VR,R('error'))]),Ok=('next_state',[B('state',R('next_state'))])),loop_inc('i')),
 E(ext('verify',state=R('state'),expected=R('expected')))),
 'verify_manifest':fun({'artifacts':{'list':ART}},res({'list':ROW}),
 A(P('gt',L(R('artifacts')),C(8)),limit({'list':ROW},'artifacts',L(R('artifacts')),8)),
 B('out',C([])),B('i',C(0)),
 W(P('lt',R('i'),L(R('artifacts'))),B('artifact',G(R('artifacts'),R('i'))),
 B('result',call('verify_one',chunks=G(R('artifact'),'chunks'),expected=G(R('artifact'),'expected'))),
 B('out',cat(R('out'),rec(name=G(R('artifact'),'name'),result=R('result')))),loop_inc('i')),
 ok({'list':ROW},R('out')))
}
app={'id':'Example.ArtifactIntegrity','version':'1','exports':['verify_manifest','verify_one'],'modules':{'manifest':{'defs':OF}}}
canon=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
(d/'library/Bind.Hash.SHA256@1.json').write_bytes(canon(pkg)+b'\n');(d/'examples/Example.ArtifactIntegrity@1.json').write_bytes(canon(app)+b'\n')
