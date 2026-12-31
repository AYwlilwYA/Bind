import hashlib,json,random,pathlib
P=pathlib.Path('.');U={'kind':'int','bits':64,'signed':False};M=(1<<64)-1
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def r(n):return {'op':'ref','id':n}
def k(x):return {'op':'const_int','type':U,'bits_hex':f'{x:016x}'}
def b(op,x,y):return {'op':'bit_binary','operator':op,'args':[x,y]} if op=='xor' else {'op':'int_binary','operator':op,'overflow':'wrap','args':[x,y]}
a,b0,c,d,e,f,g,h=map(r,'abcdefgh')
expr=b('sub',b('add',b('xor',b('sub',b('add',b('mul',a,k(3)),b('mul',b0,k(5))),c),b('add',d,b('mul',e,k(7)))),b('mul',f,g)),h)
src={'schema':1,'entry':'mix8','defs':{'mix8':{'params':{x:U for x in 'abcdefgh'},'returns':U,'body':[{'op':'end','value':expr}]}}}
(P/'source.json').write_bytes(can(src))
# Frozen independent mathematical model: distinct asymmetrical cases, edge widths and random.
rows=[[0]*8,[M]*8,list(range(1,9)),list(range(8,0,-1))]
for j in range(8):
 for val in (1,M,1<<63,0x123456789abcdef0):
  z=[0]*8;z[j]=val;rows.append(z)
rng=random.Random(170145);rows += [[rng.getrandbits(64) for _ in range(8)]for _ in range(128)]
seen=set();rows=[x for x in rows if not(tuple(x) in seen or seen.add(tuple(x)))]
def oracle(z):
 a,b,c,d,e,f,g,h=z; left=(3*a+5*b-c)&M;right=(d+7*e)&M;return ((left^right)+f*g-h)&M
(P/'cases.json').write_bytes(can([{'args':[f'{v:016x}'for v in z],'expected':f'{oracle(z):016x}'}for z in rows]))
(P/'input.txt').write_text(''.join(' '.join(f'{x:016x}'for x in z)+'\n'for z in rows))
(P/'expected.txt').write_text(''.join(f'{oracle(z):016x}\n'for z in rows))
print('cases',len(rows))
