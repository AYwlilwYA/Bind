"""Independent Python hashlib fixture generator; never a Bind runtime/provider."""
import hashlib,json,pathlib,random
d=pathlib.Path(__file__).resolve().parent
canon=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def out(n,x):(d/'examples'/n).write_bytes(canon(x)+b'\n')
def digest(b):return {'bytes':len(b),'sha256':list(hashlib.sha256(b).digest())}
def v(case,value):return {'case':case,'value':value}
ok=lambda x:v('Ok',x)
err=lambda k,**kw:v('Error',v(k,kw))
def case(id,entry,args,expected):return {'id':id,'entry':entry,'args':args,'expected':expected}
R=random.Random(82375)
E='Bind.Hash.SHA256@1::digest'
known=[(b'', 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'),(b'abc','ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'),(b'abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq','248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1')]
cases=[]
for i,(b,h)in enumerate(known):
 assert hashlib.sha256(b).hexdigest()==h;cases.append(case('known-'+str(i),E,{'bytes':list(b)},ok(digest(b))))
for n in (1,55,56,63,64,65,119,120,127,128,129,1024):
 b=bytes(R.randrange(256)for _ in range(n));cases.append(case('padding-'+str(n),E,{'bytes':list(b)},ok(digest(b))))
b='发票数据\x00✓'.encode();cases.append(case('unicode-bytes',E,{'bytes':list(b)},ok(digest(b))))
cases += [case('invalid-byte-negative',E,{'bytes':[0,-1]},err('Byte',offset=1,value=-1)),case('invalid-byte-256',E,{'bytes':[256]},err('Byte',offset=0,value=256)),case('chunk-too-large',E,{'bytes':[0]*1025},err('Limit',kind='chunk',actual=1025,limit=1024))]
# Fixed documented initial state used only to test structural rejection.
U='Bind.Hash.SHA256@1::update'
iv=[0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19]
s={'words':iv,'tail':[],'bytes':0}
for name,state,field,value in [('wrong-width',{**s,'words':iv[:-1]},'words_length',7),('negative-word',{**s,'words':[-1]+iv[1:]},'word',-1),('oversize-word',{**s,'words':[4294967296]+iv[1:]},'word',4294967296),('negative-count',{**s,'bytes':-1},'bytes',-1),('tail-length',{**s,'tail':[1]},'tail_length',1),('tail-invalid',{**s,'tail':[256],'bytes':1},'tail_byte',256),('oversize-state',{**s,'bytes':65537},'bytes',65537)]:
 cases.append(case(name,U,{'state':state,'bytes':[]},err('State',field=field,value=value)))
out('library-cases.json',cases)
# Realistic 10KiB generated binary delivered as deterministic chunks, per-file
# expected manifest derived independently before altering any chosen content.
M='Example.ArtifactIntegrity@1::verify_manifest';O='Example.ArtifactIntegrity@1::verify_one'
art=bytes(R.randrange(256)for _ in range(10240)); small=b'Bind package metadata\n'; empty=b''
cut=lambda b,n:[list(b[i:i+n])for i in range(0,len(b),n)]
def a(name,b,expected=None,chunk=1024):return {'name':name,'chunks':cut(b,chunk),'expected':digest(b)if expected is None else expected}
def rows(items):return ok([{'name':name,'result':result}for name,result in items])
matched=ok(v('Matched',None));same_size_bad=ok(v('Mismatch',{'size_equal':True,'digest_equal':False}));size_bad=ok(v('Mismatch',{'size_equal':False,'digest_equal':False}))
manifest=[a('release.bin',art),a('metadata.txt',small),a('empty.dat',empty)]
mc=[case('10k-release-batch',M,{'artifacts':manifest},rows([(x['name'],matched)for x in manifest]))]
changed=bytes([art[0]^1])+art[1:64]
mc.append(case('content-changed-same-size',M,{'artifacts':[a('changed.bin',changed,digest(art[:64]),chunk=7),a('truncated.txt',small[:-1],digest(small)),{'name':'malformed.bin','chunks':[[0,256]],'expected':digest(b'')}]},rows([('changed.bin',same_size_bad),('truncated.txt',size_bad),('malformed.bin',err('Byte',offset=1,value=256))])))
bad={'bytes':0,'sha256':[0]*31}
mc.append(case('bad-expected',M,{'artifacts':[{'name':'bad-expectation','chunks':[],'expected':bad}]},rows([('bad-expectation',err('Digest',field='digest_length',value=31))])))
for n in (1,63,64,65,127,1024):
 b=art[:33]if n==1 else art[:257];chunks=[[],*cut(b,n),[]]
 mc.append(case('split-'+str(n),O,{'chunks':chunks,'expected':digest(b)},matched))
mc.append(case('split-1-over-chunk-count',O,{'chunks':[[],*cut(art[:257],1),[]],'expected':digest(art[:257])},err('Limit',kind='chunks',actual=259,limit=64)))
out('manifest-cases.json',mc)
out('release-example.args.json',mc[0]['args']);out('release-example.expected.json',mc[0]['expected'])
# Include reproducible generation recipe for true 65536/65537 boundary (do
# not persist many repeated huge JSON arrays nor claim these ran yet).
out('boundary-plan.json',{'message_recipe':'bytes((i*73+19)%256 for i in range(n))','sizes':[65536,65537],'max_chunk_bytes':1024,'expected_65536':digest(bytes((i*73+19)%256 for i in range(65536))),'over_limit_error':err('Limit',kind='total',actual=65537,limit=65536),'note':'Generate true boundary input serially at first actual test; no preconstructed forged-state substitute. API update count boundary is across real successive calls, app max64 chunks separately.'})
