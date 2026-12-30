"""Independent Python URL-safe base64 and hashlib reference. Not a Bind runtime."""
import pathlib,json,hashlib,base64,random
d=pathlib.Path(__file__).resolve().parent
enc=lambda b:base64.urlsafe_b64encode(b).decode('ascii').rstrip('=')
dec=lambda t:base64.b64decode(t+'='*((-len(t))%4),altchars=b'-_',validate=True)
v=lambda k,x:{'case':k,'value':x};ok=lambda x:v('Ok',x);err=lambda k,**kw:v('Error',v(k,kw))
def case(n,e,a,x):return {'id':n,'entry':e,'args':a,'expected':x}
def out(name,x):(d/'examples'/name).write_text(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n')
B='Bind.Binary.Base64URL@1::';T='Example.Base64URL.Transport@1::';A='Example.UrlContentID@1::'
r=random.Random(31737)
small=[b'',b'f',b'fo',b'foo',b'foob',b'fooba',b'foobar',bytes([251,255]),bytes([255,255,255]),'发票✓\0'.encode(),bytes(range(256)),bytes(r.randrange(256)for _ in range(1024))]
cs=[]
for i,b in enumerate(small):
 t=enc(b);assert dec(t)==b
 cs.extend([case('encode-'+str(i),B+'encode',{'bytes':list(b)},ok(t)),case('decode-'+str(i),B+'decode',{'value':t},ok(list(b)))])
cs.extend([
 case('bad-byte',B+'encode',{'bytes':[0,-1]},err('Byte',offset=1,value=-1)),
 case('encode-chunk-limit',B+'encode',{'bytes':[0]*1025},err('Limit',kind='chunk',actual=1025,limit=1024)),
 case('decode-chunk-limit',B+'decode',{'value':'A'*2049},err('Limit',kind='chunk',actual=2049,limit=2048)),
 case('padding',B+'decode',{'value':'Zg=='},err('Padding',offset=2)),
 case('standard-plus',B+'decode',{'value':'A+'},err('Alphabet',offset=1,value=43)),
 case('standard-slash',B+'decode',{'value':'/A'},err('Alphabet',offset=0,value=47)),
 case('space',B+'decode',{'value':'AA '},err('Alphabet',offset=2,value=32)),
 case('unicode-invalid',B+'decode',{'value':'é'},err('Alphabet',offset=0,value=195)),
 case('bad-length',B+'decode',{'value':'A'},err('Length',length=1)),
 case('tail2-bits',B+'decode',{'value':'AB'},err('NoncanonicalBits',offset=1)),
 case('tail3-bits',B+'decode',{'value':'AAB'},err('NoncanonicalBits',offset=2)),
 case('enc-feed',B+'encoder_feed',{'state':{'bytes':0,'tail':[]},'bytes':[0,1,2,3]},ok({'state':{'bytes':4,'tail':[3]},'output':enc(bytes([0,1,2]))})),
 case('enc-invalid-state',B+'encoder_feed',{'state':{'bytes':3,'tail':[1]},'bytes':[]},err('State',field='tail_length',value=1)),
 case('dec-feed',B+'decoder_feed',{'state':{'chars':0,'tail':[]},'value':'AAECa'},ok({'state':{'chars':5,'tail':[97]},'output':[0,1,2]})),
 case('dec-invalid-state',B+'decoder_feed',{'state':{'chars':1,'tail':[61]},'value':''},err('State',field='tail_value',value=61)),
 case('enc-finish',B+'encoder_finish',{'state':{'bytes':4,'tail':[3]}},ok(enc(bytes([3])))),
 case('dec-finish',B+'decoder_finish',{'state':{'chars':6,'tail':[90,103]}},ok([102])),
])
out('library-cases.json',cs)
# 4096 bytes transported in several independent exact splits.
b=bytes(r.randrange(256)for _ in range(4096));z=enc(b)
split=lambda x,n:[x[i:i+n]for i in range(0,len(x),n)]
tc=[case('transport-4k-encode',T+'encode_chunks',{'chunks':[[],*[list(x)for x in split(b,257)],[]]},ok(z)),case('transport-4k-decode',T+'decode_chunks',{'chunks':['',*split(z,511),'']},ok(list(b)))]
for k in (1,2,3,4,5,7,63):
 b2=b[:29];t=enc(b2);tc.extend([case('split-encode-'+str(k),T+'encode_chunks',{'chunks':[list(x)for x in split(b2,k)]},ok(t)),case('split-decode-'+str(k),T+'decode_chunks',{'chunks':split(t,k)},ok(list(b2)))])
tc.extend([case('stream-padded',T+'decode_chunks',{'chunks':['Z','g','==']},err('Padding',offset=2)),case('stream-noncanonical',T+'decode_chunks',{'chunks':['A','B']},err('NoncanonicalBits',offset=1)),case('stream-invalid-byte',T+'encode_chunks',{'chunks':[[1,2],[3,-1]]},err('Byte',offset=3,value=-1)),case('chunk-count',T+'encode_chunks',{'chunks':[[]]*65},err('Limit',kind='chunks',actual=65,limit=64))])
out('transport-cases.json',tc)
# Meaningful compact content identity for a 10KiB synthetic delivered object.
artifact=bytes(r.randrange(256)for _ in range(10240))
cid=lambda b:enc(hashlib.sha256(b).digest())
chunks=lambda b,n:[list(x)for x in split(b,n)]
ac=[case('artifact-10k-id',A+'content_id',{'chunks':chunks(artifact,1024)},ok({'bytes':len(artifact),'id':cid(artifact)})),case('artifact-10k-match',A+'verify_id',{'chunks':chunks(artifact,1024),'expected':cid(artifact)},ok({'bytes':len(artifact),'actual_id':cid(artifact),'matched':True}))]
for n,b2 in [('empty',b''),('manifest',b'{"name":"artifact","version":1}'),('binary',bytes(range(256)))]:
 ac.append(case(n+'-id',A+'content_id',{'chunks':chunks(b2,64)},ok({'bytes':len(b2),'id':cid(b2)})))
 ac.append(case(n+'-mismatch',A+'verify_id',{'chunks':chunks(b2,64),'expected':cid(b2+b'!')},ok({'bytes':len(b2),'actual_id':cid(b2),'matched':False})))
ac.extend([case('bad-id-alphabet',A+'verify_id',{'chunks':[],'expected':'+'},v('Error',v('Encoding',v('Alphabet',{'offset':0,'value':43})))),case('bad-id-length',A+'verify_id',{'chunks':[],'expected':'AA'},v('Error',v('DigestLength',1)))])
out('content-id-cases.json',ac);out('artifact-example.args.json',ac[1]['args']);out('artifact-example.expected.json',ac[1]['expected'])
