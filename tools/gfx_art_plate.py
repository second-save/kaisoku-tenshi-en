"""Natsumi's door plate (VIS/OP/N_OPCG2.TA #1, also shown in Haruna's route): the original art reads "Natumi";
redrawn as "Natsumi" (glossary). Run: .venv/bin/python tools/gfx_art_plate.py -> gfx/VIS/OP/N_OPCG2.TA/01.png"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
import gfx

R = os.path.join(os.path.dirname(__file__), '..')
BOX = (84, 50, 148, 67)          # x0, y0, x1, y1 (exclusive): the lettering; the fist starts at y 67
CX, CY = 116, 59                 # centre of the new word


def main():
    t, _ = gfx.entry('VIS/OP/N_OPCG2.TA', 1)
    im = gfx.to_png(t)
    pal = np.array(im.getpalette()[:768]).reshape(-1, 3)
    a = np.array(im)
    rgb = pal[a].astype(int)
    x0, y0, x1, y1 = BOX
    # erase: dark pixels (lettering + its anti-alias) in the box, refilled row by row from the plate on either side
    dark = rgb.sum(axis=2) < 330   # ink + its dark-red anti-alias; the plate reds are >= 400
    for y in range(y0, y1):
        row = dark[y, x0:x1]
        if not row.any():
            continue
        xs = np.nonzero(row)[0] + x0
        l, r = xs.min() - 1, xs.max() + 1
        while dark[y, l]:
            l -= 1
        while dark[y, r]:
            r += 1
        for x in range(l + 1, r):
            f = (x - l) / (r - l)
            c = rgb[y, l] * (1 - f) + rgb[y, r] * f
            a[y, x] = np.abs(pal - c).sum(axis=1).argmin()
    # the old letters' last rows (y 67-68) touch the fist's outline (x 104-112 / 103-116): clear around it only
    for y, (f0, f1) in ((67, (104, 112)), (68, (103, 116))):
        for xs in (range(x0, f0), range(f1 + 1, x1)):
            for x in xs:
                if dark[y, x]:
                    l, r = x - 1, x + 1
                    while dark[y, l]:
                        l -= 1
                    while dark[y, r]:
                        r += 1
                    a[y, x] = a[y, l] if x - l <= r - x else a[y, r]
    # letter "Natsumi": draw 4x, downscale, keep coverage > 0.3 as the ink colour (no anti-alias on 12-px text)
    S = 4
    font = ImageFont.truetype(os.path.join(R, 'fonts', 'MPLUS1p-Regular.ttf'), 15 * S)
    w, h = 80 * S, 24 * S
    m = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(m)
    bb = d.textbbox((0, 0), 'Natsumi', font=font)
    d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], (h - (bb[3] - bb[1])) / 2 - bb[1]), 'Natsumi', fill=255, font=font)
    cov = np.asarray(m.resize((80, 24), Image.BOX)) / 255
    ink = int(np.abs(pal - (8, 8, 8)).sum(axis=1).argmin())
    for y in range(24):
        for x in range(80):
            if cov[y, x] > 0.3:
                a[CY - 12 + y, CX - 40 + x] = ink
    out = Image.fromarray(a, 'P')
    out.putpalette(im.getpalette())
    p = os.path.join(R, 'gfx', 'VIS', 'OP', 'N_OPCG2.TA', '01.png')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    out.save(p)
    assert out.size == im.size and out.getpalette() == im.getpalette()
    print(p)


if __name__ == '__main__':
    main()
