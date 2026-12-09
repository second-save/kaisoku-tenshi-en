"""Intro/opening CG text redrawn in English (VIS/OP/*.TA). Starts from the original TIM every run:
  .venv/bin/python tools/gfx_art_intro.py    -> gfx/VIS/OP/<file>/<entry>.png"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import gfx
import numpy as np
from PIL import Image, ImageDraw, ImageFont

R = gfx.R
REG, BOLD = (os.path.join(R, 'fonts', f) for f in ('MPLUS1p-Regular.ttf', 'MPLUS1p-Bold.ttf'))


class Pic:
    def __init__(s, path, idx):
        s.path, s.idx = path, idx
        s.orig = gfx.to_png(gfx.entry(path, idx)[0])
        s.a = np.array(s.orig)
        s.pal = np.array(s.orig.getpalette()[:768], int).reshape(-1, 3)
        s.used = np.unique(s.a)          # snap only to colours the original shows (index 0 may be transparent black)

    def rgb(s):
        return s.pal[s.a]

    def snap(s, c):
        """RGB array (..., 3) -> nearest used palette index."""
        c = np.asarray(c, float)
        d = ((c[..., None, :] - s.pal[s.used]) ** 2).sum(-1)
        return s.used[d.argmin(-1)].astype(np.uint8)

    def mask(s, box, pred, grow=0):
        """Pixels inside box (x0, y0, x1, y1) for which pred(r, g, b) (or a bool array) holds, dilated by grow
        (kept inside box)."""
        x0, y0, x1, y1 = box
        c = s.rgb()
        m = np.zeros(s.a.shape, bool)
        m[y0:y1, x0:x1] = (pred[y0:y1, x0:x1] if isinstance(pred, np.ndarray) else
                           pred(c[y0:y1, x0:x1, 0], c[y0:y1, x0:x1, 1], c[y0:y1, x0:x1, 2]))
        for _ in range(grow):
            g = m.copy()
            g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
            m[y0:y1, x0:x1] = g[y0:y1, x0:x1]
        return m

    def fill_lines(s, m, axis=1):
        """Inpaint m by linear interpolation between the nearest unmasked pixels along rows (axis=1), columns (0)
        or the mean of both (2)."""
        if axis == 2:
            s.a[m] = s.snap((s.interp(m, 0) + s.interp(m, 1))[m] / 2)
        else:
            s.a[m] = s.snap(s.interp(m, axis)[m])

    def interp(s, m, axis):
        c = s.rgb().astype(float)
        if axis == 0:
            c, mm = c.transpose(1, 0, 2), m.T
        else:
            mm = m
        out = c.copy()
        for y in np.nonzero(mm.any(1))[0]:
            row, mr = c[y], mm[y]
            x = 0
            while x < len(mr):
                if not mr[x]:
                    x += 1; continue
                e = x
                while e < len(mr) and mr[e]:
                    e += 1
                L, Rt = (row[x - 1] if x else None), (row[e] if e < len(mr) else None)
                L = Rt if L is None else L
                Rt = L if Rt is None else Rt
                for i in range(x, e):
                    t = (i - x + 1) / (e - x + 1)
                    out[y, i] = L * (1 - t) + Rt * t
                x = e
        return out.transpose(1, 0, 2) if axis == 0 else out

    def fill_grow(s, m, avoid=None):
        """Inpaint m by growing the surrounding indices inwards (each pixel takes its commonest known neighbour);
        pixels in avoid (e.g. a figure in front) are not used as sources."""
        m = m.copy()
        src = ~m if avoid is None else ~m & ~avoid
        H, W = m.shape
        while m.any():
            ys, xs = np.nonzero(m)
            new = []
            for y, x in zip(ys, xs):
                n = [s.a[yy, xx] for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1),
                                                (y - 1, x - 1), (y - 1, x + 1), (y + 1, x - 1), (y + 1, x + 1))
                     if 0 <= yy < H and 0 <= xx < W and src[yy, xx]]
                if n:
                    v, k = np.unique(n, return_counts=True)
                    new.append((y, x, v[k.argmax()]))
            assert new, 'mask with no known border'
            for y, x, v in new:
                s.a[y, x] = v; m[y, x] = False; src[y, x] = True

    def fill_median(s, m, ok, r=6):
        """Inpaint m with the median of the pixels within r that satisfy ok and are not masked (keeps the paper's
        shading without smearing nearby form lines in)."""
        c = s.rgb()
        src = ok & ~m
        H, W = m.shape
        for y, x in zip(*np.nonzero(m)):
            k = r
            while True:
                y0, y1, x0, x1 = max(0, y - k), min(H, y + k + 1), max(0, x - k), min(W, x + k + 1)
                v = c[y0:y1, x0:x1][src[y0:y1, x0:x1]]
                if len(v):
                    break
                k += 2
            s.a[y, x] = s.snap(np.median(v, 0))

    def text(s, txt, xy, size, color, bold=False, aa=False, w=None, h=None, outline=None, ow=1, clip=None,
             grad=None, shear=0.0, anchor='la'):
        """Letter txt with its top-left (or anchor) at xy. aa: drawn at 4x and downscaled, blended, snapped.
        w/h: squeeze/stretch to that box. outline: colour of a ring ow px wide. grad: (top, bottom) fill colours.
        clip: bool mask where drawing is allowed. shear: y offset per x pixel (perspective slant). Returns bbox."""
        k = 4 if aa else 1
        f = ImageFont.truetype(BOLD if bold else REG, size * k)
        l, t, r, b = f.getbbox(txt)
        g = Image.new('L', (r - l, b - t))
        ImageDraw.Draw(g).text((-l, -t), txt, font=f, fill=255)
        tw, th = (w or round(g.width / k)), (h or round(g.height / k))
        g = g.resize((tw, th), Image.LANCZOS if aa else Image.NEAREST)
        al = np.array(g, float) / 255
        if not aa:
            al = (al > 0.5).astype(float)
        x, y = xy
        if anchor[0] == 'm':
            x -= tw // 2
        elif anchor[0] == 'r':
            x -= tw
        pad = ow + 1 + int(abs(shear) * tw) + 1
        A = np.zeros((th + 2 * pad, tw + 2 * pad))
        A[pad:pad + th, pad:pad + tw] = al
        if shear:
            B = np.zeros_like(A)
            for cx in range(A.shape[1]):
                dy = int(round((cx - pad) * shear))
                B[:, cx] = np.roll(A[:, cx], dy)
            A = B
        X0, Y0 = x - pad, y - pad
        H, W = s.a.shape
        c = s.rgb().astype(float)
        out = c.copy()
        touch = np.zeros(s.a.shape, bool)
        if outline is not None:
            core = A > 0.5
            ring = core.copy()
            for _ in range(ow):
                g2 = ring.copy()
                g2[1:] |= ring[:-1]; g2[:-1] |= ring[1:]; g2[:, 1:] |= ring[:, :-1]; g2[:, :-1] |= ring[:, 1:]
                ring = g2
            ring &= ~core
        for yy in range(A.shape[0]):
            for xx in range(A.shape[1]):
                py, px = Y0 + yy, X0 + xx
                if not (0 <= py < H and 0 <= px < W) or (clip is not None and not clip[py, px]):
                    continue
                if outline is not None and ring[yy, xx]:
                    out[py, px] = outline; touch[py, px] = True
                v = A[yy, xx]
                if v > 0.02:
                    col = np.array(color, float)
                    if grad is not None:
                        t = min(1, max(0, (yy - pad) / max(1, th - 1)))
                        col = np.array(grad[0], float) * (1 - t) + np.array(grad[1], float) * t
                    out[py, px] = col * v + out[py, px] * (1 - v); touch[py, px] = True
        s.a[touch] = s.snap(out[touch])
        return (x, y, x + tw, y + th)

    def save(s, path=None, idx=None):
        im = Image.fromarray(s.a, 'P')
        im.putpalette(s.orig.getpalette())
        assert im.size == s.orig.size and im.getpalette() == s.orig.getpalette()
        out = os.path.join(gfx.SRC, path or s.path, f'{s.idx if idx is None else idx:02d}.png')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        im.save(out)
        print(out)


def lum(r, g, b):
    return (r * 3 + g * 6 + b) / 10


def sat(r, g, b):
    return np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)


# 1. "しばらくお待ち下さい。" (white on black, anti-aliased greys)
def please_wait():
    p = Pic('VIS/OP/A_OPCG6.TA', 3)
    bg = p.a[0, 0]
    p.a[55:95, 20:305] = bg
    p.text('Please wait a moment.', (160, 62), 24, (248, 248, 248), aa=True, anchor='ma')
    p.save()


# 2. "とってもおいしい！" (dark-blue felt pen over the sandwich and plate); same image in N_OPCG4 entry 3
def delicious():
    p = Pic('VIS/OP/N_OPCG1.TA', 5)
    blue = lambda r, g, b: (b > r + 30) & (b > g + 30)
    m = p.mask((60, 103, 292, 154), blue, grow=2)
    p.fill_lines(m, axis=2)
    p.text('Sooo delicious!', (63, 108), 30, (32, 40, 150), bold=True, aa=True, h=30,
           outline=(16, 16, 80), ow=1)
    p.save()
    p.save('VIS/OP/N_OPCG4.TA', 3)


# 4. Shop sign "快速天使 / はづき宅配便" (same image in three archives), and the shutter close-up
def shop_sign():
    p = Pic('VIS/OP/A_OPCG2.TA', 0)
    p.fill_lines(p.mask((86, 14, 217, 34), lambda r, g, b: r > g + 25, grow=1) |
                 p.mask((97, 33, 199, 49), lambda r, g, b: lum(r, g, b) < 200, grow=1), axis=2)
    p.text('RAPID ANGEL', (151, 16), 18, (200, 88, 96), bold=True, aa=True, anchor='ma')
    p.text('Hazuki Express', (151, 35), 12, (24, 24, 24), bold=True, aa=True, anchor='ma')
    for path in ('VIS/OP/A_OPCG2.TA', 'VIS/OP/A_OPCG6.TA', 'VIS/OP/N_OPCG3.TA'):
        p.save(path, 0)


def shutter():
    p = Pic('VIS/OP/K_OPCG6.TA', 2)
    # sign, cut off at the top: dark-red title, black subtitle on khaki
    p.fill_lines(p.mask((100, 0, 215, 9), lambda r, g, b: r > g + 30, grow=1) |
                 p.mask((120, 8, 200, 22), lambda r, g, b: lum(r, g, b) < 120, grow=1), axis=2)
    p.text('RAPID ANGEL', (157, -8), 20, (112, 16, 12), bold=True, aa=True, anchor='ma')
    p.text('Hazuki Express', (157, 9), 12, (24, 24, 16), bold=True, aa=True, anchor='ma')
    # "本日の業務は終了致しました。" card behind the bars: white on red strips
    m = p.mask((112, 66, 200, 104), lambda r, g, b: (lum(r, g, b) > 110) & (sat(r, g, b) < 120), grow=1)
    m[100:, 135:190] = False                     # the "close" plate's rim
    p.fill_lines(m, axis=0)
    c = p.rgb()
    red = (c[..., 0] > 70) & (c[..., 1] < 60)
    red[101:, 135:190] = False
    p.text('CLOSED', (156, 67), 17, (240, 240, 240), bold=True, anchor='ma', clip=red)   # bars stay in front
    p.text('TODAY', (156, 90), 15, (240, 240, 240), bold=True, anchor='ma', clip=red)
    p.save()


# 5. Vertical poster "いつもにこにこ 笑顔で接客。" -> SMILE! stacked
def poster():
    p = Pic('VIS/OP/K_OPCG2.TA', 2)
    p.fill_lines(p.mask((21, 18, 40, 105), lambda r, g, b: lum(r, g, b) < 238), axis=2)
    for i, ch in enumerate('SMILE!'):
        p.text(ch, (30, 22 + i * 14), 13, (208, 56, 56) if i % 2 == 0 else (24, 24, 24), bold=True, anchor='ma')
    p.save()


# 6. Station building sign "はづき鉄道" (slanted)
def station():
    p = Pic('VIS/OP/K_OPCG1.TA', 0)
    p.fill_lines(p.mask((48, 86, 93, 102), lambda r, g, b: lum(r, g, b) < 150), axis=1)
    p.text('HAZUKI RAILWAY', (30, 88), 9, (16, 16, 16), bold=True, aa=True, w=64, h=8, shear=0.1)
    p.save()


# 3. Big silver "ぷらいど" -> PRIDE, and the small blue "が〜ん" -> GASP!
def pride():
    p = Pic('VIS/OP/H_OPCG6.TA', 2)
    gray = lambda r, g, b: (abs(r - g) < 24) & (abs(g - b) < 24) & (r > 50)
    dgray = lambda r, g, b: (abs(r - g) < 16) & (abs(g - b) < 16) & (r > 30)     # the shaded strokes of ら and い
    letter = lambda r, g, b: gray(r, g, b) | dgray(r, g, b)
    m = np.zeros(p.a.shape, bool)
    for box, grow in (((0, 0, 92, 96), 2), ((98, 3, 140, 24), 2), ((97, 36, 108, 70), 1),
                      ((108, 40, 142, 58), 1), ((104, 76, 132, 92), 2), ((172, 12, 202, 92), 2),
                      ((206, 12, 242, 72), 2), ((244, 0, 320, 94), 2)):
        m |= p.mask(box, letter, grow)
    c = p.rgb()
    m &= letter(*c.transpose(2, 0, 1)) | (lum(*c.transpose(2, 0, 1)) < 60)   # the letter and its black rim
    m |= p.mask((68, 40, 106, 100), lambda r, g, b: (b > r + 40) & (b > g + 20), grow=1)
    skin = (c[..., 0] > 160) & (c[..., 1] > 110) & (c[..., 0] > c[..., 2] + 40)
    p.fill_grow(m, avoid=skin)
    silver = dict(color=(0, 0, 0), bold=True, aa=True, outline=(0, 0, 0), ow=2, grad=((232, 232, 232), (88, 88, 88)))
    for ch, x, w in (('P', 4, 34), ('R', 40, 34), ('I', 186, 14), ('D', 205, 50), ('E', 262, 50)):
        p.text(ch, (x, 8), 72, h=72, w=w, **silver)
    for i, ch in enumerate('GASP!'):
        p.text(ch, (77 + i * 4, 45 + i * 10), 13, (64, 80, 208), bold=True, aa=True)
    p.save()


# 7. Delivery slip (form lines kept, every Japanese label and handwriting replaced)
def slip():
    p = Pic('VIS/OP/N_OPCG4.TA', 2)
    c = p.rgb()
    L, S = lum(*c.transpose(2, 0, 1)), sat(*c.transpose(2, 0, 1))
    top = L.copy()                               # local paper brightness (the paper is shaded near the hands)
    for dy in range(-4, 5):
        for dx in range(-4, 5):
            top = np.maximum(top, np.roll(L, (dy, dx), (0, 1)))
    paper = (L >= top - 16) & (S < 16)
    m = np.zeros(p.a.shape, bool)
    # inside the frame: x 102-103 / 113-114 / 221 and y 35 / 79-80 / 125 are the form's lines
    for box in ((106, 8, 221, 21), (104, 21, 222, 34), (104, 37, 113, 79), (115, 37, 219, 79),
                (104, 82, 113, 124), (115, 82, 219, 124), (100, 127, 227, 160)):
        m |= p.mask(box, ~paper, grow=1)
    m[35:126, 212:] &= ~(c[35:126, 212:, 0] > c[35:126, 212:, 1] + 40)   # the right hand over the frame
    m[82:102, 215:] = False                                                # and its outline
    p.fill_median(m, paper)
    p.a[150, 172:218] = np.array(p.orig)[150, 180]   # the signature line (the stamp sat on it; starts after the text)
    green, pen, red = (56, 96, 72), (56, 56, 56), (200, 72, 72)
    t = dict(aa=True, bold=True)
    p.text('RAPID ANGEL  Hazuki Express', (114, 10), 8, green, w=104, **t)
    p.text('DELIVERY SLIP', (164, 23), 9, green, anchor='ma', **t)
    for i, ch in enumerate('TO'):
        p.text(ch, (108, 48 + i * 10), 8, green, anchor='ma', **t)
    for i, ch in enumerate('FROM'):
        p.text(ch, (108, 84 + i * 9), 8, green, anchor='ma', **t)
    p.text('Hazuki Seiki,', (119, 42), 9, pen, aa=True)
    p.text('Lake Daikatsu Plant', (119, 57), 9, pen, aa=True)
    p.text('Hazuki Railway', (119, 88), 9, pen, aa=True)
    p.text('R&D', (119, 103), 9, pen, aa=True)
    p.text('Contents:', (105, 129), 8, green, **t)
    p.text('IMPORTANT DOCUMENTS', (105, 139), 8, red, **t)
    p.text('handle with care', (105, 150), 8, red, **t)
    p.save()


if __name__ == '__main__':
    please_wait()
    delicious()
    pride()
    shop_sign()
    shutter()
    poster()
    station()
    slip()
