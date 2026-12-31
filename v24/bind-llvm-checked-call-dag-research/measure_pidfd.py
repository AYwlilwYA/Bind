"""Reproduction source only: run after all ten own generated native matrices pass."""
import hashlib,json,os,pathlib,select,signal,statistics,subprocess,sys,time
P=pathlib.Path;D=P(sys.argv[1]).resolve(strict=True);O=P(sys.argv[2]).absolute()
assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and len(sys.argv)==3
assert O.parent.resolve()==O.parent and not os.path.lexists(O)and not O.is_relative_to(D)
H=lambda b:hashlib.sha256(b).hexdigest()
expected=(D/'expected-bench.raw').read_bytes();assert len(expected)==384 and H(expected)=='d8703378c2eac846b9752ead31f580cfa255ad5d71fc5115eb1f97f6bd9f6566'
matrix=(D/'expected.raw').read_bytes();assert H(matrix)=='8d0a73203b4ecd4072b53e3e4a65e4fc7335231151e12c46bacbb5d58acc3c2b'
names=[b+'-'+l for l in ('O0','O1','O2','O3','Os')for b in ('LLVM','C')]
exes={n:D/(n+'-bench.elf')for n in names};pins={}
for n,p in exes.items():
 assert (D/(n+'-matrix.raw')).read_bytes()==matrix and p.resolve()==p
 pins[n]=H(p.read_bytes())
O.mkdir(mode=0o700);samples=[]
env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','HOME':str(O),'TMPDIR':str(O),'PYTHONDONTWRITEBYTECODE':'1'}
for rnd in range(5):
 levels=['O0','O1','O2','O3','Os'];levels=levels[rnd:]+levels[:rnd]
 for lv in levels:
  for b in (('LLVM','C')if rnd%2==0 else ('C','LLVM')):
   n=b+'-'+lv;exe=exes[n];assert H(exe.read_bytes())==pins[n]
   po=O/(str(rnd)+'-'+n+'.stdout');pe=O/(str(rnd)+'-'+n+'.stderr')
   with po.open('xb')as so,pe.open('xb')as se:
    t=time.perf_counter_ns();p=subprocess.Popen([exe],cwd=O,env=env,stdin=subprocess.DEVNULL,stdout=so,stderr=se,start_new_session=True);fd=None
    try:
     fd=os.pidfd_open(p.pid,0);q=select.poll();q.register(fd,select.POLLIN|select.POLLHUP);ev=q.poll(120000);end=time.perf_counter_ns()
     assert len(ev)==1 and ev[0][0]==fd and ev[0][1]&(select.POLLIN|select.POLLHUP) and not ev[0][1]&(select.POLLERR|select.POLLNVAL)
     assert p.wait()==0
    except BaseException:
     if p.returncode is None:
      try:os.killpg(p.pid,signal.SIGKILL)
      except ProcessLookupError:pass
      p.wait()
     raise
    finally:
     if fd is not None:os.close(fd)
   assert po.read_bytes()==expected and pe.stat().st_size==0 and H(exe.read_bytes())==pins[n]
   samples.append({'round':rnd,'name':n,'wall_ns':end-t})
out={'scope':'process wall, same 16x100000 item case, no general performance claim','ticks_per_process':88800112,'samples':samples,'median_ns':{n:statistics.median(x['wall_ns']for x in samples if x['name']==n)for n in names}}
with (O/'result.json').open('x')as f:json.dump(out,f,sort_keys=True,separators=(',',':'))
print(json.dumps(out,sort_keys=True))
