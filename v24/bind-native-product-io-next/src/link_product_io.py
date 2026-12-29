"""Bounded fixed typed JSON process boundary for the existing private
native product ABI. No runtime parser for arbitrary JSON, no source/IR
evaluation. Output real values in canonical compact UTF-8 JSON."""
from pathlib import Path
import os,sys,json,re,subprocess,tempfile,struct
H=Path(__file__).resolve().parents[1];R=H.parent
sys.path.insert(0,str(R/'bind-native-recursive-next/src'))
from link_recursive import PARSERS,DIAGNOSTIC,validate_executable,STATUSES,DEFAULT_FUEL,rawsha,filesha,need,LinkError,sym
from recursive_plan import arena
from i386 import Reject
from product_io_plan import parse_plan,shape_type,layout,scalar,product,wire
MAX_JSON_ARG=32768
# Fixed grammar native scanner. Record keys match exact canonical UTF-8
# JSON quoted token spelling; caller may reorder fields and whitespace.
JSON_HELPERS=r"""
.Ljson_skip:
    cmpb $32,(%rdi)
    je .Ljson_ws
    cmpb $9,(%rdi)
    je .Ljson_ws
    cmpb $10,(%rdi)
    je .Ljson_ws
    cmpb $13,(%rdi)
    jne .Ljson_skip_done
.Ljson_ws:
    inc %rdi
    jmp .Ljson_skip
.Ljson_skip_done:
    ret
.Ljson_bounded:
    xor %ecx,%ecx
.Ljson_bound_loop:
    cmp $32768,%ecx
    jae .Ljson_fail
    cmpb $0,(%rdi,%rcx)
    je .Ljson_ok
    inc %ecx
    jmp .Ljson_bound_loop
# RDI source (unchanged on failure), RSI exact token, ECX length.
.Ljson_match:
    xor %edx,%edx
.Ljson_match_loop:
    movzbl (%rdi,%rdx),%eax
    cmp (%rsi,%rdx),%al
    jne .Ljson_fail
    inc %edx
    cmp %ecx,%edx
    jb .Ljson_match_loop
    add %rcx,%rdi
    jmp .Ljson_ok
# Parse i64 from JSON prefix; enclosing record consumes exact delimiter.
.Ljson_i64:
    xor %r8d,%r8d
    cmpb $45,(%rdi)
    jne .Ljson_i64_first
    mov $1,%r8d
    inc %rdi
.Ljson_i64_first:
    movzbl (%rdi),%ecx
    cmp $48,%ecx
    jne .Ljson_nonzero
    inc %rdi
    xor %eax,%eax
    jmp .Ljson_ok
.Ljson_nonzero:
    cmp $49,%ecx
    jb .Ljson_fail
    cmp $57,%ecx
    ja .Ljson_fail
    xor %eax,%eax
    movabs $922337203685477580,%r9
.Ljson_digits:
    movzbl (%rdi),%ecx
    sub $48,%ecx
    cmp $9,%ecx
    ja .Ljson_num_done
    cmp %r9,%rax
    ja .Ljson_fail
    jb .Ljson_accum
    cmp $8,%ecx
    ja .Ljson_fail
.Ljson_accum:
    lea (%rax,%rax,4),%rax
    lea (%rcx,%rax,2),%rax
    inc %rdi
    jmp .Ljson_digits
.Ljson_num_done:
    test %r8d,%r8d
    jne .Ljson_negative
    test %rax,%rax
    js .Ljson_fail
    jmp .Ljson_ok
.Ljson_negative:
    neg %rax
    jmp .Ljson_ok
.Ljson_bool:
    cmpb $116,(%rdi)
    jne .Ljson_bool_false
    cmpb $114,1(%rdi)
    jne .Ljson_fail
    cmpb $117,2(%rdi)
    jne .Ljson_fail
    cmpb $101,3(%rdi)
    jne .Ljson_fail
    add $4,%rdi
    mov $1,%eax
    jmp .Ljson_ok
.Ljson_bool_false:
    cmpb $102,(%rdi)
    jne .Ljson_fail
    cmpb $97,1(%rdi)
    jne .Ljson_fail
    cmpb $108,2(%rdi)
    jne .Ljson_fail
    cmpb $115,3(%rdi)
    jne .Ljson_fail
    cmpb $101,4(%rdi)
    jne .Ljson_fail
    add $5,%rdi
    xor %eax,%eax
.Ljson_ok:
    clc
    ret
.Ljson_fail:
    stc
    ret
# Append actual signed math carrier in RAX to a bounded output cursor RDI.
.Ljson_append_i64:
    test %rax,%rax
    jns .Ljson_append_digits
    movb $45,(%rdi)
    inc %rdi
    neg %rax
.Ljson_append_digits:
    lea .Ljson_decimal_end(%rip),%rsi
    xor %ecx,%ecx
    mov $10,%r9d
.Ljson_append_loop:
    xor %edx,%edx
    div %r9
    add $48,%dl
    dec %rsi
    mov %dl,(%rsi)
    inc %ecx
    test %rax,%rax
    jne .Ljson_append_loop
    rep movsb
    ret
"""
def canonical_key(k):return json.dumps(k,ensure_ascii=False,separators=(',',':')).encode('utf8')
def encoded_max(t):
 if t=='i64':return 20
 if t=='bool':return 5
 return 2+max(0,len(t[1])-1)+sum(len(canonical_key(k))+1+encoded_max(v)for k,v in t[1])
def checked_entry(raw,obj,m,max_frames):
 try:p,states,peaks,plan=parse_plan(raw)
 except (Reject,ValueError,KeyError,TypeError,IndexError)as e:raise LinkError(str(e))from e
 fs=p['functions'];f=fs[p['entry']]
 need(m['schema']==1 and m['target']=='x86_64-direct-fixed-product-json'and m['abi']=='bind-amd64-private-fixed-product-v1','private product JSON ABI identity mismatch')
 need(m['ir_raw_sha256']==rawsha(raw)and m['object_sha256']==rawsha(obj)and m['activation_layout']==plan,'product layout/IR/object pin mismatch')
 need(len(obj)>64 and obj[:7]==b'\x7fELF\x02\x01\x01'and struct.unpack_from('<HH',obj,16)==(1,62),'actual ELF64 ET_REL required')
 need(isinstance(m['symbols'],dict)and len(m['symbols'])==len(fs),'native symbol table mismatch')
 for v in fs:
    s=m['symbols'].get(v['id']);ports=v['ports']
    need(isinstance(s,dict)and s['symbol']==sym(v['id'])and s['ports']==[p['id']for p in ports]and s['types']==[p['type']for p in ports]and s['returns']==v['returns'],'exact stable symbol/ports mismatch')
 need(m['entry']==f['id'],'entry mismatch')
 ps=[{'id':v['id'],'type':v['type']}for v in f['ports']];ret=f['returns']
 entry={'id':f['id'],'schema':1,'abi':m['abi'],'symbol':sym(f['id']),'ports':ps,'returns':ret}
 try:resource=arena(plan,len(ps),max_frames)
 except (Reject,ValueError)as e:raise LinkError(str(e))from e
 return entry,resource
def shim_source(entry,fuel,resource,report):
 need(type(fuel)is int and 1<=fuel<=0xffffffff,'positive u32 fuel required')
 need(type(report)is bool and re.fullmatch(r'bind_[0-9a-f]{24}',entry['symbol']),'invalid launcher identity')
 types=[shape_type(v['type'])for v in entry['ports']];ret=shape_type(entry['returns']);n=len(types);outgoing=resource['root_outgoing_bytes'];size=resource['mapping_bytes'];frames=resource['max_frames']
 offsets=[];off=0
 for t in types:offsets.append(off);off+=layout(t)[0]
 result_at=off;fuel_at=result_at+layout(ret)[0];depth_at=fuel_at+8;oldframe=((depth_at+12+15)//16)*16
 cap=encoded_max(ret)+1;need(cap<=128*1024 and oldframe<=8192,'bounded JSON launcher layout')
 tokens={};parsers={}
 def token(b):
    if b not in tokens:tokens[b]='.Ljson_token_'+str(len(tokens))
    return tokens[b]
 def append(b):return [f'    lea {token(b)}(%rip),%rsi',f'    mov ${len(b)},%ecx','    rep movsb']
 def parser(t):
    if t not in parsers:parsers[t]='.Lparse_record_'+str(len(parsers))
    return parsers[t]
 for t in types:
    if product(t):parser(t)
 out=['.text','.globl _start','.type _start,@function','.p2align 4','_start:','    cld',
      '    mov %rsp,%r12',f'    cmpq ${n+1},0(%r12)','    jne .Lbadarg','    and $-16,%rsp',f'    sub ${oldframe},%rsp']
 for i,t in enumerate(types):
    out.append(f'    mov {16+8*i}(%r12),%rdi')
    if scalar(t):
        out += [f'    call .Lparse_{t}','    jc .Lbadarg',f'    mov %rax,{offsets[i]}(%rsp)']
    else:
        out += ['    call .Ljson_bounded','    jc .Lbadarg','    call .Ljson_skip',f'    lea {offsets[i]}(%rsp),%rsi',f'    call {parser(t)}',
                '    jc .Lbadarg','    call .Ljson_skip','    cmpb $0,(%rdi)','    jne .Lbadarg']
 out += ['    mov %rsp,%r14',f'    lea {depth_at}(%r14),%r15',f'    movl ${fuel},{fuel_at}(%r14)',
         f'    movl ${frames},0(%r15)','    movl $0,4(%r15)',f'    movl ${frames},8(%r15)',
         '    xor %edi,%edi',f'    mov ${size},%esi','    mov $3,%edx','    mov $34,%r10d','    mov $-1,%r8','    xor %r9d,%r9d','    mov $9,%eax','    syscall',
         '    cmp $-4095,%rax','    jae .Lresource','    mov %rax,%r13','    mov %r13,%rdi',f'    mov ${resource["lower_guard_bytes"]},%esi',
         '    xor %edx,%edx','    mov $10,%eax','    syscall','    test %rax,%rax','    jne .Lresource','    mov %r13,%rsp',f'    add ${size},%rsp']
 if outgoing:out.append(f'    sub ${outgoing},%rsp')
 for i in range(4,n):out += [f'    {"lea" if product(types[i])else"mov"} {offsets[i]}(%r14),%rax',f'    mov %rax,{8*(i-4)}(%rsp)']
 out += [f'    lea {result_at}(%r14),%rdi',f'    lea {fuel_at}(%r14),%rsi']
 for i,reg in enumerate(['rdx','rcx','r8','r9'][:n]):out.append(f'    {"lea" if product(types[i])else"mov"} {offsets[i]}(%r14),%{reg}')
 out += [f'    call {entry["symbol"]}','    mov %eax,%ebx','    mov %r14,%rsp',f'    cmpl ${frames},0(%r15)','    jne .Lbadstatus']
 if report:
    out += ['    mov $2,%edi','    lea .Ldiag_prefix(%rip),%rsi','    mov $20,%edx','    call .Lwrite_all','    jc .Lio',
            f'    mov ${fuel},%eax',f'    sub {fuel_at}(%r14),%eax','    call .Ldiag_u32','    jc .Lio',
            '    mov $2,%edi','    lea .Ldiag_peak(%rip),%rsi','    mov $6,%edx','    call .Lwrite_all','    jc .Lio','    mov 4(%r15),%eax',
            '    call .Ldiag_u32','    jc .Lio','    mov $2,%edi','    lea .Ldiag_newline(%rip),%rsi','    mov $1,%edx','    call .Lwrite_all','    jc .Lio']
 out += ['    mov %ebx,%eax','    test %eax,%eax','    jne .Lnative_error']
 # Validate all Boolean result carriers before any stdout output.
 def validate(t,offset):
    if t=='bool':return [f'    cmpq $1,{offset}(%r14)','    ja .Lbadstatus']
    return [a for _,d,v in layout(t)[1]for a in validate(v,offset+d)]if product(t)else[]
 out+=validate(ret,result_at)+['    lea .Ljson_output(%rip),%rdi']
 index=0
 def print_t(t,offset):
    nonlocal index
    if t=='i64':return [f'    mov {offset}(%r14),%rax','    call .Ljson_append_i64']
    if t=='bool':
       k=index;index+=1;yes=f'.Ljson_true_{k}';end=f'.Ljson_bool_done_{k}'
       return [f'    cmpq $1,{offset}(%r14)',f'    je {yes}',*append(b'false'),f'    jmp {end}',yes+':',*append(b'true'),end+':']
    a=append(b'{')
    for k,(f,off,v) in enumerate(layout(t)[1]):
       if k:a+=append(b',')
       a+=append(canonical_key(f)+b':')+print_t(v,offset+off)
    return a+append(b'}')
 out+=print_t(ret,result_at)+['    movb $10,(%rdi)','    inc %rdi','    mov %rdi,%rdx','    lea .Ljson_output(%rip),%rsi','    sub %rsi,%rdx',
      '    mov $1,%edi','    call .Lwrite_all','    jc .Lio','    xor %edi,%edi','    jmp .Lexit','.Lnative_error:']
 for k in (1,2,3,4,5,8):out += [f'    cmp ${k},%eax',f'    je .Lerr{k}']
 out += ['    jmp .Lbadstatus','.Lbadarg:','    jmp .Lerr3','.Lio:','    jmp .Lerr6','.Lbadstatus:','    jmp .Lerr7','.Lresource:','    jmp .Lerr9']
 for k,name in STATUSES.items():out += [f'.Lerr{k}:',f'    mov ${k},%ebx',f'    lea .Lmsg{k}(%rip),%rsi',f'    mov ${len(name)+1},%edx','    jmp .Lprint_error']
 out += ['.Lprint_error:','    and $-16,%rsp','    mov $2,%edi','    call .Lwrite_all','    mov %ebx,%edi','.Lexit:','    mov $60,%eax','    syscall','    ud2','.size _start,.-_start',PARSERS,JSON_HELPERS]
 if report:out.append(DIAGNOSTIC)
 # For each exact product type, a bounded recursive parser with per-record
 # mandatory field-set bitmask. No unknown-key skipping or runtime schema.
 done=set()
 while len(done)<len(parsers):
    for t,l in list(parsers.items()):
       if t in done:continue
       done.add(t);fields=layout(t)[1];loop=l+'_loop';fail=l+'_fail';success=l+'_ok';end=l+'_end';comma=l+'_comma'
       out += [l+':','    push %r12','    push %r13','    sub $8,%rsp','    mov %rsi,%r12','    xor %r13d,%r13d','    cmpb $123,(%rdi)',f'    jne {fail}','    inc %rdi',loop+':','    call .Ljson_skip']
       for i,(k,off,v) in enumerate(fields):
          b=canonical_key(k);out += [f'    lea {token(b)}(%rip),%rsi',f'    mov ${len(b)},%ecx','    call .Ljson_match',f'    jnc {l}_field_{i}']
       out.append(f'    jmp {fail}')
       for i,(k,off,v) in enumerate(fields):
          out += [f'{l}_field_{i}:',f'    btsl ${i},%r13d',f'    jc {fail}','    call .Ljson_skip','    cmpb $58,(%rdi)',f'    jne {fail}','    inc %rdi','    call .Ljson_skip']
          if scalar(v):out += [f'    call .Ljson_{v}',f'    jc {fail}',f'    mov %rax,{off}(%r12)']
          else:out += [f'    lea {off}(%r12),%rsi',f'    call {parser(v)}',f'    jc {fail}']
          out.append(f'    jmp {end}')
       mask=(1<<len(fields))-1
       out += [end+':','    call .Ljson_skip','    cmpb $44,(%rdi)',f'    je {comma}','    cmpb $125,(%rdi)',f'    jne {fail}',
               f'    cmpl $0x{mask:x},%r13d',f'    jne {fail}','    inc %rdi',f'    jmp {success}',
               comma+':','    inc %rdi',f'    jmp {loop}',
               fail+':','    lea 8(%rsp),%rsp','    pop %r13','    pop %r12','    stc','    ret',
               success+':','    lea 8(%rsp),%rsp','    pop %r13','    pop %r12','    clc','    ret']
 out+=['.section .rodata']
 if report:out += ['.Ldiag_prefix:','.ascii "BIND_RESOURCE steps="','.Ldiag_peak:','.ascii " peak="','.Ldiag_newline:','.ascii "\\n"']
 # PARSERS doesn't reference true/false strings; diagnostics uses .Lbuffer.
 for k,v in STATUSES.items():out += [f'.Lmsg{k}:',f'.ascii "{v}\\n"']
 for b,l in tokens.items():out += [l+':','.byte '+','.join(map(str,b))]
 out += ['.bss','.p2align 4','.Lbuffer:','.skip 64','.Lbuffer_end:','.Ljson_decimal:','.skip 24','.Ljson_decimal_end:',
         '.Ljson_output:',f'.skip {cap}','.section .note.GNU-stack,"",@progbits']
 return '\n'.join(out)+'\n',{'arg_layout_bytes':[layout(t)[0]for t in types],'entry_output_value_bytes':layout(ret)[0],
    'output_buffer_capacity_bytes':cap,'host_transport_stack_bytes':oldframe,'max_record_argument_bytes_exclusive':MAX_JSON_ARG}
def link_product_io(raw,obj,manifest,*,fuel=DEFAULT_FUEL,max_frames,resource_report=False,work=None):
 helperpaths=[H/'src/product_io_plan.py',R/'bind-native-product-next/src/product_plan.py',R/'bind-native-recursive-next/src/link_recursive.py',R/'bind-native-recursive-next/src/recursive_plan.py',R/'bind-native-mixed-next/src/link_executable.py',R/'bind-machine-core-probe/src/layout.py']
 helpers={str(q.relative_to(R)):filesha(q)for q in helperpaths}
 entry,resource=checked_entry(raw,obj,manifest,max_frames);src,transport=shim_source(entry,fuel,resource,resource_report);asm=src.encode('ascii')
 as_=Path('/usr/bin/as').resolve();ld=Path('/usr/bin/ld').resolve();need(as_.is_file()and ld.is_file(),'trusted GNU as/ld required')
 before={str(p):filesha(p)for p in (as_,ld)};env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C'}
 def run(*args):
    try:r=subprocess.run([str(x)for x in args],env=env,capture_output=True,timeout=30)
    except (OSError,subprocess.TimeoutExpired)as e:raise LinkError('native linker failure '+str(e))from e
    need(r.returncode==0,'native linker rejected: '+r.stderr.decode(errors='replace')[:1000]);return r.stdout
 with tempfile.TemporaryDirectory(prefix='bind-product-json-elf-',dir=work)as td:
    d=Path(td);start=d/'start.s';shim=d/'start.o';business=d/'program.o';exe=d/'program'
    start.write_bytes(asm);business.write_bytes(obj);run(as_,'--64','-o',shim,start)
    run(ld,'-m','elf_x86_64','-static','-nostdlib','-z','noexecstack','--build-id=none','-e','_start','-o',exe,shim,business)
    linked=exe.read_bytes();shim_hash=filesha(shim);need(filesha(business)==manifest['object_sha256'],'object changed')
 need(all(filesha(p)==h for p,h in before.items())and all(filesha(R/k)==v for k,v in helpers.items()),'native linker/helper changed')
 return linked,{'schema':'bind-amd64-fixed-product-json-executable-v1','target':'linux-x86_64','artifact_kind':'ELF_ET_EXEC',
    'input_object_sha256':manifest['object_sha256'],'checked_ir_raw_sha256':manifest['ir_raw_sha256'],'executable_sha256':rawsha(linked),
    'native_entry':entry,'argv_order':[v['id']for v in entry['ports']],'fuel_limit_u32':fuel,'resource':resource,'transport':transport,
    'record_argv':'one JSON object per record port; exact fields, canonical quoted key spellings, optional whitespace and any field order; only nested i64/Bool products',
    'stdout':'one compact UTF-8 JSON value followed by newline on success, no result on checked trap or invalid input',
    'resource_report':resource_report,'resource_report_protocol':'stderr BIND_RESOURCE steps=N peak=N after entered execution'if resource_report else None,
    'exit_status':{str(k):v for k,v in STATUSES.items()}|{'0':'OK'},'adapter_assembly_sha256':rawsha(asm),'adapter_object_sha256':shim_hash,
    'linker_component_sha256':filesha(__file__),'launcher_helper_sha256':helpers,'toolchain_sha256':before,'elf':validate_executable(linked),'standalone_executable':True,'native_only':True}
