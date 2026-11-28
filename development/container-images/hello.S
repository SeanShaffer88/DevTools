/* Original MIT Linux/amd64 entrypoint. No libc or compiler-runtime calls.
 * Linux v6.12 x86 syscall table: write=1, exit=60.
 */
.intel_syntax noprefix
.section .rodata
message:
    .ascii "DevTools offline OCI fixture\n"
.set message_size, . - message
.section .text
.global _start
.type _start, @function
_start:
    mov eax, 1
    mov edi, 1
    lea rsi, [rip + message]
    mov edx, OFFSET message_size
    syscall
    cmp rax, OFFSET message_size
    jne failed
    xor edi, edi
    jmp finish
failed:
    mov edi, 1
finish:
    mov eax, 60
    syscall
.size _start, . - _start
.section .note.GNU-stack,"",@progbits
