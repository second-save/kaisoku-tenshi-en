"""Raw 2352-byte Mode 2 PS1 Track 1: list and read ISO9660 files (with subdirectories).
Usage: disc.py TRACK1.bin            list files
       disc.py TRACK1.bin x OUT_DIR  extract every file (form 1 data only)"""
import os, struct, sys

RAW = 2352


class Disc:
    def __init__(self, path):
        self.f = open(path, 'rb')
        self.files = {}  # 'DIR/NAME' -> (lba, size, dir_sector_lba, offset_in_sector)
        pvd = self.data(16)
        self._walk('', struct.unpack_from('<I', pvd, 158)[0], struct.unpack_from('<I', pvd, 166)[0])

    def raw(self, lba):
        self.f.seek(lba * RAW); return self.f.read(RAW)

    def data(self, lba):
        return self.raw(lba)[24:24 + 2048]

    def _walk(self, prefix, lba, size):
        for n in range((size + 2047) // 2048):
            d, i = self.data(lba + n), 0
            while i < 2048 and d[i]:
                ln = d[i]
                nl = d[i + 32]
                name = d[i + 33:i + 33 + nl].decode('latin1').split(';')[0]
                flba, fsize = struct.unpack_from('<I', d, i + 2)[0], struct.unpack_from('<I', d, i + 10)[0]
                if d[i + 25] & 2:
                    if nl == 1 and d[i + 33] in (0, 1):  # . and ..
                        pass
                    else:
                        self._walk(prefix + name + '/', flba, fsize)
                else:
                    self.files[prefix + name] = (flba, fsize, lba + n, i)
                i += ln

    def read_file(self, name):
        lba, size, _, _ = self.files[name]
        return b''.join(self.data(lba + i) for i in range((size + 2047) // 2048))[:size]


if __name__ == '__main__':
    d = Disc(sys.argv[1])
    for name, (lba, size, _, _) in sorted(d.files.items(), key=lambda kv: kv[1][0]):
        r = d.raw(lba)
        if len(r) < RAW:  # entry points into the audio tracks (CD-DA)
            print(f'{lba:7d} {size:10d} (audio track) {name}'); continue
        sub = r[18]
        print(f'{lba:7d} {size:10d} sub={sub:02x} {name}')
        if len(sys.argv) > 3 and sys.argv[2] == 'x':
            out = os.path.join(sys.argv[3], name)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            open(out, 'wb').write(d.read_file(name))
