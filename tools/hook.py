"""KANJI.OL hook: the 12-px glyph lookup (0x801D8F1C, called with a0 -> [hi, lo, 0]) returns a pointer to
11 rows of big-endian u16 (MSB = left pixel). A cell whose first byte is < 0x80 is two ASCII letters:
compose them from font6 (left at px 0-5, right at px 6-11) into a 22-byte buffer. Hook + font + buffer
live in the overlay's last-sector slack (the file stays 39 sectors; RAM after it is free in scenes)."""
import os, struct, sys
sys.path.insert(0, os.path.dirname(__file__))
import mips, font6

BASE = 0x801D8EE8          # KANJI.OL load address
ENTRY = 0x801D8F1C         # glyph lookup; first two instructions are moved into the hook
ORIG_SIZE = 78536
SECTORS = 39

SRC = """
hook:
    lbu $t0, 0($a0)
    nop
    sltiu $t1, $t0, 0x80
    bne $t1, $zero, eng
    nop
    addiu $sp, $sp, -0x20
    j 0x801d8f24
    sw $ra, 0x18($sp)
eng:
    lbu $t1, 1($a0)
    lui $t3, %hi(font)
    addiu $t3, $t3, %lo(font)
    addiu $t0, $t0, -0x20
    sll $t6, $t0, 3
    sll $t7, $t0, 1
    addu $t6, $t6, $t7
    addu $t6, $t6, $t0
    addu $t4, $t3, $t6
    addiu $t1, $t1, -0x20
    sll $t6, $t1, 3
    sll $t7, $t1, 1
    addu $t6, $t6, $t7
    addu $t6, $t6, $t1
    addu $t5, $t3, $t6
    lui $t2, %hi(buf)
    addiu $t2, $t2, %lo(buf)
    move $v0, $t2
    addiu $t9, $zero, 11
loop:
    lbu $t6, 0($t4)
    lbu $t7, 0($t5)
    sll $t6, $t6, 10
    sll $t7, $t7, 4
    or $t6, $t6, $t7
    srl $t7, $t6, 8
    sb $t7, 0($t2)
    sb $t6, 1($t2)
    addiu $t4, $t4, 1
    addiu $t5, $t5, 1
    addiu $t9, $t9, -1
    bne $t9, $zero, loop
    addiu $t2, $t2, 2
    jr $ra
    nop
"""


def patch_kanji(ol):
    assert len(ol) == ORIG_SIZE, 'KANJI.OL is not the original'
    ol = bytearray(ol)
    org = BASE + len(ol)
    n_code = len(mips.assemble(SRC, org, {'font': 0, 'buf': 0})[0])
    font = org + n_code
    fb = font6.glyph_bytes()
    buf = (font + len(fb) + 3) & ~3
    code, syms = mips.assemble(SRC, org, {'font': font, 'buf': buf})
    ol += code + fb + bytes(buf - font - len(fb)) + bytes(22)
    assert len(ol) <= SECTORS * 2048, f'KANJI.OL hook overflows its last sector: {len(ol)}'
    off = ENTRY - BASE
    assert ol[off:off + 8] == bytes.fromhex('e0ffbd27 1800bfaf'.replace(' ', '')), 'unexpected lookup prologue'
    j, _ = mips.assemble('j hook\nnop', ENTRY, {'hook': org})
    ol[off:off + 8] = j
    return bytes(ol)


if __name__ == '__main__':
    R = os.path.join(os.path.dirname(__file__), '..')
    b = patch_kanji(open(f'{R}/work/disc/BIN/KANJI.OL', 'rb').read())
    print(len(b), 'bytes, slack left', SECTORS * 2048 - len(b))
