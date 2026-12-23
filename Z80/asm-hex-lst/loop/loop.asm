; ============================================================
;  Counting with relays
;
;  zasm - 8080/z80/z180 assembler (c) 1994 - 2025 Günter Woigk.
;  version 4.5.0, 2026-12-22, for Unix-Linux with gcc.
;  homepage: https://k1.spdns.de/zasm/
;  git repo: https://github.com/Megatokio/zasm
; ============================================================

    ORG 0x2000
    RELAY   EQU     0x81
        
        LD A, 0x01
LOOP:   INC A
        OUT (RELAY), A
        LD (0x2020),A
        CALL DELAY
        JR LOOP

; ============================================================
; DELAY
; ============================================================
DELAY:
    PUSH AF                 ; 11 T
    LD B, 2                 ; 7 T   - duas passadas externas
OUTER:
    LD DE, 18000            ; 10 T  - contador interno
INNER:
    DEC DE                  ; 6 T
    LD A, D                 ; 4 T
    OR E                    ; 4 T
    JR NZ, INNER            ; 12 T tomado / 7 T último
    DJNZ OUTER              ; 13 T tomado / 8 T último

    POP AF                  ; 10 T
    RET                     ; 10 T
