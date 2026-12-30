"""Project build adapter for exact accepted pure schema5 direct scalar objects.
The only constructed assembly is an isolated, trusted ABI test caller; the
application object is emitted directly by the pinned existing V93 backend.
"""
import hashlib,json,os,pathlib,re,struct,subprocess,sys,tempfile
CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
TARGET='bind-v93-freestanding-width-object/'
EMITTER='e237cf72d0530c4a516d47df864f263b4cfe12e075ccedf1dbf935afdbda9f1a'
ADMISSION='286d5dc1a060a715063eed297c270114f581f0801db396882333ff59aa99ca80'
TOOLS={'/usr/bin/as':'07dd8551ea0aa065975e4dddb8e1bb7dc308d12d54eca22c3858db79467c7cb9', # replaced by exact actual pin below
 '/usr/bin/ld':'d2766988b6a1b1d1518cdc09242e726d1f24e151e16410ada3092b11ffd9081b',
 '/usr/bin/nm':'ddb55c0685721bf494aa2d090056b8b32a40614ad4464b305896f527d882c3c1',
 '/usr/bin/readelf':'4a387d80a70e6e97ef940a666fab59d5c38e7cf19ff907192fa983cb8505a7de'}
PROFILES=('standard-0.1-workbench-direct-large','standard-0.1-workbench-direct-large-locked')
FUEL=15_000_000 # Same existing ordinary BundleEngine.run budget, unchanged.
U64=(1<<64)-1
class Error(ValueError):
 def __init__(self,code,msg):super().__init__(msg);self.code=code
def need(ok,code,msg):
 if not ok:raise Error(code,msg)
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(x):return hashlib.sha256(canon(x)).hexdigest()
def h(b):return hashlib.sha256(b).hexdigest()
def fh(p):return h(pathlib.Path(p).read_bytes())
def carrier(t,v):
 if t=='bool':
  need(type(v)is bool,'E_TARGET_UNSUPPORTED','exact Boolean case value required');return int(v)
 if t=='i64':
  need(type(v)is int and -(1<<63)<=v<(1<<63),'E_TARGET_UNSUPPORTED','exact signed64 case value required');return v&U64
 need(type(t)is dict and t.get('kind')=='int'and t.get('bits')in (32,64) and t.get('signed')is False and set(t)=={'kind','bits','signed'},'E_TARGET_UNSUPPORTED','exact narrow target case type')
 need(type(v)is dict and set(v)=={'type','bits_hex'}and v['type']==t and type(v['bits_hex'])is str and re.fullmatch('[0-9a-f]{'+str(t['bits']//4)+'}',v['bits_hex'])is not None,'E_TARGET_UNSUPPORTED','exact explicit typed unsigned case bits required')
 return int(v['bits_hex'],16)
def checked_tools():
 need(all(pathlib.Path(p).is_file()and fh(p)==v for p,v in TOOLS.items()),'E_ENGINE','exact known local assembler/linker/audit tools differ; no fallback')
def call(cmd,work,timeout=60,as_json=False):
 env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C','PYTHONDONTWRITEBYTECODE':'1'}
 try:z=subprocess.run(list(map(str,cmd)),cwd=work,env=env,capture_output=True,timeout=timeout)
 except subprocess.TimeoutExpired:raise Error('E_TIMEOUT','actual freestanding build or business test timed out; no publish')
 need(len(z.stdout)<=8*1024*1024 and len(z.stderr)<=1024*1024,'E_RESOURCE','actual target command response exceeds scope')
 if as_json:
  try:r=json.loads(z.stdout)
  except (ValueError,UnicodeError):raise Error('E_ENGINE','target compiler/checker returned no valid receipt')
  need(type(r)is dict and type(r.get('ok'))is bool and (z.returncode==0)==r['ok'],'E_ENGINE','target compiler/checker receipt status mismatch')
  if not r['ok']:raise Error(r.get('code','E_TARGET_UNSUPPORTED'),r.get('error',r.get('message','actual compiler rejected')))
  return r
 need(z.returncode==0,'E_TARGET_UNSUPPORTED','actual native build/test refused: '+z.stderr.decode('utf8','replace')[-3000:])
 return z.stdout
def gate_caller(rows):
 # Trusted little no-libc test-only caller. It feeds exact case carriers and
 # collects actual status, remaining fuel, output in little-endian rows.
 # No expected business values appear in the assembly and no user program
 # logic is lowered here. 128B caller area has 96B for stack args, out/fuel
 # cells and one 16B report. SysV alignment before every CALL is 16 bytes.
 lines=['.text','.globl _start','.type _start,@function','_start:','andq $-16,%rsp','subq $128,%rsp']
 regs=['%rdx','%rcx','%r8','%r9']
 for row in rows:
  name=row['symbol'];args=row['carriers']
  need(re.fullmatch(r'bind_[0-9a-f]{24}',name)is not None and len(args)<=16 and all(type(v)is int and 0<=v<=U64 for v in args),'E_TARGET_UNSUPPORTED','exact bounded scalar case ABI')
  lines+=['movabsq $0xdeadbeefcafef00d,%rax','movq %rax,96(%rsp)',f'movl ${FUEL},104(%rsp)','leaq 96(%rsp),%rdi','leaq 104(%rsp),%rsi']
  for i,v in enumerate(args):
   if i<4:lines.append(f'movabsq $0x{v:016x},{regs[i]}')
   else:lines +=[f'movabsq $0x{v:016x},%rax',f'movq %rax,{(i-4)*8}(%rsp)']
  lines+=[f'call {name}','movl %eax,112(%rsp)','movl 104(%rsp),%eax','movl %eax,116(%rsp)','movq 96(%rsp),%rax','movq %rax,120(%rsp)','movl $1,%eax','movl $1,%edi','leaq 112(%rsp),%rsi','movl $16,%edx','syscall','cmpq $16,%rax','jne .Lfailed_write']
 lines+=['xorl %edi,%edi','movl $60,%eax','syscall','ud2','.Lfailed_write:','movl $125,%edi','movl $60,%eax','syscall','ud2','.size _start,.-_start','.section .note.GNU-stack,"",@progbits','']
 return '\n'.join(lines).encode()
def compile(a,result,q,workspace,*,Workspace,exact_config,read_json,publish_files):
 w=None;published=False
 try:
  need(Workspace is not None and exact_config is not None and read_json is not None and publish_files is not None,'E_ENGINE','actual public project authority and publisher required')
  need(not a.single_image,'E_INPUT','freestanding-object is not a multi-entry executable image')
  root=pathlib.Path(result['root']);out=a.output.absolute();manifest=(a.manifest or pathlib.Path(str(out)+'.manifest.json')).absolute()
  need(out.suffix=='.o' and out!=manifest and all(p.parent.is_dir()and p.parent.resolve()==p.parent and not p.resolve().is_relative_to(root)and not os.path.lexists(p)for p in (out,manifest)),'E_OUTPUT','choose new .o and distinct manifest outside the installed kit; no overwrite')
  emitter=q.verified_pack_file(root,result['current_cli'],TARGET+'freestanding_emit.py')
  admission=q.verified_pack_file(root,result['current_cli'],TARGET+'freestanding_admission.py')
  need(fh(emitter)==EMITTER and fh(admission)==ADMISSION,'E_ENGINE','exact proven freestanding components unavailable')
  cfg=exact_config(workspace)
  need(cfg.get('kind')=='flat' and cfg.get('edit_profile')in PROFILES and cfg.get('core_sha256')==CORE and 'definition_clone_editor_sha256'not in cfg,'E_SCOPE','exact ordinary direct pure current accepted workspace only, no alternate execution/editor authority')
  w=Workspace(cfg,write=False)
  from standard_direct_large import DirectProfile
  from standard_locked_project import LockedDirectProfile
  need(type(w.impl.profile)in (DirectProfile,LockedDirectProfile),'E_SCOPE','exact original ordinary direct project adapter only')
  pin=read_json(a.pin);need(pin==w.head_pin(),'E_STALE','current exact accepted ProgramPin required; historical or foreign Pin refused')
  s=w.read(pin);source=s['source'];eng=w.impl.profile.engine;policy=w.impl.policy;eng.verify_pins()
  need(sha(source)==pin['source_sha256']and eng.core_sha==CORE and policy.doc.get('ordinary_rule_pins') is None and 'execution'not in policy.doc and source.get('role_scope')==[] and source.get('types')=={} and not source.get('constraints'),'E_SCOPE','only exact pure role-free scalar ordinary graph and independent positive cases')
  p=eng.prepare(source,pin['revision']);gate=eng.verify(source,p)
  need(sha(gate)==sha(s['gate']) and gate['spec_sha']==policy.hash,'E_GATE','fresh original entire independent Gate differs')
  transport=eng.lower(source);tr=eng.call(transport,pin['revision'],'translate');ir=tr['ir'];digest=sha(ir);ck=gate['checked']
  need(sha(transport)==tr['source_sha256']==gate['transport_source_sha256']==ck['source_sha256']and digest==tr['checked_ir_sha256']==ck['checked_ir_sha256']and tr['resolved_graph_sha256']==ck['resolved_graph_sha256'] and tr['independent_transport_verified']is True and ir.get('schema')==5 and ir.get('imports')==ir.get('constraints')==ir.get('atomic_regions')==[],'E_TARGET_UNSUPPORTED','exact original pure schema5 checked wire required')
  need(len(canon(ir))<=4*1024*1024,'E_RESOURCE','checked scalar IR exceeds existing object scope')
  checked_tools()
  with tempfile.TemporaryDirectory(prefix='bind-project-freestanding-')as td:
   work=pathlib.Path(td);ip=work/'checked.json';ip.write_bytes(canon(ir));obj=work/'object.o';mf=work/'emitter.json'
   emitted=call([sys.executable,'-I','-B',emitter,'--kit',root,'--ir',ip,'--expect-ir-sha',digest,'--output',obj,'--manifest',mf],work,as_json=True)
   om=read_json(mf);binary=obj.read_bytes()
   need({k:v for k,v in emitted.items()if k!='ok'}==om and om['checked_ir_sha256']==om['ir_raw_sha256']==digest and om['object_sha256']==h(binary)and om['core_sha256']==CORE and om['audit']['undefined_symbols']==0 and om['audit']['executable_stack'] is False and om['static_max_internal_stack_bytes']<=4096,'E_PIN','actual exact freestanding object/receipt/scope mismatch')
   need(binary[:6]==b'\x7fELF\x02\x01'and struct.unpack_from('<HH',binary,16)==(1,62),'E_LINK','actual expected AMD64 ET_REL')
   symbols=om['symbols'];rows=[];irs=[]
   need(len(gate['cases'])==len(policy.doc['cases']) and len(gate['cases'])<=256,'E_GATE','original case table mismatch')
   for i,(case,gc) in enumerate(zip(policy.doc['cases'],gate['cases'])):
    need(case['entry']in symbols,'E_TARGET_UNSUPPORTED','original business case entry not captured by emitted object')
    f=symbols[case['entry']]
    need(set(case['args'])==set(f['ports']) and len(f['ports'])==len(f['types']),'E_GATE','original exact case signature differs')
    data=[carrier(t,case['args'][k])for k,t in zip(f['ports'],f['types'])]
    expected=carrier(f['returns'],case['expected']);actual=gc['actual']
    need(gc['id']==case['id'] and gc['entry']==case['entry']and gc['args_sha256']==sha(case['args'])and gc['expected_sha256']==gc['actual_sha256']==sha(case['expected']) and actual['ok'] and sha(actual['value'])==sha(case['expected'])and actual['checked_ir_sha256']==digest and type(actual['steps'])is int and 0<actual['steps']<=FUEL,'E_GATE','original independent case witness mismatch')
    ap=work/'case.json';ap.write_bytes(canon(case['args']))
    ri=call([eng.core,'run-ir',ip,'--expect-ir-sha',digest,'--entry',case['entry'],'--revision',str(pin['revision']),'--budget',str(FUEL),'--args-file',ap],work,as_json=True)
    need(ri['independent_transport_verified']is True and ri['checked_ir_sha256']==ri['checked_ir_raw_sha256']==digest and ri['entry']==case['entry']and ri['revision']==pin['revision'] and ri['steps']==actual['steps'] and sha(ri['value'])==sha(case['expected']),'E_VALIDATOR','independent checked IR differs from original approved case')
    rows.append({'symbol':f['symbol'],'carriers':data,'expected_bits':expected,'steps':actual['steps']})
    irs.append({'id':case['id'],'entry':case['entry'],'args_sha256':gc['args_sha256'],'expected_sha256':gc['expected_sha256'],'independent_ir_receipt_sha256':sha(ri),'original_vm_steps':actual['steps'],'ir_steps':ri['steps']})
   asm=work/'gate-caller.S';asm.write_bytes(gate_caller(rows));caller=work/'gate-caller.o';exe=work/'gate-check.elf'
   call(['/usr/bin/as','--64','-o',caller,asm],work)
   trace=call(['/usr/bin/ld','-static','-nostdlib','--no-undefined','-z','noexecstack','-e','_start','-t','-o',exe,caller,obj],work).decode('utf8').splitlines()
   need(trace==[str(caller),str(obj)],'E_LINK','actual gate link must contain test caller and application object only')
   need(not call(['/usr/bin/nm','-u',obj],work).strip()and not call(['/usr/bin/nm','-u',exe],work).strip(),'E_LINK','unexpected undefined symbols')
   elf=call(['/usr/bin/readelf','-h','-l','-d','-W',exe],work).decode('utf8')
   need('There is no dynamic section in this file.'in elf and 'INTERP'not in elf and '(NEEDED)'not in elf,'E_LINK','gate test executable unexpectedly depends on loader/runtime')
   raw=call([exe],work,timeout=60)
   need(len(raw)==16*len(rows),'E_VALIDATOR','actual direct object gate case receipt count differs')
   for i,row in enumerate(rows):
    status,remaining,value=struct.unpack_from('<IIQ',raw,i*16)
    need(status==0 and remaining==FUEL-row['steps']and value==row['expected_bits'],'E_VALIDATOR','actual direct machine object differs from original independent business case '+irs[i]['id'])
    irs[i].update({'actual_status':status,'actual_out_bits_hex':f'{value:016x}','actual_fuel_remaining':remaining,'actual_machine_steps':FUEL-remaining})
   checked_tools();eng.verify_pins()
   need(w.head_pin()==pin and w.read(pin)==s and fh(emitter)==EMITTER and fh(admission)==ADMISSION and fh(ip)==digest and fh(obj)==om['object_sha256'],'E_STALE','exact accepted authority or compiler input changed during build; no publish')
   result_doc={'schema':'bind-project-freestanding-object-v1','target':'freestanding-object','program':pin,'source_sha256':pin['source_sha256'],'transport_source_sha256':sha(transport),'checked_ir_sha256':digest,'approved_spec_sha256':policy.hash,'original_gate_sha256':sha(gate),'native_object':om,'artifact_sha256':h(binary),'all_original_cases_actual':irs,'gate_test_fuel':FUEL,'gate_test_caller_sha256':fh(asm),'gate_test_caller_object_sha256':fh(caller),'gate_test_static_elf_sha256':fh(exe),'gate_test_actual_link_inputs':['trusted test caller object','direct application object'],'gate_test_actual_report_sha256':h(raw),'gate_test_tools':TOOLS,'scope':'derived checked AMD64 ET_REL, not an executable or actual Linux kernel ABI; no VM/libc/Python dependency when linked by caller; trusted no-libc USER-MODE Gate test only'}
   mb=canon(result_doc)+b'\n';publish_files([(out,binary),(manifest,mb)]);published=True
   need(fh(out)==h(binary)and fh(manifest)==h(mb),'E_OUTPUT','actual published artifacts no longer match checked receipt')
  return {'ok':True,'target':'freestanding-object','output':str(out),'manifest':str(manifest),'artifact_sha256':h(binary),'manifest_sha256':h(mb),'program':pin,'checked_ir_sha256':digest,'native_case_count':len(irs),'static_max_internal_stack_bytes':om['static_max_internal_stack_bytes'],'entry_symbol':symbols[om['entry']]['symbol'],'abi':om['abi'],'scope':result_doc['scope']},0
 except Exception as e:return {'ok':False,'code':getattr(e,'code','E_TARGET_UNSUPPORTED'),'error':str(e),'published':published,'publication_verified':False},1
 finally:
  if w is not None:w.close()
