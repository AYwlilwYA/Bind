#!/usr/bin/env python3
"""Fixed repository provider codec: original compiler + checked detached Bind.
Trusted local isolated tool only. No arbitrary source, no Store or business approval.
"""
from pathlib import Path
import argparse,hashlib,json,os,stat,subprocess,sys,tempfile,types,re
P=Path
H=lambda b:hashlib.sha256(b).hexdigest()
C=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
HERE=P(__file__).resolve().parent
GCC=P('/usr/bin/x86_64-linux-gnu-gcc-14');CC1=P('/usr/libexec/gcc/x86_64-linux-gnu/14/cc1')
GCC_SHA='a23ecab8ff08f09ad8c80602c2c5df7f49e09c25905cb8975902e101bf72635f'
CC1_SHA='02675980109a4a5496cddf67d5286de57942759edc830deaa525e36f9a2a0291'
SYSTEM_LOCK='8e3576f6a6fd5d02d87818b6cbfca8250b5b58835d38549a2c1d137e7fc7e979'
LOWERER='2ba14743e91b99217a83472e561e6a60c38d0dd337df44697eb26de279fb9042'
CORE_SHA='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
CLI_SHA='5e40b9e4f93ef6ba10f4f685d9e5c8a3321e8842a9fe69403b06d372f0446bc7'
FORMAL='b05b27394b27ca6a3164c114a0cb17a6fbe55eddaf3268aebb61feda1423d621'
SCOPE='5ccfd001a0303e67fd414857dcd718dcaaf340f071ef5e2288e13ed8934a400e'
OWN={'src/provider.c':('v24/bind-v95-http-sqlite-snapshot/src/sqlite_provider.c','d833c521a403bc93f8c390f838d8fe97a704493c261e7b6dddcfe5685509cc64'),
'inc0/sqlite3_opaque_api_cut.h':('v24/bind-v95-http-sqlite-snapshot/include/sqlite3_opaque_api_cut.h','9944ebb946df81b8f0aa59aa2839714cb9c315c1955b62df38715cd38f5f0853'),
'inc1/bind_c_abi.h':('v24/core-source/include/bind_c_abi.h','27166496c4e894fa9acd13a2fc02a0b45c3b3d324f48b082b6db2d5e73cb0704')}
PY_DEPS={'v24/bind-c-gcc14-byte-memory/memory_ssa.py':'cc5ad4ce3ef468c3ead8a9000068bbba691df224f3288f4abd954aa462afe0a6',
'v24/bind-c-gcc14-byte-memory/scalar_base.py':'460d67a93376cbcfacd0dc98b4967c03f5516be67daa17c1ccc25ad044634200',
'v24/bind-c-gcc14-byte-memory/scalar-dependency/ssa_bridge.py':'95a40d43e8f5c52e60b3ed1d807ebb28132ad43dc5744d5478da90057f3da053',
'v24/bind-v123-readonly-span5/ssa/readonly_span_ssa.py':'ec8cdf1c3a2537f3d11bd254d8dd325cfce17d4d1a3618fa94a5909623371fb0'}
DIRECT={'direct_translation_candidate.py':'1378c7c0149a4f1781533c9b468ab185611653cff2f4728b3a9b7745dd8dc769',
'normalize_translation_candidate.py':'b3f3f75e4a2f5e8dbadacc9f0335735098c647c2abf20fc6efaa1ed014c28dd9',
'standard_direct_large.py':'2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08',
'standard_large_project.py':'8313dd3fe0b03535e23ed60cfecf8d9e7e023bb624f6d8be8a1fe4fd667644ae',
'standard_bundle_nodes.py':'64d4dac83c8a11438666f7174a74e1655f1946e088c3319b3ccf0e2e06dde9f9',
'standard_semantic_nodes.py':'4fb2c2ad4e7f5f5d18c95469705245e2a4f24524fd0f3b2fb4e96d2c5098e4c8'}
WRAPPER=b'''#include "provider.c"
uint64_t codec_frame(const uint8_t*p,size_t n){
 if(n<2)return 0;
 uint64_t size=le(p,2);
 if(size!=n-2)return 0;
 if(!utf8(p+2,size))return 0;
 return size+1;
}
'''
def need(c,m):
 if not c:raise ValueError(m)
def identity(s):return s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns
def cap(q,lim):
 q=P(q);need(q.is_absolute()and q.resolve()==q,'exact canonical file: '+q.name)
 fd=os.open(q,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_size<=lim,'bounded regular file: '+q.name)
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(lim+1)
  need(len(b)==a.st_size and identity(a)==identity(os.fstat(fd))==identity(q.lstat())and q.resolve()==q,'file identity changed: '+q.name)
  return b,identity(a)
 finally:os.close(fd)
def canonical_dir(q):
 q=P(q).absolute();need(q.is_dir()and q.resolve()==q,'canonical local directory required');return q
def safe_rel(s):
 p=P(s);need(not p.is_absolute()and '..'not in p.parts and '.'not in p.parts and bool(p.parts),'bounded relative staged path');return p
def env(t):return {'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C','HOME':str(t),'TMPDIR':str(t),'PYTHONDONTWRITEBYTECODE':'1'}
def run(cmd,t,limit=120):
 p=subprocess.run([str(x)for x in cmd],cwd=t,env=env(t),capture_output=True,timeout=limit)
 need(p.returncode==0 and not p.stderr,'actual tool rejected: '+str(p.returncode)+' '+p.stderr.decode('utf8','replace')[:700]+' '+p.stdout.decode('utf8','replace')[:350])
 return p.stdout
def dep_paths(t,name):
 s=(t/name).read_text().replace('\\\n',' ');a=s.split(':',1)
 need(len(a)==2 and a[0]=='fixed'and '\\'not in a[1],'exact compiler dependency format')
 return {str(safe_rel(x))for x in a[1].split()}
def stage(t,rel,b):
 q=t/safe_rel(rel);q.parent.mkdir(parents=True,exist_ok=True)
 with q.open('xb')as f:f.write(b)
 q.chmod(0o400);return q
class PublishedUnconfirmed(RuntimeError):
 publication_state='PUBLISHED_DURABILITY_UNCONFIRMED'

def publish_bundle(parent,out,outputs,watch,parent_id):
 """Linux exclusive same-parent aggregate publication, no fallback.
 A post-rename failure is not an unpublished proposal and must not be retried.
 """
 import ctypes,errno,secrets
 need(type(outputs)is dict and outputs and all(type(n)is str and P(n).name==n and n not in ('.','..') and type(b)is bytes for n,b in outputs.items()),'exact bounded output file names')
 libc=ctypes.CDLL(None,use_errno=True);rename=getattr(libc,'renameat2',None)
 need(rename is not None,'Linux renameat2 unavailable; no unsafe publication fallback')
 rename.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];rename.restype=ctypes.c_int
 fd=os.open(parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC);od=None;name=None;published=False;made=[]
 def parent_check():
  q=os.fstat(fd)
  need((q.st_dev,q.st_ino)==parent_id and parent.resolve()==parent and (parent.stat().st_dev,parent.stat().st_ino)==parent_id,'exact output parent changed')
 def dir_id(s):return s.st_dev,s.st_ino
 def verify():
  need(set(os.listdir(od))==set(outputs),'exact aggregate member set')
  for n,b in outputs.items():
   x=os.open(n,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=od)
   try:
    st=os.fstat(x);need(stat.S_ISREG(st.st_mode)and stat.S_IMODE(st.st_mode)==0o600 and st.st_size==len(b),'exact staged output type/mode/size')
    with os.fdopen(x,'rb',closefd=False)as f:rb=f.read(len(b)+1)
    need(rb==b and identity(st)==identity(os.fstat(x))==identity(os.stat(n,dir_fd=od,follow_symlinks=False)),'aggregate staged output readback differs')
   finally:os.close(x)
 try:
  parent_check()
  need(not os.path.lexists(out),'new aggregate output already occupied')
  for _ in range(8):
   k='.bind-codec-stage-'+secrets.token_hex(16)
   try:os.mkdir(k,mode=0o700,dir_fd=fd);name=k;break
   except FileExistsError:continue
  need(name is not None,'private output stage unavailable')
  od=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
  stage_id=dir_id(os.fstat(od));need(dir_id(os.stat(name,dir_fd=fd,follow_symlinks=False))==stage_id,'exact private stage identity')
  for n,b in outputs.items():
   x=os.open(n,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=od);made.append(n)
   with os.fdopen(x,'wb')as f:f.write(b);f.flush();os.fsync(f.fileno())
  verify();os.fsync(od);watch();parent_check()
  need(dir_id(os.stat(name,dir_fd=fd,follow_symlinks=False))==stage_id,'private stage changed before publication')
  if rename(fd,os.fsencode(name),fd,os.fsencode(out.name),1)!=0:
   e=ctypes.get_errno();raise OSError(e,'exclusive aggregate renameat2 failed: '+os.strerror(e))
  published=True
  try:
   os.fsync(fd);parent_check()
   need(dir_id(os.stat(out.name,dir_fd=fd,follow_symlinks=False))==stage_id,'published aggregate directory identity differs')
   verify();watch();parent_check()
  except Exception as e:raise PublishedUnconfirmed('aggregate was published by exclusive rename; parent durability/identity or final check not confirmed; do not retry: '+str(e))from e
 except Exception as e:
  if not published and name is not None:
   try:
    if od is not None:
     need(dir_id(os.stat(name,dir_fd=fd,follow_symlinks=False))==dir_id(os.fstat(od)),'private stage identity changed; do not delete unrelated output')
     for n in made:os.unlink(n,dir_fd=od)
    os.rmdir(name,dir_fd=fd)
   except Exception as cleanup:raise RuntimeError('aggregate not published, private stage cleanup not confirmed: '+str(cleanup)+'; original failure: '+str(e))from e
  raise
 finally:
  if od is not None:os.close(od)
  os.close(fd)

def main(a):
 need(sys.flags.isolated,'run fixed wrapper using python3 -I')
 public=canonical_dir(a.public);kit=canonical_dir(a.kit);out=P(a.output).absolute();parent=canonical_dir(out.parent)
 need(not os.path.lexists(out)and not out.is_relative_to(public)and not out.is_relative_to(kit)and not out.is_relative_to(HERE),'new independent output outside source/kit/tool directory')
 # Private local tool directory is trusted. Capture exact full input identities;
 # syntax and bytes come from immutable staged copies, not later source reopens.
 watched={};aliases=[];snapshot={}
 def lock(q,h,lim=1024*1024):
  q=P(q);z=cap(q,lim);need(H(z[0])==h,'exact fixed source differs: '+q.name)
  if q in watched:need(watched[q]==(z,lim),'duplicate captured source changed')
  watched[q]=(z,lim);return z[0]
 def watch():
  for q,(z,lim)in watched.items():need(cap(q,lim)==z,'original captured input changed: '+q.name)
  for q,real,ident0 in aliases:need(q.resolve()==real and identity(q.lstat())==ident0,'system header alias changed')
  need(parent.resolve()==parent and (parent.stat().st_dev,parent.stat().st_ino)==parent_id,'output parent changed')
 parent_id=parent.stat().st_dev,parent.stat().st_ino
 lock(GCC,GCC_SHA,16*1024*1024);lock(CC1,CC1_SHA,64*1024*1024)
 lraw=lock(HERE/'SYSTEM-HEADER-LOCK.json',SYSTEM_LOCK);syslock=json.loads(lraw)
 lcode=lock(HERE/'readonly_codec_lowerer.py',LOWERER)
 cli=kit/'bind-public-cli-release-v116-next/bind';core=kit/'bind-v37-flow-fix/bind-core-flow-fix'
 lock(cli,CLI_SHA);lock(core,CORE_SHA,16*1024*1024)
 formal=json.loads(lock(cli.parent/'PACK-MANIFEST.json',FORMAL,64*1024*1024))
 scope=json.loads(lock(kit/'SCOPED-MANIFEST.json',SCOPE,4*1024*1024))
 need(scope['original_manifest_sha256']==FORMAL and len(scope['files'])==4121,'exact reviewed compact physical closure')
 extras={'LICENSE','SCOPED-MANIFEST.json','SCOPED-RECEIPT.json','START-HERE.zh-CN.md','bind-public-cli-release-v116-next/PACK-MANIFEST.json','verify-scoped-kit.py'}
 def whole_scope(previous=None):
  actual={str(x.relative_to(kit))for x in kit.rglob('*')if x.is_file()or x.is_symlink()}
  need(actual==set(scope['files'])|extras,'unexpected or missing physical scope files')
  identities={}
  for rel,r in sorted(scope['files'].items()):
   q=kit/safe_rel(rel);need(formal['files'][rel]==r and q.resolve()==q,'original exact physical scope row')
   z=cap(q,max(r['bytes'],1));need(H(z[0])==r['sha256']and len(z[0])==r['bytes'] and stat.S_IMODE(z[1][2])==int(r['mode'],8),'original physical scope member differs: '+rel)
   identities[rel]=z[1]
  if previous is not None:need(identities==previous,'original physical scope identity changed')
  return identities
 physical_ids=whole_scope()

 for n,h in DIRECT.items():lock(cli.parent/n,h)
 # Original historical independent witness and exact profile are real prerequisites.
 for n in ('bind-v37-restored-large-typed-native/source/src/vm.cpp','bind-v37-restored-large-typed-native/runtime-build-expected.json',str(cli.parent.relative_to(kit)/'typed_bundle_node_profile.py')):
  row=formal['files'][n];lock(kit/n,row['sha256'],max(1024*1024,row['bytes']))
 with tempfile.TemporaryDirectory(prefix='.fixed-codec-',dir=parent)as td:
  t=P(td);sys.dont_write_bytecode=True
  for dest,(src,h)in OWN.items():snapshot[dest]=lock(public/src,h)
  for rel,h in PY_DEPS.items():snapshot['python/'+rel]=lock(public/rel,h)
  for r in syslock['headers']:
   q=P(r['path']);real=P(r['resolved_path']);need(q.resolve()==real,'system header alias differs')
   aliases.append((q,real,identity(q.lstat())))
   b=lock(real,r['sha256'],max(1024*1024,r['bytes']));need(len(b)==r['bytes'] and stat.S_IMODE(real.stat().st_mode)==int(r['mode'],8),'system header size/mode')
   dest='sys'+str(r['root_index'])+'/'+str(safe_rel(r['relative_path']));need(dest not in snapshot,'unique staged header path');snapshot[dest]=b
  for rel,b in snapshot.items():stage(t,rel,b)
  stage(t,'src/wrapper.c',WRAPPER);snapshot['src/wrapper.c']=WRAPPER
  for i in range(len(syslock['include_roots'])):(t/('sys'+str(i))).mkdir(exist_ok=True)
  def staged():
   for rel,b in snapshot.items():q=t/rel;need(not q.is_symlink()and q.read_bytes()==b and stat.S_IMODE(q.stat().st_mode)==0o400,'staged source changed: '+rel)
  watch();staged()
  need(run([GCC,'-B'+str(CC1.parent)+'/','-print-prog-name=cc1'],t).decode().strip()==str(CC1),'actual selected compiler cc1 differs')
  need(H(run([GCC,'-dumpspecs'],t))==syslock['gcc_specs_sha256'],'actual driver specs changed')
  common=[GCC,'-B'+str(CC1.parent)+'/', '-std=gnu11','-O0','-fno-builtin','-ffreestanding','-nostdinc','-fno-canonical-system-headers','-Iinc0','-Iinc1',*[z for i in range(len(syslock['include_roots']))for z in ('-isystem','sys'+str(i))]]
  module=types.ModuleType('codec_exact_lowerer');module.__file__=str(HERE/'readonly_codec_lowerer.py');exec(compile(lcode,module.__file__,'exec'),module.__dict__)
  M,O=module.load_helpers(t/'python')
  closure=set(OWN)|{x for x in snapshot if x.startswith('sys')}
  binaries={};proof={}
  for kind,src,names in [('leaf','src/provider.c',['utf8','le']),('frame','src/wrapper.c',['utf8','le','codec_frame'])]:
   expected=set(closure)|({'src/wrapper.c'}if kind=='frame'else set())
   digest_name=kind+'.d';run(common+['-M','-MF',digest_name,'-MT','fixed',src],t)
   actual=dep_paths(t,digest_name);need(actual==expected,'exact staged full header closure differs: '+str(sorted(actual^expected)[:8]))
   run(common+['-S','-fdump-tree-original-raw','-fdump-tree-ssa-raw','-MD','-MF',kind+'-compiled.d','-MT','fixed',src,'-o',kind+'.s'],t)
   need(dep_paths(t,kind+'-compiled.d')==expected,'actual compiled dependency closure differs')
   rr=list(t.glob(kind+'.*.original'));ss=list(t.glob(kind+'.*.ssa'))
   need(len(rr)==len(ss)==1,'exact fresh official GCC AST/SSA')
   raw,ssa=rr[0].read_bytes(),ss[0].read_bytes();need(len(raw)+len(ssa)<4*1024*1024,'bounded actual compiler outputs')
   funcs,pf=module.selected_funcs(M,raw.decode(),ssa.decode(),'BindProvider','SqliteCodec',names)
   dd={}
   for n in names:
    fn,pr=module.lower(M,O,funcs[n],{'utf8':4096,'le':8,'codec_frame':4098}[n],{k:funcs[k]for k in ('utf8','le')}if n=='codec_frame'else {})
    dd[n]=fn;pr.update(pf[n]);proof[n]=pr
   for n in (names if kind=='leaf'else ['codec_frame']):
    f=funcs[n];defs={funcs[x].defid:dd[x]for x in (names if kind=='frame'else [n])}
    wire={'schema':'bind-standard-bundle-v0.1','entry':{'package':f.pkg,'version':'1','def':f.defid},'packages':[{'id':f.pkg,'version':'1','exports':[f.defid],'defs':defs}],'types':{},'role_scope':[]}
    binaries[n]={'wire':wire,'compiler_sha256':[H(raw),H(ssa)],'dependency_count':len(actual)}
   watch();staged()
  sys.path[:0]=[str(cli.parent),str(kit/'bind-object-model-v30-next'),str(kit/'bind-object-model-unify')]
  import direct_translation_candidate as direct
  need(P(direct.__file__).resolve()==cli.parent/'direct_translation_candidate.py','exact original constructor path')
  for n,z in sorted(binaries.items()):
   wire=z['wire'];g,reg,inverse,aliases0=direct.initial(wire);need(C(wire)==C(inverse)and not aliases0,'actual exact canonical constructor inverse')
   gp=t/(n+'-canonical.json');gp.write_bytes(C(g));ch=json.loads(run([cli,'check','--standard','bind-0.1','--source',gp],t))
   need(ch['ok'] and ch['status']=='standard_source_checked_not_business_accepted'and ch['business_accepted']is False and ch['workspace_created']is False and ch['program']['source_sha256']==H(C(g)),'actual ordinary source check refused')
   trp=t/(n+'-transport.json');trb=C(direct.checked_transport_for_target(g));trp.write_bytes(trb)
   need(H(trb)==ch['transport_source_sha256'],'exact checked transport')
   tr=json.loads(run([core,'translate',trp,'--expect-source-sha',H(trb)],t));ir=C(tr['ir'])
   need(tr['ok']and tr['independent_transport_verified']and H(ir)==tr['checked_ir_sha256']==ch['core']['checked_ir_sha256'],'actual independent translate')
   irp=t/(n+'-checked-ir.json');irp.write_bytes(ir);ck=json.loads(run([core,'check-ir',irp,'--expect-ir-sha',H(ir)],t))
   need(ck['ok']and ck['independent_transport_verified']and ck['checked_ir_sha256']==H(ir),'actual independent IR check')
   z.update(source=g,registry=reg,transport=json.loads(trb),checked_ir=json.loads(ir),check=ch,check_ir=ck)
  watch();staged();whole_scope(physical_ids);watch()
  # No raw compiler dumps, header copies or arbitrary program outputs are
  # published into the detached result. Keep exact SHA identities only.
  receipt={'schema':'bind-fixed-repo-readonly-codec-proof-v1','scope':'fixed exact original repository provider and own wrapper; no general C or business authority','system_header_lock_sha256':SYSTEM_LOCK,'header_count':len(syslock['headers']),'original_physical_scope_sha256':SCOPE,'original_physical_members_reverified':len(physical_ids),'original_source_sha256':OWN['src/provider.c'][1],'cwd_independent_fixed_relative_wrapper':True,'actual_source_and_independent_ir_admitted':True,'authority_created':False,'business_accepted':False,'native_compiled':False,'functions':{n:{'canonical_sha256':H(C(z['source'])),'transport_sha256':H(C(z['transport'])),'checked_ir_sha256':H(C(z['checked_ir'])),'registry_sha256':H(C(z['registry'])),'compiler_evidence_sha256':z['compiler_sha256'],'dependency_count':z['dependency_count']}for n,z in binaries.items()}}
  outputs={}
  for n,z in binaries.items():
   for k in ('wire','source','registry','transport','checked_ir','check','check_ir'):outputs[n+'-'+k.replace('_','-')+'.json']=C(z[k])
  outputs['proof.json']=C(receipt)
  publish_bundle(parent,out,outputs,watch,parent_id)
  print(C({'ok':True,**receipt}).decode())
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('public','kit','output'):p.add_argument('--'+n,type=P,required=True)
 try:main(p.parse_args())
 except Exception as e:
  state=getattr(e,'publication_state',None)
  print(C({'ok':False,'error':str(e),'authority_created':False,'publication_state':state,'do_not_retry':state=='PUBLISHED_DURABILITY_UNCONFIRMED'}).decode());raise SystemExit(1)
