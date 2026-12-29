"""G09 thin Linux AMD64 process adapter for existing checked direct objects.
Business code is the exact already-emitted ET_REL machine object. Only the
small ABI/argv/format/syscall startup shim is assembled. GNU ld resolves the
real stable entry symbol. No C, pre-execution, VM, libc or generated business
code in the ELF.
"""
from pathlib import Path
import hashlib,json,struct,subprocess,tempfile,re,os
DEFAULT_FUEL=1_000_000
STATUSES={1:'E_OVERFLOW',2:'E_BUDGET',3:'E_BAD_ARGUMENT',4:'E_DIV_ZERO',5:'E_BOUNDS',6:'E_IO',7:'E_NATIVE_STATUS'}
class LinkError(ValueError):pass
def need(ok,msg):
    if not ok:raise LinkError(msg)
def rawsha(b):return hashlib.sha256(b).hexdigest()
def filesha(p):return rawsha(Path(p).read_bytes())
def parse(raw):
    def unique(pairs):
        d={}
        for k,v in pairs:need(k not in d,'duplicate checked IR field');d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=unique)
def type_name(t,schema):
    if schema==1:
        need(t in ('i64','bool'),'unsupported legacy scalar ABI type');return t
    if t=={'kind':'bool'}:return 'bool'
    need(isinstance(t,dict) and set(t)=={'kind','bits','signed'} and t['kind']=='int' and type(t['bits'])is int and t['bits'] in (32,64) and type(t['signed'])is bool and (t['bits']==32 or (schema==4 and t['signed'])),'unsupported scalar ABI type')
    return 'i64' if t['bits']==64 else 'i32' if t['signed'] else 'u32'
def sym(fid):return 'bind_'+rawsha(fid.encode('utf-8'))[:24]

def checked_entry(raw,obj,manifest):
    """Bind freshly emitted trusted object to checked IR/manifest.
    Not a verifier for attacker-supplied arbitrary ELF+forged manifests;
    caller uses real existing direct emitter with independently checked IR.
    """
    need(isinstance(raw,bytes) and len(raw)<=4*1024*1024,'checked IR transport bound')
    p=parse(raw)
    need(isinstance(p,dict) and set(p)=={'schema','entry','functions','imports'} and type(p['schema'])is int and p['schema'] in (1,2,4) and p['imports']==[],'unsupported serialized checked Program (constraints/effects do not use this profile)')
    schema=p['schema'];fs=p['functions'];need(isinstance(fs,list) and 0<len(fs)<=64 and type(p['entry'])is int and 0<=p['entry']<len(fs),'invalid checked entry')
    m=manifest
    abi='bind-amd64-sysv-checked-v1' if schema==1 else 'bind-x86_64-checked-carrier-v2'
    target='x86_64-elf64-direct' if schema==1 else 'x86_64-direct-typed32' if schema==2 else 'x86_64-direct-mixed-scalar'
    need(m.get('schema')==schema and m.get('abi')==abi and m.get('target')==target and m.get('ir_raw_sha256')==rawsha(raw) and m.get('object_sha256')==rawsha(obj),'native object/checked IR/ABI pin mismatch')
    need(len(obj)>64 and obj[:7]==b'\x7fELF\x02\x01\x01' and struct.unpack_from('<HH',obj,16)==(1,62),'expected actual ELF64 AMD64 ET_REL object')
    need(type(m.get('static_max_internal_stack_bytes'))is int and 0<m['static_max_internal_stack_bytes']<=4096,'unsupported internal stack profile')
    need(isinstance(m.get('symbols'),dict) and len(m['symbols'])==len(fs),'native symbol table does not cover checked definitions')
    for i,f in enumerate(fs):
        need(f['index']==i and f['effect_mask']==0 and f['may_pause'] is False and f['requires_atomic'] is False and f['type_params']==[] and f['exits']==['value'],'unsupported effect, generic, exit or activation in executable profile')
        ports=f['ports'];need(len(ports)<=16,'standalone scalar profile has max sixteen arguments')
        need([v['id'] for v in ports]==sorted(set(v['id'] for v in ports)),'invalid checked stable port order')
        for v in ports:type_name(v['type'],schema)
        type_name(f['returns'],schema)
        s=m['symbols'].get(f['id']);need(isinstance(s,dict) and s['symbol']==sym(f['id']) and s['ports']==[v['id'] for v in ports] and s['types']==[v['type'] for v in ports] and s['returns']==f['returns'],'native symbols differ from checked stable definition/port ABI')
    f=fs[p['entry']];need(m['entry']==f['id'],'entry DefID pin mismatch')
    return {'id':f['id'],'symbol':sym(f['id']),'ports':[{'id':x['id'],'type':type_name(x['type'],schema)} for x in f['ports']],
            'returns':type_name(f['returns'],schema),'abi':abi,'schema':schema}

# Implementation-independent transport helpers. No graph operations or
# constants appear in this code. Input i64 grammar: 0 or -?[1-9][0-9]*.
PARSERS=r"""
.Lparse_i64:
    xor %r8d,%r8d
    cmpb $45,(%rdi)
    jne .Li64_first
    mov $1,%r8d
    inc %rdi
.Li64_first:
    movzbl (%rdi),%ecx
    cmp $48,%ecx
    jne .Li64_nonzero
    cmpb $0,1(%rdi)
    jne .Lparse_fail
    test %r8d,%r8d
    jne .Lparse_fail
    xor %eax,%eax
    clc
    ret
.Li64_nonzero:
    cmp $49,%ecx
    jb .Lparse_fail
    cmp $57,%ecx
    ja .Lparse_fail
    xor %eax,%eax
    movabs $922337203685477580,%r9
.Li64_digits:
    movzbl (%rdi),%ecx
    test %ecx,%ecx
    je .Li64_finish
    sub $48,%ecx
    cmp $9,%ecx
    ja .Lparse_fail
    cmp %r9,%rax
    ja .Lparse_fail
    jb .Li64_accum
    cmp $8,%ecx
    ja .Lparse_fail
.Li64_accum:
    lea (%rax,%rax,4),%rax
    lea (%rcx,%rax,2),%rax
    inc %rdi
    jmp .Li64_digits
.Li64_finish:
    test %r8d,%r8d
    jne .Li64_negative
    test %rax,%rax
    js .Lparse_fail
    clc
    ret
.Li64_negative:
    # Hardware modular negation including magnitude 2^63.
    neg %rax
    clc
    ret
.Lparse_fail:
    stc
    ret
.Lparse_i32:
    sub $8,%rsp
    call .Lparse_i64
    lea 8(%rsp),%rsp
    jc .Lparse_fail
    movslq %eax,%rdx
    cmp %rdx,%rax
    jne .Lparse_fail
    mov %eax,%eax
    clc
    ret
.Lparse_u32:
    cmpb $45,(%rdi)
    je .Lparse_fail
    sub $8,%rsp
    call .Lparse_i64
    lea 8(%rsp),%rsp
    jc .Lparse_fail
    mov $4294967295,%edx
    cmp %rdx,%rax
    ja .Lparse_fail
    mov %eax,%eax
    clc
    ret
.Lparse_bool:
    cmpb $116,(%rdi)
    jne .Lbool_false
    cmpb $114,1(%rdi)
    jne .Lparse_fail
    cmpb $117,2(%rdi)
    jne .Lparse_fail
    cmpb $101,3(%rdi)
    jne .Lparse_fail
    cmpb $0,4(%rdi)
    jne .Lparse_fail
    mov $1,%eax
    clc
    ret
.Lbool_false:
    cmpb $102,(%rdi)
    jne .Lparse_fail
    cmpb $97,1(%rdi)
    jne .Lparse_fail
    cmpb $108,2(%rdi)
    jne .Lparse_fail
    cmpb $115,3(%rdi)
    jne .Lparse_fail
    cmpb $101,4(%rdi)
    jne .Lparse_fail
    cmpb $0,5(%rdi)
    jne .Lparse_fail
    xor %eax,%eax
    clc
    ret

# Linux write-all. Retry EINTR, detect partial/failed output.
.Lwrite_all:
    test %rdx,%rdx
    je .Lwrite_ok
    mov $1,%eax
    syscall
    cmp $-4,%rax
    je .Lwrite_all
    test %rax,%rax
    jle .Lwrite_fail
    add %rax,%rsi
    sub %rax,%rdx
    jmp .Lwrite_all
.Lwrite_ok:
    clc
    ret
.Lwrite_fail:
    stc
    ret
"""

def shim_source(entry,fuel):
    need(type(fuel)is int and 1<=fuel<=0xffffffff,'fuel must be positive u32')
    need(re.fullmatch(r'bind_[0-9a-f]{24}',entry['symbol']) is not None,'unsafe native entry symbol')
    ports=entry['ports'];t=entry['returns']
    n=len(ports);outgoing=((max(0,n-4)*8+15)//16)*16
    # Preserve the old <=4 layout exactly; extra ABI stack arguments use
    # a disjoint outgoing area before parsed temporaries and result/fuel.
    base=outgoing;result_at=32 if n<=4 else base+8*n
    fuel_at=result_at+8;frame=64 if n<=4 else ((fuel_at+4+15)//16)*16
    out=['.text','.globl _start','.type _start,@function','.p2align 4','_start:',
         '    mov %rsp,%r12','    cmpq $%d,0(%%r12)'%(n+1),'    jne .Lbadarg',
         '    and $-16,%rsp',f'    sub ${frame},%rsp']
    for i,p in enumerate(ports):
        out += [f'    mov {16+8*i}(%r12),%rdi',f'    call .Lparse_{p["type"]}','    jc .Lbadarg',f'    mov %rax,{base+8*i}(%rsp)']
    for i in range(4,n):
        out += [f'    mov {base+8*i}(%rsp),%rax',f'    mov %rax,{8*(i-4)}(%rsp)']
    out += [f'    movq $0,{result_at}(%rsp)',f'    movl ${fuel},{fuel_at}(%rsp)',f'    lea {result_at}(%rsp),%rdi',f'    lea {fuel_at}(%rsp),%rsi']
    for i,reg in enumerate(['rdx','rcx','r8','r9'][:n]):out.append(f'    mov {base+8*i}(%rsp),%{reg}')
    out += [f'    call {entry["symbol"]}','    test %eax,%eax','    jne .Lnative_error',f'    mov {result_at}(%rsp),%rax']
    if t=='bool':
        out += ['    cmpq $1,%rax','    ja .Lbadstatus','    je .Lprint_true','    lea .Lfalse(%rip),%rsi','    mov $6,%edx','    jmp .Lprint',
                '.Lprint_true:','    lea .Ltrue(%rip),%rsi','    mov $5,%edx','    jmp .Lprint']
    else:
        if t in ('i32','u32'):
            out += ['    mov %rax,%rdx','    shr $32,%rdx','    test %rdx,%rdx','    jne .Lbadstatus']
            if t=='i32':out += ['    movslq %eax,%rax']
        out += ['    xor %r8d,%r8d']
        if t!='u32':out += ['    test %rax,%rax','    jns .Ldigits_begin','    mov $1,%r8d','    neg %rax']
        out += ['.Ldigits_begin:','    lea .Lbuffer_end(%rip),%rsi','    dec %rsi','    movb $10,(%rsi)','    mov $1,%ecx','    mov $10,%r9d',
                '.Ldigit_loop:','    xor %edx,%edx','    div %r9','    add $48,%dl','    dec %rsi','    mov %dl,(%rsi)','    inc %rcx','    test %rax,%rax','    jne .Ldigit_loop',
                '    test %r8d,%r8d','    je .Lnumber_done','    dec %rsi','    movb $45,(%rsi)','    inc %rcx',
                '.Lnumber_done:','    mov %rcx,%rdx']
    out += ['.Lprint:','    mov $1,%edi','    call .Lwrite_all','    jc .Lio','    xor %edi,%edi','    jmp .Lexit','.Lnative_error:']
    for k in range(1,6):out += ['    cmp $%d,%%eax'%k,f'    je .Lerr{k}']
    out += ['    jmp .Lbadstatus','.Lbadarg:','    jmp .Lerr3','.Lio:','    jmp .Lerr6','.Lbadstatus:','    jmp .Lerr7']
    for k,name in STATUSES.items():
        out += [f'.Lerr{k}:','    mov $%d,%%ebx'%k,f'    lea .Lmsg{k}(%rip),%rsi','    mov $%d,%%edx'%(len(name)+1),'    jmp .Lprint_error']
    out += ['.Lprint_error:','    and $-16,%rsp','    mov $2,%edi','    call .Lwrite_all','    mov %ebx,%edi',
            '.Lexit:','    mov $60,%eax','    syscall','    ud2','.size _start,.-_start',PARSERS,
            '.section .rodata','.Ltrue:','.ascii "true\\n"','.Lfalse:','.ascii "false\\n"']
    for k,v in STATUSES.items():out += [f'.Lmsg{k}:',f'.ascii "{v}\\n"']
    out += ['.bss','.p2align 4','.Lbuffer:','.skip 64','.Lbuffer_end:','.section .note.GNU-stack,"",@progbits']
    return '\n'.join(out)+'\n'

def validate_executable(x):
    need(len(x)>=64 and x[:7]==b'\x7fELF\x02\x01\x01','not ELF64 little endian')
    t,m,v,entry,phoff,shoff,flags,ehsize,phentsize,phnum,shentsize,shnum,shstr=struct.unpack_from('<HHIQQQIHHHHHH',x,16)
    need(t==2 and m==62 and v==1 and entry>0 and ehsize==64 and phentsize==56 and 0<phnum<=32 and phoff+phnum*phentsize<=len(x),'invalid standalone ELF executable header')
    executable=False;stack=False;segments=[]
    for i in range(phnum):
        typ,fl,off,va,pa,filesz,memsz,al=struct.unpack_from('<IIQQQQQQ',x,phoff+i*phentsize)
        need(typ not in (2,3),'unexpected dynamic segment/interpreter')
        need(off+filesz<=len(x) and filesz<=memsz,'bad program segment')
        if typ==1:
            need(not (fl&1 and fl&2),'unexpected writable executable load segment')
            executable=executable or bool(fl&1 and va<=entry<va+filesz)
            segments.append({'flags':fl,'virtual_address':va,'file_bytes':filesz,'memory_bytes':memsz})
        if typ==0x6474e551:
            need(not fl&1,'executable stack forbidden');stack=True
    need(executable and stack,'missing executable entry or explicit nonexec stack')
    return {'entry_address':entry,'load_segments':segments,'dynamic_interpreter':False,'executable_stack':False}

def link_executable(raw,obj,manifest,*,fuel=DEFAULT_FUEL,work=None):
    entry=checked_entry(raw,obj,manifest);asm=shim_source(entry,fuel).encode('ascii')
    as_=Path('/usr/bin/as').resolve();ld=Path('/usr/bin/ld').resolve()
    need(as_.is_file() and ld.is_file() and os.access(as_,os.X_OK) and os.access(ld,os.X_OK),'trusted GNU as/ld unavailable')
    env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C'}
    before={str(p):filesha(p) for p in (as_,ld)}
    def run(*args):
        try:r=subprocess.run([str(x) for x in args],env=env,capture_output=True,timeout=30,check=False)
        except (OSError,subprocess.TimeoutExpired) as e:raise LinkError('platform linker failed: '+str(e)) from e
        need(r.returncode==0,'platform linker rejected: '+r.stderr.decode(errors='replace')[:1000])
        return r.stdout
    with tempfile.TemporaryDirectory(prefix='bind-elf-link-',dir=work) as tmp:
        d=Path(tmp);start=d/'start.s';shim=d/'start.o';business=d/'program.o';exe=d/'program'
        start.write_bytes(asm);business.write_bytes(obj)
        run(as_,'--64','-o',shim,start)
        run(ld,'-m','elf_x86_64','-static','-nostdlib','-z','noexecstack','--build-id=none','-e','_start','-o',exe,shim,business)
        linked=exe.read_bytes();shim_hash=filesha(shim)
        need(filesha(business)==manifest['object_sha256'],'native input object changed during link')
    versions=(run(as_,'--version').decode(errors='replace').splitlines()[0],run(ld,'--version').decode(errors='replace').splitlines()[0])
    need(all(filesha(p)==v for p,v in before.items()),'platform toolchain changed during link')
    info=validate_executable(linked)
    return linked,{'schema':'bind-amd64-executable-link-v1','target':'linux-x86_64','artifact_kind':'ELF_ET_EXEC',
        'implementation':'existing direct checked ELF object + native process ABI adapter + system GNU ld',
        'input_object_sha256':manifest['object_sha256'],'checked_ir_raw_sha256':manifest['ir_raw_sha256'],
        'executable_sha256':rawsha(linked),'native_entry':entry,'fuel_limit_u32':fuel,'argv_order':[p['id'] for p in entry['ports']],
        'argv_syntax':{'i64':'canonical signed decimal, exact i64 domain','i32':'canonical signed decimal, exact i32 domain',
                       'u32':'canonical unsigned decimal, exact u32 domain','bool':'true or false'},
        'stdout':'on status 0 exactly one canonical decimal or true/false line',
        'stderr':'on checked/argument/transport failure error code line (I/O availability permitting)',
        'exit_status':{str(k):v for k,v in STATUSES.items()}|{'0':'OK'},
        'adapter_assembly_sha256':rawsha(asm),'adapter_object_sha256':shim_hash,
        'linker_component_sha256':filesha(__file__),'toolchain_sha256':before,'assembler_version':versions[0],'linker_version':versions[1],
        'elf':info,'standalone_executable':True,'native_only':True}
