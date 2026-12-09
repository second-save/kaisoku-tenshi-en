"""Tiny R3000 assembler for code hooks: one instruction per line, `label:` lines, `#` comments.
No pseudo-ops besides nop / move / b; no delay-slot filling (write the slot yourself).
assemble(src, org, syms={}) -> bytes. Branch/jump targets: label, symbol, or number."""
import re, struct

REGS = {n: i for i, n in enumerate(
    'zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split())}
R3 = {'addu': 0x21, 'subu': 0x23, 'and': 0x24, 'or': 0x25, 'xor': 0x26, 'nor': 0x27, 'slt': 0x2a, 'sltu': 0x2b}
SHV = {'sllv': 4, 'srlv': 6, 'srav': 7}
SH = {'sll': 0, 'srl': 2, 'sra': 3}
IMM = {'addiu': 9, 'slti': 10, 'sltiu': 11, 'andi': 12, 'ori': 13, 'xori': 14}
MEM = {'lb': 0x20, 'lh': 0x21, 'lw': 0x23, 'lbu': 0x24, 'lhu': 0x25, 'sb': 0x28, 'sh': 0x29, 'sw': 0x2b}
BR2 = {'beq': 4, 'bne': 5}
BR1 = {'blez': (6, 0), 'bgtz': (7, 0), 'bltz': (1, 0), 'bgez': (1, 1)}


def reg(s):
    s = s.strip().lstrip('$')
    return REGS[s]


def num(s, syms):
    s = s.strip()
    m = re.fullmatch(r'%(hi|lo)\((.+)\)', s)
    if m:
        v = num(m.group(2), syms)
        return ((v + 0x8000) >> 16) & 0xFFFF if m.group(1) == 'hi' else v & 0xFFFF
    if s in syms:
        return syms[s]
    return int(s, 0)


def assemble(src, org, syms=None):
    syms = dict(syms or {})
    lines = []
    for raw in src.splitlines():
        line = raw.split('#')[0].strip()
        while ':' in line:
            lab, line = line.split(':', 1)
            syms[lab.strip()] = org + 4 * len(lines)
            line = line.strip()
        if line:
            lines.append(line)
    out = bytearray()
    loaded = None   # register the previous instruction loads: the R3000 load delay slot still sees its old value
    for i, line in enumerate(lines):
        pc = org + 4 * i
        op, _, rest = line.partition(' ')
        a = [x.strip() for x in rest.split(',')] if rest.strip() else []
        srcs = a if op in MEM and op.startswith('s') or op in BR2 or op in BR1 or op in ('jr', 'jalr') else a[1:]
        assert not loaded or not any(re.search(r'\$' + loaded + r'\b', x) for x in srcs), \
            f'load delay: "{line}" reads ${loaded} right after it is loaded'
        loaded = a[0].lstrip('$') if op in MEM and op.startswith('l') and a[0].lstrip('$') != 'zero' else None
        if op == 'nop':
            w = 0
        elif op == 'move':
            w = reg(a[1]) << 21 | reg(a[0]) << 11 | 0x21
        elif op in R3:
            w = reg(a[1]) << 21 | reg(a[2]) << 16 | reg(a[0]) << 11 | R3[op]
        elif op in SHV:
            w = reg(a[2]) << 21 | reg(a[1]) << 16 | reg(a[0]) << 11 | SHV[op]
        elif op in SH:
            w = reg(a[1]) << 16 | reg(a[0]) << 11 | (num(a[2], syms) & 31) << 6 | SH[op]
        elif op in IMM:
            v = num(a[2], syms)
            if op in ('andi', 'ori', 'xori'):
                assert 0 <= v <= 0xFFFF, line
            else:
                assert -0x8000 <= v <= 0x7FFF or (0x8000 <= v <= 0xFFFF and a[2].startswith('%lo')), line
            w = IMM[op] << 26 | reg(a[1]) << 21 | reg(a[0]) << 16 | (v & 0xFFFF)
        elif op == 'lui':
            w = 15 << 26 | reg(a[0]) << 16 | (num(a[1], syms) & 0xFFFF)
        elif op in MEM:
            m = re.fullmatch(r'(.*)\((\$?\w+)\)', a[1])
            off = num(m.group(1), syms) if m.group(1).strip() else 0
            w = MEM[op] << 26 | reg(m.group(2)) << 21 | reg(a[0]) << 16 | (off & 0xFFFF)
        elif op in BR2 or op in BR1 or op == 'b':
            if op == 'b':
                op, a = 'beq', ['zero', 'zero'] + a
            tgt = num(a[-1], syms)
            d = (tgt - pc - 4) >> 2
            assert -0x8000 <= d <= 0x7FFF, line
            if op in BR2:
                w = BR2[op] << 26 | reg(a[0]) << 21 | reg(a[1]) << 16 | (d & 0xFFFF)
            else:
                o, rt = BR1[op]
                w = o << 26 | reg(a[0]) << 21 | rt << 16 | (d & 0xFFFF)
        elif op in ('j', 'jal'):
            tgt = num(a[0], syms)
            assert tgt >> 28 == pc >> 28
            w = (2 if op == 'j' else 3) << 26 | (tgt >> 2) & 0x3FFFFFF
        elif op == 'jr':
            w = reg(a[0]) << 21 | 8
        elif op == 'jalr':
            w = reg(a[0]) << 21 | 31 << 11 | 9
        else:
            raise ValueError('unknown op: ' + line)
        out += struct.pack('<I', w)
    return bytes(out), syms


def _selftest():
    import capstone
    src = """start:
    addiu $sp, $sp, -0x20
    sw $ra, 0x1c($sp)
    lbu $t0, 1($a0)
    nop
    sltiu $v0, $t0, 0x80
    beq $v0, $zero, start
    sll $t1, $t0, 3
    srav $v1, $t1, $a1
    ori $at, $zero, 0xffff
    lui $a0, %hi(0x80158000)
    addiu $a0, $a0, %lo(0x80158000)
    jal 0x8001c364
    move $s0, $a0
    bgez $a1, start
    jr $ra
    nop"""
    code, _ = assemble(src, 0x80010000)
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 | capstone.CS_MODE_LITTLE_ENDIAN)
    got = [f'{i.mnemonic} {i.op_str}' for i in md.disasm(code, 0x80010000)]
    want = ['addiu $sp, $sp, -0x20', 'sw $ra, 0x1c($sp)', 'lbu $t0, 1($a0)', 'nop', 'sltiu $v0, $t0, 0x80',
            'beqz $v0, 0x80010000', 'sll $t1, $t0, 3', 'srav $v1, $t1, $a1', 'ori $at, $zero, 0xffff',
            'lui $a0, 0x8016', 'addiu $a0, $a0, -0x8000', 'jal 0x8001c364', 'move $s0, $a0',
            'bgez $a1, 0x80010000', 'jr $ra', 'nop']
    for g, w in zip(got, want):
        assert g.strip() == w, (g, w)
    assert len(got) == len(want)
    try:
        assemble('lw $a2, 0($a0)\nlbu $v1, 0($a2)', 0)
        raise SystemExit('load delay not caught')
    except AssertionError:
        pass
    print('mips.py selftest ok')


if __name__ == '__main__':
    _selftest()
