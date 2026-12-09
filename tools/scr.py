#!/usr/bin/env python3
"""Kaisoku Tenshi event scripts (.SCR inside CHR/*_EV.ARC): parse / build with jump fix-up.

See docs/re/script.md for the opcode reference.
  python3 tools/scr.py --selftest
  python3 tools/scr.py dis CHR/AYA_EV.ARC [entry_index]
"""
import struct
import sys
from pathlib import Path

# Fixed sizes in u16 words, opcode word included. 0 = dead padding after op 0x11.
FIXED = {0x00: 1, 0x01: 1, 0x03: 4, 0x04: 2, 0x05: 2, 0x06: 2, 0x0C: 2, 0x0D: 2, 0x0E: 1,
         0x0F: 3, 0x10: 2, 0x12: 1, 0x13: 2, 0x15: 1, 0x16: 3, 0x18: 2, 0x1A: 4, 0x1C: 4,
         0x1E: 2, 0x1F: 2, 0x20: 2, 0x21: 2, 0x22: 1, 0x23: 3, 0x28: 4, 0x2A: 3, 0x2C: 5,
         0x2D: 2, 0x2E: 3}
TEXT_AT1 = (0x02, 0x07)   # [op, LEN, text*LEN, 0]
TEXT_AT2 = (0x1D, 0x29)   # [op, arg, LEN, text*LEN, 0]


class Op:
    """code; args = plain operand words; text = bytes (or list of bytes for 0x14);
    targets = op indices (0x10: [t], 0x11: one per case)."""
    def __init__(self, code, args=(), text=None, targets=None):
        self.code, self.args, self.text, self.targets = code, list(args), text, targets

    def __repr__(self):
        t = self.text
        if isinstance(t, bytes):
            t = t.decode('cp932', 'replace')
        elif isinstance(t, list):
            t = [x.decode('cp932', 'replace') for x in t]
        return 'Op(%02x %s%s%s)' % (self.code, ' '.join('%04x' % a for a in self.args),
                                    ' ' + repr(t) if t is not None else '',
                                    ' ->%s' % self.targets if self.targets is not None else '')


def _text(w, p, n):
    if w[p + n] != 0:
        raise ValueError('string not 0-terminated at word %d' % p)
    return struct.pack('<%dH' % n, *w[p:p + n])


def parse(data):
    if len(data) % 2:
        raise ValueError('odd script size')
    w = struct.unpack('<%dH' % (len(data) // 2), data)
    ops, starts, p = [], {}, 0
    while p < len(w):
        c = w[p]
        starts[p] = len(ops)
        if c in TEXT_AT1:
            n = w[p + 1]; op = Op(c, (), _text(w, p + 2, n)); size = n + 3
        elif c in TEXT_AT2:
            n = w[p + 2]; op = Op(c, [w[p + 1]], _text(w, p + 3, n)); size = n + 4
        elif c == 0x14:  # choice menu: N embedded [0002 LEN text 0]
            items, q = [], p + 2
            for _ in range(w[p + 1]):
                if w[q] != 2:
                    raise ValueError('0x14 item without 0002 at word %d' % q)
                items.append(_text(w, q + 2, w[q + 1])); q += w[q + 1] + 3
            op, size = Op(c, (), items), q - p
        elif c == 0x11:  # switch var: [11, var, N, ffff, (value, target)*N]
            n = w[p + 2]
            op = Op(c, [w[p + 1], w[p + 3]] + [w[p + 4 + 2 * k] for k in range(n)],
                    targets=[w[p + 5 + 2 * k] for k in range(n)])
            size = 4 + 2 * n
        elif c == 0x10:  # goto
            op, size = Op(c, targets=[w[p + 1]]), 2
        elif c in FIXED:
            size = FIXED[c]; op = Op(c, w[p + 1:p + size])
        else:
            raise ValueError('unknown opcode %04x at byte %#x' % (c, 2 * p))
        if p + size > len(w):
            raise ValueError('op %02x at byte %#x runs past end' % (c, 2 * p))
        ops.append(op); p += size
    for op in ops:  # byte offsets from script start -> op indices
        if op.targets is not None:
            for i, t in enumerate(op.targets):
                if t & 1 or t // 2 not in starts:
                    raise ValueError('jump target %#x not on an op boundary' % t)
                op.targets[i] = starts[t // 2]
    return ops


def _encode(op, pos):
    c, a = op.code, op.args
    if c in TEXT_AT1 or c in TEXT_AT2 or c == 0x14:
        texts = op.text if c == 0x14 else [op.text]
        for t in texts:
            if len(t) % 2:
                raise ValueError('text must be an even number of bytes: %r' % t)
        tw = [list(struct.unpack('<%dH' % (len(t) // 2), t)) for t in texts]
        if c in TEXT_AT1:
            return [c, len(tw[0])] + tw[0] + [0]
        if c in TEXT_AT2:
            return [c, a[0], len(tw[0])] + tw[0] + [0]
        out = [c, len(tw)]
        for t in tw:
            out += [2, len(t)] + t + [0]
        return out
    if c == 0x10:
        return [c, 2 * pos[op.targets[0]]]
    if c == 0x11:
        out = [c, a[0], len(op.targets), a[1]]
        for v, t in zip(a[2:], op.targets):
            out += [v, 2 * pos[t]]
        return out
    return [c] + a


def build(ops):
    # sizes never depend on targets, so one sizing pass then one emit pass
    pos, p = [], 0
    for op in ops:
        pos.append(p); p += len(_encode(op, [0] * len(ops)))
    words = [x for op in ops for x in _encode(op, pos)]
    if p > 0x7FFF:  # targets are used as signed 16-bit byte offsets
        raise ValueError('script too big for 16-bit jump offsets')
    return struct.pack('<%dH' % len(words), *words)


# ---- ARC container ("TSar") ----
ARC_LIMIT = 0x8800  # RAM buffer 0x801b80dc..0x801c08dc, checked at 0x8007a414


def read_arc(data):
    if data[:4] != b'TSar' or data[4:6] != b'\x80\x02' or data[8:16] != bytes(8):
        raise ValueError('not a TSar archive')
    n = struct.unpack_from('<H', data, 6)[0]
    out = []
    for i in range(n):
        o, s = struct.unpack_from('<II', data, 0x10 + 32 * i)
        out.append((data[0x18 + 32 * i:0x30 + 32 * i], data[o:o + s]))
    return out


def build_arc(entries, pre=b'', limit=ARC_LIMIT):
    """pre: bytes placed between the entry table and the first script (the English glyph hook)."""
    head = b'TSar\x80\x02' + struct.pack('<H', len(entries)) + bytes(8)
    pre += bytes(-len(pre) % 4)
    off = len(head) + 32 * len(entries) + len(pre)
    table, blob = b'', b''
    for name, d in entries:
        table += struct.pack('<II', off + len(blob), len(d)) + name
        blob += d + bytes(-len(d) % 4)
    out = head + table + pre + blob
    if len(out) > limit:
        raise ValueError('ARC is %d bytes, game buffer holds %d' % (len(out), limit))
    return out


def selftest(root):
    arcs = sorted(Path(root).glob('*_EV.ARC'))
    assert arcs, 'no ARCs under %s' % root
    nscr = nops = ntext = njmp = 0
    for arc in arcs:
        raw = arc.read_bytes()
        ents = read_arc(raw)
        assert build_arc(ents) == raw, '%s: ARC rebuild differs' % arc
        doubled = []
        for name, d in ents:
            ops = parse(d)                       # raises on unknown op / overrun
            assert build(ops) == d, '%s %s: roundtrip differs' % (arc.name, name)
            nscr += 1; nops += len(ops)
            # double every string, rebuild, reparse: targets must hit the same logical op
            for op in ops:
                if isinstance(op.text, bytes):
                    op.text *= 2; ntext += 1
                elif isinstance(op.text, list):
                    op.text = [t * 2 for t in op.text]; ntext += len(op.text)
            big = build(ops)
            ops2 = parse(big)
            assert len(ops2) == len(ops)
            for a, b in zip(ops, ops2):
                assert (a.code, a.args, a.text, a.targets) == (b.code, b.args, b.text, b.targets)
                njmp += len(a.targets or ())
            doubled.append((name, big))
        try:
            build_arc(doubled)
        except ValueError as e:
            print('  note: %s doubled: %s' % (arc.name, e))
        print('%-14s %3d scripts  %6d bytes  (limit %d, free %d)' %
              (arc.name, len(ents), len(raw), ARC_LIMIT, ARC_LIMIT - len(raw)))
    print('OK: %d scripts, %d ops, %d strings, %d jump targets checked' % (nscr, nops, ntext, njmp))


if __name__ == '__main__':
    root = Path(__file__).resolve().parent.parent / 'work/disc/CHR'
    if sys.argv[1:2] == ['--selftest']:
        selftest(root)
    elif sys.argv[1:2] == ['dis']:
        ents = read_arc(Path(sys.argv[2]).read_bytes())
        for i, (name, d) in enumerate(ents):
            if len(sys.argv) > 3 and i != int(sys.argv[3]):
                continue
            print('== %d %s' % (i, name.split(b'\0')[0].decode()))
            for j, op in enumerate(parse(d)):
                print('%4d %r' % (j, op))
    else:
        print(__doc__)
