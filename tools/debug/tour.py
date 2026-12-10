"""tour.py [--only NATU-scene,...] [--jobs 6]: play every script of every character from a cold boot on the English
build, chained with tools/debug/warp.lua (CHAR, SWAPS, QUEUE, NOWAIT), shots every 28 frames, then contact sheets of
the frames that changed. Output: work/qa/tour/<ARC>-<scene|stage>/ (sheet*.png, log.txt).
Scene scripts run in the intro's place (script 41); stage scripts run from stage 1's start script (0), after a short
scene script stands in for the intro. Hired Sword (YAT) has no intro: its scripts start from 0."""
import argparse, collections, csv, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SKILL = os.environ.get('TRANSLATE_SKILL', os.path.expanduser('~/.claude/skills/translate-retro-game'))
CHAR = {'NATU': 0, 'AYA': 1, 'HARU': 2, 'KARI': 3, 'YAT': 4}
CUE = os.path.join(R, 'build', 'Kaisoku Tenshi - The Rapid Angel (English).cue')


def plan():
    units = collections.defaultdict(collections.Counter)
    for r in csv.DictReader(open(os.path.join(R, 'text', 'script.tsv'), encoding='utf-8'), delimiter='\t'):
        a, e = r['id'].split(':')[:2]
        units[(a, int(e))][r['box']] += 1
    jobs = {}
    for (a, e), c in sorted(units.items()):
        kind = 'scene' if c['scene'] >= c['stage'] else 'stage'
        if a == 'YAT':
            kind = 'stage'   # no intro: everything chains from the stage start
        if e in (42, 43) and a != 'YAT':   # endings: entered through the ending routine (ENDING=1 -> 42, 0 -> 43)
            jobs[f'{a}-ending{e}'] = (a, 'ending', [(e, 200)])
            continue
        jobs.setdefault(f'{a}-{kind}', (a, kind, []))[2].append((e, sum(c.values())))
    for k in [k for k in jobs if k.endswith('-stage')]:   # stage chains are long and slow under --debugger: 6 per job
        a, kind, sc = jobs.pop(k)
        for i in range(0, len(sc), 6):
            jobs[f'{k}{i // 6 + 1}'] = (a, kind, sc[i:i + 6])
    return jobs


def stalled(log, ids):
    """Scripts that were running when the watchdog fired, plus any never started."""
    seq = [(int(l.split()[3]), l.endswith('(stalled)')) for l in log.splitlines() if ' queue script ' in l]
    started = [ids[0]] + [i for i, _ in seq]
    bad = [started[k] for k, (_, st) in enumerate(seq) if st]
    return bad + [i for i in ids if i not in started]


def run(name, a, kind, scripts, depth=0):
    out = os.path.join(R, 'work', 'qa', 'tour', name)
    ids = [e for e, _ in scripts]
    if kind == 'ending':
        swaps = ''
        swaps = f'41:{ids[0]}'
    elif a == 'YAT':
        swaps = f'0:{ids[0]}'
    else:
        stand_in = 3 if a != 'KARI' else 0   # a 2-line scene script in place of the intro
        swaps = f'41:{stand_in},0:{ids[0]}'
    frames = 3500 + sum(n * 70 + 150 for _, n in scripts)
    cmd = ['sh', os.path.join(R, 'tools', 'run.sh'), out, '--route', os.path.join(R, 'tools', 'routes', 'natsumi_to_intro.txt'),
           '--frames', str(frames), '--timeout', '900', '--debugger', '--mash', '56', '--mash-key', 'circle', '--shot-every', '28',
           '--script', os.path.join(R, 'tools', 'debug', 'warp.lua'), '--var', f'CHAR={CHAR[a]}',
           '--var', f"SWAPS='{swaps}'", '--var', f"QUEUE='{','.join(map(str, ids[1:]))}'", '--var', 'NOWAIT=1']
    if kind == 'ending':   # the real entry, staff roll included; no swaps, no wait-skipping
        cmd = cmd[:cmd.index('--var')] + ['--var', f'CHAR={CHAR[a]}', '--var', f'ENDING={1 if ids[0] == 42 else 0}']
        cmd[cmd.index('--frames') + 1] = '20000'
    p = subprocess.run(cmd, env=dict(os.environ, CUE=CUE), capture_output=True, text=True)
    log = open(os.path.join(out, 'log.txt')).read() if os.path.exists(os.path.join(out, 'log.txt')) else ''
    left = stalled(log, ids) if kind != 'ending' else []
    subprocess.run([sys.executable, os.path.join(SKILL, 'scripts', 'sheet.py'), out, '--from', '3300', '--changed', '0.02',
                    '--out', os.path.join(out, 'sheet.png')], capture_output=True)
    res = f'{name}: exit {p.returncode}, {len(ids)} scripts, frames {frames}' + (f', stalled/unreached {left}' if left else '')
    if left and depth < 1 and left != ids[:1]:
        # retry them from a fresh boot, dropping a first script that stalls again
        again = [x for x in scripts if x[0] in left]
        if depth and again and again[0][0] == ids[0]:
            again = again[1:]
        if again:
            res += '\n' + run(f'{name.split("~")[0]}~{depth + 1}', a, kind, again, depth + 1)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only')
    ap.add_argument('--jobs', type=int, default=6)
    a = ap.parse_args()
    jobs = plan()
    if a.only:
        jobs = {k: v for k, v in jobs.items() if k in a.only.split(',')}
    with ThreadPoolExecutor(a.jobs) as ex:
        for r in ex.map(lambda kv: run(kv[0], *kv[1]), jobs.items()):
            print(r, flush=True)


if __name__ == '__main__':
    main()
