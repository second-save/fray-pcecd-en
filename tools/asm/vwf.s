; Proportional English text for the resident printer (bank image "sys1", main loop $AE16).
; This code is loaded once per game start into RAM bank $85 (unused by the game while it plays, tools/build.py puts it
; in sector 0x240-0x243) and called with that bank mapped at $C000. tools/build.py patches the callers.
;
; The game draws one 16x16 cell per Shift-JIS character: 4 tiles in a row in VRAM (TL TR BL BR), cell number =
; $2044 (line) * $2041 (cells per line) + $2043 (column), first tile at $203F/$2040.
; Here the column byte $2043 also holds the pixel inside the cell: low nibble = column, high nibble = 0-15 pixels.
; Everything that starts a line stores a plain column there, so the pixel part resets by itself; `align` in main
; ($2043 back to a whole cell) runs before the game's own cell drawing.
;
; Codes: 20-7F one letter; A0-DF and EB-FF a pair of letters from `pairs`; 81-9F / E0-EA Shift-JIS lead byte.
; Shift-JIS space, digits and A-Z (numbers the game prints) are drawn with this font too, digits all one width.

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

.DEFINE FETCH    $7EAE      ; byte at ($A0) in the text's bank -> A
.DEFINE NEWLINE  $AE53
.DEFINE COLS     $2041
.DEFINE COL      $2043
.DEFINE LINE     $2044
.DEFINE FG       $2045
.DEFINE BG       $2046
.DEFINE VBASE    $203F
.DEFINE BOLD     $B458
.DEFINE DIGITW   7
.DEFINE SUBS_ON  $853D      ; main: a voice clip with subtitles is playing (set and tested by the small stubs in main)
.DEFINE WINDOW   $202E      ; window on screen, 1 = dialogue
.DEFINE DELAY    $2047

.BANK 0 SLOT 0
.ORGA $C000
; one text token. Carry set = a Shift-JIS character is in $F9/$F8 and the caller draws it the game's way.
token:  jsr next
        cmp #$80
        bcc letter
        cmp #$A0
        bcc sjis
        cmp #$E0
        bcc pair
        cmp #$EB
        bcc sjis
pair:   sec
        sbc #$80
        asl a
        tax
        lda pairs.w,x
        phx
        jsr letter
        plx
        lda pairs+1.w,x
letter: sec
        sbc #$20
        tax
        lda widths.w,x
        ldy BOLD             ; bold is one pixel wider, up to the 8 of the mask table (m w M W stay)
        beq +
        cmp #$08
        bcs +
        .db $1A             ; inc a
+        sta adv.w
        jsr draw
        clc
        rts

sjis:   sta $F9
        sta $B459
        jsr next
        sta $F8
        sta $B45A
        ldx $F9
        cpx #$82
        beq @wide
        cpx #$81
        bne @cell
        cmp #$40
        bne @cell
        lda #$20            ; full-width space
        bra @num
@wide:  cmp #$4F
        bcc @cell
        cmp #$59
        bcs @cap
        sec
        sbc #$1F            ; 4F-58 -> 30-39
@num:   sec
        sbc #$20
        tax
        lda #DIGITW
        sta adv.w
        jsr draw
        clc
        rts
@cap:   cmp #$60
        bcc @cell
        cmp #$7A
        bcs @cell
        sec
        sbc #$1F            ; 60-79 -> 41-5A
        bra letter
@cell:  lda COL             ; whole cell for the game's own character
        cmp #$10
        bcc +
        and #$0F
        .db $1A             ; inc a
        sta COL
        cmp COLS
        bcc +
        jsr NEWLINE
+       sec
        rts

next:   jsr FETCH
        inc $A0
        bne +
        inc $A1
+       rts

; glyph X (code - 20), adv pixels wide, at the pen; then move the pen
draw:   stz $F8             ; $F8/$F9 = glyph rows: font + X * 12
        stz $F9
        txa
        sta $FA
        asl a
        rol $F9
        clc
        adc $FA
        bcc +
        inc $F9
+       asl a
        rol $F9
        asl a
        rol $F9
        clc
        adc #<font
        sta $F8
        lda $F9
        adc #>font
        sta $F9

        lda COL
        and #$0F
        cmp COLS
        bcc +
        jsr NEWLINE_KEEP
+       lda COL
        and #$0F
        sta cell.w
        lda COL
        lsr a
        lsr a
        lsr a
        lsr a
        sta px.w

; masks and shifted rows: 16 pixels wide starting at the tile the pen is in
        ldx adv.w
        lda ones.w,x
        sta ml.w
        stz mr.w
        lda px.w
        and #$07
        sta shift.w
        tax
        beq +
-       lsr ml.w
        ror mr.w
        dex
        bne -
+       ldx #$0F            ; rows 0,1 and 14,15 are empty
-       stz rl.w,x
        stz rr.w,x
        dex
        bpl -
        ldy #$0B
@row:   lda ($F8),y
        ldx BOLD
        beq +
        lsr a
        ora ($F8),y
+       phy
        iny
        iny
        sta rl.w,y
        ldx shift.w
        beq @s0
        cla
        sta rr.w,y
        lda rl.w,y
@sh:    lsr a
        pha
        lda rr.w,y
        ror a
        sta rr.w,y
        pla
        dex
        bne @sh
        sta rl.w,y
@s0:    ply
        dey
        bpl @row

; VRAM address of the cell: base + ((line * cols + cell) * 4) * 16
        lda cell.w
        ldx LINE
        beq +
-       clc
        adc COLS
        dex
        bne -
+       sta $FC             ; cell number < 256 (largest window: 15 x 6)
        stz $FD
        ldx #$06
-       asl $FC
        rol $FD
        dex
        bne -
        clc
        lda $FC
        adc VBASE
        sta $FC
        lda $FD
        adc VBASE+1
        sta $FD

        lda px.w            ; right half of the cell: next tile
        cmp #$08
        bcc +
        jsr addtile
+       lda #<rl
        sta $FA
        lda #>rl
        sta $FB
        lda ml.w
        sta mask.w
        jsr column
        lda mr.w
        beq @pen
        sta mask.w
        lda #<rr
        sta $FA
        lda #>rr
        sta $FB
        jsr addtile         ; right tile of this cell...
        lda px.w
        cmp #$08
        bcc +
        lda cell.w          ; ...or left tile of the next cell: 2 tiles further (skip this cell's BL BR)
        .db $1A             ; inc a
        cmp COLS
        bcs @pen
        jsr addtile
        jsr addtile
+       jsr column

@pen:   lda px.w
        clc
        adc adv.w
        ldx cell.w
        cmp #$10
        bcc +
        sbc #$10
        inx
+       asl a
        asl a
        asl a
        asl a
        stx cell.w
        ora cell.w
        sta COL
        rts

addtile:
        clc
        lda $FC
        adc #$10
        sta $FC
        bcc +
        inc $FD
+       rts

NEWLINE_KEEP:               ; $AE53 scrolls through $F8-$FF: keep the glyph address
        lda $F8
        pha
        lda $F9
        pha
        jsr NEWLINE
        pla
        sta $F9
        pla
        sta $F8
        rts

; the 8 top rows go to tile $FC/$FD, the 8 bottom rows to the tile 2 further. ($FA) = 16 row bytes, mask = pixels
; this letter owns (ink gets the text colour, the rest of them the background colour).
column: clx                 ; X = first row
        jsr tile
        lda $FC
        pha
        lda $FD
        pha
        jsr addtile
        jsr addtile
        ldx #$08
        jsr tile
        pla
        sta $FD
        pla
        sta $FC
        rts

tile:   stx row0.w
        lda #$01            ; read the 16 words
        jsr vaddr
        clx
-       lda.w $0002
        sta buf.w,x
        inx
        lda.w $0003
        sta buf.w,x
        inx
        cpx #$20
        bne -
        lda FG
        sta fgb.w
        lda BG
        sta bgb.w
        clx                 ; planes: bytes 0,2..14 / 1,3..15 / 16,18.. / 17,19..
        jsr plane
        ldx #$01
        jsr plane
        ldx #$10
        jsr plane
        ldx #$11
        jsr plane
        cla                 ; and write them back
        jsr vaddr
        clx
-       lda buf.w,x
        sta.w $0002
        inx
        lda buf.w,x
        sta.w $0003
        inx
        cpx #$20
        bne -
        rts

plane:  ldy row0.w
        lda #$08
        sta count.w
        stz fgm.w
        stz bgm.w
        lsr fgb.w
        bcc +
        dec fgm.w
+       lsr bgb.w
        bcc +
        dec bgm.w
+
-       lda ($FA),y
        and mask.w
        sta ink.w
        and fgm.w
        sta out.w
        lda ink.w
        eor mask.w
        and bgm.w
        ora out.w
        sta out.w
        lda mask.w
        eor #$FF
        and buf.w,x
        ora out.w
        sta buf.w,x
        inx
        inx
        iny
        dec count.w
        bne -
        rts

vaddr:  sta $F7             ; A = 0 write address, 1 read address; then select the data register
        sta.w $0000
        lda $FC
        sta.w $0002
        lda $FD
        sta.w $0003
        lda #$02
        sta $F7
        sta.w $0000
        rts

ones:   .db $00,$80,$C0,$E0,$F0,$F8,$FC,$FE,$FF
adv:    .db 0
cell:   .db 0
px:     .db 0
shift:  .db 0
ml:     .db 0
mr:     .db 0
mask:   .db 0
row0:   .db 0
count:  .db 0
fgb:    .db 0
bgb:    .db 0
fgm:    .db 0
bgm:    .db 0
ink:    .db 0
out:    .db 0
rl:     .dsb 16, 0
rr:     .dsb 16, 0
buf:    .dsb 32, 0
code_end:

.ORGA $C400
widths: .dsb 96, 0          ; the tables are filled by tools/build.py
.ORGA $C460
pairs:  .dsb 256, 0         ; two letters for each code 80-FF
.ORGA $C560
font:   .dsb 96*12, 0
font_end:

; Subtitles of the voice clips, in the dialogue window. X = 1: the CD just started clip $202C (sys1 $BCB1 jumps here);
; X = 0: one frame went by (main $3C7B, only while SUBS_ON). A clip's list: frame (word), bytes to the next entry,
; text + 00 (no text = close the window); frame $FFFF ends it. Any message of the game stops the subtitles (`open` stub).
subs:   dex
        bne tick
        jsr start
        ldy $BCF8           ; the game's own loop: mode 1 waits for the end of the clip
        dey
        bne @end
@wait:  jsr $3C7B           ; frame wait of the BIOS + tick; not $3C76, whose screen interrupt is off in shops
        cla
        jsr $E01B           ; CD_STAT
        cmp #$00
        bne @wait
@end:   rts

start:  lda SUBS_ON
        beq +
        stz SUBS_ON
        jsr $7F4B           ; another clip was still showing text: close
+       lda $202C
        cmp #$40
        bcs @none
        asl a
        tax
        lda clips.w,x
        sta cue.w
        lda clips+1.w,x
        sta cue+1.w
        beq @none
        stz time.w
        stz time+1.w
        jsr load
@none:  rts

tick:   inc time.w
        bne +
        inc time+1.w
+       lda time.w
        cmp due.w
        lda time+1.w
        sbc due+1.w
        bcs +
        rts
+       phy
        ldx #$09
-       lda zplist.w,x
        phx
        tax
        lda $00,x           ; zero page = $2000
        plx
        pha
        dex
        bpl -
        jsr show
        clx
-       pla
        phx
        pha
        lda zplist.w,x
        tax
        pla
        sta $00,x
        plx
        inx
        cpx #$0A
        bne -
        ply
        rts

show:   lda cue.w
        sta $A0
        lda cue+1.w
        sta $A1
        ldy #$02
        lda ($A0),y
        pha
        iny
        lda ($A0),y
        beq @close
        ldx #$01
        jsr $7F47           ; dialogue window, cleared (the `open` stub makes the game draw it afresh)
        lda DELAY
        pha
        stz DELAY
        clc
        lda cue.w
        adc #$03
        sta $A0
        lda cue+1.w
        adc #$00
        sta $A1
        jsr $7F4F
        pla
        sta DELAY
        bra +
@close: jsr $7F4B
+       pla
        clc
        adc cue.w
        sta cue.w
        bcc load
        inc cue+1.w
load:   lda cue.w           ; time of the entry at cue -> due; SUBS_ON = 0 after the last one
        sta $A0
        lda cue+1.w
        sta $A1
        lda ($A0)
        sta due.w
        ldy #$01
        lda ($A0),y
        sta due+1.w
        ldx #$01
        cmp #$FF
        bne +
        clx
+       stx SUBS_ON
        rts

zplist: .db $A0,$A1,$F8,$F9,$FA,$FB,$FC,$FD,$FE,$FF
cue:    .dw 0
due:    .dw 0
time:   .dw 0
clips:  .dsb 128, 0         ; filled by tools/build.py: address of each clip's list
subtext:
