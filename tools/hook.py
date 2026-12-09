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


# ---- Stage text: BIOS 16-px path (0x8006D484 calls the Krom2RawAdd wrapper 0x80098E04, gets 15 rows of u16).
# KANJI.OL is not resident in stages, so this hook lives inside every *_EV.ARC right after its header
# (fixed offset: all ARCs have 44 entries), and the ARC buffer moves to free high RAM with a bigger cap.
ARC_BUF = 0x801EC800       # new script buffer (old: 0x801B80DC, cap 0x8800); RAM above 0x801EC1B0 is unused
ARC_CAP = 0xC000           # ends 0x801F8800; lowest stack use seen 0x801FF5D8
ARC_HEAD = 0x10 + 32 * 44  # blob offset inside the ARC
STUB = 0x80010FFC          # libcd debug string "DS_newmedia: Disc format error..." (47 bytes, debug-only printf)
STAGE = ARC_BUF + ARC_HEAD

STAGE_SRC = """
stage:
    srl $t0, $a0, 8
    andi $t1, $a0, 0xff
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
    sh $zero, 0($t2)
    sh $zero, 2($t2)
    addiu $t2, $t2, 4
    addiu $t9, $zero, 11
sloop:
    lbu $t6, 0($t4)
    lbu $t7, 0($t5)
    sll $t6, $t6, 10
    sll $t7, $t7, 2
    or $t6, $t6, $t7
    srl $t7, $t6, 8
    sb $t7, 0($t2)
    sb $t6, 1($t2)
    addiu $t4, $t4, 1
    addiu $t5, $t5, 1
    addiu $t9, $t9, -1
    bne $t9, $zero, sloop
    addiu $t2, $t2, 2
    sh $zero, 0($t2)
    jr $ra
    sh $zero, 2($t2)
"""

STUB_SRC = """
    srl $t0, $a0, 15
    bne $t0, $zero, krom
    nop
    j %d
    nop
krom:
    j 0x80098e04
    nop
""" % STAGE


def stage_blob():
    """Bytes to put at ARC offset ARC_HEAD (RAM STAGE): code, font, 30-byte glyph buffer."""
    n = len(mips.assemble(STAGE_SRC, STAGE, {'font': 0, 'buf': 0})[0])
    font = STAGE + n
    fb = font6.glyph_bytes()
    buf = (font + len(fb) + 3) & ~3
    code, _ = mips.assemble(STAGE_SRC, STAGE, {'font': font, 'buf': buf})
    blob = code + fb + bytes(buf - font - len(fb)) + bytes(32)
    return blob


def exe_put(exe, addr, data, expect=None):
    o = addr - 0x80010000 + 0x800
    if expect is not None:
        assert exe[o:o + len(expect)] == expect, f'{addr:#x}: unexpected original bytes'
    exe[o:o + len(data)] = data


def patch_exe(exe):
    asm = lambda src, org: mips.assemble(src, org)[0]
    # ARC loader 0x8007A3B0: read straight into ARC_BUF, cap ARC_CAP, then "copy" onto itself
    exe_put(exe, 0x8007A400, asm('lui $v0, %%hi(%d)\naddiu $s2, $v0, %%lo(%d)' % (ARC_BUF, ARC_BUF), 0x8007A400),
            asm('lui $v0, 0x8013\naddiu $s2, $v0, 0x530', 0x8007A400))
    exe_put(exe, 0x8007A414, asm('ori $v1, $zero, %d' % ARC_CAP, 0x8007A414), asm('ori $v1, $zero, 0x8800', 0x8007A414))
    exe_put(exe, 0x8007A440, asm('move $s0, $s2\nnop', 0x8007A440), asm('lui $s0, 0x801c\naddiu $s0, $s0, -0x7f24', 0x8007A440))
    stub = asm(STUB_SRC, STUB)
    assert len(stub) <= 44
    exe_put(exe, STUB, stub, b'DS_newmedia: Disc format error in ds_read(PVD)\n\x00'[:len(stub)])
    if os.environ.get('NO_STAGE_HOOK'):
        return
    exe_put(exe, 0x8006D4A4, asm('jal %d' % STUB, 0x8006D4A4), asm('jal 0x80098e04', 0x8006D4A4))


if __name__ == '__main__':
    print('stage blob', len(stage_blob()), 'bytes at', hex(STAGE))
    R = os.path.join(os.path.dirname(__file__), '..')
    b = patch_kanji(open(f'{R}/work/disc/BIN/KANJI.OL', 'rb').read())
    print(len(b), 'bytes, slack left', SECTORS * 2048 - len(b))
