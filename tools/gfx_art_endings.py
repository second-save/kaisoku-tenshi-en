"""Ending illustrations (VIS/ED/*.TA): the crepe shop's signs, the wreath ribbons and the big 祝, in English.
Every image is rebuilt from the original TIM (rerunnable): the Japanese pixels are found by colour inside a box,
filled by diffusion from the surrounding pixels, then English is lettered and snapped to the image's own palette.
  .venv/bin/python tools/gfx_art_endings.py   -> gfx/VIS/ED/<file>/<entry>.png"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
import gfx

FONT = {False: os.path.join(gfx.R, 'fonts/MPLUS1p-Regular.ttf'), True: os.path.join(gfx.R, 'fonts/MPLUS1p-Bold.ttf')}
N8 = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


def shift(m, dy, dx):
    """m moved by (dy, dx), zero-filled (np.roll would wrap the far edge in)."""
    out = np.zeros_like(m)
    H, W = m.shape[:2]
    out[max(0, dy):H + min(0, dy), max(0, dx):W + min(0, dx)] = m[max(0, -dy):H - max(0, dy), max(0, -dx):W - max(0, dx)]
    return out


def lum(c):
    return c @ np.array([.299, .587, .114])


class Art:
    def __init__(self, path, idx):
        im = gfx.to_png(gfx.entry(path, idx)[0])
        self.pal_raw = im.getpalette()
        self.pal = np.array(self.pal_raw, float).reshape(-1, 3)
        self.idx = np.array(im)
        used = sorted(set(np.unique(self.idx)) - {0})  # index 0 = PS1 transparent black; other unused slots are padding
        self.cand, self.cpal = np.array(used), self.pal[used]
        self.H, self.W = self.idx.shape
        self.ink = None

    def rgb(self):
        return self.pal[self.idx]

    def snap(self, c):
        d = ((c[:, None, :] - self.cpal[None]) ** 2).sum(-1)
        return self.cand[d.argmin(1)]

    def boxmask(self, box):
        x, y, w, h = box
        m = np.zeros((self.H, self.W), bool)
        m[max(0, y):y + h, max(0, x):x + w] = True
        return m

    def erase(self, box, pred, grow=0):
        """Pixels in box matching pred(rgb) are the lettering: refill them from their non-lettering neighbours."""
        rgb = self.rgb()
        inbox = self.boxmask(box)
        m = inbox & pred(rgb)
        px = rgb[m]
        self.ink = np.median(px[lum(px) <= np.percentile(lum(px), 30)], 0)  # the stroke cores, not their edges
        for _ in range(grow):
            g = m.copy()
            for dy, dx in N8:
                g |= shift(m, dy, dx)
            m = g & inbox
        val, known = rgb.copy(), ~m
        while not known.all():
            s, n = np.zeros_like(val), np.zeros(known.shape)
            for dy, dx in N8:
                k = shift(known, dy, dx)
                s += shift(val, dy, dx) * k[..., None]
                n += k
            new = ~known & (n > 0)
            val[new] = s[new] / n[new][:, None]
            known |= new
        self.idx[m] = self.snap(val[m])
        return m

    def text(self, lines, cx, cy, size, bold=True, color=None, pitch=None, clip=None, box=None, aa=None,
             align='m', track=0, shear=0.0):
        """Letter lines centred (align m), left (l) or right (r) on cx; the block is centred vertically on cy.
        aa: draw at 4x and blend (big lettering); default on from 12 px. clip(rgb)->bool limits where ink lands."""
        aa = size >= 12 if aa is None else aa
        k = 4 if aa else 1
        f = ImageFont.truetype(FONT[bold], size * k)
        pitch = pitch or size
        canvas = Image.new('L', (self.W * k, self.H * k))
        ch = -f.getbbox('H', anchor='ls')[1]  # cap height: lines are centred on their capitals
        for i, s in enumerate(lines):
            bb = f.getbbox(s, anchor='ls')
            g = Image.new('L', (bb[2] - bb[0], bb[3] - bb[1]))
            dd = ImageDraw.Draw(g)
            dd.fontmode = 'L' if aa else '1'
            x = -bb[0]
            for c1 in s if track else [s]:  # track: extra px between letters (negative = tighter)
                dd.text((x, -bb[1]), c1, font=f, fill=255, anchor='ls')
                x += f.getlength(c1) + track * k
            if track:
                g = g.crop((0, 0, min(g.width, round(x - track * k)), g.height))
            if shear:  # slant right, like handwriting
                pad = round(g.height * shear)
                g = g.transform((g.width + pad, g.height), Image.AFFINE, (1, shear, -pad, 0, 1, 0), Image.BICUBIC)
            ox = {'m': cx * k - g.width / 2, 'l': cx * k, 'r': cx * k - g.width}[align]
            oy = (cy - pitch * (len(lines) - 1) / 2 + i * pitch) * k + ch / 2 + bb[1]
            canvas.paste(g, (round(ox), round(oy)), g)
        if aa:
            canvas = canvas.resize((self.W, self.H), Image.BOX)
        a = np.array(canvas, float) / 255
        rgb = self.rgb()
        if box:
            a *= self.boxmask(box)
        if clip is not None:
            a *= clip(rgb)
        col = np.array(self.ink if color is None else color, float)
        m = a > (0.08 if aa else 0.5)
        out = rgb * (1 - a[..., None]) + col * a[..., None]
        self.idx[m] = self.snap(out[m])

    def save(self, *paths):
        im = Image.fromarray(self.idx.astype(np.uint8), 'P')
        im.putpalette(self.pal_raw)
        for p in paths:
            out = os.path.join(gfx.SRC, p.replace(':', '/') + '.png')
            os.makedirs(os.path.dirname(out), exist_ok=True)
            im.save(out)
            print(out)


def dark(t):
    return lambda c: lum(c) < t


def red(t=60):
    return lambda c: c[..., 0] - c[..., 1] > t


def yellow(c):
    return (c[..., 0] > 110) & (c[..., 1] > 110) & (c[..., 0] - c[..., 2] > 45) & (np.abs(c[..., 0] - c[..., 1]) < 50)


def whitish(c):
    return (lum(c) > 175) & (c[..., 0] - c[..., 1] < 40)


# --- row 1: 快速天使 / はづき宅配便 shop-front sign (ending 1, all routes) ---
def ed1_sign():
    a = Art('VIS/ED/A_ED1.TA', 5)
    a.erase((84, 13, 138, 21), dark(225), grow=0)
    a.text(['Rapid Angel'], 151, 23, 19, bold=True, color=(127, 127, 127))
    a.erase((96, 34, 104, 15), dark(200))
    a.text(['Hazuki Express'], 151, 40, 12, bold=True, color=(24, 24, 24), aa=False)
    a.save('VIS/ED/A_ED1.TA/05', 'VIS/ED/H_ED1.TA/05', 'VIS/ED/N_ED1.TA/05')


# --- rows 2-3: 出前専門 / 中華クレープの店 sign, 祝 on the wreath, 祝 鈴々亭 開店 贈 on its standing ribbon ---
def notred(c):
    return c[..., 0] - c[..., 1] < 50


def sign(a, box, l1, l2a, l2b, size=11, thr=140, clip=yellow, ink=None, keep=None):
    """l1 = (x, cy) of 'Delivery Only' (left-aligned); l2a/l2b = 'Chinese' right-aligned at x / 'Crepes' left-aligned
    at x on cy, so the word gap falls where the wreath hides the middle of the second line."""
    a.erase(box, lambda c: (lum(c) < thr) & notred(c) & ~(keep(c) if keep else np.zeros(c.shape[:2], bool)))
    ink = ink if ink is not None else a.ink
    a.text(['Delivery Only'], *l1, size, color=ink, clip=clip, box=box, align='l', aa=False)
    a.text(['Chinese'], *l2a, size, color=ink, clip=clip, box=box, align='r', aa=False)
    a.text(['Crepes'], *l2b, size, color=ink, clip=clip, box=box, align='l', aa=False)


def ribbon(a, box, cx, cy, size=8, pitch=10, clip=whitish, lines=('Congrats', 'from', 'Rinrintei'), pred=None, grow=1,
           track=-0.4, color=None):
    a.erase(box, pred or red(25), grow)
    # color: blended with the ribbon's own ink (the photos' faint ribbon text would be unreadable in English)
    ink = a.ink if color is None else (a.ink + np.array(color)) / 2
    a.text(list(lines), cx, cy, size, bold=False, color=ink, pitch=pitch, clip=clip, box=box, aa=False, track=track)


def wreath(a, box, cx, cy, clip=None, blue=30):
    a.erase(box, lambda c: (c[..., 0] - c[..., 1] > 12) & (c[..., 2] < blue))  # red + its orange edge, not the pinks
    a.text(['Congrats!'], cx, cy, 8, color=a.ink, clip=clip, box=(box[0] - 8, box[1], box[2] + 16, box[3]), aa=False)


def ed3_sign():
    a = Art('VIS/ED/A_ED3.TA', 5)
    sign(a, (172, 19, 135, 31), (178, 26), (226, 42), (269, 42))
    wreath(a, (234, 66, 32, 27), 250, 79)
    ribbon(a, (234, 114, 37, 46), 252, 132)
    a.save('VIS/ED/A_ED3.TA/05', 'VIS/ED/K_ED2.TA/03', 'VIS/ED/N_ED3.TA/03')


def ed3_sign_a6():
    a = Art('VIS/ED/A_ED3.TA', 6)
    sign(a, (183, 17, 126, 34), (188, 25), (231, 42), (266, 42))
    wreath(a, (234, 58, 32, 31), 250, 77, blue=70)  # this frame is paler
    ribbon(a, (234, 106, 37, 54), 252, 131)
    a.save('VIS/ED/A_ED3.TA/06')


def ed3_sign_h5():
    a = Art('VIS/ED/H_ED3.TA', 5)
    col = a.boxmask((216, 10, 12, 42))
    chain = lambda c: col & (np.abs(c[..., 0] - c[..., 2]) < 30) & (lum(c) > 50)  # the hanging chain stays in front
    sign(a, (172, 17, 135, 33), (178, 25), (216, 41), (270, 41), keep=chain)
    wreath(a, (234, 63, 32, 27), 250, 78)
    ribbon(a, (234, 112, 37, 48), 252, 130)
    a.save('VIS/ED/H_ED3.TA/05')


def ed3_sign_k4():
    a = Art('VIS/ED/K_ED2.TA', 4)
    sign(a, (172, 20, 135, 33), (178, 28), (226, 44), (270, 44))
    # the wreath's 祝 and the ribbon only peek out from behind Kari and the old man: English slivers read as noise,
    # so these fragments are just cleared
    a.erase((249, 68, 11, 21), lambda c: (c[..., 0] - c[..., 1] > 12) & (c[..., 2] < 30))
    ribbon(a, (247, 121, 19, 23), 0, 0, lines=())
    a.save('VIS/ED/K_ED2.TA/04')


# --- row 3: sepia photos of the same shop front. Where the wreath leaves no room after it on line 2, the lines swap
# (the wreath then hides "Only" instead of "Crepes") ---
def photo(a, box, thr, words, size=10, grow=1):
    """words: (text, x, cy, align, clipbox) each; clipbox keeps the ink off the wreath and outside the photo."""
    a.erase(box, dark(thr), grow)
    for t, x, cy, al, cb in words:
        a.text([t], x, cy, size, color=a.ink, box=cb, align=al, aa=False)


def ed3_photos():
    a = Art('VIS/ED/A_ED3.TA', 7)
    photo(a, (176, 22, 92, 30), 100, [('Chinese Crepes', 178, 30, 'l', (176, 22, 88, 15)),
                                      ('Delivery', 225, 45, 'r', (176, 38, 50, 14))])
    ink = a.ink
    ribbon(a, (227, 115, 30, 40), 242, 131, size=8, pitch=9, track=-0.7, pred=dark(140), grow=0, clip=lambda c: lum(c) > 95,
           color=ink)
    a.save('VIS/ED/A_ED3.TA/07')

    a = Art('VIS/ED/K_ED2.TA', 5)
    photo(a, (176, 19, 88, 31), 140, [('Chinese Crepes', 178, 27, 'l', (176, 19, 88, 15)),
                                      ('Delivery', 226, 43, 'r', (176, 35, 54, 15))])
    a.save('VIS/ED/K_ED2.TA/05')

    a = Art('VIS/ED/N_ED3.TA', 4)
    photo(a, (157, 20, 102, 30), 110, [('Delivery Only', 160, 28, 'l', (157, 20, 108, 15)),
                                      ('Chinese', 205, 43, 'r', (157, 36, 50, 14)),
                                      ('Crepes', 222, 43, 'l', (220, 36, 45, 14))])
    ink = a.ink
    ribbon(a, (209, 114, 30, 40), 224, 130, size=8, pitch=9, track=-0.7, pred=dark(218), grow=0, clip=lambda c: lum(c) > 130,
           color=ink)
    a.save('VIS/ED/N_ED3.TA/04')

    a = Art('VIS/ED/N_ED3.TA', 5)  # the photo again, smaller, on Natsumi's letter
    photo(a, (122, 19, 90, 26), 125, [('Delivery Only', 125, 25, 'l', (122, 19, 90, 12)),
                                      ('Chinese', 168, 37, 'r', (122, 31, 48, 13)),
                                      ('Crepes', 184, 37, 'l', (182, 31, 30, 13))], size=8)
    ink = a.ink
    ribbon(a, (163, 99, 28, 32), 176, 112, size=8, pitch=9, track=-0.9, pred=dark(140), grow=0,
           clip=lambda c: lum(c) > 85, color=ink)
    a.erase((185, 137, 80, 23), dark(210), grow=1)  # signature 高島田夏実
    a.text(['Natsumi'], 222, 149, 16, bold=False, color=a.ink, box=(180, 136, 90, 24), shear=0.3)
    a.save('VIS/ED/N_ED3.TA/05')


# --- row 4: the banner the heroines hold up, painted 祝 鈴々亭開店 by hand; the wreath ribbon under it ---
def ed3_banner():
    a = Art('VIS/ED/H_ED3.TA', 6)
    paint = lambda c: (c[..., 0] - c[..., 1] > 4) & (np.abs(c[..., 1] - c[..., 2]) < 30) & (lum(c) > 60) & (lum(c) < 246)
    cloth = lambda c: (lum(c) > 215) & (np.abs(c[..., 0] - c[..., 2]) < 25)  # keeps the drawn lines on top
    a.erase((18, 33, 116, 72), paint)
    ink = a.ink

    def smudge(c):  # the brush's grey bleed around the letters, but not the grey edges of the drawn lines
        d = lum(c) < 140
        near = d.copy()
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                near |= shift(d, dy, dx)
        return (np.ptp(c, -1) < 20) & (lum(c) > 140) & (lum(c) < 246) & ~near
    a.erase((18, 33, 116, 72), smudge)
    a.ink = ink
    a.text(['Congrats'], 24, 47, 14, color=a.ink, clip=cloth, box=(18, 33, 116, 72), align='l', shear=0.2)
    a.text(['on opening,'], 26, 69, 14, color=a.ink, clip=cloth, box=(18, 33, 116, 72), align='l', shear=0.2)
    a.text(['Rinrintei!'], 50, 90, 14, color=a.ink, clip=cloth, box=(18, 33, 116, 72), align='l', shear=0.2)
    # standing ribbon, half under the banner: ink only below the banner's dark lower edge, found per column
    L = lum(a.rgb())
    below = np.zeros_like(L, bool)
    for x in range(228, 268):
        edge = 112 + int(np.argmax(L[112:150, x] < 150))
        below[edge + 1:, x] = True
    ribbon(a, (228, 114, 38, 34), 247, 134, pitch=9, grow=0, pred=red(15), clip=lambda c: whitish(c) & below)
    a.erase((289, 10, 13, 17), lambda c: lum(c) < 175)  # the sign's 店, peeking past the banner
    a.save('VIS/ED/H_ED3.TA/06')


# --- row 5: the wreath's huge 祝 in close-up (ending 3, all routes) ---
def ed3_big():
    a = Art('VIS/ED/A_ED3.TA', 0)
    a.erase((116, 72, 90, 84), lambda c: (c[..., 0] - c[..., 1] > 12) & (c[..., 2] < 30))  # red + its orange edge
    a.text(['CON-', 'GRATS!'], 160, 114, 24, color=a.ink, pitch=26, box=(100, 60, 120, 100))
    a.save('VIS/ED/A_ED3.TA/00', 'VIS/ED/H_ED3.TA/00', 'VIS/ED/K_ED2.TA/00', 'VIS/ED/N_ED3.TA/00')


def main():
    ed1_sign()
    ed3_sign()
    ed3_sign_a6()
    ed3_sign_h5()
    ed3_sign_k4()
    ed3_photos()
    ed3_banner()
    ed3_big()


if __name__ == '__main__':
    main()
