"""Independent finite matrix oracle for the own fixture/caller; no compiler or authority."""
import pathlib,struct,hashlib
for level in ('O0','O1','O2','O3','Os'):
    raw=pathlib.Path(level+'.raw').read_bytes()
    if len(raw)!=256*9*40:raise ValueError('matrix byte count')
    for i,(x,f,s,o,r) in enumerate(struct.iter_unpack('<QQQQQ',raw)):
        assert x==i//9 and f==i%9
        charge=5 if x>=252 else 6
        expected=(1 if x>=252 else 0) if f>=charge else 2
        assert (s,o,r)==(expected,x+4 if expected==0 else 0xd00df00d11223344,max(f-charge,0))
    print(level,'2304 rows',hashlib.sha256(raw).hexdigest())
