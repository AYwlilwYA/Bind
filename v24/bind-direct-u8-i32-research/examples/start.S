# Test-only Linux AMD64 syscall wrapper; emitted Bind object itself has no syscall.
.text
.globl _start
.type _start,@function
_start:
    and $-16,%rsp
    call verify
    mov %eax,%edi
    mov $60,%eax
    syscall
    ud2
.globl emit_record
.type emit_record,@function
emit_record:
    mov %rsi,%rdx
    mov %rdi,%rsi
    mov $1,%edi
    mov $1,%eax
    syscall
    ret
.section .note.GNU-stack,"",@progbits
