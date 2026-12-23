; ============================================================
;  LCD HD44780 20x4 for Southern Cross SBC
;  Emulated hardware:
;    0x90 = DATA  (D0-D7)
;    0x91 = CTRL  (bit0=RS, bit1=E)  - latch on falling edge of E
; ============================================================

LCD_DATA    .EQU 0x90
LCD_CTRL    .EQU 0x91

; ============================================================
;  LCD_INIT - Initializes the LCD (call once at boot)
;  Does not modify registers.
; ============================================================
LCD_INIT:
    PUSH AF
    PUSH BC
    LD B, 200
    CALL LCD_DELAY_LONG
    LD A, 0x38            ; Function set: 8-bit, 2 lines, 5x8
    CALL LCD_CMD
    LD A, 0x38
    CALL LCD_CMD
    LD A, 0x38
    CALL LCD_CMD
    LD A, 0x0C            ; Display ON, cursor OFF, blink OFF
    CALL LCD_CMD
    LD A, 0x01            ; Clear display
    CALL LCD_CMD
    LD B, 100
    CALL LCD_DELAY_LONG
    LD A, 0x06            ; Entry mode: increment, no shift
    CALL LCD_CMD
    POP BC
    POP AF
    RET

; ============================================================
;  LCD_CMD - Sends command (A = byte, RS=0)
;  Preserves AF, BC, HL.
; ============================================================
LCD_CMD:
    PUSH AF
    OUT (LCD_DATA), A
    LD A, 0x00            ; RS=0, E=0
    OUT (LCD_CTRL), A
    LD A, 0x02            ; RS=0, E=1
    OUT (LCD_CTRL), A
    LD A, 0x00            ; RS=0, E=0 (closes latch)
    OUT (LCD_CTRL), A
    POP AF
    RET

; ============================================================
;  LCD_CHAR - Sends character (A = ASCII, RS=1)
;  Preserves AF, HL. BC may be changed.
; ============================================================
LCD_CHAR:
    PUSH AF
    OUT (LCD_DATA), A
    LD A, 0x01            ; RS=1, E=0
    OUT (LCD_CTRL), A
    LD A, 0x03            ; RS=1, E=1
    OUT (LCD_CTRL), A
    LD A, 0x01            ; RS=1, E=0 (closes latch)
    OUT (LCD_CTRL), A
    POP AF
    RET

; ============================================================
;  LCD_PUTSTR - Writes string at (column, line)
;
;  INPUT:
;    HL = pointer to null-terminated ASCII string
;    B  = column (0..19)
;    C  = line   (0..3)
;
;  OUTPUT:
;    HL = points to byte after null terminator
;    B  = final column (20 if end of line reached)
;    C  = line (unchanged)
;
;  PRESERVES: DE
;  MODIFIES: A, B, C, HL
; ============================================================
LCD_PUTSTR:
    PUSH DE
    
    ; Sanitize line
    LD A, C
    AND 0x03
    LD C, A
    
    ; Sanitize column
    LD A, B
    CP 20
    JR C, .col_ok
    LD B, 19
.col_ok:
    
    ; Calculate DDRAM base of line
    LD A, C
    OR A
    JR NZ, .l1
    LD D, 0x00
    JR .base
.l1: CP 1
    JR NZ, .l2
    LD D, 0x40
    JR .base
.l2: CP 2
    JR NZ, .l3
    LD D, 0x14
    JR .base
.l3: LD D, 0x54
.base:
    
    ; "Set DDRAM address" command
    LD A, D
    ADD A, B
    OR 0x80
    CALL LCD_CMD
    
    ; Write string (truncates at end of line)
.loop1:
    LD A, (HL)
    OR A
    JR Z, .done
    LD A, B
    CP 20
    JR NC, .done
    LD A, (HL)
    CALL LCD_CHAR
    INC HL
    INC B
    JR .loop1
.done:
    POP DE
    RET

; ============================================================
;  LCD_CLEAR - Clears display and returns cursor to home
; ============================================================
LCD_CLEAR:
    PUSH AF
    LD A, 0x01
    CALL LCD_CMD
    LD B, 100
    CALL LCD_DELAY_LONG
    POP AF
    RET

; ============================================================
;  LCD_SETCURSOR - Only positions the cursor
;  B = column, C = line
; ============================================================
LCD_SETCURSOR:
        PUSH AF
        PUSH BC
        PUSH DE
        LD A, C
        AND 0x03
        LD C, A
        LD A, B
        CP 20
        JR C, .ok
        LD B, 19
.ok:
        LD A, C
        OR A
        JR NZ, .l11
        LD D, 0x00
        JR .apply
.l11:   CP 1
        JR NZ, .l22
        LD D, 0x40
        JR .apply
.l22:   CP 2
        JR NZ, .l33
        LD D, 0x14
        JR .apply
.l33:   LD D, 0x54
.apply:
        LD A, D
        ADD A, B
        OR 0x80
        CALL LCD_CMD
        POP DE
        POP BC
        POP AF
        RET

; ============================================================
;  Delays (compatibility with real hardware)
; ============================================================
LCD_DELAY_LONG:
    PUSH BC
    LD B, 255
.d1:
    PUSH BC
    LD B, 100
.d2:
    DJNZ .d2
    POP BC
    DJNZ .d1
    POP BC
    RET

