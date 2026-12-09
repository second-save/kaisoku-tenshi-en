"""PS1 TIM <-> PNG. tim.py FILE.tim OUT.png [CLUT_INDEX]: decode (4/8/16-bit; 4/8-bit with their own CLUT).
tim.py sheet DIR OUT.png [THUMB]: every decodable TIM (*.bin from unpack_all) under DIR as a labelled contact sheet."""
import os, struct, sys
from PIL import Image, ImageDraw


def parse(b):
    assert b[:4] == b'\x10\0\0\0'
    flags = struct.unpack_from('<I', b, 4)[0]
    o, clut = 8, None
    if flags & 8:
        ln, cx, cy, cw, ch = struct.unpack_from('<IHHHH', b, o)
        clut = (cx, cy, cw, ch, b[o + 12:o + ln]); o += ln
    ln, x, y, w, h = struct.unpack_from('<IHHHH', b, o)
    return flags & 7, clut, (x, y, w, h), b[o + 12:o + ln]


def rgb(c):
    return ((c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3, 0 if c == 0 else 255)


def decode(b, ci=0):
    mode, clut, (x, y, w, h), pix = parse(b)
    bpp = (4, 8, 16, 24)[mode & 3]
    W = w * 16 // bpp
    im = Image.new('RGBA', (W, h))
    px = im.load()
    pal = None
    if clut and bpp < 16:
        cw = clut[2]
        n = 16 if bpp == 4 else 256
        raw = clut[4][ci * cw * 2:]
        n = min(n, cw, len(raw) // 2)  # some 8-bpp TIMs carry a short CLUT (64 colours)
        pal = [rgb(struct.unpack_from('<H', raw, 2 * i)[0]) for i in range(n)]
        pal += [(0, 0, 0, 255)] * (256 - n)
    for yy in range(h):
        row = pix[yy * w * 2:(yy + 1) * w * 2]
        for xx in range(W):
            if bpp == 4:
                v = row[xx // 2] >> (4 * (xx & 1)) & 15
                px[xx, yy] = pal[v] if pal else (v * 17, v * 17, v * 17, 255)
            elif bpp == 8:
                v = row[xx]
                px[xx, yy] = pal[v] if pal else (v, v, v, 255)
            else:
                px[xx, yy] = rgb(struct.unpack_from('<H', row, 2 * xx)[0])
    return im


def sheet(root, out, thumb=96):
    items = []
    for r, _, fs in sorted(os.walk(root)):
        for f in sorted(fs):
            p = os.path.join(r, f)
            b = open(p, 'rb').read()
            if b[:4] != b'\x10\0\0\0':
                continue
            try:
                im = decode(b)
            except Exception:
                continue
            items.append((os.path.relpath(p, root), im))
    cols = 8
    cell = (thumb * 2, thumb + 12)
    rows = (len(items) + cols - 1) // cols
    S = Image.new('RGB', (cols * cell[0], max(1, rows) * cell[1]), (40, 40, 40))
    d = ImageDraw.Draw(S)
    for i, (name, im) in enumerate(items):
        im = im.copy(); im.thumbnail((cell[0] - 4, thumb))
        x, y = (i % cols) * cell[0], (i // cols) * cell[1]
        S.paste(im, (x + 2, y + 12), im)
        d.text((x + 2, y), name.replace('.BIN', '').replace('/', ' ')[:30], fill=(255, 255, 0))
    S.save(out)
    return len(items)


if __name__ == '__main__':
    if sys.argv[1] == 'sheet':
        print(sheet(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 96))
    else:
        decode(open(sys.argv[1], 'rb').read(), int(sys.argv[3]) if len(sys.argv) > 3 else 0).save(sys.argv[2])
