; Subtitles, cards and credits drawn into the decoded picture of a movie, before it goes to the screen (docs/re/engine.md).
; Included by engine.asm. Symbols from engine.py: MOVIES (data of tools/moviedata.py, whose docstring has the layout),
; MOVBUF (RAM after the file: not zero at the start), MOVIE_COUNT.
; The player decodes a frame as 20 strips, 16 px wide and 240 high, 3 bytes a pixel (r, g, b), 48 bytes a row.

DEC         equ 0x8006CDA0      ; the player's state: +C two strip buffers, +14 the one just decoded, +18 two screen
                                ; rectangles, +28 the one in use, +2C rectangle of the strip (x in halfwords: 24 a strip)
MOV_FRAME   equ 0x8006A4A4      ; number of the frame, from 1
STRIP       equ 48
SUB_ROW     equ 196             ; screen row of the subtitle bitmaps
SUB_ROWS    equ 28              ; two lines of 12, 14 apart, and a row above and below for the outline
CREDIT_ROW  equ 124             ; the credits scroll in the rows from here to 239
BITS        equ 40              ; bytes a row of a bitmap, 1 bit a pixel, halfwords with the left pixel on top
SLOTS       equ 16              ; credit lines drawn ahead; at most 11 are on screen
SLOT_SIZE   equ BITS * 12

INK_BITS    equ MOVBUF
EDGE_BITS   equ INK_BITS + BITS * SUB_ROWS
SLOT_BITS   equ EDGE_BITS + BITS * SUB_ROWS
STATE       equ SLOT_BITS + SLOT_SIZE * SLOTS
S_TAGS      equ 0x00            ; the credit line in each slot, -1 none
S_SUB       equ 0x40            ; the text in INK_BITS, -1 none
S_SUB_ON    equ 0x44
S_CARDS     equ 0x48            ; number of cards in this frame, then record, x, strength of each
S_CARD0     equ 0x4C
S_CREDITS   equ 0x7C            ; the credits' record, 0 = not in this frame
S_SCROLL    equ 0x80
S_FIRST     equ 0x84            ; lines on screen: first, one after the last
S_LAST      equ 0x88
S_COLOURS   equ 0x8C            ; 8 colours, faded
MOVBUF_END  equ STATE + 0xAC

.if MOVBUF_END > MOVBUF + MOVBUF_SIZE
    .error "MOVBUF_SIZE in engine.py is too small"
.endif

movie_now:                      ; the running movie's record, 0 = none or nothing to draw
    .word 0

; ---- instead of the player's sprintf(name, format, number of the movie)
movie_begin:
    sltiu v0, a2, MOVIE_COUNT
    beqz  v0, @@set
    li    v1, 0
    sll   v0, a2, 2
    lui   v1, hi(MOVIES)
    addu  v1, v1, v0
    lw    v1, lo(MOVIES)(v1)
@@set:
    lui   v0, hi(movie_now)
    sw    v1, lo(movie_now)(v0)
    lui   v0, hi(STATE)
    addiu v0, v0, lo(STATE)
    li    v1, -1
    sw    v1, S_SUB(v0)
    sw    zero, S_SUB_ON(v0)
    sw    zero, S_CARDS(v0)
    sw    zero, S_CREDITS(v0)
    li    a3, SLOTS
@@tag:
    sw    v1, S_TAGS(v0)
    addiu a3, a3, -1
    bnez  a3, @@tag
    addiu v0, v0, 4
    j     sprintf
    nop

; ---- instead of the call after the movie
movie_end:
    lui   v0, hi(movie_now)
    j     movie_after
    sw    zero, lo(movie_now)(v0)

; ---- instead of DecDCTin(a0, a1), as a frame's decoding starts: finds what this frame shows and draws its bitmaps
movie_frame:
    lui   v0, hi(movie_now)
    lw    v0, lo(movie_now)(v0)
    nop
    bnez  v0, @@go
    nop
    j     dec_dct_in
    nop
@@go:
    addiu sp, sp, -0x38
    sw    ra, 0x34(sp)
    sw    a0, 0x30(sp)
    sw    a1, 0x2C(sp)
    sw    s0, 0x10(sp)
    sw    s1, 0x14(sp)
    sw    s2, 0x18(sp)
    sw    s3, 0x1C(sp)
    sw    s4, 0x20(sp)
    sw    s5, 0x24(sp)
    sw    s6, 0x28(sp)
    move  s0, v0                ; s0 = movie
    lui   s1, hi(STATE)
    addiu s1, s1, lo(STATE)     ; s1 = state
    lui   s2, hi(MOV_FRAME)
    lw    s2, lo(MOV_FRAME)(s2)
    sw    zero, S_SUB_ON(s1)
    addiu s2, s2, -1            ; s2 = frame, from 0 as in the tables

    lw    t0, 0(s0)             ; subtitles, in order
    nop
    beqz  t0, @@cards
    nop
@@sub:
    lh    v0, 0(t0)
    lh    v1, 2(t0)
    slt   v0, s2, v0
    bnez  v0, @@cards
    slt   v1, v1, s2
    bnez  v1, @@sub
    addiu t0, t0, 8
    lw    s3, -4(t0)
    li    v0, 1
    lw    v1, S_SUB(s1)
    sw    v0, S_SUB_ON(s1)
    beq   v1, s3, @@cards
    lui   a0, hi(INK_BITS)
    sw    s3, S_SUB(s1)
    addiu a0, a0, lo(INK_BITS)
    jal   clear                 ; both bitmaps
    li    a1, BITS * SUB_ROWS * 2 / 16
    lui   a0, hi(INK_BITS)
    addiu a0, a0, lo(INK_BITS)
    move  a1, s3
    jal   render
    li    a2, 1
    jal   outline
    nop

@@cards:
    lw    t0, 4(s0)
    sw    zero, S_CARDS(s1)
    beqz  t0, @@credits
    addiu t4, s1, S_CARD0
@@card:
    lh    v0, 0(t0)
    lh    v1, 2(t0)
    slt   t1, s2, v0
    bnez  t1, @@credits
    slt   t1, v1, s2
    bnez  t1, @@next_card
    subu  t2, s2, v0            ; frames since its first
    lw    t3, 0x14(t0)
    lh    v1, 0x0A(t0)
    addu  t3, t3, t2
    lbu   t3, 0(t3)
    mult  t2, v1
    lh    v0, 8(t0)
    sw    t0, 0(t4)
    sw    t3, 8(t4)
    mflo  t5
    subu  v0, v0, t5
    sw    v0, 4(t4)
    lw    v1, S_CARDS(s1)
    addiu t4, t4, 12
    addiu v1, v1, 1
    sw    v1, S_CARDS(s1)
@@next_card:
    b     @@card
    addiu t0, t0, 32

@@credits:
    lw    s3, 8(s0)
    sw    zero, S_CREDITS(s1)
    beqz  s3, @@done
    nop
    lw    t0, 8(s3)
    nop
    lh    v0, 0(t0)             ; the first point is the first frame
    nop
    slt   v0, s2, v0
    bnez  v0, @@done
    nop
    sw    s3, S_CREDITS(s1)
@@point:
    lh    v0, 8(t0)
    nop
    slt   v0, s2, v0
    beqz  v0, @@point
    addiu t0, t0, 8
    lh    v0, -8(t0)
    lhu   v1, -4(t0)            ; rows a frame, 8.8
    subu  v0, s2, v0
    mult  v0, v1
    lhu   s5, -6(t0)
    lhu   t2, -2(t0)            ; strength, 0 to 256
    mflo  v0
    srl   v0, v0, 8
    addu  s5, s5, v0            ; s5 = row of the strip at CREDIT_ROW
    sw    s5, S_SCROLL(s1)
    lw    t0, 0x0C(s3)          ; the colours
    li    t1, 32
    addiu t3, s1, S_COLOURS
@@colour:
    lbu   v0, 0(t0)
    addiu t0, t0, 1
    mult  v0, t2
    addiu t1, t1, -1
    addiu t3, t3, 1
    mflo  v0
    srl   v0, v0, 8
    bnez  t1, @@colour
    sb    v0, -1(t3)
    lw    s3, 0(s3)             ; s3 = line, s4 = its number. The last one is far below everything
    li    s4, 0
@@above:
    lh    v0, 0(s3)
    addiu s3, s3, 8
    addiu v0, v0, 6
    slt   v0, s5, v0
    beqz  v0, @@above
    addiu s4, s4, 1
    addiu s3, s3, -8
    addiu s4, s4, -1
    sw    s4, S_FIRST(s1)
@@line:
    lh    v0, 0(s3)
    addiu v1, s5, 240 - CREDIT_ROW + 6
    slt   v0, v0, v1
    beqz  v0, @@lines_done
    andi  v0, s4, SLOTS - 1
    sll   v1, v0, 2
    addu  v1, v1, s1
    lw    t0, S_TAGS(v1)
    sll   s6, v0, 9             ; slot * 480
    beq   t0, s4, @@next_line
    sll   v0, v0, 5
    subu  s6, s6, v0
    sw    s4, S_TAGS(v1)
    lui   v0, hi(SLOT_BITS)
    addiu v0, v0, lo(SLOT_BITS)
    addu  s6, s6, v0
    move  a0, s6
    jal   clear
    li    a1, SLOT_SIZE / 16
    lw    a1, 4(s3)
    move  a0, s6
    jal   render
    li    a2, 0
@@next_line:
    addiu s3, s3, 8
    b     @@line
    addiu s4, s4, 1
@@lines_done:
    sw    s4, S_LAST(s1)

@@done:
    lw    ra, 0x34(sp)
    lw    a0, 0x30(sp)
    lw    a1, 0x2C(sp)
    lw    s0, 0x10(sp)
    lw    s1, 0x14(sp)
    lw    s2, 0x18(sp)
    lw    s3, 0x1C(sp)
    lw    s4, 0x20(sp)
    lw    s5, 0x24(sp)
    lw    s6, 0x28(sp)
    j     dec_dct_in
    addiu sp, sp, 0x38

; ---- clear(a0 = address, a1 = number of 16-byte blocks)
clear:
    addiu a1, a1, -1
    sw    zero, 0(a0)
    sw    zero, 4(a0)
    sw    zero, 8(a0)
    sw    zero, 12(a0)
    bnez  a1, clear
    addiu a0, a0, 16
    jr    ra
    nop

; ---- render(a0 = bitmap, a1 = text, a2 = 1 bold, 0 not): proportional letters. In the text, 1 y x moves the pen
render:
    move  t8, a0                ; t8 = row of the bitmap, t9 = x
    li    t9, 0
@@next:
    lbu   v0, 0(a1)
    addiu a1, a1, 1
    beqz  v0, @@end
    li    v1, 1
    beq   v0, v1, @@move
    addiu v0, v0, -0x20
    sll   t0, v0, 4             ; * 26 (record size)
    sll   t1, v0, 3
    addu  t0, t0, t1
    sll   t1, v0, 1
    addu  t0, t0, t1
    lui   t1, hi(FONT)
    addiu t1, t1, lo(FONT)
    addu  t0, t0, t1            ; t0 = glyph
    lbu   t1, 0(t0)             ; t1 = advance
    srl   t2, t9, 4
    sll   t2, t2, 1
    addu  t2, t2, t8            ; t2 = halfword
    andi  t3, t9, 15
    li    t4, 16
    subu  t4, t4, t3
    li    t5, 12
@@row:
    lhu   t6, 2(t0)
    lhu   t7, 0(t2)
    srlv  v0, t6, a2            ; bold: each pixel once more on its right
    or    t6, t6, v0
    srlv  v0, t6, t3
    or    v0, v0, t7
    sh    v0, 0(t2)
    lhu   t7, 2(t2)
    sllv  v0, t6, t4
    or    v0, v0, t7
    sh    v0, 2(t2)
    addiu t0, t0, 2
    addiu t5, t5, -1
    bnez  t5, @@row
    addiu t2, t2, BITS
    addu  t9, t9, a2
    b     @@next
    addu  t9, t9, t1
@@move:
    lbu   v0, 0(a1)
    lbu   t9, 1(a1)
    addiu a1, a1, 2
    sll   t8, v0, 5
    sll   v0, v0, 3
    addu  t8, t8, v0
    b     @@next
    addu  t8, t8, a0
@@end:
    jr    ra
    nop

; ---- outline(): EDGE_BITS = INK_BITS grown by a pixel on all sides (its first and last row are empty)
outline:
    lui   t0, hi(INK_BITS + BITS)
    addiu t0, t0, lo(INK_BITS + BITS)
    lui   t1, hi(EDGE_BITS)
    addiu t1, t1, lo(EDGE_BITS)
    li    t2, BITS * (SUB_ROWS - 2) / 2
@@word:
    lhu   v0, 0(t0)
    lhu   t3, -2(t0)
    lhu   t4, 2(t0)
    sll   v1, v0, 1
    or    v1, v1, v0
    srl   v0, v0, 1
    or    v1, v1, v0
    sll   t3, t3, 15
    or    v1, v1, t3
    srl   t4, t4, 15
    or    v1, v1, t4
    lhu   t3, 0(t1)
    lhu   t4, BITS(t1)
    or    t3, t3, v1
    sh    t3, 0(t1)
    or    t4, t4, v1
    sh    t4, BITS(t1)
    lhu   t3, BITS * 2(t1)
    addiu t2, t2, -1
    or    t3, t3, v1
    sh    t3, BITS * 2(t1)
    addiu t0, t0, 2
    bnez  t2, @@word
    addiu t1, t1, 2
    jr    ra
    nop

; ---- a strip has been decoded; the player is about to have the next one decoded and to send this one to the screen
movie_strip:
    lui   v0, hi(movie_now)
    lw    v0, lo(movie_now)(v0)
    lui   a2, hi(DEC)
    beqz  v0, @@out
    addiu a2, a2, lo(DEC)
    addiu sp, sp, -0x38
    sw    ra, 0x34(sp)
    sw    s0, 0x10(sp)
    sw    s1, 0x14(sp)
    sw    s2, 0x18(sp)
    sw    s3, 0x1C(sp)
    sw    s4, 0x20(sp)
    sw    s5, 0x24(sp)
    sw    s6, 0x28(sp)
    sw    s7, 0x2C(sp)
    lw    v0, 0x28(a2)
    lh    v1, 0x2C(a2)
    sll   v0, v0, 3
    addu  v0, v0, a2
    lh    v0, 0x18(v0)
    li    t0, 0xAAB
    subu  v0, v1, v0
    mult  v0, t0
    lw    v1, 0x14(a2)
    lui   s2, hi(STATE)
    addiu s2, s2, lo(STATE)     ; s2 = state
    mflo  s0
    srl   s0, s0, 16            ; s0 = strip, 0 to 19 (/ 24)
    sll   v1, v1, 2
    addu  v1, v1, a2
    lw    s1, 0x0C(v1)          ; s1 = pixels
    lw    s3, S_CARDS(s2)
    addiu s4, s2, S_CARD0
@@card:
    beqz  s3, @@cards_done
    nop
    lw    a0, 0(s4)
    lw    a1, 4(s4)
    lw    a2, 8(s4)
    jal   draw_card
    addiu s4, s4, 12
    b     @@card
    addiu s3, s3, -1
@@cards_done:
    lw    v0, S_CREDITS(s2)
    nop
    beqz  v0, @@credits_done
    nop
    jal   draw_credits
    nop
@@credits_done:
    lw    v0, S_SUB_ON(s2)
    nop
    beqz  v0, @@sub_done
    sll   s3, s0, 1
    lui   a0, hi(EDGE_BITS)
    addiu a0, a0, lo(EDGE_BITS)
    addu  a0, a0, s3
    addiu a1, s1, SUB_ROW * STRIP
    li    a2, SUB_ROWS
    jal   draw_bits
    li    a3, 0
    lui   a0, hi(INK_BITS)
    addiu a0, a0, lo(INK_BITS)
    addu  a0, a0, s3
    addiu a1, s1, SUB_ROW * STRIP
    li    a2, SUB_ROWS
    lui   a3, 0xF0
    jal   draw_bits
    ori   a3, a3, 0xF0F0
@@sub_done:
    lw    ra, 0x34(sp)
    lw    s0, 0x10(sp)
    lw    s1, 0x14(sp)
    lw    s2, 0x18(sp)
    lw    s3, 0x1C(sp)
    lw    s4, 0x20(sp)
    lw    s5, 0x24(sp)
    lw    s6, 0x28(sp)
    lw    s7, 0x2C(sp)
    addiu sp, sp, 0x38
    lui   a2, hi(DEC)
    addiu a2, a2, lo(DEC)
@@out:
    j     strip_back
    lwl   v0, 0x2F(a2)          ; the second replaced instruction

; ---- draw_bits(a0 = bitmap, a1 = pixels, a2 = rows, a3 = colour 0xBBGGRR): the set pixels of 16 columns
draw_bits:
    srl   t0, a3, 8
    srl   t1, a3, 16
@@row:
    lhu   v0, 0(a0)
    addiu a0, a0, BITS
    beqz  v0, @@skip
    move  v1, a1
    sll   v0, v0, 16
@@pixel:
    bgez  v0, @@clear
    sll   v0, v0, 1
    sb    a3, 0(v1)
    sb    t0, 1(v1)
    sb    t1, 2(v1)
@@clear:
    bnez  v0, @@pixel
    addiu v1, v1, 3
@@skip:
    addiu a2, a2, -1
    bnez  a2, @@row
    addiu a1, a1, STRIP
    jr    ra
    nop

; ---- draw_credits(): s0 = strip, s1 = pixels, s2 = state
draw_credits:
    addiu sp, sp, -0x20
    sw    ra, 0x1C(sp)
    addiu a0, s1, CREDIT_ROW * STRIP
    jal   clear
    li    a1, (240 - CREDIT_ROW) * STRIP / 16
    lw    s3, S_FIRST(s2)       ; s3 = number of the line, s4 = the line
    lw    s4, S_CREDITS(s2)
    sll   v0, s3, 3
    lw    s4, 0(s4)
    nop
    addu  s4, s4, v0
@@line:
    lw    v0, S_LAST(s2)
    lh    v1, 0(s4)
    beq   v0, s3, @@end
    lw    t0, S_SCROLL(s2)
    andi  a0, s3, SLOTS - 1
    subu  v1, v1, t0
    addiu v1, v1, CREDIT_ROW - 6 ; v1 = screen row
    sll   t0, a0, 9
    sll   a0, a0, 5
    subu  a0, t0, a0
    sll   t0, s0, 1
    addu  a0, a0, t0
    lui   t0, hi(SLOT_BITS)
    addiu t0, t0, lo(SLOT_BITS)
    addu  a0, a0, t0            ; a0 = the strip's part of the slot
    li    a2, 12
    addiu t0, v1, -CREDIT_ROW
    bgez  t0, @@bottom
    addiu t1, v1, 12 - 240
    addu  a2, a2, t0            ; over the edge at the top
    li    v1, CREDIT_ROW
    sll   t2, t0, 5
    subu  a0, a0, t2
    sll   t2, t0, 3
    subu  a0, a0, t2
@@bottom:
    blez  t1, @@inside
    slti  t0, s0, 10
    subu  a2, a2, t1
@@inside:
    blez  a2, @@next
    move  v0, s4
    bnez  t0, @@left            ; the right half has its own colour: name beside role
    nop
    addiu v0, v0, 1
@@left:
    lbu   v0, 2(v0)
    sll   t1, v1, 5
    sll   v0, v0, 2
    addu  v0, v0, s2
    lw    a3, S_COLOURS(v0)
    sll   v1, v1, 4
    addu  a1, s1, t1
    jal   draw_bits
    addu  a1, a1, v1
@@next:
    addiu s3, s3, 1
    b     @@line
    addiu s4, s4, 8
@@end:
    lw    ra, 0x1C(sp)
    addiu sp, sp, 0x20
    jr    ra
    nop

; ---- draw_card(a0 = record, a1 = x, a2 = strength 0-17, +80: the whole screen black): s0 = strip, s1 = pixels
draw_card:
    addiu sp, sp, -0x28
    sw    ra, 0x24(sp)
    sw    s3, 0x10(sp)
    sw    s4, 0x14(sp)
    move  s5, a0                ; s5 = record
    move  s6, a1                ; s6 = x
    andi  v0, a2, 0x80
    beqz  v0, @@fill
    andi  s7, a2, 0x7F          ; s7 = strength
    move  a0, s1
    jal   clear
    li    a1, 240 * STRIP / 16
    b     @@ink
    nop
@@fill:
    lbu   v0, 6(s5)
    lbu   a0, 4(s5)
    lbu   a1, 5(s5)
    sll   v1, a0, 5
    sll   a0, a0, 4
    addu  a0, a0, v1
    addu  a0, a0, s1            ; a0 = first cleared row, a1 = rows
    beqz  v0, @@ink
    li    v1, 1
    bne   v0, v1, @@blend
    sll   v0, a1, 1
    jal   clear
    addu  a1, a1, v0
    b     @@ink
    nop
@@blend:                        ; every column in a straight line from the row above to the row below
    lw    t0, 0x1C(s5)          ; 0x10000 / (rows + 1)
    sll   v0, a1, 5
    sll   v1, a1, 4
    addu  t1, v0, v1            ; t1 = bytes of the rows
    li    t2, STRIP
@@column:
    addu  t3, a0, t1            ; t3 = the row below
    lbu   t4, -STRIP(a0)
    lbu   v0, 0(t3)
    move  t5, a0
    subu  v0, v0, t4
    mult  v0, t0
    sll   t4, t4, 16
    ori   t4, t4, 0x8000
    mflo  v0
@@down:
    addu  t4, t4, v0
    srl   v1, t4, 16
    addiu t5, t5, STRIP
    bne   t5, t3, @@down
    sb    v1, -STRIP(t5)
    addiu t2, t2, -1
    bnez  t2, @@column
    addiu a0, a0, 1

@@ink:
    beqz  s7, @@end
    lbu   v0, 7(s5)
    lhu   t0, 0x0C(s5)          ; t0 = width of the mask
    sll   v1, v0, 5
    sll   v0, v0, 4
    addu  v0, v0, v1
    addu  s3, s1, v0            ; s3 = pixel in the mask's first row
    lhu   t1, 0x0E(s5)          ; t1 = bytes a row
    lw    t2, 0x10(s5)          ; t2 = mask
    sll   v0, s0, 4
    subu  s4, v0, s6            ; s4 = column of the mask
    addiu s6, s4, 16            ; s6 = its end
@@mask_column:
    sltu  v0, s4, t0
    beqz  v0, @@mask_next
    srl   v0, s4, 1
    addu  t3, t2, v0            ; t3 = mask byte
    andi  t4, s4, 1
    sll   t4, t4, 2             ; t4 = shift: the left pixel is the low half
    move  t5, s3                ; t5 = pixel
    lbu   t6, 0x1B(s5)          ; t6 = rows
@@mask_row:
    lbu   v0, 0(t3)
    addu  t3, t3, t1
    srlv  v0, v0, t4
    andi  v0, v0, 15
    beqz  v0, @@mask_down
    addiu t6, t6, -1
    mult  v0, s7
    mflo  t7                    ; t7 = 0 to 256
    srl   v0, t7, 7
    addu  t7, t7, v0
    andi  v0, t7, 0x100
    beqz  v0, @@mix
    lbu   v1, 0x18(s5)
    lbu   t8, 0x19(s5)          ; solid
    lbu   t9, 0x1A(s5)
    sb    v1, 0(t5)
    sb    t8, 1(t5)
    b     @@mask_down
    sb    t9, 2(t5)
@@mix:
    lbu   v0, 0(t5)
    nop
    subu  v1, v1, v0
    mult  v1, t7
    lbu   t8, 1(t5)
    lbu   t9, 0x19(s5)
    mflo  v1
    sra   v1, v1, 8
    addu  v0, v0, v1
    sb    v0, 0(t5)
    subu  t9, t9, t8
    mult  t9, t7
    lbu   v0, 2(t5)
    lbu   v1, 0x1A(s5)
    mflo  t9
    sra   t9, t9, 8
    addu  t8, t8, t9
    sb    t8, 1(t5)
    subu  v1, v1, v0
    mult  v1, t7
    nop
    nop
    mflo  v1
    sra   v1, v1, 8
    addu  v0, v0, v1
    sb    v0, 2(t5)
@@mask_down:
    bnez  t6, @@mask_row
    addiu t5, t5, STRIP
@@mask_next:
    addiu s4, s4, 1
    bne   s4, s6, @@mask_column
    addiu s3, s3, 3
@@end:
    lw    ra, 0x24(sp)
    lw    s3, 0x10(sp)
    lw    s4, 0x14(sp)
    jr    ra
    addiu sp, sp, 0x28
