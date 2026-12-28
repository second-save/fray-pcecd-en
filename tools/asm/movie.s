; English text in the opening and ending movies: subtitles (sprites), and the text cards and staff roll (drawn over the
; Japanese right after a scene is loaded). tools/movies.py puts this 8 KB image + its data in free sectors and patches
; the two programs to load it into RAM bank $85 and to call it, mapped at $C000:
;   X = 1  a scene was loaded: $16 = part of the movie, $14 = scenes left in this part (together the scene's key)
;   X = 0  end of every pass of the frame loop, after the scene's own sprites were written
; Work is split over passes, less than a frame each, so that the pictures keep their timing against the voices.

.MEMORYMAP
DEFAULTSLOT 0
SLOT 0 $C000 $2000
.ENDME
.ROMBANKMAP
BANKSTOTAL 1
BANKSIZE $2000
BANKS 1
.ENDRO
.EMPTYFILL $00

.DEFINE p     $60           ; zero page the movie programs leave alone
.DEFINE q     $62
.DEFINE g     $64
.DEFINE t0    $66
.DEFINE t1    $67
.DEFINE t2    $68
.DEFINE t3    $69
.DEFINE t4    $6A
.DEFINE cue   $6C           ; next subtitle
.DEFINE todo  $6E           ; next card line, high byte 0 = none
.DEFINE ink   $5300         ; 43 columns: end of the program's own 6 KB, zeros no code uses
.DEFINE edge  $55B0         ; 29 columns

.BANK 0 SLOT 0
.ORGA $C000
entry:  dex
        beq scene
        jmp tick

scene:  stz active.w
        stz step.w
        stz shown.w
        stz todo+1
        lda $16
        asl a
        asl a
        asl a
        asl a
        ora $14
        sta t0
        clx
@find:  lda scenes.w,x
        cmp #$FF
        beq @none
        cmp t0
        beq @got
        inx
        inx
        inx
        bne @find
@none:  rts
@got:   lda scenes+1.w,x
        sta p
        lda scenes+2.w,x
        sta p+1
        ldy #$00
        lda (p),y           ; sprite x of the subtitles
        sta left.w
        iny
        lda (p),y           ; their VRAM (high byte)
        sta vbase.w
        iny
        lda (p),y           ; subtitle lines (1 where the scene leaves too little VRAM)
        sta lines.w
        iny
        lda (p),y           ; map address of the strip below the picture, 0 = sprites
        sta map.w
        iny
        lda (p),y
        sta map+1.w
        iny
        lda (p),y           ; card lines
        sta todo
        iny
        lda (p),y
        sta todo+1
        clc
        lda p
        adc #$07
        sta cue
        lda p+1
        adc #$00
        sta cue+1
        stz time.w
        stz time+1.w
        lda $2241
        sta last.w
        inc active.w
        lda map+1.w
        beq @wipe
        sta q+1             ; strip: 3 rows of 28 tiles, palette 15, all empty
        lda map.w
        sta q
        lda #$80
        sta t0
        ldy #$03
@strip: jsr waddr
        ldx #28
-       lda t0
        sta.w $0002
        lda #$F7
        sta.w $0003
        inc t0
        dex
        bne -
        jsr down
        dey
        bne @strip
        stz q
        lda vbase.w
        sta q+1
        jsr waddr
        ldy #84
@empty: ldx #16
-       cla                 ; planes 0, 1 (all ones: black), then 2, 3
        sta.w $0002
        cpx #$09
        bcc +
        dea
+       sta.w $0003
        dex
        bne -
        dey
        bne @empty
; card: first empty the part of the map that holds the Japanese
@wipe:  lda todo+1
        beq @done
        lda (todo)
        cmp #$01
        bne @done
        ldy #$02            ; row * 64 + column
        lda (todo),y
        jsr maprow
        ldy #$04
        lda (todo),y
        sta t1              ; rows
        iny
        lda (todo),y        ; tile to put there
        sta t2
@row:   jsr waddr
        ldy #$03
        lda (todo),y
        tax
        ldy #$06
-       lda t2
        sta.w $0002
        lda (todo),y
        sta.w $0003
        dex
        bne -
        jsr down
        dec t1
        bne @row
        lda #$07
        jsr advance
        bra @wipe
@done:  rts

; A = row, column in the byte before: q = map address
maprow: stz q+1
        asl a
        asl a
        asl a
        rol q+1
        asl a
        rol q+1
        asl a
        rol q+1
        asl a
        rol q+1
        dey
        clc
        adc (todo),y
        sta q
        bcc +
        inc q+1
+       rts
down:   clc                 ; next map row
        lda q
        adc #$40
        sta q
        bcc +
        inc q+1
+       rts
advance:                    ; todo += A
        clc
        adc todo
        sta todo
        bcc +
        inc todo+1
+       rts

; VRAM write address = q, data register selected
waddr:  cla
        sta $F7
        sta.w $0000
        lda q
        sta.w $0002
        lda q+1
        sta.w $0003
        lda #$02
        sta $F7
        sta.w $0000
        rts

tick:   lda active.w
        bne +
        rts
+       jsr card
        lda $2241           ; frames since the last pass, from the counter of the BIOS
        tax
        sec
        sbc last.w
        stx last.w
        clc
        adc time.w
        sta time.w
        bcc +
        inc time+1.w
+       lda step.w
        beq @wait
        jsr work
        bra @show
@wait:  ldy #$01            ; is the next subtitle due?
        lda time.w
        cmp (cue)
        lda time+1.w
        sbc (cue),y
        bcc @show
        lda (cue),y
        cmp #$FF
        beq @show
        stz shown.w
        lda #$02
        clc
        adc cue
        sta cue
        bcc +
        inc cue+1
+       lda #$01
        sta step.w
@show:  lda map+1.w
        beq +
        jmp mapcol
+        lda shown.w
        beq @out
        jmp sprites
@out:   rts

; strip: the letters are colour 3 of map palette 15 (2 = black around them), white while shown
mapcol: clx
        cly
        lda shown.w
        beq colours
        dey
        bra colours

; colours 2 = black, 3 = Y (0 or $FF: white) of palette 15 of the map (X = 0) or the sprites (X = 1): now, and in the
; buffers the scene's fades send
colours:
        php
        sei
        tya
        and #$01
        sta t0
        lda #$F2
        sta.w $0402
        stx.w $0403
        stz.w $0404
        stz.w $0405
        sty.w $0404
        lda t0
        sta.w $0405
        cpx #$00
        bne +
        stz $38B1.w
        stz $38B2.w
        sty $38B3.w
        sta $38B4.w
        plp
        rts
+       stz $3AB1.w
        stz $3AB2.w
        sty $3AB3.w
        sta $3AB4.w
        plp
        rts

; line X (0, 1) of 12 pixels into the strip: rows 2-13 of the letters, cut in two at the border of a tile
strip:  stx t4
        lda #<ink
        sta p
        lda #>ink
        sta p+1
        lda @lo.w,x
        sta t1
        lda @hi.w,x
        clc
        adc vbase.w
        sta t2
        lda @lo2.w,x
        sta g
        lda @hi2.w,x
        clc
        adc vbase.w
        sta g+1
        lda #28
        sta t0
@col:   lda t1
        sta q
        lda t2
        sta q+1
        jsr waddr
        ldy #$02
        ldx t4
        lda @n.w,x
        tax
        jsr @rows
        lda g
        sta q
        lda g+1
        sta q+1
        jsr waddr
        ldx t4
        lda @n2.w,x
        tax
        jsr @rows
        clc
        lda t1
        adc #$10
        sta t1
        bcc +
        inc t2
+       clc
        lda g
        adc #$10
        sta g
        bcc +
        inc g+1
+       clc
        lda p
        adc #$10
        sta p
        bcc +
        inc p+1
+       dec t0
        bne @col
        rts
@rows:  lda (p),y
        sta.w $0002
        lda #$FF
        sta.w $0003
        iny
        dex
        bne @rows
        rts
@lo:    .db $00, $C4
@hi:    .db $00, $01
@lo2:   .db $C0, $80
@hi2:   .db $01, $03
@n:     .db 8, 4
@n2:    .db 4, 8

; one step of the next subtitle: 1-3 first line, 4-6 second line (letters, outline, VRAM)
work:   lda step.w
        dea
        asl a
        tax
        jmp (@steps,x)
@steps: .dw letters, outline, first, letters, outline, second
letters:
        lda (cue)           ; pen: 32-pixel sprites left empty on each side
        lsr a
        lsr a
        lsr a
        lsr a
        lsr a
        ldx step.w          ; 1 or 4
        sta skips-1.w,x
        lda cue
        sta p
        lda cue+1
        sta p+1
        jsr line
        lda p
        sta cue
        lda p+1
        sta cue+1
        inc step.w
        rts
first:  inc step.w
        clx
        lda map+1.w
        beq +
        jmp strip
+        lda vbase.w
        cly
        jmp upload
second: stz step.w
        inc shown.w
        ldx #$01
        lda map+1.w
        beq +
        jmp strip
+        lda lines.w
        dea
        beq @end
        lda vbase.w         ; + 14 * 64 = $380 words
        clc
        adc #$03
        ldy #$80
        jmp upload
@end:   rts

; draw one line of text: (p) = pen start, letters, 00. Leaves p behind it. Bitmap: ink, 16 bytes for each 8 pixels.
line:   clx                 ; clear 42 columns
-       stz ink.w,x
        stz ink+$100.w,x
        stz ink+$1A0.w,x
        inx
        bne -
        lda (p)
        sta pen.w
        stz pen+1.w
        jsr nextp
@char:  lda (p)
        bne +
        jmp nextp
+       jsr nextp
        sec
        sbc #$20
        tax
        stz g+1             ; g = font + 12 * letter
        sta t0
        asl a
        rol g+1
        clc
        adc t0
        bcc +
        inc g+1
+       asl a
        rol g+1
        asl a
        rol g+1
        clc
        adc #<font
        sta g
        lda g+1
        adc #>font
        sta g+1
        lda pen+1.w         ; q = ink + column * 16 + 2
        sta q+1
        lda pen.w
        and #$F8
        asl a
        rol q+1
        clc
        adc #<ink+2
        sta q
        lda q+1
        adc #>ink
        sta q+1
        lda pen.w
        and #$07
        sta t2
        lda widths.w,x
        clc
        adc pen.w
        sta pen.w
        bcc +
        inc pen+1.w
+       cly
@row:   lda (g),y
        beq @next           ; empty row
        stz t1
        ldx t2
        beq @s
-       lsr a
        ror t1
        dex
        bne -
@s:     ora (q),y
        sta (q),y
        lda t1
        beq @next
        phy
        pha
        tya
        clc
        adc #$10
        tay
        pla
        ora (q),y
        sta (q),y
        ply
@next:  iny
        cpy #$0C
        bne @row
        jmp @char
nextp:  inc p
        bne +
        inc p+1
+       rts

; edge = ink grown by one pixel on every side
outline:
        lda #<ink
        sta p
        lda #>ink
        sta p+1
        lda #<edge
        sta q
        lda #>edge
        sta q+1
        stz t3              ; previous column's bits do not exist
        ldx #28
@col:   phx
        ldy #$0F            ; wide.x = v | v<<1 | v>>1 with the neighbour columns
@w:     lda (p),y
        sta t0
        phy
        tya
        clc
        adc #$10
        tay
        lda (p),y           ; column to the right
        asl a
        lda t0
        rol a
        ora t0
        sta t1
        ply
        lda t0
        lsr a
        ora t1
        sta wide.w,y
        lda prev.w,y        ; column to the left
        lsr a
        bcc +
        lda wide.w,y
        ora #$80
        sta wide.w,y
+       lda t0
        sta prev.w,y
        dey
        bpl @w
        cly
@v:     lda wide.w,y
        cpy #$00
        beq +
        ora wide-1.w,y
+       cpy #$0F
        beq +
        ora wide+1.w,y
+       sta (q),y
        iny
        cpy #$10
        bne @v
        clc
        lda p
        adc #$10
        sta p
        bcc +
        inc p+1
+       clc
        lda q
        adc #$10
        sta q
        bcc +
        inc q+1
+       plx
        dex
        bne @col
        ldy #$0F
        cla
-       sta prev.w,y
        dey
        bpl -
        inc step.w
        rts

; 14 sprite cells to VRAM address A/Y: plane 0 = ink, plane 1 = edge, planes 2 and 3 empty
upload: sta q+1
        sty q
        jsr waddr
        lda #<ink
        sta p
        lda #>ink
        sta p+1
        lda #<edge
        sta g
        lda #>edge
        sta g+1
        lda #14
        sta t0
@cell:  cly
-       phy                 ; right half first (low byte)
        tya
        ora #$10
        tay
        lda (p),y
        sta.w $0002
        ply
        lda (p),y
        sta.w $0003
        iny
        cpy #$10
        bne -
        cly
-       phy
        tya
        ora #$10
        tay
        lda (g),y
        sta.w $0002
        ply
        lda (g),y
        sta.w $0003
        iny
        cpy #$10
        bne -
        ldx #$20
-       stz.w $0002
        stz.w $0003
        dex
        bne -
        clc
        lda p
        adc #$20
        sta p
        bcc +
        inc p+1
+       clc
        lda g
        adc #$20
        sta g
        bcc +
        inc g+1
+       dec t0
        bne @cell
        rts

; up to 14 sprites of 32x16 (only those with text: 16 of 16 pixels a line is all the machine shows) in front of the scene's own ($0F00, the scene's table starts at $0F38), palette 15
sprites:
        stz q
        lda #$0F
        sta q+1
        jsr waddr
        lda vbase.w         ; pattern code = address / 32
        stz t1
        asl a
        rol t1
        asl a
        rol t1
        asl a
        rol t1
        sta t0
        lda #188
        sta t2
        ldx $27             ; raster splits of the scene: below some pictures the game turns the sprites off
        beq @y
@split: dex
        beq @y
        lda $3150.w,x
        bpl +
        lda $315F.w,x       ; the line where the split before it ends
        cmp #128
        bcc +
        sec
        sbc #32
        cmp t2
        bcs +
        sta t2
+       bra @split
@y:     lda t2
        clc
        adc #64
        sta t2
        cla
        rol a
        sta t3
        ldy lines.w
@line:                      ; skip = skips[0], then skips[3]; one line only: skips[0]
        phy
        cpy lines.w
        cla
        beq +
        lda #$03
+       tax
        lda skips.w,x
        ply
        sta skip.w
        jsr past
        lda skip.w          ; x = left + 32 * skip, sprites = 7 - 2 * skip
        asl a
        asl a
        asl a
        asl a
        asl a
        clc
        adc left.w
        sta t4
        stz g
        lda skip.w
        asl a
        eor #$FF
        sec
        adc #$07
        tax
@one:   lda t2
        sta.w $0002
        lda t3
        sta.w $0003
        lda t4
        sta.w $0002
        lda g
        sta.w $0003
        lda t0
        sta.w $0002
        lda t1
        sta.w $0003
        lda #$8F
        sta.w $0002
        lda #$01
        sta.w $0003
        clc
        lda t0
        adc #$04
        sta t0
        bcc +
        inc t1
+       clc
        lda t4
        adc #$20
        sta t4
        bcc +
        inc g
+       dex
        bne @one
        jsr past
        clc
        lda t2
        adc #16
        sta t2
        bcc +
        inc t3
+
        dey
        bne @line
        ldx #$01
        ldy #$FF
        jmp colours

; one line of a card. (todo) =
;   1, column, row, tiles, rows, tile (word): empty a part of the map (when the scene starts, first entries only)
;   2, ground ($FF: colour 1, 0: none), column, row, tiles, palette << 4, first tile (word), colour, pen, letters, 0
;   3, VRAM (word), 32x64 sprites, colour, pen, letters, 0: one 16-pixel row of a line of the scene's own sprites
;   0: end
card:   lda todo+1
        beq @no
        lda step.w
        bne @no             ; a subtitle is being made: same buffer
        lda (todo)
        bne +
        stz todo+1
@no:    rts
+       cmp #$03
        beq @spr
        ldy #$08
        lda (todo),y
        sta colour.w
        lda #$09
        jsr text
        ldy #$03
        jsr maprow
        ldy #$06
        lda (todo),y
        sta t0
        iny
        lda (todo),y
        ldy #$05
        ora (todo),y
        sta t1
        lda #$02
        sta t2
@mrow:  jsr waddr           ; map: two rows of tiles, one after the other
        ldy #$04
        lda (todo),y
        tax
-       lda t0
        sta.w $0002
        lda t1
        sta.w $0003
        inc t0
        bne +
        inc t1
+       dex
        bne -
        jsr down
        dec t2
        bne @mrow
        ldy #$06            ; q = tile * 16
        lda (todo),y
        sta q
        iny
        lda (todo),y
        sta q+1
        ldx #$04
-       asl q
        rol q+1
        dex
        bne -
        jsr waddr
        cla
        jsr tiles
        lda #$08
        jsr tiles
        bra @end
@spr:   ldy #$04
        lda (todo),y
        sta colour.w
        dey
        lda (todo),y
        asl a
        sta t4              ; 16x16 cells
        lda #$05
        jsr text
        ldy #$01
        lda (todo),y
        sta q
        iny
        lda (todo),y
        sta q+1
        lda #<ink
        sta p
        lda #>ink
        sta p+1
@cell:  lda t4              ; every two cells: the same row of the next sprite, 8 cells further
        lsr a
        bcs +
        jsr waddr
        inc q+1
        inc q+1
+       lda colour.w
        sta t0
        ldx #$04
@plane: lsr t0
        cla
        bcc +
        dea
+       sta t1
        cly
-       phy
        tya
        ora #$10
        tay
        lda (p),y
        and t1
        sta.w $0002
        ply
        lda (p),y
        and t1
        sta.w $0003
        iny
        cpy #$10
        bne -
        dex
        bne @plane
        clc
        lda p
        adc #$20
        sta p
        bcc +
        inc p+1
+       dec t4
        bne @cell
@end:   lda after.w         ; next line of the card
        sta todo
        lda after+1.w
        sta todo+1
        rts

text:   clc                 ; draw the text A bytes into the entry; after = the next entry
        adc todo
        sta p
        lda todo+1
        adc #$00
        sta p+1
        jsr line
        lda p
        sta after.w
        lda p+1
        sta after+1.w
        ldy #$03
        lda (todo),y
        rts

; one row of tiles from the bitmap, A = first pixel row (0 or 8)
tiles:  pha
        ldy #$01
        lda (todo),y
        sta ground.w
        pla
        clc
        adc #<ink
        sta p
        lda #>ink
        adc #$00
        sta p+1
        ldy #$04
        lda (todo),y
        sta t4
@tile:  lda ground.w
        sta t3
        lda colour.w
        jsr pair            ; planes 0 and 1
        stz t3
        jsr pair            ; planes 2 and 3
        clc
        lda p
        adc #$10
        sta p
        bcc +
        inc p+1
+       dec t4
        bne @tile
        rts
pair:   stz t1
        stz t2
        lsr a
        bcc +
        dec t1
+       lsr a
        bcc +
        dec t2
+       pha
        cly
-       lda (p),y
        and t1
        ora t3
        sta.w $0002
        lda (p),y
        and t2
        sta.w $0003
        iny
        cpy #$08
        bne -
        pla
        rts

past:   lda skip.w          ; pattern code over the empty ones
        asl a
        asl a
        clc
        adc t0
        sta t0
        bcc +
        inc t1
+       rts

skip:   .db 0
skips:  .dsb 4, 0
active: .db 0
step:   .db 0
shown:  .db 0
lines:  .db 0
map:    .dw 0
last:   .db 0
left:   .db 0
vbase:  .db 0
colour: .db 0
ground: .db 0
time:   .dw 0
pen:    .dw 0
after:  .dw 0
prev:   .dsb 16, 0
wide:   .dsb 16, 0
widths: .dsb 96, 0
font:   .dsb 96*12, 0
scenes:
