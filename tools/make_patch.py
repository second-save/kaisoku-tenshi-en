#!/usr/bin/env python3
"""Release: xdelta3 patch for Track 1 (the audio tracks don't change), re-applied to the original and verified,
leftover-Japanese gate, then the zip (patch + README.txt from docs/release_readme.txt, hashes filled in).
usage: python3 tools/make_patch.py [--force]  ->  build/release/Kaisoku_Tenshi_EN_vX.Y.zip (+ the .xdelta, hashes.txt)
Run tools/build.py first. Nothing here is published."""
import hashlib, os, subprocess, sys, zipfile, zlib

VERSION = '1.0'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(ROOT, 'rom', 'Kaisoku Tenshi - The Rapid Angel (Japan) (Track 1).bin')
NEW = os.path.join(ROOT, 'build', 'Kaisoku Tenshi - The Rapid Angel (English) (Track 1).bin')
PATCH = 'Kaisoku Tenshi - The Rapid Angel (English) (Track 1).xdelta'


def hashes(p):
    """(size, crc32, md5, sha1)"""
    c, m, h = 0, hashlib.md5(), hashlib.sha1()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            c = zlib.crc32(b, c); m.update(b); h.update(b)
    return os.path.getsize(p), f'{c:08x}', m.hexdigest(), h.hexdigest()


def describe(label, p, name=None):
    size, crc, md5, sha = hashes(p)
    return f'{label}\n  {name or os.path.basename(p)}\n  size {size:,} bytes  CRC32 {crc}\n  MD5 {md5}\n  SHA-1 {sha}'


def main():
    if '--help' in sys.argv or '-h' in sys.argv:
        print(__doc__); return
    out = os.path.join(ROOT, 'build', 'release')
    zpath = os.path.join(out, f'Kaisoku_Tenshi_EN_v{VERSION}.zip')
    if os.path.exists(zpath) and '--force' not in sys.argv:
        sys.exit(f'{zpath} exists: bump VERSION or pass --force')
    os.makedirs(out, exist_ok=True)
    want = open(os.path.join(ROOT, 'rom.sha1')).read().split()[0]  # first line = Track 1
    if hashes(ORIG)[3] != want:
        sys.exit('rom/ Track 1 is not the pinned dump (rom.sha1)')
    if subprocess.run([sys.executable, '-X', 'utf8', os.path.join(ROOT, 'tools', 'check.py')],
                      stdout=subprocess.DEVNULL).returncode:
        sys.exit('tools/check.py failed (tests, lint or untranslated lines)')
    if any(l.startswith('- [ ]') for l in open(os.path.join(ROOT, 'docs', 'polish.md'), encoding='utf-8')):
        sys.exit('docs/polish.md has unticked lines')
    patch = os.path.join(out, PATCH)
    big = str(1 << 30)  # match window over the whole image: rebuilt packs moved
    subprocess.run(['xdelta3', '-e', '-9', '-B', big, '-f', '-s', ORIG, NEW, patch], check=True)
    check = os.path.join(out, 'verify.bin')
    subprocess.run(['xdelta3', '-d', '-B', big, '-f', '-s', ORIG, patch, check], check=True)
    assert hashes(check)[3] == hashes(NEW)[3], 're-applied patch differs from the build'
    os.remove(check)
    text = '\n'.join([describe('Original Track 1 (Redump):', ORIG),
                      describe('Patched Track 1:', NEW, 'Kaisoku Tenshi - The Rapid Angel (Japan) (Track 1).bin, after patching'),
                      describe('Patch:', patch)])
    open(os.path.join(out, 'hashes.txt'), 'w').write(text + '\n')
    readme = open(os.path.join(ROOT, 'docs', 'release_readme.txt'), encoding='utf-8').read()
    readme = readme.replace('{version}', VERSION).replace('{hashes}', text)
    assert '{' not in readme, 'unfilled placeholder in docs/release_readme.txt'
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_STORED) as z:  # xdelta is already compressed
        z.writestr('README.txt', readme.replace('\n', '\r\n'))
        z.write(patch, PATCH)
    print(text)
    print(zpath, f'{os.path.getsize(zpath):,} bytes')


if __name__ == '__main__':
    main()
