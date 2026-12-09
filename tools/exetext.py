"""EXE strings (memory card messages, item pickups...). Drawn with the BIOS 16-px font, so English is
written with full-width Shift-JIS letters, same byte length or shorter (NUL-padded) in place.
Table: text/exe.tsv (addr, jp, en). Empty until the EXE pass."""
import csv, os

R = os.path.join(os.path.dirname(__file__), '..')
TSV = f'{R}/text/exe.tsv'
EXE_BASE = 0x80010000 - 0x800


def fullwidth(s):
    out = ''
    for c in s:
        if c == ' ':
            out += '　'
        elif '!' <= c <= '~':
            out += chr(ord(c) + 0xFEE0)
        else:
            out += c
    return out.encode('cp932')


def patch(exe, mark=False):
    if not os.path.exists(TSV):
        return
    with open(TSV, encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE):
            if not r['en']:
                continue
            off = int(r['addr'], 16) - EXE_BASE
            jp = r['jp'].encode('cp932')
            assert exe[off:off + len(jp)] == jp, r['addr']
            end = off + len(jp)
            while exe[end] == 0:   # NUL padding up to the next string
                end += 1
            slot = end - off - 1   # keep one NUL terminator
            en = fullwidth(r['en'])
            if len(en) > slot:
                raise SystemExit(f"{r['addr']}: English {len(en)} bytes > slot {slot}")
            exe[off:off + slot] = en + bytes(slot - len(en))
