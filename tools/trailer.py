#!/usr/bin/env python3
"""Release trailer (1080p30): the opening song (OPENING.STR) as music bed, the English build's footage
(PCSX-Redux shots every 2nd frame, muted), story stills, the subtitled intro log (OP0.STR) with its own audio.

Sources (see docs/trailer.md): work/qa/tr_nat (tools/routes/trailer_natsumi.txt), work/qa/tour/NATU-ending42,
work/qa/scores, work/trailer/{OPENING,OP0}.mkv decoded from the built disc.
    .venv/bin/python tools/trailer.py [out.mp4]
    PREVIEW=5,20.5 .venv/bin/python tools/trailer.py      # stills at those times into work/trailer/"""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
Q, T = os.path.join(R, 'work', 'qa'), os.path.join(R, 'work', 'trailer')
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(R, 'dist', 'Kaisoku-Tenshi-EN-Trailer.mp4')
PREVIEW = os.environ.get('PREVIEW')
W, H, FPS, PSX = 1920, 1080, 30, 60
RED, CYAN, WHITE, DIM = (232, 56, 64), (96, 220, 236), (244, 240, 232), (160, 156, 150)
FC = '/System/Library/Fonts/Avenir Next Condensed.ttc'   # shortcut: macOS font
def font(size, face=8): return ImageFont.truetype(FC, size, index=face)   # 8 Heavy, 5 Medium, 7 Regular


def up(im):
    """320x240 -> 1440x1080 (integer upscale, then smooth)."""
    im = im.convert('RGB')
    return im.resize((im.width * 4, im.height * 4), Image.NEAREST).resize((1440, 1080), Image.BILINEAR)

_cache = {}
def shot(path):
    if path not in _cache:
        if len(_cache) > 64: _cache.clear()
        _cache[path] = up(Image.open(path))
    return _cache[path]

def qa(run, n): return shot(os.path.join(Q, run, 'f%06d.png' % (n - n % 2)))

def canvas(): return Image.new('RGB', (W, H))
def fade(t, dur, fin=0.35, fout=0.35):
    k = 1.0
    if fin and t < fin: k = t / fin
    if fout and t > dur - fout: k = min(k, (dur - t) / fout)
    return max(0.0, min(1.0, k))
def mul(im, k): return im if k >= 0.999 else Image.blend(Image.new('RGB', im.size), im, k)
def text_layer(fn, a):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); fn(ImageDraw.Draw(lay))
    if a < 0.999: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a)))
    return lay

def caption(im, title, sub, a, top=True):
    """Title over a dark gradient; at the top by default (the game's text box is at the bottom)."""
    g = Image.linear_gradient('L').resize((W, 300)).point(lambda v: int(v * 0.92 * a))
    if top: g = g.transpose(Image.FLIP_TOP_BOTTOM)
    im = im.convert('RGBA')
    im.alpha_composite(Image.merge('RGBA', (*Image.new('RGB', (W, 300)).split(), g)), (0, 0 if top else H - 300))
    y = 80 if top else H - 150
    def dr(d):
        d.text((W / 2, y), title, font=font(64), fill=WHITE, anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0))
        if sub: d.text((W / 2, y + 62), sub, font=font(38, 5), fill=CYAN, anchor='mm', stroke_width=2, stroke_fill=(0, 0, 0))
    im.alpha_composite(text_layer(dr, a))
    return im.convert('RGB')

def with_cap(im, t, dur, cap, sub, top=True):
    return caption(im, cap, sub, fade(max(0.0, t - 0.3), dur - 0.3, 0.4, 0.4), top) if cap else im

# ---------------------------------------------------------------- clip types: (duration, render(t))
def footage(run, start, dur, cap=None, sub=None, fin=0.0, fout=0.0, top=True):
    def render(t):
        im = canvas(); im.paste(qa(run, start + int(t * PSX)), (240, 0))
        return mul(with_cap(im, t, dur, cap, sub, top), fade(t, dur, fin, fout))
    return dur, render

def still(path, dur, cap=None, sub=None, zoom=0.04, fin=0.25, fout=0.25, top=True):
    """A held frame with a slow push-in (text boxes in this game stay up about a second)."""
    def render(t):
        s = 1 + zoom * t / dur
        src = shot(path)
        w, h = int(1440 * s), int(1080 * s)
        im = canvas(); im.paste(src.resize((w, h), Image.BILINEAR).crop(((w - 1440) // 2, (h - 1080) // 2,
                                                                         (w - 1440) // 2 + 1440, (h - 1080) // 2 + 1080)), (240, 0))
        return mul(with_cap(im, t, dur, cap, sub, top), fade(t, dur, fin, fout))
    return dur, render

_movies = {}
def movie(name, start, dur, cap=None, sub=None, fin=0.0, fout=0.0, gain=1.0, top=True):
    def render(t):
        if name not in _movies:   # decode once: 15 fps 320x240
            raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(T, name + '.mkv'), '-f', 'rawvideo',
                                  '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
            _movies[name] = [raw[i:i + 230400] for i in range(0, len(raw), 230400)]
        fr = _movies[name]
        src = Image.frombytes('RGB', (320, 240), fr[min(len(fr) - 1, int((start + t) * 15))])
        if gain != 1.0: src = src.point(lambda v: min(255, int(v * gain)))
        im = canvas(); im.paste(up(src), (240, 0))
        return mul(with_cap(im, t, dur, cap, sub, top), fade(t, dur, fin, fout))
    return dur, render

def card(lines, dur, fin=0.4, fout=0.4):
    """lines: [(text, size, colour, face, dy)]"""
    def render(t):
        s = 1 + 0.03 * t / dur
        im = canvas(); d = ImageDraw.Draw(im)
        for txt, size, col, face, dy in lines:
            d.text((W / 2, H / 2 + dy * s), txt, font=font(int(size * s), face), fill=col, anchor='mm')
        return mul(im, fade(t, dur, fin, fout))
    return dur, render

def end_card(dur):
    """The title screen (logo on its sky), dimmed, with the release lines."""
    bg = qa('tr_nat', 2900)
    def render(t):
        im = canvas(); im.paste(bg, (240, 0))
        im = Image.blend(Image.new('RGB', im.size), im, 0.55).convert('RGBA')
        def dr(d):
            d.text((W / 2, 720), 'ENGLISH TRANSLATION  ·  OUT NOW', font=font(84), fill=WHITE, anchor='mm', stroke_width=4, stroke_fill=(0, 0, 0))
            d.text((W / 2, 808), 'github.com/second-save/kaisoku-tenshi-en', font=font(52, 5), fill=CYAN, anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0))
            d.text((W / 2, 960), 'Patch for the Japanese PlayStation disc (SLPS-01553). xdelta, no game data included.',
                   font=font(32, 7), fill=WHITE, anchor='mm', stroke_width=2, stroke_fill=(0, 0, 0))
            d.text((W / 2, 1004), 'Unofficial fan translation by second save, not affiliated with Techno Soleil.',
                   font=font(32, 7), fill=WHITE, anchor='mm', stroke_width=2, stroke_fill=(0, 0, 0))
        im.alpha_composite(text_layer(dr, fade(max(0, t - 0.5), dur - 0.5, 0.6, 1.5)))
        return mul(im.convert('RGB'), fade(t, dur, 0.6, 1.5))
    return dur, render

# ---------------------------------------------------------------- timeline
NAT = lambda n: os.path.join(Q, 'tr_nat', 'f%06d.png' % n)
END = lambda n: os.path.join(Q, 'tour', 'NATU-ending42', 'f%06d.png' % n)
PART1 = [   # song plays from 0 under all of this
    movie('OPENING', 0.0, 11.0, fout=0.5),
    card([('KAISOKU TENSHI', 120, WHITE, 8, -70), ('THE RAPID ANGEL', 72, RED, 8, 30),
          ('PlayStation  ·  1998  ·  now in English', 44, CYAN, 5, 115)], 3.4),
    footage('tr_nat', 2940, 1.6, fin=0.3),
    footage('tr_nat', 3190, 2.2, 'EVERY MENU REDRAWN IN ENGLISH', None, fout=0.3),
    still(NAT(3890), 2.6, 'THE WHOLE STORY, IN ENGLISH', 'about 2,500 lines across five routes'),
    still(NAT(4070), 2.2, 'SIGNS AND PROPS TOO'),
    still(NAT(6550), 2.0, top=False),
    still(NAT(6930), 1.8),
    still(NAT(7750), 2.2),
    still(NAT(8100), 2.0),
    still(NAT(8740), 2.0),
    footage('tr_nat', 9330, 6.0, 'STAGE DIALOGUE INCLUDED', None, fin=0.3),
    footage('tr_nat', 9800, 4.0, fout=0.5),
]
OP0_AT, OP0_LEN = 78.5, 10.0   # "Haruna keeps trying..." -> "Boss Karin, help meee!"
PART2 = [movie('OP0', OP0_AT, OP0_LEN, 'THE VOICED INTRO, SUBTITLED', None, fin=0.4, fout=0.5, gain=1.15)]
SONG2 = 66.0   # the song comes back here, so the finale shot (movie 74-80 s) lands on "Light my heart"
PART3 = [
    still(END(3864), 2.2, 'ENDINGS, SCORES AND CREDITS', None, fin=0.4),
    still(os.path.join(Q, 'scores', 'final.png'), 2.2, top=False),
    still(END(5264), 2.0, top=False),
    still(END(4340), 2.0),
]
FIN_AT = SONG2 + sum(c[0] for c in PART3)
PART3 += [movie('OPENING', FIN_AT, 80.5 - FIN_AT, fin=0.3), end_card(6.0)]
L = PART1 + PART2 + PART3
T1, T2 = sum(c[0] for c in PART1), sum(c[0] for c in PART2)
total = sum(c[0] for c in L)
print('duration %.1f s (part1 %.1f, op0 at %.1f, song resumes at %.1f)' % (total, T1, T1, T1 + T2), file=sys.stderr)

if PREVIEW:
    acc = 0.0
    for dur, fn in L:
        for w in map(float, PREVIEW.split(',')):
            if acc <= w < acc + dur: fn(w - acc).save(os.path.join(T, 'prev_%05.1f.png' % w))
        acc += dur
    sys.exit(0)

# Audio: [1] song (OPENING.STR), [2] OP0.STR. Song 0..T1, OP0 clip, song again from SONG2 to the end.
OPEN, OP0 = os.path.join(T, 'OPENING.mkv'), os.path.join(T, 'OP0.mkv')
rest = total - T1 - T2
mix = [
    '[1:a]atrim=0:%.2f,asetpts=PTS-STARTPTS,afade=t=out:st=%.2f:d=0.8,aresample=48000[a1]' % (T1, T1 - 0.8),
    '[2:a]atrim=%.2f:%.2f,asetpts=PTS-STARTPTS,afade=t=in:d=0.3,afade=t=out:st=%.2f:d=0.5,aresample=48000,volume=1.3[a2]'
    % (OP0_AT, OP0_AT + T2, T2 - 0.5),
    '[1:a]atrim=%.2f:%.2f,asetpts=PTS-STARTPTS,afade=t=in:d=0.6,afade=t=out:st=%.2f:d=2.5,aresample=48000[a3]'
    % (SONG2, SONG2 + rest, rest - 2.5),
    '[a1][a2][a3]concat=n=3:v=0:a=1,apad,loudnorm=I=-16:TP=-1.5[a]',
]
os.makedirs(os.path.dirname(OUT), exist_ok=True)
cmd = ['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error',
       '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', OPEN, '-i', OP0,
       '-filter_complex', ';'.join(mix), '-map', '0:v', '-map', '[a]',
       '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
       '-c:a', 'aac', '-b:a', '192k', '-shortest', OUT]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for k, (dur, fn) in enumerate(L):
    for i in range(int(round(dur * FPS))):
        p.stdin.write(fn(i / FPS).tobytes())
    print('clip %d/%d' % (k + 1, len(L)), file=sys.stderr)
p.stdin.close(); sys.exit(p.wait())
