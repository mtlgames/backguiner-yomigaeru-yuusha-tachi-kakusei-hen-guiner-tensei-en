; English text engine for the game's executable. Assembled by tools/engine.py; docs/re/engine.md explains it.
; Symbols from engine.py: CODE, FONT, PTRS (addresses in the payload), PAYLOAD_END, SCRIPT_BUFFER, and those of movies.asm.
; Text codes it adds, all unused by the game:
;   01        proportional font on        02        off (the game's 8 px and 12 px cells)
;   03 a b    pen to x = (a & 1F) << 5 | (b & 1F), counted from the window's left edge
;   04 a b    inserts string (a & 1F) << 5 | (b & 1F) of the table PTRS
; A string with a lowercase letter starts in the proportional font, any other one as the game draws it.
; Window: +0 surface, +4 x, +6 y, +8 w, +A h, +C pen x, +E pen y, +10 ink, +12 shadow (-1 none), +14 paper (-1: the
; surface's), +16 cell, +17 line height, +18 baseline, +1A typing delay, +1C flags. Surface: +4 x, +6 y, +8 w, +A h, +C paper.

.psx
.open EXE_FILE, 0x8000F800

WINDOW      equ 0x8006A184      ; the current window
FLAG_VWF    equ 0x0100          ; window flag the game never uses
FLAG_BOLD   equ 0x1000
FLAG_SKIP   equ 0x2000
CONFIRM     equ 0x8006A250

fill        equ 0x800248B4      ; (surface, x, y, w, h, colour)
putchar     equ 0x8002596C      ; (window, code)
print       equ 0x80025E84      ; (window, string)
vsprintf    equ 0x800206EC      ; (out, format, &arguments)
wait_key    equ 0x8002C8E0      ; (buttons, frames)
draw_sync   equ 0x8004B8B4
load_image  equ 0x8004BB60      ; (rectangle, pixels)
store_image equ 0x8004BBC0

; ---- memory: the payload lies between the BSS and the heap; bigger script buffers (they fit in their pool)
.org 0x8004922C
    lui   a0, hi(PAYLOAD_END)
    addiu a0, a0, lo(PAYLOAD_END)
.org 0x80021C88
    addiu s0, s0, SCRIPT_BUFFER

; ---- windows that are too narrow for full English words (docs/re/engine.md lists the old sizes)
.org 0x8002BB0C                 ; before the windows of a speaker's message
    jal   plate_clear
.org 0x8002BB44                 ; speaker's name (w 96): as wide as the name. Its delay slot loads half of a0
    jal   plate_width
.org 0x80035008
    li    a0, 240               ; unit menu: x of its place on the right,
.org 0x80035024
    li    a2, 48                ; its width
.org 0x800353B0
    li    a2, 72                ; system menu
.org 0x8002E980
    li    a2, 80                ; page number of the save list: x, width
.org 0x8002E988
    li    v0, 56
.org 0x8003C014
    li    a0, 96                ; unit list: x of the pilots' names, in the head and in the rows
.org 0x8003C134
    li    a0, 96
.org 0x8002EB4C                 ; save list: x of the chapter's title, after "1."
    li    a1, 14
.org 0x8003AEF0                 ; weapon: x of the shots left, after "Uses" or "Ammo"
    li    a1, 212
.org 0x8003B45C                 ; status: x of LV and EXP (was 128), after the pilot's name in bold,
    li    a0, 140
.org 0x8003A784                 ; and of the bar behind them (was 184)
    li    a2, 196
.org 0x8003B1EC                 ; pilot's profile: four lines of 12 px instead of three of 16
    sw    s7, 0x28(sp)          ; line height = the cell, 12
    sw    s7, 0x2C(sp)          ; baseline
.org 0x80040748                 ; battle messages and quotes: three lines of 12 px instead of two of 16
    li    a3, 183               ; y
.org 0x80040754
    li    v0, 36                ; height
.org 0x80040770
    li    v0, 12                ; line height
.org 0x80040778
    li    v0, 12                ; baseline

; ---- hooks. Those at a function's start are "j new; nop": the draw log of tools/debug/warp.lua moves two instructions
.org 0x80025E84
    j     print_entry
    nop
.org 0x80025EB4                 ; head of print's loop
    j     print_token
    nop
.org 0x80026324
    jal   putchar_even
.org 0x80026778
    j     printf_entry
    nop
.org 0x800206EC
    j     vsprintf_entry
    nop
.org 0x80027874                 ; menu(): copies its items before it splits them
    jal   expand_copy
.org 0x800267D0
    j     message_entry
    nop
.org 0x80026864
    jal   putchar_even
.org 0x80026988                 ; message(): anything but 2-byte characters, _ and ,
    j     message_ascii
    nop

; ---- movies (movies.asm)
sprintf     equ 0x800208A4
dec_dct_in  equ 0x8004A20C
movie_after equ 0x80058558
strip_back  equ 0x8002FAF0
.org 0x8002FAE8                 ; the player's callback for a decoded strip, before it starts on the next one
    j     movie_strip
    nop
.org 0x8002FFD0                 ; the player's loop: a frame's decoding starts
    jal   movie_frame
.org 0x800305E0                 ; sprintf(name, "ZMOV\MOV%3.3d.STR", number)
    jal   movie_begin
.org 0x80030660
    jal   movie_end

; ---- window presets (80065EDC, 12 bytes each: x, y, w, h, 1, 1)
.org 0x80065EFA                 ; 2, which nothing uses: h (48). Like 6, place and time, but 288 wide instead of 192. The maps
    .halfword 12                ; use it (insert.wider): there a building and a room share the line

; ---- numbers that scripts print (op 34), "[%%%dd]" in the original: in the proportional font, like the words around them
.org 0x8006A254
    .byte 1
    .ascii "%%%dd"
    .byte 0

.org CODE
; ---- print(window, string)
print_entry:                    ; also print for an inserted string: the string decides about the font
    b     scan
    move  t0, a1
print_scanned:                 ; t1 = FLAG_VWF or 0
    lhu   v0, 0x1C(a0)
    nop
    andi  v0, v0, 0xFFFF ^ FLAG_VWF
    or    v0, v0, t1
    sh    v0, 0x1C(a0)
print_raw:                      ; keeps the font that is on
    addiu sp, sp, -0x30
    sw    s2, 0x20(sp)
    j     0x80025E8C
    nop

; t0 = string -> t1 = FLAG_VWF if it has a lowercase letter; goes on at print_scanned (t4 = 0) or message_scanned
scan:
    li    t4, 0
scan_loop:
    lbu   t2, 0(t0)
    addiu t0, t0, 1
    beqz  t2, scan_no
    addiu t3, t2, -3
    sltiu t3, t3, 2
    bnez  t3, scan_code         ; 03, 04: two argument bytes
    addiu t3, t2, -0x81
    sltiu t3, t3, 0x1F
    bnez  t3, scan_pair
    addiu t3, t2, -0xE0
    sltiu t3, t3, 0x1D
    bnez  t3, scan_pair
    addiu t3, t2, -0x61
    sltiu t3, t3, 26
    beqz  t3, scan_loop
    nop
    b     scan_end
    li    t1, FLAG_VWF
scan_code:
    addiu t0, t0, 1
scan_pair:
    b     scan_loop
    addiu t0, t0, 1
scan_no:
    li    t1, 0
scan_end:
    beqz  t4, print_scanned
    nop
    b     message_scanned
    nop

; Head of print's loop: s1 = window, s2 = string. Must leave s0 = byte for the game's code.
print_token:
    lbu   s0, 0(s2)
    lhu   t0, 0x1C(s1)
    addiu v0, s0, -1
    sltiu v0, v0, 4
    bnez  v0, token_code
    andi  t0, t0, FLAG_VWF
    beqz  t0, token_native
    addiu v0, s0, -0x20
    sltiu v1, v0, 0x5F
    beqz  v1, token_native
    li    v1, 0x26              ; "&": the next character as it is
    beq   s0, v1, token_literal
    sll   a0, v0, 4             ; v0 * 26 (record size)
    sll   v1, v0, 3
    addu  a0, a0, v1
    sll   v1, v0, 1
    addu  a0, a0, v1
    lui   v1, hi(FONT + 1)
    addu  v1, v1, a0
    lbu   v0, lo(FONT + 1)(v1)
    nop
    bnez  v0, token_native      ; a control character
    nop
    move  a1, s0
token_draw:
    jal   vputc
    move  a0, s1
    j     0x8002632C            ; tail of the loop
    addiu s2, s2, 1
token_literal:
    addiu s2, s2, 1
    lbu   a1, 0(s2)
    b     token_draw
    nop
token_native:
    addiu v0, s0, -0x81
    j     0x80025EBC
    nop
token_code:
    sltiu v0, s0, 3
    beqz  v0, token_arg
    lhu   v1, 0x1C(s1)
    li    v0, 1
    beq   s0, v0, token_flag
    ori   v1, v1, FLAG_VWF
    andi  v1, v1, 0xFFFF ^ FLAG_VWF
    lhu   v0, 0x0C(s1)          ; the game draws at even x only
    nop
    addiu v0, v0, 1
    andi  v0, v0, 0xFFFE
    sh    v0, 0x0C(s1)
token_flag:
    sh    v1, 0x1C(s1)
    j     0x8002632C
    addiu s2, s2, 1
token_arg:
    lbu   v0, 1(s2)
    lbu   v1, 2(s2)
    addiu s2, s2, 3
    andi  v0, v0, 0x1F
    sll   v0, v0, 5
    andi  v1, v1, 0x1F
    or    v0, v0, v1
    li    v1, 3
    bne   s0, v1, token_insert
    nop
    j     0x8002632C
    sh    v0, 0x0C(s1)
token_insert:
    sll   v0, v0, 2
    lui   v1, hi(PTRS)
    addu  v1, v1, v0
    lw    a1, lo(PTRS)(v1)
    lhu   s0, 0x1C(s1)          ; the game reloads s0 at the head of its loop
    move  a0, s1
    andi  v0, s0, FLAG_VWF
    beqz  v0, @@scan
    nop
    jal   print_raw
    nop
    b     @@restore
    nop
@@scan:
    jal   print_entry
    nop
@@restore:                      ; the font that was on before; colours and the like stay as the string left them
    lhu   v1, 0x1C(s1)
    andi  v0, s0, FLAG_VWF
    andi  v1, v1, 0xFFFF ^ FLAG_VWF
    or    v1, v1, v0
    j     0x8002632C
    sh    v1, 0x1C(s1)

; ---- putchar for the game's own cells after proportional text: the game can draw at even x only
putchar_even:
    lhu   v0, 0x0C(a0)
    nop
    addiu v0, v0, 1
    andi  v0, v0, 0xFFFE
    j     putchar
    sh    v0, 0x0C(a0)

; ---- erases what a wider name plate left on the window layer, right of the original's (its frame ends at x 216, the widest
; at 236) and above the message window, which is drawn anew
plate_clear:
    addiu sp, sp, -0x20
    sw    ra, 0x18(sp)
    jal   0x80025750            ; the call that stood here: clears the layer the first time
    nop
    lui   a0, 0x8008
    addiu a0, a0, -0x27A0       ; the layer
    li    a1, 216
    li    a2, 144
    li    a3, 20
    li    v0, 16
    sw    v0, 0x10(sp)
    jal   0x800248B4            ; fill(layer, x, y, w, h, colour 0)
    sw    zero, 0x14(sp)
    lw    ra, 0x18(sp)
    nop
    jr    ra
    addiu sp, sp, 0x20

; ---- v0 = width of a speaker's name plate: that of the original or, if it is wider, of the name. Keeps a0-a3
plate_width:
    lui   t0, 0x8008
    lw    t0, -0x4C30(t0)       ; the name
    li    v0, 0
@@loop:
    lbu   t1, 0(t0)
    addiu t0, t0, 1
    beqz  t1, @@end
    addiu t2, t1, -0x20
    sltiu t3, t2, 0x5F
    beqz  t3, @@loop            ; a font code, or Japanese (which fits the original's plate)
    li    t3, 0x26              ; "&": the next character as it is
    bne   t1, t3, @@add
    nop
    lbu   t1, 0(t0)
    addiu t0, t0, 1
    addiu t2, t1, -0x20
@@add:
    sll   t3, t2, 4             ; t2 * 26 (record size)
    sll   t4, t2, 3
    addu  t3, t3, t4
    sll   t4, t2, 1
    addu  t3, t3, t4
    lui   t4, hi(FONT)
    addu  t4, t4, t3
    lbu   t3, lo(FONT)(t4)
    b     @@loop
    addu  v0, v0, t3
@@end:
    addiu v0, v0, 3
    andi  v0, v0, 0xFFFC
    sltiu t1, v0, 96
    beqz  t1, @@done
    nop
    li    v0, 96
@@done:
    jr    ra
    nop

; ---- printf(format, ...) into the current window: the game's, with 0x400 bytes for the result instead of 0x100
printf_entry:
    sw    a0, 0(sp)
    sw    a1, 4(sp)
    sw    a2, 8(sp)
    sw    a3, 0xC(sp)
    addiu sp, sp, -0x420
    sw    ra, 0x418(sp)
    addiu v0, sp, 0x424
    sw    v0, 0x410(sp)
    move  a1, a0
    addiu a0, sp, 0x10
    jal   vsprintf
    addiu a2, sp, 0x410
    lui   a0, hi(WINDOW)
    lw    a0, lo(WINDOW)(a0)
    jal   print
    addiu a1, sp, 0x10
    lw    ra, 0x418(sp)
    addiu sp, sp, 0x420
    jr    ra
    nop

; ---- vsprintf: a format that is an inserted string is looked up first, so its %d and %s work
vsprintf_entry:
    lbu   v0, 0(a1)
    li    v1, 4
    bne   v0, v1, @@go
    nop
    lbu   v0, 1(a1)
    lbu   v1, 2(a1)
    andi  v0, v0, 0x1F
    sll   v0, v0, 5
    andi  v1, v1, 0x1F
    or    v0, v0, v1
    sll   v0, v0, 2
    lui   v1, hi(PTRS)
    addu  v1, v1, v0
    lw    a1, lo(PTRS)(v1)
    nop
@@go:
    addiu sp, sp, -0x98
    sw    s1, 0x84(sp)
    j     0x800206F4
    nop

; ---- strcpy(out, string) for menu(), with inserted strings copied in (one level: engine.py nests none)
expand_copy:
    li    t2, 0                 ; return point inside the outer string
@@loop:
    lbu   v0, 0(a1)
    addiu a1, a1, 1
    li    v1, 4
    beq   v0, v1, @@insert
    nop
    beqz  v0, @@end
    li    v1, 3
    sb    v0, 0(a0)
    bne   v0, v1, @@loop
    addiu a0, a0, 1
    lbu   v0, 0(a1)
    lbu   v1, 1(a1)
    addiu a1, a1, 2
    sb    v0, 0(a0)
    sb    v1, 1(a0)
    b     @@loop
    addiu a0, a0, 2
@@insert:
    lbu   v0, 0(a1)
    lbu   v1, 1(a1)
    addiu t2, a1, 2
    andi  v0, v0, 0x1F
    sll   v0, v0, 5
    andi  v1, v1, 0x1F
    or    v0, v0, v1
    sll   v0, v0, 2
    lui   v1, hi(PTRS)
    addu  v1, v1, v0
    lw    a1, lo(PTRS)(v1)
    b     @@loop
    nop
@@end:
    beqz  t2, @@done
    nop
    move  a1, t2
    b     @@loop
    li    t2, 0
@@done:
    jr    ra
    sb    zero, 0(a0)

; ---- message(delay, string): types proportional letters one by one, as the game does its 2-byte characters
message_entry:
    lui   v0, hi(WINDOW)
    lw    v0, lo(WINDOW)(v0)
    move  t0, a1
    b     scan_loop
    li    t4, 1
message_scanned:
    lhu   v1, 0x1C(v0)
    nop
    andi  v1, v1, 0xFFFF ^ FLAG_VWF
    or    v1, v1, t1
    j     0x800267D8            ; v0 = window, as the two replaced instructions leave it
    sh    v1, 0x1C(v0)

; v1 = byte, s1 = string after it, s0 = "skip" flag, s2 = sp + 10 = buffer
message_ascii:
    lui   a0, hi(WINDOW)
    lw    a0, lo(WINDOW)(a0)
    nop
    lhu   v0, 0x1C(a0)
    nop
    andi  v0, v0, FLAG_VWF
    bnez  v0, @@vwf
    addiu t0, v1, -0x20
    sb    v1, 0x10(sp)
    lbu   v1, 0(s1)
    j     0x80026990
    nop
@@vwf:
    li    v0, 0x26
    beq   v1, v0, @@literal
    sltiu v0, t0, 0x5F
    beqz  v0, @@token
    sll   t1, t0, 4
    sll   t2, t0, 3
    addu  t1, t1, t2
    sll   t2, t0, 1
    addu  t1, t1, t2
    lui   t2, hi(FONT + 1)
    addu  t2, t2, t1
    lbu   v0, lo(FONT + 1)(t2)
    nop
    bnez  v0, @@token
    nop
    b     @@draw
    move  a1, v1
@@literal:
    lbu   a1, 0(s1)
    addiu s1, s1, 1
@@draw:
    jal   vputc
    nop
    andi  v0, s0, 0xFF
    bnez  v0, @@next
    sll   a1, s3, 16            ; s3 = frames for a Japanese character. A letter gets 3/8 of that:
    sra   a1, a1, 16            ; the same sentence has about 2.5 times as many of them in English
    sll   v0, a1, 1
    addu  a1, a1, v0
    addiu a1, a1, 4
    sra   a1, a1, 3
    j     0x80026940            ; the game's wait after a 2-byte character
    li    a0, 0x60
@@next:
    j     0x800269F8
    nop
@@token:                        ; a control code with its arguments, through print
    sb    v1, 0x10(sp)
    addiu t0, sp, 0x11
    li    v0, 0x23              ; #x
    beq   v1, v0, @@one
    li    v0, 0x24              ; $x, $Bx, $Sx, $Tx
    beq   v1, v0, @@dollar
    addiu v0, v1, -3            ; 03, 04
    sltiu v0, v0, 2
    beqz  v0, @@print
    nop
    b     @@two
    nop
@@dollar:
    lbu   v1, 0(s1)
    li    v0, 0x42
    beq   v1, v0, @@two
    li    v0, 0x53
    beq   v1, v0, @@two
    li    v0, 0x54
    bne   v1, v0, @@one
    nop
@@two:
    lbu   v1, 0(s1)
    addiu s1, s1, 1
    sb    v1, 0(t0)
    addiu t0, t0, 1
@@one:
    lbu   v1, 0(s1)
    addiu s1, s1, 1
    sb    v1, 0(t0)
    addiu t0, t0, 1
@@print:
    sb    zero, 0(t0)
    jal   print_raw
    move  a1, s2
    j     0x800269F8
    nop

; ---- vputc(window, character 20-7E): draws one proportional letter at the pen, any x, and moves the pen
vputc:
    addiu sp, sp, -0x48
    sw    ra, 0x40(sp)
    sw    s0, 0x28(sp)
    sw    s1, 0x2C(sp)
    sw    s2, 0x30(sp)
    sw    s3, 0x34(sp)
    sw    s4, 0x38(sp)
    sw    s5, 0x3C(sp)
    move  s0, a0
    addiu v0, a1, -0x20
    sltiu v1, v0, 0x5F
    beqz  v1, @@end
    sll   v1, v0, 4
    sll   a0, v0, 3
    addu  v1, v1, a0
    sll   a0, v0, 1
    addu  v1, v1, a0
    lui   s1, hi(FONT)
    addiu s1, s1, lo(FONT)
    addu  s1, s1, v1            ; s1 = glyph
    lbu   s2, 0(s1)             ; s2 = advance
    lhu   s4, 0x1C(s0)
    nop
    andi  s4, s4, FLAG_BOLD     ; s4 = bold
    beqz  s4, @@wrap
    nop
    addiu s2, s2, 1
@@wrap:
    lh    v0, 0x0C(s0)
    lh    v1, 8(s0)
    addu  v0, v0, s2
    slt   v1, v1, v0
    beqz  v1, @@fits
    li    v0, 0x20
    beq   a1, v0, @@end         ; a space at the end of a full line: nothing
    lbu   v1, 0x17(s0)
    lhu   v0, 0x0E(s0)
    sh    zero, 0x0C(s0)
    addu  v0, v0, v1
    sh    v0, 0x0E(s0)
@@fits:
    lh    v0, 0x0E(s0)
    lh    v1, 0x0A(s0)
    nop
    slt   v0, v0, v1
    bnez  v0, @@place
    nop
    lw    a0, 0(s0)             ; below the last line: clear the window, as the game does
    lh    a1, 4(s0)
    lh    a2, 6(s0)
    lh    a3, 8(s0)
    sw    v1, 0x10(sp)
    lh    v0, 0x14(s0)
    jal   fill
    sw    v0, 0x14(sp)
    sh    zero, 0x0C(s0)
    sh    zero, 0x0E(s0)
@@place:
    lh    s3, 4(s0)
    lh    v0, 0x0C(s0)
    lh    s5, 6(s0)
    addu  s3, s3, v0            ; s3 = x on the surface
    lh    v0, 0x0E(s0)
    lbu   v1, 0x18(s0)
    addu  s5, s5, v0
    addu  s5, s5, v1
    lbu   v0, 0x16(s0)
    addiu s5, s5, -12           ; s5 = y of the glyph's top row
    addiu v0, v0, -12
    blez  v0, @@draw            ; a taller cell: clear what is left above the glyph
    subu  a2, s5, v0
    sw    v0, 0x10(sp)
    lw    a0, 0(s0)
    lh    v0, 0x14(s0)
    move  a1, s3
    move  a3, s2
    jal   fill
    sw    v0, 0x14(sp)
@@draw:
    lw    a3, 0(s0)
    bltz  s3, @@advance         ; off the surface: only the pen moves
    nop
    bltz  s5, @@advance
    lh    v0, 8(a3)
    addu  v1, s3, s2
    slt   v0, v0, v1
    bnez  v0, @@advance
    lh    v0, 0x0A(a3)
    addiu v1, s5, 12
    slt   v0, v0, v1
    bnez  v0, @@advance
    lhu   v0, 4(a3)             ; rectangle in VRAM: 4 pixels a halfword
    sra   v1, s3, 2
    addu  v0, v0, v1
    sh    v0, 0x18(sp)
    lhu   v0, 6(a3)
    andi  v1, s3, 3
    addu  v0, v0, s5
    sh    v0, 0x1A(sp)
    addu  v1, v1, s2
    addiu v1, v1, 3
    sra   v1, v1, 2
    sh    v1, 0x1C(sp)
    li    v0, 12
    sh    v0, 0x1E(sp)
    addiu a0, sp, 0x18
    lui   a1, hi(pixels)
    jal   store_image
    addiu a1, a1, lo(pixels)
    jal   draw_sync
    move  a0, zero

    lw    a3, 0(s0)
    lh    t7, 0x14(s0)          ; t7 = paper
    li    v0, -1
    bne   t7, v0, @@paper
    nop
    lh    t7, 0x0C(a3)
@@paper:
    lhu   t8, 0x10(s0)          ; t8 = ink
    lh    t9, 0x12(s0)          ; t9 = shadow
    andi  t7, t7, 15
    andi  t8, t8, 15
    addiu t0, s1, 2             ; t0 = row of the glyph
    lui   t1, hi(pixels)
    addiu t1, t1, lo(pixels)    ; t1 = row of pixels
    li    t2, 12
    li    t3, 0                 ; t3 = the row above: its pixels cast the shadow
    lhu   t6, 0x1C(sp)
    nop
    sll   t6, t6, 1             ; t6 = bytes a row
@@row:
    lhu   t4, 0(t0)
    addiu t0, t0, 2
    beqz  s4, @@thin
    srl   t5, t3, 1
    srl   v0, t4, 1
    or    t4, t4, v0
@@thin:
    move  t3, t4
    andi  a0, s3, 3             ; a0 = pixel in the row
    move  a1, s2
@@pixel:
    andi  v0, t4, 0x8000
    bnez  v0, @@set
    move  v1, t8
    andi  v0, t5, 0x8000
    beqz  v0, @@set
    move  v1, t7
    bltz  t9, @@set
    nop
    andi  v1, t9, 15
@@set:
    srl   a2, a0, 1
    addu  a2, a2, t1
    lbu   a3, 0(a2)
    andi  v0, a0, 1
    bnez  v0, @@high
    nop
    andi  a3, a3, 0xF0
    b     @@store
    or    a3, a3, v1
@@high:
    andi  a3, a3, 0x0F
    sll   v1, v1, 4
    or    a3, a3, v1
@@store:
    sb    a3, 0(a2)
    sll   t4, t4, 1
    sll   t5, t5, 1
    addiu a1, a1, -1
    bgtz  a1, @@pixel
    addiu a0, a0, 1
    addiu t2, t2, -1
    bgtz  t2, @@row
    addu  t1, t1, t6

    addiu a0, sp, 0x18
    lui   a1, hi(pixels)
    jal   load_image
    addiu a1, a1, lo(pixels)
@@advance:
    lhu   v0, 0x0C(s0)
    lbu   a1, 0x1A(s0)          ; $T: print types too, as in putchar
    addu  v0, v0, s2
    beqz  a1, @@end
    sh    v0, 0x0C(s0)
    lhu   v0, 0x1C(s0)
    nop
    andi  v0, v0, FLAG_SKIP
    bnez  v0, @@end
    nop
    jal   wait_key
    li    a0, 0x60
    beqz  v0, @@end
    lhu   v1, 0x1C(s0)
    andi  v0, v0, 0x40
    ori   v1, v1, FLAG_SKIP
    beqz  v0, @@end
    sh    v1, 0x1C(s0)
    li    v0, 1
    lui   v1, hi(CONFIRM)
    sb    v0, lo(CONFIRM)(v1)
@@end:
    lw    ra, 0x40(sp)
    lw    s5, 0x3C(sp)
    lw    s4, 0x38(sp)
    lw    s3, 0x34(sp)
    lw    s2, 0x30(sp)
    lw    s1, 0x2C(sp)
    lw    s0, 0x28(sp)
    addiu sp, sp, 0x48
    jr    ra
    nop

.align 4
pixels:                         ; one letter: up to 4 halfwords by 12 rows
    .fill 4 * 2 * 12, 0

.include MOVIES_ASM
code_end:
.if code_end > FONT
    .error "the code runs into the font"
.endif
.close
