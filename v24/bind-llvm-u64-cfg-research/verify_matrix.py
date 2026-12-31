"""Independent oracle for the bounded own rolling-checksum test; no authority."""
import pathlib,struct,hashlib,json
M=(1<<64)-1;S=0xd00df00d11223344
rows=json.loads(pathlib.Path('expected.json').read_bytes());lookup={}
for row in rows:
    n,seed=row['n'],row['seed'];a=seed
    for i in range(n):a=(a*33+(i if i%2==0 else -i))&M
    status=int(a==M);ticks=12+24*((n+1)//2)+23*(n//2)-status;out=S if status else a+1
    assert row=={'n':n,'seed':seed,'status':status,'out':out,'ticks':ticks}
    fs=sorted(set([0,1,2,3,4,5,max(0,ticks//2),ticks-1,ticks,ticks+1,15000000]))
    lookup.update({(n,seed,f):(status if f>=ticks else 2,out if f>=ticks and status==0 else S,max(0,f-ticks)) for f in fs})
assert len(lookup)==120
for folder in (pathlib.Path('.'),pathlib.Path('gcc')):
    for level in ('O0','O1','O2','O3','Os'):
        raw=(folder/(level+'.raw')).read_bytes();assert len(raw)==len(lookup)*48
        seen=set()
        for n,seed,f,status,out,left in struct.iter_unpack('<QQQQQQ',raw):
            key=(n,seed,f);assert key not in seen and (status,out,left)==lookup[key];seen.add(key)
        assert seen==set(lookup)
        print(folder,level,'120 rows',hashlib.sha256(raw).hexdigest())
