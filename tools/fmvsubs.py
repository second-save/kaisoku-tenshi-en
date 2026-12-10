"""Burn English subtitles (text/op0.ass) into OP0.STR (Natsumi's voiced log) and patch them into a built image.

fmvsubs.py render        subtitle frames + jPSXdec replace xml under work/fmv/out (decodes the original once)
fmvsubs.py apply BIN     render, then patch BIN in place (build.py calls this)
fmvsubs.py preview OUT   contact sheet of the patched frames, decoded back from the last apply target
jPSXdec: tools/jpsxdec -> the shared copy in Segare Ijiri (gitignored). Same method as Segare Ijiri's tools/fmv.py.
"""
import os, re, struct, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__))
JAR = f'{R}/tools/jpsxdec/jpsxdec_v2.1-beta/jpsxdec.jar'
ROM = f'{R}/rom/Kaisoku Tenshi - The Rapid Angel (Japan) (Track 1).bin'
W = f'{R}/work/fmv'
VIDEO, ASS, FPS = 'OP0.STR', f'{R}/text/op0.ass', 15
# shortcut: macOS system font, bundle a TTF if someone builds elsewhere
FONT = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'


def jpsxdec(*args):
    r = subprocess.run(['java', '-jar', JAR, *args], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f'jpsxdec {" ".join(args)}: {r.stdout[-500:]}{r.stderr[-500:]}')


def item(idx, image=None):
    """-> (video item number, first sector, last sector) from a jPSXdec index (made from image if missing)."""
    if image and not os.path.exists(idx):
        jpsxdec('-f', image, '-x', idx)
    for line in open(idx, encoding='utf-8', errors='replace'):
        m = re.match(rf'#:(\d+)\|ID:{re.escape(VIDEO)}\[0\]\|Sectors:(\d+)-(\d+)\|Type:Video', line)
        if m:
            return tuple(map(int, m.groups()))
    raise SystemExit(f'{VIDEO} not in {idx}')


def cues():
    """-> [(start s, end s, [lines])] from the ASS Dialogue rows."""
    t = lambda s: (lambda h, m, x: int(h) * 3600 + int(m) * 60 + float(x))(*s.split(':'))
    out = []
    for line in open(ASS, encoding='utf-8'):
        if line.startswith('Dialogue:'):
            c = line.rstrip('\n').split(',', 9)
            out.append((t(c[1]), t(c[2]), c[9].split('\\N')))
    return out


def png(n):
    return f'{W}/png/{VIDEO}[0][{n:04d}].png'


def draw(im, lines):
    """White bold text, black outline, centred at the bottom (matches the ASS Default style). -> (im, bbox)"""
    f = ImageFont.truetype(FONT, 15)
    d = ImageDraw.Draw(im)
    y = 240 - 10 - 17 * len(lines)
    w = max(d.textlength(s, font=f) for s in lines)
    assert w <= 300, f'subtitle too wide ({w:.0f} px): {lines}'
    # Solid black box on the 16-px macroblock grid: busy halftone frames already fill their sector budget, and text
    # over them came out as mush; flat blocks cost almost nothing, which leaves room for the letters.
    x0, y0 = int((320 - w) / 2 - 4) // 16 * 16, (y - 2) // 16 * 16
    d.rectangle((x0, y0, 320 - x0 - 1, 239), fill='black')
    box = (x0, y0, 320 - x0, 240)
    for s in lines:
        w = d.textlength(s, font=f)
        x = (320 - w) / 2
        d.text((x, y), s, font=f, fill='white', stroke_width=2, stroke_fill='black')
        b = d.textbbox((x, y), s, font=f, stroke_width=2)
        box = b if not box else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
        y += 17
    return im, box


def render():
    if not os.path.exists(png(0)):
        jpsxdec('-x', f'{W}/orig.idx', '-i', str(item(f'{W}/orig.idx', ROM)[0]), '-vf', 'png', '-noaud',
                '-dir', f'{W}/png')
    os.makedirs(f'{W}/out', exist_ok=True)
    xml = ['<?xml version="1.0"?>', '<str-replace version="0.3">']
    for a, b, lines in cues():
        for n in range(round(a * FPS), round(b * FPS)):
            if not os.path.exists(png(n)):
                continue
            im, _ = draw(Image.open(png(n)).convert('RGB'), lines)
            p = f'{W}/out/{n:04d}.png'
            im.save(p)
            # whole-frame replace: partial-replace keeps the frame's quantization, too coarse for text on busy frames
            xml.append(f'<replace frame="{n}">{p}</replace>')
    xml.append('</str-replace>')
    open(f'{W}/out/{VIDEO}.xml', 'w').write('\n'.join(xml) + '\n')
    return [int(f) for f in re.findall(r'frame="(\d+)"', ''.join(xml))]


def apply(image):
    frames = render()
    idx = f'{W}/out/target.idx'
    if os.path.exists(idx):
        os.remove(idx)
    it, a, b = item(idx, image)
    jpsxdec('-x', idx, '-i', str(it), '-replaceframes', f'{W}/out/{VIDEO}.xml')
    zero_tails(image, a, b, frames)
    print(f'{VIDEO}: {len(frames)} subtitled frames')


def zero_tails(image, a, b, frames):
    """jPSXdec leaves the old frame's bytes after the new (shorter) bitstream; the original encoder zero-padded.
    Zero every payload byte past 'used bytes' (sector header +0x0C) in the replaced frames, then redo EDC/ECC."""
    import cdsector
    want = set(frames)
    with open(image, 'r+b') as f:
        order = []  # header frame numbers in disc order -> frame index
        for lba in range(a, b + 1):
            f.seek(lba * 2352)
            s = bytearray(f.read(2352))
            if s[24:28] != b'\x60\x01\x01\x80':
                continue
            fn = struct.unpack_from('<I', s, 32)[0]
            if fn not in order:
                order.append(fn)
            if order.index(fn) not in want:
                continue
            chunk, used = struct.unpack_from('<H', s, 28)[0], struct.unpack_from('<I', s, 36)[0]
            keep = max(0, min(2016, used - chunk * 2016))
            if any(s[56 + keep:56 + 2016]):
                s[56 + keep:56 + 2016] = bytes(2016 - keep)
                cdsector.finish(s, lba)
                f.seek(lba * 2352); f.write(s)


def preview(out):
    """Decode the patched video back from the last apply target; one frame per subtitle, 2 columns."""
    import tempfile
    it = item(f'{W}/out/target.idx')[0]
    tmp = tempfile.mkdtemp(dir=W)
    jpsxdec('-x', f'{W}/out/target.idx', '-i', str(it), '-vf', 'png', '-noaud', '-dir', tmp)
    ns = [round((a + b) / 2 * FPS) for a, b, _ in cues()]
    sheet = Image.new('RGB', (640, 240 * ((len(ns) + 1) // 2)))
    for i, n in enumerate(ns):
        sheet.paste(Image.open(f'{tmp}/{VIDEO}[0][{n:04d}].png'), (320 * (i % 2), 240 * (i // 2)))
    sheet.save(out)


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'render':
        print(len(render()), 'frames')
    elif cmd == 'apply':
        apply(sys.argv[2])
    elif cmd == 'preview':
        preview(sys.argv[2])
    else:
        print(__doc__)
