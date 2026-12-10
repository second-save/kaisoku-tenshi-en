"""English text -> script bytes. Two ASCII letters per 2-byte cell; a line break is the cell 0D 0A.
Words are wrapped here so the engine's per-cell auto-wrap (struct+0x2a) never splits a word.
A literal \\n in the TSV forces a break. '…' becomes 0x7F (ellipsis glyph in font6)."""

CELLS = {'scene': 21, 'stage': 16, 'choice': 16}   # cells per line (marker builds: 42 / 32 letters)
LINE_CELLS = 21
LINES = 2            # rows per message: the original never exceeds 2, and longer ones broke the game flow
MAP = {'…': '\x7f', '’': "'", '‘': "'", '“': '"', '”': '"', '—': '-', '–': '-', '　': ' '}


def lines(s, width=None):
    width = width or 2 * LINE_CELLS
    out = []
    for para in s.split('\\n'):
        cur, start = '', len(out)
        for word in para.split(' '):
            if not cur:
                cur = word
            elif len(cur) + 1 + len(word) <= width:
                cur += ' ' + word
            else:
                out.append(cur); cur = word
        if len(out) > start and ' ' not in cur and ' ' in out[-1] \
                and len(cur) + 1 + len(out[-1].rsplit(' ', 1)[1]) <= width:
            head, last = out[-1].rsplit(' ', 1)   # no one-word last line: bring the previous word down with it
            out[-1], cur = head, last + ' ' + cur
        out.append(cur)
    return out


def encode(s, kind='text', box='scene'):
    s = ''.join(MAP.get(c, c) for c in s)
    bad = [c for c in s if not ' ' <= c <= '\x7f']
    if bad:
        raise ValueError(f'non-ASCII in English text: {bad!r} in {s!r}')
    cells = CELLS.get(box, LINE_CELLS)
    ls = lines(s, 2 * cells)
    short = lines(s, 2 * cells - 2)   # avoid exactly-full rows: they lean on the engine's auto-wrap (space dropped)
    if len(short) <= len(ls):
        ls = short
    out = b''
    for i, l in enumerate(ls):
        b = l.encode('ascii')
        if len(b) % 2:
            b += b' '
        out += b
        # a full line wraps by itself (engine: col == max -> new line); an explicit 0D 0A there would add a blank line
        if i < len(ls) - 1 and len(b) < 2 * cells:
            out += b'\r\n'
    return out


def check(s, box='scene'):
    """Problems for the lint: line too long, too many lines."""
    w = 2 * CELLS.get(box, LINE_CELLS)
    ls = lines(''.join(MAP.get(c, c) for c in s), w)
    errs = [f'line {i + 1} is {len(l)} > {w} letters' for i, l in enumerate(ls) if len(l) > w]
    n = 1 if box == 'choice' else LINES
    if len(ls) > n:
        errs.append(f'{len(ls)} lines > {n} ({box} box, {w} letters per line)')
    return errs


if __name__ == '__main__':
    assert encode('Hi there') == b'Hi there'
    assert encode('Hey') == b'Hey '
    assert encode('ab\\ncd') == b'ab\r\ncd'
    assert encode('a' * 41 + ' b') == b'a' * 41 + b' b '
    assert encode('a' * 40 + ' bb') == b'a' * 40 + b'\r\nbb'
    assert lines('aaa bbb ccc', 8) == ['aaa', 'bbb ccc'] and lines('aa\\nbb cc', 5) == ['aa', 'bb cc']
    assert encode('a' * 30 + ' bb', box='stage') == b'a' * 30 + b'\r\nbb'
    assert check('a ' * 40, 'stage') and not check('a ' * 30, 'stage')
    print('ok')
