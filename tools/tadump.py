"""Dump every TIM in the disc's TSar (.TA) archives and loose .TIM files to PNG, for the graphics-text survey.
  python3 tools/tadump.py [OUT=work/gfx]   -> OUT/<path>/<entry>.png (non-TIM entries are skipped and counted)"""
import glob, os, struct, sys
sys.path.insert(0, os.path.dirname(__file__))
import tim

R = os.path.join(os.path.dirname(__file__), '..')


def ta_entries(b):
    """(name, bytes) per entry of a TSar archive: 16-byte header (u16 count at 6), 32-byte entries (off, size, name)."""
    assert b[:4] == b'TSar'
    n = struct.unpack_from('<H', b, 6)[0]
    for i in range(n):
        off, size = struct.unpack_from('<II', b, 16 + 32 * i)
        name = b[16 + 32 * i + 8:16 + 32 * i + 32].split(b'\0')[0].decode('ascii', 'replace').replace(' ', '')
        yield name, b[off:off + size]


def unrunl(b):
    """RUNL: 'RUNL', u32 0, u32 size, then control bytes: c < 0x80 = copy c+1 literal bytes, else repeat next byte
    c-0x7E times."""
    n = struct.unpack_from('<I', b, 8)[0]
    o, out = 12, bytearray()
    while len(out) < n:
        c = b[o]; o += 1
        if c < 0x80:
            out += b[o:o + c + 1]; o += c + 1
        else:
            out += bytes([b[o]]) * (c - 0x7E); o += 1
    return bytes(out)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(R, 'work/gfx')
    ok = skip = 0
    disc = os.path.join(R, 'work/disc')
    files = glob.glob(f'{disc}/**/*.TA', recursive=True) + glob.glob(f'{disc}/**/*.TIM', recursive=True)
    for f in sorted(files):
        rel = os.path.relpath(f, disc)
        b = open(f, 'rb').read()
        items = list(ta_entries(b)) if b[:4] == b'TSar' else [(os.path.basename(f), b)]
        for i, (name, d) in enumerate(items):
            if d[:4] == b'RUNL':
                try:
                    d = unrunl(d)
                except IndexError:
                    skip += 1; continue
            if d[:4] != b'\x10\0\0\0':
                skip += 1; continue
            p = os.path.join(out, rel, f'{i:02d}_{name}.png')
            os.makedirs(os.path.dirname(p), exist_ok=True)
            try:
                tim.decode(d).save(p); ok += 1
            except Exception:
                skip += 1
    print(ok, 'TIMs,', skip, 'skipped ->', out)


if __name__ == '__main__':
    main()
