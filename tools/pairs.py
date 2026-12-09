"""Review pairs files: work/qa/review/NN.txt per text/src/NN.tsv batch, every unit in script order as
`>> id | speaker | JP` then `   EN`. Speaker = the last label/name unit before it (a guess, scenes don't always label).
  python3 -X utf8 tools/pairs.py"""
import csv, glob, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import extract

rows = extract.load()
out = os.path.join(extract.R, 'work/qa/review')
os.makedirs(out, exist_ok=True)
for src in sorted(glob.glob(os.path.join(extract.R, 'text/src/*.tsv'))):
    name = os.path.basename(src)[:-4]
    lines, spk, scene = [], '?', None
    for r in csv.DictReader(open(src, encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE):
        s = r['id'].rsplit(':', 1)[0] if r['kind'] != 'choice' else r['id'].rsplit(':', 2)[0]
        if s != scene:
            scene, spk = s, '?'
            lines.append(f'\n=== scene {scene}')
        en = rows[r['id']]['en']
        if r['kind'] == 'label':   # op 07 names the speaker; op 1D only lists the scene's actors
            spk = en
        who = r['kind'] if r['kind'] != 'text' else spk
        lines.append(f">> {r['id']} | {who} | {r['box']} | {r['jp']}\n   {en}")
    open(os.path.join(out, name + '.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print(name, len(lines))
