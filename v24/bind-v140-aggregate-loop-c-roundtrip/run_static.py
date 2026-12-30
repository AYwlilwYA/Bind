"""Fresh compiler provenance, static graph derivation only. Trusted local SDK."""
import os,sys,subprocess,hashlib,json,stat,re
from pathlib import Path
from metadata import probe
from lower import lower,can,need
A=Path(__file__).resolve().parent;D=A.parent
GCC=Path('/usr/bin/x86_64-linux-gnu-gcc-14');CC1=Path('/usr/libexec/gcc/x86_64-linux-gnu/14/cc1')
def sha(b):return hashlib.sha256(b).hexdigest()
def cap(p,limit=131072):
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  x=os.fstat(fd);need(stat.S_ISREG(x.st_mode)and x.st_size<=limit,'bounded regular local input')
  b=b''
  while len(b)<=limit:
   z=os.read(fd,min(65536,limit+1-len(b)))
   if not z:break
   b+=z
  y=os.fstat(fd);need(len(b)==x.st_size and (x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns)==(y.st_dev,y.st_ino,y.st_size,y.st_mtime_ns),'stable input capture');return b
 finally:os.close(fd)
def run(src,header,symbol,source_sha,out):
 b=cap(src);hb=cap(header);need(sha(b)==source_sha and sha(hb)=='2fa94fa78cbd341fdffeb09f49e61e7499808a05023dea3ae7386b74c23d35fc','exact supplied source and existing checked helper')
 prefix=b'#include "bind_checked_width.h"\n#include <inttypes.h>\n#include <string.h>\n#include <errno.h>\n'
 need(b.startswith(prefix)and not any(x in b[len(prefix):]for x in (b'#',b'\\',b'??',b'%:',b'\x00',b'\r')),'exact limited preprocessing perimeter')
 need(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,127}',symbol),'explicit selected ordinary C symbol')
 need(sha(GCC.read_bytes())=='a23ecab8ff08f09ad8c80602c2c5df7f49e09c25905cb8975902e101bf72635f'and sha(CC1.read_bytes())=='02675980109a4a5496cddf67d5286de57942759edc830deaa525e36f9a2a0291','exact installed GCC tools')
 lock=json.loads((A/'SYSTEM-HEADER-LOCK.json').read_bytes());gl=json.loads((A/'GCC-SYSTEM-HEADER-LOCK.json').read_bytes())
 for p,v in (lock|gl).items():
  need(sha(Path(p).read_bytes())==v['sha256']and Path(p).stat().st_size==v['bytes'],'exact system header '+p)
 out.mkdir(mode=0o700);p=out/'program.c';h=out/'bind_checked_width.h';p.open('xb').write(b);h.open('xb').write(hb)
 meta=probe(p,symbol,source_sha);inc=dict(meta['actual_includes']);need(inc.pop(str(h.resolve()))['sha256']==sha(hb)and inc==lock,'actual clang exact include closure')
 (out/'metadata.json').open('xb').write(can(meta))
 # fixed official compile, no link/execute. isolate include path/caller compiler-env flags
 env={'PATH':'/usr/bin:/bin','LANG':'C','LC_ALL':'C','TMPDIR':str(out.resolve())}
 cmd=[str(GCC),'-std=gnu11','-O0','-fno-builtin','-ffreestanding','-S','-fdump-tree-original-raw','-fdump-tree-ssa-raw','-MD','-MF','source.d','program.c','-o','program.s']
 spec=subprocess.run([str(GCC),'-dumpspecs'],env=env,capture_output=True,timeout=15)
 need(spec.returncode==0 and not spec.stderr and sha(spec.stdout)=='38643a17cda50b1141770f173eb78a0a11738dd574e7ae0bf1d77f62507f1268','exact installed GCC specs')
 q=subprocess.run(cmd,cwd=out,env=env,capture_output=True,timeout=45)
 (out/'gcc.stdout').open('xb').write(q.stdout);(out/'gcc.stderr').open('xb').write(q.stderr)
 need(q.returncode==0 and not q.stderr,'actual GCC shape compile')
 dep=cap(out/'source.d').decode().replace('\\\n',' ').split(':',1);need(dep[0]=='program.s','actual GCC dependency target');ds=dep[1].split()
 need(len(ds)==len(set(ds)) and set(ds)=={'program.c','bind_checked_width.h'}|set(gl),'exact actual GCC full include closure')
 raw=cap(out/'program.c.005t.original',4*1024*1024).decode();ssa=cap(out/'program.c.022t.ssa',512*1024).decode()
 need(cap(p)==b and cap(h)==hb and cap(src)==b and cap(header)==hb,'source identity still exact')
 for pp,v in (lock|gl).items():need(sha(Path(pp).read_bytes())==v['sha256'],'post system header identity')
 w,proof=lower(meta,raw,ssa,'OwnAggregateLoopRoundtrip','AggregateLoopImported')
 (out/'candidate-wire.json').open('xb').write(can(w));(out/'proof.json').open('xb').write(can(proof))
 print(json.dumps({'ok':True,'candidate_unchecked':True,'wire_sha256':sha(can(w)),'proof_sha256':sha(can(proof)),'no_runtime':True}),flush=True)
if __name__=='__main__':
 need(len(sys.argv)==6,'source header symbol expected-source-sha output')
 src,header,symbol,sh,out=sys.argv[1:];run(Path(src),Path(header),symbol,sh,Path(out).absolute())
