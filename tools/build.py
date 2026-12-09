"""Build the English disc: build/Kaisoku Tenshi (English) (Track 1).bin + cue (Track 2 hard-linked from rom/).
  python3 tools/build.py            English from text/script.tsv (empty en = keep Japanese)
  python3 tools/build.py --marker   every dialogue line replaced by its id (width/box test)
Files are rewritten in place: the EXE holds a file table (name, LBA, size), so nothing may move;
a file may only grow into the free sectors before the next file."""
import hashlib, os, shutil, struct, sys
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
        starts = sorted(l for l, _, _, _ in disc.files.values())
        self.next_lba = {l: next((s for s in starts if s > l), l + 10 ** 6) for l in starts}

    def write(self, name, data):
        lba, size, dlba, doff = self.disc.files[name]
        secs, room = (len(data) + 2047) // 2048, self.next_lba[lba] - lba
        if secs > room:
            raise SystemExit(f'{name}: {len(data)} bytes needs {secs} sectors, only {room} before the next file')
        old_secs = (size + 2047) // 2048
        for i in range(secs):
            self.f.seek((lba + i) * RAW)
            s = bytearray(self.f.read(RAW))
            if i >= old_secs:  # gap sector: make it a data sector of this file
                s[16:24] = bytes([0, 0, 8, 0] * 2)
            s[18] = s[22] = 0x89 if i == secs - 1 else 0x08   # EOF/EOR flags on the last sector only
            chunk = data[i * 2048:(i + 1) * 2048]
            s[24:24 + 2048] = chunk + bytes(2048 - len(chunk))
            self.f.seek((lba + i) * RAW)
            self.f.write(cdsector.finish(s, lba + i))
        self.f.seek(dlba * RAW)  # ISO 9660 directory record size
        s = bytearray(self.f.read(RAW))
        o = 24 + doff
        s[o + 10:o + 18] = struct.pack('<I', len(data)) + struct.pack('>I', len(data))
        self.f.seek(dlba * RAW)
        self.f.write(cdsector.finish(s, dlba))


def exe_table_size(exe, name, size):
    """The EXE's own file table: 20-byte name, u32 LBA, u32 size."""
    key = name.replace('/', '\\').encode() + b'\0'
    i = exe.find(key)
    assert i > 0 and exe.find(key, i + 1) < 0, name
    struct.pack_into('<I', exe, i + 24, size)


def encode_en(s, kind):
    """English -> bytes: ASCII pairs fill a 2-byte cell; '\\n' -> 0D 0A cell; odd length padded with a space.
    Line breaking is done here (wrap.py) so the engine's auto-wrap never fires mid-word."""
    import wrap
    b = wrap.encode(s, kind)
    assert len(b) % 2 == 0 and 0 not in b
    return b


def marker(i, kind, jp):
    if kind in ('name', 'label'):
        return jp.encode('cp932')
    # id, then a 70-letter ruler with no spaces: the engine's own wrap shows the real cells per line
    ruler = ''.join('%d' % (n // 10 % 10) if n % 10 == 0 else 'abcdefghi'[n % 10 - 1] for n in range(70))
    if i.startswith(('NATU:0:', 'NATU:41:')):   # first scenes reached; the rest stay short (ARC cap)
        return encode_en(i + '\\n' + ruler, kind)
    return encode_en(i, kind)


def build_arcs(w, exe, rows, mark):
    for a in extract.ARCS:
        path = f'CHR/{a}_EV.ARC'
        ents = scr.read_arc(w.disc.read_file(path))
        out = []
        for e, (name, data) in enumerate(ents):
            ops = scr.parse(data)
            for o, n, kind, k in extract.units(ops):
                r = rows[extract.uid(a, e, o, k)]
                if not (mark or r['en']):
                    continue
                b = marker(r['id'], kind, r['jp']) if mark else encode_en(r['en'], kind)
                if k is not None:
                    ops[o].text[k] = b
                else:
                    ops[o].text = b
                    for op in ops[o + 1:o + n]:
                        op.text = b''
            out.append((name, scr.build(ops)))
        arc = scr.build_arc(out)
        w.write(path, arc)
        exe_table_size(exe, path, len(arc))
        print(f'{path}: {len(arc)} bytes (limit {scr.ARC_LIMIT})')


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
    build_arcs(w, exe, extract.load(), mark)
    kanji = hook.patch_kanji(disc.read_file('BIN/KANJI.OL'))
    w.write('BIN/KANJI.OL', kanji)
    exe_table_size(exe, 'BIN/KANJI.OL', len(kanji))
    import exetext
    exetext.patch(exe, mark)
    w.write('SLPS_015.53', bytes(exe))
    w.f.close()
    print('built', OUT, hashlib.sha1(open(OUT, 'rb').read()).hexdigest())


if __name__ == '__main__':
    main()
