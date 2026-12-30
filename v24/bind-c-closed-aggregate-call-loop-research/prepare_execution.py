"""Compile only the own reproduced fixture, normal and UBSan, in a new directory.
No generated or external binary is distributed. Use exact trusted local GCC14."""
import pathlib,sys,hashlib,json,subprocess,os
P=pathlib.Path;ADDON=P(__file__).resolve().parent
def need(x,m):
 if not x:raise ValueError(m)
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def copy(p,q):q.open('xb').write(p.read_bytes())
need(len(sys.argv)==4,'usage: prepare_execution.py FIXTURE CHECKED-IMPORTS NEW-EXECUTION-DIR')
F=P(sys.argv[1]).resolve(strict=True);C=P(sys.argv[2]).resolve(strict=True);R=P(sys.argv[3]).absolute()
need(R.parent.resolve()==R.parent and not R.exists() and not R.is_relative_to(ADDON.parent),'new separate execution location')
gcc=P('/usr/bin/x86_64-linux-gnu-gcc-14');cc1=P('/usr/libexec/gcc/x86_64-linux-gnu/14/cc1')
need(h(gcc)=='a23ecab8ff08f09ad8c80602c2c5df7f49e09c25905cb8975902e101bf72635f'and h(cc1)=='02675980109a4a5496cddf67d5286de57942759edc830deaa525e36f9a2a0291','exact GCC14')
R.mkdir(mode=0o700)
rows={}
for v,ch,ih in [('original','f964fea0bf6d913668936b1e03b7b6c8e4eea10e00f5749cff4b527c749d41b3','2613dacbb0f7d45224318da8f270ddcec4ccd51c4c0cf3faa66f81b2b134b52b'),('edited','a54a8d43dac628155c848fbba0913b6b1f680a603ce665d630de1c8dd949ad5f','9ddc2fe09faf51ae86293677636ccdbcd74548298a038486437c050b45b9ed8a')]:
 p=R/v;p.mkdir();need(h(F/v/'program.c')==ch and h(F/v/'bind_checked_width.h')=='2fa94fa78cbd341fdffeb09f49e61e7499808a05023dea3ae7386b74c23d35fc' and h(C/v/'checked-ir.json')==ih,'exact reproduced own target and current checked IR')
 for n in ('program.c','bind_checked_width.h'):copy(F/v/n,p/n)
 for n in ('canonical.json','registry.json','transport.json','check.json','checked-ir.json','check-ir.json','translate.json'):copy(C/v/n,p/n)
 copy(ADDON/'own_protocol.c',p/'own_protocol.c')
 env={'PATH':'/usr/bin:/bin','LANG':'C','LC_ALL':'C','TMPDIR':str(p)}
 for n,obj,exe,flags in [('ubsan','own_protocol.o','selected-c',['-fsanitize=undefined','-fno-sanitize-recover=all']),('normal','normal.o','selected-c-normal',[])]:
  for stage,cmd in [('compile',[gcc,'-std=gnu11','-O0','-fno-builtin',*flags,'-fstack-usage','-c','own_protocol.c','-o',obj]),('link',[gcc,*flags,obj,'-o',exe])]:
   q=subprocess.run(list(map(str,cmd)),cwd=p,env=env,capture_output=True,timeout=60)
   (p/(n+'-'+stage+'.stdout')).open('xb').write(q.stdout);(p/(n+'-'+stage+'.stderr')).open('xb').write(q.stderr);need(q.returncode==0 and not q.stderr,'actual compile or link refused')
 rows[v]={'normal':h(p/'selected-c-normal'),'ubsan':h(p/'selected-c')}
(R/'BUILT.json').open('x').write(json.dumps(rows,sort_keys=True,separators=(',',':')))
print(json.dumps(rows,sort_keys=True))
