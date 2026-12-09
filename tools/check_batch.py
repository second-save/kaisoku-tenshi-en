"""Check a translator batch file (id<TAB>en lines) against text/script.tsv: ids exist, ASCII only,
fits its box (scene 42 / stage 32 letters per line, 2 lines; choice 1 line of 32), names <= 12 letters.
  python3 -X utf8 tools/check_batch.py text/batch/03.tsv      (exit 1 on any problem)
  python3 -X utf8 tools/check_batch.py --merge text/batch/*.tsv   (write passing lines into text/script.tsv)"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import extract, wrap


def read(path):
    out = {}
    for n, line in enumerate(open(path, encoding='utf-8'), 1):
        line = line.rstrip('\n')
        if not line.strip() or line.startswith('#'):
            continue
        if '\t' not in line:
            yield n, None, f'no TAB: {line!r}'; continue
        i, en = line.split('\t', 1)
        yield n, (i.strip(), en.strip()), None


def check(path, rows):
    errs, got = [], {}
    for n, kv, err in read(path):
        if err:
            errs.append(f'{path}:{n}: {err}'); continue
        i, en = kv
        r = rows.get(i)
        if r is None:
            errs.append(f'{path}:{n}: unknown id {i}'); continue
        if not en:
            errs.append(f'{path}:{n}: {i} empty English'); continue
        try:
            wrap.encode(en, r['kind'], r['box'])
            e = wrap.check(en, r['box']) if r['kind'] in ('text', 'choice') else []
        except ValueError as x:
            e = [str(x)]
        if r['kind'] in ('name', 'label') and len(en) > 12:
            e.append(f'name {len(en)} > 12 letters')
        errs += [f'{path}:{n}: {i} [{r["box"]}] {m}: {en}' for m in e]
        got[i] = en
    return errs, got


if __name__ == '__main__':
    rows = extract.load()
    merge = sys.argv[1] == '--merge'
    bad, allgot = 0, {}
    for p in sys.argv[2 if merge else 1:]:
        errs, got = check(p, rows)
        for e in errs:
            print(e)
        bad += len(errs)
        allgot.update(got)
        print(f'{p}: {len(got)} lines, {len(errs)} problems')
    if merge:
        lines = open(extract.OUT, encoding='utf-8').read().split('\n')
        out = []
        for l in lines:
            f = l.split('\t')
            if len(f) == 5 and f[0] in allgot:
                f[4] = allgot[f[0]]
            out.append('\t'.join(f))
        open(extract.OUT, 'w', encoding='utf-8').write('\n'.join(out))
        print('merged', len(allgot))
    sys.exit(1 if bad else 0)
