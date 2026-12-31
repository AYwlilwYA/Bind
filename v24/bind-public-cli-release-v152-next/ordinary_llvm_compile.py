"""Explicit -O detached checked scalar object backend. Existing no-option dispatch unchanged."""
from pathlib import Path
import hashlib,json,os,resource,selectors,signal,stat,struct,subprocess,tempfile,time
CORE_REL='bind-v37-flow-fix/bind-core-flow-fix'; CORE_SHA='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
PY=Path('/usr/bin/python3.13'); PY_SHA='889c603f0d17cb54060951bcf4c4f9b8c9ebd9e52b392c70209bbb9755d797d9'
LLVM=Path('/usr/lib/x86_64-linux-gnu/libLLVM.so.19.1'); LLVM_SHA='3523f50f635d2a1ea47518a392451f2854b92823ceaf1345fb806099dd1a3b8a'
PINS={'llvm_lower_u8.py':'37df7fda0fe33b1727c2ad85dbb85e0f40f1a315bc694d6061b3f6adc439941a','llvm_lower_u64_cfg.py':'bc852efba2da34d3d260e4996b2f3047a8e9997e56e7009a51d70ac24c3a4ab8','freestanding_admission.py':'31027413f3ea31142895457eddd780c9546bf49eba75794d63a7da7bf6c6500d','llvm_build_one.py':'b0a584c14fc2dcc7233f60385f2c615a9a8a97c71cf2ed9726ade72bd94dfec3'}
ABI_REL='bind-native-scalar-next/src/abi64.py';ABI_SHA='fffb9c49c142ecba5aa7650dc68ea01f7fd50b3931f66d9385673527aa3a9d3a'
MiB=1<<20
H=lambda x:hashlib.sha256(x).hexdigest()
def ident(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def capture(p,cap,need,expect=None,keep=True):
 p=Path(os.path.abspath(p));need(p.resolve()==p,'E_SCOPE','ordinary LLVM requires canonical regular path')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  s=os.fstat(fd);need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=cap,'E_RESOURCE','bounded single-linked regular input')
  with os.fdopen(fd,'rb',closefd=False) as f:
   if keep:b=f.read(cap+1);h=H(b);need(len(b)==s.st_size,'E_PIN','input size changed')
   else:b=None;h=hashlib.file_digest(f,'sha256').hexdigest()
  need(ident(s)==ident(os.fstat(fd))==ident(p.stat(follow_symlinks=False)) and p.resolve()==p and (expect is None or h==expect),'E_PIN','input identity changed or component SHA mismatch')
  return b,(ident(s),h)
 finally:os.close(fd)
def child(argv,work,need,cap=4*MiB,verification=False):
 def limits():
  resource.setrlimit(resource.RLIMIT_CPU,(30,30) if verification else (60,60));resource.setrlimit(resource.RLIMIT_AS,(256*MiB,256*MiB) if verification else (1024*MiB,1024*MiB));resource.setrlimit(resource.RLIMIT_FSIZE,(4*MiB,4*MiB) if verification else (16*MiB,16*MiB));resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_NOFILE,(64,64))
 env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','HOME':str(work),'TMPDIR':str(work),'PYTHONDONTWRITEBYTECODE':'1'}
 proc=subprocess.Popen(list(map(str,argv)),cwd=work,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True,preexec_fn=limits)
 s=selectors.DefaultSelector();data=[bytearray(),bytearray()];deadline=time.monotonic()+65
 try:
  for i,f in enumerate((proc.stdout,proc.stderr)):s.register(f,selectors.EVENT_READ,i)
  while s.get_map():
   left=deadline-time.monotonic();need(left>0,'E_TIMEOUT','LLVM child deadline')
   events=s.select(min(left,.2))
   for k,_ in events:
    i=k.data;b=os.read(k.fd,min(65536,cap-sum(map(len,data))+1))
    if not b:s.unregister(k.fileobj);continue
    data[i].extend(b);need(sum(map(len,data))<=cap,'E_RESOURCE','LLVM child output bound')
  rc=proc.wait(timeout=max(.1,deadline-time.monotonic()));return rc,bytes(data[0]),bytes(data[1])
 finally:
  s.close()
  if proc.poll() is None:
   os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=5)
  proc.stdout.close();proc.stderr.close()
def elf(data,symbol,need):
 def n(x,msg):need(x,'E_ENGINE',msg)
 n(len(data)<=MiB and len(data)>=64 and data[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<HH',data,16)==(1,62),'exact AMD64 ELF ET_REL')
 off=struct.unpack_from('<Q',data,40)[0];sz,count,names=struct.unpack_from('<HHH',data,58);n(sz==64 and 5<=count<=7 and names<count and off+sz*count==len(data),'bounded section table')
 rows=[struct.unpack_from('<IIQQQQIIQQ',data,off+i*sz)for i in range(count)]
 def sec(i):r=rows[i];n(r[4]+r[5]<=off,'bounded section');return data[r[4]:r[4]+r[5]]
 def string(b,i):n(i<len(b) and b.find(b'\0',i)>=i,'valid ELF name');return b[i:b.index(b'\0',i)].decode('ascii')
 namesraw=sec(names);by={string(namesraw,r[0]):i for i,r in enumerate(rows)}
 n(len(by)==count and set(by) in ({'','.strtab','.text','.note.GNU-stack','.symtab'},{'','.strtab','.text','.note.GNU-stack','.eh_frame','.rela.eh_frame','.symtab'}),'only exact closed scalar object sections')
 text=by['.text'];sym=by['.symtab'];stack=by['.note.GNU-stack'];n(rows[text][1:3]==(1,6) and rows[stack][1:3]==(1,0) and not sec(stack),'executable text/nonexec stack only')
 sr=rows[sym];strings=sec(sr[6]);st=sec(sym);n(sr[9]==24 and len(st)%24==0 and len(st)<=96 and st[:24]==bytes(24),'bounded symbol table')
 namesrows=[]
 for k,(name,info,other,idx,value,size) in enumerate(struct.iter_unpack('<IBBHQQ',st)):
  if k==0:continue
  v=string(strings,name);n(idx!=0,'undefined symbol forbidden');namesrows.append((v,info,idx,value,size))
 n(sum(x==(symbol,0x12,text,0,len(sec(text))) for x in namesrows)==1 and all(x[0]==symbol or (x[1]&15) in (3,4) and x[1]>>4==0 for x in namesrows),'exact defined function symbol')
 if '.rela.eh_frame' in by:
  rel=sec(by['.rela.eh_frame']);rr=rows[by['.rela.eh_frame']];n(rr[6]==sym and rr[7]==by['.eh_frame'] and len(rel)==24,'unwind relocation only');o,i,a=struct.unpack('<QQq',rel);n(i&0xffffffff==2 and i>>32<len(st)//24 and o+4<=len(sec(by['.eh_frame'])) and a==0,'local unwind PC32 only');v=struct.unpack_from('<IBBHQQ',st,(i>>32)*24);n(v[3]==text,'unwind relocation to local text only')
 return {'text_bytes':len(sec(text)),'artifact_kind':'ELF64_ET_REL','undefined_symbols':False,'symbol':symbol}
def invoke(a,*,root,here,parse,canon,file_pin,need,publish_files,locate_current):
 # This branch is explicit only. It deliberately does not claim workspace or Gate authority.
 forbidden=('workspace','package','package_entry','library_dir','library_lock','pin','standard','language_profile','core_sha256','root','checked_evidence','native_check_args_file','executable_fuel','native_max_frames')
 need(a.source is not None and all(getattr(a,k,None) is None for k in forbidden) and not any(getattr(a,k,False)for k in ('historical','core_explicit','single_image','native_resource_report')) and a.target in ('x86_64','amd64') and a.emit in (None,'object'),'E_SCOPE','explicit detached source AMD64 object only; no alternate authority/profile/core or fallback')
 level=a.optimization;need(level in ('0','1','2','3','s'),'E_INPUT','exact optimizer level');level='O'+('s'if level=='s'else level)
 root=Path(root).resolve();here=Path(here).resolve();src=Path(os.path.abspath(a.source));out=Path(os.path.abspath(a.output));manifest=Path(os.path.abspath(a.manifest or str(out)+'.manifest.json'))
 need(out!=manifest and all(z.parent.resolve()==z.parent and not z.is_relative_to(root) and not os.path.lexists(z) for z in (out,manifest)),'E_OUTPUT','new distinct external output files only')
 parents={z.parent:ident(z.parent.stat())[:3] for z in (out,manifest)}
 def guard_dest():need(all(p.resolve()==p and ident(p.stat())[:3]==v for p,v in parents.items()) and all(not os.path.lexists(z) for z in (out,manifest)),'E_OUTPUT','output destination changed')
 pins={root/CORE_REL:CORE_SHA,root/ABI_REL:ABI_SHA,PY:PY_SHA,LLVM:LLVM_SHA,**{here/k:v for k,v in PINS.items()}}
 captured={p:capture(p,160*MiB,need,h,keep=False)[1]for p,h in pins.items()}
 b,sid=capture(src,4*MiB,need);source=parse(b);need(type(source)is dict and source.get('schema')==1 and not source.get('constraints'),'E_SCOPE','pure ordinary source schema1 only');program=file_pin(source);raw=canon(source);sh=program['source_sha256']
 # Formal -O route is installed only; detached research source has its own explicit tools.
 pack=here/'PACK-MANIFEST.json';need(os.path.lexists(pack),'E_INSTALL','ordinary LLVM compile requires actual selected installation manifest; use separately labelled source research outside installation')
 mb,packid=capture(pack,32*MiB,need);m=parse(mb);files=m['files']
 selected,rc=locate_current(root,cli=here/'bind')
 need(rc==0 and selected.get('ok') is True and selected.get('current_cli')==str(here/'bind') and m.get('entry')==str((here/'bind').relative_to(root)),'E_INSTALL','actual newest selected CLI identity required; no historical or source-only fallback')
 need(capture(pack,32*MiB,need,packid[1],keep=False)[1]==packid,'E_STALE','manifest changed during current entry verification')
 for p,h in pins.items():
  if p.is_relative_to(root):r=files.get(str(p.relative_to(root)),{});need(r.get('sha256')==h and r.get('bytes')==p.stat().st_size,'E_ENGINE','selected installation member differs')
 cli=here/'bind';r=files.get(str(cli.relative_to(root)),{});_,ci=capture(cli,2*MiB,need,keep=False);need(r.get('sha256')==ci[1]==selected.get('entry_sha256') and r.get('bytes')==cli.stat().st_size,'E_ENGINE','selected CLI differs from manifest');captured[cli]=ci
 adapter=here/'ordinary_llvm_compile.py';r=files.get(str(adapter.relative_to(root)),{});_,ci=capture(adapter,MiB,need,keep=False);need(r.get('sha256')==ci[1] and r.get('bytes')==adapter.stat().st_size,'E_ENGINE','selected optimizer adapter differs from manifest');captured[adapter]=ci;installation='selected_manifest_members_verified'
 def guard():
  for p,old in captured.items():need(capture(p,160*MiB,need,old[1],keep=False)[1]==old,'E_STALE','component changed')
  need(capture(src,4*MiB,need)[1]==sid,'E_STALE','source changed')
  latest,rc=locate_current(root,cli=here/'bind');need(rc==0 and latest==selected,'E_STALE','actual selected installation identity changed')
  need(capture(pack,32*MiB,need,packid[1],keep=False)[1]==packid,'E_STALE','selected manifest changed')
 guard_dest()
 with tempfile.TemporaryDirectory(prefix='bind-llvm-object-') as t:
  w=Path(t).resolve();need(not w.is_relative_to(root),'E_SCOPE','external LLVM scratch required');(w/'source.json').write_bytes(raw);core=root/CORE_REL
  evidence={}
  for op in ('check','translate'):
   rc,b,e=child([core,op,w/'source.json','--expect-source-sha',sh,'--revision','1'],w,need);x=parse(b)
   if rc or not x.get('ok'):return {'ok':False,'program':program,'code':x.get('code','E_COMPILE'),'error':x.get('message','original checker refused'),'core':x},1
   need(not e and x.get('source_sha256')==sh and x.get('independent_transport_verified') is True and (op!='check' or (x.get('effect_mask')==0 and x.get('may_pause') is False and x.get('requires_atomic') is False)),'E_SCOPE','exact original pure checker evidence');evidence[op]=x
  tr=evidence['translate'];ir=tr.get('ir');ibr=canon(ir);ih=H(ibr);signed=signed_transport(ir,tr,evidence,ibr,ih,sh,need)
  (w/'checked.json').write_bytes(ibr);rc,b,e=child([core,'check-ir',w/'checked.json','--expect-ir-sha',ih,'--revision','1'],w,need);x=parse(b);need(rc==0 and not e and x.get('ok') and x.get('independent_transport_verified') is True and x.get('checked_ir_sha256')==x.get('checked_ir_raw_sha256')==ih and x.get('revision')==1 and x.get('effect_mask')==0 and x.get('may_pause') is False and x.get('requires_atomic') is False,'E_PIN','actual independent checked IR refusal');(w/'check-ir.json').write_bytes(canon(x))
  if signed:signed_check_ir(x,ih,need)
  fs=ir['functions']
  if signed:
   scope,data,build,proof,obj=compile_signed_i64_schema4(root=root,here=here,w=w,ir=ir,ih=ih,level=level,captured=captured,files=files,parse=parse,canon=canon,need=need)
  elif len(fs)>1:
   scope,data,build,proof,obj=compile_call_dag(root=root,here=here,w=w,ir=ir,ih=ih,level=level,captured=captured,files=files,parse=parse,canon=canon,need=need)
  else:
   fs=ir['functions'];need(len(fs)==1 and len(fs[0]['code'])<=256,'E_SCOPE','one bounded pure scalar root')
   types=[p['type']for p in fs[0]['ports']];u8={'bits':8,'kind':'int','signed':False};u64={'bits':64,'kind':'int','signed':False}
   if types==[u8] and fs[0]['returns']==u8:args=[here/'llvm_lower_u8.py',w/'checked.json',ih];scope='linear_u8'
   elif types==[u64,u64] and fs[0]['returns']==u64:args=[here/'llvm_lower_u64_cfg.py',root,ih];scope='u64_bool_cfg'
   else:need(False,'E_SCOPE','unsupported scalar ABI; no fallback')
   # Formal first version admits only operation variants actually exercised
   # by the independent source/IR/native research corpus. No fixture IDs.
   def proven_op(i):
    op=i['op']
    if scope=='linear_u8':
     return op in ('const_int','load','end') or (op=='int_binary' and i.get('operator')=='add' and i.get('overflow') in ('wrap','checked'))
    if op in ('const_int','load','bind','jump','jump_false','end'):return True
    if op=='int_binary':return (i.get('overflow')=='wrap' and i.get('operator') in ('add','sub','mul')) or (i.get('overflow')=='checked' and i.get('operator')=='add')
    if op=='int_compare':return i.get('operator') in ('lt','eq')
    if op=='bit_binary':return i.get('operator')=='and'
    return False
   for i in fs[0]['code']:
    need(proven_op(i),'E_TARGET_UNSUPPORTED','LLVM optimization scope has no verified operation variant: '+i['op']+' at '+i['path'])
   for cmd in ([PY,'-I','-S','-B',*args],[PY,'-I','-S','-B',here/'llvm_build_one.py',level]):
    rc,b,e=child(cmd,w,need);need(rc==0 and not e,'E_TARGET_UNSUPPORTED','checked LLVM lowering or compiler refused: '+(e+b).decode(errors='replace')[-1024:])
   build=parse((w/'build.json').read_bytes());proof=parse((w/'lower-proof.json').read_bytes());data=(w/(level+'.o')).read_bytes();n=build['builds'];sym='bind_'+H(fs[0]['id'].encode())[:24]
   need(build['version']==[19,1,7] and build['library_sha256']==LLVM_SHA and len(n)==1 and n[0]['level']==level and n[0]['pipeline']=='default<'+level+'>' and n[0]['verified_before_after'] is True and n[0]['object_sha256']==H(data) and proof['ir_sha256']==ih and proof['symbol']==sym and [r['pc']for r in proof['ops']]==list(range(len(fs[0]['code']))),'E_PIN','LLVM build/proof identity differs')
   obj=elf(data,sym,need)
  guard();guard_dest();receipt={'schema':'bind-llvm-checked-scalar-object-v1','program':program,'checked_ir_sha256':ih,'core_sha256':CORE_SHA,'target':'linux-x86_64','abi':'Bind checked scalar carriers, valid aligned disjoint out/fuel, native status/out/fuel only','optimization':level,'backend':'LLVM 19.1.7','installation_scope':installation,'scope':scope,'approval_granted':False,'gate_run':False,'new_authority':False,'runtime_execution':False,'build':build,'lowering':proof,'object':obj,'target_file_sha256':H(data)};mb=canon(receipt)+b'\n';publish_files([(out,data),(manifest,mb)]);need(H(out.read_bytes())==H(data)and H(manifest.read_bytes())==H(mb),'E_OUTPUT','published artifact identity differs')
  return {'ok':True,'status':'compiled_llvm_object','program':program,'optimization':level,'backend':'LLVM 19.1.7','installation_scope':installation,'object':str(out),'object_sha256':H(data),'manifest':str(manifest),'manifest_sha256':H(mb),'checked_ir_sha256':ih,'text_bytes':obj['text_bytes'],'approval_granted':False,'runtime_execution':False},0

def compile_call_dag(*,root,here,w,ir,ih,level,captured,files,parse,canon,need):
 # New-only genuine checked pure scalar multi-function path. Old single
 # definitions never capture the new files or invoke this function.
 fs=ir['functions'];need(type(ir.get('source_schema'))is int and ir['source_schema']==1 and 2<=len(fs)<=8 and sum(len(f['code'])for f in fs)<=1024,'E_SCOPE','bounded closed ordinary scalar call DAG only')
 component={here/'llvm_lower_call_dag.py':'ef799186015641084a63d5ed8f7c774177939ebd2428871c4224f44dd11c49e0',here/'llvm_call_dag_elf.py':'8b2c60767990b0056f51c126f2626305149872e102387b45e54d552317494d4d',here/'llvm_call_dag_stack.py':'afd79e1e67932694b7cd64df4a795f77bd7a055c716fbd5ed0caaf3a549f9c84',Path('/usr/bin/x86_64-linux-gnu-objdump'):'96afb8521834982d0e711b5d6e9785252bf82129fb0106b93a6bd54d83fae11f'}
 for p,h in component.items():
  z=capture(p,16*MiB,need,h,keep=False)[1]
  if files is not None and p.is_relative_to(root):
   r=files.get(str(p.relative_to(root)),{});need(r.get('sha256')==h and r.get('bytes')==p.stat().st_size and r.get('mode')==oct(stat.S_IMODE(p.stat().st_mode)),'E_ENGINE','exact selected DAG optimizer member differs')
  need(p not in captured and z[0][:2] not in {v[0][:2]for v in captured.values()},'E_ENGINE','distinct exact DAG component')
  captured[p]=z
 def command(argv):
  rc,b,e=child(argv,w,need);need(rc==0 and not e,'E_TARGET_UNSUPPORTED','checked scalar call DAG lowering/object/stack refused: '+(e+b).decode(errors='replace')[-1024:]);return b
 command([PY,'-I','-S','-B',here/'llvm_lower_call_dag.py',root,ih])
 command([PY,'-I','-S','-B',here/'llvm_build_one.py',level])
 target=w/(level+'.o');data=target.read_bytes();build=parse((w/'build.json').read_bytes());proof=parse((w/'lower-proof.json').read_bytes());n=build['builds'];sym='bind_'+H(fs[ir['entry']]['id'].encode())[:24]
 actual=[(r['function_index'],r['function_id'],r['pc'],r['path'],r['op'],r.get('target_index'),r.get('stable_port_edges'))for r in proof['ops']]
 expected=[(f['index'],f['id'],i['pc'],i['path'],i['op'],i['a'] if i['op']=='call'else None,i['edges']if i['op']=='call'else None)for f in fs for i in f['code']]
 need(build['version']==[19,1,7] and build['library_sha256']==LLVM_SHA and len(n)==1 and n[0]['level']==level and n[0]['pipeline']=='default<'+level+'>' and n[0]['verified_before_after'] is True and n[0]['object_sha256']==H(data) and proof['ir_sha256']==ih and proof['symbol']==sym and proof['entry']==ir['entry'] and proof['scope']=='detached_pure_checked_scalar_call_dag' and actual==expected,'E_PIN','actual checked whole DAG proof differs')
 obj=parse(command([PY,'-I','-S','-B',here/'llvm_call_dag_elf.py',target,sym]));need(obj['object_sha256']==H(data) and obj['root']==sym and obj['no_undefined']is obj['nonexecutable_stack']is True,'E_ENGINE','actual DAG ELF identity')
 (w/'dag-elf.json').write_bytes(canon(obj));dis=command([Path('/usr/bin/x86_64-linux-gnu-objdump'),'-dw','--section=.text',target]);(w/'dag-disasm.txt').write_bytes(dis)
 stack=parse(command([PY,'-I','-S','-B',here/'llvm_call_dag_stack.py',target,w/'dag-elf.json',w/'dag-disasm.txt']))
 need(stack['object_sha256']==H(data)and stack['schema']=='bind-llvm-scalar-dag-stack-proof-v1'and type(stack['maximum_bytes_including_root_return'])is int and 0<stack['maximum_bytes_including_root_return']<=4096,'E_ENGINE','actual DAG machine stack proof')
 obj.update({'artifact_kind':'ELF64_ET_REL','undefined_symbols':False,'symbol':sym,'machine_stack_proof':stack,'disassembly_sha256':H(dis)})
 return 'closed_i32_u64_call_dag',data,build,proof,obj

def signed_transport(ir,tr,evidence,ibr,ih,sh,need):
 # Only genuine original mixed scalar schema4 enters the additive route.
 if type(ir)is dict and type(ir.get('schema'))is int and ir['schema']==4:
  need(len(ibr)<=MiB and ih==tr.get('checked_ir_sha256')==evidence['check'].get('checked_ir_sha256') and tr.get('checked_ir_serializable') is True and set(ir)=={'schema','entry','functions','imports'} and ir['imports']==[],'E_SCOPE','exact original pure mixed scalar checked schema4')
  for x in (evidence['check'],tr):
   need(x.get('admission_profile')=='source_checked_then_independently_verified_mixed_scalar_ir' and x.get('source_kind')=='source_graph' and x.get('source_schema')==x.get('input_schema')==1 and x.get('revision')==1 and x.get('source_sha256')==x.get('input_raw_sha256')==sh and x.get('independent_transport_verified') is True,'E_PIN','exact original mixed scalar source admission')
  return True
 # Preserve previous schema5 predicate and diagnostics byte-for-byte.
 need(len(ibr)<=MiB and ih==tr.get('checked_ir_sha256')==evidence['check'].get('checked_ir_sha256') and tr.get('checked_ir_serializable') is True and type(ir)is dict and ir.get('schema')==5 and ir.get('imports')==ir.get('constraints')==ir.get('atomic_regions')==[],'E_SCOPE','exact narrow original checked schema5')
 return False

def signed_check_ir(x,ih,need):
 need(x.get('input_schema')==4 and x.get('source_kind')=='checked_ir_only' and 'source_sha256' in x and x['source_sha256'] is None and 'source_schema' in x and x['source_schema'] is None and x.get('input_raw_sha256')==ih,'E_PIN','actual original mixed checked transport')

def compile_signed_i64_schema4(*,root,here,w,ir,ih,level,captured,files,parse,canon,need):
 # Trusted checked source only. No fixture IDs or alternative backend fallback.
 fs=ir['functions'];need(ir['schema']==4 and 2<=len(fs)<=8 and sum(len(f['code'])for f in fs)<=1024,'E_SCOPE','bounded closed signed scalar call DAG only')
 verifier='llvm_signed_i64_o0_stack.py' if level=='O0' else 'llvm_signed_i64_optimized_stack.py'
 component={
  here/'llvm_lower_signed_i64_schema4.py':'b8b8309474756a3541674e284c684d4a09c329f93d966fa4e2851bf024c29d23',
  root/'bind-native-mixed-next/src/mixed_admission.py':'79cdfaad72f00de888b1988261c5e07437b34d3b2c6058a84f8cd70c8558c41b',
  here/'llvm_call_dag_elf.py':'8b2c60767990b0056f51c126f2626305149872e102387b45e54d552317494d4d',
  Path('/usr/bin/x86_64-linux-gnu-objdump'):'96afb8521834982d0e711b5d6e9785252bf82129fb0106b93a6bd54d83fae11f'}
 if level=='O0':component[here/verifier]='dfb60933d17b44392d20229b6be39255e36fea3cdea73da732b4ace5f9cf49b7'
 else:
  component.update({here/verifier:'6be422b227360219291a85d5ac52c9ed8fc5488af4229410636349068fd52d80',here/'machine_cfg.py':'47ae456df7c9307f3cc6e5f4c17f63c0b3fbe822e4306fdd39d043325030eeb8',here/'machine_facts.py':'7f9f3fce942e1a0ea20fe630ee9bf86ec860c3b61e4db29172f434a8d900fc75'})
 for p,h in component.items():
  z=capture(p,16*MiB,need,h,keep=False)[1]
  if files is not None and p.is_relative_to(root):
   r=files.get(str(p.relative_to(root)),{});need(r.get('sha256')==h and r.get('bytes')==p.stat().st_size and r.get('mode')==oct(stat.S_IMODE(p.stat().st_mode)),'E_ENGINE','exact selected signed optimizer member differs')
  need(p not in captured and z[0][:2] not in {v[0][:2]for v in captured.values()},'E_ENGINE','distinct exact signed optimizer component')
  captured[p]=z
 def command(argv,verification=False):
  rc,b,e=child(argv,w,need,verification=verification);need(rc==0 and not e,'E_TARGET_UNSUPPORTED','checked signed scalar DAG lowering/object/stack refused: '+(e+b).decode(errors='replace')[-1024:]);return b
 command([PY,'-I','-S','-B',here/'llvm_lower_signed_i64_schema4.py',root,ih])
 command([PY,'-I','-S','-B',here/'llvm_build_one.py',level])
 target=w/(level+'.o');data=target.read_bytes();build=parse((w/'build.json').read_bytes());proof=parse((w/'lower-proof.json').read_bytes());n=build['builds'];sym='bind_'+H(fs[ir['entry']]['id'].encode())[:24]
 actual=[(r['function_index'],r['function_id'],r['pc'],r['path'],r['op'],r.get('target_index'),r.get('stable_port_edges'))for r in proof['ops']]
 expected=[(f['index'],f['id'],i['pc'],i['path'],i['op'],i['a'] if i['op']=='call'else None,i['edges']if i['op']=='call'else None)for f in fs for i in f['code']]
 need(build['version']==[19,1,7] and build['library_sha256']==LLVM_SHA and len(n)==1 and n[0]['level']==level and n[0]['pipeline']=='default<'+level+'>' and n[0]['verified_before_after'] is True and n[0]['object_sha256']==H(data) and proof['ir_sha256']==ih and proof['symbol']==sym and proof['entry']==ir['entry'] and proof['scope']=='detached_pure_checked_signed_i64_schema4_call_dag' and actual==expected and all(r['tick']=='volatile load/check/store' for r in proof['ops']) and type(proof['static_max_depth'])is int and 1<=proof['static_max_depth']<=8 and type(proof['independent_original_static_stack_bound'])is int and proof['independent_original_static_stack_bound']>0,'E_PIN','actual checked whole signed DAG proof differs')
 obj=parse(command([PY,'-I','-S','-B',here/'llvm_call_dag_elf.py',target,sym]));need(obj['object_sha256']==H(data) and obj['root']==sym and obj['no_undefined']is obj['nonexecutable_stack']is True,'E_ENGINE','actual signed DAG ELF identity')
 (w/'dag-elf.json').write_bytes(canon(obj));dis=command([Path('/usr/bin/x86_64-linux-gnu-objdump'),'-dw','--section=.text',target]);(w/'dag-disasm.txt').write_bytes(dis)
 stack=parse(command([PY,'-I','-S','-B',here/verifier,target,w/'dag-elf.json',w/'dag-disasm.txt'],verification=True))
 need(stack['object_sha256']==H(data) and stack['schema']=='bind-llvm-scalar-dag-stack-proof-v1' and type(stack['maximum_bytes_including_root_return'])is int and 0<stack['maximum_bytes_including_root_return']<=4096 and type(stack.get('signed_division_guards'))is list and (level=='O0' or type(stack.get('division_fact_proofs'))is dict),'E_ENGINE','actual signed DAG machine stack/division proof')
 obj.update({'artifact_kind':'ELF64_ET_REL','undefined_symbols':False,'symbol':sym,'machine_stack_proof':stack,'disassembly_sha256':H(dis),'checked_transport_schema':4,'machine_verifier':{'name':verifier,'sha256':component[here/verifier]},'signed_carrier_contract':{'output':'i64','fuel':'u32','status':{'success':0,'overflow':1,'budget':2,'invalid_carriers':3,'divide_zero':4},'valid_accessible_aligned_disjoint_pointers_required':True,'general_c_abi':False}})
 return 'closed_signed_i64_checked_schema4_call_dag',data,build,proof,obj
