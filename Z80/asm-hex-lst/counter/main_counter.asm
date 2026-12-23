; ============================================================
;  LCD USAGE EXAMPLE - COUNTER 000..999 @ 250 ms
;
;  zasm - 8080/z80/z180 assembler (c) 1994 - 2025 Günter Woigk.
;  version 4.5.0, 2026-12-22, for Unix-Linux with gcc.
;  homepage: https://k1.spdns.de/zasm/
;  git repo: https://github.com/Megatokio/zasm
; ============================================================

        ORG 0x2000
               
MAIN:
    CALL LCD_INIT

    LD HL, MSG_HELLO
    LD B, 3
    LD C, 0
    CALL LCD_PUTSTR

    LD HL, MSG_LCD
    LD B, 5
    LD C, 1
    CALL LCD_PUTSTR

    LD HL, MSG_OK
    LD B, 6
    LD C, 2
    CALL LCD_PUTSTR

    ; --- Zera contador ---
    LD HL, 0
    LD (COUNTER), HL

COUNTER_LOOP:
    ; Converte COUNTER -> 3 dígitos ASCII
    CALL BIN2BCD3

    ; Posiciona cursor em (coluna 9, linha 3) — mesmo lugar do "Bye"
    LD B, 9
    LD C, 3
    CALL LCD_SETCURSOR

    ; Escreve os 3 dígitos
    LD A, (DIGIT_H)
    CALL LCD_CHAR
    LD A, (DIGIT_T)
    CALL LCD_CHAR
    LD A, (DIGIT_O)
    CALL LCD_CHAR

    ; Espera 250 ms
    CALL DELAY_250MS

    ; Incrementa com wrap em 1000
    LD HL, (COUNTER)
    INC HL
    LD A, H
    CP 0x04
    JR NC, .wrap       ; H >= 4  → >= 1024 → wrap
    CP 0x03
    JR NZ, .store
    LD A, L
    CP 0xE8
    JR NC, .wrap       ; HL >= 0x3E8 (1000) → wrap
    JR .store
.wrap:
    LD HL, 0
.store:
    LD (COUNTER), HL
    JR COUNTER_LOOP


; ============================================================
; BIN2BCD3 - Converte COUNTER (0..999) em 3 dígitos ASCII
; Modifica: A, HL
; ============================================================
BIN2BCD3:
    LD HL, (COUNTER)

    ; ---- Centenas ----
    LD A, 0x30
    LD (DIGIT_H), A
.loop_h:
    LD A, H
    OR A
    JR NZ, .sub100
    LD A, L
    CP 100
    JR C, .h_done
.sub100:
    LD A, L
    SUB 100
    LD L, A
    JR NC, .h_nb
    DEC H
.h_nb:
    LD A, (DIGIT_H)
    INC A
    LD (DIGIT_H), A
    JR .loop_h
.h_done:

    ; ---- Dezenas ----
    LD A, 0x30
    LD (DIGIT_T), A
.loop_t:
    LD A, L
    CP 10
    JR C, .t_done
    SUB 10
    LD L, A
    LD A, (DIGIT_T)
    INC A
    LD (DIGIT_T), A
    JR .loop_t
.t_done:

    ; ---- Unidades ----
    LD A, L
    ADD A, 0x30
    LD (DIGIT_O), A
    RET


; ============================================================
; DELAY_250MS - Aproximadamente 250 ms @ 4 MHz
;
; Preserva: A, F
; Modifica: DE
; Inclui RET, não inclui CALL do chamador.
; Total: 1.000.000 T-states = 250,000 ms @ 4 MHz
; ============================================================
DELAY_250MS:
    PUSH AF
    LD DE, 38460
.loop:
    DEC DE              ; 6 T
    LD A, D             ; 4 T
    OR E                ; 4 T
    JR NZ, .loop        ; 12 T (tomado) / 7 T (último)
    NOP                 ; 4 T  (ajuste fino)
    POP AF
    RET


; ---- Variáveis ----
COUNTER:   .DW 0
DIGIT_H:   .DB 0x30
DIGIT_T:   .DB 0x30
DIGIT_O:   .DB 0x30

; ---- Mensagens ----
MSG_HELLO: .DB "Hello, Southern!", 0
MSG_LCD:   .DB "SC 20x4 LCD", 0
MSG_OK:    .DB "Welcome!", 0

        ; LCD routines
        INCLUDE "LCD.asm"
