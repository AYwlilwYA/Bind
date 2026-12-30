"""Ordinary accepted Bind project -> direct borrowed byte view-result object.

Original graph/accepted rules remain sole authority; the isolated caller
witnesses actual returned pointer identity as a normalized offset/length.
"""
import hashlib,json,os,pathlib,re,struct,subprocess,sys,tempfile
_PREV='c10a21f15573a84c7ddd4ce9d63f79501c25d2ab58275e4aac0f758583a9f5eb'
here=pathlib.Path(__file__).resolve().parent
if hashlib.sha256((here/'project_borrowed_object.py').read_bytes()).hexdigest()!=_PREV:raise RuntimeError('exact previous borrowed project helper differs')
from project_borrowed_object import Error,need,canon,sha,h,fh,carrier,checked_tools,call,PROFILES,FUEL,CORE,TOOLS,U64,SPAN,span,MAX_SPAN,MAX_TOTAL_CASE_BYTES
TARGET='bind-v120-borrowed-view-object/'
PINS={'view_admission.py':'dbffbe8c009000fb175f83917c257a7fedaf7b31d8fa095777403633dbf85e30','view_source_admission.py':'1d5a9e34373b25f161544d0768856a422ae8368dbb0904a688ec73993d9716f3','view_emit.py':'d2a18ba5812694e85be9f7c65c40b3cee81339d789badc7a59e3d281800e2d54','bind_byte_view_v1.h':'5a90e83ca1a8d2618981b14880e39c4e7c0c36eb7b2c37fa4c3b5c436a752c2a'}
VIEW={'record':{'length':'i64','offset':'i64'}}
def gate_caller(rows):
 # Only caller-owned approved bytes, ABI args, actual address check and
 # normalized report. No expected record values or business logic is embedded.
 lines=['.text','.globl _start','.type _start,@function','_start:','andq $-16,%rsp','subq $160,%rsp'];data=[];regs=['%rdx','%rcx','%r8','%r9'];total=0
 for i,row in enumerate(rows):
  name=row['symbol'];args=row['carriers'];idx=row['span_index']
  need(re.fullmatch(r'bind_[0-9a-f]{24}',name)is not None and len(args)<=4 and type(idx)is int and 0<=idx<len(args)-1 and type(args[idx])is bytes and type(args[idx+1])is int and len(args[idx])==args[idx+1],'E_TARGET_UNSUPPORTED','exact one borrowed span case ABI')
  lines+=['movabsq $0xdeadbeefcafef00d,%rax','movq %rax,96(%rsp)','movq %rax,104(%rsp)',f'movl ${FUEL},112(%rsp)','leaq 96(%rsp),%rdi','leaq 112(%rsp),%rsi']
  for j,v in enumerate(args):
   if type(v)is bytes:
    need(j==idx,'E_TARGET_UNSUPPORTED','one selected borrowed input only')
    total+=len(v);need(len(v)<=MAX_SPAN and total<=MAX_TOTAL_CASE_BYTES,'E_RESOURCE','original approved byte-case data exceeds target test caller bound')
    if not v:lines.append(f'xorq {regs[j]},{regs[j]}')
    else:
     label=f'.Lbytes_{i}_{j}';lines.append(f'leaq {label}(%rip),{regs[j]}');data.append(label+':')
     for k in range(0,len(v),32):data.append('.byte '+','.join(str(x)for x in v[k:k+32]))
    lines.append(f'movq {regs[j]},80(%rsp)')
   else:
    need(type(v)is int and 0<=v<=U64,'E_TARGET_UNSUPPORTED','exact scalar case carrier')
    lines.append(f'movabsq $0x{v:016x},{regs[j]}')
    if j==idx+1:lines.append(f'movq {regs[j]},88(%rsp)')
  # 32-byte actual report: status, fuel, normalized byte offset, length,
  # normalization-valid flag. No raw address leaves the isolated caller.
  report=f'.Lreport_{i}'
  lines += [f'call {name}','movl %eax,128(%rsp)','movl 112(%rsp),%ecx','movl %ecx,132(%rsp)','movq $0,136(%rsp)','movq $0,144(%rsp)','movq $0,152(%rsp)','testl %eax,%eax',f'jne {report}',
   'movq 96(%rsp),%rax','movq 80(%rsp),%rcx','cmpq %rcx,%rax',f'jb {report}','subq %rcx,%rax','movq 88(%rsp),%rdx','cmpq %rdx,%rax',f'ja {report}','subq %rax,%rdx','movq 104(%rsp),%rcx','cmpq %rdx,%rcx',f'ja {report}',
   'movq %rax,136(%rsp)','movq %rcx,144(%rsp)','movq $1,152(%rsp)',report+':',
   'movl $1,%eax','movl $1,%edi','leaq 128(%rsp),%rsi','movl $32,%edx','syscall','cmpq $32,%rax','jne .Lfailed_write']
 lines+=['xorl %edi,%edi','movl $60,%eax','syscall','ud2','.Lfailed_write:','movl $125,%edi','movl $60,%eax','syscall','ud2','.size _start,.-_start','.section .rodata,"a",@progbits']+data+['.section .note.GNU-stack,"",@progbits','']
 return '\n'.join(lines).encode()
def compile(a,result,q,workspace,*,Workspace,exact_config,read_json,publish_files):
 w=None;published=False
 try:
  need(Workspace is not None and exact_config is not None and read_json is not None and publish_files is not None,'E_ENGINE','actual public project authority and publisher required')
  need(not a.single_image,'E_INPUT','freestanding-borrowed-view-object is not a multi-entry executable image')
  root=pathlib.Path(result['root']);out=a.output.absolute();manifest=(a.manifest or pathlib.Path(str(out)+'.manifest.json')).absolute()
  need(out.suffix=='.o' and out!=manifest and all(p.parent.is_dir()and p.parent.resolve()==p.parent and not p.resolve().is_relative_to(root)and not os.path.lexists(p)for p in (out,manifest)),'E_OUTPUT','choose new .o and distinct manifest outside the installed kit; no overwrite')
  files={n:q.verified_pack_file(root,result['current_cli'],TARGET+n)for n in PINS}
  need(all(fh(files[n])==v for n,v in PINS.items()),'E_ENGINE','exact reviewed borrowed machine components unavailable')
  emitter=files['view_emit.py']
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
  need(len(canon(ir))<=4*1024*1024,'E_RESOURCE','checked borrowed view IR exceeds existing object scope')
  checked_tools()
  with tempfile.TemporaryDirectory(prefix='bind-project-borrowed-')as td:
   work=pathlib.Path(td);ip=work/'checked.json';ip.write_bytes(canon(ir));sp=work/'source.json';sp.write_bytes(canon(source));obj=work/'object.o';mf=work/'emitter.json'
   emitted=call([sys.executable,'-I','-B',emitter,'--kit',root,'--cli',result['current_cli'],'--source',sp,'--expect-source-sha',pin['source_sha256'],'--output',obj,'--manifest',mf],work,as_json=True)
   om=read_json(mf);binary=obj.read_bytes()
   need(emitted==om and om['checked_ir_sha256']==digest and om['source_sha256']==pin['source_sha256']and om['actual_object_sha256']==h(binary) and om['elf_audit']['undefined_symbols']==0 and om['elf_audit']['executable_stack'] is False and om['static_internal_stack_bytes']<=4096,'E_PIN','actual exact borrowed object/receipt/scope mismatch')
   need(binary[:6]==b'\x7fELF\x02\x01'and struct.unpack_from('<HH',binary,16)==(1,62),'E_LINK','actual expected AMD64 ET_REL')
   ep=ir['functions'][0];need(len(ir['functions'])==1 and om['function_id']==ep['id'],'E_TARGET_UNSUPPORTED','single selected root only')
   ports=om['ports_by_stable_id'];need(len(ports)==len(ep['ports'])and sorted(z['checked_slot']for z in ports)==list(range(len(ep['ports']))) and all(ep['ports'][z['checked_slot']]['id']==z['abi_name']and ep['ports'][z['checked_slot']]['type']==z['type']for z in ports),'E_PIN','exact stable carrier mapping differs')
   base=[z for z in ports if z['type']==SPAN];need(len(base)==1 and base[0]['port_id']==om['view_base_port_id'] and ep['returns']==VIEW and om['view_layout']=={'size':16,'alignment':8,'fields':[{'name':'data','type':'const uint8_t*','offset':0},{'name':'length','type':'uint64_t','offset':8}],'graph_fields':['length','offset']},'E_PIN','actual fixed output view layout/input identity differs')
   rows=[];irs=[]
   need(len(gate['cases'])==len(policy.doc['cases']) and 0<len(gate['cases'])<=256,'E_GATE','original case table mismatch')
   for i,(case,gc) in enumerate(zip(policy.doc['cases'],gate['cases'])):
    need(case['entry']==om['function_id'],'E_TARGET_UNSUPPORTED','original business case entry is not single selected root')
    need(set(case['args'])=={z['abi_name']for z in ports},'E_GATE','original exact case signature differs')
    data=[];idx=None
    for z in ports:
     v=case['args'][z['abi_name']]
     if z['type']==SPAN:
      need(idx is None,'E_TARGET_UNSUPPORTED','one selected borrowed span')
      idx=len(data);bs=span(v);data.extend([bs,len(bs)])
     else:data.append(carrier(z['type'],v))
    expected=case['expected'];need(type(expected)is dict and set(expected)=={'length','offset'},'E_GATE','original exact view record expected')
    for v in expected.values():carrier('i64',v)
    actual=gc['actual']
    need(gc['id']==case['id'] and gc['entry']==case['entry']and gc['args_sha256']==sha(case['args'])and gc['expected_sha256']==gc['actual_sha256']==sha(expected) and actual['ok'] and sha(actual['value'])==sha(expected)and actual['checked_ir_sha256']==digest and type(actual['steps'])is int and 0<actual['steps']<=FUEL,'E_GATE','original independent case witness mismatch')
    ap=work/'case.json';ap.write_bytes(canon(case['args']))
    ri=call([eng.core,'run-ir',ip,'--expect-ir-sha',digest,'--entry',case['entry'],'--revision',str(pin['revision']),'--budget',str(FUEL),'--args-file',ap],work,as_json=True)
    need(ri['independent_transport_verified']is True and ri['checked_ir_sha256']==ri['checked_ir_raw_sha256']==digest and ri['entry']==case['entry']and ri['revision']==pin['revision'] and ri['steps']==actual['steps'] and sha(ri['value'])==sha(expected),'E_VALIDATOR','independent checked IR differs from original approved case')
    rows.append({'symbol':om['symbol'],'carriers':data,'span_index':idx,'expected':expected,'steps':actual['steps']})
    irs.append({'id':case['id'],'entry':case['entry'],'args_sha256':gc['args_sha256'],'expected_sha256':gc['expected_sha256'],'independent_ir_receipt_sha256':sha(ri),'original_vm_steps':actual['steps'],'ir_steps':ri['steps']})
   asm=work/'gate-caller.S';asm.write_bytes(gate_caller(rows));caller=work/'gate-caller.o';exe=work/'gate-check.elf'
   call(['/usr/bin/as','--64','-o',caller,asm],work)
   trace=call(['/usr/bin/ld','-static','-nostdlib','--no-undefined','-z','noexecstack','-e','_start','-t','-o',exe,caller,obj],work).decode('utf8').splitlines()
   need(trace==[str(caller),str(obj)],'E_LINK','actual gate link must contain test caller and application object only')
   need(not call(['/usr/bin/nm','-u',obj],work).strip()and not call(['/usr/bin/nm','-u',exe],work).strip(),'E_LINK','unexpected undefined symbols')
   elf=call(['/usr/bin/readelf','-h','-l','-d','-W',exe],work).decode('utf8')
   need('There is no dynamic section in this file.'in elf and 'INTERP'not in elf and '(NEEDED)'not in elf,'E_LINK','gate test executable unexpectedly depends on loader/runtime')
   raw=call([exe],work,timeout=60)
   need(len(raw)==32*len(rows),'E_VALIDATOR','actual direct view gate case receipt count differs')
   for i,row in enumerate(rows):
    status,remaining,offset,length,valid=struct.unpack_from('<IIQQQ',raw,i*32)
    failure={'case_id':irs[i]['id'],'actual_status':status,'actual_fuel_remaining':remaining,'normalization_valid':valid==1,'normalized_offset':offset if valid==1 else None,'normalized_length':length if valid==1 else None,'original_expected_record':row['expected'],'original_independent_ir_steps':row['steps']}
    if not(status==0 and valid==1 and remaining==FUEL-row['steps'] and {'offset':offset,'length':length}==row['expected']):
     e=Error('E_VALIDATOR','actual borrowed view ABI differs/rejects original approved record for case '+irs[i]['id']);e.evidence=failure;raise e
    irs[i].update({'actual_status':status,'actual_normalized_view':{'offset':offset,'length':length},'actual_returned_pointer_within_original_span':True,'actual_fuel_remaining':remaining,'actual_machine_steps':FUEL-remaining})
   checked_tools();eng.verify_pins()
   # Re-run original exact policy Gate immediately before publication too.
   final_gate=eng.verify(source,eng.prepare(source,pin['revision']))
   need(sha(final_gate)==sha(gate) and final_gate['spec_sha']==policy.hash,'E_GATE','final original entire independent Gate differs; no publish')
   need(w.head_pin()==pin and w.read(pin)==s and all(fh(files[n])==v for n,v in PINS.items()) and fh(ip)==digest and fh(sp)==pin['source_sha256'] and fh(obj)==om['actual_object_sha256'],'E_STALE','exact accepted authority or compiler input changed during build; no publish')
   result_doc={'schema':'bind-project-freestanding-borrowed-view-object-v1','target':'freestanding-borrowed-view-object','program':pin,'source_sha256':pin['source_sha256'],'transport_source_sha256':sha(transport),'checked_ir_sha256':digest,'approved_spec_sha256':policy.hash,'original_gate_sha256':sha(gate),'final_original_gate_sha256':sha(final_gate),'native_object':om,'artifact_sha256':h(binary),'all_original_cases_actual':irs,'gate_test_fuel':FUEL,'gate_test_caller_sha256':fh(asm),'gate_test_caller_object_sha256':fh(caller),'gate_test_static_elf_sha256':fh(exe),'gate_test_actual_link_inputs':['trusted test caller object','direct application object'],'gate_test_actual_report_sha256':h(raw),'gate_test_tools':TOOLS,'scope':'derived checked AMD64 ET_REL read-only borrowed result view, actual normalized pointer delta/length; caller-owned live stable addresses; not actual Linux kernel ABI; original independent policy value cases tested with caller-owned immutable literal bytes, no application input copy'}
   mb=canon(result_doc)+b'\n';publish_files([(out,binary),(manifest,mb)]);published=True
   need(fh(out)==h(binary)and fh(manifest)==h(mb),'E_OUTPUT','actual published artifacts no longer match checked receipt')
  return {'ok':True,'target':'freestanding-borrowed-view-object','output':str(out),'manifest':str(manifest),'artifact_sha256':h(binary),'manifest_sha256':h(mb),'program':pin,'checked_ir_sha256':digest,'native_case_count':len(irs),'static_max_internal_stack_bytes':om['static_internal_stack_bytes'],'entry_symbol':om['symbol'],'abi':om['caller_abi'],'scope':result_doc['scope']},0
 except Exception as e:return {'ok':False,'code':getattr(e,'code','E_TARGET_UNSUPPORTED'),'error':str(e),'published':published,'publication_verified':False,**({'evidence':e.evidence} if hasattr(e,'evidence')else{})},1
 finally:
  if w is not None:w.close()
