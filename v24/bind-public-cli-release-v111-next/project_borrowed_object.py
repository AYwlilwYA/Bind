"""Ordinary accepted Bind project -> direct borrowed byte-span object.
The original approved policy remains authoritative; all its cases run by
original Gate, independent IR, and actual direct machine object before publish.
Only the isolated test caller assembles approved argument bytes.
"""
import hashlib,json,os,pathlib,re,struct,subprocess,sys,tempfile
_COMMON='77fd5cde19862bb030b3ab04d00bf038423c5fdd864b8e74228cf0029baff73f'
here=pathlib.Path(__file__).resolve().parent
if hashlib.sha256((here/'project_freestanding.py').read_bytes()).hexdigest()!=_COMMON:raise RuntimeError('exact original freestanding project helper differs')
from project_freestanding import Error,need,canon,sha,h,fh,carrier,checked_tools,call,PROFILES,FUEL,CORE,TOOLS,U64
TARGET='bind-v118-borrowed-byte-object/'
PINS={'borrowed_admission.py':'d2b362ad5a92ab5591403d9ae69e570869e66a8dd9c14ebf925b21a673ffb91d','borrowed_source_admission.py':'d758239d6846f441b667d726e1121531c79c33da8641c871a9d586749f414ebb','borrowed_emit.py':'b9095abbb1ab099b271a4a0061d2fe6bd9cc0409066473530a93a98a00dec10f'}
U8={'kind':'int','bits':8,'signed':False};SPAN={'list':U8}
MAX_SPAN=4096;MAX_TOTAL_CASE_BYTES=65536
def span(v):
 need(type(v)is list and len(v)<=MAX_SPAN,'E_TARGET_UNSUPPORTED','exact bounded byte-list policy argument')
 b=bytearray()
 for x in v:
  need(type(x)is dict and set(x)=={'type','bits_hex'}and x['type']==U8 and type(x['bits_hex'])is str and re.fullmatch('[0-9a-f]{2}',x['bits_hex'])is not None,'E_TARGET_UNSUPPORTED','exact unsigned8 policy byte')
  b.append(int(x['bits_hex'],16))
 return bytes(b)
def gate_caller(rows):
 # Test-only assembly creates actual caller-owned read-only bytes from the
 # existing approved values. Application machine object does NOT copy them.
 # No expected output or business logic in this generated test caller.
 lines=['.text','.globl _start','.type _start,@function','_start:','andq $-16,%rsp','subq $128,%rsp'];data=[];regs=['%rdx','%rcx','%r8','%r9'];total=0
 for i,row in enumerate(rows):
  name=row['symbol'];args=row['carriers']
  need(re.fullmatch(r'bind_[0-9a-f]{24}',name)is not None and len(args)<=4,'E_TARGET_UNSUPPORTED','exact bounded borrowed case ABI')
  lines+=['movabsq $0xdeadbeefcafef00d,%rax','movq %rax,96(%rsp)',f'movl ${FUEL},104(%rsp)','leaq 96(%rsp),%rdi','leaq 104(%rsp),%rsi']
  for j,v in enumerate(args):
   if type(v)is bytes:
    total+=len(v);need(len(v)<=MAX_SPAN and total<=MAX_TOTAL_CASE_BYTES,'E_RESOURCE','original approved byte-case data exceeds target test caller bound')
    if not v:lines.append(f'xorq {regs[j]},{regs[j]}')
    else:
     label=f'.Lbytes_{i}_{j}';lines.append(f'leaq {label}(%rip),{regs[j]}');data.append(label+':')
     for k in range(0,len(v),32):data.append('.byte '+','.join(str(x)for x in v[k:k+32]))
   else:
    need(type(v)is int and 0<=v<=U64,'E_TARGET_UNSUPPORTED','exact scalar case carrier')
    lines.append(f'movabsq $0x{v:016x},{regs[j]}')
  lines += [f'call {name}','movl %eax,112(%rsp)','movl 104(%rsp),%eax','movl %eax,116(%rsp)','movq 96(%rsp),%rax','movq %rax,120(%rsp)','movl $1,%eax','movl $1,%edi','leaq 112(%rsp),%rsi','movl $16,%edx','syscall','cmpq $16,%rax','jne .Lfailed_write']
 lines+=['xorl %edi,%edi','movl $60,%eax','syscall','ud2','.Lfailed_write:','movl $125,%edi','movl $60,%eax','syscall','ud2','.size _start,.-_start','.section .rodata,"a",@progbits']+data+['.section .note.GNU-stack,"",@progbits','']
 return '\n'.join(lines).encode()
def compile(a,result,q,workspace,*,Workspace,exact_config,read_json,publish_files):
 w=None;published=False
 try:
  need(Workspace is not None and exact_config is not None and read_json is not None and publish_files is not None,'E_ENGINE','actual public project authority and publisher required')
  need(not a.single_image,'E_INPUT','freestanding-borrowed-object is not a multi-entry executable image')
  root=pathlib.Path(result['root']);out=a.output.absolute();manifest=(a.manifest or pathlib.Path(str(out)+'.manifest.json')).absolute()
  need(out.suffix=='.o' and out!=manifest and all(p.parent.is_dir()and p.parent.resolve()==p.parent and not p.resolve().is_relative_to(root)and not os.path.lexists(p)for p in (out,manifest)),'E_OUTPUT','choose new .o and distinct manifest outside the installed kit; no overwrite')
  files={n:q.verified_pack_file(root,result['current_cli'],TARGET+n)for n in PINS}
  need(all(fh(files[n])==v for n,v in PINS.items()),'E_ENGINE','exact reviewed borrowed machine components unavailable')
  emitter=files['borrowed_emit.py']
  cfg=exact_config(workspace)
  need(cfg.get('kind')=='flat' and cfg.get('edit_profile')in PROFILES and cfg.get('core_sha256')==CORE and 'definition_clone_editor_sha256'not in cfg,'E_SCOPE','exact ordinary direct pure current accepted workspace only, no alternate execution/editor authority')
  w=Workspace(cfg,write=False)
  from standard_direct_large import DirectProfile
  from standard_locked_project import LockedDirectProfile
  need(type(w.impl.profile)in (DirectProfile,LockedDirectProfile),'E_SCOPE','exact original ordinary direct project adapter only')
  pin=read_json(a.pin);need(pin==w.head_pin(),'E_STALE','current exact accepted ProgramPin required; historical or foreign Pin refused')
  s=w.read(pin);source=s['source'];eng=w.impl.profile.engine;policy=w.impl.policy;eng.verify_pins()
  need(sha(source)==pin['source_sha256']and eng.core_sha==CORE and policy.doc.get('ordinary_rule_pins') is None and 'execution'not in policy.doc and source.get('role_scope')==[] and source.get('types')=={} and not source.get('constraints'),'E_SCOPE','only exact pure role-free borrowed ordinary graph and independent positive cases')
  p=eng.prepare(source,pin['revision']);gate=eng.verify(source,p)
  need(sha(gate)==sha(s['gate']) and gate['spec_sha']==policy.hash,'E_GATE','fresh original entire independent Gate differs')
  transport=eng.lower(source);tr=eng.call(transport,pin['revision'],'translate');ir=tr['ir'];digest=sha(ir);ck=gate['checked']
  need(sha(transport)==tr['source_sha256']==gate['transport_source_sha256']==ck['source_sha256']and digest==tr['checked_ir_sha256']==ck['checked_ir_sha256']and tr['resolved_graph_sha256']==ck['resolved_graph_sha256'] and tr['independent_transport_verified']is True and ir.get('schema')==5 and ir.get('imports')==ir.get('constraints')==ir.get('atomic_regions')==[],'E_TARGET_UNSUPPORTED','exact original pure schema5 checked wire required')
  need(len(canon(ir))<=4*1024*1024,'E_RESOURCE','checked borrowed IR exceeds existing object scope')
  checked_tools()
  with tempfile.TemporaryDirectory(prefix='bind-project-borrowed-')as td:
   work=pathlib.Path(td);ip=work/'checked.json';ip.write_bytes(canon(ir));sp=work/'source.json';sp.write_bytes(canon(source));obj=work/'object.o';mf=work/'emitter.json'
   emitted=call([sys.executable,'-I','-B',emitter,'--kit',root,'--cli',result['current_cli'],'--source',sp,'--expect-source-sha',pin['source_sha256'],'--output',obj,'--manifest',mf],work,as_json=True)
   om=read_json(mf);binary=obj.read_bytes()
   need(emitted==om and om['checked_ir_sha256']==digest and om['source_sha256']==pin['source_sha256']and om['actual_object_sha256']==h(binary) and om['elf_audit']['undefined_symbols']==0 and om['elf_audit']['executable_stack'] is False and om['static_internal_stack_bytes']<=4096,'E_PIN','actual exact borrowed object/receipt/scope mismatch')
   need(binary[:6]==b'\x7fELF\x02\x01'and struct.unpack_from('<HH',binary,16)==(1,62),'E_LINK','actual expected AMD64 ET_REL')
   ep=ir['functions'][0];need(len(ir['functions'])==1 and om['function_id']==ep['id'],'E_TARGET_UNSUPPORTED','single selected root only')
   ports=om['ports_by_stable_id'];need(len(ports)==len(ep['ports'])and sorted(z['checked_slot']for z in ports)==list(range(len(ep['ports']))) and all(ep['ports'][z['checked_slot']]['id']==z['abi_name']and ep['ports'][z['checked_slot']]['type']==z['type']for z in ports),'E_PIN','exact stable carrier mapping differs')
   rows=[];irs=[]
   need(len(gate['cases'])==len(policy.doc['cases']) and 0<len(gate['cases'])<=256,'E_GATE','original case table mismatch')
   for i,(case,gc) in enumerate(zip(policy.doc['cases'],gate['cases'])):
    need(case['entry']==om['function_id'],'E_TARGET_UNSUPPORTED','original business case entry is not single selected root')
    need(set(case['args'])=={z['abi_name']for z in ports},'E_GATE','original exact case signature differs')
    data=[]
    for z in ports:
     v=case['args'][z['abi_name']]
     if z['type']==SPAN:
      bs=span(v);data.extend([bs,len(bs)])
     else:data.append(carrier(z['type'],v))
    expected=carrier(ep['returns'],case['expected']);actual=gc['actual']
    need(gc['id']==case['id'] and gc['entry']==case['entry']and gc['args_sha256']==sha(case['args'])and gc['expected_sha256']==gc['actual_sha256']==sha(case['expected']) and actual['ok'] and sha(actual['value'])==sha(case['expected'])and actual['checked_ir_sha256']==digest and type(actual['steps'])is int and 0<actual['steps']<=FUEL,'E_GATE','original independent case witness mismatch')
    ap=work/'case.json';ap.write_bytes(canon(case['args']))
    ri=call([eng.core,'run-ir',ip,'--expect-ir-sha',digest,'--entry',case['entry'],'--revision',str(pin['revision']),'--budget',str(FUEL),'--args-file',ap],work,as_json=True)
    need(ri['independent_transport_verified']is True and ri['checked_ir_sha256']==ri['checked_ir_raw_sha256']==digest and ri['entry']==case['entry']and ri['revision']==pin['revision'] and ri['steps']==actual['steps'] and sha(ri['value'])==sha(case['expected']),'E_VALIDATOR','independent checked IR differs from original approved case')
    rows.append({'symbol':om['symbol'],'carriers':data,'expected_bits':expected,'steps':actual['steps']})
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
   # Re-run original exact policy Gate immediately before publication too.
   final_gate=eng.verify(source,eng.prepare(source,pin['revision']))
   need(sha(final_gate)==sha(gate) and final_gate['spec_sha']==policy.hash,'E_GATE','final original entire independent Gate differs; no publish')
   need(w.head_pin()==pin and w.read(pin)==s and all(fh(files[n])==v for n,v in PINS.items()) and fh(ip)==digest and fh(sp)==pin['source_sha256'] and fh(obj)==om['actual_object_sha256'],'E_STALE','exact accepted authority or compiler input changed during build; no publish')
   result_doc={'schema':'bind-project-freestanding-borrowed-object-v1','target':'freestanding-borrowed-object','program':pin,'source_sha256':pin['source_sha256'],'transport_source_sha256':sha(transport),'checked_ir_sha256':digest,'approved_spec_sha256':policy.hash,'original_gate_sha256':sha(gate),'final_original_gate_sha256':sha(final_gate),'native_object':om,'artifact_sha256':h(binary),'all_original_cases_actual':irs,'gate_test_fuel':FUEL,'gate_test_caller_sha256':fh(asm),'gate_test_caller_object_sha256':fh(caller),'gate_test_static_elf_sha256':fh(exe),'gate_test_actual_link_inputs':['trusted test caller object','direct application object'],'gate_test_actual_report_sha256':h(raw),'gate_test_tools':TOOLS,'scope':'derived checked AMD64 ET_REL read-only byte views, caller-owned live stable addresses; not actual Linux kernel ABI; original independent policy value cases tested with caller-owned immutable literal bytes, no application input copy'}
   mb=canon(result_doc)+b'\n';publish_files([(out,binary),(manifest,mb)]);published=True
   need(fh(out)==h(binary)and fh(manifest)==h(mb),'E_OUTPUT','actual published artifacts no longer match checked receipt')
  return {'ok':True,'target':'freestanding-borrowed-object','output':str(out),'manifest':str(manifest),'artifact_sha256':h(binary),'manifest_sha256':h(mb),'program':pin,'checked_ir_sha256':digest,'native_case_count':len(irs),'static_max_internal_stack_bytes':om['static_internal_stack_bytes'],'entry_symbol':om['symbol'],'abi':om['caller_abi'],'scope':result_doc['scope']},0
 except Exception as e:return {'ok':False,'code':getattr(e,'code','E_TARGET_UNSUPPORTED'),'error':str(e),'published':published,'publication_verified':False},1
 finally:
  if w is not None:w.close()
