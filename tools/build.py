"""Build the English disc: build/Kaisoku Tenshi (English) (Track 1).bin + cue (Track 2 hard-linked from rom/).
  python3 tools/build.py            English from text/script.tsv (empty en = keep Japanese)
  python3 tools/build.py --marker   every dialogue line replaced by its id (width/box test)
Files are rewritten in place: the EXE holds a file table (name, LBA, size), so nothing may move;
a file may only grow into the free sectors before the next file."""
import csv, hashlib, os, shutil, struct, sys
sys.path.insert(0, os.path.dirname(__file__))
import cdsector, scr, extract, hook
from disc import Disc, RAW

R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
NAME = 'Kaisoku Tenshi - The Rapid Angel (Japan)'
SRC = f'{R}/rom/{NAME} (Track 1).bin'
OUTN = 'Kaisoku Tenshi - The Rapid Angel (English)'
OUT = f'{R}/build/{OUTN} (Track 1).bin'
EXE_BASE = 0x80010000 - 0x800


def check_rom():
    for line in open(f'{R}/rom.sha1'):
        h, p = line.strip().split('  ', 1)
        if hashlib.sha1(open(f'{R}/{p}', 'rb').read()).hexdigest() != h:
            sys.exit(f'{p}: wrong dump (sha1 mismatch with rom.sha1)')


class Writer:
    def __init__(self, path, disc):
        self.f, self.disc = open(path, 'r+b'), disc
        # boundaries: every file start and every directory sector (a file may not grow into a directory)
        starts = sorted({l for l, _, _, _ in disc.files.values()} | {d for _, _, d, _ in disc.files.values()})
        self.next_lba = {l: next((s for s in starts if s > l), l + 10 ** 6) for l in starts}
        exe_lba, exe_size, _, _ = disc.files['SLPS_015.53']
        self.free = exe_lba + (exe_size + 2047) // 2048     # 92 free sectors between the EXE and XA/A/OP01.STR
        self.free_end = self.next_lba[exe_lba]

    def write(self, name, data, move=False):
        """Write a file in place, or (move=True) into the free gap after the EXE. Returns its LBA."""
        lba, size, dlba, doff = self.disc.files[name]
        secs = (len(data) + 2047) // 2048
        if move:
            lba, self.free = self.free, self.free + secs
            if self.free > self.free_end:
                raise SystemExit(f'{name}: no room left in the gap after the EXE')
        elif secs > self.next_lba[lba] - lba:
            raise SystemExit(f'{name}: {len(data)} bytes needs {secs} sectors, only {self.next_lba[lba] - lba} before the next file')
        for i in range(secs):
            self.f.seek((lba + i) * RAW)
            s = bytearray(self.f.read(RAW))
            s[16:24] = bytes([0, 0, 8, 0] * 2)                 # Form 1 data sector
            if i == secs - 1:
                s[18] = s[22] = 0x89                            # EOF/EOR on the last sector only
            chunk = data[i * 2048:(i + 1) * 2048]
            s[24:24 + 2048] = chunk + bytes(2048 - len(chunk))
            self.f.seek((lba + i) * RAW)
            self.f.write(cdsector.finish(s, lba + i))
        self.f.seek(dlba * RAW)  # ISO 9660 directory record: LBA and size
        s = bytearray(self.f.read(RAW))
        o = 24 + doff
        s[o + 2:o + 10] = struct.pack('<I', lba) + struct.pack('>I', lba)
        s[o + 10:o + 18] = struct.pack('<I', len(data)) + struct.pack('>I', len(data))
        self.f.seek(dlba * RAW)
        self.f.write(cdsector.finish(s, dlba))
        return lba


def exe_table(exe, name, lba, size):
    """The EXE's own file table (the game opens files through it): 20-byte name, u32 LBA, u32 size."""
    key = name.replace('/', '\\').encode() + b'\0'
    i = exe.find(key)
    assert i > 0 and exe.find(key, i + 1) < 0, name
    assert struct.unpack_from('<I', EXE_ORIG, i + 20)[0] == ORIG_LBA[name], f'{name}: EXE table LBA mismatch'
    struct.pack_into('<II', exe, i + 20, lba, size)


def encode_en(s, kind, box='scene'):
    """English -> bytes: ASCII pairs fill a 2-byte cell; '\\n' -> 0D 0A cell; odd length padded with a space.
    Line breaking is done here (wrap.py) so the engine's auto-wrap never fires mid-word."""
    import wrap
    b = wrap.encode(s, kind, box)
    assert len(b) % 2 == 0 and 0 not in b
    return b


def marker(i, kind, jp):
    if kind in ('name', 'label'):
        return jp.encode('cp932')
    # id, then a 70-letter ruler with no spaces: the engine's own wrap shows the real cells per line
    ruler = ''.join('%d' % (n // 10 % 10) if n % 10 == 0 else 'abcdefghi'[n % 10 - 1] for n in range(70))
    if i.startswith(tuple(os.environ.get('RULER', 'NATU:0:').split(','))):   # first scenes reached; the rest stay short (ARC cap)
        return encode_en(i + '\\n' + ruler, kind)
    return encode_en(i, kind)


def newline_continued(ops):
    """Text that continues a window whose previous text ended mid-line would be glued on ("bit.Because") and wrapped
    from the wrong column: start it on a new line instead. Window resets as in rows.py."""
    import rows
    col = 0
    for op in ops:
        if op.code in (0x0E, 0x14, 0x07) or (op.code == 0x13 and op.args[0]):   # 07: a name label starts a fresh window (2A, a picture change, does not)
            col = 0
        elif op.code == 0x15:
            col = 0
        elif op.code == 0x02 and op.text:
            if 0 < col < rows.CELLS and op.text[0] < 0x80:   # English only; a full line wraps by itself
                op.text = b'\r\n' + op.text
            col = rows.text_rows(op.text, col)[1]


def build_arcs(w, exe, rows, mark):
    for a in extract.ARCS:
        path = f'CHR/{a}_EV.ARC'
        ents = scr.read_arc(w.disc.read_file(path))
        out = []
        for e, (name, data) in enumerate(ents):
            ops = scr.parse(data)
            for o, n, kind, k in extract.units(ops):
                r = rows.get(extract.uid(a, e, o, k))
                if r is None:
                    continue
                if not (mark or r['en']):
                    continue
                mr = os.environ.get('MARK_RANGE')   # debug bisect: "NATU:41:100-200"
                if mark and mr:
                    pre, rng = mr.rsplit(':', 1); lo, hi = map(int, rng.split('-'))
                    if not (r['id'].startswith(pre + ':') and lo <= int(r['id'].split(':')[2]) < hi):
                        continue
                if mark and os.environ.get('MARK_ONLY') and not r['id'].startswith(tuple(os.environ['MARK_ONLY'].split(','))):
                    continue
                b = marker(r['id'], kind, r['jp']) if mark else encode_en(r['en'], kind, r['box'])
                if k is not None:
                    ops[o].text[k] = b
                else:
                    ops[o].text = b
                    for op in ops[o + 1:o + n]:
                        op.text = b''
            newline_continued(ops)
            out.append((name, scr.build(ops)))
        arc = scr.build_arc(out, hook.stage_blob(), hook.ARC_CAP)
        lba = w.write(path, arc, move=True)
        exe_table(exe, path, lba, len(arc))
        print(f'{path}: {len(arc)} bytes (limit {hook.ARC_CAP}) at LBA {lba}')


def main():
    mark = '--marker' in sys.argv
    check_rom()
    os.makedirs(f'{R}/build', exist_ok=True)
    shutil.copyfile(SRC, OUT)
    t2 = f'{R}/build/{OUTN} (Track 2).bin'
    if not os.path.exists(t2):
        os.link(f'{R}/rom/{NAME} (Track 2).bin', t2)
    open(f'{R}/build/{OUTN}.cue', 'w').write(
        open(f'{R}/rom/{NAME}.cue').read().replace(NAME, OUTN))
    disc = Disc(SRC)
    w = Writer(OUT, disc)
    exe = bytearray(disc.read_file('SLPS_015.53'))
    global EXE_ORIG, ORIG_LBA
    EXE_ORIG, ORIG_LBA = bytes(exe), {n: v[0] for n, v in disc.files.items()}
    build_arcs(w, exe, {} if '--no-text' in sys.argv else extract.load(), mark)
    if True:
        kanji = hook.patch_kanji(disc.read_file('BIN/KANJI.OL'))
        exe_table(exe, 'BIN/KANJI.OL', w.write('BIN/KANJI.OL', kanji), len(kanji))
        hook.patch_exe(exe)
    import exetext, gfx

    def put(path, data, move=False):   # in place (or into the gap); the EXE table only lists some files
        lba = w.write(path, data, move)
        if path.replace('/', '\\').encode() + b'\0' in exe:
            exe_table(exe, path, lba, len(data))
        print(f'{path}: {len(data)} bytes')
    gfx.apply(put)
    staff = {r['jp']: r['en'] for r in csv.DictReader(open(f'{R}/text/staff.tsv', encoding='utf-8'), delimiter='\t',
                                                         quoting=csv.QUOTE_NONE) if r['en']}
    ops = scr.parse(disc.read_file('VIS/ED/STAFF.SCR'))
    for op in ops:   # credits: ASCII pairs, drawn by the stage hook (BIOS 16-px path; the ARC stays loaded). Full-width
        # English overflowed the staff roll's per-frame budget (broken background, hang).
        if op.code == 0x29 and op.text.decode('cp932') in staff:
            t = staff[op.text.decode('cp932')]
            op.text = (t + ' ' * (len(t) % 2)).encode('ascii')
    put('VIS/ED/STAFF.SCR', scr.build(ops), move=True)   # loads into the old 34 KB script buffer
    # The roll copies every credit into a 0x800-byte buffer at 0x801D7A18 ("STRING BUFFER OVER" at the limit). JP fills
    # 0x7B2, English 0x828. Limit -> 0x900: the next 0x100 bytes are untouched during the roll (tools/lua/gapwatch.lua).
    ol = bytearray(disc.read_file('VIS/ED/STAFF.OL'))
    assert ol[0x418:0x41C] == bytes.fromhex('0008632c')   # sltiu v1, v1, 0x800
    ol[0x419] = 0x09
    put('VIS/ED/STAFF.OL', bytes(ol))
    exetext.patch(exe, mark)
    w.write('SLPS_015.53', bytes(exe))
    w.f.close()
    import fmvsubs
    fmvsubs.apply(OUT)   # English subtitles burned into OP0.STR (voiced intro log)
    # guard: directory sectors may differ from the original only in records' LBA/size fields
    built = Disc(OUT)
    for d in sorted({v[2] for v in disc.files.values()}):
        a, b = disc.data(d), built.data(d)
        fields = {o + k for _, _, dd, o in disc.files.values() if dd == d for k in range(2, 18)}
        bad = [i for i in range(2048) if a[i] != b[i] and i not in fields]
        assert not bad, f'directory sector {d} overwritten at {bad[:8]}'
    print('built', OUT, hashlib.sha1(open(OUT, 'rb').read()).hexdigest())


if __name__ == '__main__':
    main()
