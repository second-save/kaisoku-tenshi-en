"""One-command check (pre-commit): parser roundtrip, wrapper, font, hook assembly, text lint.
Usage: python3 -X utf8 tools/check.py   (exit 1 on any failure)"""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
R = os.path.join(os.path.dirname(__file__), '..')
fail = 0
for cmd in (['tools/scr.py', '--selftest'], ['tools/wrap.py'], ['tools/font6.py'], ['tools/hook.py']):
    p = subprocess.run([sys.executable, '-X', 'utf8'] + cmd, cwd=R, capture_output=True, text=True)
    if p.returncode:
        print('FAIL', ' '.join(cmd), p.stdout[-500:], p.stderr[-500:]); fail = 1

import extract, wrap
rows = extract.load()
for r in rows.values():
    if not r['en']:
        continue
    try:
        errs = wrap.check(r['en'], r['box']) if r['kind'] in ('text', 'choice') else []
        wrap.encode(r['en'], r['kind'], r['box'])
    except ValueError as e:
        errs = [str(e)]
    if r['kind'] in ('name', 'label') and len(r['en']) > 16:
        errs.append('name longer than 16 letters')
    for e in errs:
        print(f"lint {r['id']}: {e}: {r['en']}"); fail = 1
done = sum(1 for r in rows.values() if r['en'])
print(f'{done}/{len(rows)} strings translated;', 'FAIL' if fail else 'ok')
sys.exit(fail)
