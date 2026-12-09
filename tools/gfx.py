"""Graphics text: TIMs inside TSar (.TA) archives, RUNL-compressed or plain.
  python3 tools/gfx.py export ETC/TITLE.TA 1     -> gfx/ETC/TITLE.TA/01.png (indexed, palette = CLUT 0) to edit
  python3 tools/gfx.py selftest
Edited PNGs under gfx/<disc path>/<entry>.png (same size, palette indices) are put back by build.py (apply())."""
import glob, os, struct, sys
sys.path.insert(0, os.path.dirname(__file__))
import tim, tadump
from PIL import Image

R = os.path.join(os.path.dirname(__file__), '..')
SRC = os.path.join(R, 'gfx')


def runl(d):
    """Inverse of tadump.unrunl: runs of 2-129 equal bytes -> 0x80+n-2, byte; else literals of up to 128."""
    out, i, lit = bytearray(b'RUNL' + bytes(4) + struct.pack('<I', len(d))), 0, bytearray()

    def flush():
        while lit:
            k = lit[:128]; out.append(len(k) - 1); out.extend(k); del lit[:128]
    while i < len(d):
        n = 1
        while i + n < len(d) and d[i + n] == d[i] and n < 129:
            n += 1
        if n >= 3 or (n == 2 and not lit):
            flush(); out += bytes([0x80 + n - 2, d[i]]); i += n
        else:
            lit.append(d[i]); i += 1
    flush()
    return bytes(out)


def ta_build(orig, repl):
    """Rebuild a TSar archive with some entries replaced ({index: bytes}); entries 4-byte aligned like the original."""
    n = struct.unpack_from('<H', orig, 6)[0]
    hdr = bytearray(orig[:16 + 32 * n])
    o = struct.unpack_from('<I', orig, 16)[0]
    body = bytearray(orig[len(hdr):o])
    for i, (name, d) in enumerate(tadump.ta_entries(orig)):
        d = repl.get(i, d)
        struct.pack_into('<II', hdr, 16 + 32 * i, o, len(d))
        pad = (-len(d)) % 4
        body += d + bytes(pad); o += len(d) + pad
    return bytes(hdr + body)


def entry(path, idx):
    b = open(os.path.join(R, 'work/disc', path), 'rb').read()
    d = list(tadump.ta_entries(b))[idx][1] if b[:4] == b'TSar' else b
    return (tadump.unrunl(d), True) if d[:4] == b'RUNL' else (d, False)


def to_png(t):
    """TIM (4/8-bit) -> indexed PIL image with CLUT 0 as palette."""
    mode, clut, (x, y, w, h), pix = tim.parse(t)
    bpp = (4, 8)[mode & 1]
    W = w * 16 // bpp
    idx = bytes((pix[(yy * w * 2) + xx // 2] >> (4 * (xx & 1)) & 15) if bpp == 4 else pix[yy * w * 2 + xx]
                for yy in range(h) for xx in range(W))
    im = Image.frombytes('P', (W, h), idx)
    pal = []
    for i in range(min(clut[2], 256)):
        c = struct.unpack_from('<H', clut[4], 2 * i)[0]
        pal += [(c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3]
    im.putpalette(pal)
    return im


def from_png(t, im):
    """Put an indexed image's pixels back into TIM t (same size)."""
    mode, clut, (x, y, w, h), pix = tim.parse(t)
    bpp = (4, 8)[mode & 1]
    W = w * 16 // bpp
    assert im.mode == 'P' and im.size == (W, h), (im.mode, im.size, (W, h))
    px = im.tobytes()
    if bpp == 4:
        assert max(px) < 16
        new = bytes(px[i] | px[i + 1] << 4 for i in range(0, len(px), 2))
    else:
        new = px
    off = len(t) - len(pix)
    return t[:off] + new


def apply(write):
    """For every edited PNG under gfx/: rebuild its archive and call write(disc_path, bytes)."""
    by_file = {}
    for p in sorted(glob.glob(f'{SRC}/**/*.png', recursive=True)):
        rel = os.path.relpath(p, SRC)
        path, idx = os.path.dirname(rel), int(os.path.basename(rel)[:2])
        by_file.setdefault(path, {})[idx] = p
    for path, items in by_file.items():
        orig = open(os.path.join(R, 'work/disc', path), 'rb').read()
        repl = {}
        for idx, p in items.items():
            t, packed = entry(path, idx)
            t = from_png(t, Image.open(p))
            repl[idx] = runl(t) if packed else t
        write(path, ta_build(orig, repl) if orig[:4] == b'TSar' else repl[0])


def selftest():
    for d in (b'', b'a', b'aa', b'aaa', b'ab' * 300, b'\0' * 1000 + b'xyz', os.urandom(500)):
        assert tadump.unrunl(runl(d)) == d
    b = open(os.path.join(R, 'work/disc/ETC/TITLE.TA'), 'rb').read()
    assert ta_build(b, {}) == b
    t, _ = entry('ETC/TITLE.TA', 1)
    assert from_png(t, to_png(t)) == t
    print('ok')


if __name__ == '__main__':
    if sys.argv[1] == 'selftest':
        selftest()
    elif sys.argv[1] == 'export':
        path, idx = sys.argv[2], int(sys.argv[3])
        out = os.path.join(SRC, path, f'{idx:02d}.png')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        to_png(entry(path, idx)[0]).save(out)
        print(out)
