"""Independent exact narrow GNU89 i386/ILP32 pure-value research CLI; no formal authority."""
import hashlib,pathlib,re,sys,json,os,stat,subprocess,types
P=pathlib.Path
ABI='ilp32-signed-char';DIALECT='gnu89'
GCC=P('/usr/bin/x86_64-linux-gnu-gcc-14');GCCINC=P('/usr/lib/gcc/x86_64-linux-gnu/14/include')
def h(b):return hashlib.sha256(b).hexdigest()
def need(v,msg):
 if not v:raise ValueError(msg)
def read(p,limit=1024*1024):
 need(p.is_file()and not p.is_symlink()and p.stat().st_size<=limit,'regular bounded input: '+p.name);return p.read_bytes()
def pin(p,sha,limit=1024*1024):
 b=read(p,limit);need(h(b)==sha,'exact pinned input differs: '+p.name);return b
def can(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def patch_exact(src,patch):
 lines=src.decode().splitlines(keepends=True);diff=patch.decode().splitlines(keepends=True)
 need(diff[:2]==['--- bridge.py\n','+++ bridge.py\n'],'exact original patch paths')
 dif=diff[2:];o=[];i=0;j=0
 while j<len(dif):
  m=re.match(r'@@ -(\d+),(\d+) \+(\d+),(\d+) @@',dif[j]);need(m,'exact patch hunk')
  a,n,b,z=map(int,m.groups());j+=1;o+=lines[i:a-1];i=a-1;old=i;new=len(o)
  need(new==b-1,'exact patch new position')
  while j<len(dif)and not dif[j].startswith('@@'):
   op=dif[j][0];line=dif[j][1:];need(op in ' +-','exact patch marker')
   if op in ' -':need(i<len(lines)and lines[i]==line,'exact original patch context');i+=1
   if op in ' +':o.append(line)
   j+=1
  need(i-old==n and len(o)-new==z,'exact patch hunk counts')
 o+=lines[i:];return ''.join(o).encode()
def load(kit,research):
 root=kit/'bind-c-width-bidir-next';bridge=root/'bridge.py'
 src=pin(bridge,'ad2e6ef9ccef71a519dd43cedcb33da322a736c2bfb176e5b5e8f69e66751f17')
 pin(root/'c_integer_promotion.py','b3d875927005af8d4a6f352834e2da7f5dd0249bd420a41278c9d1a92c2a159d')
 pin(kit/'bind-selfhost-v2/experiments/c-bidir/bridge.py','9e95d8192e807fac3a721426c2249bdc735a06b1fb1073e3c6ac690ca12d19bd')
 patch=pin(research/'bridge-ilp32-research.patch','1b89068fe006682e348d0c696d6723e241351488341366d6ddc581470a4af69f')
 derived=patch_exact(src,patch);need(h(derived)=='29f086e157e00f2133a4e184a12a2eaeca81a5b42a212321ff5e7a2e96eb3ab1','exact regenerated historical bridge')
 vendor=kit/'bind-public-cli-release-v186-next/vendor'
 vd=json.loads(pin(vendor/'PYCPARSER-MANIFEST.json','25feda4260eddaf4c3010a8fd5893637fb8203479a869522497e3dc54a9f85d4'))
 for n,sha in vd['files'].items():pin(vendor/n,sha)
 need(not any(n=='pycparser'or n.startswith('pycparser.')for n in sys.modules),'isolated exact parser')
 sys.path.insert(0,str(vendor))
 b=types.ModuleType('exact_ilp32_research_bridge');b.__file__=str(bridge);sys.modules[b.__name__]=b
 exec(compile(derived,str(bridge),'exec'),b.__dict__);b.configure(kit)
 return b
def guarded(b,text,entry,helpers,mapping=None):
 g,m,n=b.import_c(text,ABI,mapping,entry)
 a=b.abi_for(ABI);sig,envs,infer=b.graph_types(g,a);kinds={'i32','u32','bool'}
 need(all(x in kinds for f in sig.values()for x in list(f[0].values())+[f[1]])and all(x in kinds for f in envs.values()for x in f.values()),'E_WIDTH: only i32/u32/Bool')
 def scan(x,id):
  if isinstance(x,dict):
   if x.get('kind')=='int':need(x['bits']==32,'E_WIDTH')
   if x.get('op')=='shift'and x.get('operator')=='shl':need(infer(x['args'][0],envs[id],id)[0]=='u32','E_SIGNED_LEFT')
   for y in x.values():scan(y,id)
  elif isinstance(x,list):
   for y in x:scan(y,id)
 for id,f in g['defs'].items():scan(f,id)
 c,m2=b.export_c(g,ABI,m)
 need(set(re.findall(r'\b(bindw_[a-z0-9_]+)\s*\(',c))<=helpers,'E_HELPER_SCOPE')
 return g,m,n,c,m2
def execute(cmd,extra=None):
 q=subprocess.run([str(x)for x in cmd],capture_output=True,timeout=30,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1',**(extra or {})})
 need(q.returncode==0 and not q.stderr,'actual compiler/core refused: '+q.stderr.decode(errors='replace')[:1800]+' '+q.stdout.decode(errors='replace')[:1200])
 return q.stdout
def output(out,paths):
 need(not out.exists()and not out.is_symlink()and '..'not in out.parts and out.parent.is_dir(),'new external output required')
 for q in out.absolute().parents:
  st=q.lstat();need(stat.S_ISDIR(st.st_mode)and st.st_uid in (0,os.geteuid())and(not st.st_mode&0o022 or st.st_mode&stat.S_ISVTX),'unsafe output ancestor')
 out=out.resolve();need(all(out!=p and p not in out.parents for p in paths),'output inside source or kit forbidden')
 return out
def corecall(core,mode,bb):
 fd=os.memfd_create('ilp32-value',0)
 try:
  os.write(fd,bb);os.lseek(fd,0,0);q=subprocess.run([str(core),mode,'/proc/self/fd/'+str(fd)],pass_fds=(fd,),capture_output=True,timeout=30)
  need(q.returncode==0 and not q.stderr,'actual core refused: '+q.stdout.decode(errors='replace')[:1200]);z=json.loads(q.stdout);need(z['ok'],'actual core check');return z
 finally:os.close(fd)
def run(kit,research,source,entry,dialect,abi,out):
 need((dialect,abi)==(DIALECT,ABI),'E_FOREIGN_DIALECT: explicit research gnu89/ilp32-signed-char only')
 kit,research=kit.resolve(),research.resolve();source=source.absolute()
 raw=read(source,16*1024);out=output(out,(kit,research,source.parent.resolve()))
 b=load(kit,research);ex=research/'examples';freh=ex/'freestanding'
 helper=pin(ex/'bind_checked_width.h','d270e07666b8ebc13d24dd98bbaa271aab774ddc7be41b8c949b01f1b954beae')
 pin(freh/'limits.h','1bb2ec55a160fb2716bf0195ac38b56cf4b41f601b4bd2a549ff7aff858bcc3b')
 helpers=set(re.findall(r'\b(bindw_[a-z0-9_]+)\s*\(',helper.decode()))
 g,m,n,c,m2=guarded(b,raw.decode(),entry,helpers)
 need(m2==m,'exact reverse map')
 g2,m3,_,_,_=guarded(b,c,entry,helpers,m);need(g2==g and m3==m,'exact generated C graph/map reimport')
 pin(GCC,'a23ecab8ff08f09ad8c80602c2c5df7f49e09c25905cb8975902e101bf72635f',4*1024*1024)
 cc1=P(execute([GCC,'-print-prog-name=cc1']).decode().strip())
 pin(cc1,'02675980109a4a5496cddf67d5286de57942759edc830deaa525e36f9a2a0291',64*1024*1024)
 pin(P('/usr/bin/x86_64-linux-gnu-as'),'07dd8551ea0aa065975e4dddb8e1bb7dc308d12d54eca22c3858db79467c7cb9',4*1024*1024)
 headers={'stdint.h':'86a7914ab7d6a18465a6fb9a7b54f945cad604fdbf3ca0d10e4e0254e0037911','stdint-gcc.h':'bc975de13f21d9336769718601ec86e1c1efd60fc75f5f4ce1d04508768a6e49','stdbool.h':'7b9c438a5b2f082a560a72da8d752da51062cc6f84d1c4acec45ff0a68e8d037'}
 for k,sha in headers.items():pin(GCCINC/k,sha)
 flags=[GCC,'-m32','-std=gnu89','-ffreestanding','-nostdinc','-I',freh,'-I',ex,'-isystem',GCCINC,'-O2','-fno-pie','-fno-stack-protector']
 macros=dict(re.findall(r'^#define (\w+) (.+)$',execute([*flags,'-dM','-E','-x','c','/dev/null']).decode(),re.M))
 facts={'__i386__':'1','__STDC_HOSTED__':'0','__CHAR_BIT__':'8','__SIZEOF_INT__':'4','__SIZEOF_LONG__':'4','__SIZEOF_SHORT__':'2','__SIZEOF_LONG_LONG__':'8','__SIZEOF_POINTER__':'4'}
 need(all(macros.get(k)==v for k,v in facts.items())and '__CHAR_UNSIGNED__'not in macros,'actual GCC GNU89 ILP32 target facts')
 core=kit/'bind-v37-flow-fix/bind-core-flow-fix';pin(core,'72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8',32*1024*1024)
 gb=can(g);ck=corecall(core,'check',gb);tr=corecall(core,'translate',gb);ir=can(tr['ir'])
 need(ck['independent_transport_verified']and tr['independent_transport_verified']and (ck['effect_mask']==0)and h(ir)==ck['checked_ir_sha256']==tr['checked_ir_sha256'],'exact pure source/independent transport')
 need(corecall(core,'check-ir',ir)['checked_ir_sha256']==h(ir),'exact independent IR')
 out.mkdir(mode=0o700)
 for name,data in [('graph.json',gb),('map.json',can(m)),('reverse.c',c.encode()),('original.c',raw),('checked-ir.json',ir)]:
  with (out/name).open('xb')as f:f.write(data)
 evidence={}
 for name in ('original','reverse'):
  p=out/(name+'.c');o=out/(name+'.o');dep=out/(name+'.d')
  execute([*flags,'-MD','-MF',dep,'-c',p,'-o',o],extra={'TMPDIR':str(out)})
  # Actual header closure is limited to the pinned compiler and research headers.
  deps=set(P(x).resolve()for x in dep.read_text().replace('\\\n',' ').split(':',1)[1].split())
  allowed={p.resolve(),*(GCCINC/n for n in headers),freh/'limits.h',ex/'bind_checked_width.h'}
  need(p.resolve()in deps and deps<=allowed,'actual GCC dependency closure')
  hdr=execute(['/usr/bin/readelf','-h',o]).decode()
  need(re.search(r'Class:\s+ELF32',hdr)and re.search(r'Machine:\s+Intel 80386',hdr)and re.search(r'Type:\s+REL',hdr),'actual i386 relocatable')
  evidence[name]={'sha256':h(o.read_bytes()),'source_sha256':h(p.read_bytes()),'dependencies':sorted(x.name for x in deps)}
 need(read(source,16*1024)==raw,'original source unchanged')
 receipt={'scope':'research GNU89 ILP32 pure i32/u32/Bool only; no native execution','source_sha256':h(raw),'graph_sha256':h(gb),'map_sha256':h(can(m)),'checked_ir_sha256':h(ir),'actual_gcc_target_facts':facts,'actual_GCC_i386_objects':evidence,'reverse_reimport_exact':True,'formal_authority':False,'native_execution':False}
 (out/'research-receipt.json').write_bytes(can(receipt));return receipt
if __name__=='__main__':
 try:
  need(len(sys.argv)==8,'usage: KIT PUBLIC_V180_RESEARCH SOURCE ENTRY GNU89 ILP32_ABI NEW_EXTERNAL_OUTPUT')
  a,r,s,e,d,b,o=sys.argv[1:];print(json.dumps(run(P(a),P(r),P(s),e,d,b,P(o)),sort_keys=True))
 except Exception as e:
  print(json.dumps({'ok':False,'error':str(e),'published':False,'scope':'research GNU89 ILP32 pure-value only'},sort_keys=True));sys.exit(1)
