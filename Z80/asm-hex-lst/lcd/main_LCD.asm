; ============================================================
;  LCD USAGE EXAMPLE
;  INPUT:
;  HL = pointer to a null-terminated ASCII string
;  B  = column (0..19)
;  C  = row    (0..3)
; ============================================================
;  zmac version 18oct2022        http://48k.ca/zmac.html
; ============================================================
        .ORG 0x2000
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
    
    LD HL, MSG_END
    LD B, 9
    LD C, 3
    CALL LCD_PUTSTR
    
    HALT

MSG_HELLO: .DB "Hello, Southern!", 0
MSG_LCD:   .DB "SC 20x4 LCD", 0
MSG_OK:    .DB "Welcome!", 0
MSG_END:   .DB "Bye", 0

    ; LCD routines
    INCLUDE "LCD.asm"
