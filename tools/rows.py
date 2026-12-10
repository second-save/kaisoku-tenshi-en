"""Rows a text window accumulates between resets (op 0E, op 13 n!=0, op 14), as the engine counts them:
21 cells per line, cell 0D 0A = new line. Glyphs go to VRAM by row, so too many rows overwrite other textures.
  python3 -X utf8 tools/rows.py            worst windows of the original and of the current text/script.tsv"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import scr, extract

CELLS = 21


def text_rows(b, col=0):
    """(new lines started, end column) for bytes b starting at column col."""
    rows = 0
    for i in range(0, len(b), 2):
        if b[i] == 0x0D:
            rows += 1; col = 0; continue
        if col == CELLS:
            rows += 1; col = 0
        col += 1
    return rows, col


def windows(ops):
    """Yield (op index of window start, rows used) for each window."""
    start, rows, col = 0, 1, 0
    for o, op in enumerate(ops):
        if op.code in (0x0E, 0x14, 0x07) or (op.code == 0x13 and op.args[0]):   # 07: a name label starts a fresh window (2A, a picture change, does not)
            yield start, rows
            start, rows, col = o, 1, 0
        elif op.code == 0x02:
            r, col = text_rows(op.text, col); rows += r
        elif op.code == 0x15:
            rows += 1; col = 0
    yield start, rows


def worst(get_ops):
    out = []
    for a in extract.ARCS:
        for e, (name, data) in enumerate(scr.read_arc(open(f'{extract.R}/work/disc/CHR/{a}_EV.ARC', 'rb').read())):
            for s, r in windows(get_ops(a, e, data)):
                out.append((r, f'{a}:{e}:{s}'))
    return sorted(out)[-8:]


if __name__ == '__main__':
    print('original:', worst(lambda a, e, d: scr.parse(d)))
