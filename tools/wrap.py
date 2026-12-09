"""English text -> script bytes. Two ASCII letters per 2-byte cell; a line break is the cell 0D 0A.
Words are wrapped here so the engine's per-cell auto-wrap (struct+0x2a) never splits a word.
A literal \\n in the TSV forces a break. '…' becomes 0x7F (ellipsis glyph in font6)."""

LINE_CELLS = 21      # cells per line in the scene box (marker build: 42 letters, engine wraps after 21 cells)
LINES = 3            # lines per box
MAP = {'…': '\x7f', '’': "'", '‘': "'", '“': '"', '”': '"', '—': '-', '–': '-', '　': ' '}


def lines(s, width=None):
    width = width or 2 * LINE_CELLS
    out = []
    for para in s.split('\\n'):
        cur = ''
        for word in para.split(' '):
            if not cur:
                cur = word
            elif len(cur) + 1 + len(word) <= width:
                cur += ' ' + word
            else:
                out.append(cur); cur = word
        out.append(cur)
    return out


def encode(s, kind='text'):
    s = ''.join(MAP.get(c, c) for c in s)
    bad = [c for c in s if not ' ' <= c <= '\x7f']
    if bad:
        raise ValueError(f'non-ASCII in English text: {bad!r} in {s!r}')
    ls = lines(s)
    out = b''
    for i, l in enumerate(ls):
        b = l.encode('ascii')
        if len(b) % 2:
            b += b' '
        out += b
        # a full line wraps by itself (engine: col == max -> new line); an explicit 0D 0A there would add a blank line
        if i < len(ls) - 1 and len(b) < 2 * LINE_CELLS:
            out += b'\r\n'
    return out


def check(s):
    """Problems for the lint: line too long, too many lines."""
    ls = lines(''.join(MAP.get(c, c) for c in s))
    errs = [f'line {i + 1} is {len(l)} > {2 * LINE_CELLS} letters' for i, l in enumerate(ls) if len(l) > 2 * LINE_CELLS]
    if len(ls) > LINES:
        errs.append(f'{len(ls)} lines > {LINES}')
    return errs


if __name__ == '__main__':
    assert encode('Hi there') == b'Hi there'
    assert encode('Hey') == b'Hey '
    assert encode('ab\\ncd') == b'ab\r\ncd'
    assert encode('a' * 41 + ' b') == b'a' * 41 + b' b '
    assert encode('a' * 40 + ' bb') == b'a' * 40 + b'\r\nbb'
    print('ok')
