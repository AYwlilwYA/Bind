"""Private Linux AMD64 bounded native activation launcher. No VM, no
business interpretation, no arbitrary machine object authority.
"""
from pathlib import Path
import os,sys,re,subprocess,tempfile,struct
H=Path(__file__).resolve().parents[1];R=H.parent
sys.path.insert(0,str(R/'bind-native-mixed-next/src'))
from link_executable import PARSERS,validate_executable,type_name,STATUSES as OLD_STATUSES,DEFAULT_FUEL,rawsha,filesha,need,LinkError,sym
from recursive_plan import parse_plan,arena
from i386 import Reject
STATUSES=OLD_STATUSES|{8:'E_DEPTH',9:'E_RESOURCE'}
def checked_entry(raw,obj,m,max_frames):
 try:p,states,peaks,plan=parse_plan(raw)
 except (Reject,ValueError,KeyError,TypeError,IndexError) as e:raise LinkError(str(e)) from e
 fs=p['functions'];schema=p['schema']
 need(m['schema']==schema and m['target']=='x86_64-direct-recursive-scalar' and m['abi']=='bind-amd64-checked-recursive-v3','private recursive ABI identity mismatch')
 need(m['ir_raw_sha256']==rawsha(raw)and m['object_sha256']==rawsha(obj)and m['activation_layout']==plan,'recursive IR/object/actual activation layout mismatch')
 need(len(obj)>64 and obj[:7]==b'\x7fELF\x02\x01\x01' and struct.unpack_from('<HH',obj,16)==(1,62),'actual ELF64 ET_REL required')
 need(isinstance(m['symbols'],dict)and len(m['symbols'])==len(fs),'native symbol table mismatch')
 for f in fs:
    v=m['symbols'].get(f['id']);ps=f['ports']
    need(isinstance(v,dict)and v['symbol']==sym(f['id'])and v['ports']==[x['id']for x in ps]and v['types']==[x['type']for x in ps]and v['returns']==f['returns'],'exact stable symbol/ports mismatch')
 f=fs[p['entry']];need(m['entry']==f['id'],'entry mismatch')
 entry={'id':f['id'],'symbol':sym(f['id']),'schema':schema,'abi':m['abi'],'ports':[{'id':x['id'],'type':type_name(x['type'],schema)}for x in f['ports']],'returns':type_name(f['returns'],schema)}
 try:return entry,arena(plan,len(f['ports']),max_frames)
 except (Reject,ValueError) as e:raise LinkError(str(e)) from e
DIAGNOSTIC=r"""
.Ldiag_u32:
    # %eax = unsigned counter; called on original small host stack.
    sub $8,%rsp
    lea .Lbuffer_end(%rip),%rsi
    xor %ecx,%ecx
    mov $10,%r9d
.Ldiag_digits:
    xor %edx,%edx
    div %r9
    add $48,%dl
    dec %rsi
    mov %dl,(%rsi)
    inc %ecx
    test %rax,%rax
    jne .Ldiag_digits
    mov %rcx,%rdx
    mov $2,%edi
    call .Lwrite_all
    lea 8(%rsp),%rsp
    ret
"""
def shim_source(entry,fuel,resource,report):
 need(type(fuel)is int and 1<=fuel<=0xffffffff,'positive u32 fuel required')
 need(type(report)is bool,'explicit resource-report bool')
 need(re.fullmatch(r'bind_[0-9a-f]{24}',entry['symbol']) is not None,'unsafe symbol')
 p=entry['ports'];n=len(p);t=entry['returns'];outgoing=resource['root_outgoing_bytes'];size=resource['mapping_bytes'];frames=resource['max_frames']
 result_at=8*n;fuel_at=result_at+8;depth_at=result_at+16;oldframe=((depth_at+12+15)//16)*16
 out=['.text','.globl _start','.type _start,@function','.p2align 4','_start:',
      '    mov %rsp,%r12',f'    cmpq ${n+1},0(%r12)','    jne .Lbadarg','    and $-16,%rsp',f'    sub ${oldframe},%rsp']
 for i,v in enumerate(p):out += [f'    mov {16+8*i}(%r12),%rdi',f'    call .Lparse_{v["type"]}','    jc .Lbadarg',f'    mov %rax,{8*i}(%rsp)']
 out += ['    mov %rsp,%r14',f'    lea {depth_at}(%r14),%r15',f'    movq $0,{result_at}(%r14)',f'    movl ${fuel},{fuel_at}(%r14)',
         f'    movl ${frames},0(%r15)','    movl $0,4(%r15)',f'    movl ${frames},8(%r15)',
         # Linux anonymous RW arena. No host stack growth; guard first page.
         '    xor %edi,%edi',f'    mov ${size},%esi','    mov $3,%edx','    mov $34,%r10d','    mov $-1,%r8','    xor %r9d,%r9d','    mov $9,%eax','    syscall',
         '    cmp $-4095,%rax','    jae .Lresource','    mov %rax,%r13',
         '    mov %r13,%rdi',f'    mov ${resource["lower_guard_bytes"]},%esi','    xor %edx,%edx','    mov $10,%eax','    syscall','    test %rax,%rax','    jne .Lresource',
         '    mov %r13,%rsp',f'    add ${size},%rsp']
 if outgoing:out.append(f'    sub ${outgoing},%rsp')
 for i in range(4,n):out += [f'    mov {8*i}(%r14),%rax',f'    mov %rax,{8*(i-4)}(%rsp)']
 out += [f'    lea {result_at}(%r14),%rdi',f'    lea {fuel_at}(%r14),%rsi']
 for i,reg in enumerate(['rdx','rcx','r8','r9'][:n]):out.append(f'    mov {8*i}(%r14),%{reg}')
 out += [f'    call {entry["symbol"]}','    mov %eax,%ebx','    mov %r14,%rsp',f'    cmpl ${frames},0(%r15)','    jne .Lbadstatus']
 # Optional exact measured resource counters, never change result stdout.
 if report:
    out += ['    mov $2,%edi','    lea .Ldiag_prefix(%rip),%rsi','    mov $20,%edx','    call .Lwrite_all','    jc .Lio',
            f'    mov ${fuel},%eax',f'    sub {fuel_at}(%r14),%eax','    call .Ldiag_u32','    jc .Lio',
            '    mov $2,%edi','    lea .Ldiag_peak(%rip),%rsi','    mov $6,%edx','    call .Lwrite_all','    jc .Lio',
            '    mov 4(%r15),%eax','    call .Ldiag_u32','    jc .Lio','    mov $2,%edi','    lea .Ldiag_newline(%rip),%rsi','    mov $1,%edx','    call .Lwrite_all','    jc .Lio']
 out += ['    mov %ebx,%eax','    test %eax,%eax','    jne .Lnative_error',f'    mov {result_at}(%r14),%rax']
 if t=='bool':
    out += ['    cmpq $1,%rax','    ja .Lbadstatus','    je .Lprint_true','    lea .Lfalse(%rip),%rsi','    mov $6,%edx','    jmp .Lprint','.Lprint_true:','    lea .Ltrue(%rip),%rsi','    mov $5,%edx','    jmp .Lprint']
 else:
    if t in ('i32','u32'):
        out += ['    mov %rax,%rdx','    shr $32,%rdx','    test %rdx,%rdx','    jne .Lbadstatus']
        if t=='i32':out+=['    movslq %eax,%rax']
    out+=['    xor %r8d,%r8d']
    if t!='u32':out+=['    test %rax,%rax','    jns .Ldigits_begin','    mov $1,%r8d','    neg %rax']
    out+=['.Ldigits_begin:','    lea .Lbuffer_end(%rip),%rsi','    dec %rsi','    movb $10,(%rsi)','    mov $1,%ecx','    mov $10,%r9d','.Ldigit_loop:','    xor %edx,%edx','    div %r9','    add $48,%dl','    dec %rsi','    mov %dl,(%rsi)','    inc %rcx','    test %rax,%rax','    jne .Ldigit_loop','    test %r8d,%r8d','    je .Lnumber_done','    dec %rsi','    movb $45,(%rsi)','    inc %rcx','.Lnumber_done:','    mov %rcx,%rdx']
 out += ['.Lprint:','    mov $1,%edi','    call .Lwrite_all','    jc .Lio','    xor %edi,%edi','    jmp .Lexit','.Lnative_error:']
 for k in (1,2,3,4,5,8):out+= [f'    cmp ${k},%eax',f'    je .Lerr{k}']
 out+=['    jmp .Lbadstatus','.Lbadarg:','    jmp .Lerr3','.Lio:','    jmp .Lerr6','.Lbadstatus:','    jmp .Lerr7','.Lresource:','    jmp .Lerr9']
 for k,name in STATUSES.items():out += [f'.Lerr{k}:',f'    mov ${k},%ebx',f'    lea .Lmsg{k}(%rip),%rsi',f'    mov ${len(name)+1},%edx','    jmp .Lprint_error']
 out += ['.Lprint_error:','    and $-16,%rsp','    mov $2,%edi','    call .Lwrite_all','    mov %ebx,%edi','.Lexit:','    mov $60,%eax','    syscall','    ud2','.size _start,.-_start',PARSERS]
 if report:out.append(DIAGNOSTIC)
 out+=['.section .rodata','.Ltrue:','.ascii "true\\n"','.Lfalse:','.ascii "false\\n"']
 if report:out+=['.Ldiag_prefix:','.ascii "BIND_RESOURCE steps="','.Ldiag_peak:','.ascii " peak="','.Ldiag_newline:','.ascii "\\n"']
 for k,v in STATUSES.items():out += [f'.Lmsg{k}:',f'.ascii "{v}\\n"']
 out += ['.bss','.p2align 4','.Lbuffer:','.skip 64','.Lbuffer_end:','.section .note.GNU-stack,"",@progbits']
 return '\n'.join(out)+'\n'
def link_recursive(raw,obj,manifest,*,fuel=DEFAULT_FUEL,max_frames,resource_report=False,work=None):
 helper_paths=[R/'bind-native-mixed-next/src/link_executable.py',H/'src/recursive_plan.py',H/'src/legacy_recursive_admission.py',H/'src/mixed_recursive_admission.py']
 helpers={str(q.relative_to(R)):filesha(q)for q in helper_paths}
 entry,resource=checked_entry(raw,obj,manifest,max_frames);asm=shim_source(entry,fuel,resource,resource_report).encode('ascii')
 as_=Path('/usr/bin/as').resolve();ld=Path('/usr/bin/ld').resolve();need(as_.is_file()and ld.is_file(),'trusted GNU as/ld required')
 before={str(p):filesha(p) for p in (as_,ld)};env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C'}
 def run(*args):
    try:r=subprocess.run([str(x)for x in args],env=env,capture_output=True,timeout=30)
    except (OSError,subprocess.TimeoutExpired)as e:raise LinkError('native linker failure '+str(e))from e
    need(r.returncode==0,'native linker rejected: '+r.stderr.decode(errors='replace')[:1000]);return r.stdout
 with tempfile.TemporaryDirectory(prefix='bind-recursive-elf-',dir=work) as td:
    d=Path(td);start=d/'start.s';shim=d/'start.o';business=d/'program.o';exe=d/'program'
    start.write_bytes(asm);business.write_bytes(obj)
    run(as_,'--64','-o',shim,start);run(ld,'-m','elf_x86_64','-static','-nostdlib','-z','noexecstack','--build-id=none','-e','_start','-o',exe,shim,business)
    linked=exe.read_bytes();shim_hash=filesha(shim)
    need(filesha(business)==manifest['object_sha256'],'object changed during linking')
 need(all(filesha(p)==h for p,h in before.items()),'native linker changed')
 need(all(filesha(R/k)==v for k,v in helpers.items()),'launcher helper changed')
 info=validate_executable(linked)
 return linked,{'schema':'bind-amd64-recursive-executable-link-v1','target':'linux-x86_64','artifact_kind':'ELF_ET_EXEC',
   'input_object_sha256':manifest['object_sha256'],'checked_ir_raw_sha256':manifest['ir_raw_sha256'],'executable_sha256':rawsha(linked),
   'native_entry':entry,'argv_order':[p['id']for p in entry['ports']],'fuel_limit_u32':fuel,'resource':resource,
   'resource_report':resource_report,'resource_report_protocol':'stderr BIND_RESOURCE steps=N peak=N after entered execution' if resource_report else None,
   'exit_status':{str(k):v for k,v in STATUSES.items()}|{'0':'OK'},'adapter_assembly_sha256':rawsha(asm),'adapter_object_sha256':shim_hash,
   'linker_component_sha256':filesha(__file__),'launcher_helper_sha256':helpers,'toolchain_sha256':before,'elf':info,'standalone_executable':True,'native_only':True}
