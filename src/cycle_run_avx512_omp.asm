section .rodata align=64
    V_R_MAX_SQ      times 16 dd (25 << 16)
    V_INV_LIM_SQ    times 16 dd (25 << 14)
    V_TWO           times 16 dd 2.0
    V_SCALE_Q16     times 16 dd 65536.0

section .text
    global cycle_run_avx512_omp

%macro vmul512_q16 3
    vpmovsxdq       zmm12, %2
    vpmovsxdq       zmm13, %3
    vpmullq         zmm12, zmm12, zmm13
    vpsraq          zmm12, zmm12, 16

    vextracti32x8   ymm14, %2, 1
    vextracti32x8   ymm15, %3, 1
    vpmovsxdq       zmm14, ymm14
    vpmovsxdq       zmm15, ymm15
    vpmullq         zmm14, zmm14, zmm15
    vpsraq          zmm14, zmm14, 16

    vpmovsqd        ymm12, zmm12
    vpmovsqd        ymm14, zmm14
    vinserti32x8    %1, zmm12, ymm14, 1
%endmacro

%macro vlimit512_inline 1
    vmul512_q16     zmm8, zmm0, zmm0
    vmul512_q16     zmm9, zmm1, zmm1
    vpaddd          zmm8, zmm8, zmm9
    vpaddd          zmm8, zmm8, %1

    vcvtdq2ps       zmm9, zmm8
    vrcp14ps        zmm10, zmm9
    vmovaps         zmm11, zmm23
    vfnmadd213ps    zmm11, zmm9, zmm10
    vmulps          zmm10, zmm10, zmm11

    vcvtdq2ps       zmm11, %1
    vmulps          zmm10, zmm10, zmm11
    vmulps          zmm10, zmm10, zmm24
    vcvtps2dq       zmm10, zmm10

    vmul512_q16     zmm0, zmm0, zmm10
    vmul512_q16     zmm1, zmm1, zmm10
%endmacro

cycle_run_avx512_omp:
    test            rdi, rdi
    jz              .exit_empty

    push            rbp
    mov             rbp, rsp
    push            rbx
    push            r12
    push            r13
    push            r14
    push            r15

    sub             rsp, 192
    and             rsp, -64

    mov             r12, rdx
    mov             r13, rcx
    mov             r14, r8
    mov             r15, r9

    vmovdqa32       zmm0, [r12]
    vmovdqa32       zmm1, [r13]
    vmovdqa32       zmm2, [r14]
    vmovdqa32       zmm3, [r15]

    mov             rax, [rbp + 16]
    mov             rbx, [rbp + 24]
    mov             rcx, [rbp + 32]
    mov             rdx, [rbp + 40]
    vmovdqa32       zmm16, [rax]
    vmovdqa32       zmm17, [rbx]
    vmovdqa32       zmm18, [rcx]
    vmovdqa32       zmm19, [rdx]

    mov             rax, [rbp + 48]
    vmovdqa32       zmm20, [rax]

    mov             r8,  [rbp + 56]
    mov             r9,  [rbp + 64]
    mov             rax, rsp
    lea             rbx, [rsp + 64]

    test            r8, r8
    cmovz           r8, rax
    cmovz           r9, rbx
    cmovz           rsi, rdi

    vmovdqa32       zmm21, [rel V_R_MAX_SQ]
    vmovdqa32       zmm22, [rel V_INV_LIM_SQ]
    vmovaps         zmm23, [rel V_TWO]
    vmovaps         zmm24, [rel V_SCALE_Q16]
    vpxord          zmm25, zmm25, zmm25

    xor             r10, r10

align 32
.tick_loop:
    mov             eax, r10d
    and             eax, 0xFF

    test            eax, eax
    jnz             .check_inversion
    test            r10, r10
    jz              .phase_babylon

    vpsravd         zmm4, zmm2, zmm20
    vpsubd          zmm2, zmm2, zmm4
    vpsravd         zmm4, zmm0, zmm20
    vpaddd          zmm2, zmm2, zmm4

    vpsravd         zmm4, zmm3, zmm20
    vpsubd          zmm3, zmm3, zmm4
    vpsravd         zmm4, zmm1, zmm20
    vpaddd          zmm3, zmm3, zmm4

    vmovdqa32       zmm5, zmm0
    vmovdqa32       zmm6, zmm1
    vmovdqa32       zmm0, zmm2
    vmovdqa32       zmm1, zmm3
    vlimit512_inline zmm22
    vmovdqa32       zmm2, zmm0
    vmovdqa32       zmm3, zmm1

    vpsubd          zmm0, zmm25, zmm6
    vpaddd          zmm0, zmm0, zmm2
    vpsubd          zmm1, zmm25, zmm5
    vpaddd          zmm1, zmm1, zmm3

    mov             rax, rsp
    lea             rbx, [rsp + 64]
    mov             ecx, 64
    xor             edx, edx

    cmp             r10, rsi
    cmovae          rax, r8
    cmovae          rbx, r9
    cmovae          rdx, rcx

    vmovntdq        [rax], zmm0
    vmovntdq        [rbx], zmm1
    add             r8, rdx
    add             r9, rdx
    jmp             .next_tick

.check_inversion:
    cmp             eax, 0x80
    jne             .check_half
    vpsubd          zmm4, zmm25, zmm1
    vpsubd          zmm1, zmm25, zmm0
    vmovdqa32       zmm0, zmm4
    jmp             .next_tick

.check_half:
    cmp             eax, 0x80
    jg              .phase_armageddon

.phase_babylon:
    vmul512_q16     zmm6, zmm0, zmm16
    vmul512_q16     zmm7, zmm1, zmm17
    vpsubd          zmm6, zmm6, zmm7

    vmul512_q16     zmm7, zmm0, zmm17
    vmul512_q16     zmm8, zmm1, zmm16
    vpaddd          zmm7, zmm7, zmm8

    vpsrad          zmm4, zmm2, 3
    vpaddd          zmm0, zmm6, zmm4
    vpsrad          zmm4, zmm3, 3
    vpaddd          zmm1, zmm7, zmm4

    vlimit512_inline zmm21
    jmp             .next_tick

.phase_armageddon:
    vpsrad          zmm4, zmm2, 3
    vpsubd          zmm0, zmm0, zmm4
    vpsrad          zmm4, zmm3, 3
    vpsubd          zmm1, zmm1, zmm4

    vmul512_q16     zmm6, zmm0, zmm18
    vmul512_q16     zmm7, zmm1, zmm19
    vpsubd          zmm6, zmm6, zmm7

    vmul512_q16     zmm7, zmm0, zmm19
    vmul512_q16     zmm8, zmm1, zmm18
    vpaddd          zmm1, zmm7, zmm8
    vmovdqa32       zmm0, zmm6

.next_tick:
    inc             r10
    cmp             r10, rdi
    jb              .tick_loop

    sfence

    vmovdqa32       [r12], zmm0
    vmovdqa32       [r13], zmm1
    vmovdqa32       [r14], zmm2
    vmovdqa32       [r15], zmm3
    vzeroupper

    lea             rsp, [rbp - 40]
    pop             r15
    pop             r14
    pop             r13
    pop             r12
    pop             rbx
    pop             rbp

.exit_empty:
    ret
