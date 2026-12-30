"""Fresh closed C→Bind static candidate; explicit draft until exact validation.
Trusted disposable local toolchain, not hostile-process isolation."""
import pathlib,sys,os,stat,subprocess,re,json,hashlib
P=pathlib.Path;A=P(__file__).absolute().parent;D=A.parent;OLD=D/'bind-v140-aggregate-loop-c-roundtrip'
# Isolated Python intentionally omits the script directory; only add this fixed own source path.
if not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode and not sys.flags.optimize):
 raise SystemExit('require env -i /usr/bin/python3.13 -I -S -B')
sys.path.insert(0,str(A))
from anchored import capture,checked,recheck,dir_anchor,stat_dir,diridentity,exclusive,path,need
from lower_call import lower,L,META,LIB_CAPTURE,verify
from dependency_guard import captured,PINS
def H(b):return hashlib.sha256(b).hexdigest()
def run(src,header,caller,callee,digest,out):
 src,header,out=map(path,(src,header,out));watch={}
 def take(p,lim,pin=None):
  need(p not in watch,'unique captured path')
  v=checked(p,lim,pin) if pin is not None else capture(p,lim)
  watch[p]=(lim,v);return v[0]
 b=take(src,131072,digest);hb=take(header,131072,'2fa94fa78cbd341fdffeb09f49e61e7499808a05023dea3ae7386b74c23d35fc')
 need(watch[src][1][1][1][:2]!=watch[header][1][1][1][:2],'distinct input files')
 prefix=b'#include "bind_checked_width.h"\n#include <inttypes.h>\n#include <string.h>\n#include <errno.h>\n'
 need(b.startswith(prefix) and not any(x in b[len(prefix):]for x in (b'#',b'\\',b'??',b'%:',b'\x00',b'\r')),'exact restricted preprocessing perimeter')
 need(caller!=callee and all(re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,127}',s)for s in (caller,callee)),'explicit two C function identifiers')
 gcc=P('/usr/bin/x86_64-linux-gnu-gcc-14');cc1=P('/usr/libexec/gcc/x86_64-linux-gnu/14/cc1')
 take(P('/usr/bin/python3.13'),16*1024*1024,'889c603f0d17cb54060951bcf4c4f9b8c9ebd9e52b392c70209bbb9755d797d9')
 take(gcc,8*1024*1024,'a23ecab8ff08f09ad8c80602c2c5df7f49e09c25905cb8975902e101bf72635f')
 take(cc1,128*1024*1024,'02675980109a4a5496cddf67d5286de57942759edc830deaa525e36f9a2a0291')
 locks=[]
 for n,pin in [('SYSTEM-HEADER-LOCK.json','a0a7c4321309ceddd6cbbaca5273baee1a6cce8f28a4b5c26f6f8cffee9b92e7'),('GCC-SYSTEM-HEADER-LOCK.json','1da41020db3c5ffd44b305f6c6cf049abc6db0b828fae671fa74d2b3ba39a37f')]:
  t=take(OLD/n,131072,pin);locks.append(json.loads(t))
 clanglock,gcclock=locks
 for p,v in (clanglock|gcclock).items():need(len(take(P(p),2*1024*1024,v['sha256']))==v['bytes'],'exact system header bytes '+p)
 def check_inputs():
  verify(LIB_CAPTURE)
  for p,(lim,x)in watch.items():recheck(p,lim,x)
 # No output creation in any watched input/dependency ancestor directory.
 chains=[x[1][0] for _,x in watch.values()]+[x[1][0]for x in captured.values()]+[LIB_CAPTURE[1][0]]
 need(str(out.parent) not in {v[0] for c in chains for v in c},'separate output parent from original capture paths')
 check_inputs()
 parent,oldchain=dir_anchor(out.parent)
 try:
  os.mkdir(out.name,0o700,dir_fd=parent) # exclusive, no replace
  draft=os.open(out.name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=parent)
  try:
   # Parent ctime changes exactly due exclusive mkdir; establish the draft anchor.
   parent_chain=stat_dir(out.parent)
   need(parent_chain[:-1]==oldchain[:-1] and parent_chain[-1][1][:3]==oldchain[-1][1][:3],'unchanged output parent except own creation time')
   draft_id=diridentity(os.fstat(draft))[:3]
   def guard_draft():
    need(stat_dir(out.parent)==parent_chain and diridentity(os.stat(out.name,dir_fd=parent,follow_symlinks=False))[:3]==draft_id and diridentity(os.fstat(draft))[:3]==draft_id,'exact output draft directory identity')
   def put(name,data):guard_draft();exclusive(draft,name,data)
   put('DRAFT.json',L.can({'status':'PARTIAL_UNVERIFIED_UNLESS_SUCCESS_MARKER','no_authority':True,'no_runtime':True}))
   put('program.c',b);put('bind_checked_width.h',hb)
   p=out/'program.c';h=out/'bind_checked_width.h';m=[]
   # File identity is checked independent of expected output-directory ctime changes.
   def content_id(p,lim):
    b,i=capture(p,lim);return b,i[1]
   pc=content_id(p,131072);hc=content_id(h,131072)
   def check_draft_source():
    guard_draft();need(content_id(p,131072)==pc and content_id(h,131072)==hc,'exact new draft source/header identities')
   for label,sym in [('caller',caller),('callee',callee)]:
    check_draft_source()
    v=META.probe(p,sym,digest);inc=dict(v['actual_includes']);need(inc.pop(str(h))['sha256']==H(hb) and inc==clanglock,'exact actual Clang header closure')
    need(v['actual_libclang_sha256']=='a376ffcb5b1714685f7deec6ba344cf5e1eadde83c7ccb74bd557d75f9096b6d','exact libclang receipt pin')
    check_draft_source();check_inputs();put(label+'-metadata.json',L.can(v));m.append(v)
   env={'PATH':'/usr/bin:/bin','LANG':'C','LC_ALL':'C','TMPDIR':str(out)}
   x=subprocess.run([str(gcc),'-dumpspecs'],env=env,capture_output=True,timeout=15)
   need(x.returncode==0 and not x.stderr and H(x.stdout)=='38643a17cda50b1141770f173eb78a0a11738dd574e7ae0bf1d77f62507f1268','exact official GCC specs')
   check_inputs();check_draft_source()
   cmd=[str(gcc),'-std=gnu11','-O0','-fno-builtin','-ffreestanding','-S','-fdump-tree-original-raw','-fdump-tree-ssa-raw','-MD','-MF','source.d','program.c','-o','program.s']
   x=subprocess.run(cmd,cwd=out,env=env,capture_output=True,timeout=45)
   check_draft_source();put('gcc.stdout',x.stdout);put('gcc.stderr',x.stderr);need(x.returncode==0 and not x.stderr,'official GCC compile metadata')
   dep=content_id(out/'source.d',131072);parts=dep[0].decode().replace('\\\n',' ').split(':',1);need(parts[0]=='program.s','actual GCC dependency target')
   ds=parts[1].split();need(len(ds)==len(set(ds)) and set(ds)=={'program.c','bind_checked_width.h'}|set(gcclock),'exact complete GCC header closure')
   raw=content_id(out/'program.c.005t.original',4*1024*1024);ssa=content_id(out/'program.c.022t.ssa',512*1024)
   check_draft_source();check_inputs()
   w,pr=lower(*m,raw[0].decode(),ssa[0].decode(),'OwnAggregateCallRoundtrip','AggregateCallImported')
   wb=L.can(w);pb=L.can(pr)
   put('candidate-wire.json',wb);put('proof.json',pb)
   receipts={p.name:content_id(p,lim)for p,lim in [(out/'caller-metadata.json',512*1024),(out/'callee-metadata.json',512*1024),(out/'candidate-wire.json',131072),(out/'proof.json',131072),(out/'program.s',512*1024)]}
   need(receipts['candidate-wire.json'][0]==wb and receipts['proof.json'][0]==pb and receipts['caller-metadata.json'][0]==L.can(m[0]) and receipts['callee-metadata.json'][0]==L.can(m[1]),'exact draft output payloads')
   check_draft_source();check_inputs()
   need(content_id(out/'source.d',131072)==dep and content_id(out/'program.c.005t.original',4*1024*1024)==raw and content_id(out/'program.c.022t.ssa',512*1024)==ssa,'exact generated compiler metadata remains')
   receipt=dict(ok=True,candidate_unchecked=True,wire_sha256=H(wb),proof_sha256=H(pb),gcc_raw_sha256=H(raw[0]),gcc_ssa_sha256=H(ssa[0]),payload_sha256={k:H(v[0])for k,v in receipts.items()},no_runtime=True,no_authority=True)
   # No success marker until all actual checks, no claim of durable authority.
   put('SUCCESS.json',L.can(receipt));print(json.dumps(receipt,sort_keys=True))
  finally:os.close(draft)
 finally:os.close(parent)
if __name__=='__main__':
 need(len(sys.argv)==7,'source header caller callee source-sha output-directory')
 src,header,caller,callee,digest,out=sys.argv[1:];run(P(src),P(header),caller,callee,digest,P(out))
