"""In-stage background textures (signs, slogans, curtains) in English. Rerun: .venv/bin/python tools/gfx_art_stages.py"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
import gfx

FONT = os.path.join(gfx.R, 'fonts/MPLUS1p-Bold.ttf')


def text_mask(lines, size, w, h, gap=1, scale=1):
    """Centred lines of non-AA MPLUS Bold (scale>1: drawn big, returned as float coverage at 1x)."""
    f = ImageFont.truetype(FONT, size * scale)
    m = Image.new('L', (w * scale, h * scale))
    d = ImageDraw.Draw(m)
    d.fontmode = '1' if scale == 1 else 'L'
    boxes = [d.textbbox((0, 0), s, font=f) for s in lines]
    hs = [b[3] - b[1] for b in boxes]
    lh = max(hs)
    y = (h * scale - (lh * len(lines) + gap * scale * (len(lines) - 1))) // 2
    for s, b in zip(lines, boxes):
        d.text(((w * scale - (b[2] - b[0])) // 2 - b[0], y - b[1] + lh - (b[3] - b[1])), s, font=f, fill=255)
        y += lh + gap * scale
    if scale > 1:
        m = m.resize((w, h), Image.BOX)
    return np.asarray(m, float) / 255


def caps(lines, cap, w, h, gap=1, track=1, space=None, thr=0.4, sizes=None):
    """Tiny capitals: each glyph drawn big in MPLUS Bold, shrunk to `cap` px tall and thresholded, then laid
    out with `track` px between letters (non-AA MPLUS is unreadable below ~10 px). Lines centred in w x h.
    sizes: per-line cap heights (default all `cap`)."""
    B = 160
    f = ImageFont.truetype(FONT, B)
    hb = f.getbbox('H')
    top, base = hb[1], hb[3]
    space = space if space is not None else max(2, cap * 3 // 5)
    sizes = sizes or [cap] * len(lines)
    rows = []
    for s, c in zip(lines, sizes):
        k = c / (base - top)
        glyphs = []
        for ch in s:
            if ch == ' ':
                glyphs.append(np.zeros((c, space), bool)); continue
            g = Image.new('L', (B * 2, B * 2))
            ImageDraw.Draw(g).text((B // 2, 0), ch, font=f, fill=255)
            x0, _, x1, _ = g.getbbox()
            g = g.crop((x0, top, x1, base))
            g = g.resize((max(1, round((x1 - x0) * k)), c), Image.BOX)
            glyphs.append(np.asarray(g) / 255 > thr)
        row = glyphs[0]
        for g in glyphs[1:]:
            row = np.hstack([row, np.zeros((c, track), bool), g])
        rows.append(row)
    m = np.zeros((h, w))
    y = (h - sum(sizes) - gap * (len(rows) - 1)) // 2
    for r in rows:
        assert r.shape[1] <= w and y + r.shape[0] <= h and y >= 0, (r.shape, w, h)
        x = (w - r.shape[1]) // 2
        m[y:y + r.shape[0], x:x + r.shape[1]] = r
        y += r.shape[0] + gap
    return m


def diffuse(rgb, hole, n=200):
    """Fill hole pixels from their neighbours (keeps gradients of the surrounding fill)."""
    rgb = rgb.copy()
    rgb[hole] = rgb[~hole].mean(0)
    for _ in range(n):
        p = np.pad(rgb, ((1, 1), (1, 1), (0, 0)), mode='edge')
        avg = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4
        rgb[hole] = avg[hole]
    return rgb


class Photo:
    """8-bit photo texture: edit in RGB, snap back to the colours the image already uses."""
    def __init__(self, im):
        self.im = im
        pal = np.array(im.getpalette()[:768], float).reshape(-1, 3)
        self.used = sorted(set(im.tobytes()))
        self.pal = pal
        self.idx = np.asarray(im).copy()
        self.rgb = pal[self.idx]

    def band(self, x0, x1, ytop, slope, h):
        """Parallelogram: columns x0..x1-1, rows ytop+slope*(x-x0) .. +h. Returns (ys, xs) per canvas (v, u)."""
        u = np.arange(x1 - x0)
        v = np.arange(h)
        xs = np.broadcast_to(x0 + u, (h, len(u)))
        ys = np.rint(ytop + slope * u)[None, :].astype(int) + v[:, None]
        return ys, xs

    def erase(self, ys, xs, thresh):
        """Pixels darker than thresh inside the band (grown by 1) are ink: repaint them from the paper."""
        y0, y1, x0, x1 = ys.min() - 1, ys.max() + 2, xs.min() - 1, xs.max() + 2
        sub = self.rgb[y0:y1, x0:x1]
        inband = np.zeros(sub.shape[:2], bool)
        inband[ys - y0, xs - x0] = True
        ink = (sub.mean(2) < thresh) & inband
        g = ink.copy()
        g[1:] |= ink[:-1]; g[:-1] |= ink[1:]; g[:, 1:] |= ink[:, :-1]; g[:, :-1] |= ink[:, 1:]
        g &= inband
        inkcol = sub[ink]
        col = inkcol[inkcol.mean(1) <= np.percentile(inkcol.mean(1), 30)].mean(0)
        self.rgb[y0:y1, x0:x1] = diffuse(sub, g)
        return col

    def draw(self, ys, xs, m, col):
        """Ink m > 0.5 into the band; each glyph moves as a block (a per-column shear breaks 5-px letters)."""
        ys = ys.copy()
        ink = m > 0.5
        rows = ink.any(1)
        y = 0
        while y < len(rows):  # each text line
            if not rows[y]:
                y += 1; continue
            y1 = y
            while y1 < len(rows) and rows[y1]:
                y1 += 1
            cols = ink[y:y1].any(0)
            x = 0
            while x < len(cols):  # each glyph (run of inked columns)
                if not cols[x]:
                    x += 1; continue
                x1 = x
                while x1 < len(cols) and cols[x1]:
                    x1 += 1
                ys[y:y1, x:x1] = ys[y:y1, (x + x1) // 2][:, None]
                x = x1
            y = y1
        self.rgb[ys[ink], xs[ink]] = col

    def save(self, path, region):
        """Snap only the edited region back to the palette (pixels elsewhere stay byte-identical)."""
        x0, y0, x1, y1 = region
        cand = self.pal[self.used]
        sub = self.rgb[y0:y1, x0:x1]
        d = ((sub[:, :, None, :] - cand[None, None]) ** 2).sum(3)
        new = np.array(self.used)[d.argmin(2)]
        orig = self.idx[y0:y1, x0:x1]
        same = np.abs(self.pal[orig] - sub).sum(2) < 1  # untouched pixels keep their own index
        self.idx[y0:y1, x0:x1] = np.where(same, orig, new)
        out = Image.fromarray(self.idx.astype(np.uint8), 'P')
        out.putpalette(self.im.getpalette())
        save(out, path)


def save(out, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.save(path)
    print(path)


def export(path, idx):
    return gfx.to_png(gfx.entry(path, idx)[0])


def out(path, idx):
    return os.path.join(gfx.SRC, path, f'{idx:02d}.png')


def indexed_sign(a, box, ink, fill, lines, cap, gap=2):
    """4-bit sign with a flat fill: ink index -> fill, then capitals in the ink index."""
    x0, y0, x1, y1 = box
    sub = a[y0:y1, x0:x1]
    sub[sub == ink] = fill
    sub[caps(lines, cap, x1 - x0, y1 - y0, gap) > 0] = ink


def column_fill(a, box, inks, keep=None):
    """Repaint ink pixels from the nearest non-ink pixel in the same column (curtain stripes run down).
    keep: mask of pixels in box that must not change."""
    x0, y0, x1, y1 = box
    sub = a[y0:y1, x0:x1]
    hole = np.isin(sub, inks) & (True if keep is None else ~keep)
    src = sub.copy()
    for x in range(x1 - x0):
        good = np.nonzero(~hole[:, x])[0]
        for y in np.nonzero(hole[:, x])[0]:
            sub[y, x] = src[good[np.abs(good - y).argmin()], x]


def save_idx(a, im, path):
    o = Image.fromarray(a.astype(np.uint8), 'P')
    o.putpalette(im.getpalette())
    save(o, path)


def bunker():
    p = 'A00/AREA00G1.TIM'
    ph = Photo(export(p, 0))
    ys, xs = ph.band(312, 360, 134, -0.19, 20)
    col = ph.erase(ys, xs, 145)
    m = np.zeros(ys.shape)
    ph.draw(ys, xs, caps(['HAZUKI', 'RAILWAY', 'R&D LAB'], 5, xs.shape[1], 20, 1, sizes=[5, 5, 7]), col)
    ph.save(out(p, 0), (305, 118, 365, 178))


def office():
    p = 'A00/AREA00B.TA'
    ph = Photo(export(p, 1))
    for x0, x1, yt, s, h, th, lines, size in [
            (311, 377, 78, 0, 9, 140, ['Wing it'], 10),
            (312, 377, 97, 0, 8, 140, ['Play it by ear!'], 9),
            (411, 462, 73, -0.31, 12, 140, ['EAT OR BE', 'EATEN!'], 5),
            (411, 462, 92, -0.12, 11, 115, ['STEALTH', 'OPS...'], 5)]:
        ys, xs = ph.band(x0, x1, yt, s, h)
        col = ph.erase(ys, xs, th)
        m = text_mask(lines, size, x1 - x0, h, 0) if size > 5 else caps(lines, size, x1 - x0, h)
        ph.draw(ys, xs, m, col)
    ph.save(out(p, 1), (305, 50, 470, 110))


def statues():
    lines = ['ROUGH', "'EM", 'UP!']
    for p, i, boxes in [('A11/AREA11B.TA', 2, [(162, 5, 191, 26)]),
                        ('A13/AREA13A.TA', 1, [(65, 32, 94, 53), (162, 5, 191, 26)])]:
        im = export(p, i)
        a = np.asarray(im).copy()
        for b in boxes:
            indexed_sign(a, b, 15, 5, lines, 5)
        save_idx(a, im, out(p, i))


def teahouse():
    p = 'A03/AREA03A.TA'
    im = export(p, 1)
    a = np.asarray(im).copy()
    ink = list(range(8, 16))  # CLUT 0 draws 8-15 as the same dark blue: all of it is lettering on the cloth
    for yb in (96, 222):
        for x in (9, 105):
            # TEA right-aligned, HOU centred, SE left-aligned: reads as one word across the panel splits
            for (p0, p1), s, al in zip([(x, x + 26), (x + 26, x + 53), (x + 53, x + 82)], ['TEA', 'HOU', 'SE'], 'rcl'):
                column_fill(a, (p0, yb, p1, yb + 26), ink)
                m = caps([s], 9, p1 - p0 - 2, 19)
                used = np.nonzero(m.any(0))[0]
                m = np.roll(m, {'r': m.shape[1] - 1 - used.max(), 'c': 0, 'l': -used.min()}[al], 1)
                a[yb + 3:yb + 22, p0 + 1:p1 - 1][m > 0] = 9
    for x in range(0, 128, 32):  # dango flags: interior only (8/9 only; c-f are the pole/outline)
        box = (x + 4, 135, x + 27, 178)
        sub = a[135:178, x + 4:x + 27]
        keep = np.zeros(sub.shape, bool)
        for r in range(sub.shape[0]):
            c = np.nonzero(sub[r] >= 12)[0]
            keep[r, :c.max() + 1] = True
        column_fill(a, box, [8, 9], keep)
        for k, ch in enumerate('DANGO'):
            y = 136 + 8 * k
            row = sub[y + 3 - 135]
            lo = np.nonzero(row >= 12)[0].max() + 1
            hi = lo + np.nonzero(row[lo:] == 0)[0][0]
            m = caps([ch], 7, 9, 7)
            cx = x + 4 + (lo + hi) // 2 - 4
            a[y:y + 7, cx:cx + 9][m > 0] = 9
    save_idx(a, im, out(p, 1))


if __name__ == '__main__':
    bunker(); office(); statues(); teahouse()
