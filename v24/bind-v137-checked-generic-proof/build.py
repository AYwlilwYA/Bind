"""Reproduce only the small static proof wrapper using exact prebuilt loader."""
import hashlib,os,pathlib,subprocess,sys,shutil
if len(sys.argv)!=5:raise SystemExit('usage: build.py INCLUDE_DIR EXACT_V37_LOADER_OBJECT EXACT_V33_SHARED_DIR NEW_BUILD_DIR')
I,L,J,D=map(lambda x:pathlib.Path(x).resolve(),sys.argv[1:])
HERE=pathlib.Path(__file__).resolve().parent
def h(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
pins={L:'7ee022ea10d5c17fea6b8e3831bf37b0ca091ce8037c31118f69d85f17179b47',J/'json.o':'294f78c8c0a4163fbdee08d69277d054d89099ce07373efca89a266531c0edc1',J/'digest.o':'5c0c2a9fa5096488ffd5db7e54eb552cc07541919cea27d7abe4d1d7772dc5b2',I/'ir.hpp':'8eb0296ecfa79261aeee3908bc4e764f32a6a9bdf89ca26e073b397c86176d98',I/'checked_ir_v5.hpp':'589e3967dde134cd863046d1c1ac2b672b91d0542e1f64da0c15134af161af72',I/'canonical_identity.hpp':'6f6f7c70e331792c61e5dbb2cba15477c073d4aa6e6b57cc19e71f0836a8a890',I/'digest.hpp':'b7ae014ef31a1a89e990f5c2e82e0cd49d2c00d035b5d291213621f2eeaa51dc',pathlib.Path('/usr/bin/g++'):'6b3696e4dcb85e1c949c732a02befa50e3983ecf94ce7e8e58d9d503b954b79d'}
for p,sha in pins.items():
 if h(p)!=sha:raise SystemExit('E_PIN: exact historical build input differs')
D.mkdir();src=D/'checked_generic_proof.cpp';shutil.copyfile(HERE/src.name,src)
o=D/'checked-generic-proof'
subprocess.run(['/usr/bin/g++','-std=c++20','-O1','-g0','-Wall','-Wextra','-Werror','-I'+str(I),src.name,str(L),str(J/'json.o'),str(J/'digest.o'),'-o',o.name],cwd=D,env={**os.environ,'TMPDIR':str(D),'LC_ALL':'C'},check=True)
for p,sha in pins.items():
 if h(p)!=sha:raise SystemExit('E_PIN: build input changed')
print(h(o))
