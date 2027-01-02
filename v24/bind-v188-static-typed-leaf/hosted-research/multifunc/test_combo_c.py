"""Compare actual original GCC/UBSan C execution to the same independent 324-case oracle."""
import pathlib,sys,subprocess,random,json
P=pathlib.Path;U=P(sys.argv[1])
rng=random.Random(444);xs=[b'',b'\xff',b'\xff\xff',*(bytes((1,2,v))for v in range(256)),*[rng.randbytes(n)for n in range(65)]]
exp=''.join(str(0 if len(b)<3 else 3*b[2]+1)+'\n'for b in xs).encode()
inp=''.join(' '.join(map(str,[len(b),*b]))+'\n'for b in xs).encode()
for m in ('gcc','ubsan'):
 p=subprocess.run([str(U/m)],input=inp,capture_output=True,timeout=10);assert p.returncode==0 and not p.stderr and p.stdout==exp,(m,p.returncode,p.stderr)
print(json.dumps({'cases':len(xs),'actual_c_ubsan_calls':2*len(xs),'same_independent_oracle_as_source_ir':True},sort_keys=True))
