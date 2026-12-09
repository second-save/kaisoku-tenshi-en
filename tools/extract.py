"""Extract every event-script string to text/script.tsv (id, kind, jp, en), keeping existing English.
id = ARC:entry:op[:item]; kind = text (op 02), label (op 07), name (op 1D), choice (op 14 item).
Usage: python3 -X utf8 tools/extract.py"""
import csv, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import scr

R = os.path.join(os.path.dirname(__file__), '..')
ARCS = ['NATU', 'AYA', 'HARU', 'KARI', 'YAT']
KIND = {0x02: 'text', 0x07: 'label', 0x1D: 'name', 0x29: 'text'}
OUT = os.path.join(R, 'text/script.tsv')


def units(ops):
    """(first op index, op count, kind, item) per translation unit. A run of consecutive 02 ops is one
    paragraph split arbitrarily (even mid-word): one unit, English goes in the first op, the rest are emptied."""
    o = 0
    while o < len(ops):
        op = ops[o]
        if op.code == 0x14:
            for k in range(len(op.text)):
                yield o, 1, 'choice', k
        elif op.code == 0x02:
            n = 1
            while o + n < len(ops) and ops[o + n].code == 0x02:
                n += 1
            yield o, n, 'text', None
            o += n
            continue
        elif op.code in KIND:
            yield o, 1, KIND[op.code], None
        o += 1


def uid(a, e, o, k):
    return f'{a}:{e}:{o}' + ('' if k is None else f':{k}')


def rows():
    for a in ARCS:
        for e, (name, data) in enumerate(scr.read_arc(open(f'{R}/work/disc/CHR/{a}_EV.ARC', 'rb').read())):
            ops = scr.parse(data)
            for o, n, kind, k in units(ops):
                jp = ops[o].text[k] if k is not None else b''.join(op.text for op in ops[o:o + n])
                yield uid(a, e, o, k), kind, jp.decode('cp932')


def load(path=OUT):
    with open(path, encoding='utf-8', newline='') as f:
        return {r['id']: r for r in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE)}


if __name__ == '__main__':
    old = load() if os.path.exists(OUT) else {}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    n = 0
    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        f.write('id\tkind\tjp\ten\n')
        for i, k, jp in rows():
            f.write(f"{i}\t{k}\t{jp}\t{old.get(i, {}).get('en', '')}\n"); n += 1
    print(n, 'strings ->', OUT)
