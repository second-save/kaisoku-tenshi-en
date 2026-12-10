"""Letter English labels into graphics sheets: gfx/labels.tsv (path, entry, x, y, w, h, size, English, bold, align, style, fill, shadow) ->
gfx/<path>/<entry>.png, starting from the original TIM each time (so rerunning is idempotent).
Each rect is cleared to index 0, then the text is drawn centred without anti-aliasing: stroke index FILL, a drop
shadow index SHADOW one pixel right and down (the original lettering's style). size = font px height ('' = 12).
style split=X,Y: the sheet stores the label as two half-height strips (best-score screen): rows 0..h/2 go to x,y,
rows h/2..h to X,Y.
  .venv/bin/python tools/gfx_label.py            (writes the PNGs, prints any label that had to be squeezed)"""
import csv, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import gfx
from PIL import Image, ImageDraw, ImageFont

R = gfx.R
TSV = os.path.join(R, 'gfx/labels.tsv')
FONT = os.path.join(R, 'fonts/MPLUS1p-Regular.ttf')
FONT_B = os.path.join(R, 'fonts/MPLUS1p-Bold.ttf')
FILL, SHADOW = 12, 6


def mask(text, w, h, size, bold=False, left=False):
    """1-bit glyph mask of text, centred in w x h; squeezed horizontally if wider than w-1."""
    f = ImageFont.truetype(FONT_B if bold else FONT, size)
    l, t, r, b = f.getbbox(text)
    tw, th = r - l, b - t
    im = Image.new('1', (tw, th))
    ImageDraw.Draw(im).text((-l, -t), text, font=f, fill=1)
    squeezed = tw > w - 1
    if squeezed:
        im = im.resize((w - 1, th), Image.NEAREST)
    out = Image.new('1', (w, h))
    out.paste(im, (2 if left else (w - 1 - im.width) // 2, max(0, (h - 1 - th) // 2)))
    return out, squeezed


def main():
    imgs = {}
    for r in csv.DictReader(open(TSV, encoding='utf-8'), delimiter='\t'):
        if not r['path'] or r['path'].startswith('#'):
            continue
        key = (r['path'], int(r['entry']))
        if key not in imgs:
            imgs[key] = gfx.to_png(gfx.entry(*key)[0])
        im = imgs[key]
        x, y, w, h = (int(r[k]) for k in ('x', 'y', 'w', 'h'))
        size = int(r['size'] or 12)
        m, sq = mask(r['en'], w, h, size, r.get('bold') == '1', r.get('align') == 'l')
        if sq:
            print('squeezed:', r['en'])
        fill, shadow = int(r.get('fill') or FILL), int(r.get('shadow') or SHADOW)   # shadow -1 = none
        px, mp = im.load(), m.load()
        grad = None
        if r.get('style') == 'grad':   # fill colour per row = the original lettering's commonest colour on that row
            import collections
            grad = []
            for yy in range(h):
                c = collections.Counter(px[x + xx, y + yy] for xx in range(w) if px[x + xx, y + yy])
                grad.append(c.most_common(1)[0][0] if c else FILL)
        split = (r.get('style') or '').startswith('split=')
        if split:   # draw on a blank canvas, then copy the two halves into the sheet
            sheet, (bx, by) = im, map(int, r['style'][6:].split(','))
            im, x, y = Image.new('P', (w, h)), 0, 0
            px = im.load()
        keep = r.get('style') == 'keepbg'   # clear to the background of the gap row just above the rect
        for yy in range(h):
            for xx in range(w):
                px[x + xx, y + yy] = px[x + xx, y - 1] if keep else 0
        for yy in range(h):
            for xx in range(w):
                if mp[xx, yy]:
                    px[x + xx, y + yy] = grad[yy] if grad else fill
                    for dx, dy in ((1, 0), (0, 1), (1, 1)):
                        if shadow >= 0 and xx + dx < w and yy + dy < h and not mp[xx + dx, yy + dy]:
                            px[x + xx + dx, y + yy + dy] = shadow
        if split:
            sheet.paste(im.crop((0, 0, w, h // 2)), (int(r['x']), int(r['y'])))
            sheet.paste(im.crop((0, h // 2, w, h)), (bx, by))
            im = sheet
    for (path, e), im in imgs.items():
        out = os.path.join(gfx.SRC, path, f'{e:02d}.png')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        im.save(out)
        print(out)


if __name__ == '__main__':
    main()
